"""Générateur procédural de la bande-son DMG de Street of Porterie.
Écrit 6 fichiers ProTracker .mod compatibles avec le convertisseur Butano
(mod2dmg) en reprenant exactement les conventions des pistes existantes :
  - canal 1 : mélodie (pulse, sample 1)
  - canal 2 : contre-chant/harmonie (pulse, sample 2)
  - canal 3 : basse (wave, sample 9)
  - canal 4 : percussions noise (samples 16 kick / 22 hat / 24 snare)
  - repos : effet E80 (note cut), volumes via Cxx
Usage : python3 tools_gen_music.py [dossier_sortie=dmg_audio]
"""
import struct
import sys
import os

OUTDIR = sys.argv[1] if len(sys.argv) > 1 else "dmg_audio"

# Table des périodes Amiga standard (C-1 .. B-3), index = demi-tons depuis C-1
PERIODS = [
    856, 808, 762, 720, 678, 640, 604, 570, 538, 508, 480, 454,
    428, 404, 381, 360, 339, 320, 302, 285, 269, 254, 240, 226,
    214, 202, 190, 180, 170, 160, 151, 143, 135, 127, 120, 113,
]
# index par note : 0=C..11=B ; octave 1..3


def period(note, octave):
    """note 0-11 (C..B), octave 1-3."""
    i = (octave - 1) * 12 + note
    if 0 <= i < len(PERIODS):
        return PERIODS[i]
    return PERIODS[min(i, len(PERIODS) - 1)]


NOTE = {"C": 0, "C#": 1, "D": 2, "D#": 3, "E": 4, "F": 5,
        "F#": 6, "G": 7, "G#": 8, "A": 9, "A#": 10, "B": 11}


def p(name, octave):
    return period(NOTE[name], octave)


KICK, HAT, SNARE = 16, 22, 24
LEAD, HARM, BASS = 1, 2, 9
NOISE_PERIOD = 428
CUT = (0x0E, 0x80)


class Pattern:
    """64 lignes x 4 canaux ; chaque canal = liste de (row, period, sample, vol)."""

    def __init__(self):
        self.rows = [[None] * 4 for _ in range(64)]

    def set(self, ch, row, per, smp, vol=None):
        eff = (0x0C, vol) if vol is not None else (0, 0)
        self.rows[row][ch] = (per, smp, eff)

    def cut(self, ch, row):
        self.rows[row][ch] = (0, 0, CUT)

    def bytes(self):
        out = bytearray()
        for row in self.rows:
            for ch in range(4):
                cell = row[ch]
                if cell is None:
                    out += b"\x00\x00\x00\x00"
                    continue
                per, smp, (eff, xy) = cell
                b0 = (smp & 0xF0) | ((per >> 8) & 0x0F)
                b1 = per & 0xFF
                b2 = ((smp & 0x0F) << 4) | eff
                out += bytes([b0, b1, b2, xy])
        return bytes(out)


def write_mod(name, patterns, order, title=None):
    """patterns : liste de Pattern ; order : liste d'indices de patterns."""
    assert len(patterns) <= 64 and len(order) <= 128
    data = bytearray()
    data += (title or name).ljust(20, "\x00").encode("ascii")
    for i in range(31):
        data += b"\x00" * 22                       # nom sample
        data += struct.pack(">H", 0)               # longueur (mots)
        data += bytes([0])                          # finetune
        data += bytes([64])                          # volume
        data += struct.pack(">H", 0)               # boucle début
        data += struct.pack(">H", 2)               # longueur boucle
    data += bytes([len(order)])
    data += bytes([127])                            # restart
    data += bytes(order) + b"\x00" * (128 - len(order))
    data += b"M.K."
    for i in order:
        data += patterns[i].bytes()
    path = os.path.join(OUTDIR, name + ".mod")
    with open(path, "wb") as f:
        f.write(data)
    print(f"{path} : {len(order)} patterns, {len(data)} octets")


# ------------------------------------------------------------------ helpers
def scale(notes, base, octave, steps):
    """Étend une gamme en liste de périodes (base=index dans la gamme)."""
    out = []
    for s in steps:
        idx = base + s
        o = octave + idx // len(notes)
        out.append(period(notes[idx % len(notes)], o))
    return out


def drums(pt, rows, kick_rows, snare_rows, hat_rows):
    for r in kick_rows:
        pt.set(3, r, NOISE_PERIOD, KICK, 50)
        pt.cut(3, r + 2 if r + 2 < 64 else 63)
    for r in snare_rows:
        pt.set(3, r, NOISE_PERIOD, SNARE, 44)
        pt.cut(3, r + 2 if r + 2 < 64 else 63)
    for r in hat_rows:
        pt.set(3, r, NOISE_PERIOD, HAT, 30)
        pt.cut(3, r + 1 if r + 1 < 64 else 63)


def bass_line(pt, per_by_beat, vol=48):
    """per_by_beat : 16 temps, 4 lignes par temps sur 64 lignes."""
    for i, per in enumerate(per_by_beat):
        if per:
            pt.set(2, i * 4, per, BASS, vol)
            pt.cut(2, i * 4 + 3)


def lead_notes(pt, notes_):
    """notes_ : liste (row, period, vol, len_rows)."""
    for row, per, vol, ln in notes_:
        pt.set(0, row, per, LEAD, vol)
        for k in range(1, ln):
            if row + k < 64:
                pt.cut(0, row + k)


def harm_notes(pt, notes_):
    for row, per, vol, ln in notes_:
        pt.set(1, row, per, HARM, vol)
        for k in range(1, ln):
            if row + k < 64:
                pt.cut(1, row + k)


MAJ = [0, 2, 4, 5, 7, 9, 11]
MIN = [0, 2, 3, 5, 7, 8, 10]

# Motif signature « thème des burgers » : E G A B (gamme majeure)
SIGNATURE = [("E", 5), ("G", 5), ("A", 5), ("B", 5)]


def sig_notes(octave=5, vol=44):
    return [(0, p(n, o), vol, 3) for n, o in SIGNATURE]


# ================================================================== COUR
def gen_cour():
    pts = []
    # Pattern A : couplet paisible (do majeur)
    a = Pattern()
    drums(a, 64, kick_rows=[0, 32], snare_rows=[], hat_rows=[8, 24, 40, 56])
    root = p("C", 2)
    a_pt = p("A", 2)
    f_pt = p("F", 2)
    g_pt = p("G", 2)
    bass_line(a, [root, 0, 0, 0, root, 0, 0, 0,
                  a_pt, 0, 0, 0, f_pt, 0, 0, 0])
    lead = [
        (0, p("C", 5), 44, 4), (4, p("E", 5), 40, 4), (8, p("G", 5), 44, 4),
        (16, p("E", 5), 40, 6), (24, p("D", 5), 38, 4),
        (32, p("C", 5), 44, 4), (36, p("E", 5), 40, 4), (40, p("G", 5), 44, 8),
        (52, p("B", 4), 38, 4), (56, p("D", 5), 40, 8),
    ]
    lead_notes(a, lead)
    harm_notes(a, [(0, p("E", 4), 30, 4), (8, p("G", 4), 30, 4),
                   (16, p("C", 5), 30, 4), (24, p("A", 4), 30, 4),
                   (32, p("E", 4), 30, 4), (40, p("G", 4), 30, 4),
                   (48, p("F", 4), 30, 4), (56, p("G", 4), 30, 4)])
    # Pattern B : refrain avec signature burgers
    b = Pattern()
    drums(b, 64, kick_rows=[0, 16, 32, 48], snare_rows=[24, 56], hat_rows=[8, 40])
    bass_line(b, [f_pt, 0, f_pt, 0, g_pt, 0, g_pt, 0,
                  a_pt, 0, a_pt, 0, g_pt, 0, f_pt, 0])
    lead_notes(b, sig_notes(5, 46) + [
        (16, p("C", 6), 44, 4), (20, p("B", 5), 40, 4),
        (24, p("G", 5), 42, 8), (32, p("A", 5), 44, 4), (36, p("B", 5), 42, 4),
        (40, p("C", 6), 46, 8), (52, p("G", 5), 40, 4), (56, p("E", 5), 42, 8),
    ])
    harm_notes(b, [(0, p("C", 5), 32, 4), (8, p("E", 5), 32, 4),
                   (16, p("F", 5), 32, 4), (24, p("E", 5), 32, 4),
                   (32, p("A", 4), 32, 4), (40, p("C", 5), 32, 4),
                   (48, p("F", 5), 32, 4), (56, p("E", 5), 32, 4)])
    pts.extend([a, a, b, b])
    write_mod("cour", pts, [0, 1, 2, 3, 0, 1, 2, 3, 2, 3], "cour")


# ================================================================== COULOIR
def gen_couloir():
    pts = []
    # staccato bondissant, sol majeur, 140
    a = Pattern()
    drums(a, 64, kick_rows=[0, 12, 32, 44], snare_rows=[16, 48], hat_rows=[4, 20, 36, 52, 60])
    g2, b2, c3, d3 = p("G", 2), p("B", 2), p("C", 3), p("D", 3)
    bass_line(a, [g2, 0, g2, 0, b2, 0, b2, 0,
                  c3, 0, c3, 0, d3, 0, d3, 0], 50)
    lead = []
    mel = ["G", "B", "D", "B", "G", "B", "D", "B", "C", "E", "G", "E", "D", "B", "G", "B"]
    for i, n in enumerate(mel):
        lead.append((i * 4, p(n, 5), 42, 2))
    lead_notes(a, lead)
    harm_notes(a, [(r * 8, p(mel[r * 2], 4), 30, 3) for r in range(8)])
    # refrain
    b = Pattern()
    drums(b, 64, kick_rows=[0, 8, 24, 32, 48, 56], snare_rows=[16, 40], hat_rows=[4, 12, 20, 28, 36, 44, 52, 60])
    bass_line(b, [g2, g2, 0, g2, c3, c3, 0, c3,
                  d3, d3, 0, d3, g2, 0, d3, 0], 50)
    lead_notes(b, sig_notes(5, 44) + [
        (16, p("D", 5), 42, 2), (20, p("G", 5), 42, 2), (24, p("B", 5), 44, 4),
        (32, p("A", 5), 42, 2), (36, p("G", 5), 42, 2), (40, p("E", 5), 44, 4),
        (48, p("D", 5), 42, 2), (52, p("B", 4), 40, 2), (56, p("G", 4), 42, 6),
    ])
    harm_notes(b, [(0, p("G", 4), 30, 4), (8, p("B", 4), 30, 4),
                   (16, p("D", 5), 30, 4), (24, p("G", 4), 30, 4),
                   (32, p("C", 5), 30, 4), (40, p("E", 5), 30, 4),
                   (48, p("B", 4), 30, 4), (56, p("D", 5), 30, 4)])
    pts.extend([a, b])
    write_mod("couloir", pts, [0, 0, 1, 0, 1, 1, 0, 0, 1, 1], "couloir")


# ================================================================== CANTINE
def gen_cantine():
    pts = []
    # la mineur, riff hypnotique, 150
    a = Pattern()
    drums(a, 64, kick_rows=[0, 20, 32, 52], snare_rows=[16, 48], hat_rows=[8, 24, 40, 56])
    a2, e2, f2, g2 = p("A", 2), p("E", 2), p("F", 2), p("G", 2)
    bass_line(a, [a2, 0, a2, 0, a2, 0, e2, 0,
                  f2, 0, f2, 0, g2, 0, g2, 0], 52)
    riff = ["A", "C", "E", "C", "A", "C", "E", "G",
            "A", "C", "E", "C", "F", "E", "D", "B"]
    lead = []
    for i, n in enumerate(riff):
        lead.append((i * 4, p(n, 5), 44, 3))
    lead_notes(a, lead)
    harm_notes(a, [(r * 8, p(riff[r * 2], 4), 28, 3) for r in range(8)])
    # refrain avec signature
    b = Pattern()
    drums(b, 64, kick_rows=[0, 8, 32, 40], snare_rows=[16, 24, 48, 56], hat_rows=[12, 28, 44, 60])
    bass_line(b, [a2, a2, e2, e2, f2, f2, g2, g2,
                  a2, a2, e2, e2, f2, g2, a2, a2], 52)
    lead_notes(b, sig_notes(5, 46) + [
        (16, p("E", 6), 44, 3), (20, p("D", 6), 42, 3), (24, p("C", 6), 44, 4),
        (32, p("B", 5), 42, 2), (36, p("C", 6), 42, 2), (40, p("E", 6), 46, 6),
        (52, p("A", 5), 42, 4), (58, p("B", 5), 40, 4),
    ])
    harm_notes(b, [(0, p("E", 4), 30, 4), (8, p("A", 4), 30, 4),
                   (16, p("C", 5), 30, 4), (24, p("E", 5), 30, 4),
                   (32, p("F", 4), 30, 4), (40, p("E", 4), 30, 4),
                   (48, p("D", 4), 30, 4), (56, p("E", 4), 30, 4)])
    pts.extend([a, b])
    write_mod("cantine", pts, [0, 0, 1, 1, 0, 0, 1, 1, 0, 1], "cantine")


# ================================================================== BOSS
def gen_boss():
    pts = []
    # ré mineur, martial, 160
    a = Pattern()
    drums(a, 64, kick_rows=[0, 8, 16, 24, 32, 40, 48, 56], snare_rows=[12, 28, 44, 60], hat_rows=[4, 20, 36, 52])
    d2, a2, bb2, c3, g2 = p("D", 2), p("A", 2), p("A#", 2), p("C", 3), p("G", 2)
    bass_line(a, [d2, d2, d2, d2, d2, d2, a2, a2,
                  bb2, bb2, bb2, bb2, c3, c3, a2, a2], 54)
    lead = []
    riffb = ["D", "D", "F", "D", "A#", "A", "F", "D"] * 2
    for i, n in enumerate(riffb):
        lead.append((i * 4, p(n, 5), 46, 2))
    lead_notes(a, lead)
    harm_notes(a, [(r * 8, p(riffb[r * 2], 4), 32, 2) for r in range(8)])
    # motif dramatique (signature en mineur)
    b = Pattern()
    drums(b, 64, kick_rows=[0, 8, 16, 24, 32, 40, 48, 56], snare_rows=[16, 48], hat_rows=[28, 60])
    bass_line(b, [d2, d2, a2, a2, bb2, bb2, c3, c3,
                  d2, d2, a2, a2, g2, g2, a2, a2], 54)
    lead_notes(b, [
        (0, p("D", 5), 48, 2), (4, p("F", 5), 46, 2), (8, p("A", 5), 48, 4),
        (16, p("A#", 5), 46, 2), (20, p("A", 5), 46, 2), (24, p("F", 5), 48, 4),
        (32, p("E", 5), 46, 2), (36, p("G", 5), 46, 2), (40, p("A", 5), 48, 6),
        (52, p("D", 5), 46, 4), (58, p("A", 4), 44, 4),
    ])
    harm_notes(b, [(0, p("A", 4), 32, 4), (8, p("D", 5), 32, 4),
                   (16, p("F", 5), 32, 4), (24, p("D", 5), 32, 4),
                   (32, p("C", 5), 32, 4), (40, p("E", 5), 32, 4),
                   (48, p("A", 4), 32, 4), (56, p("A", 4), 32, 4)])
    pts.extend([a, b])
    write_mod("boss", pts, [0, 0, 1, 1, 0, 0, 1, 1], "boss")


# ================================================================== WIN / LOSE
def gen_win():
    pts = []
    a = Pattern()
    # fanfare : arpèges majeurs montants (do majeur)
    seq = ["C", "E", "G", "C6"] * 2 + ["F", "A", "C", "F"] + ["G", "B", "D", "G"]
    lead = []
    for i, n in enumerate(seq):
        o = 5 if len(n) < 2 or n[-1].isdigit() is False else 6
        nm = n[:-1] if n[-1].isdigit() else n
        lead.append((i * 4, p(nm, o), 48, 3))
    lead_notes(a, lead[:16])
    bass_line(a, [p("C", 2), 0, p("C", 2), 0, p("F", 2), 0, p("G", 2), 0,
                  p("C", 2), 0, p("C", 2), 0, p("G", 2), 0, p("C", 2), 0], 50)
    drums(a, 64, kick_rows=[0, 16, 32, 48], snare_rows=[24, 56], hat_rows=[8, 40])
    harm_notes(a, [(0, p("E", 5), 34, 4), (8, p("G", 5), 34, 4),
                   (16, p("C", 6), 34, 4), (24, p("A", 5), 34, 4),
                   (32, p("C", 6), 34, 4), (40, p("E", 6), 34, 4),
                   (48, p("D", 6), 34, 4), (56, p("G", 5), 34, 4)])
    write_mod("win", [a], [0, 0], "win")


def gen_lose():
    pts = []
    a = Pattern()
    # descente sombre résolue (la mineur)
    lead = [
        (0, p("A", 4), 44, 6), (8, p("G", 4), 42, 6), (16, p("F", 4), 40, 6),
        (24, p("E", 4), 40, 8), (36, p("D", 4), 38, 6), (44, p("C", 4), 38, 6),
        (52, p("A", 3), 40, 12),
    ]
    lead_notes(a, lead)
    harm_notes(a, [(0, p("E", 4), 28, 6), (8, p("E", 4), 28, 6),
                   (16, p("D", 4), 26, 6), (24, p("C", 4), 26, 8),
                   (36, p("B", 3), 24, 6), (44, p("C", 4), 24, 6),
                   (52, p("E", 3), 26, 12)])
    bass_line(a, [p("A", 2), 0, 0, 0, p("F", 2), 0, 0, 0,
                  p("E", 2), 0, 0, 0, p("A", 2), 0, 0, 0], 44)
    drums(a, 64, kick_rows=[0, 32], snare_rows=[], hat_rows=[])
    write_mod("lose", [a], [0, 0], "lose")


if __name__ == "__main__":
    os.makedirs(OUTDIR, exist_ok=True)
    gen_cour()
    gen_couloir()
    gen_cantine()
    gen_boss()
    gen_win()
    gen_lose()
    print("musique OK")
