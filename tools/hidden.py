"""Every fighter's hidden moves, in one place: the buttons, the choreography, and what each blow does. build_anims.py makes the clips from it; run this file to write src/characters/secrets.json for the game.
Input tokens: P / K = either punch / kick, 1..4 = left punch, right punch, left kick, right kick, "PP" = the same button twice, + = together, F B C = tap forward, back, crouch, FF = dash.
A part is (limb, technique, frames until the next blow lands). A blow is (damage, height, extras)."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
def S(name, input, parts, hits, hint, shot, start, rec=26, **k): return dict(name=name, input=input, parts=parts, hits=hits, hint=hint, shot=shot, start=start, rec=rec, **k)
def table():
    try: from choreo import jab, cross, hook, uppercut, overhand, palm, backfist, hammer, push_kick, roundhouse, side_kick, spin_heel, axe_kick, sweep, low_kick, slash_flat, slash_down, slash_kesa, slash_moon, slash_rise, slash_thrust, slash_leap
    except Exception: raise
    from movesets import spin_arm, stomp, elbow, knee, forearm, shoulder, claw, claw_up, pounce, ice_fist, star_call
    L, R, l, r, X = "LP", "RP", "LK", "RK", "SW"; kn = dict(knock=1); up = lambda v=7.4: dict(launch=v)
    return dict(
     zaryab=[
      S("Double Ember", "PP", [(L, jab(10), 11), (R, cross(14, long=.10), 0)], [(34, "high", {}), (78, "mid", dict(effect="burn", push=3.6))], "The same punch, twice.", "fist", 11, lunge=.40),
      S("Teep and Turn", "KK", [(l, push_kick("L", 13), 22), (r, roundhouse("R", 18, 28, h=1.30), 0)], [(48, "mid", dict(push=1.0)), (96, "mid", dict(knock=1, push=5))], "The same kick, twice.", "low", 14, lunge=.46),
      S("Kite Cutter", "P+K", [(R, uppercut(15, 28, jump=.16), 0)], [(112, "mid", up(8.2))], "A punch and a kick at the same moment.", "under", 15, rec=30, lunge=.40),
      S("Superman Punch", "FP", [(R, cross(16, 28, long=.34, h=1.50), 0)], [(118, "mid", dict(knock=1, push=6, effect="burn"))], "Lean in as you punch.", "fist", 17, lunge=1.10),
      S("Five for the Roof", "PPK", [(L, jab(9), 9), (R, cross(12), 11), (L, hook("L", 12, body=.40), 12), (R, uppercut(13), 15), (r, roundhouse("R", 17, 30, h=1.46), 0)], [(22, "high", {}), (26, "high", {}), (32, "mid", {}), (34, "mid", {}), (88, "mid", dict(knock=1, push=6))], "Two punches are not the end of it.", "side", 10, rec=32, lunge=.40)],
     aya=[
      S("Two Breaths", "PP", [(L, palm(12, side="L", step=.18), 13), (R, cross(13, 24, h=1.26, dip=.06), 0)], [(36, "mid", {}), (76, "mid", dict(push=3.4))], "The same punch, twice.", "three", 12, lunge=.44),
      S("Snow on Snow", "KK", [(l, push_kick("L", 13, h=1.0, snap=True), 21), (r, side_kick("R", 18, 28), 0)], [(42, "mid", dict(push=.9)), (92, "mid", dict(knock=1, push=6.2))], "The same kick, twice.", "low", 14, lunge=.40),
      S("Still Water", "BP", [(R, palm(16, 24, h=1.34, step=.30), 0)], [(128, "mid", dict(knock=1, push=5, effect="slow"))], "Give ground, then punch. Best when they swing first.", "face", 16, parry=[1, 13], lunge=.40),
      S("Glacier Push", "CFP", [(R, palm(20, 34, both=True, step=.44, h=1.28), 0)], [(120, "mid", dict(knock=1, push=7.5, effect="slow"))], "Down, forward, punch.", "three", 19, rec=32, lunge=1.0),
      S("Winter Crane", "14", [(L, jab(10, h=1.50), 25), (r, spin_heel(21, 30, h=1.36), 0)], [(32, "high", {}), (112, "mid", dict(knock=1, push=5.5))], "Left punch, and the right foot already turning.", "side", 10, rec=30, lunge=.40)],
     dorian=[
      S("Double Stitch", "PP", [(L, jab(9, h=1.55), 9), (L, jab(8, h=1.55), 11), (R, cross(13, 25, h=1.52), 0)], [(26, "high", {}), (26, "high", {}), (78, "mid", dict(push=3.4))], "The same punch, twice.", "fist", 10, lunge=.34),
      S("Rib Roast", "KK", [(L, hook("L", 14, body=.46), 14), (R, hook("R", 14, 28, body=.46, step=.18), 0)], [(56, "mid", {}), (86, "mid", dict(push=3, crumple=1))], "He does not kick. Press it twice anyway.", "fist", 15, lunge=.44),
      S("Check Hook", "BP", [(L, hook("L", 15, 25, h=1.52, reach=.80), 0)], [(134, "mid", dict(knock=1, push=5))], "Step back and punch. Best when they swing first.", "face", 14, parry=[1, 11], lunge=.30),
      S("Shovel to the Moon", "P+K", [(R, uppercut(17, 30, h=1.55, jump=.08), 0)], [(122, "mid", up(8.4))], "A punch and a kick at the same moment.", "under", 17, rec=30, lunge=.44),
      S("Championship Rounds", "PPK", [(L, jab(9, h=1.55), 8), (R, cross(11, h=1.52), 10), (L, hook("L", 11, body=.44), 10), (R, hook("R", 11, h=1.50), 11), (L, hook("L", 11, h=1.52), 16), (R, overhand(17, 32, h=1.52), 0)], [(18, "high", {}), (24, "high", {}), (26, "mid", {}), (28, "mid", {}), (28, "mid", {}), (92, "mid", dict(knock=1, push=6))], "Two punches are only the opening.", "side", 9, rec=34, lunge=.34)],
     seoyeon=[
      S("Double Flash", "KK", [(l, roundhouse("L", 13, 20, h=1.06, reach=.94, lean=-16), 20), (r, roundhouse("R", 16, 28, h=1.44, lean=-36), 0)], [(44, "mid", {}), (86, "mid", dict(knock=1, push=4.6))], "The same kick, twice.", "low", 13, lunge=.46),
      S("Static", "PP", [(L, jab(8, h=1.46), 7), (R, cross(9, h=1.44), 8), (L, jab(8, h=1.46), 10), (R, cross(12, 22, h=1.38), 0)], [(18, "high", {}), (20, "high", {}), (20, "high", {}), (62, "mid", dict(effect="shock", push=2.4))], "The same punch, twice.", "side", 9, lunge=.44),
      S("Thunder Lance", "FFK", [(r, side_kick("R", 16, 28, h=1.14), 0)], [(112, "mid", dict(knock=1, push=7, effect="shock"))], "Dash, then kick.", "low", 15, lunge=1.90),
      S("Short Circuit", "14", [(L, cross_l(jab), 24), (r, spin_heel(20, 29, h=1.40), 0)], [(30, "high", {}), (104, "mid", dict(knock=1, push=5))], "Left punch, right kick.", "three", 9, lunge=.44),
      S("Storm Count", "KKP", [(l, low_kick("L", 13), 15), (l, roundhouse("L", 12, 20, h=1.02), 18), (r, roundhouse("R", 14, 24, h=1.40), 22), (R, cross(14, 26, long=.20), 0)], [(26, "low", {}), (30, "mid", {}), (38, "mid", {}), (88, "mid", dict(knock=1, push=6, effect="shock"))], "Two kicks, and then something else.", "side", 13, rec=30, lunge=.44)],
     matteo=[
      S("Twin Shadows", "PP", [(L, jab(9, h=1.46), 11), (R, palm(12, 24, h=1.34, reach=.90), 0)], [(34, "high", {}), (76, "mid", dict(knock=1, push=5))], "The same punch, twice. Bare hands only.", "three", 9, lunge=.62, arm="hands"),
      S("Moonfall", "P+K", [(X, slash_leap(22, 32), 0)], [(146, "mid", dict(knock=1, push=3.2, slam=1))], "A punch and a kick at the same moment.", "over", 21, rec=31, lunge=1.10, arm="sword"),
      S("Between Two Breaths", "FFP", [(X, slash_thrust(16, 29), 0)], [(122, "mid", dict(knock=1, push=7))], "Dash, then punch. He is already past you.", "side", 16, rec=29, lunge=2.20, arm="sword"),
      S("Empty Robe", "BK", [(r, spin_heel(20, 28, h=1.36), 0)], [(108, "mid", dict(knock=1, push=5.5))], "Back away, then kick. Watch the smoke.", "low", 21, blink=9, lunge=.34),
      S("Five Petals", "PPK", [(X, slash_flat(10, 15), 11), (X, slash_kesa(10, 17), 11), (X, slash_flat(10, 15), 12), (X, slash_rise(11, 20), 16), (X, slash_down(14, 32), 0)], [(26, "mid", {}), (26, "mid", {}), (28, "mid", {}), (34, "mid", {}), (92, "mid", dict(knock=1, push=4, slam=1))], "Two punches, then the flower opens.", "three", 11, rec=32, lunge=.70, arm="sword")],
     camille=[
      S("Pas de Deux", "KK", [(l, push_kick("L", 12, h=1.16, snap=True), 20), (r, side_kick("R", 16, 27, h=1.26), 0)], [(40, "mid", dict(push=.8)), (86, "mid", dict(knock=1, push=5))], "The same kick, twice.", "low", 12, lunge=.44),
      S("Sleight of Hand", "PP", [(L, backfist(11), 12), (R, cross(12, 23, h=1.42), 0)], [(32, "high", {}), (66, "mid", dict(drain=18, push=2.8))], "The same punch, twice. Watch their energy.", "face", 11, lunge=.40),
      S("Exit, Stage Left", "BK", [(r, spin_heel(20, 28, h=1.38), 0)], [(114, "mid", dict(knock=1, push=5))], "Back away and kick. She will not be there.", "three", 21, blink=9, lunge=.34),
      S("Trapdoor", "CFK", [(r, sweep(17, 26), 26), (r, axe_kick(20, 28, h=1.0), 0)], [(42, "low", up(5.2)), (84, "mid", dict(knock=1, push=3, slam=1))], "Down, forward, kick.", "low", 16, rec=30, lunge=.44),
      S("Curtain Call", "14", [(L, jab(9, h=1.52), 13), (R, cross(12, h=1.44), 24), (r, spin_heel(19, 30, h=1.40), 0)], [(24, "high", {}), (30, "high", {}), (92, "mid", dict(knock=1, push=5.5))], "Left punch, right kick.", "side", 9, rec=30, lunge=.44)],
     vikram=[
      S("Double Rivet", "PP", [(L, jab(10, h=1.52), 13), (R, cross(14, 26, h=1.46, long=.08), 0)], [(38, "high", {}), (88, "mid", dict(push=4.2))], "The same punch, twice.", "fist", 11, lunge=.40),
      S("Pile Driver", "P+K", [(R, hammer(20, 32, h=1.32), 0)], [(136, "mid", dict(knock=1, push=3, slam=1))], "A punch and a kick at the same moment.", "over", 19, rec=30, lunge=.56),
      S("Railgun", "CFP", [(R, cross(20, 34, long=.36, h=1.42), 0)], [(144, "mid", dict(knock=1, push=8.5, chip=20))], "Down, forward, punch.", "fist", 20, rec=34, lunge=1.50),
      S("Magnet Catch", "BP", [(R, uppercut(16, 27, h=1.50), 0)], [(126, "mid", up(7.2))], "Step back and punch. The arm catches what is thrown at it.", "face", 15, parry=[1, 12], lunge=.34),
      S("Field Drill", "KKP", [(l, low_kick("L", 14), 17), (l, push_kick("L", 13, h=1.04), 23), (R, hook("R", 15, 28, h=1.46), 0)], [(32, "low", {}), (42, "mid", dict(push=.8)), (104, "mid", dict(knock=1, push=6))], "Two kicks set up the arm.", "side", 14, rec=30, lunge=.46)],
     thiago=[
      S("Double Moon", "KK", [(r, spin_heel(19, 26, h=1.18), 28), (r, spin_heel(20, 30, h=1.28), 0)], [(56, "mid", dict(push=.7)), (96, "mid", dict(knock=1, push=5))], "The same kick, twice.", "low", 18, rec=30, lunge=.44),
      S("Broken Wheel", "P+K", [(r, spin_heel(22, 30, h=1.30, hands_down=True), 0)], [(126, "mid", up(7.6))], "A punch and a kick at the same moment.", "under", 21, rec=30, lunge=.40),
      S("Low Tide", "CFK", [(r, sweep(17, 26), 28), (r, spin_heel(20, 30, h=.96), 0)], [(44, "low", up(5.6)), (90, "mid", dict(knock=1, push=5))], "Down, forward, kick.", "low", 16, rec=30, lunge=.50),
      S("Off the Beat", "KP", [(l, push_kick("L", 13, h=1.04), 18), (L, backfist(12), 13), (R, palm(13, 25, h=1.34), 0)], [(38, "mid", dict(push=.8)), (30, "mid", {}), (74, "mid", dict(knock=1, push=4.6))], "Kick first, then the hands.", "side", 13, lunge=.44),
      S("Carnival", "FFK", [(l, roundhouse("L", 13, 22, h=1.10), 21), (r, spin_heel(18, 26, h=1.28), 30), (r, axe_kick(20, 30, h=1.30), 0)], [(34, "mid", {}), (44, "mid", dict(push=.7)), (92, "mid", dict(knock=1, push=4, slam=1))], "Dash, then kick, and let the drums do the rest.", "three", 14, rec=32, lunge=1.10)],
     lin=[
      S("Eight Palms", "PP", [(L, palm(10, side="L", step=.12, h=1.36), 9), (R, palm(10, step=.14, h=1.32), 9), (L, palm(10, side="L", step=.14, h=1.36), 9), (R, palm(12, 26, step=.24, h=1.30), 0)], [(22, "mid", dict(push=.6)), (22, "mid", dict(push=.6)), (24, "mid", dict(push=.6)), (60, "mid", dict(knock=1, push=5))], "The same punch, twice.", "side", 11, lunge=.40),
      S("Empty Step", "BP", [(R, palm(15, 25, h=1.40, low=.06), 0)], [(138, "mid", dict(knock=1, push=6))], "Yield, then answer. Best when they swing first.", "face", 14, parry=[1, 15], lunge=.36),
      S("Heaven and Earth", "P+K", [(R, palm(18, 30, both=True, step=.34, h=1.34), 0)], [(116, "mid", dict(launch=7.8, effect="heavy"))], "A punch and a kick at the same moment.", "under", 17, rec=28, lunge=.66),
      S("Falling Leaves", "KK", [(r, sweep(17, 24), 27), (R, palm(17, 27, h=1.02, step=.34), 0)], [(46, "low", up(6)), (82, "mid", dict(knock=1, push=6))], "The same kick, twice.", "low", 16, rec=28, lunge=.44),
      S("Walking the Circle", "14", [(L, palm(10, side="L", h=1.38), 14), (R, backfist_r(12, 22, h=1.40), 20), (l, push_kick("L", 15, 27, h=1.10), 0)], [(28, "mid", dict(push=.7)), (34, "mid", dict(push=.7)), (86, "mid", dict(knock=1, push=7))], "Left punch, right kick.", "three", 11, rec=28, lunge=.44)],
     nadia=[
      S("Twin Sickles", "PP", [(L, backfist(11), 13), (R, backfist_r(13, 24), 0)], [(36, "high", {}), (76, "mid", dict(push=3.4))], "The same punch, twice.", "fist", 11, lunge=.44),
      S("Crescent Dunes", "KK", [(l, roundhouse("L", 14, 22, h=1.04), 20), (r, spin_heel(18, 29, h=1.36), 0)], [(44, "mid", {}), (92, "mid", dict(knock=1, push=5))], "The same kick, twice.", "low", 14, lunge=.44),
      S("Scorpion", "CFP", [(R, cross(17, 24, dip=.26, h=.94), 21), (R, overhand(18, 30, h=1.44), 0)], [(46, "mid", {}), (96, "mid", dict(knock=1, push=4.6, effect="slow"))], "Down, forward, punch.", "over", 17, rec=30, lunge=.80),
      S("Mirage", "P+K", [(R, hammer(20, 30, h=1.34), 0)], [(112, "mid", dict(knock=1, push=4))], "A punch and a kick at the same moment. Look behind you.", "three", 22, blink=10, rec=28, lunge=.20),
      S("Falcon Returns", "BK", [(r, spin_heel(20, 29, h=1.38), 0)], [(118, "mid", dict(knock=1, push=6))], "Back away, then kick.", "low", 19, lunge=.90)],
     ahmed=[
      S("One, Two, Nothing", "PP", [(R, cross(13, h=1.50), 14), (L, hook("L", 13, 28, h=1.36, step=.20, reach=.92), 0)], [(46, "high", dict(push=.1)), (104, "mid", dict(knock=1, push=5))], "The same punch, twice.", "fist", 13, lunge=.50),
      S("Crown Splitter", "KK", [(l, push_kick("L", 14, h=1.06), 26), (r, axe_kick(22, 31, h=1.44), 0)], [(46, "mid", dict(push=.8)), (110, "mid", dict(knock=1, push=3.6, slam=1))], "The same kick, twice.", "under", 15, rec=30, lunge=.46),
      S("Earthbreaker", "P+K", [(R, hammer(23, 34, h=1.30), 0)], [(160, "mid", dict(knock=1, push=4, slam=1))], "A punch and a kick at the same moment.", "over", 22, rec=32, armor=[5, 21], lunge=.70),
      S("The Beast Runs", "FFP", [(R, cross(18, 32, dip=.12, h=1.24, long=.30), 0)], [(138, "mid", dict(knock=1, push=9))], "Dash, then punch.", "side", 18, rec=32, armor=[2, 16], lunge=1.90),
      S("Undisputed", "PPK", [(L, jab(10, h=1.52), 10), (R, cross(12, h=1.50), 12), (L, hook("L", 12, body=.40), 13), (R, uppercut(14, h=1.52), 24), (R, hammer(20, 34, h=1.34), 0)], [(24, "high", {}), (30, "high", {}), (34, "mid", {}), (38, "mid", {}), (98, "mid", dict(knock=1, push=7))], "Two punches are the undercard.", "three", 11, rec=34, lunge=.46)],
     volt=[
      S("Double Arc", "PP", [(L, jab(8, 10, h=1.44), 8), (R, palm(11, 20, step=.36), 0)], [(26, "high", {}), (66, "mid", dict(push=3))], "The same punch, twice.", "fist", 9, lunge=.40, rec=22),
      S("Skip Step", "KK", [(l, side_kick("L", 12, 18, h=1.0), 14), (r, spin_heel(15, 26, h=1.34), 0)], [(36, "mid", dict(push=.8)), (84, "mid", dict(knock=1, push=5.4))], "The same kick, twice.", "side", 12, lunge=.44),
      S("Nowhere Near", "BP", [(R, cross(16, 28, long=.30, h=1.40), 0)], [(104, "mid", dict(knock=1, push=5, effect="shock"))], "Step back and punch. He is not there when it arrives.", "face", 16, parry=[1, 12], blink=8, lunge=.24),
      S("Third Rail", "FFP", [(R, palm(15, 28, step=.5, h=1.3, reach=1.08), 0)], [(108, "mid", dict(knock=1, push=6.5, effect="shock"))], "Dash, then punch.", "side", 15, rec=28, lunge=2.2),
      S("Six Places at Once", "PPK", [(L, jab(8, h=1.44), 7), (R, cross(10, h=1.42), 8), (L, claw("L", 9), 9), (l, side_kick("L", 11, 16), 12), (r, spin_heel(14, 30, h=1.36), 0)], [(18, "high", {}), (22, "high", {}), (24, "mid", {}), (32, "mid", dict(push=.8)), (84, "mid", dict(knock=1, push=6, effect="shock"))], "Two punches, and then try to count.", "three", 9, rec=30, lunge=.40)],
     iron=[
      S("Open the Gate", "PP", [(L, forearm("L", 12), 15), (R, forearm("R", 15, 30, h=1.08), 0)], [(48, "mid", {}), (96, "mid", dict(push=5, crumple=1))], "The same swing, twice.", "fist", 13, rec=30, lunge=.42),
      S("Keystone", "P+K", [(R, hammer(25, 36, h=.92), 0)], [(164, "mid", dict(knock=1, push=3, slam=1))], "A punch and a kick at the same moment.", "over", 24, rec=35, armor=[2, 23], lunge=.56),
      S("The Ram", "FFP", [(R, shoulder(20, 34, long=.20), 0)], [(144, "mid", dict(knock=1, push=9.5))], "Dash, then punch. Do not stand in front of it.", "side", 20, rec=34, armor=[1, 19], lunge=1.9),
      S("Portcullis", "BP", [(L, forearm("L", 16, 28, h=1.16), 0)], [(138, "mid", dict(knock=1, push=5))], "Step back and punch. The gate comes down on their arm.", "face", 16, parry=[1, 14], rec=30, lunge=.30),
      S("Siege of Nine Days", "KKP", [(l, push_kick("L", 17, h=.82), 26), (L, forearm("L", 14), 17), (R, hammer(21, 38, h=.94, reach=.84), 0)], [(48, "mid", dict(push=.3)), (46, "mid", dict(push=.1)), (102, "mid", dict(knock=1, push=5, slam=1))], "Two kicks at the door, and it opens.", "three", 18, rec=35, lunge=.44)],
     star=[
      S("Two Lanterns", "PP", [(L, elbow("L", 9), 9), (R, elbow("R", 11, 22), 0)], [(32, "high", {}), (72, "high", dict(push=2.6))], "The same elbow, twice.", "fist", 10, rec=22, lunge=.44),
      S("Bamboo Falls", "KK", [(r, low_kick("R", 14), 18), (r, roundhouse("R", 17, 30, h=1.44, lean=-24, follow=.8), 0)], [(40, "low", dict(push=.4)), (94, "mid", dict(knock=1, push=5.4))], "The same kick, twice: low, then high.", "low", 15, lunge=.42),
      S("The Mirror", "BP", [(R, elbow("R", 14, 26, h=1.46), 0)], [(124, "mid", dict(knock=1, push=4.6))], "Step back and punch. She uses their own weight.", "face", 14, parry=[1, 15], lunge=.40),
      S("Moonlit Knee", "FFK", [(r, knee("R", 16, 28, up=.24, long=.24), 0)], [(112, "mid", up(7.8))], "Dash, then kick.", "under", 16, rec=30, lunge=1.7),
      S("Eight Limbs", "PPK", [(L, elbow("L", 9), 9), (R, elbow("R", 10), 11), (l, knee("L", 12, 18), 14), (r, roundhouse("R", 14, h=1.1), 17), (r, knee("R", 17, 32, up=.14), 0)], [(22, "high", {}), (26, "high", {}), (32, "mid", {}), (38, "mid", dict(push=.4)), (82, "mid", up(7.6))], "Two elbows. There are six more where they came from.", "three", 10, rec=32, lunge=.42)],
     rime=[
      S("First Frost", "PP", [(L, palm(11, side="L", h=1.34, reach=1.04), 14), (R, cross(15, 29, h=1.32, long=.08), 0)], [(38, "mid", {}), (90, "mid", dict(push=4, effect="slow"))], "The same hand, twice.", "fist", 12, rec=28, lunge=.36),
      S("Black Ice", "KK", [(l, low_kick("L", 17, h=.34), 22), (l, side_kick("L", 18, 30, h=.96), 0)], [(44, "low", dict(push=.3, effect="slow")), (92, "mid", dict(knock=1, push=5.6))], "The same kick, twice.", "low", 18, lunge=.40),
      S("Icefall", "P+K", [(R, ice_fist(25, 36), 0)], [(152, "mid", dict(knock=1, push=3, slam=1, effect="slow"))], "A punch and a kick at the same moment.", "over", 24, rec=34, armor=[3, 22], lunge=.56),
      S("The Long Night", "BP", [(R, palm(18, 28, h=1.34, reach=1.0, step=.30), 0)], [(136, "mid", dict(knock=1, push=5.5, effect="slow"))], "Step back and punch. He has been waiting for it.", "face", 18, parry=[1, 15], rec=30, lunge=.36),
      S("Glacier", "CFP", [(L, palm(16, side="L", h=1.2, step=.2), 18), (R, cross(17, 34, h=1.24, long=.24), 0)], [(46, "mid", dict(push=.4, effect="slow")), (104, "mid", dict(knock=1, push=7.5))], "Down, forward, punch. Slow, and it does not stop.", "side", 17, rec=33, armor=[2, 14], lunge=.90)],
     beast=[
      S("Both Hands", "PP", [(L, claw("L", 9), 11), (R, claw("R", 12, 24), 0)], [(32, "mid", {}), (78, "mid", dict(push=3.4))], "The same claw, twice.", "side", 10, rec=24, lunge=.44),
      S("Skinner", "P+K", [(L, claw_up(16, 29), 0)], [(120, "mid", dict(launch=8, drain=14))], "A punch and a kick at the same moment.", "under", 16, rec=30, lunge=.46),
      S("Out of the Dark", "FFP", [(R, pounce(18, 31), 0)], [(126, "mid", dict(knock=1, push=5.5))], "Dash, then punch. All of him at once.", "over", 18, rec=31, lunge=2.1),
      S("Hamstring Bite", "CFK", [(R, claw("R", 15, 22, low=True), 20), (L, claw_up(15, 28), 0)], [(44, "low", dict(push=.1)), (84, "mid", up(7.6))], "Down, forward, kick.", "low", 15, rec=30, lunge=.46),
      S("Feeding Time", "PPK", [(L, claw("L", 9), 10), (R, claw("R", 11), 11), (L, claw("L", 11), 12), (R, claw("R", 13, high=True), 20), (R, pounce(18, 34), 0)], [(24, "mid", {}), (26, "mid", {}), (28, "mid", {}), (34, "mid", dict(drain=10)), (84, "mid", dict(knock=1, push=5))], "Two claws, and he stops counting.", "three", 10, rec=33, lunge=.44)],
     titan=[
      S("Twin Pistons", "PP", [(L, jab(11, h=1.20), 12), (R, cross(14, 28, h=1.18, long=.14), 0)], [(42, "high", {}), (92, "mid", dict(push=4.8))], "The same punch, twice.", "fist", 12, lunge=.44),
      S("Pile Bunker", "P+K", [(R, hammer(23, 34, h=1.02), 0)], [(152, "mid", dict(knock=1, push=3.4, slam=1))], "A punch and a kick at the same moment.", "over", 22, rec=32, armor=[4, 20], lunge=.60),
      S("Rail Drive", "FFP", [(R, cross(19, 33, h=1.18, long=.24), 0)], [(140, "mid", dict(knock=1, push=9, effect="shock"))], "Dash, then punch.", "side", 19, rec=33, armor=[2, 14], lunge=2.0),
      S("Intercept Protocol", "BP", [(R, uppercut(17, 29, h=1.24), 0)], [(130, "mid", up(7.4))], "Step back and punch. It has already worked out the angle.", "face", 17, parry=[1, 12], lunge=.36),
      S("Demolition Sequence", "PPK", [(L, jab(11, h=1.20), 10), (R, cross(12, h=1.20), 12), (L, hook("L", 13, h=1.0), 14), (R, uppercut(15, h=1.22), 24), (R, hammer(21, 35, h=.98), 0)], [(26, "high", {}), (30, "high", {}), (34, "mid", {}), (38, "mid", {}), (96, "mid", dict(knock=1, push=6, slam=1, effect="shock"))], "Two punches start the sequence.", "three", 12, rec=34, lunge=.44)],
     vorga=[
      S("Wing Over Wing", "PP", [(L, backfist(13, h=1.08, reach=1.0), 17), (R, hook("R", 17, 32, h=1.04, reach=1.0, step=.28), 0)], [(52, "mid", {}), (104, "mid", dict(knock=1, push=5.5))], "The same swing, twice.", "side", 14, rec=32, lunge=.46),
      S("Falling Nest", "P+K", [(R, hammer(26, 38, h=.90), 0)], [(168, "mid", dict(knock=1, push=3, slam=1))], "A punch and a kick at the same moment.", "over", 25, rec=36, armor=[3, 24], lunge=.62),
      S("Migration", "FFP", [(R, spin_arm(23, 34, h=1.0), 0)], [(146, "mid", dict(knock=1, push=8.5))], "Dash, then punch. Mind the wings.", "side", 23, rec=34, armor=[2, 18], lunge=1.80),
      S("Mating Call", "BP", [(R, uppercut(19, 31, h=1.14), 0)], [(136, "mid", up(8.0))], "Step back and punch.", "under", 19, armor=[1, 16], rec=31, lunge=.42),
      S("Murmuration", "KKP", [(l, push_kick("L", 18, h=.78), 26), (L, backfist(15, h=1.06, reach=1.0), 19), (R, spin_arm(22, 34, h=1.0), 0)], [(46, "mid", dict(push=.7)), (44, "mid", {}), (98, "mid", dict(knock=1, push=7))], "Two kicks, and then the whole flock.", "three", 18, rec=34, lunge=.50)],
     drakor=[
      S("No Quarter", "PP", [(L, hook("L", 11, h=1.26), 13), (R, overhand(15, 27, h=1.26), 0)], [(42, "high", {}), (92, "mid", dict(push=4, crumple=1))], "The same punch, twice.", "fist", 12, lunge=.46),
      S("Headsman", "P+K", [(R, hammer(21, 32, h=1.12), 0)], [(144, "mid", dict(knock=1, push=3, slam=1))], "A punch and a kick at the same moment.", "over", 20, rec=31, armor=[4, 18], lunge=.62),
      S("Charge of One", "FFK", [(l, push_kick("L", 16, 28, h=.96), 0)], [(128, "mid", dict(knock=1, push=9))], "Dash, then kick.", "low", 16, rec=30, lunge=1.90),
      S("Blood Price", "BP", [(R, uppercut(16, 28, h=1.28), 0)], [(126, "mid", dict(launch=7.4, drain=16))], "Step back and punch. He takes something for himself.", "face", 16, armor=[1, 12], lunge=.38),
      S("Five Conquered Cities", "PPK", [(L, jab(10, h=1.28), 10), (R, cross(12, h=1.26), 12), (L, hook("L", 12, h=1.04), 13), (R, hook("R", 14, h=1.24), 18), (R, hammer(19, 34, h=1.10), 0)], [(26, "high", {}), (30, "high", {}), (32, "mid", {}), (38, "mid", {}), (98, "mid", dict(knock=1, push=6))], "Two punches are a declaration of war.", "side", 11, rec=33, lunge=.46)],
     magnar=[
      S("Rockfall", "PP", [(L, hook("L", 14, h=1.12, reach=.90), 18), (R, overhand(18, 33, h=1.12, reach=.94), 0)], [(56, "mid", {}), (108, "mid", dict(push=4.4, crumple=1))], "The same punch, twice.", "fist", 15, rec=32, lunge=.42),
      S("Continental Drift", "P+K", [(R, hammer(27, 40, h=.86), 0)], [(178, "mid", dict(knock=1, push=3, slam=1, effect="burn"))], "A punch and a kick at the same moment.", "over", 26, rec=38, armor=[2, 25], lunge=.52),
      S("Landslide", "FFP", [(R, cross(21, 36, h=1.06, long=.26), 0)], [(150, "mid", dict(knock=1, push=9.5))], "Dash, then punch. Nothing stops it.", "side", 21, rec=35, armor=[2, 19], lunge=1.70),
      S("Aftershock", "CFK", [(l, stomp(20, 26), 28), (R, uppercut(18, 32, h=1.10, reach=.80), 0)], [(48, "low", dict(push=.05)), (98, "mid", up(7.6))], "Down, forward, kick.", "low", 20, rec=32, lunge=.44),
      S("Tectonic Verdict", "KKP", [(l, push_kick("L", 18, h=.80), 27), (L, hook("L", 16, h=1.08, reach=.90), 20), (R, overhand(22, 38, h=.98, reach=1.0), 0)], [(50, "mid", dict(push=.7)), (48, "mid", dict(push=.1)), (106, "mid", dict(knock=1, push=5, slam=1, effect="burn"))], "Two kicks, and the plate moves.", "three", 19, rec=36, lunge=.44)])
def backfist_r(I, r=24, h=1.45, reach=.94):
    from movesets import backfist_r as f
    try: return f(I, r, h=h, reach=reach)
    except TypeError: return f(I, r)
def cross_l(jab): return jab(8, h=1.46)
def clips(who):
    """name -> (limb of the first blow, (frames, keys, impact))"""
    from choreo import chain; out = {}
    for i, s in enumerate(table()[who]):
        p = s["parts"]; n, keys, I = p[0][1] if len(p) == 1 else chain([(t, g) for _, t, g in p], charge=p[0][1][2], dip=False); out[f"h{i + 1}"] = (p[0][0], (n, keys, I))
    return out
if __name__ == "__main__":
    LIMB = dict(SW="blade", LP="handL", RP="handR", LK="footL", RK="footR"); out = {}
    for who, L in table().items():
        out[who] = []
        for s in L:
            at, hits = 0, []
            for (limb, _, gap), (dmg, height, x) in zip(s["parts"], s["hits"]): hits.append(dict(at=at, limb=LIMB[limb], damage=dmg, height=height, **{{"knock": "knockdown"}.get(k, k): (True if v == 1 and k in ("knock", "slam", "crumple") else v) for k, v in x.items()})); at += gap
            out[who].append(dict(name=s["name"], input=s["input"], hint=s["hint"], shot=s["shot"], startup=s["start"], recovery=s["rec"], lunge=s["lunge"], hits=hits, **{k: s[k] for k in ("armor", "parry", "blink", "arm") if k in s}))
    p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../src/characters/secrets.json"); json.dump(out, open(p, "w"), separators=(",", ":")); print({k: [x["name"] + " " + x["input"] for x in v] for k, v in out.items()})
