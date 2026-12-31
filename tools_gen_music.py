"""Compose les musiques DMG (GBT) de Street of Porterie en format MOD.
4 canaux : 1-2 = duty (échantillons 1-4), 3 = wave (échantillons 8-15), 4 = noise (16-31).
64 rangées par pattern, cellule = 2 rangées (note + coupe). Boucle via effet B00.
Convention mod2gbt : C3 = période 1712 ... C5 = 428 (noise : toujours C5).
"""
import os
import struct

OUT = os.environ.get("PORTERIE_AUDIO", os.path.join(os.path.dirname(os.path.abspath(__file__)), "dmg_audio"))

NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
PERIODS = [
    1712,1616,1524,1440,1356,1280,1208,1140,1076,1016, 960, 907,  # C3..B3
     856, 808, 762, 720, 678, 640, 604, 570, 538, 508, 480, 453,  # C4..B4
     428, 404, 381, 360, 339, 320, 302, 285, 269, 254, 240, 226,  # C5..B5
]
NOTE_IDX = {f"{NAMES[i % 12]}{3 + i // 12}": i for i, p in enumerate(PERIODS)}
KIT = {"kick": 16, "snare": 24, "hat": 22}

class Song:
    def __init__(self, name, npatterns):
        self.name = name
        self.n = npatterns
        self.rows = [[None] * 4 for _ in range(npatterns * 64)]

    def _set(self, pat, row, ch, sample, period, vol, eff, par):
        self.rows[pat * 64 + row][ch] = (sample, period, vol, eff, par)

    def note(self, pat, row, ch, token, sample, vol=48):
        self._set(pat, row, ch, sample, PERIODS[NOTE_IDX[token]], vol, 0, 0)

    def cut(self, pat, row, ch):
        self._set(pat, row, ch, 0, 0, None, 0x0E, 0x80)

    def drum(self, pat, row, kit, vol=50):
        self._set(pat, row, 3, KIT[kit], PERIODS[NOTE_IDX["C5"]], vol, 0, 0)

    def loop_to(self, pat, row, target):
        self._set(pat, row, 0, 0, 0, None, 0x0B, target)

    def write(self):
        data = bytearray()
        data += self.name.ljust(20)[:20].encode()
        for _ in range(31):
            data += bytes(22) + struct.pack(">H", 0) + bytes([0, 64]) + struct.pack(">HH", 0, 1)
        data += bytes([self.n, 127])
        data += bytes(range(self.n)) + bytes(128 - self.n)
        data += b"M.K."
        for step in self.rows:
            for ch in range(4):
                s = step[ch] or (0, 0, None, 0, 0)
                sample, period, vol, eff, par = s
                if vol is not None and ch < 3 and eff == 0:
                    eff, par = 0x0C, vol
                data += bytes([
                    (sample & 0xF0) | ((period >> 8) & 0x0F),
                    period & 0xFF,
                    ((sample & 0x0F) << 4) | (eff & 0x0F),
                    par & 0xFF,
                ])
        os.makedirs(OUT, exist_ok=True)
        with open(f"{OUT}/{self.name}.mod", "wb") as f:
            f.write(bytes(data))

def cells(song, pat, ch, seq, sample, vol=48):
    """seq : 32 cellules, '-' = silence. 1 cellule = 2 rangées."""
    assert len(seq) == 32, f"{len(seq)} cellules"
    for i, tok in enumerate(seq):
        r = i * 2
        if tok == "-":
            song.cut(pat, r, ch)
        else:
            song.note(pat, r, ch, tok, sample, vol)
        song.cut(pat, r + 1, ch)

def drums(song, pat, beat):
    """64 caractères : K kick, S snare, h hat, . rien."""
    assert len(beat) == 64
    for i, t in enumerate(beat):
        if t == "K":
            song.drum(pat, i, "kick", 55)
        elif t == "S":
            song.drum(pat, i, "snare", 48)
        elif t == "h":
            song.drum(pat, i, "hat", 32)

STD = "K.h.S.h." * 8
DRIVE = "KhKhS.h." * 8

def song_cour():
    """Quais de l'Erdre au couchant : hirajoshi sur La (La Do Ré Mi Fa), mélodie espacée."""
    s = Song("cour", 4)
    lead = ["A4","-","-","-","C5","-","-","-","D5","-","-","-","C5","-","-","-",
            "E5","-","-","-","D5","-","-","-","C5","-","-","-","A4","-","-","-"]
    lead2 = ["A4","-","-","-","C5","-","-","-","D5","-","-","-","E5","-","-","-",
             "F5","-","-","-","E5","-","-","-","D5","-","-","-","A4","-","-","-"]
    arp = ["A4","-","-","-","-","-","-","-","E5","-","-","-","-","-","-","-",
           "D5","-","-","-","-","-","-","-","A4","-","-","-","-","-","-","-"]
    bass = ["A3","-","-","-","A3","-","-","-","D3","-","-","-","D3","-","-","-",
            "E3","-","-","-","E3","-","-","-","A3","-","-","-","A3","-","-","-"]
    for p in range(4):
        cells(s, p, 0, lead if p in (0, 2) else lead2, 2, 50)
        cells(s, p, 1, bass, 1, 52)
        cells(s, p, 2, arp, 9, 26)
        drums(s, p, STD)
    s.loop_to(3, 63, 0)
    s.write()

def song_couloir():
    """Rue des commerces : in-sen sur Mi (Mi Fa La Si Ré), plus mystérieux."""
    s = Song("couloir", 4)
    lead = ["E4","-","-","-","F4","-","-","-","A4","-","-","-","B4","-","-","-",
            "A4","-","-","-","F4","-","-","-","E4","-","-","-","-","-","-","-"]
    lead2 = ["E4","-","-","-","F4","-","-","-","A4","-","-","-","D5","-","-","-",
             "B4","-","-","-","A4","-","-","-","E4","-","-","-","-","-","-","-"]
    arp = ["E4","-","-","-","-","-","-","-","B4","-","-","-","-","-","-","-",
           "F4","-","-","-","-","-","-","-","E4","-","-","-","-","-","-","-"]
    bass = ["E3","-","-","-","E3","-","-","-","F3","-","-","-","F3","-","-","-",
            "A3","-","-","-","A3","-","-","-","E3","-","-","-","E3","-","-","-"]
    for p in range(4):
        cells(s, p, 0, lead if p % 2 == 0 else lead2, 2, 50)
        cells(s, p, 1, bass, 1, 52)
        cells(s, p, 2, arp, 8, 26)
        drums(s, p, DRIVE if p % 2 else STD)
    s.loop_to(3, 63, 0)
    s.write()

def song_cantine():
    """Marché le matin : yo sur Ré (Ré Mi Fa# La Si), lumineux et sautillant."""
    s = Song("cantine", 4)
    lead = ["D5","-","-","-","E5","-","-","-","F#5","-","-","-","E5","-","-","-",
            "D5","-","-","-","A4","-","-","-","B4","-","-","-","D5","-","-","-"]
    lead2 = ["D5","-","-","-","E5","-","-","-","F#5","-","-","-","A5","-","-","-",
             "B5","-","-","-","A5","-","-","-","F#5","-","-","-","D5","-","-","-"]
    arp = ["D4","-","-","-","-","-","-","-","A4","-","-","-","-","-","-","-",
           "F#4","-","-","-","-","-","-","-","D4","-","-","-","-","-","-","-"]
    bass = ["D3","-","-","-","D3","-","-","-","A3","-","-","-","A3","-","-","-",
            "B3","-","-","-","B3","-","-","-","D3","-","-","-","D3","-","-","-"]
    for p in range(4):
        cells(s, p, 0, lead if p in (0, 2) else lead2, 3, 50)
        cells(s, p, 1, bass, 1, 52)
        cells(s, p, 2, arp, 10, 26)
        drums(s, p, DRIVE)
    s.loop_to(3, 63, 0)
    s.write()

def song_boss():
    """Boss : hirajoshi sur Do (Do Ré Mib Sol Lab), menaçant et carré."""
    s = Song("boss", 2)
    lead = ["C5","-","-","-","C5","-","-","-","D5","-","-","-","D#5","-","-","-",
            "C5","-","-","-","C5","-","-","-","G4","-","-","-","A#4","-","-","-"]
    arp = ["C4","-","-","-","-","-","-","-","G#3","-","-","-","-","-","-","-",
           "C4","-","-","-","-","-","-","-","G3","-","-","-","-","-","-","-"]
    bass = (["C3"] * 8 + ["G#3"] * 8 +
            ["C3"] * 8 + ["G3"] * 8)
    for p in range(2):
        cells(s, p, 0, lead, 3, 52)
        for i, tok in enumerate(bass):
            r = i * 2
            s.note(p, r, 1, tok, 1, 50)
            s.note(p, r + 1, 1, tok, 1, 50)
        cells(s, p, 2, arp, 9, 26)
        drums(s, p, DRIVE)
    s.loop_to(1, 63, 0)
    s.write()

def song_win():
    s = Song("win", 1)
    seq = [("C4", 0), ("E4", 2), ("G4", 4), ("C5", 6), ("F4", 10), ("A4", 12), ("C5", 14), ("F5", 16),
           ("G4", 20), ("B4", 22), ("D5", 24), ("G5", 26), ("C5", 32), ("G4", 34), ("E5", 36), ("C5", 40)]
    for tok, r in seq:
        s.note(0, r, 0, tok, 2, 55); s.cut(0, r + 1, 0)
        s.note(0, r, 1, tok[:-1] + "3", 1, 48); s.cut(0, r + 1, 1)
        s.note(0, r, 2, tok, 9, 24); s.cut(0, r + 1, 2)
    s.drum(0, 0, "kick", 55); s.drum(0, 40, "kick", 55); s.drum(0, 42, "snare", 48)
    for i in range(44, 56, 2):
        s.drum(0, i, "hat", 32)
    s.write()

def song_lose():
    s = Song("lose", 1)
    seq = [("E4", 0), ("D#4", 4), ("D4", 8), ("C#4", 12), ("C4", 20)]
    for tok, r in seq:
        s.note(0, r, 0, tok, 3, 55); s.cut(0, r + 3, 0)
        s.note(0, r, 1, tok[:-1] + "3", 1, 48); s.cut(0, r + 3, 1)
        s.note(0, r, 2, tok, 8, 24); s.cut(0, r + 3, 2)
    s.drum(0, 0, "snare", 45); s.drum(0, 16, "snare", 45); s.drum(0, 20, "kick", 55)
    s.write()

if __name__ == "__main__":
    song_cour(); song_couloir(); song_cantine(); song_boss(); song_win(); song_lose()
    print("music OK")
