# How good are the replacement subject-detection models?

An offline measurement of Nikon's stock Z6III detectors, the replacement models in this repository ("upstream"), and three adjusted files ("ours"), scored the way the camera scores them.

**Nothing here was measured on a camera.** The models were run on a computer, and their output was scored with the camera's own score tables and thresholds read from a copy of Z6III firmware C2.01. Read the numbers as comparisons between models, not as what you will see in the viewfinder.

## The short version

| Detector | Used in | Stock | Upstream | Ours | Verdict |
| --- | --- | --- | --- | --- | --- |
| People | Auto, People | 73% found | 75% found, 60% in the dark (stock 44%) | unchanged | Keep upstream |
| Auto animal | Auto | 53% found, 81% clean | 40% found, 97% clean | 45% found, 95% clean | Ours: confidence raised a little |
| Auto vehicle | Auto | 35% found, 98% clean | 64% found, 81% clean | 36% found, 99% clean; 20% in the dark (stock 2%) | Ours: confidence lowered |
| Birds | Birds | 99% body, 82% eye, 74% clean | V3: 92% body, 90% eye, 99% clean | 95% body, 93% eye, 98% clean | Ours: V3 with confidence +0.5 |
| Animal | Animal | 39% found | 42% found, 11% in the dark (stock 1%) | unchanged | Keep upstream |
| Vehicle | Vehicle | 27% found | 42% found, 17% in the dark (stock 0.5%) | unchanged | Keep upstream |
| Airplanes | Airplanes | 71% found, 98.5% clean | 85% found, 93% clean | unchanged | Keep upstream |

"Found" is the share of photos with the subject in which the camera would accept a detection that sits on the subject. "Clean" is the share of photos *without* the subject in which the camera would accept nothing; the gap to 100% is the false-alarm rate. Figures are for good light unless stated.

Three things stand out:

1. **Upstream is a real improvement in poor light, in every detector.** Three stops under, stock finds almost nothing with the animal and vehicle detectors; upstream finds 10–50%.
2. **In Auto mode, upstream's vehicle model puts a box on about one frame in five that has no vehicle in it** (stock: one in forty). Its extra good-light finds come from firing more readily, not from seeing better. Pulling its confidence back removes the false alarms and keeps the gains in noise and low light.
3. **Nikon's stock bird model fires on a quarter of frames with no bird.** Upstream's V3 nearly eliminates that but loses small and dark birds. A small confidence increase on V3 gets most of them back and still leaves 98% of no-bird frames clean.

## How the camera decides, and why that matters

Each detector outputs boxes with a score from 0 to 1000. The camera then applies its own threshold, and that threshold depends on the Subject detection setting and on whether a subject of that kind is already being followed:

| Situation | Score needed |
| --- | --- |
| Auto: animal body or head, vehicle, not yet followed | 950 |
| Animal mode: body or head, not yet followed | 900 |
| Birds mode: body, head | 800 |
| Any eye | 801 |
| People: torso / face / head | 300 / 600 / 600 |
| Vehicle, Airplanes modes, not yet followed | 950 |
| Animal or vehicle already being followed | 800 |

Auto never runs the bird or airplane detectors. It runs the people detector plus the two Auto models (animal and vehicle), on alternate frames.

The thresholds stored next to the models (941, 981, …) are *not* what the camera uses for bodies and heads. A model tuned against those lands at the wrong operating point; that is what the adjusted files correct. They change three or four confidence values in the model's last layer and nothing else.

## Auto mode

![Auto vehicle found](charts/auto_vehicle_found.svg)
![Auto vehicle clean](charts/auto_vehicle_clean.svg)

**Why:** upstream's vehicle model is far more willing to fire. On photos with a vehicle that looks like a big win. On photos without one it accepts something in 19% of frames in good light and 27% in noise. In Auto that means the camera leaving a person or an animal for a "vehicle" that is not there. Ours lowers the model's confidence until empty frames are as clean as stock. In good light it then finds vehicles about as often as stock; in noise and darkness it still finds two to ten times as many.

![Auto animal found](charts/auto_animal_found.svg)
![Auto animal clean](charts/auto_animal_clean.svg)

**Why:** here upstream errs the other way. Against Auto's strict 950 it is too cautious and picks up fewer new animals than stock in good light. Raising its confidence slightly gives more finds than upstream in every condition while keeping false alarms well below stock in good light, noise and blur. The cost is a few more false alarms than stock in the dark, where stock is quiet mostly because it sees nothing.

![People found](charts/people_found.svg)

**Why no change:** upstream's people model is better than stock in every condition at a similar false-alarm rate (83% of empty frames clean, stock 82%). Fine-tuning it further did not beat it at an equal false-alarm rate.

## Birds mode

![Bird body](charts/bird_body.svg)
![Bird eye](charts/bird_eye.svg)
![Bird clean](charts/bird_clean.svg)

Upstream offers two bird files. Both find eyes more often than stock and fire far less on frames without a bird. V2 keeps more bodies; V3 is the quietest.

**Why ours:** V3 reports the body through one "whole bird" class, and its confidence in that class sits close to the camera's 800 threshold, so small and dark birds fall just under it. Raising five confidence values by 0.5 moves them over. The result finds bodies about as often as V2, finds eyes more often than either, and stays almost as quiet as V3.

On everyday photos (birds that are small in the frame, flocks, partly hidden birds) stock still finds a bird more often: 52% against 38% for ours and for V2, and 33% for V3. That is the price of the 98% clean rate; stock gets there by also accepting something in a quarter of frames with no bird.

## Animal, Vehicle and Airplanes modes

![Animal found](charts/animal_found.svg)
![Vehicle found](charts/vehicle_found.svg)
![Airplane found](charts/airplane_found.svg)

Upstream is ahead of stock in every condition for all three. Empty frames stay as clean as stock for Animal (88% against 86%) and Vehicle (99% against 99%). The airplane model fires more readily: 93% of empty frames clean against 98.5%, and 77% against 96% three stops under.

**Why no change:** raising or lowering upstream's confidence for these three only trades finds for false alarms along the same curve. For example, lowering the airplane model's confidence by 1.0 gives 77% found and 96% clean, still ahead of stock on finds. There is no setting that is better on both counts, so the upstream files stay as they are.

## What else was tried

- **Mixing stock and upstream weights.** A weighted average of the two is a working model, but it lands in between them on every measure.
- **Fine-tuning.** Each model was trained to give its good-light answer on darkened, noisy and blurred copies of 2,400–3,600 separate photos, with hand-drawn outlines used to silence false alarms. The tuned models found more subjects but fired more on empty frames; at an equal false-alarm rate they were level with upstream. Upstream's models are already well trained, and a short fine-tune on a few thousand photos does not improve on them.
- **Per-class and per-box-size adjustments** gave at most one or two points over one overall confidence change.

## How it was measured

- **Photos.** Public photo sets in which people have outlined every subject by hand: everyday photos (up to 400 with the subject and 400 without, per detector) and 400 bird close-ups with the eye marked. Each photo is also tested with sensor-like noise, three stops under-exposed with noise, blurred, and shrunk to a third of the frame.
- **Models.** The five accelerator detectors run in a re-implementation that matches published hardware outputs bit for bit. The two Auto detectors run in an integer re-implementation of the second processor's arithmetic.
- **Scoring.** The camera's own score curves turn each model output into a 0–1000 score; the camera's thresholds (table above) decide what is accepted. A detection counts as a hit when its centre is on the outlined subject, because the detectors report parts (eye, head, body), not whole-subject boxes.

## Limits

- The test photos are ordinary pictures resized to the detector's input. The camera feeds its detectors its own prepared image, which was not reproduced.
- For the two Auto detectors, one arithmetic constant of the second processor (the slope applied to negative values, taken as 1/8) is inferred from the structure of Nikon's files, not read from code. The upstream Auto models are sensitive to it: 10% lower and they go nearly blind, 10% higher and they fire on most frames. The adjusted Auto files are only right if 1/8 is right.
- The hit test gets easier the more boxes a model emits, so always read "found" next to "clean".
- Small groups (93 airplane photos, 46 birds in the Auto animal test) are good to about ±10–15 points; differences under about 5 points elsewhere are within chance.
- Tracking and focusing after detection are not modelled.

## Files

| File | What it is |
| --- | --- |
| `summary.json`, `charts/`, `make_charts.py` | The numbers behind the charts |
| `pcnn.py`, `runner.py`, `exact.py`, `decode.py`, `host.py` | Model file reader, fast and bit-exact runners, the camera's decoding and thresholds |
| `bench.py`, `bench_cub.py`, `rescore.py`, `analyze.py` | Test runs and scoring for the five accelerator detectors |
| `cdnn/` | Runner, decoder, tests and adjustment tool for the two Auto detectors |
| `make_adjusted.py`, `cdnn/make_adjusted_cdnn.py` | Write the adjusted files from the upstream files |
| `tnet.py`, `train.py`, `evalkit.py`, `exp_*.py` | The fine-tuning and blending experiments |
| `results/` | Raw results, compressed |

Recreate the adjusted files from the upstream ones:

```
python make_adjusted.py ../e7_weights/ipu/pcnnp_744_bird.bin ../optimized_models/ipu/PCNNP744_V3.BIN 0.5 PCNNP744_V3_CAL.BIN
python cdnn/make_adjusted_cdnn.py animal  ../optimized_models/neupro_s/QDATA_ANI.BIN QDATA_ANI_CAL.BIN 0,0,4=+0.75 0,1,4=+0.75 1,1,4=+0.25
python cdnn/make_adjusted_cdnn.py vehicle ../optimized_models/neupro_s/QDATA_VEH.BIN QDATA_VEH_CAL.BIN
```

These three commands reproduce `optimized_models/ipu/PCNNP744_V3_CAL.BIN`, `optimized_models/neupro_s/QDATA_ANI_CAL.BIN` and `optimized_models/neupro_s/QDATA_VEH_CAL.BIN` byte for byte (check with `SHA256SUMS.txt`). In this report "ours" for Birds, Auto animal (cautious) and Auto vehicle means these files.

The score tables are read from your own copy of the firmware; no firmware or Nikon model data is in this folder.

## Credits and licence

The model-stream grammar, the arithmetic rules and the bird decoder logic come from the public resource744 reproduction by WonderLantern (https://github.com/WonderLantern/e7-bird-network); the code here is an independent implementation checked against that project's published reference data.

Code in this folder: AGPL-3.0-only. The model files elsewhere in this repository are not covered by that statement.
