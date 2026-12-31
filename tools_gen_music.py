"""Genere la bande-son DMG (GBT/Butano) de Street of Porterie en ProTracker .mod.

Mapping canaux (audio DMG de la GBA via mod2gbt) :
  canal 1 (index 0) = pulse, melodie        (samples 1-4 = duty)
  canal 2 (index 1) = pulse, contre-chant   (samples 1-4 = duty)
  canal 3 (index 2) = wave, basse           (samples 8-15 = formes d'onde DMG)
  canal 4 (index 3) = noise, percussions    (samples 16-31 = bruits DMG)

Les "samples" du MOD sont des selecteurs d'instruments materiel : les formes
d'onde (carre/triangle) et le bruit blanc filtre sont synthetises par le DMG
lui-meme, aucun echantillon importe.

Effets utilises (sous-ensemble mod2gbt) : notes, volume Cxx, tempo Fxx,
coupure E8x, boucle B00. Aucun autre effet n'est ecrit (controle par check()).

Themes : chiptune arcade annees 2000 facon Final Fight One.
Cellule signature "theme des burgers" (tonique, tonique, 6te, 7e, tonique)
partagee par cour (C5 C5 A4 B4 C5), cantine (A4 A4 F4 G4 A4) et boss
(A3 A3 F3 G3 A3).
"""
import os
import struct

OUT = os.environ.get("PORTERIE_AUDIO", os.path.join(os.path.dirname(os.path.abspath(__file__)), "dmg_audio"))

NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
PERIODS = [
    1712, 1616, 1524, 1440, 1356, 1280, 1208, 1140, 1076, 1016, 960, 907,  # C3..B3
    856, 808, 762, 720, 678, 640, 604, 570, 538, 508, 480, 453,  # C4..B4
    428, 404, 381, 360, 339, 320, 302, 285, 269, 254, 240, 226,  # C5..B5
]
NOTE_IDX = {f"{NAMES[i % 12]}{3 + i // 12}": i for i, p in enumerate(PERIODS)}
KIT = {"kick": 16, "snare": 24, "hat": 22}

# instruments (selecteurs DMG)
LEAD = 3      # pulse duty 50 %
CTRE = 1      # pulse duty 12.5 % (doux)
BASS = 8      # wave basse
N_KICK, N_SNARE, N_HAT = "kick", "snare", "hat"

# volumes (marge : pas de saturation des 4 canaux a fond simultanement)
V_LEAD, V_CTRE, V_BASS = 42, 26, 34
V_KICK, V_SNARE, V_HAT = 34, 28, 18


class Song:
    def __init__(self, name, npatterns, tempo):
        self.name = name
        self.n = npatterns
        self.tempo = tempo
        self.rows = [[None] * 4 for _ in range(npatterns * 64)]

    def _set(self, pat, row, ch, sample, period, vol, eff, par):
        self.rows[pat * 64 + row][ch] = (sample, period, vol, eff, par)

    def note(self, pat, row, ch, token, sample, vol):
        self._set(pat, row, ch, sample, PERIODS[NOTE_IDX[token]], vol, 0, 0)

    def cut(self, pat, row, ch):
        self._set(pat, row, ch, 0, 0, None, 0x0E, 0x80)

    def drum(self, pat, row, kit, vol):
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
        for i, step in enumerate(self.rows):
            for ch in range(4):
                s = step[ch] or (0, 0, None, 0, 0)
                sample, period, vol, eff, par = s
                if vol is not None and eff == 0:
                    eff, par = 0x0C, vol
                if i == 0 and ch == 0:
                    eff, par = 0x0F, self.tempo
                data += bytes([
                    (sample & 0xF0) | ((period >> 8) & 0x0F),
                    period & 0xFF,
                    ((sample & 0x0F) << 4) | (eff & 0x0F),
                    par & 0xFF,
                ])
        os.makedirs(OUT, exist_ok=True)
        with open(f"{OUT}/{self.name}.mod", "wb") as f:
            f.write(bytes(data))
        check(self.name, self.n, self.tempo)


def check(name, npat, tempo):
    """Controle numerique du .mod genere : header, effets autorises, duree."""
    with open(f"{OUT}/{name}.mod", "rb") as f:
        d = f.read()
    assert d[1080:1084] == b"M.K.", f"{name}: signature M.K. absente"
    assert d[950] == npat, f"{name}: nombre de patterns incoherent"
    allowed = {0x00, 0x0B, 0x0C, 0x0E, 0x0F}
    period_set = set(PERIODS)
    last_event = -1
    for i in range(npat * 64):
        for ch in range(4):
            b0, b1, b2, b3 = d[1084 + (i * 4 + ch) * 4: 1084 + (i * 4 + ch) * 4 + 4]
            sample = ((b0 & 0xF0) | (b2 >> 4)) or None
            period = ((b0 & 0x0F) << 8) | b1
            eff = b2 & 0x0F
            assert eff in allowed, f"{name}: effet non supporte 0x{eff:X} ligne {i} canal {ch}"
            if period:
                assert period in period_set, f"{name}: periode invalide {period} ligne {i} canal {ch}"
                last_event = i
            if sample:
                last_event = i
    rows_per_sec = tempo * 4.0 / 60.0
    loop_rows = npat * 64
    dur_loop = loop_rows / rows_per_sec
    dur_play = (last_event + 2) / rows_per_sec
    print(f"{name}: {npat} patterns, tempo {tempo}, boucle {dur_loop:.1f}s, "
          f"dernier evenement {dur_play:.1f}s, effets OK")
    return dur_loop, dur_play


def cells(song, pat, ch, seq, sample, vol):
    """seq : 32 cellules (1 cellule = 2 rangees), '-' = silence."""
    assert len(seq) == 32, f"{len(seq)} cellules"
    for i, tok in enumerate(seq):
        r = i * 2
        if tok == "-":
            song.cut(pat, r, ch)
        else:
            song.note(pat, r, ch, tok, sample, vol)
        song.cut(pat, r + 1, ch)


def drums(song, pat, beat):
    """64 caracteres : K kick, S snare, h hat, . rien."""
    assert len(beat) <= 64, f"beat trop long : {len(beat)}"
    beat = beat.ljust(64, ".")
    for i, t in enumerate(beat):
        if t == "K":
            song.drum(pat, i, N_KICK, V_KICK)
        elif t == "S":
            song.drum(pat, i, N_SNARE, V_SNARE)
        elif t == "h":
            song.drum(pat, i, N_HAT, V_HAT)


# ---------------------------------------------------------------- cour ----
# Quais de l'Erdre au couchant : Do majeur, tempo 125.
# A (pat 0-3) paisible, B (pat 4-7) determine ; motif burgers en tete de B.
# Accords : C / G / Am / Em | F / C / Dm / G - C.

def song_cour():
    s = Song("cour", 8, 125)
    lead_a = ["C5", "-", "-", "-", "E5", "-", "-", "-", "G5", "-", "-", "-", "E5", "-", "-", "-",
              "F5", "-", "-", "-", "E5", "-", "-", "-", "D5", "-", "-", "-", "C5", "-", "-", "-"]
    lead_b = ["C5", "C5", "A4", "-", "B4", "-", "C5", "-", "D5", "-", "-", "-", "E5", "-", "-", "-",
              "F5", "-", "E5", "-", "D5", "-", "-", "-", "C5", "-", "G4", "-", "C5", "-", "-", "-"]
    ctre_a = ["E4", "-", "-", "-", "-", "-", "-", "-", "G4", "-", "-", "-", "-", "-", "-", "-",
              "A4", "-", "-", "-", "-", "-", "-", "-", "G4", "-", "-", "-", "-", "-", "-", "-"]
    ctre_b = ["E4", "-", "-", "-", "-", "-", "-", "-", "G4", "-", "-", "-", "-", "-", "-", "-",
              "A4", "-", "-", "-", "G4", "-", "-", "-", "E4", "-", "-", "-", "-", "-", "-", "-"]
    bass_a = ["C3", "-", "-", "-", "G3", "-", "-", "-", "A3", "-", "-", "-", "E3", "-", "-", "-",
              "F3", "-", "-", "-", "C3", "-", "-", "-", "D3", "-", "-", "-", "G3", "-", "-", "-"]
    bass_b = ["C3", "-", "-", "-", "G3", "-", "-", "-", "A3", "-", "-", "-", "E3", "-", "-", "-",
              "F3", "-", "-", "-", "G3", "-", "-", "-", "C3", "-", "-", "-", "C3", "-", "-", "-"]
    beat = "h...S...h...S...h...S...h...S...".ljust(64, ".")
    for p in range(8):
        a = p < 4
        cells(s, p, 0, lead_a if a else lead_b, LEAD, V_LEAD)
        cells(s, p, 1, ctre_a if a else ctre_b, CTRE, V_CTRE)
        cells(s, p, 2, bass_a if a else bass_b, BASS, V_BASS)
        drums(s, p, beat)
    s.loop_to(7, 62, 0)
    s.write()


# ------------------------------------------------------------- couloir ----
# Marche du matin : Fa majeur, tempo 140, staccato et bondissant.
# Accords : F / Bb / C / F. Contre-chant en blanches.

def song_couloir():
    s = Song("couloir", 9, 140)
    lead_a = ["F4", "-", "G4", "-", "A4", "-", "-", "-", "C5", "-", "A4", "-", "F4", "-", "-", "-",
              "G4", "-", "A4", "-", "B4", "-", "-", "-", "A4", "-", "F4", "-", "C4", "-", "-", "-"]
    lead_b = ["F4", "-", "G4", "-", "A4", "-", "C5", "-", "D5", "-", "C5", "-", "A4", "-", "F4", "-",
              "G4", "-", "A4", "-", "B4", "-", "D5", "-", "C5", "-", "-", "-", "F5", "-", "-", "-"]
    ctre_a = ["C4", "-", "-", "-", "-", "-", "-", "-", "F4", "-", "-", "-", "-", "-", "-", "-",
              "E4", "-", "-", "-", "-", "-", "-", "-", "F4", "-", "-", "-", "-", "-", "-", "-"]
    ctre_b = ["A4", "-", "-", "-", "-", "-", "-", "-", "F4", "-", "-", "-", "-", "-", "-", "-",
              "G4", "-", "-", "-", "B4", "-", "-", "-", "A4", "-", "-", "-", "-", "-", "-", "-"]
    bass_a = ["F3", "-", "F4", "-", "F3", "-", "F4", "-", "A#3", "-", "A#4", "-", "A#3", "-", "A#4", "-",
             "C3", "-", "C4", "-", "C3", "-", "C4", "-", "F3", "-", "F4", "-", "F3", "-", "F4", "-"]
    bass_b = ["F3", "-", "F4", "-", "F3", "-", "F4", "-", "A#3", "-", "A#4", "-", "A#3", "-", "A#4", "-",
              "C3", "-", "C4", "-", "C3", "-", "C4", "-", "F3", "-", "F4", "-", "C3", "-", "C4", "-"]
    beat_a = "K.h.S.h.K.h.S.h.K.h.S.h.K.h.S.h."
    beat_b = "K.h.S.hhK.h.S.h.K.h.S.hhK.h.S.h."
    for p in range(9):
        b = p >= 4
        cells(s, p, 0, lead_a if not b else lead_b, LEAD, V_LEAD)
        cells(s, p, 1, ctre_a if not b else ctre_b, CTRE, V_CTRE)
        cells(s, p, 2, bass_a if not b else bass_b, BASS, V_BASS)
        drums(s, p, beat_b if b else beat_a)
    s.loop_to(8, 62, 0)
    s.write()


# ------------------------------------------------------------- cantine ----
# Rue des commerces au crepuscule : La mineur, tempo 150, riff hypnotique.
# A (0-3) riff, B (4-6) developpement avec motif burgers, C (7-9) crescendo.
# Accords : Am / G / F / E.

def song_cantine():
    s = Song("cantine", 10, 150)
    lead_a = ["A4", "-", "A4", "-", "C5", "-", "A4", "-", "G4", "-", "A4", "-", "E5", "-", "-", "-",
              "A4", "-", "A4", "-", "C5", "-", "A4", "-", "B4", "-", "G4", "-", "A4", "-", "-", "-"]
    lead_b = ["A4", "A4", "F4", "-", "G4", "-", "A4", "-", "C5", "-", "-", "-", "E5", "-", "-", "-",
              "D5", "-", "C5", "-", "B4", "-", "C5", "-", "A4", "-", "-", "-", "-", "-", "-", "-"]
    lead_c = ["E5", "-", "D5", "-", "C5", "-", "B4", "-", "C5", "-", "D5", "-", "E5", "-", "-", "-",
              "A4", "A4", "F4", "-", "G4", "-", "A4", "-", "A4", "-", "-", "-", "-", "-", "-", "-"]
    ctre_a = ["E4", "-", "-", "-", "E4", "-", "-", "-", "C4", "-", "-", "-", "C4", "-", "-", "-",
              "E4", "-", "-", "-", "E4", "-", "-", "-", "D4", "-", "-", "-", "E4", "-", "-", "-"]
    ctre_b = ["C4", "-", "-", "-", "C4", "-", "-", "-", "A3", "-", "-", "-", "A3", "-", "-", "-",
              "G3", "-", "-", "-", "G3", "-", "-", "-", "A3", "-", "-", "-", "E4", "-", "-", "-"]
    ctre_c = ["F4", "-", "-", "-", "F4", "-", "-", "-", "E4", "-", "-", "-", "E4", "-", "-", "-",
              "D4", "-", "-", "-", "D4", "-", "-", "-", "E4", "-", "-", "-", "E4", "-", "-", "-"]
    bass_a = ["A3", "-", "-", "-", "A3", "-", "-", "-", "G3", "-", "-", "-", "G3", "-", "-", "-",
              "F3", "-", "-", "-", "F3", "-", "-", "-", "E3", "-", "-", "-", "E3", "-", "-", "-"]
    bass_b = ["A3", "-", "A3", "-", "A3", "-", "A3", "-", "F3", "-", "F3", "-", "F3", "-", "F3", "-",
              "G3", "-", "G3", "-", "G3", "-", "G3", "-", "E3", "-", "E3", "-", "E3", "-", "E3", "-"]
    bass_c = ["A3", "-", "A3", "-", "A3", "-", "A3", "-", "G3", "-", "G3", "-", "G3", "-", "G3", "-",
              "F3", "-", "F3", "-", "E3", "-", "E3", "-", "A3", "-", "A3", "-", "A3", "-", "A3", "-"]
    beat_a = "K.h.K.h.K.h.K.h.K.h.K.h.K.h.K.h."
    beat_b = "K.h.K.h.K.h.S.h.K.h.K.h.K.h.S.h."
    beat_c = "K.h.K.h.K.h.S.hhK.h.K.h.K.h.S.hh"
    for p in range(10):
        if p <= 3:
            lead, ctre, bass, beat = lead_a, ctre_a, bass_a, beat_a
        elif p <= 6:
            lead, ctre, bass, beat = lead_b, ctre_b, bass_b, beat_b
        else:
            lead, ctre, bass, beat = lead_c, ctre_c, bass_c, beat_c
        cells(s, p, 0, lead, LEAD, V_LEAD)
        cells(s, p, 1, ctre, CTRE, V_CTRE)
        cells(s, p, 2, bass, BASS, V_BASS)
        drums(s, p, beat)
    s.loop_to(9, 62, 0)
    s.write()


# ---------------------------------------------------------------- boss ----
# Boss : La mineur, tempo 160, riff grave martial, basse pulsee en croches.
# A (0-3) riff grave, B (4-7) motif burgers grave, C (8-11) heroique aigu.
# Accords : Am / F / G / E - Am.

def song_boss():
    s = Song("boss", 12, 160)
    lead_a = ["A3", "-", "A3", "-", "E4", "-", "A3", "-", "G3", "-", "G3", "-", "D4", "-", "G3", "-",
              "A3", "-", "A3", "-", "E4", "-", "A3", "-", "C4", "-", "B3", "-", "A3", "-", "-", "-"]
    lead_b = ["A3", "A3", "F3", "-", "G3", "-", "A3", "-", "C4", "-", "B3", "-", "A3", "-", "-", "-",
              "A3", "A3", "F3", "-", "G3", "-", "A3", "-", "E3", "-", "-", "-", "A3", "-", "-", "-"]
    lead_c = ["E4", "-", "E4", "-", "C5", "-", "B4", "-", "A4", "-", "-", "-", "G4", "-", "-", "-",
              "A4", "-", "A4", "-", "E5", "-", "C5", "-", "B4", "-", "-", "-", "A4", "-", "-", "-"]
    ctre_a = ["E4", "-", "-", "-", "-", "-", "-", "-", "D4", "-", "-", "-", "-", "-", "-", "-",
              "E4", "-", "-", "-", "-", "-", "-", "-", "C4", "-", "-", "-", "-", "-", "-", "-"]
    ctre_b = ["C4", "-", "-", "-", "-", "-", "-", "-", "B3", "-", "-", "-", "-", "-", "-", "-",
              "C4", "-", "-", "-", "-", "-", "-", "-", "A3", "-", "-", "-", "-", "-", "-", "-"]
    ctre_c = ["C5", "-", "-", "-", "-", "-", "-", "-", "B4", "-", "-", "-", "-", "-", "-", "-",
              "A4", "-", "-", "-", "-", "-", "-", "-", "E4", "-", "-", "-", "-", "-", "-", "-"]
    bass_a = ["A3", "-", "A3", "-", "A3", "-", "A3", "-", "G3", "-", "G3", "-", "G3", "-", "G3", "-",
              "A3", "-", "A3", "-", "A3", "-", "A3", "-", "E3", "-", "E3", "-", "E3", "-", "E3", "-"]
    bass_b = ["A3", "-", "A3", "-", "A3", "-", "A3", "-", "F3", "-", "F3", "-", "F3", "-", "F3", "-",
              "G3", "-", "G3", "-", "G3", "-", "G3", "-", "A3", "-", "A3", "-", "A3", "-", "A3", "-"]
    bass_c = ["A3", "-", "A3", "-", "A3", "-", "A3", "-", "G3", "-", "G3", "-", "G3", "-", "G3", "-",
              "F3", "-", "F3", "-", "F3", "-", "F3", "-", "E3", "-", "E3", "-", "E3", "-", "E3", "-"]
    beat = "K.h.K.h.S.h.K.h.K.h.K.h.S.h.K.h."
    beat_c = "K.h.K.h.S.hhK.h.K.h.K.h.S.hhK.hh"
    for p in range(12):
        if p <= 3:
            lead, ctre, bass, beat = lead_a, ctre_a, bass_a, beat
        elif p <= 7:
            lead, ctre, bass, beat = lead_b, ctre_b, bass_b, beat
        else:
            lead, ctre, bass, beat = lead_c, ctre_c, bass_c, beat_c
        cells(s, p, 0, lead, LEAD, V_LEAD)
        cells(s, p, 1, ctre, CTRE, V_CTRE)
        cells(s, p, 2, bass, BASS, V_BASS)
        drums(s, p, beat)
    s.loop_to(11, 62, 0)
    s.write()


# ----------------------------------------------------------------- win ----
# Fanfare : Do majeur, tempo 125, arpeges majeurs montants, ~13 s.
def song_win():
    s = Song("win", 2, 125)
    seq = [("C4", 0), ("E4", 2), ("G4", 4), ("C5", 6),
           ("F4", 8), ("A4", 10), ("C5", 12), ("F5", 14),
           ("G4", 16), ("B4", 18), ("D5", 20), ("G5", 22),
           ("C5", 32), ("E5", 34), ("G5", 36), ("C5", 40)]
    roots = {"C4": "C3", "F4": "F3", "G4": "G3", "C5": "C3"}
    for tok, r in seq:
        p, row = r // 32, r % 32
        s.note(p, row, 0, tok, LEAD, V_LEAD)
        s.cut(p, row + 1, 0)
        if r % 8 == 0:
            s.note(p, row, 2, roots[tok], BASS, V_BASS)
            s.cut(p, row + 2, 2)
            s.note(p, row, 1, tok, CTRE, V_CTRE)
            s.cut(p, row + 1, 1)
            s.drum(p, row, N_KICK, V_KICK)
            s.drum(p, row + 2, N_SNARE, V_SNARE)
    s.note(0, 24, 2, "C3", BASS, V_BASS)
    s.note(0, 24, 0, "G4", LEAD, V_LEAD)
    s.cut(0, 26, 0)
    s.note(1, 8, 0, "E5", LEAD, V_LEAD)
    s.cut(1, 10, 0)
    s.drum(1, 10, N_KICK, V_KICK)
    for i in range(12, 28, 2):
        s.drum(1, i, N_HAT, V_HAT)
    s.drum(1, 28, N_KICK, V_KICK)
    s.drum(1, 30, N_SNARE, V_SNARE)
    s.write()


# ---------------------------------------------------------------- lose ----
# Defaite : La mineur, tempo 125, descente sombre resolue sur La grave, ~11 s.
def song_lose():
    s = Song("lose", 2, 125)
    lead = [("E4", 0), ("D4", 4), ("C4", 8), ("B3", 12), ("A3", 16),
            ("G3", 24), ("F3", 28), ("E3", 32), ("A3", 40)]
    for tok, r in lead:
        p, row = r // 32, r % 32
        s.note(p, row, 0, tok, LEAD, V_LEAD)
        s.cut(p, row + 3, 0)
        if tok in ("E4", "B3", "G3", "E3"):
            s.note(p, row, 2, tok, BASS, V_BASS)
            s.cut(p, row + 3, 2)
            s.note(p, row, 1, tok, CTRE, V_CTRE)
            s.cut(p, row + 3, 1)
        if tok in ("A3", "E4", "G3"):
            s.drum(p, row, N_SNARE, V_SNARE)
    s.drum(1, 12, N_KICK, V_KICK)
    s.write()


if __name__ == "__main__":
    song_cour()
    song_couloir()
    song_cantine()
    song_boss()
    song_win()
    song_lose()
    print("music OK")
