# Denyut - chip selection and power budget, revision 2

11 Dec 2026. Follows `concept-brief.md` in this folder and replaces its section 5.
Still a paper design: nothing is built, measured or costed.

## 1. Selected parts

"Datasheet" means I downloaded the manufacturer's datasheet and read the figure in it.
"Product page" means the figure came from a web search of the manufacturer's page and I could
not open the datasheet myself (Analog Devices refused the download).

| Function | Part | Key figures | Package | Source |
| --- | --- | --- | --- | --- |
| Bluetooth system-on-chip | Nordic nRF54L15 | idle 2.9 uA with clock and 256 KB RAM kept; CPU 2.6 mA; radio RX 3.4 mA, TX 4.8 mA at 0 dBm; 1.5 MB memory | 2.45 x 2.25 mm | product page / Nordic docs |
| Charger, regulators, fuel gauge | Nordic nPM1300 | 0.8 uA on battery, 0.37 uA ship mode, charge 32 to 800 mA, 2 bucks | 3.1 x 2.4 mm | datasheet |
| Optical front end | Analog Devices MAX86176 | 6 LED drivers, 4 photodiode inputs, under 11 uA at 25 frames/s, integration 14.6 to 117.1 us, 256-word FIFO, ECG channel on board | 2.73 x 2.71 mm | product page |
| LED | ams OSRAM SFH 7016 | green 526 nm, red 660 nm, infrared 950 nm in one part; green forward voltage 2.40 V typical, 2.80 V maximum at 20 mA | 1.85 x 1.65 x 0.6 mm | datasheet |
| Photodiodes | 4 x ams OSRAM SFH 2704 | placed around the LED | 2.0 x 1.8 x 0.6 mm | product page |
| Motion | Bosch BMI270 | accelerometer only, low power, 25 Hz: 10 uA; with gyroscope: 420 uA | 2.5 x 3.0 x 0.83 mm | datasheet |
| Skin temperature | TI TMP114 | +/-0.2 C from 20 to 50 C, 0.63 uA at 1 reading/s | 0.76 x 0.76 mm | product page |
| Storage | 1 Gbit serial flash | part not chosen | - | - |
| LED supply | boost converter to 4.5 V | part not chosen | - | - |
| Haptics | linear resonant actuator | part not chosen | - | - |

Why these:

- MAX86176 matches the brief's 3 wavelengths and 4 photodiodes, and its ECG channel means a later ECG version does not need a new front end. Alternative: TI AFE4432 (12 uA receiver, 1.8 x 1.92 mm, 4 LEDs, 3 photodiodes) is smaller, but its public datasheet is only a 10-page summary.
- nRF54L15 with nPM1300 is one vendor for radio, charging and fuel gauge. Charging at 0.5 C of a 150 mAh cell is 75 mA, inside the charger's 32 to 800 mA range.
- The gyroscope stays off by default: it costs 420 uA against 10 uA for the accelerometer alone.
- Green LEDs cannot run straight from the cell: 2.8 V forward voltage plus driver headroom is above an empty cell's voltage, hence the 4.5 V boost rail.

## 2. Power budget (battery-side current, daily average)

Use profile: heart rate at 25 samples/s all day, 1.5 h of workouts at 100 samples/s with two
green exposures, 8 h of red and infrared blood-oxygen sampling at night, phone in range 16 h.

| Load | uA | Share |
| --- | --- | --- |
| Green LED, rest and sleep | 98.0 | 31 % |
| Green LEDs, workouts | 104.5 | 34 % |
| Red and infrared LEDs, night | 34.8 | 11 % |
| Optical front end supply | 12.9 | 4 % |
| Bluetooth system-on-chip | 34.2 | 11 % |
| Motion sensor | 5.6 | 2 % |
| Skin temperature | 0.4 | 0 % |
| Regulator quiescent | 5.0 | 2 % |
| Flash | 1.0 | 0 % |
| Haptic alarm | 6.9 | 2 % |
| Status LEDs | 3.5 | 1 % |
| Cell self-discharge and protection | 5.0 | 2 % |
| Total | 311.7 | |

Capacity for 14 days at 85 % usable depth: 0.312 mA x 336 h / 0.85 = 123 mAh.
Chosen cell: 150 mAh, 22 x 16 x 4.05 mm at 400 Wh/L. That gives 17.0 days at this profile,
3 days of margin over the 14-day target.

Assumptions that carry the result (none measured):

- LED on-time 150 us per exposure (117 us integration plus settling), LED peak 20 mA at rest, 40 mA in workouts, 10 mA for red and infrared.
- Converters 85 % efficient; LED rail 4.5 V, so 1 uA of LED current costs 1.39 uA from the cell.
- Processor awake 8 ms per second at rest and 32 ms in workouts; 10 microcoulombs per radio event.
- Regulator quiescent, flash, haptics, status LEDs and self-discharge are round-number allowances.
- Front end supply scaled linearly from the 11 uA figure.

## 3. Sensitivity (150 mAh cell)

| Case | uA | Days |
| --- | --- | --- |
| Baseline | 312 | 17.0 |
| Rest LED at 40 mA (dark skin, cold, loose band) | 410 | 13.0 |
| LED on-time 250 us | 470 | 11.3 |
| Both of the above | 633 | 8.4 |
| No workouts | 206 | 25.8 |
| 3 h of workouts a day | 417 | 12.7 |
| Gyroscope on in workouts | 326 | 16.3 |
| No night blood-oxygen | 273 | 19.5 |

The LEDs are 76 % of the budget. Battery life is decided by LED current and on-time, which only
a measurement on skin can settle. The 14-day target holds at baseline and fails in the harder
optical cases, so the first hardware test is the MAX86176 evaluation kit on a bicep.

## 4. Fit checks

Updated by the CAD model (`cad/build_band.py`, 11 Dec 2026): an 8 mm haptic actuator does not fit
beside a 22 mm long cell, so the cell is now 20 x 16 x 4.45 mm (still 150 mAh). The height stack
becomes 8.75 mm of 8.9 mm, 0.15 mm spare. The figures below are the earlier paper estimate.

- Height stack: window 0.6 + gap 0.2 + optical parts 0.6 + board 0.6 + top-side parts 1.0 + cell 4.05 + swelling gap 0.3 + top shell 1.0 = 8.35 mm, inside the 8.9 mm target with 0.55 mm spare.
- Board area: the listed chips, LED and photodiodes cover about 46 mm2 of a roughly 30 x 19 mm (570 mm2) board, 8 %. Inductors, antenna keep-out and connectors will set the layout, not the chips.
- Storage for 14 days: processed data 24.2 MB plus raw data for workouts 56.7 MB = 80.9 MB, so 1 Gbit (128 MB) of flash rather than 512 Mbit.
- Open layout item: the haptic actuator has to sit beside the cell, in the roughly 8 x 19 mm strip the 22 x 16 mm cell leaves, together with the antenna. That is tight and has to be settled in CAD.

## 5. Not checked

- MAX86176 LED settling time, LED driver headroom and its current at 100 samples/s (datasheet not read).
- nPM1300 buck quiescent current in its low-power mode.
- Prices and availability of every part; the 149 USD target is still uncosted.
- Antenna performance against skin, water sealing, and band attachment: these need the CAD model.
