"""Shaded previews of the Denyut model (numpy z-buffer, no GPU). Run: python render_views.py

Same renderer idea as juw12/pocket-pet clink/cad/render_views.py.
"""
import math
from pathlib import Path

import numpy as np
from matplotlib import pyplot as plt
from OCP.BRep import BRep_Tool
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.TopAbs import TopAbs_FACE, TopAbs_REVERSED
from OCP.TopExp import TopExp_Explorer
from OCP.TopLoc import TopLoc_Location
from OCP.TopoDS import TopoDS

import build_band


def triangles_of(shape, deflection=0.03):
    BRepMesh_IncrementalMesh(shape, deflection, False, 0.2, True)
    result = []
    explorer = TopExp_Explorer(shape, TopAbs_FACE)
    while explorer.More():
        face = TopoDS.Face(explorer.Current())
        location = TopLoc_Location()
        mesh = BRep_Tool.Triangulation_s(face, location)
        if mesh is not None:
            transform = location.Transformation()
            nodes = []
            for index in range(1, mesh.NbNodes() + 1):
                point = mesh.Node(index).Transformed(transform)
                nodes.append((point.X(), point.Y(), point.Z()))
            flip = face.Orientation() == TopAbs_REVERSED
            for index in range(1, mesh.NbTriangles() + 1):
                triangle = mesh.Triangle(index)
                a, b, c = triangle.Value(1) - 1, triangle.Value(2) - 1, triangle.Value(3) - 1
                if flip:
                    b, c = c, b
                result.append((nodes[a], nodes[b], nodes[c]))
        explorer.Next()
    return np.array(result, dtype=float)


def camera(azimuth_deg, elevation_deg):
    """Rows are the screen-right, screen-up and towards-viewer axes of a camera orbiting the Z-up model."""
    azimuth, elevation = math.radians(azimuth_deg), math.radians(elevation_deg)
    towards_viewer = np.array([
        math.cos(elevation) * math.cos(azimuth),
        math.cos(elevation) * math.sin(azimuth),
        math.sin(elevation),
    ])
    right = np.array([-math.sin(azimuth), math.cos(azimuth), 0.0])
    up = np.cross(towards_viewer, right)
    return np.vstack([right, up, towards_viewer])


def render(items, azimuth, elevation, size=(1200, 860), background=(0.96, 0.96, 0.97), supersample=2):
    """items: list of (triangles Nx3x3, rgb). Orthographic, nearest surface wins."""
    rot = camera(azimuth, elevation)
    width, height = size[0] * supersample, size[1] * supersample
    all_points = np.concatenate([tris.reshape(-1, 3) for tris, _ in items]) @ rot.T
    low, high = all_points.min(axis=0), all_points.max(axis=0)
    scale = 0.88 * min(width / (high[0] - low[0]), height / (high[1] - low[1]))
    centre = (low + high) / 2
    image = np.ones((height, width, 3)) * np.array(background)
    depth = np.full((height, width), -np.inf)
    light = np.array([-0.40, 0.55, 0.73])
    light = light / np.linalg.norm(light)

    for tris, rgb in items:
        pts = tris @ rot.T
        sx = (pts[:, :, 0] - centre[0]) * scale + width / 2
        sy = height / 2 - (pts[:, :, 1] - centre[1]) * scale
        sz = pts[:, :, 2]
        normals = np.cross(pts[:, 1] - pts[:, 0], pts[:, 2] - pts[:, 0])
        lengths = np.linalg.norm(normals, axis=1)
        colour = np.array(rgb)
        for i in range(len(tris)):
            if lengths[i] < 1e-12:
                continue
            normal = normals[i] / lengths[i]
            if normal[2] < 0:
                normal = -normal
            diffuse = max(0.0, float(normal @ light))
            shade = 0.42 + 0.58 * diffuse
            x0, x1 = int(max(0, math.floor(sx[i].min()))), int(min(width - 1, math.ceil(sx[i].max())))
            y0, y1 = int(max(0, math.floor(sy[i].min()))), int(min(height - 1, math.ceil(sy[i].max())))
            if x1 < x0 or y1 < y0:
                continue
            grid_x, grid_y = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
            ax, ay, bx, by, cx, cy = sx[i, 0], sy[i, 0], sx[i, 1], sy[i, 1], sx[i, 2], sy[i, 2]
            denominator = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
            if abs(denominator) < 1e-12:
                continue
            w_a = ((by - cy) * (grid_x - cx) + (cx - bx) * (grid_y - cy)) / denominator
            w_b = ((cy - ay) * (grid_x - cx) + (ax - cx) * (grid_y - cy)) / denominator
            w_c = 1 - w_a - w_b
            inside = (w_a >= -1e-4) & (w_b >= -1e-4) & (w_c >= -1e-4)
            z = w_a * sz[i, 0] + w_b * sz[i, 1] + w_c * sz[i, 2]
            region_depth = depth[y0:y1 + 1, x0:x1 + 1]
            visible = inside & (z > region_depth)
            region_depth[visible] = z[visible]
            image[y0:y1 + 1, x0:x1 + 1][visible] = np.clip(colour * shade + 0.10 * diffuse ** 8, 0, 1)

    if supersample > 1:
        image = image.reshape(size[1], supersample, size[0], supersample, 3).mean(axis=(1, 3))
    return np.clip(image, 0, 1)


def main():
    out_dir = Path(__file__).parent / "out"
    out_dir.mkdir(exist_ok=True)
    d, bottom, top, cradle, parts, _ = build_band.build(export=False)
    colors = build_band.COLORS
    bottom_tris = triangles_of(bottom)
    top_tris = triangles_of(top)
    cradle_tris = triangles_of(cradle)
    part_tris = {name: triangles_of(shape, 0.05) for name, shape in parts.items()}

    def part_items(names=None, lift=None):
        items = []
        for name, tris in part_tris.items():
            if names is not None and name not in names:
                continue
            offset = np.array([0.0, 0.0, lift(name) if lift else 0.0])
            items.append((tris + offset, build_band.color_for(name)))
        return items

    skin_side = ["window_glass", "temp_pin", "charge_pin_p", "charge_pin_n"]
    skin_side += [name for name in part_tris if name.startswith(("led_", "photodiode"))]

    # 1. as worn: pod in the cradle, seen from above
    worn = [(bottom_tris, colors["bottom_shell"]), (top_tris, colors["top_shell"]), (cradle_tris, colors["cradle"])]
    plt.imsave(out_dir / "denyut_top.png", render(worn, azimuth=-55, elevation=32))

    # 2. skin side: sensor boss, window, optics, pins (model turned over)
    turn = np.array([1.0, -1.0, -1.0])
    under = [(tris * turn, rgb) for tris, rgb in worn + part_items(skin_side)]
    plt.imsave(out_dir / "denyut_skin_side.png", render(under, azimuth=-55, elevation=38))

    # 3. inside: top shell and cradle removed
    inside = [(bottom_tris, colors["bottom_shell"])] + part_items()
    plt.imsave(out_dir / "denyut_inside.png", render(inside, azimuth=-62, elevation=42))

    # 4. exploded along Z
    gap = 7.0

    def level(name):
        if name in skin_side:
            return -gap
        if name.startswith("cell"):
            return 2 * gap
        if name.startswith("light_pipe"):
            return 2 * gap
        return gap

    exploded = [(cradle_tris + np.array([0, 0, -2 * gap]), colors["cradle"]), (bottom_tris, colors["bottom_shell"])]
    exploded += part_items(lift=level)
    exploded.append((top_tris + np.array([0, 0, 3 * gap]), colors["top_shell"]))
    plt.imsave(out_dir / "denyut_exploded.png", render(exploded, azimuth=-58, elevation=20, size=(1000, 1200)))
    print("renders written")


if __name__ == "__main__":
    main()
