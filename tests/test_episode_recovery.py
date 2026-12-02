"""Offline provider-fault injection; no live calls or inferred accuracy."""
import copy
import json
from unittest.mock import patch

import httpx
import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from fravli import episode, openrouter, ai_gateway
from test_episode import prepared, ratings


def document():
    return dict(issues=[], assessments=ratings(), character_tracks=[], continuity_tracks=[])


def finding():
    return dict(id='one',start_ms=1000,end_ms=1500,category='story',severity='minor',
                description='A provisional editorial observation for review.',evidence_ids=['f1'],verification='baseline_unverified')


def test_own_abstentions_satisfy_contract():
    result=episode.EpisodeResponse(issues=[],assessments=episode.default_assessments(),character_tracks=[],continuity_tracks=[])
    assert len(result.assessments)==6
    assert all(a.score is None for a in result.assessments)


def test_bad_rating_and_track_cannot_destroy_valid_finding_or_other_ratings():
    raw=document();raw['issues']=[finding()]
    raw['assessments'][0]['checks']=[]  # Reproduced old abstention mismatch.
    raw['character_tracks']=[dict(entity='character',observations='short',evidence_ids=['f0'])]
    result=episode.parse_response(json.dumps(raw))
    assert result['issues']==raw['issues']
    assert result['assessments'][0]['score'] is None
    assert all(a['score']==4 for a in result['assessments'][1:])
    assert result['character_tracks']==[]
    assert len(result['_validation']['diagnostics'])==2


def test_ambiguous_categories_and_bad_finding_withhold_related_scores():
    raw=document();raw['assessments'].append(copy.deepcopy(raw['assessments'][0]))
    raw['issues']=[{**finding(),'severity':'unsupported'}]
    result=episode.parse_response(json.dumps(raw))
    grounded=episode.validate_assessments(result['assessments'],prepared(),result['_validation']['invalid_categories'])
    assert next(a for a in grounded if a['category']=='character_consistency')['score'] is None
    assert next(a for a in grounded if a['category']=='story')['score'] is None
    assert next(a for a in grounded if a['category']=='audio')['score']==4
    assert result['_validation']['rejected_issue_count']==1


def test_duplicate_issue_ids_are_not_sent_to_verifier():
    raw=document();raw['issues']=[finding(),{**finding(),'description':'A different claim sharing the same identity.'}]
    result=episode.parse_response(json.dumps(raw))
    assert result['issues']==[]
    assert result['_validation']['rejected_issue_count']==2
    assert result['_validation']['invalid_categories']==['story']


@pytest.mark.parametrize('bad',[
    '{}','[]','{"issues":[],"issues":[]}',
    json.dumps({**document(),'unknown':'private-value'}),
    json.dumps({**document(),'issues':[finding()]*19}),
    json.dumps({**document(),'assessments':[]}),
    json.dumps(document()).replace('"score": 4','"score": NaN'),
])
def test_invalid_envelope_and_all_invalid_assessments_still_fail(bad):
    with pytest.raises(ValueError):episode.parse_response(bad)


def test_applicability_and_private_tracks_require_real_evidence():
    raw=ratings();raw[3].update(status='not_applicable',score=None,evidence_ids=[])
    assert episode.validate_assessments(raw,prepared())[3]['status']=='not_assessed'
    tracks=[dict(entity='prop',observations='A recurring visible object.',evidence_ids=refs) for refs in [['f0','f1'],['f0','unseen'],['f0','f0']]]
    assert episode.grounded_tracks(tracks,prepared())==tracks[:1]


def test_recovered_response_still_enforces_route_and_retains_usage():
    raw=document();raw['assessments'][0]['score']=99
    payload=dict(model=openrouter.MODEL,provider='Google',id='gen-owned-test',usage={'cost':'0.001','prompt_tokens':200,'completion_tokens':100},choices=[dict(finish_reason='stop',message={'content':json.dumps(raw)})])
    admission=dict(episode=True,upper_usd='.32',price_bound_usd='.3178544',excluded_providers=[])
    with patch('fravli.openrouter.httpx.Client') as client:
        connection=client.return_value.__enter__.return_value
        connection.post.return_value=httpx.Response(200,json=payload)
        result,usage=openrouter.review('test',[({'id':'f0','timestamp_ms':0},'jpeg')],episode.EpisodeResponse,admission,full_response=True,response_parser=episode.parse_response)
        assert result['assessments'][0]['score'] is None and usage['actual_cost_usd']=='0.001'
        payload['provider']='Unapproved provider'
        connection.post.return_value=httpx.Response(200,json=payload)
        with pytest.raises(HTTPException):openrouter.review('test',[({'id':'f0','timestamp_ms':0},'jpeg')],episode.EpisodeResponse,admission,full_response=True,response_parser=episode.parse_response)


def test_failed_schema_preserves_private_diagnostics_without_public_leak(caplog):
    raw={**document(),'private-field':'private-result'}
    payload=dict(model=openrouter.MODEL,provider='Google',id='gen-owned-test',usage={'cost':'0.001','prompt_tokens':200,'completion_tokens':100},choices=[dict(finish_reason='stop',message={'content':json.dumps(raw)})])
    admission=dict(episode=True,upper_usd='.32',price_bound_usd='.3178544',excluded_providers=[])
    with patch('fravli.openrouter.httpx.Client') as client,pytest.raises(HTTPException) as error:
        client.return_value.__enter__.return_value.post.return_value=httpx.Response(200,json=payload)
        openrouter.review('private-prompt',[({'id':'f0','timestamp_ms':0},'jpeg')],episode.EpisodeResponse,admission,full_response=True,response_parser=episode.parse_response)
    assert error.value.private_usage['actual_cost_usd']=='0.001'
    assert 'private-result' in error.value.private_audit['response_text']
    assert 'private-result' not in str(error.value.detail)+caplog.text
    assert 'private-field' not in str(error.value.detail)+caplog.text
    assert error.value.detail['reservation_held'] is True


def test_gateway_records_failed_call_privately_without_settlement_or_retry(monkeypatch):
    monkeypatch.setenv('INTERNAL_AI_TOKEN','a'*64)
    monkeypatch.setenv('ENABLE_VISUAL_VERIFICATION','true')
    error=openrouter.failure('provider_invalid_response','Safe validation failure.',held=True,status=502)
    error.private_usage={'actual_cost_usd':'0.001'}
    error.private_audit={'response_text':'private-completion'}
    p=prepared();order=[]
    def rpc(method,url,path,role,**kw):
        order.append(path)
        if path.endswith('record-held'):
            assert kw['json']['result']['audit']==error.private_audit
            assert kw['json']['usage']['reserved_cost_usd']=='0.44'
        return {}
    body=dict(stage_id='stage',review_id='review',asset_id='asset',worker='worker',fence=1,profile_id='openrouter-episode',media_token='none',prepared=p)
    with patch.object(ai_gateway,'profiles',return_value=[dict(id='openrouter-episode',available=True)]),patch.object(ai_gateway,'gather',return_value=[(e,'jpeg') for e in p['evidence']]),patch.object(ai_gateway,'gather_audio',return_value='wav'),patch.object(openrouter,'preflight',return_value=dict(episode=True,upper_usd='.32',price_bound_usd='.3178544',excluded_providers=[])),patch.object(ai_gateway,'rpc',side_effect=rpc),patch.object(openrouter,'review',side_effect=error) as model,TestClient(ai_gateway.app) as client:
        response=client.post('/v1/analyze',json=body,headers={'Authorization':'Bearer '+'a'*64})
    assert response.status_code==502 and 'private-completion' not in response.text
    assert model.call_count==1 and order==['/v1/calls/reserve','/v1/calls/record-held']


def test_truncated_generation_retains_cost_but_never_publishes_output():
    payload=dict(model=openrouter.MODEL,provider='Google',id='gen-truncated',usage={'cost':'0.001','prompt_tokens':200,'completion_tokens':8192},choices=[dict(finish_reason='length',message={'content':'{"issues":['})])
    admission=dict(episode=True,upper_usd='.32',price_bound_usd='.3178544',excluded_providers=[])
    with patch('fravli.openrouter.httpx.Client') as client,pytest.raises(HTTPException) as error:
        client.return_value.__enter__.return_value.post.return_value=httpx.Response(200,json=payload)
        openrouter.review('test',[({'id':'f0','timestamp_ms':0},'jpeg')],episode.EpisodeResponse,admission,full_response=True,response_parser=episode.parse_response)
    assert error.value.private_usage['actual_cost_usd']=='0.001'
    assert error.value.private_audit['validation_stage']=='output_completion'
    assert error.value.detail['reservation_held'] is True


def test_schema_abstention_explanation_is_not_rewritten_as_rejected_finding():
    raw=document();raw['assessments'][0]['checks']=[]
    result=episode.parse_response(json.dumps(raw))
    final=episode.validate_assessments(result['assessments'],prepared(),result['_validation']['invalid_categories'])
    assert 'valid assessment' in final[0]['rationale']
    assert 'related finding' not in final[0]['rationale']


def test_audio_fetch_rejects_truncated_pcm_or_false_declared_span():
    import io,wave
    stream=io.BytesIO()
    with wave.open(stream,'wb') as wav:
        wav.setnchannels(1);wav.setsampwidth(2);wav.setframerate(16000);wav.writeframes(b'\0\0'*16000)
    pcm=stream.getvalue()
    body=ai_gateway.Analysis(stage_id='stage',review_id='review',asset_id='asset',worker='worker',fence=1,profile_id='openrouter-episode',media_token='none',prepared={**prepared(),'audio_duration_ms':1000})
    class Response:
        def __init__(self,data):self.data=data
        def __enter__(self):return self
        def __exit__(self,*args):pass
        def raise_for_status(self):pass
        def iter_bytes(self,*args):yield self.data
    with patch.object(ai_gateway.httpx,'Client') as client:
        connection=client.return_value.__enter__.return_value
        connection.stream.return_value=Response(pcm)
        assert ai_gateway.gather_audio(body)
        body.prepared['audio_duration_ms']=5000
        with pytest.raises(HTTPException):ai_gateway.gather_audio(body)
        body.prepared['audio_duration_ms']=1000
        connection.stream.return_value=Response(pcm[:-100])
        with pytest.raises(HTTPException):ai_gateway.gather_audio(body)


def test_comparison_localizes_later_revealing_moment_not_reference():
    from fravli.common import validate_issues
    p=prepared()
    row={**finding(),'category':'character_consistency','evidence_ids':['f0','f4'],'start_ms':0,'end_ms':0}
    with pytest.raises(ValueError):validate_issues([row],p,'live')
    row.update(start_ms=4000,end_ms=4000)
    assert validate_issues([row],p,'live')


def test_partially_recovered_raw_text_stays_only_in_private_settled_audit(monkeypatch):
    monkeypatch.setenv('INTERNAL_AI_TOKEN','a'*64)
    monkeypatch.setenv('ENABLE_VISUAL_VERIFICATION','true')
    raw=document();raw['assessments'][0]['checks']=['private-marker-'+'x'*500]
    parsed=episode.parse_response(json.dumps(raw));saved=[];p=prepared()
    def rpc(method,url,path,role,**kw):
        if path.endswith('/settle'):saved.append(kw['json'])
        return {}
    body=dict(stage_id='stage',review_id='review',asset_id='asset',worker='worker',fence=1,profile_id='openrouter-episode',media_token='none',prepared=p)
    with patch.object(ai_gateway,'profiles',return_value=[dict(id='openrouter-episode',available=True)]),patch.object(ai_gateway,'gather',return_value=[(e,'jpeg') for e in p['evidence']]),patch.object(ai_gateway,'gather_audio',return_value='wav'),patch.object(openrouter,'preflight',return_value=dict(episode=True,upper_usd='.32',price_bound_usd='.3178544',excluded_providers=[])),patch.object(ai_gateway,'rpc',side_effect=rpc),patch.object(openrouter,'review',return_value=(parsed,{'actual_cost_usd':'.001'})),TestClient(ai_gateway.app) as client:
        response=client.post('/v1/analyze',json=body,headers={'Authorization':'Bearer '+'a'*64})
    assert response.status_code==200
    assert 'private-marker' not in response.text and '_raw_response_text' not in response.text
    assert 'private-marker' in saved[0]['result']['audit']['episode_document']['_raw_response_text']
    assert '_raw_response_text' not in json.dumps(saved[0]['usage'])
