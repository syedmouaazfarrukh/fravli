"""Grounding/coverage contracts; no provider requests."""
import os
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient
from fravli import common, ai_gateway, worker


def prepared():
    return {'duration_ms':10000,'evidence':[{'id':'frame','key':'asset/frame.jpg','timestamp_ms':1000}],
            'transcript':{'schema_version':1,'status':'ready','language':'en','model':'faster-whisper-tiny-int8','reason':None,
                          'segments':[{'id':'speech-0','start_ms':2000,'end_ms':6000,'text':'The door is locked.'}]},
            'audio_analysis':{'status':'partial','reason':'Local signal checks only; listen before judging.',
                              'segments':[{'start_ms':7000,'end_ms':10000,'kind':'near_silence','description':'Near-silent audio; check whether this is intentional.'}]}}


def issue(category='story', evidence='speech-0', start=4000):
    return {'id':'finding','start_ms':start,'end_ms':start+500,'category':category,'severity':'minor',
            'description':'Check this dialogue against the earlier conversation.',
            'evidence_ids':[evidence],'verification':'baseline_unverified'}


def test_text_evidence_not_served_as_image_and_is_time_bounded():
    context=common.context_evidence(prepared())
    assert {e['kind'] for e in context}=={'transcript','audio'}
    assert all('key' not in e for e in context)
    assert common.validate_issues([issue()],prepared(),'live')[0]['start_ms']==4000
    for bad in [issue('visual_defect'), issue('audio'), issue('story','frame'), issue(start=9000)]:
        with pytest.raises(ValueError): common.validate_issues([bad],prepared(),'live')
    assert common.validate_issues([issue('audio','audio-0',8000)],prepared(),'live')
    for ids in [['speech-0','audio-0'], ['speech-0','frame']]:
        with pytest.raises(ValueError):
            common.validate_issues([{**issue(start=1000), 'evidence_ids':ids}],prepared(),'live')


def test_coverage_requires_actual_completed_story_analysis():
    def statuses(mode='live',data=None,usage=None,status='partial'):
        return {r['category']:r['status'] for r in common.review_coverage(mode,data or prepared(),usage or {},status)}
    assert statuses()['audio']=='partial' and statuses()['story']=='unsupported'
    assert statuses(usage={'story_analyzed':True})['story']=='partial'
    assert statuses(usage={'story_analyzed':True},status='failed')['story']=='unsupported'
    assert statuses(mode='fixture')['audio']=='unsupported'
    assert statuses(usage={'story_analyzed':True})['lip_sync']=='unsupported'
    assert statuses(data={'evidence':[]})['audio']=='unsupported'


def test_story_provider_uses_only_grounded_transcript_and_rejects_audio_claims():
    env={'INTERNAL_AI_TOKEN':'x'*64,'ENABLE_LIVE_AI':'true','ENABLE_OPENROUTER':'true','OPENROUTER_MODEL':'google/gemini-2.5-flash-lite'}
    body={'stage_id':'stage','review_id':'review','asset_id':'asset','worker':'worker','fence':1,
          'profile_id':'openrouter-frames','media_token':'unused','prepared':prepared()}
    image=[(prepared()['evidence'][0],'encoded')]
    with patch.dict(os.environ,env), TestClient(ai_gateway.app) as client, \
         patch.object(ai_gateway,'gather',return_value=image), \
         patch.object(ai_gateway.openrouter,'preflight',return_value={'upper_usd':'.12'}), \
         patch.object(ai_gateway,'rpc',return_value={}) as rpc, \
         patch.object(ai_gateway.openrouter,'review',return_value=([issue()],{})) as provider:
        response=client.post('/v1/analyze',json=body,headers={'Authorization':'Bearer '+'x'*64})
        assert response.status_code==200,response.text
        assert response.json()['usage']['story_analyzed'] is True
        assert 'The door is locked.' in provider.call_args.args[0]
        assert rpc.call_count==2
        for bad in [issue('audio','audio-0',8000), issue('story','invented')]:
            rpc.reset_mock();provider.return_value=([bad],{})
            response=client.post('/v1/analyze',json=body,headers={'Authorization':'Bearer '+'x'*64})
            assert response.status_code==200
            assert response.json()['issues']==[]
            assert response.json()['usage']['rejected_candidates']==1
            assert rpc.call_count==2  # actual usage settles; full reservation is retained
        body['prepared']['transcript'].update(status='unavailable',segments=[],reason='no_audio',language=None)
        provider.return_value=([issue()],{})
        response=client.post('/v1/analyze',json=body,headers={'Authorization':'Bearer '+'x'*64})
        assert response.status_code==200
        assert response.json()['issues']==[]
        assert response.json()['usage']['rejected_candidates']==1


def test_local_vision_still_excludes_transcript_and_story():
    body=ai_gateway.Analysis(stage_id='s',review_id='r',asset_id='a',worker='w',fence=1,
                            profile_id='ollama-vision',prepared=prepared(),media_token='x')
    assert not ai_gateway.story_context(body)
    assert 'The door is locked.' not in ai_gateway.prompt(body,[])


def test_worker_merges_actual_signal_observations_only_for_live_reviews():
    import threading
    stage={'id':'stage','review_id':'review','asset_id':'asset','worker':'worker','fence':1,
           'profile_id':'openrouter-frames','prepared':prepared(),'media_token':'unused'}
    with patch.object(worker,'rpc',side_effect=lambda *a,**kw:{'issues':[],'usage':{}}):
        result=worker.review(stage,threading.Event())
        assert len(result['issues'])==1 and result['issues'][0]['category']=='audio'
        stage['profile_id']='fixture'
        assert worker.review(stage,threading.Event())['issues']==[]


def test_anthropic_checks_lease_before_evidence_count_then_reserves_before_generation():
    env={'INTERNAL_AI_TOKEN':'x'*64,'ENABLE_LIVE_AI':'true','ENABLE_ANTHROPIC':'true','ANTHROPIC_MODEL':'claude-haiku-4-5-20251001'}
    body={'stage_id':'stage','review_id':'review','asset_id':'asset','worker':'worker','fence':1,
          'profile_id':'anthropic-frames','media_token':'unused','prepared':prepared()}
    events=[]
    def rpc(method,base,path,*a,**kw):
        action=path.rsplit('/',1)[-1]
        events.append(action)
        return {'owner_id':'owner','connection_id':None} if action=='credential-context' else {}
    def count(*a):events.append('count');return {'upper_usd':'.12'}
    def generate(*a):events.append('generate');return [],{}
    with patch.dict(os.environ,env), TestClient(ai_gateway.app) as client, \
         patch.object(ai_gateway,'gather',return_value=[(prepared()['evidence'][0],'encoded')]), \
         patch.object(ai_gateway,'rpc',side_effect=rpc), \
         patch.object(ai_gateway.anthropic,'preflight',side_effect=count), \
         patch.object(ai_gateway.anthropic,'review',side_effect=generate):
        response=client.post('/v1/analyze',json=body,headers={'Authorization':'Bearer '+'x'*64})
        assert response.status_code==200,response.text
        assert events==['credential-context','heartbeat','credential-context','count',
                        'reserve','credential-context','generate','settle']


def test_mixed_candidates_keep_valid_findings_and_cached_result_never_regenerates():
    body={'stage_id':'stage','review_id':'review','asset_id':'asset','worker':'worker','fence':1,
          'profile_id':'openrouter-frames','media_token':'unused','prepared':prepared()}
    image=[(prepared()['evidence'][0],'encoded')]
    with patch.object(ai_gateway,'profiles',return_value=[{'id':'openrouter-frames','available':True}]), \
         patch.object(ai_gateway,'gather',return_value=image), \
         patch.object(ai_gateway.openrouter,'preflight',return_value={'upper_usd':'.12'}), \
         patch.object(ai_gateway,'rpc',return_value={}) as rpc, \
         patch.object(ai_gateway.openrouter,'review',return_value=([issue(),issue('story','invented')],{'actual_cost_usd':'.001'})) as provider, \
         patch.dict(os.environ,{'INTERNAL_AI_TOKEN':'x'*64}), TestClient(ai_gateway.app) as client:
        headers={'Authorization':'Bearer '+'x'*64}
        r=client.post('/v1/analyze',json=body,headers=headers)
        assert r.status_code==200
        result=r.json()
        assert len(result['issues'])==1 and result['issues'][0]['evidence_ids']==['speech-0']
        assert result['usage']['rejected_candidates']==1
        assert result['usage']['actual_cost_usd']=='.001'
        provider.reset_mock();rpc.return_value={'cached':result}
        assert client.post('/v1/analyze',json=body,headers=headers).json()==result
        provider.assert_not_called()
        body['prepared']['transcript']['segments'][0]['end_ms']=20000
        rpc.reset_mock()
        assert client.post('/v1/analyze',json=body,headers=headers).status_code==422
        rpc.assert_not_called()


def test_comparison_cannot_claim_visible_change_between_identical_images():
    p=prepared();p['evidence']=[{'id':'frame-a','timestamp_ms':1000,'sha256':'same-image'},
                              {'id':'frame-b','timestamp_ms':4000,'sha256':'same-image'}]
    claim={**issue('character_consistency','frame-b',4000),'evidence_ids':['frame-a','frame-b']}
    with pytest.raises(ValueError,match='byte-identical'):
        common.validate_issues([claim],p,'live')
    p['evidence'][1]['sha256']='different-image'
    assert common.validate_issues([claim],p,'live')
