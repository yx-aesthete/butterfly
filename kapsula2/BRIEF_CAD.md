# CAD modeling brief: "Rescue capsule v22" — 7 printable parts (PETG, FDM)

Drone-dropped guided rescue capsule (Ø85 x 260 mm overall). All friction-fit —
NO threads anywhere. Units: mm. Bodies of revolution around Z unless stated.
Global axis: 0 = nose tip; dome 0..48, tube 48..212, tail overlaps tube at
198..212 and continues to 260. Authoritative source: `kapsula_v22.py`
(CadQuery) — STEP files exported from it are in this folder.
v22 = fit-test iteration: smooth DETENT rings (bead-in-groove) lock both
slide-on collars; skeleton tray redesigned (floor prints on the bed, no
PCB deck, camera table on rib fingers); tube stringers slimmed+chamfered.

## Part 1 — TUBE (`tuba`) — semi-monocoque, "Starship" style
1. Skin: OD 85.0, wall 1.0 (bore Ø83), length 164.0 (local z 0..164).
   Outside stays perfectly smooth (collars slide over it).
2. INTERNAL stiffeners, all protruding 1.5 inward (rib-crest envelope Ø80):
   - 8 longitudinal stringers, TRAPEZOID section (base 3.2 at the skin
     tapering to 1.6 at the crest — chamfered flanks, v22), at angles
     33.75 + n*45 deg (>=11 deg from every tie slot and from the cage-key
     lane at 22.5 deg), z 3.9..160; feet cut by one 54-deg cone (no flat
     starts near the skin); the tray floor step enters the bore only 1.2;
   - 4 hoop rings at z = 30 / 60 / 90 / 120: crest 3.0 tall, 53-deg
     chamfers top AND bottom; highest ring ends at z 123.5, below the
     cage-key travel zone;
   - DETENT GROOVES (v22): two smooth ring grooves on the OUTER surface,
     5-segment arc profile, floor Ø84.0, axial half-height 0.55, at
     z = 6.0 and z = 158.0 — the collar beads click into them;
     0.5 x 45 chamfers on both tube end edges (snap lead-in).
3. Zip-tie slots: 8 obround through-slots
   4.0 x 2.0 (rounded ends R1), at 0/90/180/270 deg, at TWO heights: centers
   z = 134.5 and z = 145.5 (i.e. 29.5 and 18.5 from the rear edge). Each
   vertical pair straddles the cargo cage's top band (below) so a cable tie
   enters the lower slot, dives INSIDE the cage under the band's chamfered
   lower edge, runs up the band's inner face, exits the upper slot and zips
   shut outside, clamping the band against the tube.
4. Orientation lock: ONE extra obround slot 4x2 at angle 22.5 deg,
   z = 141.0 (mid-band height). The cage's wedge key clicks into it and
   forces the cage stringers BETWEEN the tie slots (without this, a
   stringer can land right behind a slot and block the tie).
Print: vertical, classic mode (NOT vase), 2 perimeters, 0% infill,
0 top/bottom layers.

## Part 2 — CARGO CAGE (`koszyk`)
Ship-frame style basket sliding into the tube (deep end forward). It RIDES
ON THE CRESTS of the tube's internal stringers (envelope Ø80), so contact
is only along 8 lines — low friction.
1. Envelope: OD 79.6 (0.2/side clearance inside the Ø80 rib envelope),
   height 130, radial thickness of all members 1.2.
2. Rings (annulus 38.6..39.8 radius): bottom band z 0..10; mid rings
   z 44..48 and z 88..92; top band z 124..130 (this one gets the zip ties).
3. Bottom inward flange (cargo stop): ring plate z 0..1.2, radius 34.6..39.8
   — stops the payload from sliding forward into the electronics.
4. 8 longitudinal stringers at 45 deg spacing: chordal ribs 5.0 wide,
   z 0..130, recessed 0.15 below the ring surface, fused into all rings.
5. Wedge key on the top band, on the stringer-0 axis: 2.6 wide, double-45
   blade profile z 125.6..130.4, apex at radius 41.9 — it reaches across
   the rib-envelope gap and clicks 0.4 into the tube's 22.5-deg lock slot
   (that angular lane is stringer-free in the tube; self-aligning,
   support-free). 45-deg chamfer on the top band's lower INNER edge
   (blind zip-tie lead-in).
6. In the assembly the cage sits at tube z 13..143, so the top band lands
   between the two slot heights of Part 1 and the key faces the lock slot.
Print: standing on the bottom band; ring bridges between stringers ~27 mm.

## Part 3 — NOSE CAP (`nos`) — slide-on, friction fit
1. Skirt: bore Ø85.3 (slides over the tube OD 85), outer Ø87.7, length 14
   below the dome base; tapered LIP at the edge (Ø86.3, wall 0.5, growing
   to Ø87.7 over 8 mm). DETENT BEAD (v22): smooth internal ring, arc
   profile, inner Ø84.4 (protrudes 0.45 from the bore), at local z -2.5 —
   clicks into the tube's front groove; the bead is the AXIAL DATUM
   (dome inner shelf plane sits 3.5 above the tube rim).
2. Dome: length 48 from the tube rim, outer profile superellipse
   r(z) = 43.85 * (1 - u^3.2)^(1/3.2), u = z/48; shell 2.0 (v21 — the
   1.0 shell cracked in printing). Front-face stack unchanged (see 3).
3. Flat front face with square window opening 19 x 19 through it, and a
   square pocket 24 x 24 x 2.3 deep on the inside (2 mm acrylic pane drops
   in from inside). Face plane at 44.7 above the tube rim.
Print: skirt edge down, no supports.

## Part 4 — TAIL (`ogon`) — slide-on, carries 4 servos + cargo net
Local z: 0 = front edge (toward nose), 62 = rear end. Global 198..260.
1. Sleeve: bore Ø85.3 over the tube, outer Ø87.7, z 0..14; transition ring
   z 12.4..14 down to bore Ø83; body z 14..62: OD 85, ID 83.
   DETENT BEAD (v22): same arc-profile ring as the nose, inner Ø84.4,
   at local z 6.4 — clicks into the tube's rear groove exactly when the
   tube rim butts the transition ring (double datum agrees).
   NEW v20 smoothing: (a) mouth LIP — sleeve outer tapers to Ø86.3
   (wall 0.5) at z0, full Ø87.7 by z9; (b) boat-tail cone z 14..22 blending
   outer Ø87.7 -> Ø85 (no abrupt step behind the sleeve).
2. Cargo net at z 12.8..14.2 (payload side): center disc Ø14 + rings at
   r20 and r36 (2.8 wide) + 8 spokes 2.6 wide, all 1.4 thick, clipped to
   Ø83.6 — "luggage-net" shelf so the cushion cannot enter the servo zone.
3. Four axial servo pockets at 0/90/180/270 (servo = ES9051 class, per
   caliper: body 18.5 x 8.1, tab span 25.5, tab holes Ø2 at 23.5 spacing
   AT THE ENDS, head+drums 3.5 above tabs, shaft 4.9 from body end):
   - servo shaft axis at z = 32.9 (v19 was 27.9 — moved 5 mm aft);
     tab-plane center z = 39.3;
   - outer recess (head sits in it): 11.0 wide, floor at r 38.6, spanning
     z 18.05..55.55 — ASYMMETRIC: 5 mm longer at the front, that extra
     length is where the ramp lives;
   - body slot through the inner wall: 18.6 x 8.5 centered at z 39.3;
   - reinforcement pad under the recess floor (inside), 15 wide,
     z 16.05..57.55;
   - aerodynamic RAMP filling the recess front: from the hull at z 18.05
     sloping down to the floor, apex at z = 24.65 — it ends 0.4 BEFORE the
     front tab edge (z 25.05) and 2.1 before the front pilot-hole edge, so
     the tab seats flat and both pilots are full circles (v19 bug fix);
   - pilot holes Ø1.6, on the pocket midline at z = 27.55 and z = 51.05,
     drilled 5 mm into the pad — CUT LAST, after the ramp union.
Print: mouth (z0) down, no supports.

## Part 5 — SKELETON TRAY (`taca`) — redesigned in v22
Coordinate z0 = tube rim plane; prints floor-down on the bed.
1. Floor at the BOTTOM: thin openwork plate 1.2 (z -1.2..0), dense grid
   of 5.3 windows at 7.5 pitch; lower step Ø82.7 dips 1.2 into the tube
   bore; 45-deg cone flares to a ledge Ø84.0 (cut back from 84.6 so the
   NOSE BEAD, not the ledge, is the only axial datum), outer ring solid
   to z 0.8. NO plug ring, NO flange below (v22).
2. Battery cradle OFFSET to one side: rails (gap 12.6) at y = -15.6 and
   y = -1.0, z 0..3.4, on a SOLID floor band (no grid windows for
   y -19..1.5); four elongated 16 x 3 slots flanking the cradle
   (x -22 and +10, y -18.4 and +1.9) for a hook-and-loop (velcro) strap.
3. STRAP DOME (v23): four strap-arcs 3.6 wide, on the DIAGONALS
   (45+n*90), hugging the dome inner contour (spline nodes every 2-6 mm,
   clearance 0.3, section 3.2 radial) from the floor ALL THE WAY UP to
   z = 43 (just under the pane zone) — attachment point AT THE TOP; from
   each arc end a nearly straight drop strap descends inward to a TABLE
   CORNER. The table HANGS on these straps (keystone), nothing supports
   it from below. Supports under the arcs are accepted (the only
   supports in the part).
4. Camera table 14.8 sq at z 32.8..34.4 (LOWERED 3.5 in v22 — stale
   reference frame would have jammed the camera before the bead clicked)
   + four 5x5 corner tabs at (±8.1, ±8.1) where the drop straps land
   (straps stay >= r11.6, clearing the camera corners at ~9.9);
   four Ø2.8 pane-stop posts to z 41.1 (dome ceiling at 41.2).
5. PCB: lies flat on the north half of the grid, zip-tied through the
   windows. (The v19 PCB deck `pietro` and the v22a column are REMOVED.)

## Part 6 — REMOVED in v22
The separate PCB deck (`pietro`) is gone — too tight for the board in
practice; the PCB lies on the floor grid (see Part 5).

## Part 7 — REAR COVER (`dekiel`)
Unchanged: disc Ø85 x 1.6 + plug ring Ø82.6 x 3 (hollowed), two Ø5 holes
at ±8 for the drop-line. Print flat.

## Part 8 — FIN (`lotka`, print 4x)
Unchanged: trapezoid root 39 / tip 33 / span 80, sweep 9, thickness 2.4,
edge fillets+chamfers; hub disc; tapered bowtie horn socket (27.3 long,
5.42 -> 3.37, rounded ends R1.9, depth 1.25), hub pocket Ø6.4 x 2.6,
screw hole Ø2.2. Print flat.

## Assembly
1. Electronics on the tray, deck onto the pins; tray into the tube FRONT;
   nose cap slides over (presses camera toward the pane).
2. Cage (Part 2) into the tube from the REAR, flange end first, until its
   top band sits between the slot pairs; 2-4 zip ties through the slots.
3. Cushion into the cage from the rear, packed FORWARD (stability rule).
4. Servos into the tail pockets (2 screws each into the pilots), horns into
   fins; tail slides onto the tube rear; rear cover + drop line.

## Acceptance (mirrors `testy()` in kapsula_v20.py)
- Both pilot holes per pocket are FULL circles; tab seats flat (ramp apex
  z24.65 < tab edge z25.05).
- Both collar beads CLICK into the tube grooves (engagement: bead Ø84.4
  over tube Ø85 = 0.3/side snap, 0.2 slack at the groove floor); the
  nose bead is the axial datum for the whole camera stack.
- Cage max OD <= 79.6 (key apex 41.9 excepted); key clicks into the
  22.5-deg slot; ties clamp the top band.
- Skeleton ribs wedge in the dome at 0.3 clearance; camera front 40.9 vs
  dome ceiling 41.2 (luz 0.3) in the bead-datum frame.
- Tube stringers stay >= 8 deg from every slot; hoops end below z123.5.
- Printed mass ~229 g total -> cushion budget ~250 g at 540 g all-up.
- Stability margin >= 0.5 cal with cushion forward (v22: 0.58 / 0.45 mid);
  sink ~36 m/s; fin axis at 231 from nose tip.
