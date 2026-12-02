"""Deterministic shot-aware sampling contracts; no provider/model requests."""
import copy
import shutil
import subprocess
import threading

import pytest
from fastapi import HTTPException

from fravli import orchestrator, worker
from fravli.sampling import (MAX_SCENE_CUES, SAMPLER_VERSION, choose_evidence,
                            scene_command, scene_timestamps, validate_sampling_metadata)


def evidence(count=201):
    return [{'id':f'frame-{index:03d}', 'timestamp_ms':index*500,
             'source_pts_ms':3000+index*500, 'key':f'asset/frame-{index}.jpg'} for index in range(count)]


def test_uniform_fallback_preserves_endpoints_and_old_selection():
    frames = evidence()
    result = choose_evidence(frames, 24)
    assert len(result) == 24 and result[0] == frames[0] and result[-1] == frames[-1]
    assert result == [frames[round(index*200/23)] for index in range(24)]
    assert choose_evidence([], 24) == []
    assert choose_evidence(frames, 1) == [frames[0]]


def test_cut_pairs_and_coverage_share_budget_without_mutating_source_records():
    frames = evidence()
    original = copy.deepcopy(frames)
    cuts = [11200, 41700, 83600]
    result = choose_evidence(frames, 24, cuts)
    selected = {frame['timestamp_ms'] for frame in result}
    assert {11000,11500,41500,42000,83500,84000} <= selected
    assert len(result) == 24 and result[0] == frames[0] and result[-1] == frames[-1]
    assert [frame['timestamp_ms'] for frame in result] == sorted(selected)
    assert frames == original
    assert all(any(frame is candidate for candidate in frames) for frame in result)
    assert choose_evidence(list(reversed(frames)),24,cuts) == result
    assert len(choose_evidence(frames,48,list(range(500,100000,500)))) == 48


def test_duplicate_frames_and_cuts_are_not_sent_twice():
    frames = evidence(10)
    result = choose_evidence(frames + [frames[3], {**frames[4], 'id':'duplicate-time'}],24,[1000,1000])
    assert len(result) == 10
    assert len({frame['id'] for frame in result}) == len(result)
    assert len({frame['timestamp_ms'] for frame in result}) == len(result)
    for bad in (0,-1,True,2.5):
        with pytest.raises(ValueError):
            choose_evidence(frames,bad)


def test_sampler_metadata_legacy_fallback_and_invalid_manifests():
    baseline = {'duration_ms':100000,'proxy_key':'asset/proxy.mp4','evidence':evidence()}
    orchestrator.validate_media_manifest(baseline,'asset')
    valid = {**baseline,'sampler_version':SAMPLER_VERSION,'scene_detection_status':'ready',
             'scene_timestamps_ms':[1000,5000]}
    validate_sampling_metadata(valid)
    orchestrator.validate_media_manifest(valid,'asset')
    invalid = [
        {'sampler_version':'invented'}, {'scene_detection_status':'complete'},
        {'scene_timestamps_ms':[5000,1000]}, {'scene_timestamps_ms':[1000,1000]},
        {'scene_timestamps_ms':[True]}, {'scene_timestamps_ms':[0]},
        {'scene_timestamps_ms':[100000]}, {'scene_timestamps_ms':[1.5]},
        {'scene_timestamps_ms':list(range(1,MAX_SCENE_CUES+2))},
        {'scene_timestamps_ms':'1000'}, {'scene_detection_status':'unavailable'},
    ]
    for bad in invalid:
        with pytest.raises(HTTPException):
            orchestrator.validate_media_manifest({**valid,**bad},'asset')
    with pytest.raises(HTTPException):
        orchestrator.validate_media_manifest({**baseline,'sampler_version':SAMPLER_VERSION},'asset')
    validate_sampling_metadata({**valid,'scene_detection_status':'unavailable','scene_timestamps_ms':[]})


@pytest.mark.skipif(not shutil.which('ffmpeg'), reason='FFmpeg is required for actual scene detection')
@pytest.mark.parametrize('cut', [True,False])
def test_real_low_resolution_scene_pass_preserves_nonzero_pts(tmp_path,cut):
    source = tmp_path/'scenes.mp4'
    args = ['ffmpeg','-v','error','-y','-f','lavfi','-i','color=black:size=160x240:rate=24:duration=1.5']
    if cut:
        args += ['-f','lavfi','-i','color=white:size=160x240:rate=24:duration=1.5',
                 '-filter_complex','[0:v][1:v]concat=n=2:v=1:a=0[v]','-map','[v]']
    args += ['-c:v','libx264','-threads','1','-output_ts_offset','3',str(source)]
    subprocess.run(args,check=True)
    _, log = worker.execute(scene_command(source),threading.Event(),30)
    points = scene_timestamps(log,3.0,3000 if cut else 1500)
    assert points == ([1500] if cut else [])
    command = scene_command(source)
    assert command[command.index('-threads')+1]=='2'
    assert command[command.index('-filter_threads')+1]=='1'
    assert '-copyts' in command


def test_negative_pts_cues_are_normalized_and_output_is_bounded():
    log = '\n'.join(f'[showinfo] n: {index} pts_time:{pts}' for index,pts in enumerate([-3,-2.5,-1,0,1,1]))
    assert scene_timestamps(log,-3,4000) == [500,2000,3000]
    many = '\n'.join(f'[showinfo] n: {i} pts_time:{i/1000}' for i in range(1000))
    assert len(scene_timestamps(many,0,2000)) == MAX_SCENE_CUES
