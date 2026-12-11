"""Check the three print files the way a resin slicer needs them. Run: python check_stl.py

For each STL: closed surface (every edge shared by exactly two triangles), consistent facing,
one connected piece, size, volume against the CAD volume in out/check_report.json.
Writes out/stl_report.json. Needs numpy only.
"""
import json
import sys
from pathlib import Path

import numpy as np

OUT = Path(__file__).resolve().parent / "out"
PARTS = {
    "denyut_bottom_shell_print.stl": "bottom shell",
    "denyut_top_shell_print.stl": "top shell",
    "denyut_cradle_print.stl": "cradle",
}


def read_binary_stl(path):
    raw = path.read_bytes()
    count = int(np.frombuffer(raw, dtype="<u4", count=1, offset=80)[0])
    record = np.dtype([("normal", "<f4", 3), ("points", "<f4", (3, 3)), ("attribute", "<u2")])
    data = np.frombuffer(raw, dtype=record, count=count, offset=84)
    return data["points"].astype(np.float64)


def check(path, cad_volume_ml):
    triangles = read_binary_stl(path)
    corners = np.round(triangles.reshape(-1, 3), 5)
    vertices, index = np.unique(corners, axis=0, return_inverse=True)
    faces = index.reshape(-1, 3)

    # every undirected edge twice, and once in each direction
    directed = np.concatenate([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]])
    undirected = np.sort(directed, axis=1)
    _, edge_counts = np.unique(undirected, axis=0, return_counts=True)
    _, directed_counts = np.unique(directed, axis=0, return_counts=True)
    open_or_shared = int((edge_counts != 2).sum())
    facing_clashes = int((directed_counts != 1).sum())

    # connected pieces (union-find over shared vertices)
    parent = np.arange(len(vertices))

    def root(node):
        while parent[node] != node:
            parent[node] = parent[parent[node]]
            node = parent[node]
        return node

    for a, b in undirected:
        root_a, root_b = root(a), root(b)
        if root_a != root_b:
            parent[root_a] = root_b
    pieces = len({root(node) for node in range(len(vertices))})

    a, b, c = triangles[:, 0], triangles[:, 1], triangles[:, 2]
    volume_ml = float(np.einsum("ij,ij->i", a, np.cross(b, c)).sum() / 6 / 1000)
    size = triangles.reshape(-1, 3).max(axis=0) - triangles.reshape(-1, 3).min(axis=0)
    lowest = float(triangles[:, :, 2].min())
    volume_error_pct = abs(volume_ml - cad_volume_ml) / cad_volume_ml * 100
    ok = open_or_shared == 0 and facing_clashes == 0 and pieces == 1 and volume_ml > 0 and volume_error_pct < 1.0
    return {
        "ok": bool(ok),
        "triangles": int(len(triangles)),
        "edges_not_shared_by_two": open_or_shared,
        "facing_clashes": facing_clashes,
        "pieces": pieces,
        "size_mm": [round(float(value), 2) for value in size],
        "lowest_z_mm": round(lowest, 3),
        "volume_ml": round(volume_ml, 3),
        "cad_volume_ml": cad_volume_ml,
        "volume_error_pct": round(volume_error_pct, 2),
    }


def main():
    cad = json.loads((OUT / "check_report.json").read_text(encoding="utf-8"))["info"]["printed_volume_ml"]
    report = {name: check(OUT / name, cad[label]) for name, label in PARTS.items()}
    passed = all(item["ok"] for item in report.values())
    (OUT / "stl_report.json").write_text(json.dumps({"pass": passed, "files": report}, indent=2), encoding="utf-8")
    for name, item in report.items():
        print(("PASS " if item["ok"] else "FAIL ") + name + " - " + json.dumps(item))
    sys.exit(0 if passed else 1)


if __name__ == "__main__":
    main()
