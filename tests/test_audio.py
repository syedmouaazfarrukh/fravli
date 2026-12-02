"""Synthetic PCM checks: no customer media, provider calls, or local ML model."""
from array import array
import math
from pathlib import Path
import sys
import tempfile
import unittest
import wave

from pydantic import ValidationError

from fravli.audio import AudioAnalysis, SAMPLE_RATE, analyze_wav


def tone(seconds, amplitude=12000):
    return [int(amplitude * math.sin(2 * math.pi * 440 * index / SAMPLE_RATE))
            for index in range(round(SAMPLE_RATE * seconds))]


class AudioChecks(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.path = Path(self.directory.name) / 'audio.wav'

    def write(self, samples, channels=1, rate=SAMPLE_RATE, width=2):
        raw = array('h', samples)
        if sys.byteorder != 'little':
            raw.byteswap()
        with wave.open(str(self.path), 'wb') as wav:
            wav.setnchannels(channels)
            wav.setsampwidth(width)
            wav.setframerate(rate)
            wav.writeframes(raw.tobytes())
        return self.path

    def test_silence_is_observation_with_exact_interval_not_claimed_defect(self):
        result = analyze_wav(self.write(tone(1) + [0] * (SAMPLE_RATE * 2) + tone(1)), 4000)
        self.assertEqual(result['status'], 'partial')
        self.assertEqual(len(result['segments']), 1)
        segment = result['segments'][0]
        self.assertEqual((segment['start_ms'], segment['end_ms'], segment['kind']), (1000, 3000, 'near_silence'))
        self.assertIn('intentional', segment['description'])
        self.assertIn('not a defect', segment['description'])

    def test_low_signal_below_threshold_counts_as_near_silence(self):
        result = analyze_wav(self.write(tone(2.2, amplitude=50)), 2200)
        self.assertEqual(result['segments'][0]['kind'], 'near_silence')

    def test_normal_tone_and_short_pause_are_not_flagged(self):
        result = analyze_wav(self.write(tone(1) + [0] * (SAMPLE_RATE // 2) + tone(1)), 2500)
        self.assertEqual(result['segments'], [])
        self.assertEqual(result['status'], 'partial')

    def test_sustained_digital_clipping_candidate(self):
        clipped = [32767, -32768] * (SAMPLE_RATE // 4)
        result = analyze_wav(self.write(tone(1) + clipped + tone(.5)), 2000)
        self.assertEqual(len(result['segments']), 1)
        segment = result['segments'][0]
        self.assertEqual((segment['start_ms'], segment['end_ms'], segment['kind']), (1000, 1500, 'clipping'))
        self.assertIn('possible clipping', segment['description'])

    def test_single_transient_peak_is_not_sustained_clipping(self):
        samples = tone(2)
        samples[SAMPLE_RATE] = -32768
        self.assertEqual(analyze_wav(self.write(samples), 2000)['segments'], [])

    def test_short_audio_does_not_invent_silence_after_end(self):
        result = analyze_wav(self.write(tone(1)), 3000)
        self.assertEqual(result['segments'], [])
        self.assertIn('remaining timeline was not checked', result['reason'])

    def test_submillisecond_sample_rounding_is_not_missing_audio(self):
        samples = tone(1)
        result = analyze_wav(self.write(samples[:-5]), 1000)
        self.assertNotIn('remaining timeline', result['reason'])
        result = analyze_wav(self.write(samples[:-32]), 1000)
        self.assertIn('remaining timeline', result['reason'])

    def test_partial_final_window_is_bounded_to_video(self):
        result = analyze_wav(self.write([0] * 40000), 2001)
        self.assertEqual(result['segments'][0]['end_ms'], 2001)

    def test_invalid_pcm_formats_are_rejected(self):
        for kwargs in ({'channels': 2}, {'rate': 8000}, {'width': 1}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                analyze_wav(self.write(tone(.2), **kwargs), 200)
        for raw in (b'not a wav', b'RIFF'):
            self.path.write_bytes(raw)
            with self.assertRaises(ValueError):
                analyze_wav(self.path, 200)

    def test_truncated_wav_is_rejected(self):
        self.write(tone(1))
        self.path.write_bytes(self.path.read_bytes()[:-100])
        with self.assertRaisesRegex(ValueError, 'incomplete'):
            analyze_wav(self.path, 1000)

    def test_duration_and_size_bounds(self):
        self.write(tone(.1))
        for duration in (0, -1, 240001, 100.0, True, float('nan'), float('inf')):
            with self.subTest(duration=duration), self.assertRaises(ValueError):
                analyze_wav(self.path, duration)
        with self.path.open('wb') as output:
            output.truncate(8 * 1024 * 1024 + 1)
        with self.assertRaisesRegex(ValueError, 'bounded input size'):
            analyze_wav(self.path, 100)

    def test_segment_cap_is_explicit(self):
        samples = (tone(.1) + [32767] * (SAMPLE_RATE // 10)) * 35
        result = analyze_wav(self.write(samples), 7000)
        self.assertEqual(len(result['segments']), 30)
        self.assertIn('first 30 observations', result['reason'])

    def test_schema_rejects_extra_unbounded_nonfinite_and_reversed_data(self):
        base = analyze_wav(self.write([0] * 32000), 2000)
        invalid = [dict(base, extra=True), dict(base, duration_ms=float('inf')),
                   dict(base, status='complete'), dict(base, status='unavailable'),
                   dict(base, segments=base['segments'] * 31)]
        for updates in ({'end_ms': 2100}, {'start_ms': 2000}, {'end_ms': float('nan')},
                        {'start_ms': -1}, {'kind': 'speech_clarity'}, {'confidence': .9}):
            invalid.append(dict(base, segments=[dict(base['segments'][0], **updates)]))
        for item in invalid:
            with self.subTest(item=item), self.assertRaises(ValidationError):
                AudioAnalysis.model_validate(item)


if __name__ == '__main__':
    unittest.main()
