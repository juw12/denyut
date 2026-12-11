# Denyut (working name) - a screenless health band, with WHOOP as the bar to beat

Status: concept brief, 11 Dec 2026. Nothing here is built or tested. Currents, cell size and
price are engineering estimates to be checked against datasheets and a costed BOM.

## 1. What WHOOP is today (the bar to beat)

| Item | WHOOP 5.0 / MG |
| --- | --- |
| Pod size | 34.7 x 24 x 10.6 mm |
| Weight | about 26.5 g (5.0), 27.3 g (MG) |
| Battery | 14+ days, slide-on battery pack (wired on One, wireless on Peak and Life) |
| Water | IP68, 10 m |
| Sensors | PPG, skin temperature, accelerometer; MG adds ECG in the clasp |
| Display, GPS | none |
| Price | hardware bundled in membership: One 199, Peak 239, Life 359 USD per year |

Sources: Tom's Guide, Live Science, Wareable, The Verge, Android Police reviews (2025-2026).

## 2. Where WHOOP is weak (from reviews)

1. Recurring cost: 597 to 717 USD over three years on One or Peak, and the band stops being useful when the membership ends.
2. Heart rate under-reads during strength training and other high-motion wrist work.
3. The clasp is fiddly.
4. The battery pack is proprietary, easy to lose, and the wireless one is tier-locked.
5. No glanceable feedback at all (no display), no GPS.
6. Data lives in WHOOP's app; the hardware does nothing without it.

The no-subscription gap is already being filled: Amazfit Helio Strap (about 100 USD, about 10 days,
20 g), Polar Loop (about 200 USD, about 8 days), Garmin Index Sleep Monitor (about 170 USD).
So "no subscription" alone is not enough. Denyut has to win on accuracy and openness as well.

## 3. Product definition

| Requirement | Target | Beats WHOOP on |
| --- | --- | --- |
| Price | 149 USD once, no membership (estimate, needs BOM) | cost: 149 vs 597+ USD over 3 years |
| Pod envelope | 34 x 23 x 8.9 mm | 1.7 mm thinner |
| Weight with band | 20 g or less | about 25 % lighter |
| Battery life | 14 days at continuous 25 Hz heart rate | parity |
| Charging | 2-pin magnetic pogo puck on USB-C, same puck for every buyer; optional slide-on pack | no tier lock |
| Wear position | bicep band first, wrist band second, same pod | accuracy in strength work |
| Optical sensor | green + red + infrared LEDs, 4 photodiodes around the emitters | motion rejection, SpO2 |
| Glance feedback | 5 hidden LEDs under the top shell (battery, recovery band, charging) + haptic | "no display" complaint |
| Data | standard Bluetooth Heart Rate Service broadcast, FIT and CSV export, documented raw-data protocol | openness |
| Storage | 14 days on-device without a phone | parity |
| Water | IP68, 10 m | parity |
| Band attach | slide-through band with one hook-and-loop closure, no clasp mechanism | clasp complaint |

Left out of version 1 on purpose: ECG, blood pressure and atrial fibrillation alerts. They are
medical claims that need regulatory clearance and would decide the schedule, not the engineering.

## 4. Architecture

- Bottom shell: sensor window (optical-grade, with light barriers between emitters and photodiodes), skin temperature contact, 2 charge contacts.
- Main board: Bluetooth Low Energy system-on-chip as sensor hub, optical front end, 6-axis IMU, flash, PMIC with fuel gauge.
- Battery: single pouch cell above the board.
- Top shell: light-pipe for 5 status LEDs, linear haptic actuator beside the cell.
- Band: woven elastic, pod snaps into a moulded cradle so the same pod moves between bicep and wrist bands.

## 5. Sizing checks

Superseded on 11 Dec 2026 by `electronics-selection.md` in this folder: chosen chips,
312 microamps average, 150 mAh cell, 17 days at the baseline profile.

Average current (estimates, microamps): optical front end and LEDs 230, system-on-chip 60, IMU 20,
skin temperature 1, PMIC, flash, haptics and status LEDs 25. Total 336 microamps = 0.336 mA.

Required capacity for 14 days, with 85 % usable depth of discharge and 90 % regulator efficiency:

    0.336 mA x 24 h x 14 / (0.85 x 0.90) = 148 mAh

Cell energy 148 mAh x 3.8 V = 0.56 Wh. At a conservative 400 Wh/L for a small pouch cell that is
1.40 cm3, for example 22 x 16 x 4.0 mm. The pod's bounding box is 34 x 23 x 8.9 mm = 6.96 cm3,
so the cell takes about 20 % of it. That leaves 4.9 mm of height for both shells, the board,
the optical stack and the top light-pipe: tight but workable, and the reason the height target is
8.9 mm rather than 8 mm.

The optical front end is 68 % of the power budget. Battery life depends on that one number, so
the first hardware test is measuring it on an evaluation board.

## 6. Risks

1. Accuracy is the claim that carries the product and it is unproven. It needs a validation run against a chest strap across lifting, running and sleep.
2. The 230 microamp optical figure may not hold at the signal quality lifting needs; if it doubles, battery life falls to about 8 days or the cell grows by about 2.7 mm.
3. 149 USD with no subscription means the app and algorithms are paid for by hardware margin alone.
4. Recovery, strain and sleep scores are WHOOP's real moat. Matching them is software work, larger than the hardware.

## 7. Next steps

1. Pick the optical front end and system-on-chip from datasheets and redo section 5 with real numbers. Done on 11 Dec 2026: `electronics-selection.md`.
2. Model the pod, cradle and charge puck in CAD. Pod and cradle done on 11 Dec 2026 as a script (`../cad/build_band.py`); the charge puck is not modelled.
3. Schematic and board layout. Not started.
4. Breadboard the sensor chain on evaluation kits and log against a chest strap.
