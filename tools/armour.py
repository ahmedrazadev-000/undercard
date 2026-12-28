"""Ahmed Raza's armour, described once for the sculptor and the painter. Every field is metres inside the edge of a plate, in body space before the muscle is added."""
import numpy as np
def fields(P):
    X, Y, Z = P[..., 0], P[..., 1], P[..., 2]; ax = np.abs(X); legs = (Y < .98) & (ax < .34); gate = lambda ok: np.where(ok, 0, -1.0)
    def sup(a, A, b, Bk, p=3.2):
        """A rounded plate A by Bk, returned as a true distance so rims keep one width all the way round."""
        f = lambda a_, b_: A * (1 - ((np.abs(a_) / A) ** p + (np.abs(b_) / Bk) ** p) ** (1 / p)); return f(a, b), a, b, f
    def even(t, metres_per_b): f0, a, b, f = t; e = 1e-3; ga = (f(a + e, b) - f(a - e, b)) / (2 * e); gb = (f(a, b + e) - f(a, b - e)) / (2 * e) / metres_per_b; return f0 / np.maximum(np.hypot(ga, gb), .35)
    al = lambda: ((ax - .25) + (1.50 - Y)) * .7071; ang = np.arctan2(Z + .035, ((ax - .25) + (Y - 1.50)) * .7071 + .045); right = gate((X < -.06) & (Y > .95)); arm = gate((ax > .30) & (Y > .75)); th = np.arctan2(ax - .118, Z + .045); lg = gate(legs)
    return {  # name: (distance inside the edge, height off the body, flare at the far edge, how much the body under it is smoothed)
        "pauldron3": (even(sup(al() - .142, .052, ang, 1.55), .09) + right, .010, .003, 26), "pauldron2": (even(sup(al() - .074, .058, ang, 1.72), .10) + right, .018, .004, 26), "pauldron1": (even(sup(al() + .010, .088, ang, 1.95), .10) + right, .030, .006, 26),
        "bracer": (.108 - np.abs(al() - .466) + arm, .009, .003, 26), "belt": (.040 - np.abs(Y - .985) + gate(ax < .34), .009, 0, 260), "plate": (even(sup(X, .108, Y - .985, .074, 2.6), 1) + gate(Z > 0), .020, 0, 260),
        
        "armband": (.019 - np.abs(al() - .175) + gate((X > .30) & (Y > .75)), .007, .001, 40),
        "tasset": (even(sup(Y - .872, .078, th - 1.15, 1.02), .135) + lg, .020, .006, 60), "strapL": (np.minimum(np.minimum(.019 - np.abs(ax - .066), Y - .700 - np.abs(ax - .066) * .9), .955 - Y) + gate(legs & (Z > 0)), .015, .003, 60),
        "shin": (even(sup(Y - .340, .128, th, 1.25), .06) + lg, .013, .003, 26), "knee": (even(sup(Y - .520, .060, th, .95), .08) + lg, .024, 0, 26)}

def spikes(P):
    """Where the studs stand: (plate, score that is lowest at the spot, radius, height). Metres, on the unscaled body."""
    X, Y, Z = P[..., 0], P[..., 1], P[..., 2]; ax = np.abs(X); al = ((ax - .25) + (1.50 - Y)) * .7071; ang = np.arctan2(Z + .035, ((ax - .25) + (Y - 1.50)) * .7071 + .045); th = np.arctan2(ax - .118, Z + .045); out = []
    for a in (-.85, .0, .85): out.append(("pauldron1", np.hypot(al + .012, (ang - a) * .10), .0165, .046))
    for a in (-.55, .55): out.append(("pauldron2", np.hypot(al - .092, (ang - a) * .10), .0125, .032))
    out.append(("pauldron3", np.hypot(al - .162, ang * .09), .0115, .028))
    for sg in (-1, 1):
        for d in (.405, .455, .505): out.append(("bracer", np.hypot(al - d, (ang - .15) * .06) + (X * sg < 0) * 9, .0105, .026))
        out.append(("knee", np.hypot(Y - .520, th * .08) + (X * sg < 0) * 9, .0125, .022))
    return out
GOLD_UV, STRAP_UV = (.4700, .9350), (.400, .550, .830, .885)      # two spots of the body texture that no skin uses: plain gold, and one length of the shoulder belt (left, right, top, bottom)
