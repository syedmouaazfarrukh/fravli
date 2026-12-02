"""Bounded transcript wire types, safe to import without inference dependencies."""
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

MAX_TRANSCRIPT_CHARS = 20_000
MAX_TRANSCRIPT_SEGMENTS = 400
MAX_TRANSCRIPT_DURATION_MS = 240_000
MODEL = 'faster-whisper-tiny-int8'


class Segment(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True)
    id: str = Field(pattern=r'^speech-[0-9]{1,3}$')
    start_ms: int = Field(ge=0, le=MAX_TRANSCRIPT_DURATION_MS)
    end_ms: int = Field(gt=0, le=MAX_TRANSCRIPT_DURATION_MS)
    text: str = Field(min_length=1, max_length=4000)

    @model_validator(mode='after')
    def valid_segment(self):
        if self.end_ms <= self.start_ms or not self.text.strip():
            raise ValueError('Transcript segment must contain text and a positive interval')
        return self


class Transcript(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True)
    schema_version: Literal[1] = 1
    status: Literal['ready', 'no_speech', 'unavailable']
    segments: list[Segment] = Field(default_factory=list, max_length=MAX_TRANSCRIPT_SEGMENTS)
    language: str | None = Field(default=None, pattern=r'^[a-z]{2,3}$')
    model: Literal['faster-whisper-tiny-int8'] = MODEL
    reason: Literal['model_not_prepared', 'transcription_timeout', 'transcription_failed',
                    'invalid_transcript', 'no_speech_detected', 'disabled', 'no_audio', 'processing_failed'] | None = None

    @model_validator(mode='after')
    def valid_result(self):
        if self.status == 'ready':
            if not self.segments or self.reason is not None or not self.language:
                raise ValueError('Ready transcripts require segments and language')
        elif self.segments:
            raise ValueError('Unavailable or silent transcripts cannot contain segments')
        elif self.status == 'no_speech' and self.reason != 'no_speech_detected':
            raise ValueError('Silent transcripts require the no-speech reason')
        elif self.status == 'unavailable' and (not self.reason or self.reason == 'no_speech_detected'):
            raise ValueError('Unavailable transcripts require a failure reason')
        if sum(len(s.text) for s in self.segments) > MAX_TRANSCRIPT_CHARS:
            raise ValueError('Transcript exceeds character limit')
        previous_end = 0
        seen = set()
        for segment in self.segments:
            if segment.start_ms < previous_end or segment.id in seen:
                raise ValueError('Transcript segments must be ordered, non-overlapping and unique')
            previous_end = segment.end_ms
            seen.add(segment.id)
        return self


def validate_transcript(raw, duration_ms: int) -> Transcript:
    if type(duration_ms) is not int or not 0 < duration_ms <= MAX_TRANSCRIPT_DURATION_MS:
        raise ValueError('Invalid source duration')
    result = Transcript.model_validate(raw)
    if any(s.end_ms > duration_ms for s in result.segments):
        raise ValueError('Transcript exceeds source duration')
    return result
