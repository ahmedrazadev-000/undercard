"""Ahmed Raza's armour, described once for the sculptor and the painter. Every field is metres inside the edge of a plate, in body space before the muscle is added."""
import numpy as np
def fields(P):
    X, Y, Z = P[..., 0], P[..., 1], P[..., 2]; ax = np.abs(X); legs = (Y < .98) & (ax < .34); gate = lambda ok: np.where(ok, 0, -1.0)
    def sup(a, A, b, Bk, p=3.2):
        """A rounded plate A by Bk, returned as a true distance so rims keep one width all the way round."""
        f = lambda a_, b_: A * (1 - ((np.abs(a_) / A) ** p + (np.abs(b_) / Bk) ** p) ** (1 / p)); return f(a, b), a, b, f
    def even(t, metres_per_b): f0, a, b, f = t; e = 1e-3; ga = (f(a + e, b) - f(a - e, b)) / (2 * e); gb = (f(a, b + e) - f(a, b - e)) / (2 * e) / metres_per_b; return f0 / np.maximum(np.hypot(ga, gb), .35)
    al = lambda: ((ax - .25) + (1.50 - Y)) * .7071; ang = np.arctan2(Z + .035, ((ax - .25) + (Y - 1.50)) * .7071 + .045); left = gate((X > .06) & (Y > .95)); arm = gate((ax > .30) & (Y > .75)); th = np.arctan2(ax - .118, Z + .045); lg = gate(legs)
    return {  # name: (distance inside the edge, height off the body, flare at the far edge, how much the body under it is smoothed)
        "pauldron3": (even(sup(al() - .135, .050, ang, 1.45), .09) + left, .010, .003, 26), "pauldron2": (even(sup(al() - .070, .056, ang, 1.60), .10) + left, .018, .004, 26), "pauldron1": (even(sup(al() + .012, .076, ang, 1.72), .10) + left, .027, .004, 26),
        "bracer": (.108 - np.abs(al() - .466) + arm, .009, .003, 26), "belt": (.040 - np.abs(Y - .985) + gate(ax < .34), .009, 0, 260), "plate": (even(sup(X, .098, Y - .985, .066, 2.4), 1) + gate(Z > 0), .020, 0, 260),
        "shin": (even(sup(Y - .345, .125, th, 1.25), .06) + lg, .013, .003, 26), "knee": (even(sup(Y - .515, .050, th, .95), .07) + lg, .020, 0, 26)}
