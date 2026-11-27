#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 edgecoil
# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Split-ring tunnel clearance and positive-control checks for tune-button-printed.scad.

Uses OpenSCAD intersections against the scad's own modules (via include with piece="none"),
judging every intersection by volume (> 0.01 mm^3 is a hit).
Run from the case directory: python3 check-ring.py
"""
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SCAD = os.path.join(HERE, "tune-button-printed.scad")
VOL_THRESHOLD = 0.01  # mm^3

VARIANTS = {
    "c3-ring": ["-D", 'variant="c3"', "-D", "keyring=true", "-D", 'piece="none"'],
    "c3-tr-ring": ["-D", 'variant="c3"', "-D", "tr_screw=true", "-D", "keyring=true", "-D", 'piece="none"'],
}


def volume(body, defines):
    """Return volume (mm^3) of OpenSCAD geometry `body` after including tune-button-printed.scad."""
    with tempfile.NamedTemporaryFile("w", suffix=".scad", delete=False) as f:
        scad_path = f.name
        f.write(f"include <{SCAD}>\n{body}\n")
    stl_path = scad_path[:-5] + ".stl"
    try:
        r = subprocess.run(["openscad", *defines, "-o", stl_path, scad_path], capture_output=True, text=True)
        if "top level object is empty" in r.stderr.lower():
            return 0.0
        if r.returncode != 0:
            sys.exit(f"openscad failed on {scad_path}:\n{r.stderr[-800:]}")
        with open(stl_path) as sf:
            verts = [tuple(map(float, m)) for m in re.findall(r"vertex\s+(\S+)\s+(\S+)\s+(\S+)", sf.read())]
        tot = 0.0
        for k in range(0, len(verts), 3):
            (ax, ay, az), (bx, by, bz), (cx, cy, cz) = verts[k:k + 3]
            tot += (ax * (by * cz - bz * cy) - ay * (bx * cz - bz * cx) + az * (bx * cy - by * cx)) / 6.0
        return abs(tot)
    finally:
        for p in (scad_path, stl_path):
            if os.path.exists(p):
                os.remove(p)


def ring_torus_scad(rot_deg, wire_expr="ring_wire", arc_deg=270):
    """OpenSCAD snippet for the split ring posed on the tunnel's arc at rotation `rot_deg`.

    With arc_deg=270 and rot_deg=0, the arc spans [0, 270] deg (fully outside the [-90, 0] corner
    quadrant). Sweeping rot_deg from 0 to -180 threads the ring tip into the back face (0 deg),
    through the tunnel ([-90, 0]), and out the left face (-90 deg).
    """
    return (
        f"translate([pouter[0], -pouter[1], ring_z]) "
        f"rotate([0, 0, {rot_deg}]) "
        f"rotate_extrude(angle = {arc_deg}, $fn = 96) "
        f"translate([ring_r, 0]) circle(d = {wire_expr}, $fn = 32);"
    )


def main():
    failed = 0
    # 9 threading rotation steps from fully out (0 deg) to fully through (-180 deg), plus closed 360.
    threading_angles = [0, -22.5, -45, -67.5, -90, -112.5, -135, -157.5, -180]

    print("=== 1. Ring threading clearance (9 arc positions + closed 360 torus) ===")
    for vname, defines in VARIANTS.items():
        max_vol = 0.0
        for ang in threading_angles:
            vol = volume(f"intersection() {{ base();\n{ring_torus_scad(ang)} }}", defines)
            max_vol = max(max_vol, vol)
            status = "PASS" if vol <= VOL_THRESHOLD else "FAIL"
            if vol > VOL_THRESHOLD:
                failed += 1
            print(f"  {vname} rot={ang:6.1f} deg: vol={vol:.4f} mm^3 [{status}]")
        vol360 = volume(f"intersection() {{ base();\n{ring_torus_scad(0, arc_deg=360)} }}", defines)
        max_vol = max(max_vol, vol360)
        status360 = "PASS" if vol360 <= VOL_THRESHOLD else "FAIL"
        if vol360 > VOL_THRESHOLD:
            failed += 1
        print(f"  {vname} closed 360 deg: vol={vol360:.4f} mm^3 [{status360}] (max={max_vol:.4f} mm^3)")

    print("\n=== 2. TL insert hole + 1.2 mm margin clearance ===")
    margin_cyl = (
        "translate([TL[0], -TL[1], -1]) "
        "cylinder(r = insert_hole / 2 + 1.2, h = part_z + 2, $fn = 64);"
    )
    lead_margin_cyl = (
        "translate([TL[0], -TL[1], part_z - lead_c - 1.2]) "
        "cylinder(r = insert_hole / 2 + lead_c + 1.2, h = lead_c + 2.2, $fn = 64);"
    )
    for vname, defines in VARIANTS.items():
        vol_hole = volume(f"intersection() {{ ring_tunnel();\n{margin_cyl} }}", defines)
        vol_lead = volume(f"intersection() {{ ring_tunnel();\n{lead_margin_cyl} }}", defines)
        s_hole = "PASS" if vol_hole <= VOL_THRESHOLD else "FAIL"
        s_lead = "PASS" if vol_lead <= VOL_THRESHOLD else "FAIL"
        if vol_hole > VOL_THRESHOLD or vol_lead > VOL_THRESHOLD:
            failed += 1
        print(f"  {vname} insert+1.2mm cyl vs tunnel: vol={vol_hole:.4f} mm^3 [{s_hole}]")
        print(f"  {vname} lead_in+1.2mm cyl vs tunnel: vol={vol_lead:.4f} mm^3 [{s_lead}]")

    print("\n=== 3. Positive controls (expected to FAIL clearance, i.e. hit > 0.01 mm^3) ===")
    c3_def = VARIANTS["c3-ring"]
    # Control A: ring_wire = 4 against the standard (ring_wire = 2.0) c3-ring base.
    ctrl_wire_vols = []
    for ang in (-45, -90, -135):
        v = volume(f"intersection() {{ base();\n{ring_torus_scad(ang, wire_expr='4.0')} }}", c3_def)
        ctrl_wire_vols.append((ang, v))
    ctrl_wire_360 = volume(f"intersection() {{ base();\n{ring_torus_scad(0, wire_expr='4.0', arc_deg=360)} }}", c3_def)
    wire_hit = any(v > VOL_THRESHOLD for _, v in ctrl_wire_vols) or ctrl_wire_360 > VOL_THRESHOLD
    if not wire_hit:
        failed += 1
    print(
        f"  Control ring_wire=4: rot=-45:{ctrl_wire_vols[0][1]:.3f}, rot=-90:{ctrl_wire_vols[1][1]:.3f}, "
        f"rot=-135:{ctrl_wire_vols[2][1]:.3f}, 360:{ctrl_wire_360:.3f} mm^3 -> "
        f"{'FAIL as expected (positive control passed)' if wire_hit else 'ERROR: did not fail!'}"
    )

    # Control B: tunnel shifted 1.5 mm toward TL insert vs insert+1.2mm cylinder.
    ctrl_shift_vol = volume(f"intersection() {{ ring_tunnel(shift = 1.5);\n{margin_cyl} }}", c3_def)
    shift_hit = ctrl_shift_vol > VOL_THRESHOLD
    if not shift_hit:
        failed += 1
    print(
        f"  Control shift=1.5mm toward TL: vol={ctrl_shift_vol:.4f} mm^3 -> "
        f"{'FAIL as expected (positive control passed)' if shift_hit else 'ERROR: did not fail!'}"
    )

    print(f"\nSummary: {'ALL CHECKS PASSED' if failed == 0 else f'{failed} FAILURE(S)'}")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
