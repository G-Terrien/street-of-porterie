"""SFX de Street of Porterie : wavs 16-bit mono 16 kHz pour maxmod."""
import wave, struct, math, random

OUT = "/workspace/porterie/audio"
R = random.Random(7)
SR = 16000

def write_wav(name, samples):
    with wave.open(f"{OUT}/{name}.wav", "w") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes(b"".join(struct.pack("<h", max(-32767, min(32767, int(s * 32767))))
                               for s in samples))

def env(n, decay, attack=0.001):
    out = []
    for i in range(n):
        t = i / SR
        e = min(t / attack, 1) * math.exp(-t * decay)
        out.append(e)
    return out

def punch():
    n = int(SR * 0.09)
    return [(math.sin(2 * math.pi * (300 * math.exp(-t * 22) + 60) * t) * 0.4 +
             (R.random() * 2 - 1) * 0.5) * e
            for t, e in zip([i / SR for i in range(n)], env(n, 45))]

def hurt():
    n = int(SR * 0.2)
    return [math.sin(2 * math.pi * (200 * math.exp(-t * 8) + 90) * t) * e
            for t, e in zip([i / SR for i in range(n)], env(n, 14))]

def ko():
    n = int(SR * 0.35)
    return [(math.sin(2 * math.pi * (480 * math.exp(-t * 6) + 40) * t) +
             (R.random() * 2 - 1) * 0.2) * e
            for t, e in zip([i / SR for i in range(n)], env(n, 8))]

def wave_sfx():
    n = int(SR * 0.4)
    ts = [i / SR for i in range(n)]
    return [math.sin(2 * math.pi * (420 + 90 * math.sin(t * 55)) * t) *
            min(t * 40, 1) * math.exp(-t * 5) for t in ts]

def block():
    n = int(SR * 0.12)
    return [(math.sin(2 * math.pi * 1250 * t) * 0.5 + math.sin(2 * math.pi * 2500 * t) * 0.3) * e
            for t, e in zip([i / SR for i in range(n)], env(n, 40))]

def special():
    n = int(SR * 0.3)
    ts = [i / SR for i in range(n)]
    return [(math.sin(2 * math.pi * (200 + 900 * t / 0.3) * t) * 0.4 +
             (R.random() * 2 - 1) * 0.3) * min(t * 60, 1) * math.exp(-t * 9) for t in ts]

def throw():
    n = int(SR * 0.25)
    ts = [i / SR for i in range(n)]
    return [(R.random() * 2 - 1) * 0.5 * math.sin(2 * math.pi * 30 * t) *
            min(t * 30, 1) * math.exp(-t * 10) for t in ts]

def whistle():
    n = int(SR * 0.5)
    out = []
    for i in range(n):
        t = i / SR
        f = 2100 + 300 * math.sin(2 * math.pi * 28 * t)
        gate = 1 if (int(t * 28) % 2 == 0 or t < 0.15) else 0.15
        out.append(math.sin(2 * math.pi * f * t) * 0.55 * gate *
                   min(t * 50, 1) * math.exp(-t * 3))
    return out

if __name__ == "__main__":
    write_wav("sfx_punch", punch())
    write_wav("sfx_hurt", hurt())
    write_wav("sfx_ko", ko())
    write_wav("sfx_wave", wave_sfx())
    write_wav("sfx_block", block())
    write_wav("sfx_special", special())
    write_wav("sfx_throw", throw())
    write_wav("sfx_whistle", whistle())
    print("sfx OK")
