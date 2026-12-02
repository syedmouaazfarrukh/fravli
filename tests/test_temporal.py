"""Bounded temporal/detail evidence tests. No network or AI calls."""
import shutil
import subprocess
import threading

import pytest

from fravli import worker
from fravli.temporal import (decoded_timestamps, detail_command, detail_targets,
                             temporal_command, temporal_windows)


def frames(count=21, origin=3000):
    return [{'id': f'f{i}', 'timestamp_ms': i * 500, 'source_pts_ms': origin + i * 500}
            for i in range(count)]


def test_dialogue_windows_are_distributed_and_bounded():
    transcript = {'status': 'ready', 'segments': [
        {'start_ms': start, 'end_ms': start + 600} for start in range(0, 10000, 1000)]}
    windows = temporal_windows(10000, transcript)
    assert len(windows) == 3
    assert windows[0]['start_ms'] == 0
    assert windows[-1]['start_ms'] > 8000
    assert all(w['fps'] == 8 and w['reason'] == 'dialogue' and w['end_ms'] - w['start_ms'] == 1000 for w in windows)
    assert temporal_windows(400, {}) == [{'id':'temporal-0', 'start_ms':0, 'end_ms':400,
                                         'fps':8, 'reason':'uniform_no_transcript'}]
    assert temporal_windows(0, {}) == []
    assert len(temporal_windows(1500, {})) == 1
    assert len(temporal_windows(30000, {'status':'unavailable', 'segments':[]})) == 3


def test_detail_selection_keeps_cut_context_and_endpoints():
    evidence = frames()
    chosen = detail_targets(evidence, [2200, 5200, 8200])
    assert len(chosen) == 8
    assert {f['timestamp_ms'] for f in chosen} == {0, 2000, 2500, 5000, 5500, 8000, 8500, 10000}
    assert detail_targets([], []) == []
    assert detail_targets(evidence[:2], []) == evidence[:2]
    assert len(detail_targets(evidence, [])) == 8


@pytest.mark.skipif(not shutil.which('ffmpeg'), reason='FFmpeg required for source mapping')
@pytest.mark.parametrize('rate,origin', [(24,3),(30,0)])
def test_actual_original_frame_sequences_and_detail_mapping(tmp_path, rate, origin):
    source = tmp_path / 'source.mp4'
    subprocess.run(['ffmpeg','-v','error','-y','-f','lavfi','-i',
                    f'testsrc2=size=160x240:rate={rate}:duration=3', '-c:v','libx264',
                    '-threads','1','-output_ts_offset',str(origin),str(source)], check=True)
    window = {'start_ms':1000,'end_ms':2000,'fps':8}
    command = temporal_command(source, tmp_path/'dense-%04d.jpg', window, origin)
    _, stderr = worker.execute(command, threading.Event(),30)
    pts = decoded_timestamps(stderr)
    assert 7 <= len(pts) <= 8
    assert len(list(tmp_path.glob('dense-*.jpg'))) == len(pts)
    assert all(origin+1 <= pt < origin+2 for pt in pts)
    assert all(b-a >= .1249 for a,b in zip(pts,pts[1:]))
    assert '-copyts' in command and command[command.index('-filter_threads')+1] == '1'
    targets = frames(5, origin * 1000)
    _, stderr = worker.execute(detail_command(source, tmp_path/'detail-%04d.jpg', targets),threading.Event(),30)
    pts = decoded_timestamps(stderr)
    assert [round(pt*1000) for pt in pts] == [f['source_pts_ms'] for f in targets]


def test_optional_failures_are_explicit_and_cancellation_propagates(tmp_path, monkeypatch):
    def fail(*args, **kwargs):
        raise ValueError('bad decoder')
    monkeypatch.setattr(worker, 'execute', fail)
    result = worker.episode_evidence(tmp_path/'source', tmp_path, frames(), [], {}, 3, 10000,
                                     'asset', 'private-token', threading.Event())
    assert result == {'episode_evidence_version':1,
                      'temporal_evidence':[], 'temporal_windows':[], 'temporal_status':'unavailable',
                      'detail_evidence':[], 'detail_status':'unavailable'}
    def cancel(*args, **kwargs):
        raise worker.Cancelled()
    monkeypatch.setattr(worker,'execute', cancel)
    with pytest.raises(worker.Cancelled):
        worker.episode_evidence(tmp_path/'source', tmp_path, frames(), [], {}, 3, 10000,
                                'asset', 'private-token', threading.Event())


@pytest.mark.skipif(not shutil.which('ffmpeg'), reason='FFmpeg required for extraction')
def test_episode_extra_evidence_pipeline_is_bounded_and_source_aligned(tmp_path, monkeypatch):
    source = tmp_path / 'source.mp4'
    subprocess.run(['ffmpeg','-v','error','-y','-f','lavfi','-i','testsrc2=size=160x240:rate=24:duration=5',
                    '-c:v','libx264','-threads','1','-output_ts_offset','3',str(source)],check=True)
    stored = []
    def store(path, key, token):
        assert path.is_file() and key.endswith('.jpg')
        stored.append(key)
        return {'sha256':'a'*64}
    monkeypatch.setattr(worker,'store_file',store)
    result = worker.episode_evidence(source,tmp_path,frames(10),[1500,3500],{},3,5000,
                                     'asset','private-token',threading.Event())
    assert result['detail_status'] == result['temporal_status'] == 'ready'
    assert len(result['temporal_windows']) == 3
    assert 0 < len(result['temporal_evidence']) <= 24
    assert 0 < len(result['detail_evidence']) <= 8
    assert len(stored) == len(set(stored)) <= 32
    for item in result['detail_evidence'] + result['temporal_evidence']:
        assert item['source_pts_ms'] - item['timestamp_ms'] == 3000
        assert 0 <= item['timestamp_ms'] < 5000
    assert all(item['source_evidence_id'] in {f['id'] for f in frames(10)} for item in result['detail_evidence'])


@pytest.mark.skipif(not shutil.which('ffmpeg'), reason='FFmpeg required for media preparation')
@pytest.mark.parametrize('has_audio', [True, False])
def test_prepare_episode_retains_aligned_audio_with_transcription_disabled(tmp_path, monkeypatch, has_audio):
    source = tmp_path / 'input.mp4'
    command = ['ffmpeg','-v','error','-y','-f','lavfi','-i','testsrc2=size=160x240:rate=24:duration=1.5']
    if has_audio:
        command += ['-f','lavfi','-i','sine=frequency=440:duration=1.5','-c:a','aac']
    command += ['-c:v','libx264','-threads','1',str(source)]
    subprocess.run(command,check=True)
    payload = source.read_bytes()
    class Response:
        def __enter__(self): return self
        def __exit__(self, *args): pass
        def raise_for_status(self): pass
        def iter_bytes(self, size):
            yield payload
    class Client:
        def __init__(self,*args,**kwargs): pass
        def __enter__(self): return self
        def __exit__(self,*args): pass
        def stream(self,*args,**kwargs): return Response()
    monkeypatch.setattr(worker.httpx,'Client',Client)
    stored = {}
    def store(path,key,token):
        stored[key] = path.read_bytes()
        return {'sha256':'b'*64}
    monkeypatch.setattr(worker,'store_file',store)
    monkeypatch.setenv('ENABLE_TRANSCRIPTION','false')
    monkeypatch.setattr(worker,'rpc',lambda *args,**kwargs: pytest.fail('transcription must stay disabled'))
    result = worker.prepare({'asset_id':'asset','media_token':'private-token','id':'stage','fence':1,
                             'profile_id':'openrouter-episode','input':{'source_key':'asset/source.bin'}},
                            threading.Event())
    assert result['has_audio'] is has_audio
    assert result['episode_evidence_version'] == 1
    assert result['temporal_status'] == result['detail_status'] == 'ready'
    assert result['transcript']['status'] == 'unavailable'
    if has_audio:
        import io
        import wave
        assert result['audio_key'] in stored
        with wave.open(io.BytesIO(stored[result['audio_key']])) as audio:
            assert audio.getnchannels() == 1 and audio.getframerate() == 16000
    else:
        assert result['audio_key'] is None
        assert result['transcript']['reason'] == 'no_audio'
