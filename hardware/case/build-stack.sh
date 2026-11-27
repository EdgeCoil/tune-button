#!/bin/sh
# SPDX-FileCopyrightText: 2026 edgecoil
# SPDX-License-Identifier: CERN-OHL-S-2.0
#
# Builds the layered cases from stack.scad into stack/<variant>/:
#   Lnn-<kind>.svg   one file per laser layer, bottom (L00) up, all in the same top view
#   sheet.svg/.dxf   every layer on one sheet, for one cutting job
#   spacers.stl      printed board spacers (xiao, c3)
#   wall.stl         c3-jst only: layers 5-15 as one printed part, if you'd rather not cut 11 rings
#   preview.png      assembly render (needs xvfb-run when headless)
# and stack/kerf-test.svg, plus the printed c3 and xiao cases (tune-button-<v>-{base,lid,hood}.stl) and the
# c3 big-button case (tune-button-c3-btn-{base,lid,tower}.stl). Requires OpenSCAD 2021.01 or later.
set -eu
cd "$(dirname "$0")"
scad=stack.scad
mkdir -p stack
openscad -q -D 'part="kerf_test"' -o stack/kerf-test.svg "$scad"
for v in xiao c3 c3-jst; do
    out="stack/$v"
    rm -rf "$out"; mkdir -p "$out"
    kinds=$( (openscad -D "variant=\"$v\"" -D 'part="none"' -o "$out/.layers.echo" "$scad" >/dev/null 2>&1; cat "$out/.layers.echo") \
            | sed -n 's/^ECHO: "LAYERS \(.*\)"$/\1/p')
    rm -f "$out/.layers.echo"
    i=0
    for k in $kinds; do
        n=$(printf '%02d' "$i")
        openscad -q -D "variant=\"$v\"" -D 'part="layer"' -D "layer=$i" -o "$out/L$n-$k.svg" "$scad"
        i=$((i + 1))
    done
    openscad -q -D "variant=\"$v\"" -D 'part="sheet"' -o "$out/sheet.svg" "$scad"
    openscad -q -D "variant=\"$v\"" -D 'part="sheet"' -o "$out/sheet.dxf" "$scad"
    if [ "$v" = c3-jst ]; then
        openscad -q -D "variant=\"$v\"" -D 'part="wall"' -o "$out/wall.stl" "$scad"
    else
        openscad -q -D "variant=\"$v\"" -D 'part="spacers"' -o "$out/spacers.stl" "$scad"
    fi
    if command -v xvfb-run >/dev/null 2>&1; then run="xvfb-run -a"; else run=""; fi
    $run openscad -q -D "variant=\"$v\"" -o "$out/preview.png" --imgsize=1200,900 --viewall \
        --autocenter --camera=0,0,0,55,0,25,0 --colorscheme=Tomorrow "$scad" || true
    echo "$v: $i layers -> $out"
done
# The printed cases, which take their geometry from stack.scad.
for v in c3 xiao; do
    pieces="base lid"; [ "$v" = xiao ] && pieces="base lid hood"
    for p in $pieces; do
        openscad -q -D "variant=\"$v\"" -D "piece=\"$p\"" -o "tune-button-$v-$p.stl" tune-button-printed.scad
    done
    $run openscad -q -D "variant=\"$v\"" -o "stack/$v/printed-preview.png" --imgsize=1200,900 --viewall --autocenter \
        --camera=0,0,0,55,0,25,0 --colorscheme=Tomorrow tune-button-printed.scad || true
    echo "$v printed: $(for p in $pieces; do printf 'tune-button-%s-%s.stl ' "$v" "$p"; done)"
done
# c3 with the big button: a printed-only variant (tune-button-printed.scad, big_button = true).
for p in base lid tower; do
    openscad -q -D 'variant="c3"' -D big_button=true -D "piece=\"$p\"" -o "tune-button-c3-btn-$p.stl" tune-button-printed.scad
done
mkdir -p stack/c3-btn
$run openscad -q -D 'variant="c3"' -D big_button=true -o stack/c3-btn/printed-preview.png --imgsize=1200,900 --viewall \
    --autocenter --camera=0,0,0,55,0,25,0 --colorscheme=Tomorrow tune-button-printed.scad || true
echo "c3 big button printed: tune-button-c3-btn-base.stl tune-button-c3-btn-lid.stl tune-button-c3-btn-tower.stl"
# The raven: the big-button case with a raven's-head tower (raven = true); the lid is the big button's.
for p in base tower; do
    openscad -q -D 'variant="c3"' -D big_button=true -D raven=true -D "piece=\"$p\"" -o "tune-button-c3-raven-$p.stl" tune-button-printed.scad
done
mkdir -p stack/c3-raven
$run openscad -q -D 'variant="c3"' -D big_button=true -D raven=true -o stack/c3-raven/printed-preview.png --imgsize=1200,900 --viewall \
    --autocenter --camera=0,0,0,55,0,25,0 --colorscheme=Tomorrow tune-button-printed.scad || true
echo "c3 raven printed: tune-button-c3-raven-base.stl tune-button-c3-raven-tower.stl, with tune-button-c3-btn-lid.stl"
# The raven with a fourth lid screw, in the antenna corner (tr_screw = true): its own base and lid.
for p in base lid; do
    openscad -q -D 'variant="c3"' -D big_button=true -D raven=true -D tr_screw=true -D "piece=\"$p\"" -o "tune-button-c3-raven-tr-$p.stl" tune-button-printed.scad
done
echo "c3 raven, antenna-corner screw: tune-button-c3-raven-tr-base.stl tune-button-c3-raven-tr-lid.stl, with tune-button-c3-raven-tower.stl"
# A test plate for the MX hole size (see tune-button-mx-gauge.scad).
openscad -q -o tune-button-mx-gauge.stl tune-button-mx-gauge.scad
echo "MX hole gauge: tune-button-mx-gauge.stl"
# The plain c3 (keys only) with a fourth lid screw in the antenna corner (tr_screw = true).
for p in base lid; do
    openscad -q -D 'variant="c3"' -D tr_screw=true -D "piece=\"$p\"" -o "tune-button-c3-tr-$p.stl" tune-button-printed.scad
done
echo "c3, antenna-corner screw: tune-button-c3-tr-base.stl tune-button-c3-tr-lid.stl"
# The plain c3 with a split-ring tunnel through the back-left corner (keyring = true); lids unchanged.
openscad -q -D 'variant="c3"' -D keyring=true -D 'piece="base"' -o tune-button-c3-ring-base.stl tune-button-printed.scad
openscad -q -D 'variant="c3"' -D tr_screw=true -D keyring=true -D 'piece="base"' -o tune-button-c3-tr-ring-base.stl tune-button-printed.scad
echo "c3 keyring: tune-button-c3-ring-base.stl (with tune-button-c3-lid.stl), tune-button-c3-tr-ring-base.stl (with tune-button-c3-tr-lid.stl)"
