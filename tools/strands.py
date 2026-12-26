"""Paints real hair fibres. Follows the comb direction through fine noise, so every strand is a long thin line instead of a square dot. Value = how far that strand reaches out of the head.
usage: python strands.py <work dir> <fighter ...>   ->  public/textures/<id>_strand.webp"""
import sys, os, cv2, numpy as np
W, IDS = sys.argv[1], sys.argv[2:]; N = 2048; BACK = {"zaryab", "vikram", "ahmed"}; OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../public/textures")
for who in IDS:
    c = cv2.cvtColor(cv2.imread(f"{W}/tex/{who}_comb.png"), cv2.COLOR_BGR2RGB); g = cv2.cvtColor(cv2.imread(f"{W}/tex/{who}_groom.png"), cv2.COLOR_BGR2RGB)[..., 0]
    d = cv2.resize(c, (N, N), interpolation=cv2.INTER_CUBIC).astype(np.float32) / 255 * 2 - 1; d = d[..., :2].copy()
    if who in BACK:      # short hair swept over the skull: the direction is set in space, then carried into the texture
        P = cv2.GaussianBlur(cv2.resize(np.load(f"{W}/{who}_detail.npz")["pos_h"].astype(np.float32), (N, N), interpolation=cv2.INTER_LINEAR), (0, 0), 6); Pu, Pv = cv2.Sobel(P, cv2.CV_32F, 1, 0, ksize=5), cv2.Sobel(P, cv2.CV_32F, 0, 1, ksize=5)
        F = np.stack([P[..., 0] * 1.2, np.full((N, N), -.55, np.float32), np.full((N, N), -1, np.float32)], -1); a, b, e = (Pu * Pu).sum(-1), (Pu * Pv).sum(-1), (Pv * Pv).sum(-1); r, s = (F * Pu).sum(-1), (F * Pv).sum(-1); D = a * e - b * b; ok = D > 1e-12 * np.maximum(a * e, 1e-20) + 1e-18
        q = np.stack([np.where(ok, (r * e - s * b) / np.where(ok, D, 1), 0), np.where(ok, (s * a - r * b) / np.where(ok, D, 1), 0)], -1); v, u = np.mgrid[0:N, 0:N].astype(np.float32) / N; use = ok & ~((v > .34) | ((v > .165) & (np.abs(u - .5) < .17))); d[use] = q[use]
    d = cv2.GaussianBlur(d / np.maximum(np.linalg.norm(d, axis=-1, keepdims=True), 1e-6), (0, 0), 9)
    rng = np.random.default_rng(sum(map(ord, who))); jit = cv2.GaussianBlur(rng.standard_normal((N, N)).astype(np.float32), (0, 0), 14); jit *= .075 / jit.std(); an = np.arctan2(d[..., 1], d[..., 0]) + jit; d = np.stack([np.cos(an), np.sin(an)], -1).astype(np.float32)
    noise = cv2.GaussianBlur(rng.random((N, N)).astype(np.float32), (0, 0), .62); yy, xx = np.mgrid[0:N, 0:N].astype(np.float32); acc = np.zeros((N, N), np.float32); wt = 0.
    for sg in (1, -1):
        x, y = xx.copy(), yy.copy()
        for k in range(34):
            w = np.cos(k / 34 * np.pi / 2); acc += w * cv2.remap(noise, x, y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT); wt += w; st = cv2.remap(d, x, y, cv2.INTER_NEAREST, borderMode=cv2.BORDER_REPLICATE); x += st[..., 0] * sg * 1.4; y += st[..., 1] * sg * 1.4
    acc /= wt; clump = cv2.GaussianBlur(acc, (0, 0), 7); a = (acc - clump) / acc.std() + (clump - clump.mean()) / clump.std() * .35; rk = np.argsort(np.argsort(a[::4, ::4].ravel())); lo = np.sort(a[::4, ::4].ravel()); im = np.interp(a, lo, np.linspace(0, 1, len(lo)))
    m = cv2.dilate(cv2.resize(g, (N, N)), np.ones((25, 25), np.uint8)) > 8; im = np.where(m, im, .5); cv2.imwrite(f"{OUT}/{who}_strand.webp", np.clip(im * 255, 0, 255).astype(np.uint8), [cv2.IMWRITE_WEBP_QUALITY, 74]); print(who, os.path.getsize(f"{OUT}/{who}_strand.webp") // 1024, "KB", flush=True)
