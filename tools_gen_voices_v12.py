"""Voix digitisées v12 : cris de combat style arcade, 16 kHz 16 bits mono
pour maxmod. Synthèse d'après le script fourni (carré + bruit + envelope),
portée au format du pipeline audio existant.
Usage : python3 tools_gen_voices_v12.py
"""
import math
import random
import struct
import wave
import os

SR = 16000
OUT = "audio"
R = random.Random(11)


def write_wav(name, samples):
    with wave.open(f"{OUT}/{name}.wav", "w") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(b"".join(
            struct.pack("<h", max(-32767, min(32767, int(s * 32767))))
            for s in samples))


def synth_cry(duration, f0_start, f0_end, noise_mix=0.25,
              pitch_mod=0.0, laugh=False):
    n = int(SR * duration)
    out = []
    phase = 0.0
    for i in range(n):
        t = i / SR
        env = math.sin(math.pi * min(1.0, t / duration)) ** 0.7
        if laugh:
            env *= 0.55 + 0.45 * math.sin(2 * math.pi * 14 * t)
        f = f0_start + (f0_end - f0_start) * (t / duration)
        if pitch_mod:
            f += pitch_mod * math.sin(2 * math.pi * 22 * t)
        phase = (phase + f / SR) % 1.0
        tone = 1.0 if phase < 0.5 else -1.0
        noise = R.uniform(-1.0, 1.0)
        sample = ((1.0 - noise_mix) * tone + noise_mix * noise) * env * 0.85
        sample = round(sample * 16) / 16
        out.append(sample)
    return out


presets = {
    "sfx_voice_punch": synth_cry(0.22, 420, 680, noise_mix=0.20),
    "sfx_voice_kick": synth_cry(0.25, 310, 140, noise_mix=0.55),
    "sfx_voice_hurt": synth_cry(0.32, 520, 210, noise_mix=0.30, pitch_mod=35),
    "sfx_voice_windup": synth_cry(0.38, 130, 95, noise_mix=0.45, pitch_mod=18),
    "sfx_voice_boss": synth_cry(0.40, 145, 110, noise_mix=0.25, laugh=True),
}

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for name, data in presets.items():
        write_wav(name, data)
        print(name, f"{len(data) / SR:.2f}s")
    print("voix v12 OK")
