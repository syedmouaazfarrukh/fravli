"""Actual decoder checks on generated footage, independent of customer media/models."""
import hashlib
import io
import json
import shutil
import subprocess
import threading
import wave
from pathlib import Path

import pytest

from fravli import worker, orchestrator
from fastapi import HTTPException


@pytest.mark.skipif(not shutil.which('ffmpeg'), reason='FFmpeg is required for real decoder tests')
def test_prepare_uses_actual_timestamps_and_produces_playable_proxy(tmp_path, monkeypatch):
    monkeypatch.setenv('ENABLE_TRANSCRIPTION', 'true')
    def unexpected_rpc(*args, **kwargs):
        pytest.fail('A video without audio must not request speech transcription')
    monkeypatch.setattr(worker, 'rpc', unexpected_rpc)
    source=tmp_path/'input.mp4'
    subprocess.run(['ffmpeg','-v','error','-y','-f','lavfi','-i','testsrc2=size=160x240:rate=24:duration=2.1',
                    '-vf','setpts=PTS+3/TB','-c:v','libx264','-pix_fmt','yuv420p','-threads','1',str(source)],check=True)
    original=source.read_bytes()
    saved={}
    class Stream:
        def __enter__(self): return self
        def __exit__(self,*_): pass
        def raise_for_status(self): pass
        def iter_bytes(self,size):
            for offset in range(0,len(original),size): yield original[offset:offset+size]
    class Client:
        def __init__(self,*_,**__): pass
        def __enter__(self): return self
        def __exit__(self,*_): pass
        def stream(self,*_,**__): return Stream()
    monkeypatch.setattr(worker.httpx,'Client',Client)
    def store(path,key,token):
        saved[key]=path.read_bytes()
        return {'sha256':hashlib.sha256(saved[key]).hexdigest()}
    monkeypatch.setattr(worker,'store_file',store)
    stage={'asset_id':'00000000-0000-0000-0000-000000000001','media_token':'unused',
           'input':{'source_key':'source.bin'},'id':'00000000-0000-0000-0000-000000000002','fence':1,
           'profile_id':'openrouter-frames'}
    result=worker.prepare(stage,threading.Event())
    assert result['source_start_ms']==3000
    assert result['timeline_map']=={'source_origin_ms':3000,'proxy_origin_ms':0,'speed':1}
    assert result['evidence'][0]['timestamp_ms']==0
    assert result['evidence'][0]['source_pts_ms']==3000
    assert result['sampler_version']=='uniform-shot-balanced-v1'
    assert result['scene_detection_status']=='ready'
    assert all(0 < point < result['duration_ms'] for point in result['scene_timestamps_ms'])
    times=[e['timestamp_ms'] for e in result['evidence']]
    assert times==sorted(times) and 4<=len(times)<=6
    assert all(480<=b-a<=550 for a,b in zip(times,times[1:]))
    assert result['source_sha256']==hashlib.sha256(original).hexdigest()
    assert result['audio_key'] is None
    assert result['audio_analysis']['status']=='unavailable'
    assert result['transcript']['status']=='unavailable'
    proxy=tmp_path/'proxy.mp4';proxy.write_bytes(saved[result['proxy_key']])
    raw=subprocess.check_output(['ffprobe','-v','error','-show_streams','-of','json',str(proxy)])
    video=json.loads(raw)['streams'][0]
    assert float(video['start_time'])==0
    assert video['width']==160 and video['height']==240
    assert abs(float(video['duration'])-result['duration_ms']/1000)<0.05


@pytest.mark.skipif(not shutil.which('ffmpeg'), reason='FFmpeg is required for real decoder tests')
@pytest.mark.parametrize('speech_mode', ['ready', 'service_failure', 'unavailable', 'fixture'])
def test_proxy_keeps_delayed_audio_aligned(tmp_path, monkeypatch, speech_mode):
    import struct
    monkeypatch.setenv('ENABLE_TRANSCRIPTION', 'true')
    source=tmp_path/'delayed.mp4'
    subprocess.run(['ffmpeg','-v','error','-y','-f','lavfi','-i','testsrc2=size=160x240:rate=24:duration=2',
                    '-itsoffset','0.3','-f','lavfi','-i','sine=frequency=440:sample_rate=48000:duration=1.7',
                    '-c:v','libx264','-threads','1','-c:a','aac','-output_ts_offset','3',str(source)],check=True)
    original=source.read_bytes();saved={}
    class Stream:
        def __enter__(self): return self
        def __exit__(self,*_): pass
        def raise_for_status(self): pass
        def iter_bytes(self,size): yield original
    class Client:
        def __init__(self,*_,**__): pass
        def __enter__(self): return self
        def __exit__(self,*_): pass
        def stream(self,*_,**__): return Stream()
    monkeypatch.setattr(worker.httpx,'Client',Client)
    def store(path,key,token):
        saved[key]=path.read_bytes()
        return {'sha256':hashlib.sha256(saved[key]).hexdigest()}
    monkeypatch.setattr(worker,'store_file',store)
    calls=[]
    speech_result={'schema_version':1,'status':'ready','language':'en','model':'faster-whisper-tiny-int8',
                   'reason':None,'segments':[{'id':'speech-0','start_ms':350,'end_ms':1500,'text':'Synthetic transcript contract test.'}]}
    def transcribe(method, base, path, audience, **kwargs):
        assert speech_mode!='fixture', 'Fixtures must not invoke a speech model'
        assert (method,path,audience)==('POST','/v1/transcribe','speech')
        payload=kwargs['json']
        calls.append(payload)
        assert payload['media_token']=='unused'
        assert payload['duration_ms']==2000
        assert payload['audio_key'].startswith(payload['asset_id']+'/audio-')
        assert payload['audio_key'].endswith('-1.bin')
        with wave.open(io.BytesIO(saved[payload['audio_key']]), 'rb') as wav:
            assert (wav.getnchannels(),wav.getsampwidth(),wav.getframerate())==(1,2,16000)
            raw=wav.readframes(wav.getnframes())
        pcm=struct.unpack('<'+'h'*(len(raw)//2),raw)
        # Source video begins at PTS=3s and audio starts ~300ms later. WAV zero
        # must match proxy zero; its first audible samples must not shift earlier.
        assert max(abs(value) for value in pcm[:int(.2*16000)])<66
        assert max(abs(value) for value in pcm[int(.35*16000):int(.5*16000)])>1638
        assert len(pcm)<=2000*16
        if speech_mode=='service_failure':
            raise worker.httpx.ConnectError('Synthetic speech service is unavailable')
        if speech_mode=='unavailable':
            return {**speech_result,'status':'unavailable','language':None,'segments':[],
                    'reason':'model_not_prepared'}
        return speech_result
    monkeypatch.setattr(worker,'rpc',transcribe)
    result=worker.prepare({'asset_id':'00000000-0000-0000-0000-000000000001','media_token':'unused',
        'input':{'source_key':'source.bin'},'id':'00000000-0000-0000-0000-000000000002','fence':1,
        'profile_id':'fixture' if speech_mode=='fixture' else 'openrouter-frames'},threading.Event())
    assert result['has_audio'] and 250<result['audio_offset_ms']<320
    assert result['source_start_ms']==3000
    assert result['audio_analysis']['status']=='partial'
    assert result['evidence'] and result['proxy_key'] in saved
    assert len(calls)==(0 if speech_mode=='fixture' else 1)
    if speech_mode=='ready':
        assert result['transcript']==speech_result
    else:
        assert result['transcript']['status']=='unavailable'
        assert result['transcript']['segments']==[]
    if speech_mode=='fixture':
        assert result['audio_key'] is None
    else:
        assert result['audio_key']==calls[0]['audio_key']
    # Wire manifest must contain dictionaries, never unserializable model objects.
    json.dumps(result)
    proxy=tmp_path/'proxy.mp4';proxy.write_bytes(saved[result['proxy_key']])
    samples=subprocess.check_output(['ffmpeg','-v','error','-i',str(proxy),'-vn','-ac','1','-ar','48000','-f','f32le','pipe:1'])
    floats=struct.unpack('<'+'f'*(len(samples)//4),samples)
    assert max(abs(s) for s in floats[:int(.2*48000)])<0.002
    assert max(abs(s) for s in floats[int(.35*48000):int(.5*48000)])>0.05


@pytest.mark.skipif(not shutil.which('ffmpeg'), reason='FFmpeg is required for real decoder tests')
def test_long_episode_preserves_evidence_after_three_minutes(tmp_path, monkeypatch):
    """The former 360-frame ceiling silently omitted the end of longer admitted cuts."""
    source=tmp_path/'long.mp4'
    subprocess.run(['ffmpeg','-v','error','-y','-f','lavfi','-i','testsrc2=size=64x64:rate=2:duration=210',
                    '-c:v','libx264','-threads','1',str(source)],check=True)
    original=source.read_bytes()
    class Stream:
        def __enter__(self): return self
        def __exit__(self,*_): pass
        def raise_for_status(self): pass
        def iter_bytes(self,size): yield original
    class Client:
        def __init__(self,*_,**__): pass
        def __enter__(self): return self
        def __exit__(self,*_): pass
        def stream(self,*_,**__): return Stream()
    monkeypatch.setattr(worker.httpx,'Client',Client)
    monkeypatch.setattr(worker,'MAX_DURATION',240)
    monkeypatch.setattr(worker,'store_file',lambda path,key,token:{'sha256':hashlib.sha256(path.read_bytes()).hexdigest()})
    stage={'asset_id':'00000000-0000-0000-0000-000000000001','media_token':'unused',
           'input':{'source_key':'source.bin'},'id':'00000000-0000-0000-0000-000000000002','fence':1}
    result=worker.prepare(stage,threading.Event())
    times=[e['timestamp_ms'] for e in result['evidence']]
    assert result['duration_ms']==210000
    assert len(times)==420 and times[-1]==209500
    monkeypatch.setattr(orchestrator,'MAX_DURATION',240)
    orchestrator.validate_media_manifest(result,stage['asset_id'])
    with pytest.raises(HTTPException):
        orchestrator.validate_media_manifest(result,'another-asset')
    monkeypatch.setattr(orchestrator,'MAX_DURATION',180)
    with pytest.raises(HTTPException):
        orchestrator.validate_media_manifest(result,stage['asset_id'])
    assert times==sorted(set(times))
    monkeypatch.setattr(worker,'MAX_DURATION',180)
    with pytest.raises(ValueError,match='180 seconds'):
        worker.prepare(stage,threading.Event())


@pytest.mark.skipif(not shutil.which('ffmpeg'), reason='FFmpeg is required for real decoder tests')
@pytest.mark.parametrize('scene_failure', [False, True])
def test_prepare_retains_half_second_evidence_and_optional_cut_cues(tmp_path, monkeypatch, scene_failure):
    source=tmp_path/'cut.mp4'
    subprocess.run(['ffmpeg','-v','error','-y','-f','lavfi','-i','color=black:size=64x64:rate=24:duration=1.5',
                    '-f','lavfi','-i','color=white:size=64x64:rate=24:duration=1.5',
                    '-filter_complex','[0:v][1:v]concat=n=2:v=1:a=0[v]','-map','[v]',
                    '-c:v','libx264','-threads','1','-output_ts_offset','3',str(source)],check=True)
    original=source.read_bytes()
    class Stream:
        def __enter__(self): return self
        def __exit__(self,*_): pass
        def raise_for_status(self): pass
        def iter_bytes(self,size): yield original
    class Client:
        def __init__(self,*_,**__): pass
        def __enter__(self): return self
        def __exit__(self,*_): pass
        def stream(self,*_,**__): return Stream()
    monkeypatch.setattr(worker.httpx,'Client',Client)
    monkeypatch.setattr(worker,'store_file',lambda path,key,token:{'sha256':hashlib.sha256(path.read_bytes()).hexdigest()})
    original_execute=worker.execute
    def execute(command,stop,timeout=240):
        if scene_failure and command[-3:]==['-f','null','-']:
            raise ValueError('Synthetic scene detection failure')
        return original_execute(command,stop,timeout)
    monkeypatch.setattr(worker,'execute',execute)
    stage={'asset_id':'asset','media_token':'unused','input':{'source_key':'source.bin'},'id':'stage','fence':1}
    result=worker.prepare(stage,threading.Event())
    assert result['source_start_ms']==3000
    assert [frame['timestamp_ms'] for frame in result['evidence']]==[0,500,1000,1500,2000,2500]
    assert [frame['source_pts_ms'] for frame in result['evidence']]==[3000,3500,4000,4500,5000,5500]
    assert result['scene_timestamps_ms']==([] if scene_failure else [1500])
    assert result['scene_detection_status']==('unavailable' if scene_failure else 'ready')
    orchestrator.validate_media_manifest(result,'asset')
