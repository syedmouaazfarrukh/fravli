"""Bounded, local signal observations on source-aligned PCM audio.

These heuristics identify moments to listen to, not editorial defects. They do
not transcribe speech, judge clarity, compare voices, or measure lip sync.
"""
from array import array
from pathlib import Path
import sys
from typing import Literal
import wave

from pydantic import BaseModel, ConfigDict, Field, model_validator

SAMPLE_RATE = 16000
MAX_DURATION_MS = 240000
MAX_WAV_BYTES = 8 * 1024 * 1024
WINDOW_SAMPLES = 320  # 20 ms; reported boundaries are window-localized.
SILENCE_MIN_MS = 2000
CLIPPING_MIN_MS = 100
SILENCE_MEAN_SQUARE = (32768 * 10 ** (-50 / 20)) ** 2
CLIPPING_AMPLITUDE = 32760
MAX_SEGMENTS = 30


class AudioSegment(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True)
    start_ms: int = Field(ge=0, le=MAX_DURATION_MS)
    end_ms: int = Field(gt=0, le=MAX_DURATION_MS)
    kind: Literal['near_silence', 'clipping']
    description: str = Field(min_length=10, max_length=700)

    @model_validator(mode='after')
    def ordered_interval(self):
        if self.end_ms <= self.start_ms:
            raise ValueError('Audio observation must have a positive interval')
        return self


class AudioAnalysis(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True)
    schema_version: Literal[1] = 1
    status: Literal['partial', 'unavailable']
    reason: str = Field(min_length=10, max_length=1000)
    duration_ms: int = Field(gt=0, le=MAX_DURATION_MS)
    segments: list[AudioSegment] = Field(max_length=MAX_SEGMENTS)

    @model_validator(mode='after')
    def bounded_intervals(self):
        if self.status == 'unavailable' and self.segments:
            raise ValueError('Unavailable audio cannot contain observations')
        if any(segment.end_ms > self.duration_ms for segment in self.segments):
            raise ValueError('Audio observation is outside the source timeline')
        if any(a.start_ms > b.start_ms for a, b in zip(self.segments, self.segments[1:])):
            raise ValueError('Audio observations must be ordered by source time')
        return self


def analyze_wav(path, duration_ms) -> dict:
    """Inspect mono, 16-bit, 16 kHz PCM whose first sample is proxy time zero.

    The caller must align audio to the video origin before extraction. No audio
    is synthesized or inferred beyond the decoded WAV. At most four minutes are
    read in 20 ms windows; only the first 30 observations are returned.
    """
    if type(duration_ms) is not int or not 0 < duration_ms <= MAX_DURATION_MS:
        raise ValueError('Audio duration must be an integer between 1 and 240000 ms')
    segments = []
    active = {'near_silence': None, 'clipping': None}
    descriptions = {
        'near_silence': 'Near-silent audio for at least 2 seconds. Listen to confirm whether this pause is intentional; silence alone is not a defect.',
        'clipping': 'Sustained samples near the digital amplitude limit. Listen for possible clipping; loud or intentionally distorted audio can also trigger this check.',
    }

    def finish(kind, end_sample):
        start = active[kind]
        if start is None:
            return
        active[kind] = None
        minimum_ms = SILENCE_MIN_MS if kind == 'near_silence' else CLIPPING_MIN_MS
        if (end_sample - start) * 1000 >= minimum_ms * SAMPLE_RATE:
            segments.append({
                'start_ms': start * 1000 // SAMPLE_RATE,
                'end_ms': min(duration_ms, end_sample * 1000 // SAMPLE_RATE),
                'kind': kind, 'description': descriptions[kind],
            })

    try:
        source = Path(path)
        if source.stat().st_size > MAX_WAV_BYTES:
            raise ValueError('Audio WAV exceeds the bounded input size')
        with wave.open(str(source), 'rb') as wav:
            if (wav.getnchannels(), wav.getsampwidth(), wav.getframerate(), wav.getcomptype()) != (1, 2, SAMPLE_RATE, 'NONE'):
                raise ValueError('Audio checks require mono 16-bit 16000 Hz PCM WAV')
            declared_frames = wav.getnframes()
            if not 0 < declared_frames <= SAMPLE_RATE * MAX_DURATION_MS // 1000:
                raise ValueError('Audio WAV must contain no more than 240 seconds')
            remaining = min(declared_frames, duration_ms * SAMPLE_RATE // 1000)
            offset = 0
            while remaining:
                count = min(WINDOW_SAMPLES, remaining)
                raw = wav.readframes(count)
                if len(raw) != count * 2:
                    raise ValueError('Audio WAV has incomplete PCM data')
                samples = array('h', raw)
                if sys.byteorder != 'little':
                    samples.byteswap()
                near_silence = sum(value * value for value in samples) <= SILENCE_MEAN_SQUARE * count
                clipping = sum(abs(value) >= CLIPPING_AMPLITUDE for value in samples) * 100 >= count
                for kind, detected in (('near_silence', near_silence), ('clipping', clipping)):
                    if detected and active[kind] is None:
                        active[kind] = offset
                    elif not detected:
                        finish(kind, offset)
                offset += count
                remaining -= count
            for kind in active:
                finish(kind, offset)
    except (OSError, EOFError, wave.Error):
        raise ValueError('Audio WAV could not be read as PCM data') from None

    segments.sort(key=lambda segment: (segment['start_ms'], segment['kind']))
    reason = ('Local signal checks only: near-silence and possible digital clipping, localized in 20 ms windows. '
              'No speech clarity, voice consistency, story, or lip-sync analysis; observations need listening review.')
    # Video duration is rounded to integer milliseconds; PCM ends on a sample.
    # Do not present sub-millisecond rounding as an unchecked audio tail.
    if duration_ms * SAMPLE_RATE // 1000 - offset > SAMPLE_RATE // 1000:
        reason += ' Decoded audio ends before the video; the remaining timeline was not checked.'
    if len(segments) > MAX_SEGMENTS:
        reason += ' Only the first 30 observations are shown.'
    return AudioAnalysis(status='partial', reason=reason, duration_ms=duration_ms,
                         segments=segments[:MAX_SEGMENTS]).model_dump()
