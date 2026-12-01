"""The guide robot: an egg-shaped hover bot with a visor, two glowing eyes and floating hands.

    blender -b -P blender/build_robot.py -- [--render]

Writes public/models/robot.glb with one looping "Scene" clip (hover, hand bob, a wave, blinks).
Faces +Y in Blender (= -Z... the web scene turns it toward the camera anyway).
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib  # noqa: E402
from lib import LOOP, box, cyl, group, keys, mat, sphere, torus, wave  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "public", "models", "robot.glb")
ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []

lib.reset()

shell = mat("robot_shell", "#f4f2ee", rough=0.28, coat=0.6)
trim = mat("robot_trim", "#2a2e38", rough=0.45, metal=0.2)
visor = mat("robot_visor", "#0b0d14", rough=0.08, metal=0.6, coat=1.0)
glow = mat("robot_glow", "#ff8a5c", emit="#ff7a45", strength=2.4)
ember = mat("robot_ember", "#ff6a3d", rough=0.35)

root = group("robot")
body = group("robot_body", (0, 0, 1.0), root)

# egg body
sphere("robot_shell", 0.62, (0, 0, 0), shell, body, scale=(1.0, 0.92, 1.12), segs=48, rings=24)
# belt seam and ember chest light
torus("robot_seam", 0.6, 0.025, (0, 0, -0.18), trim, body, major=64, minor=8, rot=(0, 0, 0))
cyl("robot_chest", 0.09, 0.04, (0, 0.555, -0.34), glow, body, verts=24, rot=(math.pi / 2, 0, 0))
torus("robot_chest_ring", 0.11, 0.018, (0, 0.552, -0.34), trim, body, rot=(math.pi / 2, 0, 0), major=32, minor=6)

# visor: a dark glass lens wrapped round the face
sphere("robot_visor", 0.5, (0, 0.26, 0.2), visor, body, scale=(0.95, 0.75, 0.52), segs=48, rings=20)
# eyes (scaled on Z for blinks)
eyes = group("robot_eyes", (0, 0.625, 0.22), body)
for side in (-1, 1):
    sphere(f"robot_eye_{'l' if side < 0 else 'r'}", 0.075, (side * 0.17, 0, 0), glow, eyes, scale=(1.0, 0.5, 1.45), segs=24, rings=12)

# side pods
for side in (-1, 1):
    cyl(f"robot_pod_{side}", 0.15, 0.12, (side * 0.62, 0, 0.12), trim, body, verts=32, rot=(0, math.pi / 2, 0), bevel=0.02)
    cyl(f"robot_podlight_{side}", 0.07, 0.13, (side * 0.625, 0, 0.12), ember, body, verts=24, rot=(0, math.pi / 2, 0))

# antenna
ant = group("robot_antenna", (0, 0, 0.66), body)
cyl("robot_ant_stem", 0.022, 0.32, (0, 0, 0.16), trim, ant, verts=12)
sphere("robot_ant_tip", 0.065, (0, 0, 0.36), glow, ant, segs=16, rings=10)

# floating hands
hands = {}
for side in (-1, 1):
    h = group(f"robot_hand_{'l' if side < 0 else 'r'}", (side * 0.86, 0.05, -0.12), body)
    sphere(f"robot_mitt_{side}", 0.16, (0, 0, 0), shell, h, scale=(0.85, 0.75, 1.1), segs=24, rings=12)
    torus(f"robot_cuff_{side}", 0.115, 0.03, (-side * 0.1, 0, 0), ember, h, major=24, minor=6, rot=(0, math.pi / 2, 0))
    hands[side] = h

# hover jet
jet = group("robot_jet", (0, 0, -0.74), body)
cyl("robot_jet_nozzle", 0.2, 0.16, (0, 0, 0.02), trim, jet, verts=32, r2=0.14, bevel=0.02)
flame = cyl("robot_flame", 0.14, 0.34, (0, 0, -0.2), glow, jet, verts=24, r2=0.0)

# ---------------------------------------------------------------- animation (one 10 s loop)
wave(body, "location", 2, 0.09, period=LOOP // 2)                       # hover
wave(body, "rotation_euler", 1, math.radians(3), period=LOOP // 2, phase=1.2)  # gentle sway
wave(hands[-1], "location", 2, 0.06, period=LOOP // 4, phase=0.0)
wave(ant, "rotation_euler", 0, math.radians(8), period=LOOP // 4)
wave(flame, "scale", 2, 0.18, period=12)
# right hand: rest, rise and wave three times, rest
rh = hands[1]
base = tuple(rh.location)
keys(rh, "location", [(1, base), (24, base), (40, (base[0] + 0.1, base[1] + 0.05, base[2] + 0.55)), (92, (base[0] + 0.1, base[1] + 0.05, base[2] + 0.55)),
                      (110, base), (LOOP + 1, base)])
keys(rh, "rotation_euler", [(1, (0, 0, 0)), (40, (0, 0.0, 0)), (49, (0, 0.5, 0)), (58, (0, -0.4, 0)), (67, (0, 0.5, 0)), (76, (0, -0.4, 0)),
                            (85, (0, 0.3, 0)), (95, (0, 0, 0)), (LOOP + 1, (0, 0, 0))])
# blinks
keys(eyes, "scale", [(1, (1, 1, 1)), (150, (1, 1, 1)), (153, (1, 1, 0.1)), (157, (1, 1, 1)), (200, (1, 1, 1)), (203, (1, 1, 0.1)), (207, (1, 1, 1)),
                     (LOOP + 1, (1, 1, 1))])

os.makedirs(os.path.dirname(OUT), exist_ok=True)
lib.export(OUT)
print("ROBOT wrote", OUT, os.path.getsize(OUT))

if "--render" in ARGS:
    shot = os.path.join(ROOT, "blender", "renders")
    os.makedirs(shot, exist_ok=True)
    lib.render(os.path.join(shot, "robot_front.png"), (1.6, 4.2, 1.6), (0, 0, 0.95), lens=55, size=(800, 800), frame=60)
    lib.render(os.path.join(shot, "robot_idle.png"), (-2.4, 3.6, 1.9), (0, 0, 0.95), lens=55, size=(800, 800), frame=180)
