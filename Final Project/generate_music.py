import numpy as np
import wave
from pathlib import Path

RATE = 44100
BPM = 110
BEAT = 60 / BPM
VOLUME = 0.12

melody = [
    (72, 1), (76, 1), (79, 1),
    (81, 1.5), (79, 0.5), (76, 1),
    (74, 1), (77, 1), (81, 1),
    (79, 2), (76, 1),
    (72, 1), (76, 1), (79, 1),
    (84, 1.5), (83, 0.5), (79, 1),
    (77, 1), (76, 1), (74, 1),
    (72, 2), (None, 1),
    (76, 1), (79, 1), (84, 1),
    (83, 1), (81, 1), (79, 1),
    (77, 1), (81, 1), (84, 1),
    (86, 2), (84, 1),
    (79, 1), (76, 1), (72, 1),
    (74, 1), (77, 1), (81, 1),
    (79, 1), (74, 1), (71, 1),
    (72, 2), (None, 1),
]

chords = [
    (48, 55, 64), (45, 52, 60),
    (50, 57, 65), (43, 55, 62),
    (48, 55, 64), (45, 52, 60),
    (41, 53, 60), (48, 55, 64),
    (48, 55, 64), (45, 52, 60),
    (41, 53, 60), (43, 55, 62),
    (48, 55, 64), (50, 57, 65),
    (43, 55, 62), (48, 55, 64),
]

total_beats = sum(beats for _, beats in melody)
audio = np.zeros(int(total_beats * BEAT * RATE))

def add_note(note, start, beats, gain):
    if note is None:
        return

    frequency = 440 * 2 ** ((note - 69) / 12)
    duration = beats * BEAT

    t = np.arange(int(duration * RATE)) / RATE

    tone = (
        np.sin(2 * np.pi * frequency * t)
        + 0.28 * np.sin(4 * np.pi * frequency * t)
        + 0.10 * np.sin(6 * np.pi * frequency * t)
    )

    envelope = np.exp(-3.8 * t)
    envelope *= np.minimum(t / 0.012, 1)
    envelope *= np.clip((duration - t) / 0.04, 0, 1)

    samples = tone * envelope * gain

    offset = int(start * BEAT * RATE)
    end = min(offset + len(samples), len(audio))

    audio[offset:end] += samples[:end-offset]

position = 0

for note, beats in melody:
    add_note(note, position, beats, 0.7)
    position += beats

for bar, chord in enumerate(chords):
    for beat, note in enumerate(chord):
        add_note(note, bar * 3 + beat, 1, 0.27)

audio *= VOLUME / max(np.max(np.abs(audio)), 0.001)

pcm = (audio * 32767).astype(np.int16)

path = Path(__file__).resolve().parent / "waiting_music.wav"

with wave.open(str(path), "wb") as file:
    file.setnchannels(1)
    file.setsampwidth(2)
    file.setframerate(RATE)
    file.writeframes(pcm.tobytes())

print("Music saved:", path)
print("Duration:", round(len(audio) / RATE, 1), "seconds")
