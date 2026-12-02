"""Episode contract tests: evidence/ratings are not quality validation."""
import copy
import json
from decimal import Decimal
from unittest.mock import patch

import httpx
import pytest
from fastapi.testclient import TestClient
from fravli import episode, openrouter, ai_gateway
from fravli.common import validate_issues, review_coverage
from test_openrouter import catalog


def prepared():
    frames=[dict(id=f'f{i}',key=f'asset/f{i}.jpg',timestamp_ms=i*1000,sha256=str(i)*64) for i in range(5)]
    dense=[dict(id=f'd{i}',key=f'asset/d{i}.jpg',timestamp_ms=1000+i*125,window_id='w1') for i in range(8)]
    return dict(duration_ms=5000, evidence=frames, temporal_evidence=dense,detail_evidence=[],
                temporal_windows=[dict(id='w1',start_ms=1000,end_ms=2000,fps=8,reason='dialogue')],
                temporal_status='ready',detail_status='unavailable',episode_evidence_version=1,
                audio_key='asset/audio.bin',audio_duration_ms=5000,has_audio=True)


def ratings():
    result=episode.default_assessments()
    for r in result:
        r.update(status='assessed',score=4,rationale='Inspect this observed evidence before acting.',checks=['Explicit category check.'],
                 evidence_ids=['f0','f1'] if r['category'] not in {'audio','lip_sync'} else ['audio-source'] if r['category']=='audio' else ['audio-source','d0','d1','d2','d3'])
    return result


def test_manifest_cross_asset_duplicates_and_window_bounds():
    original=prepared()
    episode.validate_manifest(original,'asset')
    for mutate in [lambda d:d['temporal_evidence'][0].update(key='other/d0.jpg'),
                   lambda d:d['temporal_evidence'][0].update(id='f0'),
                   lambda d:d['temporal_evidence'][0].update(timestamp_ms=4000),
                   lambda d:d.update(temporal_status='unavailable'),
                   lambda d:d['temporal_windows'][0].update(end_ms=3000)]:
        d=copy.deepcopy(original); mutate(d)
        with pytest.raises(ValueError): episode.validate_manifest(d,'asset')


def test_ratings_require_evidence_not_issue_count_and_old_runs_unrated():
    values=episode.validate_assessments(ratings(),prepared())
    assert all(v['score']==4 for v in values)
    values=episode.validate_assessments(ratings(),prepared(),{'continuity'})
    assert next(v for v in values if v['category']=='continuity')['score'] is None
    assert all(v['score'] is None for v in episode.public_assessments('live',{},'completed'))
    assert all(v['score'] is None for v in episode.public_assessments('fixture',{'assessments':values,'rating_rubric_version':episode.RUBRIC_VERSION},'partial'))
    p=prepared();p['audio_key']=None
    values=episode.validate_assessments(ratings(),p)
    assert all(v['score'] is None for v in values if v['category'] in {'lip_sync','audio'})
    for value in [True,0,6,2.5]:
        bad=ratings()[0];bad['score']=value
        with pytest.raises(ValueError):episode.Assessment.model_validate(bad)


def test_max_limitations_round_trip_and_unsent_evidence():
    values=ratings()
    values[0]['limitations']=['Limitation '+str(i) for i in range(5)]
    values[1]['evidence_ids']=['unseen']
    result=episode.validate_assessments(values,prepared())
    assert len(result[0]['limitations'])==5
    assert result[1]['score'] is None
    assert episode.public_assessments('live',{'assessments':result,'rating_rubric_version':episode.RUBRIC_VERSION},'partial')==result


def test_lip_sync_requires_four_distinct_frames_in_claimed_window():
    p=prepared()
    issue=dict(id='lip',start_ms=1000,end_ms=1500,category='lip_sync',severity='minor',description='Possible speech and mouth timing discrepancy; inspect this window.',evidence_ids=['audio-source','d0','d1','d2','d3'])
    assert len(validate_issues([issue],p,'live'))==1
    bad={**issue,'evidence_ids':['audio-source','d0','d0','d0','d0']}
    with pytest.raises(ValueError):validate_issues([bad],p,'live')
    p['temporal_windows'].append(dict(id='w2',start_ms=3000,end_ms=4000,fps=8,reason='dialogue'))
    p['temporal_evidence'].append(dict(id='later',key='asset/later.jpg',timestamp_ms=3000,window_id='w2'))
    bad={**issue,'start_ms':3000,'end_ms':3500,'evidence_ids':issue['evidence_ids']+['later']}
    with pytest.raises(ValueError):validate_issues([bad],p,'live')


def test_story_without_transcript_needs_source_localization():
    p=prepared()
    issue=dict(id='story',start_ms=1000,end_ms=1500,category='story',severity='minor',description='The opening withholds a clear question; consider clarifying the stakes.',evidence_ids=['f1'])
    assert validate_issues([issue],p,'live')
    p.pop('episode_evidence_version')
    with pytest.raises(ValueError):validate_issues([issue],p,'live')


def test_audio_price_bound_covers_full_context_and_output():
    payload=catalog();payload['data']['architecture']['input_modalities'].append('audio')
    upper,_=openrouter.validate_catalog(payload,episode=True)
    assert upper==Decimal('0.3178544') and upper<Decimal('.32')
    payload['data']['architecture']['input_modalities'].remove('audio')
    with pytest.raises(ValueError):openrouter.validate_catalog(payload,episode=True)


def test_adapter_sends_audio_and_full_schema_without_tools_or_fallbacks():
    document=dict(issues=[],assessments=ratings(),character_tracks=[],continuity_tracks=[])
    payload=dict(model=openrouter.MODEL,provider='Google',choices=[dict(finish_reason='stop',message={'content':json.dumps(document)})])
    admission=dict(episode=True,upper_usd='.32',price_bound_usd='.3178544',excluded_providers=[])
    with patch('fravli.openrouter.httpx.Client') as client:
        client.return_value.__enter__.return_value.post.return_value=httpx.Response(200,json=payload)
        result,_=openrouter.review('test',[({'id':'f0','timestamp_ms':0},'jpeg')],episode.EpisodeResponse,admission,audio='wav',full_response=True)
        body=client.return_value.__enter__.return_value.post.call_args.kwargs['json']
    assert result==document
    assert body['messages'][0]['content'][-1]=={'type':'input_audio','input_audio':{'data':'wav','format':'wav'}}
    assert body['max_tokens']==8192 and body['provider']['allow_fallbacks'] is False
    assert 'tools' not in body


def test_episode_admission_cache_and_conservative_reservation(monkeypatch):
    monkeypatch.setenv('INTERNAL_AI_TOKEN','a'*64)
    monkeypatch.setenv('ENABLE_VISUAL_VERIFICATION','true')
    p=prepared();document=dict(issues=[],assessments=ratings(),character_tracks=[],continuity_tracks=[])
    body=dict(stage_id='stage',review_id='review',asset_id='asset',worker='worker',fence=1,profile_id='openrouter-episode',media_token='none',prepared=p)
    order=[]
    def rpc(method,url,path,role,**kw):
        order.append(path)
        if path.endswith('/reserve'):assert kw['json']['upper_usd']=='0.44'
        return {}
    with patch.object(ai_gateway,'profiles',return_value=[dict(id='openrouter-episode',available=True)]),patch.object(ai_gateway,'gather',return_value=[(e,'jpeg') for e in p['evidence']+p['temporal_evidence']]),patch.object(ai_gateway,'gather_audio',return_value='wav'),patch.object(openrouter,'preflight',return_value=dict(episode=True,upper_usd='.32',price_bound_usd='.3178544',excluded_providers=[])),patch.object(ai_gateway,'rpc',side_effect=rpc),patch.object(openrouter,'review',return_value=(document,{})) as model,TestClient(ai_gateway.app) as client:
        response=client.post('/v1/analyze',json=body,headers={'Authorization':'Bearer '+'a'*64})
        assert response.status_code==200,response.text
        assert response.json()['usage']['episode_review'] is True
        assert response.json()['usage']['reserved_cost_usd']=='0.44'
        assert model.call_count==1
        assert order==['/v1/calls/reserve','/v1/calls/settle']
        with patch.object(ai_gateway,'rpc',return_value={'cached':response.json()}):
            cached=client.post('/v1/analyze',json=body,headers={'Authorization':'Bearer '+'a'*64})
            assert cached.json()==response.json() and model.call_count==1


def test_coverage_never_claims_full_or_validated():
    rows=review_coverage('live',prepared(),dict(episode_review=True,audio_analyzed=True),'partial')
    assert all(r['status']=='partial' for r in rows)
    assert 'Experimental' in next(r['reason'] for r in rows if r['category']=='lip_sync')


def test_detail_context_same_moment_cannot_claim_change():
    p=prepared();p['detail_evidence']=[dict(id='detail',key='asset/detail.jpg',timestamp_ms=0,source_evidence_id='f0',sha256='different')]
    issue=dict(id='change',start_ms=0,end_ms=0,category='continuity',severity='minor',description='An alleged prop change at the same instant.',evidence_ids=['f0','detail'])
    with pytest.raises(ValueError):validate_issues([issue],p,'live')
    r=ratings();r[1]['evidence_ids']=['f0','detail']
    assert episode.validate_assessments(r,p)[1]['score'] is None


def test_schema_diagnostics_do_not_log_model_text_or_unknown_fields(caplog):
    document=dict(issues=[],assessments=ratings(),character_tracks=[],continuity_tracks=[])
    document['private-model-text']='private-input-value'
    document['assessments'][0]['score']=99
    payload=dict(model=openrouter.MODEL,provider='Google',choices=[dict(finish_reason='stop',message={'content':json.dumps(document)})])
    admission=dict(episode=True,upper_usd='.32',price_bound_usd='.3178544',excluded_providers=[])
    from fastapi import HTTPException
    with patch('fravli.openrouter.httpx.Client') as client, pytest.raises(HTTPException):
        client.return_value.__enter__.return_value.post.return_value=httpx.Response(200,json=payload)
        openrouter.review('private-prompt',[({'id':'f0','timestamp_ms':0},'private-image')],episode.EpisodeResponse,admission,audio='private-audio',full_response=True)
    assert 'less_than_equal' in caplog.text and 'score' in caplog.text
    assert '<field>' in caplog.text
    assert not any(x in caplog.text for x in ('private-model-text','private-input-value','private-prompt','private-image','private-audio'))
