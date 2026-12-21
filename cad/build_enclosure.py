#!/usr/bin/env python3
"""ecp5-cam enclosure: two-piece clamshell for PA12 MJF, built with build123d.

    python cad/build_enclosure.py            # build -> check -> render -> export
    python cad/build_enclosure.py --no-render
    # in VS Code with the OCP CAD Viewer extension: run the file, show() is called

Inputs:  cad/config.json and cad/board.step (both from cad/gen_config.py).
Outputs: cad/out/{front_shell,rear_shell}.{step,stl}, cad/out/renders/*.png

Frame: same as config.json and board.step. X right, Y toward the camera edge
(+Y = front = lens direction), Z = 0 at the board's bottom face.

Why the split is horizontal, at Z_SPLIT, and not perpendicular to the lens:
the OV7670 sits in a right-angle socket, so its lens looks out along +Y in the
plane of the board, and every M3 hole is vertical. A split perpendicular to
the lens would leave the board to be slid sideways into a sleeve, past the
Pmod sockets and the buttons, with screws you can't reach. With a horizontal
split the board drops onto the standoffs, the lid drops over it, and the same
five M3 screws clamp lid -> board -> standoff -> insert. The names follow the
request:
  front_shell = the LID: camera tower, lens collar, LED windows, buttons,
                vents over the ECP5, header openings, screw counterbores.
  rear_shell  = the BASE: floor, M3 heat-set standoffs, 1/4"-20 tripod boss,
                USB-C, Pmod and wall cutouts, light-tight tongue.
"""
from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass
from pathlib import Path

from build123d import (Align, Box, Compound, Cylinder, Part, Pos, Rectangle,
                       RectangleRounded, Rot, export_step, export_stl, extrude,
                       import_step, offset, Kind)

HERE = Path(__file__).resolve().parent
OUT = HERE / "out"
MIN = (Align.MIN, Align.MIN, Align.MIN)
CEN = (Align.CENTER, Align.CENTER, Align.MIN)


# ------------------------------------------------------------------ parameters
@dataclass
class P:
    # Walls. MJF PA12 is solid down to ~0.8 mm, but 2.0 mm walls stay flat and
    # opaque. Grey PA12 transmits light at 1 mm; dye it black for light-tightness.
    wall: float = 2.0
    floor: float = 2.5          # thicker: carries the insert holes and tripod loads
    ceil: float = 2.0
    clr_board: float = 0.30     # board edge -> wall (MJF +/-0.2 mm plus FR-4 routing +/-0.1)
    clr_conn: float = 0.30      # connector / plug -> cutout edge
    clr_part: float = 0.80      # component tops -> ceiling
    fit: float = 0.20           # tongue/groove clearance per side, mating printed parts
    rim_gap: float = 0.15       # lid rim sits this far above the base rim (see Z_SPLIT)
    corner_r: float = 2.0
    standoff_h: float = 5.0     # below the board: clears THT pins (1.4 mm) and the USB shield tabs
    standoff_d: float = 6.8     # inside the 7 mm hole keepout
    m3_insert_hole: float = 4.0 # M3 x 5.7 heat-set insert (e.g. Ruthex RX-M3x5.7)
    m3_insert_depth: float = 6.2
    m3_clear: float = 3.4
    m3_cbore_d: float = 6.2     # ISO 7380 button head M3 (5.7 mm head)
    m3_cbore_depth: float = 1.5
    tongue_h: float = 1.5
    tripod_hole: float = 9.6    # 1/4"-20 heat-set insert, 10 mm long
    tripod_depth: float = 10.0
    tripod_boss_d: float = 18.0
    foot_h: float = 5.0         # boss and feet stand this far below the floor
    rib_t: float = 2.0
    rib_clear_below_pins: float = 1.1
    led_bore: float = 1.6       # open window, or press in a 1.5 mm PMMA rod as a light pipe
    led_block_gap: float = 0.4  # light block bottom above the LED tops
    btn_tab_w: float = 4.0
    btn_tab_len: float = 10.0
    btn_tab_t: float = 1.2      # flexure thickness (ceiling is thinned from the top)
    btn_slot: float = 0.7
    btn_post_d: float = 3.0
    btn_gap: float = 0.30       # post tip above the switch actuator
    vent_w: float = 1.5
    vent_pitch: float = 3.0
    lens_radial: float = 0.30   # bore radius - lens radius
    collar_len: float = 3.0     # collar boss in front of the tower wall
    collar_wall: float = 2.0
    holder_gap: float = 0.5     # lens holder front face -> tower wall
    module_clr: float = 0.30
    module_side_clr: float = 0.50
    slot_rib: float = 1.5       # guide ribs that hold the module's side edges


def load_cfg():
    return json.loads((HERE / "config.json").read_text())


def bx(x0, x1, y0, y1, z0, z1) -> Part:
    return Pos(x0, y0, z0) * Box(x1 - x0, y1 - y0, z1 - z0, align=MIN)


def cyl_z(x, y, z0, z1, d) -> Part:
    return Pos(x, y, z0) * Cylinder(d / 2, z1 - z0, align=CEN)


def cyl_y(x, z, y0, y1, d) -> Part:
    return Pos(x, y0, z) * Rot(-90, 0, 0) * Cylinder(d / 2, y1 - y0, align=CEN)


def rrect_prism(x0, x1, y0, y1, z0, z1, r) -> Part:
    face = Pos((x0 + x1) / 2, (y0 + y1) / 2) * RectangleRounded(x1 - x0, y1 - y0, r)
    return Pos(0, 0, z0) * extrude(face, z1 - z0)


def fuse(parts):
    out = parts[0]
    for p in parts[1:]:
        out = out + p
    return out


# ------------------------------------------------------------------ geometry
class Geometry:
    """All derived dimensions, so shells, checks and renders agree."""

    def __init__(self, cfg, p: P, parts_top_z: float):
        self.cfg, self.p = cfg, p
        b = cfg["board"]
        t = b["thickness"]
        self.t = t
        bx0, by0, bx1, by1 = b["bbox"]
        c = p.clr_board
        # cavity of the main body
        self.cx0, self.cx1, self.cy0, self.cy1 = bx0 - c, bx1 + c, by0 - c, by1 + c
        self.z_floor_in = -p.standoff_h
        self.z_floor_out = self.z_floor_in - p.floor
        self.z_ceil_in = round(parts_top_z + p.clr_part, 2)
        self.z_ceil_out = self.z_ceil_in + p.ceil
        # Split height: just above the tallest side-entry connector, so every
        # wall cutout is an open-topped notch in the base and the lid rim closes it.
        side_top = max([pm["Z"][1] for pm in cfg["pmods"]] + [cfg["usb_c"]["z"][1]])
        self.z_split = round(side_top + p.clr_conn, 2)

        # camera tower (module + lens holder)
        m = cfg["camera"]["module"]
        la = cfg["camera"]["lens_axis"]
        self.mod_x0 = m["x_center"] - m["pcb_w"] / 2
        self.mod_x1 = m["x_center"] + m["pcb_w"] / 2
        self.tx0 = self.mod_x0 - p.module_side_clr
        self.tx1 = self.mod_x1 + p.module_side_clr
        self.ty0 = self.cy1 - 1.3              # tower cavity overlaps the body cavity
        self.ty1 = la["holder_front_Y"] + p.holder_gap   # tower front wall, inner face
        self.tz_in = m["z_top"] + p.module_clr
        self.lens = la
        self.m = m
        self.lx, _, self.lz = la["origin"]


def outer_solid(g: Geometry) -> Part:
    p = g.p
    w = p.wall
    body = rrect_prism(g.cx0 - w, g.cx1 + w, g.cy0 - w, g.cy1 + w,
                       g.z_floor_out, g.z_ceil_out, p.corner_r)
    tower = rrect_prism(g.tx0 - w, g.tx1 + w, g.ty0 - w, g.ty1 + w,
                        g.z_floor_out, g.tz_in + p.ceil, p.corner_r)
    return body + tower


def cavity(g: Geometry) -> Part:
    return (bx(g.cx0, g.cx1, g.cy0, g.cy1, g.z_floor_in, g.z_ceil_in)
            + bx(g.tx0, g.tx1, g.ty0, g.ty1, g.z_floor_in, g.tz_in))


def inner_outline(g: Geometry):
    """2D cavity outline at the split plane (body + tower)."""
    a = Pos((g.cx0 + g.cx1) / 2, (g.cy0 + g.cy1) / 2) * Rectangle(g.cx1 - g.cx0, g.cy1 - g.cy0)
    b = Pos((g.tx0 + g.tx1) / 2, (g.ty0 + g.ty1) / 2) * Rectangle(g.tx1 - g.tx0, g.ty1 - g.ty0)
    return a + b


def ring(g: Geometry, out_by: float, z0: float, z1: float) -> Part:
    inner = inner_outline(g)
    grown = offset(inner, out_by, kind=Kind.INTERSECTION)
    return Pos(0, 0, z0) * extrude(grown - inner, z1 - z0)


# ------------------------------------------------------------------ rear shell (base)
def rear_shell(g: Geometry) -> Part:
    cfg, p = g.cfg, g.p
    shell = outer_solid(g) - cavity(g)
    base = shell & bx(-200, 200, -200, 200, -100, g.z_split)
    # light-tight tongue on the inner half of the wall
    base += ring(g, p.wall / 2 - p.fit / 2, g.z_split, g.z_split + p.tongue_h)

    feats = []
    # M3 standoffs with heat-set inserts. The board sits on them; lid bosses
    # press it down, so one screw per hole clamps the whole stack.
    for h in cfg["holes"]:
        feats.append(cyl_z(h["X"], h["Y"], g.z_floor_in - 0.01, 0.0, p.standoff_d))
    # module cradle: supports the OV7670's bottom edge (focus-ring torque goes here)
    m = g.m
    feats.append(bx(g.mod_x0 + p.slot_rib, g.mod_x1 - p.slot_rib,
                    m["pcb_back_Y"] - 0.5, m["pcb_front_Y"] + 0.5,
                    g.z_floor_in - 0.01, m["z_bottom"] - p.module_clr))
    # tripod boss + feet + ribs
    tx, ty = tripod_xy(g)
    rib_top = -1.4 - p.rib_clear_below_pins       # THT pins reach Z = -1.4
    boss_top = -1.5
    feats.append(cyl_z(tx, ty, g.z_floor_out - p.foot_h, boss_top, p.tripod_boss_d))
    for h in cfg["holes"][:4]:
        feats.append(cyl_z(h["X"], h["Y"], g.z_floor_out - p.foot_h, g.z_floor_out + 0.01, 10.0))
    feats.append(bx(g.cx0, g.cx1, ty - p.rib_t / 2, ty + p.rib_t / 2, g.z_floor_in - 0.01, rib_top))
    feats.append(bx(tx - p.rib_t / 2, tx + p.rib_t / 2, g.cy0, g.cy1, g.z_floor_in - 0.01, rib_top))
    for h in cfg["holes"][:4]:                     # diagonal-ish ribs to the standoffs
        feats.append(rib_between(tx, ty, h["X"], h["Y"], g.z_floor_in - 0.01, rib_top, p.rib_t))
    base = base + fuse(feats)

    cuts = []
    for h in cfg["holes"]:
        cuts.append(cyl_z(h["X"], h["Y"], -p.m3_insert_depth, 0.5, p.m3_insert_hole))
    cuts.append(cyl_z(tx, ty, g.z_floor_out - p.foot_h - 0.5,
                      g.z_floor_out - p.foot_h + p.tripod_depth, p.tripod_hole))
    cuts += wall_cutouts(g)
    return base - fuse(cuts)


def tripod_xy(g):
    e = g.cfg["ecp5"]["body"]
    return round((e[0] + e[2]) / 2, 2), round((e[1] + e[3]) / 2, 2)


def rib_between(x0, y0, x1, y1, z0, z1, t):
    import math
    L = math.hypot(x1 - x0, y1 - y0)
    ang = math.degrees(math.atan2(y1 - y0, x1 - x0))
    return Pos((x0 + x1) / 2, (y0 + y1) / 2, z0) * Rot(0, 0, ang) * Box(L, t, z1 - z0, align=CEN)


def wall_cutouts(g: Geometry):
    """Side and rear connector openings: open-topped notches in the base."""
    cfg, p = g.cfg, g.p
    w = p.wall
    ztop = g.z_split + p.tongue_h + 0.5
    cuts = []
    for pm in cfg["pmods"]:                      # Pmod sockets face +X
        y0, y1 = pm["Y"]
        cuts.append(bx(g.cx1 - 1.0, g.cx1 + w + 1, y0 - p.clr_conn, y1 + p.clr_conn,
                       pm["Z"][0] - p.clr_conn, ztop))
    u = cfg["usb_c"]                             # USB-C faces -Y; opening fits the plug overmold
    ow, oh = u["plug_overmold"]
    zc = (u["z"][0] + u["z"][1]) / 2
    cuts.append(bx(u["center_X"] - ow / 2 - p.clr_conn, u["center_X"] + ow / 2 + p.clr_conn,
                   g.cy0 - w - 1, g.cy0 + 1.0, zc - oh / 2 - p.clr_conn, ztop))
    return cuts


# ------------------------------------------------------------------ front shell (lid)
def front_shell(g: Geometry) -> Part:
    cfg, p = g.cfg, g.p
    shell = outer_solid(g) - cavity(g)
    z_rim = g.z_split + p.rim_gap
    lid = shell & bx(-200, 200, -200, 200, z_rim, 200)
    # groove that takes the base's tongue
    lid -= ring(g, p.wall / 2 + p.fit / 2, z_rim - 0.1, g.z_split + p.tongue_h + p.fit)

    feats, cuts = [], []
    t = g.t
    # screw bosses: press the board onto the standoffs
    for h in cfg["holes"]:
        feats.append(cyl_z(h["X"], h["Y"], t, g.z_ceil_in + 0.01, p.standoff_d))
        cuts.append(cyl_z(h["X"], h["Y"], t - 0.5, g.z_ceil_out + 1, p.m3_clear))
        cuts.append(cyl_z(h["X"], h["Y"], g.z_ceil_out - p.m3_cbore_depth, g.z_ceil_out + 1,
                          p.m3_cbore_d))

    # module guide ribs: slots for the OV7670's side edges, lowered over it vertically
    m = g.m
    for xe, sgn in ((g.tx0, 1), (g.tx1, -1)):
        xa, xb = sorted((xe, xe + sgn * (p.slot_rib + p.module_side_clr)))
        feats.append(bx(xa, xb, m["pcb_front_Y"] + p.module_clr, m["pcb_front_Y"] + 2.0,
                        z_rim, g.tz_in + 0.01))
        feats.append(bx(xa, xb, g.ty0, m["pcb_back_Y"] - p.module_clr, z_rim, g.tz_in + 0.01))

    # lens collar: stepped bore. Light from outside must turn three corners:
    # down the 0.3 mm annulus round the focus body, across the step face,
    # along the thread annulus, then past the holder's front face.
    la = g.lens
    yw = g.ty1 + p.wall
    d_body = m["lens_body_d"] + 2 * p.lens_radial
    d_thr = m["lens_thread_d"] + 2 * p.lens_radial
    feats.append(cyl_y(g.lx, g.lz, yw - 0.01, yw + p.collar_len, d_body + 2 * p.collar_wall))
    y_step = la["lens_body_rear_Y"] - m["focus_travel"] - p.lens_radial
    y_step = max(y_step, g.ty1 + 0.4)
    cuts.append(cyl_y(g.lx, g.lz, g.ty1 - 0.5, yw + p.collar_len + 1, d_thr))
    cuts.append(cyl_y(g.lx, g.lz, y_step, yw + p.collar_len + 1, d_body))
    g.y_step, g.y_collar = y_step, yw + p.collar_len

    # LED light block: one bore per LED, block walls stop LED-to-LED bleed
    leds = cfg["leds"]
    if leds:
        xs = [l["X"] for l in leds]; ys = [l["Y"] for l in leds]
        ztop_led = g.led_top
        feats.append(bx(min(xs) - 1.1, max(xs) + 1.1, min(ys) - 1.3, max(ys) + 1.3,
                        ztop_led + p.led_block_gap, g.z_ceil_in + 0.01))
        for l in leds:
            cuts.append(cyl_z(l["X"], l["Y"], ztop_led, g.z_ceil_out + 1, p.led_bore))

    # flexure buttons: U-slot cantilever, thinned from the top, post on the free end
    for bt in cfg["buttons"]:
        x, y = bt["X"], bt["Y"]
        w2 = p.btn_tab_w / 2
        y_end = y + p.btn_post_d / 2 + 0.5
        y_hinge = y_end - p.btn_tab_len
        s = p.btn_slot
        zc0, zc1 = g.z_ceil_in - 0.5, g.z_ceil_out + 1
        cuts.append(bx(x - w2 - s, x - w2, y_hinge, y_end + s, zc0, zc1))
        cuts.append(bx(x + w2, x + w2 + s, y_hinge, y_end + s, zc0, zc1))
        cuts.append(bx(x - w2 - s, x + w2 + s, y_end, y_end + s, zc0, zc1))
        cuts.append(bx(x - w2, x + w2, y_hinge, y_end, g.z_ceil_in + p.btn_tab_t, zc1))
        feats_post = cyl_z(x, y, g.btn_top[bt["ref"]] + p.btn_gap, g.z_ceil_in + 0.01, p.btn_post_d)
        feats.append(feats_post)

    # vents over the ECP5 (convection out of the top)
    e = cfg["ecp5"]["body"]
    xc = (e[0] + e[2]) / 2
    n = int((e[2] - e[0] - p.vent_w) // p.vent_pitch) + 1
    for i in range(n):
        x = xc + (i - (n - 1) / 2) * p.vent_pitch
        cuts.append(bx(x - p.vent_w / 2, x + p.vent_w / 2, e[1] + 1, e[3] - 1,
                       g.z_ceil_in - 0.5, g.z_ceil_out + 1))

    # header openings (cables plug in from above): JTAG + jumper merged, robot link
    cuts += top_header_cutouts(g)

    lid = lid + fuse(feats)
    lid = lid - fuse(cuts)
    return lid


def top_header_cutouts(g: Geometry):
    p = g.p
    c = p.clr_conn
    rects = [h["outline"] for h in [g.cfg["jtag"], g.cfg["robot_link"]] + g.cfg["jumpers"]]
    rects = [[r[0] - c, r[1] - c, r[2] + c, r[3] + c] for r in rects]
    merged = True
    while merged:                                 # merge openings closer than 1.5 mm
        merged = False
        for i in range(len(rects)):
            for j in range(i + 1, len(rects)):
                a, b = rects[i], rects[j]
                gx = max(a[0], b[0]) - min(a[2], b[2])
                gy = max(a[1], b[1]) - min(a[3], b[3])
                if max(gx, gy) < 1.5:
                    rects[i] = [min(a[0], b[0]), min(a[1], b[1]), max(a[2], b[2]), max(a[3], b[3])]
                    rects.pop(j)
                    merged = True
                    break
            if merged:
                break
    g.header_openings = rects
    return [bx(r[0], r[2], r[1], r[3], g.z_ceil_in - 0.5, g.z_ceil_out + 1) for r in rects]


# ------------------------------------------------------------------ OV7670 proxy
def module_proxy(g: Geometry) -> dict:
    """Assumed OV7670 + M12 lens, for checks and renders (see config.camera.module)."""
    m, la, cfg = g.m, g.lens, g.cfg
    sock = cfg["camera"]["socket"]
    lx, lz = g.lx, g.lz
    pcb = bx(g.mod_x0, g.mod_x1, m["pcb_back_Y"], m["pcb_front_Y"], m["z_bottom"], m["z_top"])
    spacer = bx(sock["pin_x"][0] - 1.27, sock["pin_x"][1] + 1.27, sock["face_Y"],
                m["pcb_back_Y"], sock["row_Z"][0] - 1.27, sock["row_Z"][1] + 1.27)
    back = bx(lx - 10, lx + 10, m["pcb_back_Y"] - m["back_parts_h"], m["pcb_back_Y"],
              sock["row_Z"][1] + 2, m["z_top"] - 2)
    hb = m["holder_base"]
    holder = (bx(lx - hb / 2, lx + hb / 2, m["pcb_front_Y"], m["pcb_front_Y"] + m["holder_base_h"],
                 lz - hb / 2, lz + hb / 2)
              + cyl_y(lx, lz, m["pcb_front_Y"] + m["holder_base_h"] - 0.01, la["holder_front_Y"],
                      m["holder_tube_od"]))
    lens = (cyl_y(lx, lz, la["holder_front_Y"] - 0.01, la["lens_body_rear_Y"], m["lens_thread_d"])
            + cyl_y(lx, lz, la["lens_body_rear_Y"] - 0.01, la["lens_front_Y"], m["lens_body_d"]))
    return {"module": pcb + spacer + back + holder, "lens": lens}


# ------------------------------------------------------------------ build
def parts_top_z(board) -> float:
    return board.bounding_box().max.Z


def top_z_in(board, x0, x1, y0, y1) -> float:
    """Highest part surface over an XY window, measured on board.step (the
    config's nominal heights are datasheet values; the models win)."""
    z = 0.0
    for s in board.solids():
        bb = s.bounding_box()
        if bb.max.X > x0 and bb.min.X < x1 and bb.max.Y > y0 and bb.min.Y < y1 and bb.min.Z > 1.0:
            z = max(z, bb.max.Z)
    return round(z, 3)


def build(p: P | None = None, board=None):
    p = p or P()
    cfg = load_cfg()
    if board is None:
        board = import_step(str(HERE / "board.step"))
    g = Geometry(cfg, p, parts_top_z(board))
    leds = cfg["leds"]
    g.led_top = top_z_in(board, min(l["X"] for l in leds) - 1.1, max(l["X"] for l in leds) + 1.1,
                         min(l["Y"] for l in leds) - 1.3, max(l["Y"] for l in leds) + 1.3)
    g.btn_top = {b["ref"]: top_z_in(board, b["X"] - p.btn_post_d / 2, b["X"] + p.btn_post_d / 2,
                                    b["Y"] - p.btn_post_d / 2, b["Y"] + p.btn_post_d / 2)
                 for b in cfg["buttons"]}
    rear = rear_shell(g)
    front = front_shell(g)
    rear.label, front.label = "rear_shell", "front_shell"
    mod = module_proxy(g)
    return {"g": g, "cfg": cfg, "board": board, "rear_shell": rear, "front_shell": front, **mod}


def export(res):
    OUT.mkdir(exist_ok=True)
    for name in ("front_shell", "rear_shell"):
        s = res[name]
        export_step(s, str(OUT / f"{name}.step"))
        export_stl(s, str(OUT / f"{name}.stl"), tolerance=0.02, angular_tolerance=0.1)
        print(f"  wrote cad/out/{name}.step / .stl  (volume {s.volume / 1000:.1f} cm^3)")


def show_all(res):
    try:
        from ocp_vscode import show
    except ImportError:
        return
    show(res["rear_shell"], res["front_shell"], res["board"], res["module"], res["lens"],
         names=["rear_shell", "front_shell", "board", "ov7670 (assumed)", "lens (assumed)"],
         alphas=[1, 0.4, 1, 1, 1])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-render", action="store_true")
    ap.add_argument("--no-export", action="store_true")
    ap.add_argument("--show", action="store_true", help="send to the OCP CAD Viewer")
    a = ap.parse_args()
    print("building shells ...", flush=True)
    res = build()
    g = res["g"]
    print(f"  split Z={g.z_split}, ceiling Z={g.z_ceil_in}/{g.z_ceil_out}, floor Z={g.z_floor_in}/"
          f"{g.z_floor_out}, tower top Z={g.tz_in + g.p.ceil:.2f}, lens axis X={g.lx} Z={g.lz}")
    import check_interference
    ok = check_interference.run(res)
    if not ok:
        sys.exit("INTERFERENCE: shells collide with the board/module. Nothing exported.")
    if not a.no_render:
        import render_enclosure
        render_enclosure.run(res)
    if not a.no_export:
        export(res)
    if a.show:
        show_all(res)


if __name__ == "__main__":
    main()
