"""Bounded source-frame sampling for episode detail and temporal inspection.

These are evidence extractors, not a validated lip-sync detector. Sampling targets
8 fps; actual source presentation timestamps remain authoritative for VFR media.
"""
import math
import re

TEMPORAL_FPS = 8
MAX_TEMPORAL_WINDOWS = 3
MAX_WINDOW_FRAMES = 8
MAX_DETAIL_FRAMES = 8


def _distributed(items, maximum):
    if len(items) <= maximum:
        return items
    if maximum == 1:
        return [items[len(items) // 2]]
    return [items[round(i * (len(items) - 1) / (maximum - 1))] for i in range(maximum)]


def temporal_windows(duration_ms, transcript):
    """Up to three non-overlapping one-second dialogue or uniform windows."""
    if duration_ms <= 0:
        return []
    span = min(1000, duration_ms)
    candidates = []
    if transcript.get('status') == 'ready':
        for segment in transcript.get('segments', []):
            start, end = segment.get('start_ms'), segment.get('end_ms')
            if type(start) is int and type(end) is int and 0 <= start < end <= duration_ms:
                center = (start + end) // 2
                candidates.append(max(0, min(duration_ms - span, center - span // 2)))
    reason = 'dialogue' if candidates else 'uniform_no_transcript'
    if not candidates:
        candidates = [round(i * (duration_ms - span) / 2) for i in range(3)]
    spaced = []
    for start in sorted(set(candidates)):
        if not spaced or start >= spaced[-1] + span:
            spaced.append(start)
    return [{'id': f'temporal-{index}', 'start_ms': start, 'end_ms': start + span,
             'fps': TEMPORAL_FPS, 'reason': reason}
            for index, start in enumerate(_distributed(spaced, MAX_TEMPORAL_WINDOWS))]


def temporal_command(source, output, window, source_start):
    start = source_start + window['start_ms'] / 1000
    end = source_start + window['end_ms'] / 1000
    select = (f"select='gte(t,{start:.6f})*lt(t,{end:.6f})*"
              f"(isnan(prev_selected_t)+gte(t-prev_selected_t,{1 / TEMPORAL_FPS:.6f}))',"
              "showinfo,scale=w='min(1280,iw)':h='min(1280,ih)':force_original_aspect_ratio=decrease")
    return _command(source, output, select, MAX_WINDOW_FRAMES)


def detail_targets(evidence, scene_points):
    """Endpoints plus distributed cut context; all targets already have source PTS."""
    frames = sorted(evidence, key=lambda frame: frame['timestamp_ms'])
    if not frames:
        return []
    chosen = {frames[0]['id']: frames[0], frames[-1]['id']: frames[-1]}
    for cut in _distributed(sorted(set(scene_points)), 3):
        before = [frame for frame in frames if frame['timestamp_ms'] < cut]
        after = [frame for frame in frames if frame['timestamp_ms'] >= cut]
        for frame in (before[-1] if before else None, after[0] if after else None):
            if frame:
                chosen[frame['id']] = frame
    # Fill remaining capacity with evenly distributed context (not first-frame bias).
    for frame in _distributed(frames, MAX_DETAIL_FRAMES):
        if len(chosen) == MAX_DETAIL_FRAMES:
            break
        chosen[frame['id']] = frame
    return sorted(chosen.values(), key=lambda frame: frame['timestamp_ms'])


def detail_command(source, output, targets):
    # Source PTS in the manifest is rounded to milliseconds. The small tolerance
    # maps those targets back to original decoded frames, without frame interpolation.
    terms = [f'lte(abs(t-{frame["source_pts_ms"] / 1000:.6f}),0.0006)' for frame in targets]
    select = ("select='" + '+'.join(terms) + "',showinfo,"
              "scale=w='min(1920,iw)':h='min(1920,ih)':force_original_aspect_ratio=decrease")
    return _command(source, output, select, MAX_DETAIL_FRAMES)


def _command(source, output, filters, maximum):
    return ['ffmpeg', '-nostdin', '-hide_banner', '-y', '-threads', '2', '-filter_threads', '1',
            '-copyts', '-protocol_whitelist', 'file,pipe', '-format_whitelist', 'mov,matroska,webm',
            '-i', str(source), '-map', '0:v:0', '-an', '-vf', filters, '-fps_mode', 'vfr',
            '-frames:v', str(maximum), '-q:v', '2', str(output)]


def decoded_timestamps(stderr):
    values = [float(value) for value in re.findall(r'\bn:\s*\d+.*?pts_time:([\d.eE+\-]+)', stderr)]
    if not all(math.isfinite(value) for value in values):
        raise ValueError('Decoded evidence has invalid timestamps')
    return values
