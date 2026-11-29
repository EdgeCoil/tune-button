# Next revision: design findings

Found on 2026-11-29 by the toolkit's design checks, edgecoil-pcb e17fafc:
- `layoutrules`: each datasheet's layout guidance, quoted and checked on its page;
- `gndvia`: a ground via at every switching regulator's hot-loop pads;
- `pourmesh`: the hot loop's ground-return R and L, with the pours meshed;
- `bringup`: rail windows from the board's own parts.

Distances are measured pad edge to pad edge (or to the via edge). The limits are EdgeCoil's (2.0 mm
for a capacitor across two pins, 1.0 mm for a ground via, 3.0 mm for a support part), because the
datasheets only say "as close as possible".

None of these stops a board working on its own. Each is margin the layout gives away: regulator
stability, ripple, EMI.

**Fix each item in the next layout revision, or accept it in `layout-accept.json` at its measured
value with a reason.** Rerun:

    python3 -m edgecoil_pcb.layoutrules <board>.kicad_pcb

## tune-button-c3 (rev A arrived and is being brought up)

- [ ] **U4 VIN-GND cap_at_pins: nearest capacitor across VIN/GND at 3.22 mm, over 2.00 mm**
  - datasheet: RT9080-33GJ5 Richtek DS9080-09 December 2024, p15: "Input capacitor must be placed as close as possible to the IC to minimize the power loop a"
- [ ] **U4 VOUT-GND cap_at_pins: nearest capacitor across VOUT/GND at 3.42 mm, over 2.00 mm**
  - datasheet: RT9080-33GJ5 Richtek DS9080-09 December 2024, p4: "capacitor as close to the device as possible and minimize the impedance between the VOUT p"

Assessment: small. The RT9080 is stable with its caps at about 3 mm, so treat this as a next-revision
tidy-up, and look at 3V3 ripple during bring-up.

## tune-button-c3-jst, tune-button-xiao

No findings. The XIAO board has no power IC of its own to check.
