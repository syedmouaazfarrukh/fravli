"""Speech boundary tests: no model download, model execution or external request."""
import io
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
import wave
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

import httpx
from fastapi import HTTPException
from fastapi.testclient import TestClient
from pydantic import ValidationError

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'services'))
from fravli import speech
from fravli.transcript import Transcript, validate_transcript

ASSET = '11111111-1111-4111-8111-111111111111'
BODY = {'asset_id': ASSET, 'audio_key': ASSET + '/audio-test.wav',
        'media_token': 'test.capability', 'duration_ms': 1000}
READY = {'status': 'ready', 'segments': [{'id': 'speech-0', 'start_ms': 0, 'end_ms': 900, 'text': 'Hello.'}],
         'language': 'en'}


def wav(channels=1, width=2, rate=16000, frames=16000):
    out = io.BytesIO()
    with wave.open(out, 'wb') as audio:
        audio.setnchannels(channels)
        audio.setsampwidth(width)
        audio.setframerate(rate)
        audio.writeframes(b'\x00' * frames * channels * width)
    return out.getvalue()


class SpeechTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.directory = Path(self.temp.name)
        self.audio = self.directory / 'audio.wav'
        self.audio.write_bytes(wav())
        self.environment = patch.dict(os.environ, {'INTERNAL_SPEECH_TOKEN': 'x' * 64})
        self.environment.start()
        self.addCleanup(self.environment.stop)
        self.client = TestClient(speech.app)
        self.headers = {'Authorization': 'Bearer ' + 'x' * 64}

    def test_strict_scoped_request(self):
        speech.TranscribeRequest.model_validate(BODY)
        for change in ({'asset_id': '../' + ASSET}, {'audio_key': ASSET + '/../x.wav'},
                       {'audio_key': '22222222-2222-4222-8222-222222222222/audio.wav'},
                       {'audio_key': 'https://example.test/a.wav'}, {'duration_ms': True},
                       {'duration_ms': 240001}, {'media_token': 'value\r\nAuthorization:x'},
                       {'url': 'https://example.test'}):
            with self.subTest(change=change), self.assertRaises((ValueError, ValidationError)):
                speech.TranscribeRequest.model_validate(BODY | change)

    def test_authentication_before_media_or_model(self):
        with patch.object(speech, 'model_prepared') as prepared, patch.object(speech, 'fetch_audio') as fetch:
            self.assertEqual(self.client.post('/v1/transcribe', json=BODY).status_code, 401)
            prepared.assert_not_called()
            fetch.assert_not_called()

    def test_absent_model_is_safe_and_does_not_fetch(self):
        with patch.object(speech, 'model_prepared', return_value=False), patch.object(speech, 'fetch_audio') as fetch:
            response = self.client.post('/v1/transcribe', json=BODY, headers=self.headers)
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.json()['reason'], 'model_not_prepared')
            fetch.assert_not_called()
        self.assertFalse(speech.IN_FLIGHT.locked())

    def test_busy_rejects_without_waiting(self):
        speech.IN_FLIGHT.acquire()
        try:
            with patch.object(speech, 'fetch_audio') as fetch:
                self.assertEqual(self.client.post('/v1/transcribe', json=BODY, headers=self.headers).status_code, 503)
                fetch.assert_not_called()
        finally:
            speech.IN_FLIGHT.release()

    def test_cleanup_and_slot_release_on_failure(self):
        paths = []
        def fail(payload, destination):
            paths.append(destination)
            destination.write_bytes(b'broken')
            raise HTTPException(422, 'Invalid audio')
        with patch.object(speech, 'model_prepared', return_value=True), patch.object(speech, 'fetch_audio', side_effect=fail):
            self.assertEqual(self.client.post('/v1/transcribe', json=BODY, headers=self.headers).status_code, 422)
        self.assertFalse(speech.IN_FLIGHT.locked())
        self.assertFalse(paths[0].parent.exists())

    def test_complete_valid_wav_required(self):
        speech.validate_audio(self.audio, 1000)
        speech.validate_audio(self.audio, 2000)  # Audio may end before the video.
        for data, duration in [(wav(channels=2), 1000), (wav(width=1), 1000),
                               (wav(rate=8000), 2000), (wav()[:-10], 1000),
                               (wav(frames=0), 1000), (wav(), 500), (b'not wav', 1000)]:
            with self.subTest(length=len(data), duration=duration), self.assertRaises(HTTPException):
                self.audio.write_bytes(data)
                speech.validate_audio(self.audio, duration)

    def test_fixed_media_target_no_proxy_or_redirect(self):
        observed = []
        def respond(request):
            observed.append(request)
            return httpx.Response(200, content=wav())
        original_client = httpx.Client
        with patch.object(speech.httpx, 'Client', side_effect=lambda **kwargs: original_client(
                **kwargs, transport=httpx.MockTransport(respond))) as client:
            speech.fetch_audio(speech.TranscribeRequest.model_validate(BODY), self.audio)
        self.assertFalse(client.call_args.kwargs['trust_env'])
        self.assertFalse(client.call_args.kwargs['follow_redirects'])
        self.assertEqual(str(observed[0].url), speech.MEDIA_URL + BODY['audio_key'])
        self.assertEqual(observed[0].headers['authorization'], 'Bearer test.capability')

    def test_media_rejections_are_safe(self):
        original_client = httpx.Client
        responses = [httpx.Response(302, headers={'location': 'http://example.test'}),
                     httpx.Response(200, headers={'content-length': str(speech.MAX_AUDIO_BYTES + 1)}),
                     httpx.Response(200, content=b''), httpx.Response(403, text='private upstream secret')]
        for response in responses:
            with self.subTest(status=response.status_code), patch.object(speech.httpx, 'Client',
                    side_effect=lambda **kwargs: original_client(**kwargs, transport=httpx.MockTransport(lambda req: response))):
                with self.assertRaises(HTTPException) as error:
                    speech.fetch_audio(speech.TranscribeRequest.model_validate(BODY), self.audio)
                self.assertNotIn('private', str(error.exception.detail))

    def test_stream_actual_bytes_limit(self):
        original_client = httpx.Client
        with patch.object(speech, 'MAX_AUDIO_BYTES', 100), patch.object(speech.httpx, 'Client',
                side_effect=lambda **kwargs: original_client(**kwargs, transport=httpx.MockTransport(
                    lambda req: httpx.Response(200, headers={'content-length': '1'}, content=b'x' * 101)))):
            with self.assertRaises(HTTPException) as error:
                speech.fetch_audio(speech.TranscribeRequest.model_validate(BODY), self.audio)
        self.assertEqual(error.exception.status_code, 413)

    def test_subprocess_bounded_and_no_secrets_in_environment(self):
        def run(args, **kwargs):
            Path(args[-1]).write_text(json.dumps(READY))
            return SimpleNamespace(returncode=0)
        with patch.dict(os.environ, {'OPENROUTER_API_KEY': 'never-share', 'INTERNAL_MEDIA_TOKEN': 'never-share'}), \
                patch.object(speech.subprocess, 'run', side_effect=run) as child:
            result = speech.run_transcription(self.audio, 1000, self.directory)
        self.assertEqual(result['status'], 'ready')
        args = child.call_args.kwargs
        self.assertEqual(args['timeout'], 120)
        self.assertEqual(args['env']['HF_HUB_OFFLINE'], '1')
        self.assertNotIn('OPENROUTER_API_KEY', args['env'])
        self.assertNotIn('INTERNAL_SPEECH_TOKEN', args['env'])
        self.assertEqual(args['stderr'], subprocess.DEVNULL)

    def test_timeout_and_process_failure_degrade(self):
        with patch.object(speech.subprocess, 'run', side_effect=subprocess.TimeoutExpired('infer', 120)):
            self.assertEqual(speech.run_transcription(self.audio, 1000, self.directory)['reason'], 'transcription_timeout')
        with patch.object(speech.subprocess, 'run', return_value=SimpleNamespace(returncode=1)):
            self.assertEqual(speech.run_transcription(self.audio, 1000, self.directory)['reason'], 'transcription_failed')

    def test_invalid_or_oversized_child_result_degrades(self):
        with patch.object(speech.subprocess, 'run', return_value=SimpleNamespace(returncode=0)):
            for content in ('{', json.dumps(READY | {'segments': []}), 'x' * (speech.MAX_RESULT_BYTES + 1)):
                (self.directory / 'transcript.json').write_text(content)
                self.assertEqual(speech.run_transcription(self.audio, 1000, self.directory)['reason'], 'invalid_transcript')

    def test_transcript_rejects_timing_and_schema_errors(self):
        validate_transcript(READY, 1000)
        for segment in ({'end_ms': 1001}, {'start_ms': -1}, {'start_ms': 900}, {'end_ms': float('nan')},
                        {'end_ms': True}, {'text': ' '}, {'text': 'x' * 4001}, {'id': 'other'}):
            with self.subTest(segment=segment), self.assertRaises(ValueError):
                validate_transcript(READY | {'segments': [READY['segments'][0] | segment]}, 1000)
        for payload in ({'status': 'ready', 'segments': [], 'language': 'en'},
                        READY | {'segments': READY['segments'] * 2}, READY | {'reason': 'transcription_failed'},
                        READY | {'unexpected': 'secret'}, READY | {'status': 'no_speech'},
                        {'status': 'unavailable'}, {'status': 'no_speech', 'reason': 'transcription_failed'}):
            with self.subTest(payload=payload), self.assertRaises(ValueError):
                validate_transcript(payload, 1000)

    def test_model_called_only_in_explicit_inference_with_cpu_limits(self):
        segment = SimpleNamespace(start=0.0, end=0.9, text=' Hello. ')
        model = Mock()
        model.transcribe.return_value = (iter([segment]), SimpleNamespace(language='en'))
        factory = Mock(return_value=model)
        with patch.dict(sys.modules, {'faster_whisper': SimpleNamespace(WhisperModel=factory)}):
            self.assertEqual(speech.infer(self.audio, 1000)['segments'][0]['text'], 'Hello.')
        self.assertEqual(factory.call_args.kwargs, {'device': 'cpu', 'compute_type': 'int8',
            'cpu_threads': 1, 'num_workers': 1, 'local_files_only': True})
        self.assertEqual(model.transcribe.call_args.kwargs['beam_size'], 1)
        self.assertFalse(model.transcribe.call_args.kwargs['condition_on_previous_text'])
        model.transcribe.return_value = (iter([]), SimpleNamespace(language='en'))
        with patch.dict(sys.modules, {'faster_whisper': SimpleNamespace(WhisperModel=factory)}):
            self.assertEqual(speech.infer(self.audio, 1000)['status'], 'no_speech')
        model.transcribe.return_value = (iter([SimpleNamespace(start=float('nan'), end=1, text='text')]),
                                        SimpleNamespace(language='en'))
        with patch.dict(sys.modules, {'faster_whisper': SimpleNamespace(WhisperModel=factory)}), self.assertRaises(ValueError):
            speech.infer(self.audio, 1000)

    def test_download_total_deadline(self):
        original_client = httpx.Client
        with patch.object(speech.time, 'monotonic', side_effect=[0, 31]), patch.object(speech.httpx, 'Client',
                side_effect=lambda **kwargs: original_client(**kwargs, transport=httpx.MockTransport(
                    lambda req: httpx.Response(200, content=wav())))):
            with self.assertRaises(HTTPException) as error:
                speech.fetch_audio(speech.TranscribeRequest.model_validate(BODY), self.audio)
        self.assertEqual(error.exception.status_code, 503)

    def test_explicit_prepare_pins_revision_and_files(self):
        download = Mock()
        with patch.dict(sys.modules, {'huggingface_hub': SimpleNamespace(snapshot_download=download)}), \
                patch.object(speech, 'MODEL_DIR', self.directory), patch.object(speech, 'model_prepared', return_value=True):
            speech.prepare()
        self.assertEqual(download.call_args.kwargs['revision'], speech.MODEL_REVISION)
        self.assertEqual(download.call_args.kwargs['allow_patterns'], list(speech.MODEL_FILES))

    def test_transcript_global_limits(self):
        for count, length in [(401, 1), (6, 4000)]:
            segments = [{'id': f'speech-{i}', 'start_ms': i * 10, 'end_ms': i * 10 + 5, 'text': 'x' * length}
                        for i in range(count)]
            with self.assertRaises(ValueError):
                validate_transcript(READY | {'segments': segments}, 10000)
        for reason in ('disabled', 'no_audio', 'processing_failed'):
            self.assertEqual(Transcript(status='unavailable', reason=reason).reason, reason)

    @unittest.skipUnless(importlib.util.find_spec('av'), 'Optional speech dependency not installed')
    def test_real_pyav_whisper_decode_api_compatibility(self):
        # A decoder-only smoke: no model import/download. This catches PyAV 19's
        # removal of metadata_errors, which faster-whisper 1.2.1 still passes.
        import av
        resampler = av.AudioResampler(format='s16', layout='mono', rate=16000)
        samples = 0
        with av.open(str(self.audio), mode='r', metadata_errors='ignore') as container:
            for frame in container.decode(audio=0):
                frame.pts = None
                for decoded in resampler.resample(frame):
                    samples += decoded.samples
        for decoded in resampler.resample(None):
            samples += decoded.samples
        self.assertEqual(samples, 16000)

    def test_health_without_model_is_explicit(self):
        with patch.object(speech, 'model_prepared', return_value=False):
            self.assertEqual(self.client.get('/health/ready').json(), {'status': 'ok', 'model_ready': False})


if __name__ == '__main__':
    unittest.main()
