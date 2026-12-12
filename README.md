# Thrum (working name)

A design for a health band with no screen: a pod of 34.0 x 23.0 x 8.9 mm that reads heart rate, blood oxygen,
skin temperature and motion, worn on the upper arm first and on the wrist second, with no membership. The bar it
is drawn against is WHOOP 5.0 (pod 34.7 x 24 x 10.6 mm, about 26.5 g, 14+ days, sold with a yearly membership).

A design only: nothing has been built, printed, measured or priced. What is here is a concept brief, a chip
selection with a power budget, and a CAD model of the pod and its band cradle that checks itself.

![The pod in its band cradle](cad/out/thrum_top.png)

![Exploded view of the pod and the cradle](cad/out/thrum_exploded.png)

Thrum is a working name: a low, steady beat, like a pulse. A search on 11 Dec 2026 (through a search tool) found
no fitness band or heart-rate wearable called Thrum; there is a relationship app of that name in development
that reads data from wearables. That was a look, not a clearance. It was called Denyut until that day.

## Read this first: what is not proven

- **Never built.** No part has been bought, no board is drawn, nothing is soldered, nothing is printed.
- **Accuracy is unproven, and it is the claim the product rests on.** Reading heart rate better than a wrist
  band during strength work needs a run against a chest strap across lifting, running and sleep. None exists.
- **Battery life is a paper figure.** 17.0 days at the baseline profile from a 150 mAh cell, from datasheet and
  product-page currents and assumed LED timing. The LEDs are 76 % of the budget: with the rest LED at 40 mA it
  is 13.0 days, with a 250 us on-time as well it is 8.4 days. Only a measurement on skin settles it.
- **One datasheet was not read.** The optical front end's figures (MAX86176) are from its product page; the
  manufacturer's site refused the datasheet download.
- **The price is uncosted.** 149 USD once is a target. No part has been priced.
- **Through PreForm, not printed.** On 12 Dec 2026 PreForm 3.66 took the three print files for the Form 3+ in
  Grey V4.1 at 0.05 mm with automatic supports: its four checks pass, 3 h 20 min, 16.83 mL with supports and
  rafts (`cad/out/resin_job.json`). The 453 touchpoints were not moved by hand and run along the rims that must
  mate, so those marks need sanding flush before the shells close. Nothing has been printed.
- **The model is a fit model.** The pod and cradle are flat, not curved to an arm. One window covers the LED
  and the photodiodes, so light can leak through the glass from one to the other. Sealing, the charge puck and
  moulding draft are not modelled. Sizes marked ASSUMED in `cad/build_band.py` are guesses.
- **No firmware, no app, no scores.** Recovery, strain and sleep scores are software work larger than the
  hardware, and none of it is started.
- **Not a medical device.** ECG, blood pressure and rhythm alerts are left out on purpose: they are medical
  claims that need regulatory clearance.
- **Not for sale.** A Bluetooth product may not be sold in Indonesia without a radio certificate (SDPPI).
  This one has none. Nothing here is an offer.

## What it is meant to be

Targets from `docs/concept-brief.md`. Every row is a target, not a result.

| | Target | WHOOP 5.0 / MG, as read in reviews (2025-2026) |
|---|---|---|
| Price | 149 USD once, no membership | membership 199, 239 or 359 USD per year |
| Pod | 34 x 23 x 8.9 mm | 34.7 x 24 x 10.6 mm |
| Weight with band | 20 g or less | about 26.5 g |
| Battery | 14 days at 25 heart-rate samples a second | 14+ days |
| Where it is worn | upper arm first, wrist second, same pod | |
| Optical sensor | green, red and infrared LED with 4 photodiodes round it | |
| A glance | 5 status LEDs under the top shell, and a buzz | no display |
| Data | standard Bluetooth heart rate broadcast, FIT and CSV export | lives in its app |

Bands with no membership are already sold (Amazfit Helio Strap, Polar Loop, Garmin Index Sleep Monitor), so
"no subscription" is not what would set this apart. Accuracy and open data would have to.

## The parts chosen

From `docs/electronics-selection.md`, which says for each figure whether it was read in the datasheet or on a
product page.

| Function | Part |
|---|---|
| Bluetooth system-on-chip | Nordic nRF54L15 |
| Charger, regulators, fuel gauge | Nordic nPM1300 |
| Optical front end | Analog Devices MAX86176 |
| LED (green, red, infrared) | ams OSRAM SFH 7016 |
| Photodiodes | 4 x ams OSRAM SFH 2704 |
| Motion | Bosch BMI270, gyroscope off by default |
| Skin temperature | TI TMP114 |
| Flash (1 Gbit), boost converter, haptic actuator | not chosen |

Power budget: 312 uA daily average, 123 mAh needed for 14 days, 150 mAh cell chosen.

## The CAD model

`cad/build_band.py` is one Python script on OpenCascade. Every dimension is in `PARAMS`; it builds the bottom
shell, the top shell, the band cradle and the purchased parts as blocks, checks the result and writes STEP
and STL files.

| What is checked | Result | Where |
|---|---|---|
| The model as designed | 26 of 26 checks pass: valid single bodies, zero interference, clearances, optics, height stack 8.75 of 8.9 mm, 14.9 g with an assumed 6 g band, and 6 checks against Formlabs' Form 3 design rules | `cad/out/check_report.json` |
| The checks can fail | 14 of 14: 11 models broken on purpose each fail the right check, and a pod resized to 36 x 24 x 9.4 mm rebuilds and passes | `cad/out/verify_report.json` |
| The print files | 3 of 3 closed, one piece each, volume within 0.7 % of the CAD (3.25 mL together) | `cad/out/stl_report.json` |

How the pod stays on: it goes into the cradle from the skin side, and a flange all round the cradle sits on a
shoulder of the pod, so band tension presses the sensor into the skin through a solid stop. Two spring
fingers with a bead only hold the pod when the band is off.

Run it:

    pip install cadquery-ocp-novtk numpy matplotlib
    cd cad
    python build_band.py      # model and checks
    python verify_band.py     # breaks the model on purpose, resizes it
    python check_stl.py       # print files
    python render_views.py    # pictures

`cad/README.md` says what is modelled, how to set the parts up for the printer, and what is left out.

## What is in here

| Path | What |
|---|---|
| `docs/concept-brief.md` | What the band is for, the targets, the risks |
| `docs/electronics-selection.md` | Chips, power budget, sensitivity, fit checks |
| `cad/` | The script that builds and checks the model, its checks, and `cad/out/` with 4 STEP files, 3 STL files for printing, 4 pictures and the reports |

## Next

1. Measure LED current and on-time on a MAX86176 evaluation kit on an upper arm: it decides battery life.
2. Print a fit model. PreForm has passed the three files (`cad/out/resin_job.json`).
3. Choose the flash, the boost converter and the haptic actuator, and price every part.
4. Schematic and board layout.

## Licence

MIT, see `LICENSE`. WHOOP, Amazfit, Polar and Garmin are trademarks of their owners; this project has no
connection to them.
