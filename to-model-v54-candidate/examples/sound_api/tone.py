"""Generate short PCM tones locally using only the standard library."""
import io
import math
import struct
import wave
from typing import Literal


SoundType = Literal['beep', 'laser_beam']
_SAMPLE_RATE = 16000
_DURATION_SECONDS = 0.3
_FREQUENCIES = {'beep': (440, 440), 'laser_beam': (1000, 250)}


def synthesize_wav(sound_type: SoundType) -> bytes:
    start_hz, end_hz = _FREQUENCIES[sound_type]
    sweep_rate = (end_hz - start_hz) / _DURATION_SECONDS
    frame_count = round(_SAMPLE_RATE * _DURATION_SECONDS)
    fade_frames = round(_SAMPLE_RATE * 0.015)
    pcm = bytearray()
    for index in range(frame_count):
        t = index / _SAMPLE_RATE
        phase = 2 * math.pi * (start_hz * t + sweep_rate * t ** 2 / 2)
        gain = min(index / fade_frames, (frame_count - 1 - index) / fade_frames, 1)
        pcm.extend(struct.pack('<h', round(8191 * gain * math.sin(phase))))
    with io.BytesIO() as buffer:
        with wave.open(buffer, 'wb') as wav:
            wav.setparams((1, 2, _SAMPLE_RATE, 0, 'NONE', 'not compressed'))
            wav.writeframes(pcm)
        return buffer.getvalue()
