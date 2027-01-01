"""The reduced skeleton every spectator shares. Parents come first."""
BONES = ['Pelvis', 'Spine', 'Spine1', 'Spine2', 'Neck', 'Head', 'MJaw', 'L Clavicle', 'L UpperArm', 'L Forearm', 'L Hand', 'L Finger2', 'L Finger21', 'R Clavicle', 'R UpperArm', 'R Forearm', 'R Hand', 'R Finger2', 'R Finger21', 'L Thigh', 'L Calf', 'L Foot', 'L Toe0', 'R Thigh', 'R Calf', 'R Foot', 'R Toe0']
PARENT = [-1, 0, 1, 2, 3, 4, 5, 3, 7, 8, 9, 10, 11, 3, 13, 14, 15, 16, 17, 0, 19, 20, 21, 0, 23, 24, 25]
FULL = lambda b: 'Bip01 ' + b
