"""Media and review runtimes use HTTP contracts, never database credentials."""
import hashlib
import json
import math
import os
import re
import signal
import socket
import subprocess
import sys
import tempfile
import threading
import time
import wave
from pathlib import Path

import httpx
from .errors import public_failure
from .audio import analyze_wav
from .transcript import validate_transcript
from .sampling import SAMPLER_VERSION, scene_command, scene_timestamps
from .temporal import (decoded_timestamps, detail_command, detail_targets,
                       temporal_command, temporal_windows)

from .common import (AI_GATEWAY_URL, MAX_DURATION, MEDIA_STORE_URL, ORCHESTRATOR_URL,
                     log, media_headers, rpc, uid, validate_issues)

HEARTBEAT_FILE = Path('/tmp/fravli-worker-heartbeat')


class Cancelled(Exception):
    pass


def execute(command, stop, timeout=240):
    """Bounded decoder execution; diagnostic output never contains user file paths in public errors."""
    with tempfile.TemporaryFile() as output, tempfile.TemporaryFile() as error:
        process = subprocess.Popen(command, stdout=output, stderr=error, start_new_session=True)
        started = time.monotonic()
        while process.poll() is None:
            if stop.is_set() or time.monotonic() - started > timeout:
                os.killpg(process.pid, signal.SIGTERM)
                try:
                    process.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    os.killpg(process.pid, signal.SIGKILL)
                    process.wait()
                raise Cancelled() if stop.is_set() else ValueError('Media decoding exceeded its time limit')
            time.sleep(0.15)
        output.seek(0); error.seek(0)
        out, err = output.read(20 * 1024 * 1024), error.read(4 * 1024 * 1024)
        if process.returncode:
            raise ValueError('The video could not be decoded; export a standard MP4 or WebM and retry')
        return out, err.decode(errors='replace')


def store_file(path, key, token):
    with path.open('rb') as source, httpx.Client(timeout=120, trust_env=False) as client:
        result = client.put(MEDIA_STORE_URL + '/v1/objects/' + key, headers=media_headers(token), content=source)
        result.raise_for_status()
        return result.json()


def episode_evidence(source, root, evidence, scene_points, transcript, source_start,
                     duration_ms, asset, token, stop):
    """Optional bounded original-source detail and temporal evidence, never interpolated."""
    result = {'episode_evidence_version': 1,
              'temporal_evidence': [], 'temporal_windows': [], 'temporal_status': 'unavailable',
              'detail_evidence': [], 'detail_status': 'unavailable'}

    def decode(command, pattern, maximum):
        _, stderr = execute(command, stop, 60)
        pts = decoded_timestamps(stderr)
        paths = sorted(root.glob(pattern))
        if not paths or len(paths) != len(pts) or len(paths) > maximum:
            raise ValueError('Optional evidence timestamp mapping is incomplete')
        return list(zip(paths, pts))

    def persist(path, pts, extra):
        if stop.is_set():
            raise Cancelled()
        timestamp = round((pts - source_start) * 1000)
        if not 0 <= timestamp <= duration_ms:
            raise ValueError('Optional evidence lies outside the source timeline')
        eid = uid()
        key = f'{asset}/{eid}.jpg'
        stored = store_file(path, key, token)
        return {'id': eid, 'key': key, 'timestamp_ms': timestamp, 'source_pts_ms': round(pts * 1000),
                'sha256': stored['sha256'], **extra}

    try:
        targets = detail_targets(evidence, scene_points)
        decoded = decode(detail_command(source, root / 'detail-%04d.jpg', targets), 'detail-*.jpg', 8)
        detailed, matched = [], set()
        for path, pts in decoded:
            reference = min(targets, key=lambda frame: abs(frame['source_pts_ms'] - round(pts * 1000)))
            if abs(reference['source_pts_ms'] - round(pts * 1000)) > 1500 or reference['id'] in matched:
                raise ValueError('Detail evidence source correspondence is incomplete')
            matched.add(reference['id'])
            detailed.append(persist(path, pts, {'source_evidence_id': reference['id']}))
        if len(matched) != len(targets):
            raise ValueError('Detail evidence source correspondence is incomplete')
        result.update(detail_evidence=detailed, detail_status='ready')
    except Cancelled:
        raise
    except (ValueError, RuntimeError, httpx.HTTPError, OSError):
        log.warning('optional high-resolution evidence unavailable')

    try:
        windows = temporal_windows(duration_ms, transcript)
        dense = []
        for window in windows:
            name = window['id']
            decoded = decode(temporal_command(source, root / f'{name}-%04d.jpg', window, source_start),
                             f'{name}-*.jpg', 8)
            for path, pts in decoded:
                timestamp = round((pts - source_start) * 1000)
                if not window['start_ms'] <= timestamp <= window['end_ms']:
                    raise ValueError('Temporal evidence lies outside its source window')
                dense.append(persist(path, pts, {'window_id': name}))
        if dense:
            result.update(temporal_evidence=dense, temporal_windows=windows, temporal_status='ready')
    except Cancelled:
        raise
    except (ValueError, RuntimeError, httpx.HTTPError, OSError):
        log.warning('optional dense temporal evidence unavailable')
    return result


def prepare(stage, stop):
    asset = stage['asset_id']
    token = stage['media_token']
    with tempfile.TemporaryDirectory(prefix='fravli-') as work:
        root = Path(work)
        source = root / 'source.bin'
        hasher = hashlib.sha256()
        with httpx.Client(timeout=120, trust_env=False) as client, source.open('wb') as out:
            with client.stream('GET', MEDIA_STORE_URL + '/v1/objects/' + stage['input']['source_key'], headers=media_headers(token)) as response:
                response.raise_for_status()
                for chunk in response.iter_bytes(65536):
                    if stop.is_set():
                        raise Cancelled()
                    hasher.update(chunk); out.write(chunk)
        probe, _ = execute(['ffprobe','-v','error','-protocol_whitelist','file,pipe','-format_whitelist','mov,matroska,webm',
                            '-show_streams','-show_format','-of','json',str(source)], stop, 30)
        metadata = json.loads(probe)
        video = next((s for s in metadata['streams'] if s['codec_type']=='video'), None)
        audio = next((s for s in metadata['streams'] if s['codec_type']=='audio'), None)
        if not video:
            raise ValueError('The upload has no video stream')
        width, height = video['width'], video['height']
        if width * height > 4096*4096 or min(width,height) <= 0:
            raise ValueError('Video resolution exceeds the 4096×4096 pixel limit')
        duration = float(video.get('duration') or metadata['format'].get('duration') or 0)
        if not 0 < duration <= MAX_DURATION:
            raise ValueError(f'Upload a video between 0 and {MAX_DURATION} seconds long')
        # Read decoded source timestamps, never derive them from frame number/fps.
        frame_data, _ = execute(['ffprobe','-v','error','-protocol_whitelist','file,pipe','-format_whitelist','mov,matroska,webm',
                                  '-select_streams','v:0','-read_intervals','%+#1','-show_frames',
                                  '-show_entries','frame=best_effort_timestamp_time','-of','json',str(source)], stop, 30)
        frames = json.loads(frame_data).get('frames', [])
        if not frames:
            raise ValueError('Could not decode the first video presentation timestamp')
        source_start = float(frames[0]['best_effort_timestamp_time'])
        rotation = int(next((s.get('rotation',0) for s in video.get('side_data_list',[]) if 'rotation' in s), video.get('tags',{}).get('rotate',0)))
        if abs(rotation) % 180 == 90:
            width,height=height,width
        # FFmpeg autorotation applies equally to proxy and evidence; both expose the displayed dimensions.
        proxy = root / 'proxy.mp4'
        proxy_args = ['ffmpeg','-nostdin','-hide_banner','-y','-v','error','-threads','2',
                      '-copyts','-protocol_whitelist','file,pipe','-format_whitelist','mov,matroska,webm','-i',str(source),
                      '-map','0:v:0','-map','0:a:0?','-vf','setpts=PTS-STARTPTS,scale=trunc(iw/2)*2:trunc(ih/2)*2',
                      '-fps_mode','vfr','-c:v','libx264','-preset','veryfast','-crf','24','-pix_fmt','yuv420p','-threads','2']
        if audio:
            proxy_args += ['-af',f'asetpts=PTS-({source_start})/TB,aresample=async=1:first_pts=0','-c:a','aac','-b:a','128k']
        proxy_args += ['-t',str(duration),'-movflags','+faststart',str(proxy)]
        execute(proxy_args, stop)
        # The select filter leaves original PTS untouched; showinfo records the actual chosen frames.
        _, stderr = execute(['ffmpeg','-nostdin','-hide_banner','-y','-threads','2','-copyts',
                              '-protocol_whitelist','file,pipe','-format_whitelist','mov,matroska,webm','-i',str(source),
                              '-map','0:v:0','-an','-vf',"select='isnan(prev_selected_t)+gte(t-prev_selected_t,0.5)',showinfo,scale=w=960:h=960:force_original_aspect_ratio=decrease",
                              '-fps_mode','vfr','-frames:v',str(math.ceil(duration * 2) + 1),'-q:v','3',str(root/'frame-%04d.jpg')], stop)
        timestamps = [float(v) for v in re.findall(r'\bn:\s*\d+.*?pts_time:([\d.eE+\-]+)', stderr)]
        paths = sorted(root.glob('frame-*.jpg'))
        if not paths or len(paths) != len(timestamps):
            raise ValueError('Decoded evidence timestamp mapping is incomplete')
        # A separate small-frame pass adds cut cues without resizing/replacing
        # the source evidence. Cues are optional; decoder failure retains the
        # uniform visual path and explicitly records unavailable detection.
        scene_points, scene_status = [], 'unavailable'
        try:
            _, scene_log = execute(scene_command(source), stop, 120)
            scene_points = scene_timestamps(scene_log, source_start, round(duration * 1000))
            scene_status = 'ready'
        except Cancelled:
            raise
        except (ValueError, OSError):
            log.warning('optional scene detection unavailable')
        prefix = f'{asset}/{stage["id"]}-{stage["fence"]}'
        proxy_key = prefix + '-proxy.mp4'
        store_file(proxy, proxy_key, token)
        evidence = []
        duration_ms = round(duration*1000)
        for index, (path, pts) in enumerate(zip(paths,timestamps)):
            if stop.is_set():
                raise Cancelled()
            eid = uid()
            key = f'{asset}/{eid}.jpg'
            stored = store_file(path,key,token)
            evidence.append({'id':eid,'key':key,'timestamp_ms':max(0,min(duration_ms,round((pts-source_start)*1000))),
                             'source_pts_ms':round(pts*1000),'sha256':stored['sha256']})
        audio_analysis = {'schema_version': 1, 'status': 'unavailable', 'duration_ms': duration_ms,
                          'reason': 'No audio stream is present.', 'segments': []}
        transcript = {'schema_version': 1, 'status': 'unavailable', 'segments': [],
                      'language': None, 'model': 'faster-whisper-tiny-int8', 'reason': 'disabled' if audio else 'no_audio'}
        audio_key = None
        audio_duration_ms = None
        if audio:
            wav = root / 'audio.wav'
            try:
                execute(['ffmpeg', '-nostdin', '-hide_banner', '-y', '-v', 'error', '-threads', '1',
                         '-copyts', '-protocol_whitelist', 'file,pipe', '-format_whitelist', 'mov,matroska,webm',
                         '-i', str(source), '-map', '0:a:0', '-vn', '-af',
                         f'asetpts=PTS-({source_start})/TB,aresample=async=1:first_pts=0',
                         '-ac', '1', '-ar', '16000', '-c:a', 'pcm_s16le', '-t', str(duration), str(wav)], stop, 60)
                # The signal reader validates all declared PCM samples. Its duration_ms
                # is the video envelope, so measure the decoded WAV separately: an
                # early-ended audio stream must not imply evidence in the unheard tail.
                audio_analysis = analyze_wav(wav, duration_ms)
                with wave.open(str(wav), 'rb') as decoded_audio:
                    audio_duration_ms = min(duration_ms, decoded_audio.getnframes() * 1000 // decoded_audio.getframerate())
                if audio_duration_ms <= 0:
                    raise ValueError('Decoded audio contains no complete millisecond')
                transcription_enabled = os.getenv('ENABLE_TRANSCRIPTION', 'false').lower() == 'true' and stage.get('profile_id') != 'fixture'
                # The episode profile consumes aligned audio independently of transcription.
                if transcription_enabled or stage.get('profile_id') == 'openrouter-episode':
                    stored_audio_key = f'{asset}/audio-{stage["id"]}-{stage["fence"]}.bin'
                    store_file(wav, stored_audio_key, token)
                    audio_key = stored_audio_key
                # Fixtures remain non-AI interaction tests and never invoke transcription.
                if transcription_enabled:
                    transcript = validate_transcript(rpc('POST', os.getenv('SPEECH_URL', 'http://speech:8000'),
                        '/v1/transcribe', 'speech', json={'asset_id': asset, 'audio_key': audio_key,
                        'media_token': token, 'duration_ms': duration_ms}, timeout=150), duration_ms).model_dump()
            except Cancelled:
                raise
            except (ValueError, RuntimeError, httpx.HTTPError, OSError, EOFError, wave.Error):
                # Optional evidence never disguises failure as a clean check or loses the visual review.
                log.warning('optional audio/transcript evidence unavailable')
                transcript = {**transcript, 'status': 'unavailable', 'segments': [], 'reason': 'processing_failed'}
                if audio_analysis['status'] != 'partial':
                    audio_analysis['reason'] = 'Audio decoding or signal checks could not complete.'
        episode = episode_evidence(source, root, evidence, scene_points, transcript, source_start,
            duration_ms, asset, token, stop) if stage.get('profile_id') == 'openrouter-episode' else {}
        return {'schema_version':1,'extractor_version':'m2-episode-evidence-v3' if episode else 'm2-shot-audio-dialogue-v2','duration_ms':duration_ms,
                'sampler_version':SAMPLER_VERSION, 'scene_timestamps_ms':scene_points,
                'scene_detection_status':scene_status,
                'width':width,'height':height,'rotation':rotation,'source_start_ms':round(source_start*1000),
                'audio_offset_ms':round((float(audio.get('start_time',source_start))-source_start)*1000) if audio else None,
                'has_audio':bool(audio),'source_sha256':hasher.hexdigest(),'proxy_key':proxy_key,
                'audio_analysis':audio_analysis, 'transcript':transcript, 'audio_key':audio_key,
                'audio_duration_ms':audio_duration_ms,
                'timeline_map':{'source_origin_ms':round(source_start*1000),'proxy_origin_ms':0,'speed':1},'evidence':evidence, **episode}


def review(stage, stop):
    if stop.is_set():
        raise Cancelled()
    result = rpc('POST',AI_GATEWAY_URL,'/v1/analyze','ai',json={
        'stage_id':stage['id'],'review_id':stage['review_id'],'asset_id':stage['asset_id'],
        'worker':stage['worker'],'fence':stage['fence'],'profile_id':stage['profile_id'],
        'prepared':stage['prepared'],'media_token':stage['media_token']},timeout=480)
    if stage['profile_id'] not in {'fixture','openrouter-episode'}:
        signal_issues = []
        for index, item in enumerate(stage['prepared'].get('audio_analysis', {}).get('segments', [])):
            signal_issues.append({'id': f'audio-{stage["review_id"]}-{index}', 'start_ms': item['start_ms'],
                'end_ms': item['end_ms'], 'category': 'audio', 'severity': 'minor',
                'description': item['description'], 'evidence_ids': [f'audio-{index}'],
                'verification': 'baseline_unverified'})
        result['issues'] = result.get('issues', []) + signal_issues
    result['issues'] = validate_issues(result.get('issues',[]),stage['prepared'],'fixture' if stage['profile_id']=='fixture' else 'live')
    return result


def run(kind):
    worker = socket.gethostname()+'-'+uid()[:8]
    closing = threading.Event()
    signal.signal(signal.SIGTERM,lambda *_: closing.set())
    def health_tick():
        while not closing.wait(5):
            HEARTBEAT_FILE.write_text(str(time.time()))
    HEARTBEAT_FILE.write_text(str(time.time()))
    threading.Thread(target=health_tick,daemon=True).start()
    while not closing.is_set():
        try:
            payload = rpc('POST',ORCHESTRATOR_URL,'/v1/stages/claim','orchestrator',json={'kind':kind,'worker':worker})
            stage = payload['stage']
            if not stage:
                closing.wait(1); continue
            stop, finished = threading.Event(), threading.Event()
            fence = {'worker':worker,'fence':stage['fence']}
            def heartbeat():
                while not finished.wait(15):
                    if closing.is_set():
                        stop.set(); return
                    try:
                        rpc('POST',ORCHESTRATOR_URL,f'/v1/stages/{stage["id"]}/heartbeat','orchestrator',json=fence,timeout=8)
                    except (httpx.HTTPError,OSError):
                        # Fail closed: never continue decoding/inference after losing the lease authority.
                        stop.set(); return
            thread = threading.Thread(target=heartbeat,daemon=True)
            thread.start()
            log.info('stage started kind=%s id=%s fence=%s',kind,stage['id'],stage['fence'])
            try:
                result = prepare(stage,stop) if kind=='media' else review(stage,stop)
                if stop.is_set():
                    raise Cancelled()
                rpc('POST',ORCHESTRATOR_URL,f'/v1/stages/{stage["id"]}/complete','orchestrator',json={**fence,'result':result})
                log.info('stage completed kind=%s id=%s',kind,stage['id'])
            except Cancelled:
                log.info('stage stopped after cancellation or lost lease id=%s',stage['id'])
            except Exception as exc:
                # Public diagnostics deliberately exclude provider responses, credentials and filesystem paths.
                error = public_failure(exc, kind)
                log.warning('stage failed id=%s type=%s',stage['id'],type(exc).__name__)
                try:
                    rpc('POST',ORCHESTRATOR_URL,f'/v1/stages/{stage["id"]}/fail','orchestrator',json={**fence,'error':error[:250]})
                except httpx.HTTPError:
                    pass
            finally:
                finished.set();thread.join(timeout=9)
        except Exception as exc:
            log.warning('worker poll failed kind=%s type=%s',kind,type(exc).__name__)
            closing.wait(3)


if __name__=='__main__':
    if len(sys.argv)!=2 or sys.argv[1] not in {'media','review'}:
        raise SystemExit('Usage: python -m fravli.worker media|review')
    run(sys.argv[1])
