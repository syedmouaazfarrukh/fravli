"""Decoded audio provenance bounds audiovisual claims; no model/network calls."""
import io
import shutil
import subprocess
import threading
import wave

import pytest

from fravli import worker
from fravli.common import context_evidence, validate_issues


def prepared(audio_duration=1500):
    return {'duration_ms':5000, 'episode_evidence_version':1,
            'audio_key':'asset/audio.bin', 'audio_duration_ms':audio_duration,
            'evidence':[], 'temporal_evidence':[
                {'id':f'd{i}', 'timestamp_ms':1000+125*i, 'window_id':'w1'} for i in range(8)],
            'temporal_windows':[{'id':'w1','start_ms':1000,'end_ms':2000}]}


def issue(category='audio', start=1000, end=1400):
    return {'id':'claim', 'category':category, 'severity':'minor', 'start_ms':start,
            'end_ms':end, 'description':'Inspect this possible audio timing defect.',
            'evidence_ids':['audio-source']+([f'd{i}' for i in range(4)] if category=='lip_sync' else [])}


@pytest.mark.parametrize('duration',[None,True,0,-1,5001,1.5,'1500'])
def test_missing_or_invalid_audio_provenance_never_implies_full_video(duration):
    p=prepared(duration)
    assert not any(e['id']=='audio-source' for e in context_evidence(p))
    with pytest.raises(ValueError):
        validate_issues([issue()],p,'live')


@pytest.mark.parametrize('category',['audio','lip_sync'])
def test_episode_audio_claims_cannot_reach_unheard_tail(category):
    p=prepared()
    assert next(e for e in context_evidence(p) if e['id']=='audio-source')['end_ms']==1500
    assert validate_issues([issue(category)],p,'live')
    for start,end in [(1400,1501),(1500,1500),(3000,3500)]:
        with pytest.raises(ValueError):
            validate_issues([issue(category,start,end)],p,'live')


def test_dense_images_after_audio_end_do_not_satisfy_sync_evidence():
    p=prepared(1300)
    # Three heard source moments plus a fourth image after audio ends is insufficient.
    with pytest.raises(ValueError):
        validate_issues([issue('lip_sync',1000,1200)],p,'live')


def test_existing_signal_only_audio_profile_keeps_its_contract():
    p={'duration_ms':5000, 'evidence':[], 'audio_analysis':{'segments':[
        {'start_ms':1000,'end_ms':2000,'description':'Near-silent audio; listen before acting.'}]}}
    candidate=issue();candidate['evidence_ids']=['audio-0']
    assert validate_issues([candidate],p,'live')


@pytest.mark.skipif(not shutil.which('ffmpeg'), reason='FFmpeg required for media preparation')
@pytest.mark.parametrize('audio_seconds',[None,0.5,2])
def test_worker_persists_actual_decoded_duration_without_transcription(tmp_path,monkeypatch,audio_seconds):
    source=tmp_path/'input.mp4'
    command=['ffmpeg','-v','error','-y','-f','lavfi','-i','testsrc2=size=160x240:rate=24:duration=2']
    if audio_seconds is not None:
        command+=['-f','lavfi','-i',f'sine=frequency=440:duration={audio_seconds}','-c:a','aac']
    subprocess.run(command+['-c:v','libx264','-threads','1',str(source)],check=True)
    payload=source.read_bytes()
    class Response:
        def __enter__(self):return self
        def __exit__(self,*args):pass
        def raise_for_status(self):pass
        def iter_bytes(self,size):yield payload
    class Client:
        def __init__(self,*args,**kwargs):pass
        def __enter__(self):return self
        def __exit__(self,*args):pass
        def stream(self,*args,**kwargs):return Response()
    stored={}
    def store(path,key,token):
        stored[key]=path.read_bytes()
        return {'sha256':'a'*64}
    monkeypatch.setattr(worker.httpx,'Client',Client)
    monkeypatch.setattr(worker,'store_file',store)
    monkeypatch.setenv('ENABLE_TRANSCRIPTION','false')
    monkeypatch.setattr(worker,'rpc',lambda *args,**kwargs:pytest.fail('No ASR call expected'))
    result=worker.prepare({'asset_id':'asset','media_token':'private-token','id':'stage','fence':1,
        'profile_id':'openrouter-episode','input':{'source_key':'asset/source.bin'}},threading.Event())
    if audio_seconds is None:
        assert result['audio_key'] is None and result['audio_duration_ms'] is None
        return
    with wave.open(io.BytesIO(stored[result['audio_key']]),'rb') as wav:
        expected=min(result['duration_ms'],wav.getnframes()*1000//wav.getframerate())
    assert result['audio_duration_ms']==expected
    assert result['transcript']['status']=='unavailable'
    if audio_seconds<2:
        assert 400<expected<700 and expected<result['duration_ms']
    else:
        assert expected==result['duration_ms']
