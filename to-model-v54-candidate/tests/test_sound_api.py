import importlib.util
import io
from pathlib import Path
import sys
import unittest
import wave


# The runtime suite normally needs only PYTHONPATH=src.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from examples.sound_api.tone import synthesize_wav


class ToneTests(unittest.TestCase):
    def test_tones_have_valid_pcm_and_different_samples(self):
        beep = synthesize_wav('beep')
        laser = synthesize_wav('laser_beam')
        self.assertNotEqual(beep, laser)
        for wav_data in (beep, laser):
            with wave.open(io.BytesIO(wav_data), 'rb') as audio:
                self.assertEqual(audio.getnchannels(), 1)
                self.assertEqual(audio.getsampwidth(), 2)
                self.assertEqual(audio.getframerate(), 16000)
                self.assertEqual(audio.getnframes(), 4800)
                frames = audio.readframes(4800)
                self.assertEqual(len(frames), 9600)
                self.assertTrue(any(frames))


@unittest.skipUnless(all(importlib.util.find_spec(module) for module in ('fastapi', 'httpx')),
                     'The HTTP example requires FastAPI and httpx')
class SoundApiTests(unittest.TestCase):
    def test_post_returns_audio_and_rejects_unknown_sounds(self):
        from fastapi.testclient import TestClient
        from examples.sound_api.server import app

        with TestClient(app) as client:
            response = client.post('/api/demo/play', json={'sound_type': 'laser_beam'})
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.headers['content-type'], 'audio/wav')
            self.assertEqual(response.content, synthesize_wav('laser_beam'))
            invalid = client.post('/api/demo/play', json={'sound_type': 'unknown'})
            self.assertEqual(invalid.status_code, 422)
