# Thrum CAD

Parametric model of the Thrum pod, its internal parts and the band cradle, built the way the
pocket pet shell was built (juw12/pocket-pet, `clink/cad/build_pet.py`): one Python script
on OpenCascade, every dimension in `PARAMS`, automatic checks, STEP and STL out.

## Run

    pip install cadquery-ocp-novtk numpy matplotlib   # checked with cadquery-ocp-novtk 8.0.1.1
    PY=python
    $PY build_band.py      # model + 26 checks -> out/*.step, out/*_print.stl, out/check_report.json, out/form3_print_plan.json
    $PY verify_band.py     # breaks the model on purpose and resizes it -> out/verify_report.json
    $PY check_stl.py       # print files closed, one piece, right volume -> out/stl_report.json
    $PY render_views.py    # out/thrum_*.png

On another computer: `pip install cadquery-ocp-novtk numpy matplotlib`.

## What is modelled

- Bottom shell: a shallow tray. Floor with the sensor boss, window pocket, one floor opening per
  optical part (the floor between them is the light barrier), three pin holes, a rebate round the
  bottom edge, and the tongue of the joint.
- Top shell: a deep cap, 1.0 mm top with a 1.5 mm edge radius, thinned to 0.35 mm over the 5
  status LEDs. It is 0.4 mm narrower above 3.8 mm: that step is the shoulder the cradle bears on.
  Step-lap joint to the tray at 2.4 mm, hidden by the cradle.
- Cradle: the pod goes in from the skin side. A flange all round sits on the pod's shoulder, so
  band tension presses the sensor into the skin through a solid stop. Two spring fingers with a
  bead hold the pod when the band is off. Two slots for a 20 mm band.
- Purchased parts as blocks at their datasheet sizes: window, LED, 4 photodiodes, board, chips,
  150 mAh cell (20 x 16 x 4.45 mm), 8 mm haptic actuator, pins, light pipes.

## Printing on a Formlabs Form 3+

The three `out/*_print.stl` files are made for it. `build_band.py` checks them against Formlabs'
Form 3 design rules (wall 0.2 mm, hole 0.5 mm; this model keeps walls at 0.3 mm or more):
thinnest wall 0.35 mm, smallest opening 0.6 mm, fits 0.10 to 0.15 mm per side, no sealed voids.
`out/form3_print_plan.json` says what to set in PreForm: Grey V4, 0.05 mm layers, X rotation 145
(inside towards the build platform, tilted 35 degrees), automatic supports with 0.4 mm
touchpoints kept off the joint, the shoulder, the window pocket and the beads.

Not Rigid 10K for the cradle: its spring fingers bend 2.0 %, and Rigid 10K breaks at about 1 %.
PreForm 3.66 was run on these files on 12 Dec 2026 (`out/resin_job.json`): Grey V4.1 (the only Grey
it offers for the Form 3+), 0.05 mm, X 145, automatic supports with 0.4 mm touchpoints. All four
checks pass, 3 h 20 min, 16.83 mL with supports and rafts (models 3.29 mL), 453 touchpoints.
The touchpoints sit along the open rims (joint tongue, skirt edge) and inside; they were not
moved by hand. Nothing was sent to the printer.

Axes: X length, Y width, Z up from the skin; Z = 0 is the skin face of the window.

## Not modelled, not decided

- The cradle and pod are flat; nothing is curved to an arm.
- One window covers the LED and the photodiodes, so light can leak through the glass from one to
  the other. It needs a printed barrier on the glass or separate windows.
- Pin sealing, window sealing, water tightness of the joint.
- Charge puck and its magnets. Bottom contacts mean charging off the arm.
- Carrier for the light pipes, frame that holds the cell off the parts under it.
- Draft angles and gate positions for moulding. The STL files are for a resin-printed fit model.
- Sizes marked ASSUMED in `build_band.py`: haptic actuator thickness, antenna, flash, inductors.
- Nothing has been printed or built.
