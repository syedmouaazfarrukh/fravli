"""Bounded scene cues and deterministic source-frame selection; no model inputs.

Cuts are heuristic cues, not semantic shots or proof of a defect. Uniform
coverage remains half the budget so frequent cuts cannot consume the episode.
"""
from bisect import bisect_left
import re

SAMPLER_VERSION = 'uniform-shot-balanced-v1'
SCENE_THRESHOLD = 0.25
MAX_SCENE_CUES = 481


def scene_command(source):
    """Low-resolution sequential decoder pass, leaving source PTS unchanged."""
    return ['ffmpeg', '-nostdin', '-hide_banner', '-threads', '2', '-filter_threads', '1',
            '-copyts', '-protocol_whitelist', 'file,pipe', '-format_whitelist', 'mov,matroska,webm',
            '-i', str(source), '-map', '0:v:0', '-an', '-sn', '-vf',
            f"scale=320:320:force_original_aspect_ratio=decrease,select='gt(scene,{SCENE_THRESHOLD})',showinfo",
            '-fps_mode', 'vfr', '-frames:v', str(MAX_SCENE_CUES), '-f', 'null', '-']


def scene_timestamps(stderr, source_start, duration_ms):
    """Normalize decoded scene-change PTS to the same origin as source evidence."""
    points = [round((float(value) - source_start) * 1000)
              for value in re.findall(r'\bn:\s*\d+.*?pts_time:([\d.eE+\-]+)', stderr)]
    return sorted({point for point in points if 0 < point < duration_ms})[:MAX_SCENE_CUES]


def validate_sampling_metadata(prepared):
    """Legacy manifests have no sampler metadata; new ones must be complete."""
    keys = ('sampler_version', 'scene_timestamps_ms', 'scene_detection_status')
    if not any(key in prepared for key in keys):
        return
    points = prepared.get('scene_timestamps_ms')
    status = prepared.get('scene_detection_status')
    if (prepared.get('sampler_version') != SAMPLER_VERSION
            or status not in ('ready', 'unavailable') or not isinstance(points, list)
            or len(points) > MAX_SCENE_CUES
            or any(type(point) is not int or not 0 < point < prepared['duration_ms'] for point in points)
            or points != sorted(set(points)) or (status == 'unavailable' and points)):
        raise ValueError('Invalid scene sampling metadata')


def _uniform_indices(length, count):
    if count <= 0 or length <= 0:
        return []
    count = min(count, length)
    if count == 1:
        return [0]
    return sorted({round(index * (length - 1) / (count - 1)) for index in range(count)})


def choose_evidence(evidence, limit, scene_timestamps_ms=None):
    """Select unique source frames, balancing coverage and before/after cut pairs.

    The output references existing evidence records only. This cannot recover a
    defect between extracted frames; it changes which frames reach the model.
    """
    if type(limit) is not int or limit < 1:
        raise ValueError('Evidence limit must be a positive integer')
    ordered = sorted(evidence, key=lambda item: (item['timestamp_ms'], item['id']))
    frames, seen_ids, seen_times = [], set(), set()
    for frame in ordered:
        if frame['id'] not in seen_ids and frame['timestamp_ms'] not in seen_times:
            frames.append(frame)
            seen_ids.add(frame['id'])
            seen_times.add(frame['timestamp_ms'])
    if len(frames) <= limit:
        return frames
    times = [frame['timestamp_ms'] for frame in frames]
    cuts = sorted({point for point in (scene_timestamps_ms or [])
                   if type(point) is int and times[0] < point <= times[-1]})
    if not cuts or limit < 4:
        return [frames[index] for index in _uniform_indices(len(frames), limit)]

    selected = set(_uniform_indices(len(frames), max(2, limit // 2)))
    # Spread the limited comparison pairs across the episode before considering
    # extra cuts; never let a cluster of early edits take every model slot.
    pair_budget = max(1, (limit - len(selected)) // 2)
    preferred = _uniform_indices(len(cuts), min(len(cuts), pair_budget))
    cut_order = preferred + [index for index in range(len(cuts)) if index not in preferred]
    for index in cut_order:
        after = bisect_left(times, cuts[index])
        pair = {after - 1, after}
        if len(selected | pair) <= limit:
            selected.update(pair)
        if len(selected) == limit:
            break
    # Overlapping pairs leave spare slots. Fill the largest temporal gaps.
    while len(selected) < limit:
        remaining = (index for index in range(len(frames)) if index not in selected)
        chosen = max(remaining, key=lambda index: (min(abs(times[index] - times[other]) for other in selected), -index))
        selected.add(chosen)
    return [frames[index] for index in sorted(selected)]
