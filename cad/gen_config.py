#!/usr/bin/env python3
"""Generate cad/config.json and cad/board.step from the ecp5-cam PCB.

The PCB (pcb/ecp5-cam/ecp5-cam.kicad_pcb) is the source of truth. This script
only READS it. Run it with a Python that has KiCad's `pcbnew` module (the
system python3 on Ubuntu, or a venv made with --system-site-packages).

    python3 cad/gen_config.py            # config.json + board.step
    python3 cad/gen_config.py --no-step  # config.json only

Coordinate frame (used by config.json, board.step and build_enclosure.py):
    X = x_pcb - 140   (right, mm)
    Y = 130 - y_pcb   (toward the camera edge = "front" = lens direction)
    Z = 0 at the board's BOTTOM face, board top at Z = thickness (1.6)
This is exactly KiCad's STEP frame with --user-origin 140x130mm, so the STEP
and the JSON line up without any transform.

3D models: KiCad's STEP export needs the part models. If the package
kicad-packages3d is not installed, the models this board uses are fetched
from the official KiCad GitLab (same tag as the installed KiCad) into
cad/.kicad_models/. Three footprints reference models that do not exist
upstream (HRO TYPE-C-31-M-12, XKB TS-1187A, Abracon ASE); for those a box
proxy is written from the footprint's F.Fab outline and the datasheet height
(PROXY_HEIGHTS below). The export fails loudly if any model is still missing,
because an interference check against a board with invisible parts is worthless.
"""
import argparse
import json
import os
import re
import subprocess
import sys
import urllib.request
from pathlib import Path

pcbnew = None   # imported in main(); the STEP child process must not load it

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
PCB = REPO / "pcb/ecp5-cam/ecp5-cam.kicad_pcb"
OX, OY = 140.0, 130.0          # frame origin in KiCad page coordinates (board centre)
NM = 1e6

# Datasheet body heights for models missing upstream (mm above the board top).
PROXY_HEIGHTS = {
    "USB_C_Receptacle_HRO_TYPE-C-31-M-12": 3.26,   # HRO TYPE-C-31-M-12 drawing
    "SW_Push_1P1T_XKB_TS-1187A": 1.5,              # XKB TS-1187A, 5.1x5.1x1.5
    "Oscillator_SMD_Abracon_ASE-4Pin_3.2x2.5mm": 1.0,
}

# ---------------------------------------------------------------- OV7670 module
# NOT on the PCB, so these are ASSUMPTIONS for the common 2x9-pin OV7670
# breakout with an M12 lens. requirements.md D24 still has open items
# (header straight?, which socket row is pin 1 -> module up or down?, hole
# position). Measure the real module and edit these numbers; every shell
# feature that touches the module/lens is derived from them.
MODULE_ASSUMED = {
    "status": "ASSUMED - measure the real module (requirements.md D24)",
    "stands": "up",              # module rises above the board (D24 item 2)
    "pcb_w": 34.0,               # along X
    "pcb_h": 34.0,               # along Z
    "pcb_t": 1.6,
    "header_spacer": 2.5,        # male header plastic, sits against the socket face
    "header_row_to_edge": 1.5,   # lower pin row centre to module bottom edge
    "back_parts_h": 1.2,         # SMD parts on the module's back face
    "lens_z_from_bottom": 17.0,  # lens axis above the module's bottom edge
    "lens_x_offset": 0.0,        # lens axis vs. header centre, along X
    "holder_base": 14.5,         # square M12 holder footprint on the module
    "holder_base_h": 4.0,
    "holder_tube_od": 14.0,
    "holder_len": 11.0,          # holder front face, measured from module front face
    "lens_thread_d": 12.0,       # M12 x 0.5
    "lens_body_d": 14.0,         # knurled focus body
    "lens_exposed_thread": 2.0,  # thread visible between holder and body at focus
    "lens_body_len": 9.0,
    "focus_travel": 1.0,         # +/- axial travel needed to focus
}


def X(v): return round(v / NM - OX, 3)
def Y(v): return round(OY - v / NM, 3)


def bbox_xy(bb):
    """KiCad BOX2I -> [Xmin, Ymin, Xmax, Ymax] in the enclosure frame."""
    xs = [X(bb.GetLeft()), X(bb.GetRight())]
    ys = [Y(bb.GetTop()), Y(bb.GetBottom())]
    return [min(xs), min(ys), max(xs), max(ys)]


def layer_bbox(fp, layer):
    box = None
    for g in fp.GraphicalItems():
        if g.GetLayer() == layer:
            b = g.GetBoundingBox()
            if box is None:
                box = b
            else:
                box.Merge(b)
    return bbox_xy(box) if box is not None else None


def courtyard(fp):
    lay = pcbnew.B_CrtYd if fp.IsFlipped() else pcbnew.F_CrtYd
    return bbox_xy(fp.GetCourtyard(lay).BBox())


def pads(fp):
    out = []
    for p in fp.Pads():
        pos = p.GetPosition()
        out.append({
            "num": p.GetNumber(), "X": X(pos.x), "Y": Y(pos.y),
            "size": [round(p.GetSize().x / NM, 3), round(p.GetSize().y / NM, 3)],
            "drill": [round(p.GetDrillSize().x / NM, 3), round(p.GetDrillSize().y / NM, 3)],
            "tht": p.GetAttribute() in (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH),
        })
    return out


def pin_extent(fp, pitch=2.54):
    """Plastic outline of a pin header/socket = pin grid + half a pitch."""
    pp = [p for p in pads(fp) if p["tht"]]
    xs = [p["X"] for p in pp]; ys = [p["Y"] for p in pp]
    h = pitch / 2
    return [round(min(xs) - h, 3), round(min(ys) - h, 3),
            round(max(xs) + h, 3), round(max(ys) + h, 3)]


def board_outline(b):
    pts = []
    for d in b.GetDrawings():
        if d.GetLayer() != pcbnew.Edge_Cuts:
            continue
        if d.GetShape() == pcbnew.SHAPE_T_RECT:
            s, e = d.GetStart(), d.GetEnd()
            pts = [[X(s.x), Y(s.y)], [X(e.x), Y(s.y)], [X(e.x), Y(e.y)], [X(s.x), Y(e.y)]]
        elif d.GetShape() == pcbnew.SHAPE_T_SEGMENT:
            pts.append([X(d.GetStart().x), Y(d.GetStart().y)])
        else:
            sys.exit(f"gen_config: Edge.Cuts shape {d.ShowShape()} not handled; "
                     "extend board_outline() before trusting the enclosure")
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
    return {"polygon": pts, "bbox": [min(xs), min(ys), max(xs), max(ys)],
            "corner_radius": 0.0}


def build_config(b):
    fp = {f.GetReference(): f for f in b.GetFootprints()}
    t = round(b.GetDesignSettings().GetBoardThickness() / NM, 3)
    cfg = {
        "source": str(PCB.relative_to(REPO)),
        "frame": {"origin_kicad_mm": [OX, OY],
                  "X": "x_pcb - 140", "Y": "130 - y_pcb (front = camera edge)",
                  "Z": "0 = board bottom face"},
        "board": {**board_outline(b), "thickness": t},
    }

    # Mounting holes: every H* footprint (H1-H4 corners, H5 camera bracket).
    holes = []
    for r in sorted(k for k in fp if re.fullmatch(r"H\d+", k)):
        f = fp[r]
        big = max(f.Pads(), key=lambda p: p.GetDrillSize().x)
        pos = big.GetPosition()
        cy = courtyard(f)
        holes.append({"ref": r, "X": X(pos.x), "Y": Y(pos.y),
                      "drill": round(big.GetDrillSize().x / NM, 3),
                      "pad_d": round(big.GetSize().x / NM, 3),
                      "keepout_d": round(min(cy[2] - cy[0], cy[3] - cy[1]), 3),
                      "value": f.GetValue()})
    cfg["holes"] = holes

    # Camera socket J3: right-angle 2x9 at the front edge, opening faces +Y.
    j3 = fp["J3"]
    j3p = [p for p in pads(j3) if p["tht"]]
    fab = layer_bbox(j3, pcbnew.F_Fab)
    face_y = fab[3]                                     # opening face (front of body)
    xs = sorted({p["X"] for p in j3p})
    pitch = 2.54
    row_z = [round(t + pitch / 2, 3), round(t + 1.5 * pitch, 3)]
    m = dict(MODULE_ASSUMED)
    m_back = face_y + m["header_spacer"]
    m_front = m_back + m["pcb_t"]
    x_c = round((xs[0] + xs[-1]) / 2, 3)
    if m["stands"] == "up":
        z_bot = row_z[0] - m["header_row_to_edge"]
        z_top = z_bot + m["pcb_h"]
        lens_z = z_bot + m["lens_z_from_bottom"]
    else:
        z_top = row_z[1] + m["header_row_to_edge"]
        z_bot = z_top - m["pcb_h"]
        lens_z = z_top - m["lens_z_from_bottom"]
    holder_front = m_front + m["holder_len"]
    body_rear = holder_front + m["lens_exposed_thread"]
    cfg["camera"] = {
        "socket": {"ref": "J3", "fab_bbox": fab, "face_Y": face_y,
                   "pin_x": [xs[0], xs[-1]], "row_Z": row_z,
                   "pin1": next(p for p in j3p if p["num"] == "1")},
        "module": {**m, "x_center": x_c,
                   "pcb_back_Y": round(m_back, 3), "pcb_front_Y": round(m_front, 3),
                   "z_bottom": round(z_bot, 3), "z_top": round(z_top, 3)},
        "lens_axis": {"origin": [round(x_c + m["lens_x_offset"], 3), round(m_front, 3), round(lens_z, 3)],
                      "direction": [0, 1, 0],
                      "holder_front_Y": round(holder_front, 3),
                      "lens_body_rear_Y": round(body_rear, 3),
                      "lens_front_Y": round(body_rear + m["lens_body_len"], 3)},
    }

    # USB-C J1 (rear edge). Mouth = F.Fab edge nearest the board edge.
    j1 = fp["J1"]
    fab = layer_bbox(j1, pcbnew.F_Fab)
    shield = [p for p in pads(j1) if p["num"] == "S1"]
    cfg["usb_c"] = {"ref": "J1", "fab_bbox": fab, "mouth_Y": fab[1],
                    "center_X": round((fab[0] + fab[2]) / 2, 3),
                    "shell_w": round(fab[2] - fab[0], 3), "shell_h": 3.26,
                    "z": [t, round(t + 3.26, 3)],
                    "plug_overmold": [12.4, 6.6],   # USB-C cable overmold envelope, W x H
                    "shield_tabs": shield}

    def header(ref, label, direction="+Z"):
        f = fp[ref]
        return {"ref": ref, "label": label, "value": f.GetValue(),
                "outline": pin_extent(f), "mating": direction,
                "courtyard": courtyard(f)}
    cfg["jtag"] = header("J2", "JTAG 1x6")
    cfg["jumpers"] = [header("JP1", "TCK_GATE jumper 1x3")]
    cfg["robot_link"] = header("J6", "Robot link 2x5")

    pm = []
    for ref, lab in (("J4", "Pmod A"), ("J5", "Pmod B")):
        f = fp[ref]
        fab = layer_bbox(f, pcbnew.F_Fab)
        pp = [p for p in pads(f) if p["tht"]]
        ys = [p["Y"] for p in pp]
        pm.append({"ref": ref, "label": lab, "fab_bbox": fab, "face_X": fab[2],
                   "Y": [round(min(ys) - 1.27, 3), round(max(ys) + 1.27, 3)],
                   "Z": [t, round(t + 2 * 2.54, 3)], "mating": "+X"})
    cfg["pmods"] = pm

    btn = []
    for ref in ("SW1", "SW2"):
        f = fp[ref]
        p = f.GetPosition()
        btn.append({"ref": ref, "label": f.GetValue(), "X": X(p.x), "Y": Y(p.y),
                    "body": layer_bbox(f, pcbnew.F_Fab), "top_Z": round(t + 1.5, 3),
                    "actuator_d": 3.5, "travel": 0.25})
    cfg["buttons"] = btn

    leds = []
    for f in sorted(fp.values(), key=lambda f: f.GetReference()):
        if f.GetReference().startswith("D") and "LED" in str(f.GetFPID().GetLibItemName()):
            p = f.GetPosition()
            v = f.GetValue()
            role = "power" if "PWR" in v else "done" if "DONE" in v else "user"
            leds.append({"ref": f.GetReference(), "value": v, "role": role,
                         "X": X(p.x), "Y": Y(p.y), "top_Z": round(t + 0.8, 3)})
    cfg["leds"] = leds

    u5 = fp["U5"]
    cfg["ecp5"] = {"ref": "U5", "body": layer_bbox(u5, pcbnew.F_Fab),
                   "top_Z": round(t + 1.7, 3)}

    # Every footprint, so the interference check can name what it hit.
    cfg["parts"] = [{"ref": f.GetReference(), "value": f.GetValue(),
                     "fp": str(f.GetFPID().GetLibItemName()),
                     "side": "B" if f.IsFlipped() else "F",
                     "dnp": bool(f.IsDNP()), "courtyard": courtyard(f)}
                    for f in b.GetFootprints()]
    return cfg


# ---------------------------------------------------------------- board.step
# KiCad's pcbnew module and build123d's OCP both ship OpenCASCADE; in one
# process they corrupt the heap (malloc abort). So the parent collects the
# model list with pcbnew, and a child process (no pcbnew) fetches models,
# writes proxies with build123d and runs kicad-cli.
def model_list(b):
    need = {}
    for f in b.GetFootprints():
        if f.IsDNP():
            continue
        for mdl in f.Models():
            rel = mdl.m_Filename.replace("${KICAD9_3DMODEL_DIR}/", "")
            if rel in need:
                continue
            item = {"rel": rel, "proxy": None}
            name = Path(rel).stem
            if name in PROXY_HEIGHTS:
                lib = pcbnew.FootprintLoad(
                    f"/usr/share/kicad/footprints/{f.GetFPID().GetLibNickname()}.pretty",
                    str(f.GetFPID().GetLibItemName()))
                xs, ys = [], []
                for g in lib.GraphicalItems():
                    if g.GetLayer() == pcbnew.F_Fab:
                        bb = g.GetBoundingBox()
                        xs += [bb.GetLeft() / NM, bb.GetRight() / NM]
                        ys += [bb.GetTop() / NM, bb.GetBottom() / NM]
                # model frame: x = footprint x, y = -footprint y, z up from the board top
                item["proxy"] = {"cx": (min(xs) + max(xs)) / 2, "cy": -(min(ys) + max(ys)) / 2,
                                 "w": max(xs) - min(xs), "l": max(ys) - min(ys),
                                 "h": PROXY_HEIGHTS[name]}
            need[rel] = item
    return sorted(need.values(), key=lambda i: i["rel"])


def model_dir():
    for d in (os.environ.get("KICAD9_3DMODEL_DIR"), "/usr/share/kicad/3dmodels"):
        if d and Path(d).is_dir():
            return Path(d), False
    return HERE / ".kicad_models", True


def child_export_step(models_json, tag, out):
    """Runs in a separate process without pcbnew."""
    mdir, fetch = model_dir()
    print(f"3D models: {mdir}{' (fetch/proxy if missing)' if fetch else ''}")
    missing = []
    for it in json.loads(Path(models_json).read_text()):
        dst = mdir / it["rel"]
        if dst.exists():
            continue
        if fetch:
            dst.parent.mkdir(parents=True, exist_ok=True)
            url = f"https://gitlab.com/kicad/libraries/kicad-packages3D/-/raw/{tag}/{it['rel']}"
            try:
                urllib.request.urlretrieve(url, dst)
                print(f"  fetched {it['rel']}")
                continue
            except Exception:
                if dst.exists():
                    dst.unlink()
            if it["proxy"]:
                from build123d import Align, Box, Pos, export_step
                p = it["proxy"]
                export_step(Pos(p["cx"], p["cy"], 0) * Box(
                    p["w"], p["l"], p["h"], align=(Align.CENTER, Align.CENTER, Align.MIN)), str(dst))
                print(f"  PROXY   {it['rel']} (F.Fab box {p['w']:.2f}x{p['l']:.2f}, "
                      f"h={p['h']} mm; model absent upstream)")
                continue
        missing.append(it["rel"])
    if missing:
        sys.exit("gen_config: 3D models missing, board.step would be incomplete:\n  "
                 + "\n  ".join(missing))
    cmd = ["kicad-cli", "pcb", "export", "step", "-f", "--no-dnp", "--subst-models",
           "--user-origin", f"{OX}x{OY}mm", "-D", f"KICAD9_3DMODEL_DIR={mdir}",
           "-o", str(out), str(PCB)]
    r = subprocess.run(cmd, capture_output=True, text=True)
    log = r.stdout + r.stderr
    bad = [l for l in log.splitlines() if re.search(r"(could not|cannot|not found|failed)", l, re.I)]
    if r.returncode or bad:
        sys.exit("gen_config: STEP export problem:\n" + "\n".join(bad or log.splitlines()[-20:]))
    print(f"wrote {Path(out).relative_to(REPO)}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-step", action="store_true")
    ap.add_argument("--child-step", nargs=3, metavar=("MODELS_JSON", "TAG", "OUT"),
                    help=argparse.SUPPRESS)
    a = ap.parse_args()
    if a.child_step:
        child_export_step(*a.child_step)
        return
    global pcbnew
    import pcbnew as _pcbnew
    pcbnew = _pcbnew
    b = pcbnew.LoadBoard(str(PCB))
    cfg = build_config(b)
    (HERE / "config.json").write_text(json.dumps(cfg, indent=1))
    print(f"wrote cad/config.json: board {cfg['board']['bbox']}, "
          f"{len(cfg['holes'])} holes, {len(cfg['leds'])} LEDs, "
          f"lens axis {cfg['camera']['lens_axis']['origin']}", flush=True)
    if a.no_step:
        return
    mj = HERE / ".kicad_models.json"
    mj.write_text(json.dumps(model_list(b), indent=1))
    tag = pcbnew.GetMajorMinorPatchVersion()
    r = subprocess.run([sys.executable, __file__, "--child-step", str(mj), tag,
                        str(HERE / "board.step")])
    mj.unlink()
    sys.exit(r.returncode)


if __name__ == "__main__":
    main()
