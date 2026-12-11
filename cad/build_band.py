"""Denyut health band - parametric pod, internals and band cradle (OpenCascade via OCP).

Same method as juw12/pocket-pet clink/cad/build_pet.py (9 Dec 2026).

Run:  python build_band.py            -> STEP + STL + check report + Form 3+ print plan in ./out
The three printed parts (bottom shell, top shell, cradle) follow Formlabs' Form 3 design rules.
Axes: X = pod length, Y = pod width, Z = up, away from the skin.
      Z = 0 is the outer face of the sensor window (the surface that touches the skin).
All dimensions in millimetres. Edit PARAMS, re-run, read out/check_report.json.
"""
import json
import math
import sys
from pathlib import Path

from OCP.BRepAlgoAPI import BRepAlgoAPI_Common, BRepAlgoAPI_Cut, BRepAlgoAPI_Fuse
from OCP.BRepAdaptor import BRepAdaptor_Curve
from OCP.BRepBndLib import BRepBndLib
from OCP.BRepBuilderAPI import (
    BRepBuilderAPI_MakeEdge,
    BRepBuilderAPI_MakeFace,
    BRepBuilderAPI_MakePolygon,
    BRepBuilderAPI_MakeWire,
    BRepBuilderAPI_Transform,
)
from OCP.BRepCheck import BRepCheck_Analyzer
from OCP.BRepExtrema import BRepExtrema_DistShapeShape
from OCP.BRepFilletAPI import BRepFilletAPI_MakeFillet
from OCP.BRepGProp import BRepGProp
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.BRepPrimAPI import (
    BRepPrimAPI_MakeBox,
    BRepPrimAPI_MakeCone,
    BRepPrimAPI_MakeCylinder,
    BRepPrimAPI_MakePrism,
)
from OCP.Bnd import Bnd_Box
from OCP.GC import GC_MakeArcOfCircle
from OCP.GProp import GProp_GProps
from OCP.ShapeUpgrade import ShapeUpgrade_UnifySameDomain
from OCP.StlAPI import StlAPI_Writer
from OCP.TopAbs import TopAbs_EDGE, TopAbs_FACE, TopAbs_SHELL, TopAbs_SOLID
from OCP.TopExp import TopExp_Explorer
from OCP.TopoDS import TopoDS
from OCP.gp import gp_Ax1, gp_Ax2, gp_Dir, gp_Pnt, gp_Trsf, gp_Vec

# --------------------------------------------------------------------------------------
# Parameters (single source of truth)
# --------------------------------------------------------------------------------------
PARAMS = {
    # pod envelope (requirement: 34 x 23 x 8.9, WHOOP 5.0 is 34.7 x 24 x 10.6)
    "pod_l": 34.0,
    "pod_w": 23.0,
    "pod_h": 8.9,              # skin face of the window to the top of the pod
    "pod_r": 7.0,              # outline corner radius
    "wall": 1.2,               # side wall
    "top_t": 1.0,              # top shell plate
    "floor_t": 0.9,            # bottom shell floor
    "top_fillet": 1.5,         # outer top edge
    # sensor boss and window (the part that presses into the skin)
    "boss_h": 0.5,
    "boss_d": 16.0,
    "boss_chamfer": 0.2,
    "window_d": 13.0,
    "window_t": 0.6,
    "window_fit": 0.10,        # radial glue gap
    "optic_gap": 0.2,          # window inner face to the optical parts
    "aperture_clear": 0.2,     # floor opening around each optical part, per side
    # optical parts on the board underside (ams OSRAM, datasheet / product page sizes)
    "led_l": 1.85, "led_w": 1.65, "optic_t": 0.6,      # SFH 7016
    "pd_l": 2.0, "pd_w": 1.8,                           # SFH 2704
    "pd_offset_x": 4.2,        # LED centre to photodiode centre, along X
    "pd_offset_y": 4.0,        # LED centre to photodiode centre, along Y
    # skin temperature pin and charge contacts (through the floor)
    "pin_d": 2.0,
    "pin_fit": 0.05,           # radial gap of the pin holes
    "temp_pin_x": -10.5,
    "temp_pin_proud": 0.4,     # below the pod bottom, towards the skin
    "tmp_l": 0.76, "tmp_t": 0.15,                       # TI TMP114
    "charge_pin_x": 10.5,
    "charge_pin_y": 3.0,       # +/-
    # board
    "board_t": 0.6,
    "board_clear": 0.4,        # board edge to cavity wall
    "top_parts_h": 1.0,        # tallest part allowed under the cell
    # cell: 150 mAh at 400 Wh/L (assumed density), 3.8 V
    "cell_l": 20.0,
    "cell_w": 16.0,
    "cell_t": 4.45,
    "cell_x0": -14.0,          # cell edge nearest the -X wall
    "cell_swell_gap": 0.3,     # required free height above the cell
    # haptic actuator: 8 mm coin type, thickness ASSUMED (part not chosen)
    "lra_d": 8.0,
    "lra_t": 2.5,
    "lra_x": 10.9,
    "lra_y": 5.0,
    # 5 status LEDs seen through thinned top shell
    "status_n": 5,
    "status_x": 8.0,
    "status_y0": -8.0,
    "status_pitch": 1.6,
    "pipe_d": 1.0,
    "pipe_pocket_d": 1.2,
    "top_skin": 0.35,          # top shell left over each light pipe
    # shell joint (step lap, glued or welded), low on the pod so the cradle hides it
    "joint_z": 2.4,            # joint shoulder height above the skin face
    "tongue_h": 1.0,
    "joint_fit": 0.10,
    # cradle interface. The pod goes into the cradle from the skin side; band tension then presses the
    # cradle's flange onto the pod's shoulder, so the sensor is pushed into the skin by a solid stop.
    "shoulder_z": 3.8,         # the pod is narrower above this height
    "shoulder_depth": 0.4,
    "rebate_w": 0.6,           # notch round the pod bottom edge; the snap beads sit in it
    "rebate_h": 0.65,
    # cradle (frame on the band)
    "cradle_clear": 0.15,      # pod to cradle, per side
    "cradle_lift": 0.10,       # cradle underside above the pod underside
    "cradle_wall": 1.5,
    "cradle_top": 5.0,
    "cradle_r": 6.0,
    "finger_half_w": 5.0,      # one spring finger on each long side holds the pod when the band is off
    "finger_t": 0.5,
    "finger_top_z": 3.4,
    "slit_w": 0.6,
    "bead_proud": 0.30,
    "bead_h": 0.40,
    "bead_half_len": 4.0,
    "band_w": 20.0,            # woven band
    "band_t": 1.2,
    "slot_w": 1.8,
    "slot_l": 20.5,
    "slot_bar": 2.0,           # material outside each slot
    # mass model (densities g/cm3; starred values are ASSUMED)
    "rho_shell": 1.20,         # polycarbonate
    "rho_cradle": 1.14,        # nylon
    "rho_glass": 2.5,
    "rho_board": 1.85,
    "rho_parts": 2.0,          # * lumped chips
    "rho_pin": 7.9,
    "cell_wh_per_l": 400.0,    # *
    "cell_wh_per_kg": 190.0,   # *
    "lra_mass_g": 1.0,         # *
    "band_mass_g": 6.0,        # * woven wrist band
    # Formlabs Form 3+ (design rules from Formlabs' Form 3 design guide; resin values from its data sheets)
    "resin": "Grey V4",
    "resin_modulus_mpa": 2800.0,
    "resin_elongation_pct": 6.0,
    "layer_mm": 0.05,
    "form3_min_wall": 0.2,     # supported or unsupported wall
    "form3_min_hole": 0.5,
    "form3_build_mm": (145.0, 145.0, 185.0),
    "own_min_wall": 0.3,       # own margin above the Formlabs minimum
    "own_min_fit": 0.10,       # per side, between parts that are printed separately and then assembled
    "print_tilt_deg": 35.0,    # inside faces the build platform, tilted (same set-up as the pocket pet job)
    # requirements checked below
    "need_mah": 123.0,         # 14 days at 312 uA average, 85 % usable (docs/electronics-selection.md)
    "target_l": 34.0, "target_w": 23.0, "target_h": 8.9,
    "target_mass_g": 20.0,
}


def derived(p):
    d = dict(p)
    d["body_z0"] = p["boss_h"]                                   # pod bottom face
    d["floor_z1"] = p["boss_h"] + p["floor_t"]                   # floor top = board seat
    d["board_z0"] = d["floor_z1"]
    d["board_z1"] = d["board_z0"] + p["board_t"]
    d["optic_z1"] = d["board_z0"]
    d["optic_z0"] = d["optic_z1"] - p["optic_t"]
    d["cell_z0"] = d["board_z1"] + p["top_parts_h"]
    d["cell_z1"] = d["cell_z0"] + p["cell_t"]
    d["ceiling_z"] = p["pod_h"] - p["top_t"]                     # underside of the top shell
    d["cavity_l"] = p["pod_l"] - 2 * p["wall"]
    d["cavity_w"] = p["pod_w"] - 2 * p["wall"]
    d["cavity_r"] = p["pod_r"] - p["wall"]
    d["board_l"] = d["cavity_l"] - 2 * p["board_clear"]
    d["board_w"] = d["cavity_w"] - 2 * p["board_clear"]
    d["board_r"] = d["cavity_r"] - p["board_clear"]
    d["cradle_z0"] = p["boss_h"] + p["cradle_lift"]
    d["upper_wall"] = p["wall"] - p["shoulder_depth"]
    d["cell_x1"] = p["cell_x0"] + p["cell_l"]
    d["pocket_l"] = p["pod_l"] + 2 * p["cradle_clear"]
    d["pocket_w"] = p["pod_w"] + 2 * p["cradle_clear"]
    d["pocket_r"] = p["pod_r"] + p["cradle_clear"]
    d["slot_x0"] = d["pocket_l"] / 2 + p["cradle_wall"]
    d["slot_x1"] = d["slot_x0"] + p["slot_w"]
    d["cradle_l"] = 2 * (d["slot_x1"] + p["slot_bar"])
    d["cradle_w"] = d["pocket_w"] + 2 * p["cradle_wall"]
    d["cell_mah"] = p["cell_l"] * p["cell_w"] * p["cell_t"] / 1e6 * p["cell_wh_per_l"] / 3.8 * 1000
    return d


# --------------------------------------------------------------------------------------
# Small OCP helpers
# --------------------------------------------------------------------------------------
BIG = 200.0


def box(x0, x1, y0, y1, z0, z1):
    return BRepPrimAPI_MakeBox(gp_Pnt(x0, y0, z0), gp_Pnt(x1, y1, z1)).Shape()


def centred_box(cx, cy, length, width, z0, z1):
    return box(cx - length / 2, cx + length / 2, cy - width / 2, cy + width / 2, z0, z1)


def cyl_z(cx, cy, z0, z1, dia):
    axis = gp_Ax2(gp_Pnt(cx, cy, z0), gp_Dir(0, 0, 1))
    return BRepPrimAPI_MakeCylinder(axis, dia / 2, z1 - z0).Shape()


def cone_z(cx, cy, z0, z1, dia0, dia1):
    axis = gp_Ax2(gp_Pnt(cx, cy, z0), gp_Dir(0, 0, 1))
    return BRepPrimAPI_MakeCone(axis, dia0 / 2, dia1 / 2, z1 - z0).Shape()


def fuse(a, b):
    return BRepAlgoAPI_Fuse(a, b).Shape()


def cut(a, b):
    return BRepAlgoAPI_Cut(a, b).Shape()


def common(a, b):
    return BRepAlgoAPI_Common(a, b).Shape()


def unify(shape):
    tool = ShapeUpgrade_UnifySameDomain(shape, True, True, True)
    tool.Build()
    return tool.Shape()


def volume(shape):
    props = GProp_GProps()
    BRepGProp.VolumeProperties_s(shape, props)
    return props.Mass()


def common_volume(a, b):
    return volume(common(a, b))


def min_distance(a, b):
    return BRepExtrema_DistShapeShape(a, b).Value()


def bbox(shape):
    bounds = Bnd_Box()
    BRepBndLib.AddOptimal_s(shape, bounds, False, False)
    low, high = bounds.CornerMin(), bounds.CornerMax()
    return low.X(), low.Y(), low.Z(), high.X(), high.Y(), high.Z()


def bboxes_apart(a, b, margin=1e-6):
    for axis in range(3):
        if a[axis + 3] < b[axis] - margin or b[axis + 3] < a[axis] - margin:
            return True
    return False


def solid_count(shape):
    explorer = TopExp_Explorer(shape, TopAbs_SOLID)
    count = 0
    while explorer.More():
        count += 1
        explorer.Next()
    return count


def shell_count(shape):
    """More than one shell in a solid means a sealed void inside it."""
    explorer = TopExp_Explorer(shape, TopAbs_SHELL)
    count = 0
    while explorer.More():
        count += 1
        explorer.Next()
    return count


def prism_x(points_yz, x0, x1):
    """A polygon drawn in the YZ plane, pulled along X."""
    polygon = BRepBuilderAPI_MakePolygon()
    for y, z in points_yz:
        polygon.Add(gp_Pnt(x0, y, z))
    polygon.Close()
    face = BRepBuilderAPI_MakeFace(polygon.Wire()).Face()
    return BRepPrimAPI_MakePrism(face, gp_Vec(x1 - x0, 0, 0)).Shape()


def is_valid_solid(shape):
    """Valid geometry, positive volume and exactly one connected body."""
    return BRepCheck_Analyzer(shape).IsValid() and volume(shape) > 0 and solid_count(shape) == 1


def rounded_rect_prism(length, width, radius, z0, z1, cx=0.0, cy=0.0):
    x0, x1 = cx - length / 2, cx + length / 2
    y0, y1 = cy - width / 2, cy + width / 2
    r = radius
    k = r * (1 - math.sqrt(0.5))

    def pt(x, y):
        return gp_Pnt(x, y, z0)

    def line(a, b):
        return BRepBuilderAPI_MakeEdge(pt(*a), pt(*b)).Edge()

    def arc(a, mid, b):
        return BRepBuilderAPI_MakeEdge(GC_MakeArcOfCircle(pt(*a), pt(*mid), pt(*b)).Value()).Edge()

    wire = BRepBuilderAPI_MakeWire()
    wire.Add(line((x0 + r, y0), (x1 - r, y0)))
    wire.Add(arc((x1 - r, y0), (x1 - k, y0 + k), (x1, y0 + r)))
    wire.Add(line((x1, y0 + r), (x1, y1 - r)))
    wire.Add(arc((x1, y1 - r), (x1 - k, y1 - k), (x1 - r, y1)))
    wire.Add(line((x1 - r, y1), (x0 + r, y1)))
    wire.Add(arc((x0 + r, y1), (x0 + k, y1 - k), (x0, y1 - r)))
    wire.Add(line((x0, y1 - r), (x0, y0 + r)))
    wire.Add(arc((x0, y0 + r), (x0 + k, y0 + k), (x0 + r, y0)))
    face = BRepBuilderAPI_MakeFace(wire.Wire()).Face()
    return BRepPrimAPI_MakePrism(face, gp_Vec(0, 0, z1 - z0)).Shape()


def pod_outline_prism(d, inset, z0, z1):
    """The pod outline moved inwards by `inset` (negative = outwards), as a prism."""
    return rounded_rect_prism(d["pod_l"] - 2 * inset, d["pod_w"] - 2 * inset, d["pod_r"] - inset, z0, z1)


def edges_of(shape):
    explorer = TopExp_Explorer(shape, TopAbs_EDGE)
    seen = []
    while explorer.More():
        edge = TopoDS.Edge(explorer.Current())
        if not any(edge.IsSame(other) for other in seen):
            seen.append(edge)
        explorer.Next()
    return seen


def faces_of(shape):
    explorer = TopExp_Explorer(shape, TopAbs_FACE)
    result = []
    while explorer.More():
        result.append(TopoDS.Face(explorer.Current()))
        explorer.Next()
    return result


def fillet_plane_edges(shape, z_plane, radius):
    """Round every edge lying in the plane Z = z_plane."""
    maker = BRepFilletAPI_MakeFillet(shape)
    count = 0
    for edge in edges_of(shape):
        curve = BRepAdaptor_Curve(edge)
        first, last = curve.FirstParameter(), curve.LastParameter()
        points = [curve.Value(first), curve.Value(last), curve.Value((first + last) / 2)]
        if all(abs(point.Z() - z_plane) < 1e-6 for point in points):
            maker.Add(radius, edge)
            count += 1
    maker.Build()
    if not maker.IsDone() or count == 0:
        raise RuntimeError("fillet failed")
    return maker.Shape()


# --------------------------------------------------------------------------------------
# Layout: where every purchased part sits
# --------------------------------------------------------------------------------------
def optical_positions(d):
    return {
        "led_sfh7016": (0.0, 0.0, d["led_l"], d["led_w"]),
        "photodiode_xp": (d["pd_offset_x"], 0.0, d["pd_l"], d["pd_w"]),
        "photodiode_xn": (-d["pd_offset_x"], 0.0, d["pd_l"], d["pd_w"]),
        "photodiode_yp": (0.0, d["pd_offset_y"], d["pd_l"], d["pd_w"]),
        "photodiode_yn": (0.0, -d["pd_offset_y"], d["pd_l"], d["pd_w"]),
    }


def status_positions(d):
    return [(d["status_x"], d["status_y0"] + index * d["status_pitch"]) for index in range(d["status_n"])]


def build_layout(d):
    """name -> (kind, shape arguments). Box sizes are X length, Y width."""
    top = d["board_z1"]
    parts = {}
    parts["window_glass"] = ("cyl", (0.0, 0.0, 0.0, d["window_t"], d["window_d"]))
    for name, (cx, cy, length, width) in optical_positions(d).items():
        parts[name] = ("box", (cx, cy, length, width, d["optic_z0"], d["optic_z1"]))
    parts["board"] = ("board", None)
    parts["temp_tmp114"] = ("box", (d["temp_pin_x"], 0.0, d["tmp_l"], d["tmp_l"], d["board_z0"] - d["tmp_t"], d["board_z0"]))
    parts["temp_pin"] = ("cyl", (d["temp_pin_x"], 0.0, d["body_z0"] - d["temp_pin_proud"], d["board_z0"] - d["tmp_t"] - 0.05, d["pin_d"]))
    for sign, label in ((1, "p"), (-1, "n")):
        parts[f"charge_pin_{label}"] = ("cyl", (d["charge_pin_x"], sign * d["charge_pin_y"], d["body_z0"], d["board_z0"], d["pin_d"]))
    # top side of the board, under the cell (height limit top_parts_h)
    parts["afe_max86176"] = ("box", (0.0, 0.0, 2.73, 2.71, top, top + 0.5))
    parts["pmic_npm1300"] = ("box", (-9.0, 4.5, 3.1, 2.4, top, top + 0.5))
    parts["imu_bmi270"] = ("box", (3.5, 5.0, 2.5, 3.0, top, top + 0.83))
    parts["flash_1gbit"] = ("box", (-3.0, -5.0, 4.0, 3.0, top, top + 0.6))          # size ASSUMED
    parts["inductor_1"] = ("box", (-9.0, 0.0, 2.0, 1.6, top, top + 1.0))             # size ASSUMED
    parts["inductor_2"] = ("box", (-9.0, -4.0, 2.0, 1.6, top, top + 1.0))
    parts["inductor_3"] = ("box", (-5.0, 4.5, 2.0, 1.6, top, top + 1.0))
    # top side of the board, in the strip beside the cell
    parts["soc_nrf54l15"] = ("box", (11.0, -4.9, 2.45, 2.25, top, top + 0.5))
    parts["antenna_chip"] = ("box", (13.8, -4.9, 1.6, 3.2, top, top + 1.0))          # size ASSUMED
    parts["haptic_lra"] = ("cyl", (d["lra_x"], d["lra_y"], top, top + d["lra_t"], d["lra_d"]))
    for index, (cx, cy) in enumerate(status_positions(d), start=1):
        parts[f"status_led_{index}"] = ("box", (cx, cy, 1.0, 0.5, top, top + 0.4))
        pipe_top = d["pod_h"] - d["top_skin"] - 0.05
        parts[f"light_pipe_{index}"] = ("cyl", (cx, cy, top + 0.5, pipe_top, d["pipe_d"]))
    parts["cell_150mah"] = ("box", (
        (d["cell_x0"] + d["cell_x1"]) / 2, 0.0, d["cell_l"], d["cell_w"], d["cell_z0"], d["cell_z1"],
    ))
    return parts


def component_solid(d, spec):
    kind, args = spec
    if kind == "box":
        return centred_box(*args)
    if kind == "cyl":
        return cyl_z(*args)
    if kind == "board":
        return rounded_rect_prism(d["board_l"], d["board_w"], d["board_r"], d["board_z0"], d["board_z1"])
    raise ValueError(kind)


# --------------------------------------------------------------------------------------
# Shells and cradle
# --------------------------------------------------------------------------------------
def pod_body(d):
    """The pod's outside skin without openings: wide below the shoulder, narrower above, rebate at the bottom."""
    z0, z1 = d["body_z0"], d["pod_h"]
    lower = pod_outline_prism(d, 0.0, z0, d["shoulder_z"])
    upper = fillet_plane_edges(pod_outline_prism(d, d["shoulder_depth"], d["shoulder_z"], z1), z1, d["top_fillet"])
    body = fuse(lower, upper)
    rebate_ring = cut(pod_outline_prism(d, -1.0, z0, z0 + d["rebate_h"]), pod_outline_prism(d, d["rebate_w"], z0, z0 + d["rebate_h"]))
    return unify(cut(body, rebate_ring))


def build_pod_shell(d):
    """One closed shell (bottom + top still joined) with every cut-out."""
    z0 = d["body_z0"]
    body = pod_body(d)

    # sensor boss
    boss = fuse(
        cone_z(0, 0, 0.0, d["boss_chamfer"], d["boss_d"] - 2 * d["boss_chamfer"], d["boss_d"]),
        cyl_z(0, 0, d["boss_chamfer"], z0 + 0.01, d["boss_d"]),
    )
    body = fuse(body, boss)

    # cavity
    cavity = rounded_rect_prism(d["cavity_l"], d["cavity_w"], d["cavity_r"], d["floor_z1"], d["ceiling_z"])
    shell = cut(body, cavity)

    # window pocket and one floor opening per optical part (the floor between them is the light barrier)
    shell = cut(shell, cyl_z(0, 0, -0.01, d["window_t"], d["window_d"] + 2 * d["window_fit"]))
    for cx, cy, length, width in optical_positions(d).values():
        clear = 2 * d["aperture_clear"]
        shell = cut(shell, centred_box(cx, cy, length + clear, width + clear, d["window_t"] - 0.01, d["floor_z1"] + 0.01))

    # pin holes through the floor
    hole_d = d["pin_d"] + 2 * d["pin_fit"]
    shell = cut(shell, cyl_z(d["temp_pin_x"], 0.0, z0 - 0.01, d["floor_z1"] + 0.01, hole_d))
    for sign in (1, -1):
        shell = cut(shell, cyl_z(d["charge_pin_x"], sign * d["charge_pin_y"], z0 - 0.01, d["floor_z1"] + 0.01, hole_d))

    # blind pockets that thin the top shell over each status LED
    for cx, cy in status_positions(d):
        shell = cut(shell, cyl_z(cx, cy, d["ceiling_z"] - 0.01, d["pod_h"] - d["top_skin"], d["pipe_pocket_d"]))
    return unify(shell), cavity


def split_pod_shell(d, shell):
    """Step-lap joint: the bottom shell keeps the inner half of the wall as a tongue."""
    joint_z = d["joint_z"]
    tongue_top = joint_z + d["tongue_h"]
    assert tongue_top < d["shoulder_z"], "the joint must stay below the shoulder"
    half_wall = d["wall"] / 2
    slab_above = box(-BIG, BIG, -BIG, BIG, tongue_top, BIG)
    slab_joint = box(-BIG, BIG, -BIG, BIG, joint_z, tongue_top)
    top_keep = fuse(slab_above, cut(slab_joint, pod_outline_prism(d, half_wall, joint_z, tongue_top)))
    top = common(shell, top_keep)

    fit = d["joint_fit"]
    bottom_remove = fuse(
        box(-BIG, BIG, -BIG, BIG, tongue_top - fit, BIG),
        cut(slab_joint, pod_outline_prism(d, half_wall + fit, joint_z, tongue_top)),
    )
    bottom = cut(shell, bottom_remove)
    return unify(bottom), unify(top)


def build_cradle(d):
    z0, z1 = d["cradle_z0"], d["cradle_top"]
    clear = d["cradle_clear"]
    frame = rounded_rect_prism(d["cradle_l"], d["cradle_w"], d["cradle_r"], z0, z1)
    # pocket for the wide lower pod, then the narrower opening of the flange that bears on the pod's shoulder
    frame = cut(frame, pod_outline_prism(d, -clear, z0 - 1, d["shoulder_z"]))
    frame = cut(frame, pod_outline_prism(d, d["shoulder_depth"] - clear, d["shoulder_z"] - 0.01, z1 + 1))
    # band slots
    for sign in (1, -1):
        slot_x0, slot_x1 = sorted((sign * d["slot_x0"], sign * d["slot_x1"]))
        frame = cut(frame, box(slot_x0, slot_x1, -d["slot_l"] / 2, d["slot_l"] / 2, z0 - 1, z1 + 1))
    # one spring finger on each long side: thinned from outside, freed by two slits, bead at its foot
    half, slit = d["finger_half_w"], d["slit_w"]
    for sign in (1, -1):
        inner_y = sign * d["pocket_w"] / 2
        outer_y = sign * (d["cradle_w"] / 2 + 1)
        relief_y = sorted((inner_y + sign * d["finger_t"], outer_y))
        frame = cut(frame, box(-half - slit, half + slit, relief_y[0], relief_y[1], z0 - 1, d["finger_top_z"]))
        through_y = sorted((inner_y - sign * 0.5, outer_y))
        for side in (1, -1):
            slit_x = sorted((side * half, side * (half + slit)))
            frame = cut(frame, box(slit_x[0], slit_x[1], through_y[0], through_y[1], z0 - 1, d["finger_top_z"]))
        # bead: ramp on the skin side for pushing the pod in, square face on top to hold it
        bead_top = z0 + d["bead_h"]
        root_y = inner_y + sign * 0.2
        profile = [(inner_y, z0), (inner_y - sign * d["bead_proud"], bead_top), (root_y, bead_top), (root_y, z0)]
        frame = fuse(frame, prism_x(profile, -d["bead_half_len"], d["bead_half_len"]))
    return unify(frame)


# --------------------------------------------------------------------------------------
# Checks
# --------------------------------------------------------------------------------------
def snap_numbers(d):
    """Spring finger as a cantilever with the bead at its free end."""
    deflection = d["bead_proud"] - d["cradle_clear"]
    length = d["finger_top_z"] - (d["cradle_z0"] + d["bead_h"])
    thickness = d["finger_t"]
    width = 2 * d["finger_half_w"]
    strain_pct = 1.5 * deflection * thickness / length ** 2 * 100
    inertia = width * thickness ** 3 / 12
    force_n = 3 * d["resin_modulus_mpa"] * inertia * deflection / length ** 3
    return {"deflection_mm": deflection, "length_mm": length, "strain_pct": strain_pct, "force_per_finger_n": force_n}


def run_checks(d, bottom, top, cradle, cavity, parts):
    checks = []

    def add(name, ok, detail):
        checks.append({"name": name, "ok": bool(ok), "detail": detail})

    add("bottom shell is a valid solid", is_valid_solid(bottom), "BRepCheck, one body")
    add("top shell is a valid solid", is_valid_solid(top), "BRepCheck, one body")
    add("cradle is a valid solid", is_valid_solid(cradle), "BRepCheck, one body")

    # 1. envelope
    pod = fuse(bottom, top)
    x0, y0, z0, x1, y1, z1 = bbox(pod)
    size = (x1 - x0, y1 - y0, z1 - z0)
    target = (d["target_l"], d["target_w"], d["target_h"])
    add(
        "pod envelope within target",
        all(got <= want + 0.01 for got, want in zip(size, target)),
        f"{size[0]:.2f} x {size[1]:.2f} x {size[2]:.2f} mm, target {target[0]} x {target[1]} x {target[2]}",
    )

    # 2. interference between every pair of solids
    solids = {"bottom_shell": bottom, "top_shell": top, "cradle": cradle, **parts}
    boxes = {name: bbox(shape) for name, shape in solids.items()}
    names = list(solids)
    worst_overlap, worst_pair, pairs_tested = 0.0, "", 0
    for index, first in enumerate(names):
        for second in names[index + 1:]:
            if bboxes_apart(boxes[first], boxes[second]):
                continue
            pairs_tested += 1
            overlap = common_volume(solids[first], solids[second])
            if overlap > worst_overlap:
                worst_overlap, worst_pair = overlap, f"{first} / {second}"
    detail = f"largest overlap {worst_overlap:.4f} mm3"
    if worst_pair:
        detail += f" ({worst_pair})"
    add("no interference between any two solids", worst_overlap < 1e-4, f"{detail}, {pairs_tested} touching-box pairs cut")

    # 3. listed clearances. Side wall and ceiling are measured apart from the floor the board rests on.
    side_wall = common(pod, box(-BIG, BIG, -BIG, BIG, d["floor_z1"] + 0.01, d["ceiling_z"] - 0.01))
    ceiling = common(top, box(-BIG, BIG, -BIG, BIG, d["ceiling_z"] - 0.001, BIG))
    measured = {**solids, "side_wall": side_wall, "ceiling": ceiling}

    def gap(first, second):
        return round(min_distance(measured[first], measured[second]), 3)

    required = [
        ("cell to side wall", "cell_150mah", "side_wall", 0.4),
        ("cell to ceiling (swelling)", "cell_150mah", "ceiling", d["cell_swell_gap"]),
        ("cell to haptic actuator", "cell_150mah", "haptic_lra", 0.5),
        ("cell to nearest light pipe", "cell_150mah", "light_pipe_1", 0.5),
        ("haptic actuator to side wall", "haptic_lra", "side_wall", 0.5),
        ("haptic actuator to ceiling", "haptic_lra", "ceiling", 0.3),
        ("board edge to side wall", "board", "side_wall", 0.3),
        ("antenna to haptic actuator", "antenna_chip", "haptic_lra", 1.0),
        ("antenna to system-on-chip", "antenna_chip", "soc_nrf54l15", 0.5),
        ("system-on-chip to nearest light pipe", "soc_nrf54l15", "light_pipe_3", 0.5),
        ("window to optical parts", "window_glass", "led_sfh7016", d["optic_gap"] - 1e-6),
        ("charge pin to window", "charge_pin_p", "window_glass", 2.0),
    ]
    clearances, failed = {}, []
    for label, first, second, minimum in required:
        value = gap(first, second)
        clearances[label] = value
        if value < minimum - 1e-6:
            failed.append(f"{label} {value} < {minimum}")
    add("all listed clearances meet their minimum", not failed, "ok" if not failed else "; ".join(failed))

    # 4. tall parts under the cell
    under_cell = ["afe_max86176", "pmic_npm1300", "imu_bmi270", "flash_1gbit", "inductor_1", "inductor_2", "inductor_3"]
    tallest = max(boxes[name][5] for name in under_cell) - d["board_z1"]
    add("parts under the cell fit the height allowed", tallest <= d["top_parts_h"] + 1e-6, f"tallest {tallest:.2f} of {d['top_parts_h']:.2f} mm")

    # 5. optics
    half_clear = d["aperture_clear"]
    corner_radii = []
    for cx, cy, length, width in optical_positions(d).values():
        corner_radii.append(math.hypot(abs(cx) + length / 2 + half_clear, abs(cy) + width / 2 + half_clear))
    ledge = d["window_d"] / 2 - max(corner_radii)
    add("window overlaps the floor past every opening >= 0.8", ledge >= 0.8, f"smallest overlap {ledge:.2f} mm")
    rib_x = d["pd_offset_x"] - d["pd_l"] / 2 - d["led_l"] / 2 - 2 * half_clear
    rib_y = d["pd_offset_y"] - d["pd_w"] / 2 - d["led_w"] / 2 - 2 * half_clear
    add("light barrier between LED and photodiodes >= 1.0", min(rib_x, rib_y) >= 1.0, f"X {rib_x:.2f}, Y {rib_y:.2f} mm")
    boss_wall = (d["boss_d"] - 2 * d["boss_chamfer"] - d["window_d"] - 2 * d["window_fit"]) / 2
    add("boss wall round the window >= 1.0", boss_wall >= 1.0, f"{boss_wall:.2f} mm at the skin face")

    # 6. thinnest shell wall: cavity to every outside face of the pod
    thinnest = min(min_distance(cavity, face) for face in faces_of(pod_body(d)))
    add("thinnest wall between cavity and outside >= 0.6", thinnest >= 0.6 - 1e-6, f"{thinnest:.2f} mm")

    # 7. height stack
    stack = d["cell_z1"] + d["cell_swell_gap"] + d["top_t"]
    add("height stack fits the pod", stack <= d["pod_h"] + 1e-6, f"stack {stack:.2f} of {d['pod_h']:.2f} mm, spare {d['pod_h'] - stack:.2f}")

    # 8. cell capacity
    add("cell capacity covers 14 days", d["cell_mah"] >= d["need_mah"], f"{d['cell_mah']:.0f} mAh at {d['cell_wh_per_l']:.0f} Wh/L (assumed), need {d['need_mah']:.0f}")

    # 9. cradle: load path, snap, band
    bearing = d["shoulder_depth"] - d["cradle_clear"]
    add("cradle flange overlaps the pod shoulder >= 0.2 all round", bearing >= 0.2 - 1e-6, f"{bearing:.2f} mm (band tension presses the pod into the skin through this face)")
    snap = snap_numbers(d)
    add("snap bead interference 0.10 to 0.20 per side", 0.10 - 1e-6 <= snap["deflection_mm"] <= 0.20 + 1e-6, f"{snap['deflection_mm']:.2f} mm")
    play = (d["body_z0"] + d["rebate_h"]) - (d["cradle_z0"] + d["bead_h"])
    add("pod play in the cradle 0.05 to 0.3", 0.05 - 1e-6 <= play <= 0.3 + 1e-6, f"{play:.2f} mm between bead and rebate")
    bead_room = d["rebate_w"] + d["cradle_clear"] - d["bead_proud"]
    add("bead has room in the rebate >= 0.2", bead_room >= 0.2 - 1e-6, f"{bead_room:.2f} mm")
    add("pod underside proud of the cradle (sensor stays on the skin)", d["cradle_lift"] >= 0.05, f"{d['cradle_lift']:.2f} mm")
    slot_ok = d["slot_l"] >= d["band_w"] + 0.4 and d["slot_w"] >= d["band_t"] + 0.4
    add("band fits the slots", slot_ok, f"slot {d['slot_l']} x {d['slot_w']}, band {d['band_w']} x {d['band_t']} mm")
    cradle_box = bbox(cradle)

    # 10. mass
    def grams(shape, rho):
        return volume(shape) / 1000 * rho

    counted_apart = ("window_glass", "board", "cell_150mah", "haptic_lra", "temp_pin", "charge_pin_p", "charge_pin_n")
    mass = {
        "bottom shell": grams(bottom, d["rho_shell"]),
        "top shell": grams(top, d["rho_shell"]),
        "window": grams(parts["window_glass"], d["rho_glass"]),
        "board": grams(parts["board"], d["rho_board"]),
        "cell": d["cell_mah"] / 1000 * 3.8 / d["cell_wh_per_kg"] * 1000,
        "haptic actuator": d["lra_mass_g"],
        "pins": sum(grams(parts[name], d["rho_pin"]) for name in ("temp_pin", "charge_pin_p", "charge_pin_n")),
        "other parts": sum(grams(shape, d["rho_parts"]) for name, shape in parts.items() if name not in counted_apart),
    }
    pod_mass = sum(mass.values())
    mass["cradle"] = grams(cradle, d["rho_cradle"])
    mass["band (assumed)"] = d["band_mass_g"]
    total = sum(mass.values())
    add("mass with band within target", total <= d["target_mass_g"], f"{total:.1f} g of {d['target_mass_g']:.0f} g (pod {pod_mass:.1f} g)")

    # 11. Formlabs Form 3+ printability of the three printed parts
    printed = {"bottom shell": bottom, "top shell": top, "cradle": cradle}
    walls = {
        "top shell over the status LEDs": d["top_skin"],
        "joint tongue": d["wall"] / 2 - d["joint_fit"],
        "joint skirt": d["wall"] / 2,
        "wall above the shoulder": d["upper_wall"],
        "wall at the bottom rebate": d["wall"] - d["rebate_w"],
        "light barrier": min(rib_x, rib_y),
        "cradle spring finger": d["finger_t"],
        "thinnest cavity wall (measured)": round(thinnest, 3),
    }
    thin_name = min(walls, key=walls.get)
    add(
        "Form 3+: every wall >= 0.3 (Formlabs minimum 0.2)",
        walls[thin_name] >= d["own_min_wall"] - 1e-6 and d["own_min_wall"] >= d["form3_min_wall"],
        f"thinnest is {thin_name}, {walls[thin_name]:.2f} mm",
    )
    holes = {
        "pin holes": d["pin_d"] + 2 * d["pin_fit"],
        "status LED pockets": d["pipe_pocket_d"],
        "optical openings": min(d["led_w"], d["pd_w"]) + 2 * d["aperture_clear"],
        "finger slits": d["slit_w"],
        "band slots": d["slot_w"],
    }
    small_name = min(holes, key=holes.get)
    add("Form 3+: every hole and slot >= 0.5", holes[small_name] >= d["form3_min_hole"], f"smallest is {small_name}, {holes[small_name]:.2f} mm")
    fits = {
        "shell joint": d["joint_fit"],
        "window in its pocket": d["window_fit"],
        "pod in the cradle": d["cradle_clear"],
        "bead to rebate, vertical": play,
    }
    tight_name = min(fits, key=fits.get)
    add("Form 3+: fits between printed parts >= 0.10 per side", fits[tight_name] >= d["own_min_fit"] - 1e-6, f"tightest is {tight_name}, {fits[tight_name]:.2f} mm")
    voids = {name: shell_count(shape) - 1 for name, shape in printed.items()}
    add("Form 3+: no sealed void in a printed part (no drain hole needed)", not any(voids.values()), f"sealed voids: {sum(voids.values())}")
    tilt = math.radians(d["print_tilt_deg"])
    tall = {}
    for name, shape in printed.items():
        bx0, by0, bz0, bx1, by1, bz1 = bbox(shape)
        tall[name] = (by1 - by0) * math.sin(tilt) + (bz1 - bz0) * math.cos(tilt)
    longest = max(bbox(shape)[3] - bbox(shape)[0] for shape in printed.values())
    build = d["form3_build_mm"]
    add(
        "Form 3+: parts fit the build volume when tilted",
        longest <= build[0] and max(tall.values()) + 10 <= build[2],
        f"longest {longest:.1f} of {build[0]:.0f} mm, tallest when tilted {max(tall.values()):.1f} mm plus supports of {build[2]:.0f} mm",
    )
    limit = d["resin_elongation_pct"] / 2
    add(
        f"Form 3+: spring finger strain <= half of {d['resin']} elongation at break",
        snap["strain_pct"] <= limit + 1e-6,
        f"{snap['strain_pct']:.1f} % of {limit:.1f} % allowed, about {snap['force_per_finger_n']:.0f} N per finger (cantilever estimate)",
    )

    info = {
        "pod_mm": [round(value, 2) for value in size],
        "cradle_mm": [round(cradle_box[3] - cradle_box[0], 2), round(cradle_box[4] - cradle_box[1], 2), round(cradle_box[5] - cradle_box[2], 2)],
        "clearances_mm": clearances,
        "mass_g": {name: round(value, 2) for name, value in mass.items()},
        "pod_mass_g": round(pod_mass, 2),
        "total_mass_g": round(total, 2),
        "cell_mah": round(d["cell_mah"], 1),
        "printed_volume_ml": {name: round(volume(shape) / 1000, 2) for name, shape in printed.items()},
        "printed_walls_mm": {name: round(value, 2) for name, value in walls.items()},
        "printed_fits_mm": {name: round(value, 2) for name, value in fits.items()},
        "snap": {name: round(value, 2) for name, value in snap.items()},
    }
    return {"pass": all(item["ok"] for item in checks), "checks": checks, "info": info}


def print_plan(d, report):
    """What to set in PreForm. A plan from the design rules, not a PreForm result."""
    volumes = report["info"]["printed_volume_ml"]
    return {
        "status": "plan only: PreForm has not been run on these files",
        "printer": "Form 3+",
        "resin": d["resin"],
        "layer_height_mm": d["layer_mm"],
        "files": {
            "denyut_bottom_shell_print.stl": "open side up as saved",
            "denyut_top_shell_print.stl": "open side up as saved",
            "denyut_cradle_print.stl": "skin side down as saved",
        },
        "orientation": {
            "shells": {"x_rotation_deg": 180 - d["print_tilt_deg"], "meaning": f"inside faces the build platform, tilted {d['print_tilt_deg']:.0f} degrees"},
            "cradle": {"x_rotation_deg": 180 - d["print_tilt_deg"], "meaning": "flange side faces the build platform, tilted the same"},
            "why": "an open side facing the resin tank is a suction cup; the pocket pet job of 11 Dec passed PreForm's cup check this way",
        },
        "supports": {"method": "automatic, resin defaults", "touchpoint_mm": 0.4, "keep_off": "joint tongue and skirt, shoulder, window pocket, bead faces: move touchpoints off these by hand"},
        "models_volume_ml": round(sum(volumes.values()), 2),
        "expected_preform_checks": ["undersupported", "minima", "cups", "overlap"],
        "after_printing": [
            "wash and cure as the resin's own settings say before judging any fit",
            "fits are set to 0.10-0.15 mm per side; measure the first print and change joint_fit, window_fit, pin_fit, cradle_clear",
            f"the cradle's spring fingers need a resin that bends: {d['resin']} passes the strain check, Rigid 10K (1 % elongation) does not",
        ],
        "not_checked": [
            "PreForm's own four checks, print time and resin volume with supports",
            "no part has come back from a printer",
            "size change after wash and cure",
        ],
    }


# --------------------------------------------------------------------------------------
# Export
# --------------------------------------------------------------------------------------
def write_stl(shape, path, flip=False):
    if flip:
        turn = gp_Trsf()
        turn.SetRotation(gp_Ax1(gp_Pnt(0, 0, 0), gp_Dir(1, 0, 0)), math.pi)
        shape = BRepBuilderAPI_Transform(shape, turn, True).Shape()
    zmin = bbox(shape)[2]
    lift = gp_Trsf()
    lift.SetTranslation(gp_Vec(0, 0, -zmin))
    shape = BRepBuilderAPI_Transform(shape, lift, True).Shape()
    BRepMesh_IncrementalMesh(shape, 0.02, False, 0.2, True)
    writer = StlAPI_Writer()
    writer.ASCIIMode = False
    if not writer.Write(shape, str(path)):
        raise RuntimeError(f"STL write failed: {path}")


def silence_opencascade():
    """Stop OpenCascade printing its STEP transfer statistics (several hundred lines)."""
    from OCP.Message import Message, Message_Gravity

    for printer in Message.DefaultMessenger_s().Printers():
        printer.SetTraceLevel(Message_Gravity.Message_Fail)


def write_step(named_shapes, path):
    from OCP.Quantity import Quantity_Color, Quantity_TOC_RGB
    from OCP.STEPCAFControl import STEPCAFControl_Writer
    from OCP.STEPControl import STEPControl_AsIs
    from OCP.TCollection import TCollection_ExtendedString
    from OCP.TDataStd import TDataStd_Name
    from OCP.TDocStd import TDocStd_Document
    from OCP.XCAFApp import XCAFApp_Application
    from OCP.XCAFDoc import XCAFDoc_ColorSurf, XCAFDoc_DocumentTool

    doc = TDocStd_Document(TCollection_ExtendedString("XmlOcaf"))
    XCAFApp_Application.GetApplication_s().InitDocument(doc)
    shape_tool = XCAFDoc_DocumentTool.ShapeTool_s(doc.Main())
    color_tool = XCAFDoc_DocumentTool.ColorTool_s(doc.Main())
    for name, shape, rgb in named_shapes:
        label = shape_tool.AddShape(shape, False)
        TDataStd_Name.Set_s(label, TCollection_ExtendedString(name))
        color_tool.SetColor(label, Quantity_Color(rgb[0], rgb[1], rgb[2], Quantity_TOC_RGB), XCAFDoc_ColorSurf)
    writer = STEPCAFControl_Writer()
    writer.SetNameMode(True)
    writer.SetColorMode(True)
    silence_opencascade()
    writer.Transfer(doc, STEPControl_AsIs)
    if writer.Write(str(path)) != 1:
        raise RuntimeError(f"STEP write failed: {path}")


COLORS = {
    "bottom_shell": (0.13, 0.14, 0.16),
    "top_shell": (0.16, 0.17, 0.20),
    "cradle": (0.86, 0.36, 0.16),
    "window": (0.45, 0.75, 0.85),
    "board": (0.07, 0.38, 0.22),
    "cell": (0.72, 0.74, 0.78),
    "haptic": (0.80, 0.68, 0.30),
    "pin": (0.85, 0.85, 0.87),
    "led": (0.30, 0.95, 0.45),
    "photodiode": (0.10, 0.10, 0.12),
    "light_pipe": (0.80, 0.92, 1.00),
    "other": (0.20, 0.22, 0.26),
}


def color_for(name):
    prefixes = (
        ("window", "window"), ("board", "board"), ("cell", "cell"), ("haptic", "haptic"),
        ("temp_pin", "pin"), ("charge_pin", "pin"), ("led_", "led"), ("status_led", "led"),
        ("photodiode", "photodiode"), ("light_pipe", "light_pipe"),
    )
    for prefix, key in prefixes:
        if name.startswith(prefix):
            return COLORS[key]
    return COLORS["other"]


def build(params=None, out_dir=None, export=True):
    d = derived(params or PARAMS)
    shell, cavity = build_pod_shell(d)
    bottom, top = split_pod_shell(d, shell)
    cradle = build_cradle(d)
    parts = {name: component_solid(d, spec) for name, spec in build_layout(d).items()}
    report = run_checks(d, bottom, top, cradle, cavity, parts)
    if export:
        out_dir = Path(out_dir or Path(__file__).parent / "out")
        out_dir.mkdir(parents=True, exist_ok=True)
        write_stl(bottom, out_dir / "denyut_bottom_shell_print.stl")
        write_stl(top, out_dir / "denyut_top_shell_print.stl", flip=True)
        write_stl(cradle, out_dir / "denyut_cradle_print.stl")
        named = [
            ("bottom_shell", bottom, COLORS["bottom_shell"]),
            ("top_shell", top, COLORS["top_shell"]),
            ("cradle", cradle, COLORS["cradle"]),
        ]
        named += [(name, shape, color_for(name)) for name, shape in parts.items()]
        write_step(named, out_dir / "denyut_assembly.step")
        write_step([named[0]], out_dir / "denyut_bottom_shell.step")
        write_step([named[1]], out_dir / "denyut_top_shell.step")
        write_step([named[2]], out_dir / "denyut_cradle.step")
        (out_dir / "check_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
        (out_dir / "form3_print_plan.json").write_text(json.dumps(print_plan(d, report), indent=2), encoding="utf-8")
    return d, bottom, top, cradle, parts, report


if __name__ == "__main__":
    result = build()[-1]
    for item in result["checks"]:
        print(("PASS " if item["ok"] else "FAIL ") + item["name"] + " - " + str(item["detail"]))
    print(json.dumps(result["info"], indent=2))
    sys.exit(0 if result["pass"] else 1)
