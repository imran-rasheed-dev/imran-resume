"""The portfolio world: one floating island per section of the page, each with its own diorama.

    blender -b -P blender/build_world.py -- [--render] [--only id,id]

Writes public/models/world.glb. The web scene reads these nodes by name:
    station_<id>        island root (custom prop "radius")
    cam_<id>, look_<id> camera position / aim for that station
    bot_<id>            where the guide robot hovers at that station
    SCREEN_<key>        meshes whose material is replaced by a live canvas texture
All animation is one looping "Scene" clip (lib.LOOP frames).
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib  # noqa: E402
from lib import (FRONT, LOOP, M, bob, box, bush, cloud, cone, cyl, flowers, group, ico, island, keys, marker, mat, path, pine, plane,  # noqa: E402
                 rock, sphere, spin, text, torus, tree, wave)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "public", "models", "world.glb")
ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ONLY = next((a.split("=", 1)[1].split(",") for a in ARGS if a.startswith("--only=")), None)

lib.reset()

# ---------------------------------------------------------------- shared materials
WOOD = mat("wood", "#b07a4f", rough=0.7)
WOOD_D = mat("wood_dark", "#7a5236", rough=0.75)
WHITE = mat("white", "#f4f1ea", rough=0.55)
PLASTER = mat("plaster", "#ece5d6", rough=0.9)
INK = mat("ink", "#1d2029", rough=0.5)
STEEL = mat("steel", "#c9ced8", rough=0.3, metal=0.85)
DARK = mat("dark_metal", "#2c303a", rough=0.4, metal=0.5)
EMBER = mat("ember", "#ff6a3d", rough=0.45)
EMBER_GLOW = mat("ember_glow", "#ff8a5c", emit="#ff6a3d", strength=5.0)
WARM_GLOW = mat("warm_glow", "#ffd9a0", emit="#ffc070", strength=2.2)
GLASS = mat("glass", "#a9d8ff", rough=0.05, alpha=0.45)
GOLD = mat("gold", "#e8c46a", rough=0.25, metal=0.9)
PATH = M("path", rough=0.9)


def screen(key, size, loc, parent, rot=FRONT):
    """A display surface; the web scene paints it with a canvas texture."""
    return plane("SCREEN_" + key, size, loc, mat("SCREEN_" + key, "#0b0d12", emit="#0b0d12", strength=1.0), parent, rot=rot)


def sign(name, body, loc, parent, w=1.6, h=0.6, color="#f4f1ea", ink="#1d2029", post=1.0, size=0.32):
    g = group(name, loc, parent)
    if post:
        cyl(name + "_post", 0.05, post, (0, 0, post / 2), WOOD_D, g, verts=10)
    box(name + "_board", (w, 0.08, h), (0, 0, post + h / 2), mat("sign_" + color, color, rough=0.6), g, bevel=0.03)
    text(name + "_t", body, size, (0, 0.05, post + h / 2), mat("signink_" + ink, ink, rough=0.5), g, depth=0.02, bevel=0.004)
    return g


def lamp(name, loc, parent, h=1.8):
    g = group(name, loc, parent)
    cyl(name + "_p", 0.05, h, (0, 0, h / 2), INK, g, verts=10)
    sphere(name + "_l", 0.16, (0, 0, h + 0.08), WARM_GLOW, g, segs=16, rings=10)
    cyl(name + "_cap", 0.18, 0.08, (0, 0, h + 0.26), INK, g, verts=16, r2=0.06)
    return g


def scatter(g, seed, r=5.2, n_trees=3, n_rocks=3, n_bush=2, keep=None, flower=True):
    """Dress the island rim with trees, rocks and bushes, away from the diorama in the middle."""
    rnd = random.Random(seed)
    spots = []
    def spot(rmin, rmax):
        for _ in range(40):
            a = rnd.uniform(0, math.tau)
            rr = rnd.uniform(rmin, rmax)
            x, y = math.cos(a) * rr, math.sin(a) * rr
            if keep and keep(x, y):
                continue
            if y > 2.2 and abs(x) < 3.0:  # keep the front clear for the camera
                continue
            if all((x - sx) ** 2 + (y - sy) ** 2 > 1.4 for sx, sy in spots):
                spots.append((x, y))
                return x, y
        return None
    for k in range(n_trees):
        p = spot(r * 0.62, r * 0.85)
        if p:
            (pine if k % 2 == 0 else tree)(f"{g.name}_tree{k}", (p[0], p[1], 0.05), g, **({"h": rnd.uniform(1.8, 2.6)} if k % 2 == 0 else {"s": rnd.uniform(0.8, 1.1)}), seed=seed + k)
    for k in range(n_rocks):
        p = spot(r * 0.5, r * 0.9)
        if p:
            rock(f"{g.name}_rock{k}", (p[0], p[1], 0.1), g, s=rnd.uniform(0.25, 0.5), seed=seed + k)
    for k in range(n_bush):
        p = spot(r * 0.55, r * 0.85)
        if p:
            bush(f"{g.name}_bush{k}", (p[0], p[1], 0.02), g, s=rnd.uniform(0.7, 1.0))
    if flower:
        p = spot(r * 0.4, r * 0.8)
        if p:
            flowers(f"{g.name}_fl", (p[0], p[1]), g, count=7, spread=0.8, seed=seed)


# ================================================================== stations
def st_hero(g):
    """Home: the developer's desk, a code screen and big IR letters."""
    desk = group("hero_desk", (0.9, -0.6, 0.05), g, rot=(0, 0, math.radians(-28)))
    box("hero_desktop", (3.2, 1.4, 0.12), (0, 0, 1.0), WOOD, desk, bevel=0.04)
    for x in (-1.45, 1.45):
        for y in (-0.55, 0.55):
            box(f"hero_leg{x}{y}", (0.1, 0.1, 0.95), (x, y, 0.48), WOOD_D, desk, bevel=0.02)
    box("hero_drawers", (0.8, 1.2, 0.7), (-1.0, 0, 0.6), WHITE, desk, bevel=0.04)
    for k in range(2):
        box(f"hero_handle{k}", (0.3, 0.04, 0.05), (-1.0, 0.62, 0.45 + k * 0.3), EMBER, desk, bevel=0.01)
    # monitor
    mon = group("hero_monitor", (0.2, -0.2, 1.06), desk)
    box("hero_mon_body", (1.9, 0.1, 1.15), (0, 0, 0.85), INK, mon, bevel=0.05)
    screen("code", (1.78, 1.03), (0, 0.056, 0.85), mon)
    cyl("hero_mon_neck", 0.06, 0.32, (0, -0.05, 0.16), DARK, mon, verts=12)
    box("hero_mon_foot", (0.6, 0.35, 0.04), (0, -0.05, 0.02), DARK, mon, bevel=0.015)
    # keyboard, mug, lamp, plant
    box("hero_keyboard", (1.2, 0.38, 0.06), (0.2, 0.35, 1.09), WHITE, desk, bevel=0.02)
    for r_ in range(3):
        for c_ in range(10):
            box(f"hero_key{r_}{c_}", (0.08, 0.08, 0.03), (-0.31 + c_ * 0.11 + 0.2, 0.25 + r_ * 0.1, 1.13), mat("key", "#d9dbe2", rough=0.5), desk, bevel=0.01)
    mug = group("hero_mug", (1.25, 0.25, 1.06), desk)
    cyl("hero_mug_c", 0.13, 0.26, (0, 0, 0.13), EMBER, mug, verts=24, bevel=0.015)
    torus("hero_mug_h", 0.08, 0.025, (0.15, 0, 0.14), EMBER, mug, rot=(math.pi / 2, 0, 0), major=16, minor=6)
    steam = group("hero_steam", (0, 0, 0.36), mug)
    for k in range(3):
        s = sphere(f"hero_steam{k}", 0.045, (0, 0, k * 0.12), mat("steam", "#ffffff", rough=1.0, alpha=0.5), steam, segs=10, rings=6)
        bob(s, 0.05, period=LOOP // 4, phase=k)
    lampg = group("hero_lamp", (-1.2, -0.3, 1.06), desk)
    cyl("hero_lamp_base", 0.18, 0.05, (0, 0, 0.03), INK, lampg, verts=24)
    cyl("hero_lamp_arm", 0.025, 0.75, (0.12, 0, 0.36), INK, lampg, verts=10, rot=(0, 0.35, 0))
    cone("hero_lamp_shade", 0.2, 0.25, (0.26, 0, 0.72), EMBER, lampg, verts=24, rot=(0, 2.4, 0))
    sphere("hero_lamp_bulb", 0.07, (0.3, 0, 0.66), WARM_GLOW, lampg, segs=12, rings=8)
    # chair
    ch = group("hero_chair", (0.2, -2.0, 0.05), desk, rot=(0, 0, math.radians(180)))
    box("hero_seat", (0.85, 0.8, 0.12), (0, 0, 0.62), INK, ch, bevel=0.05)
    box("hero_back", (0.85, 0.12, 0.85), (0, 0.38, 1.1), INK, ch, bevel=0.05)
    cyl("hero_chair_stem", 0.05, 0.5, (0, 0, 0.33), DARK, ch, verts=12)
    for k in range(5):
        a = k / 5 * math.tau
        box(f"hero_chair_leg{k}", (0.42, 0.06, 0.05), (math.cos(a) * 0.2, math.sin(a) * 0.2, 0.07), DARK, ch, rot=(0, 0, a), bevel=0.02)
    # plant
    pl = group("hero_plant", (2.9, 0.6, 0.05), g)
    cyl("hero_pot", 0.32, 0.55, (0, 0, 0.28), mat("pot", "#e2724a", rough=0.7), pl, verts=24, r2=0.25, bevel=0.03)
    for k in range(6):
        a = k / 6 * math.tau
        leaf = ico(f"hero_leaf{k}", 0.22, (math.cos(a) * 0.18, math.sin(a) * 0.18, 0.75 + (k % 2) * 0.2), M("leaf"), pl, sub=2, flat=False, scale=(0.6, 0.6, 1.4),
                   rot=(math.cos(a) * 0.5, math.sin(a) * 0.5, 0))
        wave(leaf, "rotation_euler", 0, 0.08, period=LOOP // 2, phase=k)
    # IR letters
    letters = group("hero_letters", (-2.5, -1.4, 0.05), g, rot=(0, 0, math.radians(22)))
    text("hero_IR", "IR", 1.9, (0, 0, 0.95), EMBER, letters, depth=0.28, bevel=0.05)
    box("hero_plinth", (2.4, 0.9, 0.2), (0, 0, 0.1), WHITE, letters, bevel=0.06)
    scatter(g, 11, keep=lambda x, y: -3.8 < x < 3.6 and -3.0 < y < 1.6)


def st_about(g):
    """About: a cosy workshop with a laptop, books and floating stat badges."""
    t = group("about_table", (0.4, -0.2, 0.05), g)
    cyl("about_top", 1.3, 0.12, (0, 0, 0.62), WOOD, t, verts=48, bevel=0.03)
    cyl("about_stem", 0.12, 0.55, (0, 0, 0.3), WOOD_D, t, verts=16)
    cyl("about_foot", 0.55, 0.06, (0, 0, 0.03), WOOD_D, t, verts=32)
    lap = group("about_laptop", (0, 0, 0.69), t)
    box("about_base", (1.3, 0.85, 0.06), (0, 0.1, 0.03), STEEL, lap, bevel=0.025)
    lid = group("about_lid", (0, -0.32, 0.06), lap, rot=(math.radians(-14), 0, 0))
    box("about_lid_b", (1.3, 0.05, 0.85), (0, 0, 0.42), STEEL, lid, bevel=0.025)
    screen("about", (1.2, 0.75), (0, 0.03, 0.43), lid)
    # books + coffee
    for k, c in enumerate(["#3b82f6", "#ff6a3d", "#22c55e"]):
        box(f"about_book{k}", (0.6, 0.42, 0.1), (-0.95, 0.35, 0.73 + k * 0.105), mat("book" + c, c, rough=0.7), t, bevel=0.02, rot=(0, 0, 0.15 * k))
    cyl("about_cup", 0.11, 0.2, (0.95, 0.35, 0.78), WHITE, t, verts=20, bevel=0.01)
    # beanbag
    sphere("about_beanbag", 0.95, (-2.0, 1.0, 0.45), mat("beanbag", "#6c5ce7", rough=0.85), g, scale=(1.0, 1.0, 0.55), segs=32, rings=16)
    # note board
    nb = group("about_board", (2.4, -1.5, 0.05), g, rot=(0, 0, math.radians(-25)))
    cyl("about_board_leg1", 0.04, 1.6, (-0.6, 0, 0.8), WOOD_D, nb, verts=8)
    cyl("about_board_leg2", 0.04, 1.6, (0.6, 0, 0.8), WOOD_D, nb, verts=8)
    box("about_board_b", (1.6, 0.06, 1.1), (0, 0, 1.55), mat("cork", "#c89b6d", rough=0.95), nb, bevel=0.02)
    for k, c in enumerate(["#ffd166", "#ff8fab", "#9be7c4", "#a0c4ff"]):
        box(f"about_note{k}", (0.32, 0.02, 0.32), (-0.45 + (k % 2) * 0.55, 0.04, 1.75 - (k // 2) * 0.42), mat("note" + c, c, rough=0.8), nb, bevel=0.005,
            rot=(0, 0.1 * (k - 1.5), 0))
    # floating badges: 5+ years, 7+ products
    for k, (body, x) in enumerate([("5+", 1.0), ("7+", -1.4)]):
        b = group(f"about_badge{k}", (x, -1.6, 2.6 + k * 0.4), g)
        cyl(f"about_badge{k}_disc", 0.55, 0.12, (0, 0, 0), WHITE, b, verts=40, rot=(math.pi / 2, 0, 0), bevel=0.03)
        torus(f"about_badge{k}_ring", 0.55, 0.04, (0, 0, 0), EMBER, b, rot=(math.pi / 2, 0, 0), major=40, minor=8)
        text(f"about_badge{k}_t", body, 0.5, (0, 0.08, 0), EMBER, b, depth=0.05)
        bob(b, 0.14, period=LOOP // 2, phase=k * 1.7)
        wave(b, "rotation_euler", 2, 0.25, period=LOOP // 2, phase=k)
    scatter(g, 21, keep=lambda x, y: abs(x) < 3 and -2.5 < y < 1.8)


def building(name, loc, parent, w, d, floors, color, accent, rot=0.0, glow=None):
    g = group(name, loc, parent, rot=(0, 0, rot))
    fh = 0.75
    box(name + "_body", (w, d, floors * fh), (0, 0, floors * fh / 2), mat(name + "_c", color, rough=0.7), g, bevel=0.06)
    box(name + "_roof", (w + 0.2, d + 0.2, 0.14), (0, 0, floors * fh + 0.07), mat(name + "_r", accent, rough=0.5), g, bevel=0.04)
    cols = max(2, int(w / 0.5))
    for f in range(floors):
        for c in range(cols):
            x = -w / 2 + (c + 0.5) * w / cols
            lit = (f * 3 + c) % 4 != 0
            box(f"{name}_w{f}_{c}", (w / cols * 0.55, 0.04, 0.38), (x, d / 2 + 0.01, 0.42 + f * fh), (glow or WARM_GLOW) if lit else INK, g, bevel=0.01)
    box(name + "_door", (0.45, 0.05, 0.7), (0, d / 2 + 0.02, 0.35), mat(name + "_r", accent), g, bevel=0.02)
    return g


def st_experience(g):
    """Experience: the road from Quadtech (2021) to Hashone Digital (2022 to now), plus a school."""
    # winding path
    for k in range(9):
        t = k / 8
        x = 2.6 - t * 5.0
        y = 0.6 + math.sin(t * math.pi * 1.2) * 0.9
        cyl(f"exp_path{k}", 0.42, 0.05, (x, y, 0.05), PATH, g, verts=16)
    building("exp_quadtech", (2.6, -0.9, 0.05), g, 1.5, 1.2, 3, "#dfe6f2", "#3b82f6", rot=-0.15)
    hash_ = building("exp_hashone", (-1.8, -1.3, 0.05), g, 1.9, 1.5, 6, "#f4f1ea", "#ff6a3d", rot=0.12)
    # flag on Hashone
    cyl("exp_flagpole", 0.03, 1.2, (0.6, 0, 4.5 + 0.6), STEEL, hash_, verts=8)
    flag = group("exp_flag", (0.6, 0, 5.5), hash_)
    box("exp_flag_cloth", (0.6, 0.02, 0.36), (0.32, 0, 0), EMBER, flag, bevel=0.005)
    wave(flag, "rotation_euler", 2, 0.25, period=LOOP // 4)
    sign("exp_sign2021", "2021", (1.5, 1.4, 0.05), g, w=1.0, h=0.45, post=0.8, size=0.3)
    sign("exp_sign2022", "2022", (-0.9, 1.3, 0.05), g, w=1.0, h=0.45, post=0.8, color="#ff6a3d", ink="#ffffff", size=0.3)
    # school + floating graduation cap (education)
    sch = group("exp_school", (3.4, 1.9, 0.05), g, rot=(0, 0, -0.5))
    box("exp_school_b", (1.1, 0.9, 0.9), (0, 0, 0.45), mat("school", "#ffd8a8", rough=0.8), sch, bevel=0.04)
    cone("exp_school_roof", 0.85, 0.6, (0, 0, 1.2), mat("schoolroof", "#c2410c", rough=0.7), sch, verts=4, rot=(0, 0, math.pi / 4))
    cap = group("exp_cap", (2.3, 2.4, 2.1), g)
    box("exp_cap_top", (0.7, 0.7, 0.06), (0, 0, 0.18), INK, cap, bevel=0.01)
    cyl("exp_cap_base", 0.25, 0.22, (0, 0, 0.05), INK, cap, verts=24)
    cyl("exp_cap_tassel", 0.02, 0.35, (0.3, 0.3, 0.05), mat("tassel", "#ffd166"), cap, verts=6)
    bob(cap, 0.15, period=LOOP // 2)
    spin(cap, "Z", 1, period=LOOP)
    for k, x in enumerate((0.4, -2.9)):
        lamp(f"exp_lamp{k}", (x, 1.9 - k * 0.6, 0.05), g, h=1.5)
    scatter(g, 31, n_trees=4, keep=lambda x, y: -3.2 < x < 4 and -2.6 < y < 2.8)


def pedestal(name, loc, parent):
    g = group(name, loc, parent)
    cyl(name + "_b", 0.62, 0.45, (0, 0, 0.22), mat("ped", "#e9e4f2", rough=0.6), g, verts=40, bevel=0.04)
    return g


def price(name, body, loc, parent, accent):
    g = group(name, loc, parent)
    box(name + "_card", (0.9, 0.07, 0.42), (0, 0, 0), WHITE, g, bevel=0.04)
    text(name + "_t", body, 0.22, (0.06, 0.05, 0), INK, g, depth=0.02, bevel=0.003)
    sphere(name + "_dot", 0.05, (-0.34, 0.04, 0), mat("acc_" + accent, accent, rough=0.4), g, segs=10, rings=6)
    bob(g, 0.06, period=LOOP // 4, phase=hash(name) % 7)
    return g


def st_youhook(g, accent="#7cc4ff"):
    """YouHook: rent anything near you."""
    A = mat("youhook_accent", accent, rough=0.35)
    pin = group("yh_pin", (0, -1.4, 2.7), g)
    sphere("yh_pin_head", 0.75, (0, 0, 0.55), A, pin, segs=40, rings=20)
    cone("yh_pin_tip", 0.66, 1.3, (0, 0, -0.25), A, pin, verts=40, rot=(math.pi, 0, 0))
    sphere("yh_pin_dot", 0.28, (0, 0.62, 0.6), WHITE, pin, segs=24, rings=12)
    bob(pin, 0.2, period=LOOP // 2)
    spin(pin, "Z", 1, period=LOOP)
    torus("yh_pin_ring", 0.75, 0.05, (0, -1.4, 0.08), mat("yh_ring", accent, emit=accent, strength=2.0), g, major=48, minor=8)
    # bike
    p1 = pedestal("yh_ped_bike", (-2.2, 0.6, 0.05), g)
    bk = group("yh_bike", (0, 0, 0.5), p1, rot=(0, 0, 0.6))
    for x in (-0.38, 0.38):
        torus(f"yh_wheel{x}", 0.26, 0.04, (x, 0, 0.27), INK, bk, rot=(math.pi / 2, 0, 0), major=32, minor=8)
    for (a, b_) in [((-0.38, 0.27), (0, 0.6)), ((0, 0.6), (0.38, 0.27)), ((-0.38, 0.27), (0.1, 0.27)), ((0.1, 0.27), (0, 0.6))]:
        mx, mz = (a[0] + b_[0]) / 2, (a[1] + b_[1]) / 2
        ln = math.hypot(b_[0] - a[0], b_[1] - a[1])
        ang = math.atan2(b_[0] - a[0], b_[1] - a[1])
        cyl(f"yh_frame{mx}{mz}", 0.025, ln, (mx, 0, mz), A, bk, verts=8, rot=(0, ang, 0))
    box("yh_seat", (0.22, 0.1, 0.05), (-0.05, 0, 0.66), INK, bk, bevel=0.02)
    cyl("yh_bar", 0.02, 0.36, (0.3, 0, 0.72), INK, bk, verts=8, rot=(math.pi / 2, 0, 0))
    price("yh_tag1", "$12/day", (0, 0, 1.75), p1, accent)
    # camera
    p2 = pedestal("yh_ped_cam", (0.1, 1.7, 0.05), g)
    cam = group("yh_cam", (0, 0, 0.75), p2, rot=(0, 0, -0.3))
    box("yh_cam_body", (0.85, 0.42, 0.52), (0, 0, 0), INK, cam, bevel=0.08)
    cyl("yh_cam_lens", 0.21, 0.3, (0, 0.3, 0), DARK, cam, verts=32, rot=(math.pi / 2, 0, 0), bevel=0.02)
    cyl("yh_cam_glass", 0.14, 0.02, (0, 0.46, 0), mat("lens", "#3b5bd9", rough=0.05, metal=0.8), cam, verts=32, rot=(math.pi / 2, 0, 0))
    box("yh_cam_btn", (0.16, 0.1, 0.08), (0.26, 0, 0.3), EMBER, cam, bevel=0.02)
    price("yh_tag2", "$8/day", (0, 0, 1.75), p2, accent)
    # tent
    p3 = pedestal("yh_ped_tent", (2.3, 0.5, 0.05), g)
    cone("yh_tent", 0.6, 0.75, (0, 0, 0.82), mat("tent", "#f2a541", rough=0.8), p3, verts=4, flat=True, rot=(0, 0, math.pi / 4))
    cone("yh_tent_door", 0.24, 0.45, (0, 0.24, 0.67), mat("tentdoor", "#7a4a16", rough=0.8), p3, verts=4, flat=True, rot=(0, 0, math.pi / 4))
    price("yh_tag3", "$15/day", (0, 0, 1.75), p3, accent)
    # chat bubble
    ch = group("yh_chat", (2.0, -1.2, 3.1), g)
    box("yh_chat_b", (1.3, 0.25, 0.8), (0, 0, 0), WHITE, ch, bevel=0.3)
    cone("yh_chat_tail", 0.16, 0.35, (-0.38, 0, -0.5), WHITE, ch, verts=3, rot=(0, 0.6, 0))
    for k in range(3):
        d = sphere(f"yh_chat_dot{k}", 0.09, (-0.32 + k * 0.32, 0.14, 0), A, ch, segs=12, rings=8)
        bob(d, 0.06, period=LOOP // 8, phase=k * 0.9)
    bob(ch, 0.12, period=LOOP // 2, phase=1.3)
    # coins
    for k in range(4):
        cyl(f"yh_coin{k}", 0.3, 0.1, (-1.8 + (0.25 if k == 3 else 0), -1.8 + (0.2 if k == 3 else 0), 0.1 + k * 0.11), GOLD, g, verts=32, bevel=0.02)
    scatter(g, 41, keep=lambda x, y: abs(x) < 3.3 and -2.6 < y < 2.6)


def st_shopfaymont(g, accent="#e8c98a"):
    """Shopfaymont: a watch boutique with a giant ticking watch."""
    GOLDW = mat("watch_gold", accent, rough=0.22, metal=0.9)
    stand = group("sf_stand", (0, -0.6, 0.05), g)
    box("sf_plinth", (2.2, 1.5, 0.9), (0, 0, 0.45), INK, stand, bevel=0.08)
    box("sf_plinth_top", (2.0, 1.3, 0.05), (0, 0, 0.92), mat("velvet", "#3a2f3f", rough=0.95), stand, bevel=0.02)
    w = group("sf_watch", (0, 0, 2.5), stand)
    box("sf_strap_top", (0.85, 0.18, 1.3), (0, -0.1, 1.15), mat("strap", "#2a2c33", rough=0.85), w, bevel=0.08)
    box("sf_strap_bot", (0.85, 0.18, 1.3), (0, -0.1, -1.15), mat("strap", "#2a2c33", rough=0.85), w, bevel=0.08)
    cyl("sf_case", 0.98, 0.38, (0, 0, 0), GOLDW, w, verts=64, rot=(math.pi / 2, 0, 0), bevel=0.05)
    torus("sf_bezel", 0.9, 0.07, (0, 0.2, 0), GOLDW, w, rot=(math.pi / 2, 0, 0), major=64, minor=12)
    cyl("sf_dial", 0.86, 0.02, (0, 0.19, 0), mat("dial", "#11131a", rough=0.35), w, verts=64, rot=(math.pi / 2, 0, 0))
    for k in range(12):
        a = k / 12 * math.tau
        box(f"sf_idx{k}", (0.05 if k % 3 else 0.08, 0.02, 0.16), (math.sin(a) * 0.7, 0.21, math.cos(a) * 0.7), mat("idx", "#f4f1ea", rough=0.3), w, rot=(0, -a, 0),
            bevel=0.005)
    cyl("sf_crown", 0.1, 0.18, (1.06, 0, 0), GOLDW, w, verts=16, rot=(0, math.pi / 2, 0), bevel=0.02)
    hour = group("sf_hour", (0, 0.23, 0), w, rot=(0, 2.0, 0))
    box("sf_hour_h", (0.07, 0.02, 0.45), (0, 0, 0.2), WHITE, hour, bevel=0.01)
    minute = group("sf_minute", (0, 0.24, 0), w, rot=(0, -0.8, 0))
    box("sf_min_h", (0.05, 0.02, 0.65), (0, 0, 0.3), WHITE, minute, bevel=0.01)
    sec = group("sf_second", (0, 0.25, 0), w)
    box("sf_sec_h", (0.02, 0.015, 0.75), (0, 0, 0.28), EMBER_GLOW, sec, bevel=0.0)
    sphere("sf_pin", 0.05, (0, 0.26, 0), EMBER, w, segs=12, rings=8)
    spin(sec, "Y", 4, period=LOOP)      # second hand sweep
    spin(minute, "Y", 1, period=LOOP)
    wave(w, "rotation_euler", 2, 0.3, period=LOOP)
    # boutique kiosk with a striped awning
    k_ = group("sf_kiosk", (-2.5, -1.2, 0.05), g, rot=(0, 0, 0.4))
    box("sf_kiosk_b", (1.4, 1.0, 1.3), (0, 0, 0.65), WHITE, k_, bevel=0.05)
    box("sf_kiosk_win", (1.0, 0.05, 0.6), (0, 0.51, 0.8), GLASS, k_, bevel=0.02)
    for s_ in range(5):
        box(f"sf_awning{s_}", (0.28, 0.6, 0.06), (-0.56 + s_ * 0.28, 0.75, 1.42), EMBER if s_ % 2 == 0 else WHITE, k_, rot=(0.35, 0, 0), bevel=0.01)
    # shopping bags + gift
    for k, (x, y, c) in enumerate([(2.2, 0.9, "#f4f1ea"), (2.75, 0.3, "#1d2029")]):
        bg = group(f"sf_bag{k}", (x, y, 0.05), g, rot=(0, 0, -0.4 + k * 0.3))
        box(f"sf_bag{k}_b", (0.8, 0.4, 0.95), (0, 0, 0.48), mat("bag" + c, c, rough=0.8), bg, bevel=0.03)
        torus(f"sf_bag{k}_h", 0.2, 0.025, (0, 0, 0.98), GOLDW, bg, rot=(math.pi / 2, 0, 0), major=24, minor=6, arc=math.pi)
        cyl(f"sf_bag{k}_logo", 0.13, 0.02, (0, 0.21, 0.55), GOLDW, bg, verts=24, rot=(math.pi / 2, 0, 0))
    gift = group("sf_gift", (1.5, 1.6, 0.05), g)
    box("sf_gift_b", (0.6, 0.6, 0.5), (0, 0, 0.25), mat("gift", "#7c3aed", rough=0.6), gift, bevel=0.03)
    box("sf_gift_r1", (0.62, 0.12, 0.52), (0, 0, 0.25), GOLDW, gift, bevel=0.01)
    box("sf_gift_r2", (0.12, 0.62, 0.52), (0, 0, 0.25), GOLDW, gift, bevel=0.01)
    scatter(g, 51, keep=lambda x, y: -3.4 < x < 3.2 and -2.4 < y < 2.2)


def st_roadster(g, accent="#ff7a59"):
    """Roadster: Reveal — the car on a turntable beside a launch tower and rocket."""
    tt = group("rd_turntable", (0.8, 0.5, 0.05), g)
    cyl("rd_tt_base", 1.9, 0.18, (0, 0, 0.09), DARK, tt, verts=64, bevel=0.04)
    torus("rd_tt_ring", 1.82, 0.04, (0, 0, 0.19), mat("rd_ring", accent, emit=accent, strength=3.0), tt, major=64, minor=8)
    car = group("rd_car", (0, 0, 0.2), tt)
    spin(car, "Z", 1, period=LOOP)
    import bmesh
    import bpy
    # body: side profile extruded across the width, beveled for soft highlights
    prof = [(-1.5, 0.1), (1.55, 0.1), (1.7, 0.22), (1.62, 0.34), (0.5, 0.56), (-0.2, 0.72), (-0.9, 0.66), (-1.48, 0.55), (-1.58, 0.32)]
    bm = bmesh.new()
    front = [bm.verts.new((x, -0.62, z)) for x, z in prof]
    back = [bm.verts.new((x, 0.62, z)) for x, z in prof]
    bm.faces.new(front)
    bm.faces.new(list(reversed(back)))
    for i in range(len(prof)):
        j = (i + 1) % len(prof)
        bm.faces.new((front[i], front[j], back[j], back[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("rd_body")
    bm.to_mesh(me)
    bm.free()
    body = bpy.data.objects.new("rd_body", me)
    bpy.context.scene.collection.objects.link(body)
    lib.finish(body, "rd_body", mat("car_paint", "#eef0f4", rough=0.18, metal=0.5, coat=1.0), car, bevel=0.12, bevel_segs=4, smooth=60)
    sphere("rd_canopy", 0.62, (-0.3, 0, 0.62), mat("canopy", "#0b0f18", rough=0.05, metal=0.7, coat=1.0), car, scale=(1.3, 0.75, 0.4), segs=32, rings=16)
    for x in (1.0, -1.0):
        for y in (-0.62, 0.62):
            cyl(f"rd_wheel{x}{y}", 0.3, 0.2, (x, y, 0.3), INK, car, verts=32, rot=(math.pi / 2, 0, 0), bevel=0.04)
            cyl(f"rd_rim{x}{y}", 0.18, 0.21, (x, y, 0.3), STEEL, car, verts=24, rot=(math.pi / 2, 0, 0))
    box("rd_tail", (0.04, 1.0, 0.06), (-1.56, 0, 0.42), mat("rd_tail", accent, emit=accent, strength=4.0), car, bevel=0.01)
    box("rd_head", (0.04, 1.0, 0.04), (1.66, 0, 0.26), WARM_GLOW, car, bevel=0.01)
    # launch tower
    tw = group("rd_tower", (-2.6, -1.4, 0.05), g)
    for x in (-0.35, 0.35):
        for y in (-0.35, 0.35):
            box(f"rd_tw_leg{x}{y}", (0.09, 0.09, 5.2), (x, y, 2.6), STEEL, tw, bevel=0.0)
    for k in range(10):
        z = 0.4 + k * 0.5
        for y in (-0.35, 0.35):
            box(f"rd_tw_x{k}{y}", (0.86, 0.05, 0.05), (0, y, z), STEEL, tw, rot=(0, 0.6 if k % 2 else -0.6, 0), bevel=0.0)
        for x in (-0.35, 0.35):
            box(f"rd_tw_y{k}{x}", (0.05, 0.86, 0.05), (x, 0, z), STEEL, tw, rot=(0.6 if k % 2 else -0.6, 0, 0), bevel=0.0)
    box("rd_tw_arm", (1.2, 0.3, 0.14), (0.85, 0, 4.3), STEEL, tw, bevel=0.02)
    sphere("rd_tw_beacon", 0.09, (0, 0, 5.3), mat("beacon", "#ff3b30", emit="#ff3b30", strength=6.0), tw, segs=12, rings=8)
    # rocket
    rk = group("rd_rocket", (-1.3, -1.4, 0.05), g)
    cyl("rd_rk_body", 0.4, 3.8, (0, 0, 2.3), STEEL, rk, verts=40)
    cone("rd_rk_nose", 0.4, 0.8, (0, 0, 4.6), STEEL, rk, verts=40)
    for k in range(4):
        a = k / 4 * math.tau
        box(f"rd_rk_fin{k}", (0.05, 0.45, 0.7), (math.cos(a) * 0.42, math.sin(a) * 0.42, 0.75), DARK, rk, rot=(0, 0, a), bevel=0.01)
    fl = cone("rd_rk_flame", 0.3, 0.7, (0, 0, 0.1), mat("flame", "#ffb070", emit="#ff7a3d", strength=8.0), rk, verts=24, rot=(math.pi, 0, 0))
    wave(fl, "scale", 2, 0.2, period=8)
    for k in range(3):
        cone(f"rd_cone{k}", 0.15, 0.35, (2.2 + k * 0.45, 2.2 - k * 0.2, 0.22), mat("trafficcone", "#ff7a1a", rough=0.6), g, verts=16)
    scatter(g, 61, keep=lambda x, y: -3.4 < x < 3.0 and -2.4 < y < 2.6)


def car(name, loc, parent, paint, rot=0.0, tail="#ff3b30", police=False):
    """A small sedan facing +X, with glowing head and tail lights."""
    g = group(name, loc, parent, rot=(0, 0, rot))
    g.scale = (1.25, 1.25, 1.25)
    box(name + "_body", (1.3, 0.62, 0.26), (0, 0, 0.27), mat(name + "_paint", paint, rough=0.25, metal=0.4, coat=1.0), g, bevel=0.09)
    box(name + "_cabin", (0.66, 0.54, 0.22), (-0.08, 0, 0.5), mat("car_glass", "#0b0f18", rough=0.08, metal=0.6, coat=1.0), g, bevel=0.08)
    for x in (0.42, -0.42):
        for y in (-0.31, 0.31):
            cyl(f"{name}_wheel{x}{y}", 0.15, 0.1, (x, y, 0.15), INK, g, verts=20, rot=(math.pi / 2, 0, 0), bevel=0.02)
    for y in (-0.2, 0.2):
        box(f"{name}_head{y}", (0.04, 0.16, 0.07), (0.65, y, 0.29), mat("car_head", "#fff1c9", emit="#ffe2a0", strength=4.0), g, bevel=0.01)
        box(f"{name}_tail{y}", (0.04, 0.18, 0.06), (-0.65, y, 0.31), mat("car_tail_" + tail, tail, emit=tail, strength=5.0), g, bevel=0.01)
    if police:
        box(name + "_bar", (0.12, 0.44, 0.04), (-0.08, 0, 0.63), INK, g, bevel=0.01)
        for k, (y, c) in enumerate(((-0.13, "#ff2d3d"), (0.13, "#2f6bff"))):
            b = box(f"{name}_siren{k}", (0.12, 0.18, 0.09), (-0.08, y, 0.69), mat("siren_" + c, c, emit=c, strength=9.0), g, bevel=0.02)
            wave(b, "scale", 2, 0.75, period=LOOP // 16, phase=k * math.pi)
    return g


def st_nightedition(g, accent="#6f9bff"):
    """Night Edition: a chase round a city block at night, police behind, the Ledger office and the tower."""
    slab = group("ne_slab", (0, 0, 0.05), g)
    cyl("ne_road", 3.45, 0.36, (0, 0, 0.18), mat("asphalt", "#23262f", rough=0.85), slab, verts=64, bevel=0.05)
    cyl("ne_block", 2.1, 0.1, (0, 0, 0.41), mat("pavement", "#565c6e", rough=0.9), slab, verts=56, bevel=0.03)
    R = 2.78
    for k in range(18):
        a = k / 18 * math.tau
        box(f"ne_dash{k}", (0.42, 0.07, 0.02), (math.cos(a) * R, math.sin(a) * R, 0.365), mat("lane", "#f2c94c", rough=0.6), slab, rot=(0, 0, a + math.pi / 2), bevel=0.0)
    # the city block
    top = 0.46
    WIN = mat("ne_window", "#ffd9a0", emit="#ffc070", strength=0.9)  # dimmer than WARM_GLOW: three lit towers bloom hard
    building("ne_flats", (-1.0, -0.25, top), slab, 1.2, 1.0, 4, "#2b3352", "#1a2038", rot=0.12, glow=WIN)
    tower = building("ne_tower", (0.25, -0.85, top), slab, 1.2, 1.0, 5, "#222a47", accent, rot=-0.05, glow=WIN)
    cyl("ne_mast", 0.03, 0.8, (0, 0, 3.75 + 0.14 + 0.4), STEEL, tower, verts=8)
    for k in range(3):
        box(f"ne_mast_bar{k}", (0.5 - k * 0.14, 0.03, 0.03), (0, 0, 4.1 + k * 0.2), STEEL, tower, bevel=0.0)
    beacon = sphere("ne_beacon", 0.09, (0, 0, 4.73), mat("beacon", "#ff3b30", emit="#ff3b30", strength=6.0), tower, segs=12, rings=8)
    wave(beacon, "scale", 0, 0.5, period=LOOP // 8)
    ledger = building("ne_ledger", (1.0, 0.5, top), slab, 1.3, 0.8, 3, "#3a4466", "#ff6a3d", rot=-0.2, glow=WIN)
    sg = group("ne_sign", (0, 0, 2.39), ledger)
    for x in (-0.55, 0.55):
        cyl(f"ne_sign_post{x}", 0.03, 0.3, (x, 0, 0.15), INK, sg, verts=8)
    box("ne_sign_board", (1.7, 0.1, 0.84), (0, 0, 0.72), INK, sg, bevel=0.05)
    NEON = mat("ne_neon", accent, emit=accent, strength=3.2)
    text("ne_sign_t1", "NIGHT", 0.3, (0, 0.07, 0.9), NEON, sg, depth=0.03, bevel=0.004)
    text("ne_sign_t2", "EDITION", 0.3, (0, 0.07, 0.54), NEON, sg, depth=0.03, bevel=0.004)
    # the chase: the cars ride a turning ring (anticlockwise, so a car at angle a faces a + 90°)
    ring = group("ne_ring", (0, 0, 0.36), slab)
    spin(ring, "Z", 1, period=LOOP)

    def on_ring(name, deg, paint, **kw):
        a = math.radians(deg)
        return car(name, (math.cos(a) * R, math.sin(a) * R, 0), ring, paint, rot=a + math.pi / 2, **kw)

    on_ring("ne_crane", 150, "#14161c")
    hero = on_ring("ne_hero", 90, "#dfe5f2")
    for y in (-0.2, 0.2):
        cone(f"ne_beam{y}", 0.34, 1.5, (1.42, y, 0.26), mat("ne_beam", "#ffe9b8", emit="#ffe2a0", strength=1.4, alpha=0.1), hero, verts=20, rot=(0, -math.pi / 2, 0))
    on_ring("ne_police", 38, "#f4f1ea", police=True)
    for k, (x, y) in enumerate(((-3.2, 0.45), (3.15, -0.9))):
        lamp(f"ne_lamp{k}", (x, y, 0.36), slab, h=1.7)
    # the front page, floating
    paper = group("ne_paper", (-2.7, -1.2, 3.3), g, rot=(0.25, 0, 0.3))
    box("ne_paper_b", (0.85, 0.04, 1.1), (0, 0, 0), WHITE, paper, bevel=0.01)
    box("ne_paper_head", (0.68, 0.02, 0.14), (0, 0.03, 0.38), INK, paper, bevel=0.0)
    box("ne_paper_photo", (0.3, 0.02, 0.32), (-0.19, 0.03, 0.08), mat("ne_photo", accent, rough=0.6), paper, bevel=0.0)
    for k in range(5):
        wide = k >= 3
        box(f"ne_paper_l{k}", (0.68 if wide else 0.3, 0.02, 0.04), (0 if wide else 0.19, 0.03, 0.2 - k * 0.1 if not wide else -0.02 - k * 0.1), INK, paper, bevel=0.0)
    bob(paper, 0.14, period=LOOP // 2)
    wave(paper, "rotation_euler", 2, 0.35, period=LOOP)
    moon = sphere("ne_moon", 0.6, (2.9, -2.6, 4.5), mat("moon", "#f6efd6", emit="#fff3c8", strength=1.3), g, segs=32, rings=16)
    bob(moon, 0.1, period=LOOP)
    scatter(g, 66, r=5.6, keep=lambda x, y: x * x + y * y < 3.75 ** 2)


def st_jobapply(g, accent="#b4a0ff"):
    """Job Apply Batch: jobs ride a belt into an AI core, emails fly to a mailbox."""
    A = mat("ja_accent", accent, rough=0.4)
    AG = mat("ja_glow", accent, emit=accent, strength=2.6)
    mon = group("ja_monitor", (-2.0, -1.6, 0.05), g, rot=(0, 0, 0.35))
    box("ja_mon_b", (2.0, 0.12, 1.3), (0, 0, 1.6), INK, mon, bevel=0.05)
    screen("terminal", (1.86, 1.16), (0, 0.065, 1.6), mon)
    cyl("ja_mon_neck", 0.07, 0.9, (0, -0.05, 0.5), DARK, mon, verts=12)
    box("ja_mon_foot", (0.7, 0.45, 0.06), (0, -0.05, 0.03), DARK, mon, bevel=0.02)
    # belt
    belt = group("ja_belt", (-1.4, 0.9, 0.05), g)
    box("ja_belt_b", (2.8, 0.9, 0.2), (0, 0, 0.6), DARK, belt, bevel=0.06)
    for k in range(6):
        cyl(f"ja_roller{k}", 0.08, 0.92, (-1.25 + k * 0.5, 0, 0.6), STEEL, belt, verts=12, rot=(math.pi / 2, 0, 0))
    for x in (-1.2, 1.2):
        box(f"ja_belt_leg{x}", (0.12, 0.7, 0.5), (x, 0, 0.25), INK, belt, bevel=0.02)
    for k in range(4):
        c = box(f"ja_card{k}", (0.5, 0.36, 0.05), (-1.2, 0, 0.73), WHITE, belt, bevel=0.02)
        box(f"ja_card{k}_l", (0.3, 0.02, 0.03), (0, -0.05, 0.03), A, c, bevel=0.0)
        n = 8
        pts = [(-1.2 + (k * 2 + t) % n / n * 2.6, 0, 0.73) for t in range(n)]
        path(c, pts, period=LOOP // 2)
    # AI core
    core = group("ja_core", (0.3, 0.6, 0.05), g)
    cyl("ja_core_base", 0.6, 1.0, (0, 0, 0.5), INK, core, verts=6, bevel=0.04)
    gem = ico("ja_core_gem", 0.5, (0, 0, 1.75), AG, core, sub=1)
    spin(gem, "Z", 2, period=LOOP)
    wave(gem, "rotation_euler", 0, 0.4, period=LOOP // 2)
    rng_ = torus("ja_core_ring", 0.85, 0.035, (0, 0, 1.75), AG, core, major=48, minor=8, rot=(1.2, 0, 0))
    spin(rng_, "Z", 1, period=LOOP // 2)
    # emails flying to the mailbox
    for k in range(3):
        e = group(f"ja_mail{k}", (0.3, 0.6, 2.2), g)
        box(f"ja_mail{k}_b", (0.5, 0.05, 0.34), (0, 0, 0), WHITE, e, bevel=0.02)
        cone(f"ja_mail{k}_flap", 0.22, 0.02, (0, 0.03, 0.06), EMBER, e, verts=3, rot=(math.pi / 2, 0, math.pi))
        pts = []
        for s in range(8):
            t = ((s + k * 8 / 3) % 8) / 8
            pts.append((0.3 + t * 2.4, 0.6 - t * 0.6, 2.0 + math.sin(t * math.pi) * 1.4))
        path(e, pts, period=LOOP // 2)
    mb = group("ja_mailbox", (2.8, -0.2, 0.05), g, rot=(0, 0, -0.5))
    cyl("ja_mb_post", 0.07, 1.2, (0, 0, 0.6), WOOD_D, mb, verts=10)
    box("ja_mb_box", (0.6, 0.95, 0.5), (0, 0, 1.4), A, mb, bevel=0.18)
    flag = group("ja_mb_flag", (0.33, 0.1, 1.4), mb)
    box("ja_mb_flag_b", (0.04, 0.08, 0.45), (0, 0, 0.22), EMBER, flag, bevel=0.01)
    wave(flag, "rotation_euler", 0, 0.3, period=LOOP // 4)
    scatter(g, 71, keep=lambda x, y: -3.3 < x < 3.4 and -2.6 < y < 2.0)


def block(name, letter, color, loc, parent, s=0.8, rot=0.0):
    g = group(name, loc, parent, rot=(0, 0, rot))
    box(name + "_c", (s, s, s), (0, 0, s / 2), mat("blk" + color, color, rough=0.55), g, bevel=0.08)
    text(name + "_t", letter, s * 0.62, (0, s / 2 + 0.02, s / 2), WHITE, g, depth=0.05)
    return g


def st_seekho(g, accent="#7ad3a0"):
    """Seekho Khelo: learning through play, letters, crayons and stars."""
    block("sk_A", "A", "#ff6a3d", (0.7, 0.2, 0.05), g, rot=-0.2)
    block("sk_B", "B", "#3b82f6", (-0.25, 0.5, 0.05), g, rot=0.15)
    block("sk_C", "C", "#f59e0b", (0.25, 0.3, 0.85), g, rot=-0.05)
    block("sk_1", "1", "#8b5cf6", (-1.15, 0.05, 0.05), g, rot=0.4)
    for k, c in enumerate(["#ff6a3d", "#3b82f6", "#facc15", "#22c55e", "#ec4899"]):
        cr = group(f"sk_crayon{k}", (-1.9 + k * 0.33, 1.6, 0.17), g, rot=(0, math.pi / 2, 0.2 * k))
        cyl(f"sk_crayon{k}_b", 0.11, 0.9, (0, 0, 0), mat("cr" + c, c, rough=0.6), cr, verts=12)
        cone(f"sk_crayon{k}_tip", 0.11, 0.22, (0, 0, 0.56), mat("cr" + c, c, rough=0.6), cr, verts=12)
    star = group("sk_star", (0.3, -0.6, 2.9), g)
    cyl("sk_star_b", 0.55, 0.2, (0, 0, 0), mat("star", "#facc15", emit="#facc15", strength=1.5, rough=0.3), star, verts=5, rot=(math.pi / 2, 0, 0), bevel=0.06,
        flat=True)
    spin(star, "Z", 1, period=LOOP)
    bob(star, 0.18, period=LOOP // 2)
    pen = group("sk_pencil", (1.9, 1.0, 1.1), g, rot=(0.5, 0, -0.7))
    cyl("sk_pencil_b", 0.08, 1.1, (0, 0, 0), mat("pencil", "#facc15", rough=0.6), pen, verts=6, flat=True)
    cone("sk_pencil_tip", 0.08, 0.2, (0, 0, -0.65), mat("wood_tip", "#e8c49a", rough=0.7), pen, verts=6, rot=(math.pi, 0, 0), flat=True)
    bob(pen, 0.12, period=LOOP // 4)
    # open book
    bk = group("sk_book", (-2.3, -0.8, 0.05), g, rot=(0, 0, 0.5))
    for s in (-1, 1):
        box(f"sk_book_p{s}", (0.7, 0.9, 0.06), (s * 0.36, 0, 0.12), WHITE, bk, rot=(0, s * -0.18, 0), bevel=0.02)
    box("sk_book_cover", (1.5, 1.0, 0.05), (0, 0, 0.05), mat("bookcover", "#22c55e", rough=0.7), bk, bevel=0.02)
    # rainbow arch
    for k, c in enumerate(["#ff6a3d", "#facc15", "#22c55e", "#3b82f6"]):
        torus(f"sk_rainbow{k}", 2.0 - k * 0.2, 0.09, (0, -2.4, 0.0), mat("rb" + c, c, rough=0.5), g, rot=(math.pi / 2, 0, 0), major=48, minor=8, arc=math.pi)
    scatter(g, 81, keep=lambda x, y: -3 < x < 2.6 and -2.8 < y < 2.2)


def st_jollypops(g, accent="#ffcf3f"):
    """The Jolly Pops Arcade: Chompy the alligator catching treats."""
    GR = mat("gator", "#5bbf4a", rough=0.45)
    GRD = mat("gator_dark", "#3f9a35", rough=0.5)
    ch = group("jp_chompy", (0, 0.3, 0.05), g)
    sphere("jp_body", 0.62, (-0.5, 0, 0.6), GR, ch, scale=(1.7, 0.95, 0.8), segs=40, rings=20)
    sphere("jp_belly", 0.55, (-0.45, 0.25, 0.48), mat("gator_belly", "#d8f2a6", rough=0.6), ch, scale=(1.5, 0.6, 0.6), segs=32, rings=16)
    cone("jp_tail", 0.42, 1.5, (-2.0, 0, 0.5), GR, ch, verts=24, rot=(0, math.pi / 2 + 0.25, 0))
    for k in range(5):
        cone(f"jp_ridge{k}", 0.1, 0.25, (-1.3 + k * 0.32, 0, 1.12 - abs(k - 2) * 0.04), GRD, ch, verts=4, flat=True)
    for x in (-1.1, 0.0):
        for y in (-0.42, 0.42):
            cyl(f"jp_leg{x}{y}", 0.15, 0.4, (x, y, 0.2), GR, ch, verts=16, bevel=0.04)
    head = group("jp_head", (0.55, 0, 0.75), ch)
    box("jp_jaw", (1.2, 0.8, 0.28), (0.5, 0, -0.12), GR, head, bevel=0.12)
    box("jp_mouth", (1.05, 0.62, 0.06), (0.52, 0, 0.03), mat("mouth", "#ff7a8a", rough=0.5), head, bevel=0.02)
    upper = group("jp_upper", (0, 0, 0.05), head)
    box("jp_upper_b", (1.2, 0.82, 0.3), (0.5, 0, 0.15), GR, upper, bevel=0.13)
    for y in (-0.22, 0.22):
        sphere(f"jp_eye{y}", 0.17, (0.12, y, 0.4), WHITE, upper, segs=20, rings=12)
        sphere(f"jp_pupil{y}", 0.08, (0.2, y + (0.04 if y > 0 else -0.04), 0.45), INK, upper, segs=12, rings=8)
    for k in range(4):
        cone(f"jp_tooth{k}", 0.05, 0.1, (0.2 + k * 0.25, 0.35, 0.0), WHITE, upper, verts=6, rot=(math.pi, 0, 0))
    keys(upper, "rotation_euler", [(1, (0, 0, 0)), (12, (0, -0.55, 0)), (24, (0, 0, 0)), (36, (0, -0.55, 0)), (48, (0, 0, 0))], interp="BEZIER")
    # loop the chomp: repeat every 48 frames
    wave(ch, "location", 0, 0.35, period=LOOP // 2)
    # falling treats
    colors = ["#ff5fa2", "#ffcf3f", "#5ec8ff", "#ff7a3d"]
    for k, c in enumerate(colors):
        if k % 2:
            t = torus(f"jp_treat{k}", 0.2, 0.09, (1.0, 0.3, 4.0), mat("treat" + c, c, rough=0.35), g, major=24, minor=10)
        else:
            t = sphere(f"jp_treat{k}", 0.2, (1.0, 0.3, 4.0), mat("treat" + c, c, rough=0.25), g, segs=20, rings=12)
        pts = []
        for s in range(6):
            f = ((s + k * 1.5) % 6) / 6
            pts.append((1.0 + math.sin(k * 2.1) * 0.3, 0.3, 4.2 - f * 3.1))
        path(t, pts, period=LOOP // 4)
        spin(t, "X", 2, period=LOOP // 2)
    # lollipops + hot sauce
    for k, (x, y, c) in enumerate([(-2.4, -1.2, "#ff5fa2"), (2.5, -1.4, "#5ec8ff")]):
        lp = group(f"jp_lolly{k}", (x, y, 0.05), g)
        cyl(f"jp_lolly{k}_s", 0.05, 1.6, (0, 0, 0.8), WHITE, lp, verts=10)
        cyl(f"jp_lolly{k}_c", 0.5, 0.14, (0, 0, 1.85), mat("lolly" + c, c, rough=0.3), lp, verts=40, rot=(math.pi / 2, 0, 0), bevel=0.05)
        torus(f"jp_lolly{k}_sw", 0.3, 0.05, (0, 0.08, 1.85), WHITE, lp, rot=(math.pi / 2, 0, 0), major=32, minor=8)
        wave(lp, "rotation_euler", 1, 0.1, period=LOOP // 2, phase=k)
    hs = group("jp_sauce", (2.3, 0.9, 0.05), g, rot=(0, 0, -0.3))
    cyl("jp_sauce_b", 0.3, 1.1, (0, 0, 0.55), mat("sauce", "#e0312b", rough=0.3), hs, verts=24, bevel=0.04)
    cyl("jp_sauce_neck", 0.12, 0.35, (0, 0, 1.25), mat("sauce", "#e0312b", rough=0.3), hs, verts=20, r2=0.1)
    cyl("jp_sauce_cap", 0.12, 0.2, (0, 0, 1.5), INK, hs, verts=20)
    box("jp_sauce_label", (0.4, 0.04, 0.45), (0, 0.29, 0.6), mat("label", "#ffe9a8", rough=0.7), hs, bevel=0.01)
    wave(hs, "rotation_euler", 1, 0.08, period=LOOP // 8)
    scatter(g, 91, keep=lambda x, y: -3.2 < x < 3.2 and -2.2 < y < 2.0)


def st_playlounge(g, accent="#c9b6ff"):
    """Play Lounge: a night-out lounge with a disco ball."""
    sofa = group("pl_sofa", (0, -0.5, 0.05), g)
    torus("pl_sofa_seat", 1.75, 0.34, (0, 0, 0.36), mat("velvet_purple", "#4b3b8f", rough=0.85), sofa, major=48, minor=16, arc=math.pi,
          rot=(0, 0, math.pi))
    torus("pl_sofa_back", 2.0, 0.24, (0, 0, 0.82), mat("velvet_purple2", "#5b4aa8", rough=0.85), sofa, major=48, minor=12, arc=math.pi, rot=(0.35, 0, math.pi))
    t = group("pl_table", (0, 0.6, 0.05), g)
    cyl("pl_table_top", 0.72, 0.08, (0, 0, 0.45), GOLD, t, verts=40, bevel=0.02)
    cyl("pl_table_stem", 0.12, 0.42, (0, 0, 0.22), INK, t, verts=16, r2=0.3)
    for k, (x, y) in enumerate([(-0.25, -0.1), (0.25, 0.15)]):
        gl = group(f"pl_glass{k}", (x, y, 0.5), t)
        cyl(f"pl_glass{k}_stem", 0.015, 0.22, (0, 0, 0.11), GLASS, gl, verts=8)
        cone(f"pl_glass{k}_cup", 0.18, 0.22, (0, 0, 0.33), GLASS, gl, verts=24, rot=(math.pi, 0, 0))
        cone(f"pl_glass{k}_drink", 0.13, 0.12, (0, 0, 0.37), mat("drink", "#ff6a3d", emit="#ff6a3d", strength=1.5), gl, verts=24, rot=(math.pi, 0, 0))
    # disco ball on a stand
    st = group("pl_disco", (2.3, -1.2, 0.05), g)
    cyl("pl_disco_pole", 0.04, 3.2, (0, 0, 1.6), INK, st, verts=10)
    box("pl_disco_arm", (0.8, 0.06, 0.06), (-0.4, 0, 3.2), INK, st, bevel=0.01)
    ball = ico("pl_disco_ball", 0.55, (-0.8, 0, 2.6), mat("mirror", "#e3e7ef", rough=0.08, metal=1.0), st, sub=2)
    spin(ball, "Z", 1, period=LOOP)
    for k in range(3):
        bm_ = cone(f"pl_beam{k}", 0.5, 2.6, (-0.8, 0, 1.3), mat("beam" + str(k), accent if k != 1 else "#ff6a3d", emit=accent if k != 1 else "#ff6a3d", strength=1.2,
                   alpha=0.1), st, verts=24, rot=(0.0, 0.5 * (k - 1), 0))
        wave(bm_, "rotation_euler", 1, 0.3, period=LOOP // 2, phase=k * 2)
    # neon sign
    ns = group("pl_neon", (-1.6, -2.2, 0.05), g, rot=(0, 0, 0.2))
    cyl("pl_neon_post1", 0.05, 2.2, (-1.0, 0, 1.1), INK, ns, verts=8)
    cyl("pl_neon_post2", 0.05, 2.2, (1.0, 0, 1.1), INK, ns, verts=8)
    box("pl_neon_board", (2.4, 0.1, 0.9), (0, 0, 2.5), INK, ns, bevel=0.06)
    text("pl_neon_t", "LOUNGE", 0.5, (0, 0.08, 2.5), mat("neon", accent, emit=accent, strength=6.0), ns, depth=0.04)
    # string lights
    for k in range(9):
        t_ = k / 8
        x = -2.8 + t_ * 5.2
        z = 2.6 - math.sin(t_ * math.pi) * 0.5
        bulb = sphere(f"pl_bulb{k}", 0.08, (x, 1.8, z), WARM_GLOW, g, segs=10, rings=6)
        wave(bulb, "scale", 0, 0.25, period=LOOP // 8, phase=k)
    for x in (-2.8, 2.4):
        cyl(f"pl_lightpole{x}", 0.04, 2.7, (x, 1.8, 1.35), INK, g, verts=8)
    scatter(g, 101, n_trees=2, keep=lambda x, y: -3.2 < x < 3.2 and -2.8 < y < 2.4)


def palm(name, loc, parent, lean=0.2, h=2.8, seed=0):
    g = group(name, loc, parent)
    segs = 7
    for k in range(segs):
        t = k / segs
        cyl(f"{name}_t{k}", 0.13 - t * 0.04, h / segs * 1.08, (math.sin(t * 1.2) * lean * h, 0, (k + 0.5) * h / segs), mat("palmtrunk", "#9b7650", rough=0.8), g,
            verts=10, rot=(0, lean * 1.2 * t, 0))
    top = group(f"{name}_top", (math.sin(1.2) * lean * h, 0, h), g)
    for k in range(8):
        a = k / 8 * math.tau
        fr = cone(f"{name}_f{k}", 0.2, 1.6, (math.cos(a) * 0.65, math.sin(a) * 0.65, -0.2), mat("frond", "#3e9b57", rough=0.75), top, verts=4, flat=True,
                  rot=(math.sin(a) * 1.3, -math.cos(a) * 1.3, 0))
        fr.scale = (1.0, 0.35, 1.0)
    wave(top, "rotation_euler", 0, 0.06, period=LOOP // 2, phase=seed)
    return g


def st_hoyhoy(g, accent="#d9b45a"):
    """Hoy Hoy Ibiza: a whitewashed villa, a pool and palms at sunset."""
    A = mat("hh_accent", accent, rough=0.6)
    box("hh_terrace", (5.4, 4.2, 0.18), (0, 0, 0.09), mat("terrace", "#ead9bb", rough=0.9), g, bevel=0.05)
    v = group("hh_villa", (-1.0, -1.0, 0.18), g)
    box("hh_v1", (2.6, 1.8, 1.5), (0, 0, 0.75), PLASTER, v, bevel=0.08)
    box("hh_v2", (1.6, 1.3, 1.0), (0.5, -0.2, 2.0), PLASTER, v, bevel=0.08)
    box("hh_parapet", (1.2, 1.8, 0.16), (-0.7, 0, 1.58), PLASTER, v, bevel=0.04)
    for x in (-0.75, 0.05):
        box(f"hh_win{x}", (0.5, 0.05, 0.7), (x, 0.91, 0.85), mat("hhwin", "#244b78", rough=0.2, metal=0.2), v, bevel=0.02)
    box("hh_door", (0.5, 0.05, 0.95), (0.85, 0.91, 0.48), A, v, bevel=0.02)
    cyl("hh_door_arch", 0.25, 0.05, (0.85, 0.915, 0.95), A, v, verts=24, rot=(math.pi / 2, 0, 0))
    box("hh_win2", (0.9, 0.05, 0.5), (0.5, 0.46, 2.05), mat("hhwin", "#244b78", rough=0.2, metal=0.2), v, bevel=0.02)
    # bougainvillea
    for k in range(5):
        ico(f"hh_flower{k}", 0.22, (-1.25 + k * 0.12, 0.95, 1.2 + (k % 2) * 0.2), mat("bougain", "#e64c9a", rough=0.8), v, sub=1)
    pool = group("hh_pool", (1.1, 0.9, 0.18), g)
    box("hh_pool_rim", (2.6, 1.6, 0.16), (0, 0, 0.06), PLASTER, pool, bevel=0.04)
    water = box("hh_water", (2.36, 1.36, 0.06), (0, 0, 0.12), mat("water", "#2fb7d6", rough=0.05, emit="#1aa7c9", strength=0.4), pool, bevel=0.0)
    wave(water, "location", 2, 0.015, period=LOOP // 4)
    for k, x in enumerate((0.0, 1.0)):
        ln = group(f"hh_lounger{k}", (x, 2.0, 0.18), g, rot=(0, 0, 0.1))
        box(f"hh_lounger{k}_b", (0.5, 1.0, 0.1), (0, 0, 0.25), A, ln, bevel=0.03)
        box(f"hh_lounger{k}_back", (0.5, 0.45, 0.08), (0, -0.45, 0.45), A, ln, rot=(-0.7, 0, 0), bevel=0.03)
    um = group("hh_umbrella", (-0.5, 2.1, 0.18), g)
    cyl("hh_um_pole", 0.03, 1.6, (0, 0, 0.8), WHITE, um, verts=8)
    cone("hh_um_top", 0.9, 0.35, (0, 0, 1.65), mat("umbrella", "#ff6a3d", rough=0.7), um, verts=12, flat=True)
    palm("hh_palm1", (2.4, -1.2, 0.18), g, lean=0.18, seed=1)
    palm("hh_palm2", (-2.6, 1.3, 0.18), g, lean=-0.14, h=2.4, seed=2)
    sun = sphere("hh_sun", 0.7, (0.8, -3.0, 4.2), mat("sun", "#ffc36b", emit="#ffb347", strength=5.0), g, segs=32, rings=16)
    bob(sun, 0.1, period=LOOP)
    scatter(g, 111, n_trees=1, n_bush=1, keep=lambda x, y: -3.2 < x < 3.2 and -2.6 < y < 2.8)


def st_skills(g):
    """Toolkit: tech cubes orbiting a workbench, with turning gears."""
    wb = group("sk_bench", (0, -0.2, 0.05), g)
    box("skb_top", (2.6, 1.2, 0.14), (0, 0, 0.9), WOOD, wb, bevel=0.04)
    for x in (-1.15, 1.15):
        box(f"skb_leg{x}", (0.14, 1.0, 0.85), (x, 0, 0.43), WOOD_D, wb, bevel=0.03)
    tb = group("skb_toolbox", (-0.6, 0, 0.97), wb)
    box("skb_tb", (0.9, 0.45, 0.4), (0, 0, 0.2), EMBER, tb, bevel=0.05)
    torus("skb_tb_h", 0.2, 0.03, (0, 0, 0.42), INK, tb, rot=(math.pi / 2, 0, 0), major=20, minor=6, arc=math.pi)
    lap = group("skb_laptop", (0.65, 0, 0.97), wb)
    box("skb_lap_base", (0.9, 0.6, 0.05), (0, 0.05, 0.03), STEEL, lap, bevel=0.02)
    lid = group("skb_lap_lid", (0, -0.24, 0.05), lap, rot=(-0.25, 0, 0))
    box("skb_lap_lid_b", (0.9, 0.04, 0.6), (0, 0, 0.3), STEEL, lid, bevel=0.02)
    screen("skills", (0.82, 0.52), (0, 0.025, 0.3), lid)
    # orbiting cubes
    orbit = group("sk_orbit", (0, -0.2, 2.6), g)
    spin(orbit, "Z", 1, period=LOOP)
    labels = [("TS", "#3178c6"), ("JS", "#f0c419"), ("Node", "#3c873a"), ("React", "#58c4dc"), ("SQL", "#7c3aed"), ("AI", "#ff6a3d")]
    for k, (lbl, c) in enumerate(labels):
        a = k / len(labels) * math.tau
        cb = group(f"sk_cube{k}", (math.cos(a) * 2.2, math.sin(a) * 2.2, math.sin(a * 2) * 0.3), orbit)
        box(f"sk_cube{k}_b", (0.7, 0.7, 0.7), (0, 0, 0), mat("skc" + c, c, rough=0.4), cb, bevel=0.1)
        for face in range(4):
            fa = face * math.pi / 2
            text(f"sk_cube{k}_t{face}", lbl, 0.2 if len(lbl) > 3 else 0.28, (math.sin(fa) * 0.36, math.cos(fa) * 0.36, 0), WHITE, cb, depth=0.02,
                 rot=(math.pi / 2, 0, math.pi - fa), bevel=0.003)
        spin(cb, "Z", -1, period=LOOP)  # counter-spin keeps labels facing out roughly
        bob(cb, 0.12, period=LOOP // 4, phase=k)
    # gears
    for k, (x, y, r, d) in enumerate([(-2.3, -1.2, 0.6, 1), (-1.4, -1.6, 0.4, -1)]):
        gr = group(f"sk_gear{k}", (x, y, 1.2 + k * 0.3), g, rot=(math.pi / 2, 0, 0.4))
        cyl(f"sk_gear{k}_b", r, 0.18, (0, 0, 0), DARK, gr, verts=40, bevel=0.03)
        for t in range(10):
            a = t / 10 * math.tau
            box(f"sk_gear{k}_tooth{t}", (0.14, 0.18, 0.16), (math.cos(a) * (r + 0.05), math.sin(a) * (r + 0.05), 0), DARK, gr, rot=(0, 0, a), bevel=0.02)
        cyl(f"sk_gear{k}_hub", r * 0.3, 0.22, (0, 0, 0), EMBER, gr, verts=24)
        spin(gr, "Z", d, period=LOOP // 2)
    scatter(g, 121, keep=lambda x, y: -3.2 < x < 3.2 and -3 < y < 2.6)


def st_contact(g):
    """Contact: a paper plane loops over a mailbox and a 'Say hi' sign."""
    mb = group("ct_mailbox", (-0.4, -0.3, 0.05), g)
    cyl("ct_mb_post", 0.09, 1.3, (0, 0, 0.65), WOOD_D, mb, verts=12)
    box("ct_mb_box", (0.8, 1.2, 0.7), (0, 0, 1.6), EMBER, mb, bevel=0.25)
    box("ct_mb_slot", (0.5, 0.04, 0.06), (0, 0.61, 1.7), INK, mb, bevel=0.01)
    fl = group("ct_mb_flag", (0.42, 0.1, 1.6), mb)
    box("ct_mb_flag_b", (0.04, 0.1, 0.55), (0, 0, 0.27), WHITE, fl, bevel=0.01)
    wave(fl, "rotation_euler", 0, 0.35, period=LOOP // 4)
    # envelopes stacked
    for k in range(3):
        box(f"ct_env{k}", (0.6, 0.4, 0.04), (0.9 + k * 0.05, 0.6, 0.08 + k * 0.05), WHITE, g, rot=(0, 0, 0.2 * k), bevel=0.01)
    # paper plane
    pl = group("ct_plane", (0, 0, 3.0), g)
    import bmesh
    import bpy
    bm = bmesh.new()
    v = [bm.verts.new(p) for p in [(0.55, 0, 0), (-0.45, 0.42, 0.05), (-0.3, 0, -0.08), (-0.45, -0.42, 0.05)]]
    bm.faces.new((v[0], v[1], v[2]))
    bm.faces.new((v[0], v[2], v[3]))
    me = bpy.data.meshes.new("ct_plane_m")
    bm.to_mesh(me)
    bm.free()
    po = bpy.data.objects.new("ct_plane_m", me)
    bpy.context.scene.collection.objects.link(po)
    lib.finish(po, "ct_plane_m", mat("paper", "#ffffff", rough=0.6), pl, flat=True)
    pts = []
    for s in range(12):
        a = s / 12 * math.tau
        pts.append((math.cos(a) * 2.2, math.sin(a) * 1.6, 3.0 + math.sin(a * 2) * 0.4))
    path(pl, pts, period=LOOP // 2)
    keys(pl, "rotation_euler", [(1 + s * (LOOP // 2) / 12, (0.35, 0, s / 12 * math.tau + math.pi / 2)) for s in range(13)], cyclic=True, interp="LINEAR")
    sign("ct_sign", "SAY HI!", (1.8, -1.0, 0.05), g, w=1.8, h=0.7, post=1.1, color="#ff6a3d", ink="#ffffff", size=0.36)
    bench = group("ct_bench", (-2.2, 0.9, 0.05), g, rot=(0, 0, 0.5))
    box("ct_bench_seat", (1.6, 0.5, 0.1), (0, 0, 0.5), WOOD, bench, bevel=0.03)
    box("ct_bench_back", (1.6, 0.08, 0.5), (0, -0.22, 0.85), WOOD, bench, bevel=0.03)
    for x in (-0.65, 0.65):
        box(f"ct_bench_leg{x}", (0.08, 0.45, 0.5), (x, 0, 0.25), INK, bench, bevel=0.02)
    lamp("ct_lamp", (2.8, 0.9, 0.05), g, h=1.9)
    scatter(g, 131, n_trees=4, keep=lambda x, y: -3 < x < 3.2 and -2 < y < 2)


STATIONS = [
    ("hero", st_hero, 6.0),
    ("about", st_about, 5.4),
    ("experience", st_experience, 5.8),
    ("youhook", st_youhook, 5.6),
    ("shopfaymont", st_shopfaymont, 5.6),
    ("roadster", st_roadster, 5.8),
    ("nightedition", st_nightedition, 6.0),
    ("jobapply", st_jobapply, 5.6),
    ("seekho", st_seekho, 5.4),
    ("jollypops", st_jollypops, 5.6),
    ("playlounge", st_playlounge, 5.6),
    ("hoyhoy", st_hoyhoy, 5.8),
    ("skills", st_skills, 5.6),
    ("contact", st_contact, 5.6),
]
SPACING = 30.0
CAM = (0.0, 13.0, 6.2)    # camera offset from the island centre (in front, above)
LOOK = (0.0, 0.0, 1.5)


def station_loc(i):
    return (9.0 * (1 if i % 2 else -1), -i * SPACING, math.sin(i * 1.3) * 1.8)


world = group("world")
for i, (sid, fn, r) in enumerate(STATIONS):
    if ONLY and sid not in ONLY:
        continue
    loc = station_loc(i)
    g = island(f"station_{sid}", loc, r=r, seed=i * 7 + 3, parent=world)
    g["index"] = i
    content = group(f"content_{sid}", (0, 0, 0), g)
    content.scale = (1.22, 1.22, 1.22)
    fn(content)
    marker(f"cam_{sid}", tuple(a + b for a, b in zip(loc, CAM)), world)
    marker(f"look_{sid}", tuple(a + b for a, b in zip(loc, LOOK)), world)
    # The robot hovers at the front corner of the island on the side away from the card.
    # The camera looks from +Y, so -X is screen-right: even stations (card on the left) get -X.
    marker(f"bot_{sid}", (loc[0] + (-3.1 if i % 2 == 0 else 3.1), loc[1] + 3.4, loc[2] + 0.5), world)

# decoration: small islands and clouds between the stations
if not ONLY:
    rnd = random.Random(5)
    for k in range(18):
        i = k * (len(STATIONS) - 1) / 17
        y = -i * SPACING - rnd.uniform(-8, 8)
        x = rnd.choice((-1, 1)) * rnd.uniform(18, 30)
        z = rnd.uniform(-6, 7)
        mini = island(f"deco_{k}", (x, y, z), r=rnd.uniform(1.4, 2.6), seed=200 + k, parent=world)
        if k % 2 == 0:
            (pine if k % 4 == 0 else tree)(f"deco_{k}_t", (0.2, 0, 0.05), mini, seed=k)
        else:
            rock(f"deco_{k}_r", (0, 0, 0.15), mini, s=0.4, seed=k)
        bob(mini, rnd.uniform(0.3, 0.6), period=LOOP, phase=rnd.uniform(0, 6))
    for k in range(14):
        i = k * (len(STATIONS) - 1) / 13
        # keep clouds well clear of the camera path (x ±9, a few units above the islands)
        c = cloud(f"cloud_{k}", (rnd.choice((-1, 1)) * rnd.uniform(26, 40), -i * SPACING - rnd.uniform(-10, 10), rnd.uniform(-10, -5) if k % 3 else rnd.uniform(10, 14)),
                  s=rnd.uniform(1.0, 1.8), seed=k)
        c.parent = world
        wave(c, "location", 0, rnd.uniform(0.6, 1.2), period=LOOP, phase=rnd.uniform(0, 6))

os.makedirs(os.path.dirname(OUT), exist_ok=True)
if not ONLY:
    lib.export(OUT)
    print("WORLD wrote", OUT, os.path.getsize(OUT))

if "--render" in ARGS:
    shot = os.path.join(ROOT, "blender", "renders")
    os.makedirs(shot, exist_ok=True)
    for i, (sid, _, _) in enumerate(STATIONS):
        if ONLY and sid not in ONLY:
            continue
        loc = station_loc(i)
        cam = tuple(a + b for a, b in zip(loc, CAM))
        look = tuple(a + b for a, b in zip(loc, LOOK))
        lib.render(os.path.join(shot, f"st_{sid}.png"), cam, look, lens=32, size=(960, 620), samples=16, frame=60)
