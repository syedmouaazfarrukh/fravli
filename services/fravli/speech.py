"""Optional CPU speech service. Each inference runs in a short-lived child process.

Runtime never downloads models. `python -m fravli.speech prepare` is an explicit,
operator-only, pinned model download. No provider keys are needed by this service.
"""
import json
import math
import os
import re
import subprocess
import sys
import tempfile
import threading
import time
import wave
from pathlib import Path
from uuid import UUID

import httpx
from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field, model_validator

from .common import authorize
from .transcript import (MAX_TRANSCRIPT_CHARS, MAX_TRANSCRIPT_DURATION_MS,
                         MAX_TRANSCRIPT_SEGMENTS, Transcript, validate_transcript)

app = FastAPI(title='Fravli isolated speech', docs_url=None, redoc_url=None)
# No client-provided URL, configurable host, redirect, or proxy can receive capabilities.
MEDIA_URL = 'http://media-store:8000/v1/objects/'
MODEL_DIR = Path('/models/tiny')
MODEL_REPO = 'Systran/faster-whisper-tiny'
MODEL_REVISION = 'd90ca5fe260221311c53c58e660288d3deb8d356'
MODEL_FILES = ('config.json', 'model.bin', 'tokenizer.json', 'vocabulary.txt')
MAX_AUDIO_BYTES = 8 * 1024 * 1024
TIMEOUT_SECONDS = 120
MAX_RESULT_BYTES = 160_000
IN_FLIGHT = threading.Lock()


class TranscribeRequest(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True)
    asset_id: str
    audio_key: str = Field(max_length=140)
    media_token: str = Field(min_length=1, max_length=2048, repr=False, pattern=r'^[A-Za-z0-9_.-]+$')
    duration_ms: int = Field(gt=0, le=MAX_TRANSCRIPT_DURATION_MS)

    @model_validator(mode='after')
    def scoped_key(self):
        if str(UUID(self.asset_id)) != self.asset_id:
            raise ValueError('Asset ID must be canonical UUID')
        if not re.fullmatch(re.escape(self.asset_id) + r'/[A-Za-z0-9_-]{1,90}\.(?:wav|bin)', self.audio_key):
            raise ValueError('Audio key must belong to this asset')
        return self


def model_prepared():
    return all((MODEL_DIR / name).is_file() for name in MODEL_FILES)


@app.get('/health/live')
def live():
    return {'status': 'ok'}


@app.get('/health/ready')
def ready():
    # Optional capability availability is distinct from service liveness.
    return {'status': 'ok', 'model_ready': model_prepared()}


def fetch_audio(payload: TranscribeRequest, destination: Path):
    count = 0
    deadline = time.monotonic() + 30
    try:
        with httpx.Client(timeout=httpx.Timeout(5, connect=5), trust_env=False, follow_redirects=False) as client:
            with client.stream('GET', MEDIA_URL + payload.audio_key,
                               headers={'Authorization': 'Bearer ' + payload.media_token}) as response:
                if response.status_code != 200:
                    raise HTTPException(422, 'Prepared audio could not be read')
                declared = response.headers.get('content-length')
                if declared and (not declared.isdecimal() or int(declared) > MAX_AUDIO_BYTES):
                    raise HTTPException(413, 'Prepared audio exceeds byte limit')
                with destination.open('wb') as output:
                    for chunk in response.iter_bytes(65536):
                        if time.monotonic() > deadline:
                            raise HTTPException(503, 'Prepared audio download exceeded its time limit')
                        count += len(chunk)
                        if count > MAX_AUDIO_BYTES:
                            raise HTTPException(413, 'Prepared audio exceeds byte limit')
                        output.write(chunk)
    except httpx.HTTPError:
        raise HTTPException(503, 'Prepared audio is temporarily unavailable') from None
    if count == 0:
        raise HTTPException(422, 'Prepared audio is empty')


def validate_audio(path: Path, duration_ms: int):
    """Accept only decoded PCM, never let a media parser infer arbitrary codecs."""
    try:
        if path.stat().st_size > MAX_AUDIO_BYTES:
            raise ValueError()
        with wave.open(str(path), 'rb') as audio:
            if (audio.getnchannels(), audio.getsampwidth(), audio.getframerate(), audio.getcomptype()) != (1, 2, 16000, 'NONE'):
                raise ValueError()
            frames = audio.getnframes()
            actual_ms = frames * 1000 / 16000
            if not frames or actual_ms > duration_ms + 50 or actual_ms > MAX_TRANSCRIPT_DURATION_MS:
                raise ValueError()
            # Detect truncated or dishonest data chunks before the model sees the file.
            if len(audio.readframes(frames)) != frames * 2:
                raise ValueError()
    except (OSError, EOFError, wave.Error, ValueError):
        raise HTTPException(422, 'Prepared audio must be complete 16 kHz mono PCM WAV within the video duration') from None


def unavailable(reason):
    return Transcript(status='unavailable', reason=reason).model_dump()


def run_transcription(audio: Path, duration_ms: int, directory: Path):
    result_path = directory / 'transcript.json'
    # Parent captures neither stderr nor arbitrary stdout; only the bounded result file is read.
    child_env = {name: os.environ[name] for name in ('PATH', 'PYTHONPATH', 'LANG') if name in os.environ}
    child_env.update({'HF_HUB_OFFLINE': '1', 'TRANSFORMERS_OFFLINE': '1', 'OMP_NUM_THREADS': '1',
                      'OPENBLAS_NUM_THREADS': '1', 'MKL_NUM_THREADS': '1', 'TOKENIZERS_PARALLELISM': 'false'})
    try:
        completed = subprocess.run([sys.executable, '-m', 'fravli.speech', 'infer', str(audio),
                                    str(duration_ms), str(result_path)], env=child_env,
                                   timeout=TIMEOUT_SECONDS, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                   check=False)
        if completed.returncode != 0:
            return unavailable('transcription_failed')
        if not result_path.is_file() or result_path.stat().st_size > MAX_RESULT_BYTES:
            return unavailable('invalid_transcript')
        return validate_transcript(json.loads(result_path.read_text()), duration_ms).model_dump()
    except subprocess.TimeoutExpired:
        # subprocess.run kills and waits for the child before returning this exception.
        return unavailable('transcription_timeout')
    except (OSError, ValueError, UnicodeError):
        return unavailable('invalid_transcript')


@app.post('/v1/transcribe')
def transcribe(payload: TranscribeRequest, request: Request):
    authorize(request, 'speech')
    if not IN_FLIGHT.acquire(blocking=False):
        raise HTTPException(503, 'Speech analysis is busy; visual review can continue')
    try:
        if not model_prepared():
            return unavailable('model_not_prepared')
        with tempfile.TemporaryDirectory(prefix='fravli-speech-') as name:
            directory = Path(name)
            audio = directory / 'audio.wav'
            fetch_audio(payload, audio)
            validate_audio(audio, payload.duration_ms)
            return run_transcription(audio, payload.duration_ms, directory)
    finally:
        IN_FLIGHT.release()


def infer(audio: Path, duration_ms: int):
    """Imports the model only inside the child; process exit frees all its memory."""
    from faster_whisper import WhisperModel

    model = WhisperModel(str(MODEL_DIR), device='cpu', compute_type='int8', cpu_threads=1,
                         num_workers=1, local_files_only=True)
    segments, info = model.transcribe(str(audio), beam_size=1, best_of=1, temperature=0,
                                     condition_on_previous_text=False, vad_filter=True,
                                     word_timestamps=False)
    result = []
    characters = 0
    for segment in segments:
        if not math.isfinite(segment.start) or not math.isfinite(segment.end):
            raise ValueError('Invalid speech timestamp')
        text = segment.text.strip()
        if not text:
            continue
        characters += len(text)
        if len(result) >= MAX_TRANSCRIPT_SEGMENTS or characters > MAX_TRANSCRIPT_CHARS:
            raise ValueError('Transcript exceeds limits')
        result.append({'id': f'speech-{len(result)}', 'start_ms': round(segment.start * 1000),
                       'end_ms': round(segment.end * 1000), 'text': text})
    payload = {'status': 'ready' if result else 'no_speech', 'segments': result,
               'language': info.language if result else None,
               'reason': None if result else 'no_speech_detected'}
    return validate_transcript(payload, duration_ms).model_dump()


def prepare():
    from huggingface_hub import snapshot_download

    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    snapshot_download(MODEL_REPO, revision=MODEL_REVISION, local_dir=str(MODEL_DIR),
                      allow_patterns=list(MODEL_FILES))
    if not model_prepared():
        raise RuntimeError('Model preparation incomplete')
    print('Prepared pinned tiny speech model; no transcription was performed.')


if __name__ == '__main__':
    if sys.argv[1:] == ['prepare']:
        prepare()
    elif len(sys.argv) == 5 and sys.argv[1] == 'infer':
        # Restrict result-file growth even if a future implementation fails its own bounds.
        import resource
        resource.setrlimit(resource.RLIMIT_FSIZE, (MAX_RESULT_BYTES, MAX_RESULT_BYTES))
        resource.setrlimit(resource.RLIMIT_CPU, (TIMEOUT_SECONDS, TIMEOUT_SECONDS))
        Path(sys.argv[4]).write_text(json.dumps(infer(Path(sys.argv[2]), int(sys.argv[3]))))
    else:
        raise SystemExit('Use prepare, or run the HTTP service with uvicorn.')
