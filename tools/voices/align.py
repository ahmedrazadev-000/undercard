"""Which mouth shape belongs to which moment. A recogniser is given the words and finds where each sound begins; the loudness says how wide. One letter and one digit for every 20 ms."""
import re, numpy as np, pocketsphinx as ps
from scipy.signal import resample_poly
SHAPE = {**dict.fromkeys("P B M".split(), "M"), **dict.fromkeys("F V".split(), "F"), **dict.fromkeys("TH DH".split(), "T"), **dict.fromkeys("T D N L".split(), "D"), **dict.fromkeys("K G NG HH".split(), "K"), **dict.fromkeys("S Z".split(), "S"), **dict.fromkeys("CH JH SH ZH".split(), "C"), **dict.fromkeys("R ER".split(), "R"), **dict.fromkeys("W UW UH".split(), "W"), **dict.fromkeys("AO OW OY".split(), "O"), **dict.fromkeys("AA AE AH AY AW".split(), "A"), **dict.fromkeys("EH EY".split(), "E"), **dict.fromkeys("IY IH Y".split(), "I")}
GLIDE = dict(AY="I", AW="W", OW="W", OY="I", EY="I")
EXTRA = dict(zaryab="Z AA R Y AA B", malik="M AA L IH K", aya="AY AH", morikawa="M AO R IH K AA W AH", dorian="D AO R IY AH N", matteo="M AH T EY OW", ferrante="F ER AA N T EY", camille="K AH M IY L", nwahray="N W AA R EY", vikram="V IH K R AH M", rathore="R AH T AO R", thiago="T IY AA G OW", brandow="B R AE N D AW", lin="L IH N", nadia="N AA D IY AH", sayed="S AY EH D", ahmed="AA M EH D", raza="R AA Z AH", undercard="AH N D ER K AA R D", suh="S AH", yun="Y AH N", lahore="L AH HH AO R", meridian="M ER IH D IY AH N", hahn="HH AA N", heena="HH IY N AH", crane="K R EY N", sakkara="S AH K AA R AH")
D = None
def letters(w):
    """Good enough for a name nobody has in a dictionary."""
    T = dict(a="AH", b="B", c="K", d="D", e="EH", f="F", g="G", h="HH", i="IH", j="JH", k="K", l="L", m="M", n="N", o="OW", p="P", q="K", r="R", s="S", t="T", u="UW", v="V", w="W", x="K S", y="IY", z="Z"); w = w.replace("sh", "S").replace("ch", "C").replace("th", "T").replace("ee", "Y"); U = dict(S="SH", C="CH", T="TH", Y="IY"); return " ".join(U.get(c) or T.get(c, "") for c in w if c in U or c in T)
def phones(x, text):
    global D
    if D is None: D = ps.Decoder(lm=None, loglevel="FATAL", samprate=16000)
    ws = re.sub(r"[^a-z' ]", " ", text.lower().replace("-", " ")).split(); ws = [w.strip("'") for w in ws if w.strip("'")]
    for w in ws:
        if D.lookup_word(w) is None: D.add_word(w, EXTRA.get(w) or letters(w), True)
    y = resample_poly(np.r_[np.zeros(4410), x, np.zeros(4410)], 160, 441); y = (y / (np.abs(y).max() + 1e-9) * 24000).astype("<i2").tobytes()
    def run(): D.start_utt(); D.process_raw(y, full_utt=True); D.end_utt()
    D.set_align_text(" ".join(ws)); run()
    if D.hyp() is None: return None
    seg = [(g.word, g.start_frame, g.end_frame + 1) for g in D.seg()]
    try: D.set_alignment(); run(); A = D.get_alignment(); return [(p.name, p.start / 100 - .1, p.duration / 100) for w in A for p in w]
    except RuntimeError: pass
    o = []      # words are placed; share each word out between its sounds, vowels longer
    for w, a, b in seg:
        if w in ("<s>", "</s>", "<sil>", "(NULL)", "[NOISE]", "[SPEECH]"): continue
        P = (D.lookup_word(w) or "").split()
        if not P: continue
        z = np.array([1.9 if p[0] in "AEIOU" else 1.0 for p in P]); z = np.r_[0, np.cumsum(z) / z.sum()] * (b - a) + a; o += [(p, z[i] / 100 - .1, (z[i + 1] - z[i]) / 100) for i, p in enumerate(P)]
    return o or None
def track(x, SR, ph=None, open_=False):
    """The string for one clip. Without sounds (`ph`), a cry: the mouth simply follows the voice."""
    n = int(np.ceil(len(x) / SR * 50)); k = SR // 50; e = np.array([np.sqrt((x[max(0, i * k - k // 2):i * k + k + k // 2] ** 2).mean() + 1e-12) for i in range(n)]); top = np.percentile(e, 95) + 1e-9; v = np.clip(e / top, 0, 1.1); out = ["_"] * n
    if ph:
        for p, a, d in ph:
            if p in ("SIL", "+SPN+", "+NSN+", "(NULL)"): continue
            i, j = int(round(a * 50)), max(int(round(a * 50)) + 1, int(round((a + d) * 50)))
            for q in range(max(0, i), min(n, j)): out[q] = GLIDE[p] if p in GLIDE and q >= i + (j - i) * .62 else SHAPE.get(p, "_")
    else: out = ["H" if z > .10 else "_" for z in v]
    # the mouth is shut where nothing is heard, whatever the words say, except in the short hold of a closed consonant
    return "".join(("_0" if (z < .035 and c != "M") or c == "_" else c + str(int(np.clip(round(z ** .7 * 8 + 1), 1, 9)))) for c, z in zip(out, v))
