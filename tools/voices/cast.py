"""Who speaks how. mix: blend of the model's speaker styles. size: below 1 a bigger body and lower voice. eq: chest, body, presence, air in dB beside normal loud speech. low: nothing below this. weight, grit: overtones of chest and throat. talk, shout: speed. goal: loudness of speech."""
V = dict(
  zaryab=dict(mix={5: .7, 7: .3}, size=.93, eq=(3, 0, 1.5, 0), low=75, weight=.8, grit=.30, talk=1.02, shout=1.08),       # a teacher on fire: warm, then burning
  aya=dict(mix={0: 1.0}, size=.97, eq=(0, -1, 1.5, 3), low=130, weight=.2, grit=0, talk=.95, shout=1.0),                      # quiet, exact, cold
  dorian=dict(mix={9: 1.25, 8: -.25}, size=.90, eq=(5, 1, 2, -1), low=58, weight=1.2, grit=.55, talk=.95, shout=1.05),      # an old barrel full of gravel
  seoyeon=dict(mix={1: 1.25, 3: -.25}, size=1.05, eq=(-1, -1, 2.5, 3), low=160, weight=.1, grit=0, talk=1.14, shout=1.18),  # bright, bored, quicker than her own sentences
  matteo=dict(mix={6: 1.3, 5: -.3}, size=.94, eq=(4, -2, 3, 2), low=60, weight=.9, grit=.12, talk=.92, shout=.97),          # dark, close, controlled
  camille=dict(mix={3: 1.25, 1: -.25}, size=.95, eq=(1, 0, 1, 4), low=115, weight=.3, grit=0, talk=.97, shout=1.04),        # silk
  vikram=dict(mix={7: 1.0}, size=.92, eq=(2, 0, 3.5, -1), low=75, weight=.7, grit=.30, metal=.16, talk=1.06, shout=1.12),   # orders through a helmet
  thiago=dict(mix={8: 1.0}, size=1.06, eq=(1, 0, 2, 2), low=90, weight=.5, grit=.08, talk=1.10, shout=1.14),                # laughs first
  lin=dict(mix={4: 1.0}, size=.94, eq=(1, 1, 1.5, 0), low=115, weight=.4, grit=0, talk=.90, shout=.98),                     # a master correcting a student
  nadia=dict(mix={2: .85, 6: .15}, size=.86, eq=(3, 1, 2, 0), low=85, weight=.8, grit=.22, talk=.93, shout=1.04),           # low and certain
  ahmed=dict(mix={6: .55, 9: .45}, size=.80, eq=(7, 0, 3.5, 1), low=40, weight=1.5, grit=.55, under=.55, talk=.88, shout=.96, goal=-11.8),   # too big for the room
  announcer=dict(mix={7: .5, 5: .5}, size=.86, eq=(4, 0, 2.5, 1), low=65, weight=1.0, grit=.20, talk=1.0, shout=1.02),
  narrator=dict(mix={5: .6, 9: .4}, size=.93, eq=(4, 0, 1.5, 1), low=65, weight=.7, grit=0, talk=.93, shout=.95),
  # the four from outside. New names go to the end: the recorder counts them.
  titan=dict(mix={7: .7, 6: .3}, size=.84, eq=(5, -1, 4, 2), low=48, weight=1.3, grit=.35, metal=.50, robot=.55, talk=.96, shout=1.0, goal=-12.2),      # spoken by a chest made of plate
  vorga=dict(mix={9: .7, 6: .3}, size=.70, eq=(7, 0, 4, 1), low=36, weight=1.7, grit=.80, under=.75, talk=.92, shout=.98, goal=-11.8),      # a throat as long as an arm
  drakor=dict(mix={6: 1.15, 7: -.15}, size=.85, eq=(5, 0, 3.5, 1), low=50, weight=1.3, grit=.62, under=.22, talk=.94, shout=1.04, goal=-12.0),      # orders given over the noise of a battle
  magnar=dict(mix={9: .55, 5: .45}, size=.67, eq=(8, 1, 3.5, -1), low=34, weight=1.8, grit=.90, under=.70, rumble=.50, talk=.86, shout=.92, goal=-11.8),      # rock moving on rock
  volt=dict(mix={8: .55, 5: .45}, size=.99, eq=(1, -1, 3, 3), low=95, weight=.45, grit=.10, talk=1.24, shout=1.26),      # already at the end of the sentence
  iron=dict(mix={5: .75, 9: .25}, size=.76, eq=(7, 1, 2.5, -2), low=40, weight=1.6, grit=.42, metal=.22, talk=.84, shout=.92, goal=-12.0),      # an old bell
  star=dict(mix={4: .55, 1: .45}, size=.99, eq=(1, 0, 2, 2), low=135, weight=.35, grit=.05, talk=1.02, shout=1.12),      # a teacher who is enjoying this
  rime=dict(mix={6: .75, 5: .25}, size=.86, eq=(3, -3, 2, 5), low=52, weight=.8, grit=.06, under=.18, talk=.80, shout=.90, goal=-12.6),      # breath on a window
  beast=dict(mix={9: 1.2, 7: -.2}, size=.74, eq=(6, -1, 5, 1), low=40, weight=1.5, grit=1.0, under=.60, rumble=.25, talk=.98, shout=1.06, goal=-11.8))      # words are the difficult part
