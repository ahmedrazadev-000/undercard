"""One mixing desk for every voice in the game, in the fights and in the story: the same loudness for everybody, a sound of their own for each.
A line goes through: equaliser of its speaker, compressor, loudness match (K-weighted), soft limiter. The length never changes, so every index stays true."""
import subprocess, numpy as np
from scipy.signal import butter, sosfilt, lfilter
SR = 44100
def ff(x, af, ch=1, cx=False): return np.frombuffer(subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-", *(["-filter_complex", af] if cx else ["-af", af]), "-f", "f32le", "-ac", str(ch), "-ar", str(SR), "-"], input=x.astype("<f4").tobytes(), capture_output=True, check=True).stdout, "<f4").astype("f8")
def fit(x, n): x = x[:n]; return np.r_[x, np.zeros(n - len(x))]
_r = np.random.default_rng(7)
def smooth(n, k): v = _r.normal(0, 1, n // k + 4); return np.interp(np.arange(n) / k, np.arange(len(v)), v)
bp = lambda x, lo, hi: sosfilt(butter(2, [lo, hi], "band", fs=SR, output="sos"), x); lp = lambda x, f: sosfilt(butter(3, f, fs=SR, output="sos"), x)
E = lambda f, g, w=1.0: f"equalizer=f={f}:t=q:w={w}:g={g}"
# who sounds like what: filters in front of the compressor
TONE = dict(
  zaryab=["highpass=f=75", E(190, 2.5), E(420, -2), E(2900, 3.5), E(7500, 1.5)],            # warm chest, clear edge
  aya=["highpass=f=130", E(320, -2.5), E(3600, 3.5), "treble=g=3.5:f=9000"],                 # thin cold air
  dorian=["highpass=f=60", E(125, 4.5), E(480, -2.5), E(1000, 1.5), E(2500, 3.5)],           # an old barrel
  seoyeon=["highpass=f=160", E(450, -2), E(4200, 4), "treble=g=2.5:f=8500"],                 # bright and near
  matteo=["highpass=f=60", E(110, 3), E(330, -4), E(2400, 5.5, .8), E(5200, 2.5)],            # low and dry, close to the ear
  camille=["highpass=f=120", E(260, 1.5), E(700, -2), E(3200, 2.5), "treble=g=4:f=10000"],   # silk and breath
  vikram=["highpass=f=95", E(170, 1.5), E(600, -2), E(1700, 4, .8), E(3400, 2)],             # a radio voice
  thiago=["highpass=f=85", E(210, 2), E(500, -1.5), E(3000, 3), "treble=g=2.5:f=8000"],      # open, laughing
  lin=["highpass=f=120", E(240, 2), E(520, -2.5), E(2100, 3), E(5200, 1.5)],                 # round and still
  nadia=["highpass=f=95", E(180, 3), E(480, -2), E(2700, 4), E(6500, 1)],                    # low and dry
  ahmed=["highpass=f=34", E(62, 6, 1.1), E(130, 4), E(420, -3), E(2500, 5.5, .8), E(5200, 2)],  # too big for the room, and every word still plain
  announcer=["highpass=f=80", E(160, 2), E(450, -2), E(2900, 3.5), "treble=g=2:f=8000"])
_k = None
def loud(x):
    """K-weighted level of the parts where somebody is speaking, in dB."""
    b, a = [1.53512485958697, -2.69169618940638, 1.19839281085285], [1, -1.69065929318241, .73248077421585]; c, d = [1, -2, 1], [1, -1.99004745483398, .99007225036621]; y = lfilter(c, d, lfilter(b, a, x)); n = 1764
    if len(y) < n: return 10 * np.log10((y ** 2).mean() + 1e-9) - .7
    e = np.array([(y[i:i + n] ** 2).mean() for i in range(0, len(y) - n + 1, n // 2)]); e = e[e > e.max() * .02]; return 10 * np.log10(e.mean() + 1e-9) - .7
def limit(x, top=.93): a = np.abs(x); k = .62; return np.where(a <= k, x, np.sign(x) * (k + (top - k) * np.tanh((a - k) / (top - k))))
def master(x, who, goal=-14.0, ratio=4):
    """Whole line in, whole line out, same length."""
    n = len(x); y = fit(ff(np.r_[x, np.zeros(2000)], ",".join(TONE.get(who, TONE["announcer"])) + f",acompressor=threshold=-26dB:ratio={ratio}:attack=4:release=110:knee=6:makeup=3"), n)
    for _ in range(3): y = limit(y * 10 ** (min(24, goal - loud(y)) / 20))
    f = min(120, n // 8); y[:f] *= np.linspace(0, 1, f); y[-f * 3:] *= np.linspace(1, 0, f * 3); return y
def beast(x, deep=1.0):
    """The boss: three semitones and more below himself with the throat of a bigger body, the same words growled an octave under it, and flesh that rattles. The consonants of the real voice stay on top, so he can be understood."""
    n = len(x); z = ff(x, f"[0]asplit[a][b];[a]rubberband=pitch={.87 * deep:.3f}:formant=shifted[c];[b]rubberband=pitch={.5 * deep:.3f}:formant=shifted[d];[c][d]amerge=inputs=2", 2, True).reshape(-1, 2); a, b = fit(z[:, 0], n), fit(z[:, 1], n)
    t = np.arange(n) / SR; tear = (.5 + .5 * np.sin(2 * np.pi * 33 * t + 2 * smooth(n, 3000))) ** 1.4; y = a + np.tanh(lp(b, 1700) * 3.4) * .27 * (.35 + .85 * tear); y = y + .45 * bp(y, 60, 180) + .30 * sosfilt(butter(2, 2600, "high", fs=SR, output="sos"), x); y = np.tanh(y * 1.2); return y * (np.sqrt((x ** 2).mean()) / (np.sqrt((y ** 2).mean()) + 1e-9))
