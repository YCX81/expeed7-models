# How good are the replacement subject-detection models?

An offline measurement of Nikon's stock Z6III detectors, the replacement models in this repository ("upstream"), and three adjusted files ("ours"), scored the way the camera scores them.

**Nothing here was measured on a camera.** The models were run on a computer, and their output was scored with the camera's own score tables and thresholds read from a copy of Z6III firmware C2.01. Read the numbers as comparisons between models, not as what you will see in the viewfinder.

## The short version

| Detector | Used in | Stock | Upstream | Ours | Verdict |
| --- | --- | --- | --- | --- | --- |
| People | Auto, People | 73% found | 75% found, 60% in the dark (stock 44%) | unchanged | Keep upstream |
| Auto animal | Auto; Animal (stills, AF held) | 53% found, 81% clean | 40% found, 97% clean | 43% found, 96% clean | Ours: small box sizes raised, one large size lowered (modest gain) |
| Auto vehicle | Auto | 35% found, 98% clean | 64% found, 81% clean | 36% found, 99% clean; 20% in the dark (stock 2%) | Ours: confidence lowered |
| Birds | Birds | 99% body, 82% eye, 74% clean | V3: 92% body, 90% eye, 99% clean | 94% body, 93% eye, 96% clean | Ours: V3 with confidence raised per box size |
| Animal | Animal | 39% found | 42% found, 11% in the dark (stock 1%) | unchanged | Keep upstream |
| Vehicle | Vehicle; Auto in video | 27% found | 42% found, 17% in the dark (stock 0.5%) | 48% found, 24% in the dark | Ours (optional): largest box size raised |
| Airplanes | Airplanes | 71% found, 98.5% clean | 85% found, 93% clean | unchanged | Keep upstream |

"Found" is the share of photos with the subject in which the camera would accept a detection that sits on the subject. "Clean" is the share of photos *without* the subject in which the camera would accept nothing; the gap to 100% is the false-alarm rate. Figures are for good light unless stated.

Three things stand out:

1. **Upstream is a real improvement in poor light, in every detector.** Three stops under, stock finds almost nothing with the animal and vehicle detectors; upstream finds 10–50%.
2. **In Auto mode, upstream's vehicle model puts a box on about one frame in five that has no vehicle in it** (stock: one in forty). Its extra good-light finds come from firing more readily, not from seeing better. Pulling its confidence back removes the false alarms and keeps the gains in noise and low light.
3. **Nikon's stock bird model fires on a quarter of frames with no bird.** Upstream's V3 nearly eliminates that but loses small and dark birds. A small confidence increase on V3 gets most of them back and still leaves 96% of no-bird frames clean (90% while AF is active, when the camera lowers its thresholds).

## Update: more camera states (bird and Auto animal files revised)

After the first version of this report, three more things about how the camera scores detections came to light. The first was traced by the author of the replacement models on Z8 C3.11 and agrees with a static reading of Z6III C2.01; the other two are from the Z6III reading. None is checked on a camera.

1. **Birds mode lowers its thresholds while AF is active** (half-press or AF-ON held): bird body 600 and whole bird 400 instead of 800; head and eyes unchanged. The state is latched. One focus mode is excluded: full-time AF (AF-F). The first Z8 trace labelled focus mode value 4 as manual focus, but static readings of both Z6III C2.01 and Z8 C3.11 give 0 = MF, 1 = AF-S, 2 = AF-C, 4 = AF-F: the remote-control value table translates 4 to the AF-F code on both bodies, the photo focus-mode menu sets 1 / 2 / 0 and the movie menu 1 / 2 / 4 / 0, the firmware's mode-name text runs MF, AF-S, AF-C, AF-A, AF-F for values 0 to 4, and mode 4 keeps AF running with nothing held. So in video AF-F the Birds thresholds stay at 800, and the lowered ones apply only while AF is held in AF-S or AF-C, in stills and video alike. A camera test (Birds, video, AF-F against AF-C with AF held) would confirm it.
2. **Starting to follow something new needs more than being accepted.** In that Birds state a new track needs a body above 700 or a head above 800, and the whole-bird class cannot start one. For people with nothing followed yet: torso above 900, face or head above 800.
3. **Which detector runs depends on stills or video.** The two Auto-mode files never run in video; there Auto rotates the People, Animal and Vehicle detectors and scores them at Auto's 950. In stills with AF held, the Auto animal file also serves Animal mode (thresholds 900 for animal body and head, 800 for bird body and head) and the Auto vehicle file serves Vehicle mode (950, same as Auto).

The first bird file here (V3 with +0.5 on all five box sizes) was tuned without the first two points, and the first Auto animal file without the third. Both were re-searched and replaced. Figures below are percent of photos, averaged over the five photo versions.

**Birds** (`PCNNP744_V3_CAL.BIN`: presence +0.75, +0.25 on the two fine box sizes, +0.25, 0, 0 on the three coarse ones)

| File | Eye found | Bird found | No-bird frames clean, AF idle | AF active: nothing that could start a track | AF active: no box at all |
| --- | --- | --- | --- | --- | --- |
| Stock | 51.5 | 93.6 | 51.3 | 51.7 | 36.9 |
| Upstream V2 | 72.3 | 86.0 | 93.1 | 86.2 | 74.2 |
| Upstream V3 | 68.3 | 80.4 | 98.8 | 97.1 | 94.9 |
| First version (V3 +0.5 everywhere) | 74.9 | 86.8 | 96.4 | 91.1 | 81.2 |
| **Ours** (per box size) | 77.2 | 85.3 | 95.7 | 95.3 | 90.3 |

![Bird clean, AF active](charts/bird_clean_af.svg)
![Bird clean, AF active, track start](charts/bird_clean_af_start.svg)

What the search showed: shifting the per-part scores (body, head, eye classes) changes almost nothing, because V3 is already sure which part it sees. Only the presence value matters, and there is one per box size. The smallest size is in effect the eye detector, the next the head, the three coarse ones bodies. False alarms that can start a track come almost entirely from body-sized boxes, so the eye size can be raised a lot and the large body sizes are left alone. The first version's claim of being "almost as quiet as V3" did not hold with AF active (81% against 95%); the revised file is at 90% and finds more eyes. Plain V3 remains the quietest choice.

The "could start a track" column assumes eye boxes cannot start a track. That is not settled. If they can (eye above 800), the column reads: stock 51.6, V2 85.2, V3 96.8, first version 90.2, ours 92.8 (`results/state-survey/eye_start_*.json.gz`).

**Auto animal** (`QDATA_ANI_CAL.BIN`: objectness +0.75, +0.75 on the fine anchors, −0.25 on the first coarse anchor)

| File | Auto (950): found / clean | Lower thresholds (900 / 800): found / clean |
| --- | --- | --- |
| Stock | 31.0 / 81.8 | 43.5 / 66.1 |
| Upstream | 26.4 / 95.3 | 69.1 / 49.4 |
| First version (+0.75, +0.75, 0, +0.25) | 34.1 / 90.9 | 73.8 / 42.0 |
| **Ours** | 31.4 / 91.8 | 66.3 / 54.0 |

![Auto animal, lower thresholds, found](charts/auto_animal_low_found.svg)
![Auto animal, lower thresholds, clean](charts/auto_animal_low_clean.svg)

At the lower thresholds most false alarms come from one coarse anchor. Lowering it a little while keeping the fine anchors raised gives a file that finds more than upstream in Auto and is somewhat cleaner than upstream at the lower thresholds. The gain is modest; upstream unchanged is a reasonable choice too. A quieter variant (+0.5, +0.5, −0.25, 0) measured 28.1 / 93.9 and 63.3 / 60.5.

**Vehicle and Animal accelerator models** (`PCNNP750_CAL.BIN`: presence 0, −0.5 on the fine box sizes, 0, +1.0 on the coarse ones)

In video and in stills with no AF button held, Auto, Animal and Vehicle run the accelerator models, so the same per-box-size search was run on 740, 750 and 754 at every state that scores them.

| Vehicle model (950 in Vehicle and in Auto) | All five versions | Good light | 3 stops under | Small |
| --- | --- | --- | --- | --- |
| Stock | 11.8 / 99.3 | 27.2 / 99.2 | 0.5 / 100 | 6.5 / 99.0 |
| Upstream | 26.2 / 97.7 | 42.2 / 99.0 | 16.9 / 97.0 | 16.7 / 98.8 |
| **Ours** | 30.7 / 97.2 | 47.6 / 98.2 | 23.7 / 97.5 | 14.5 / 99.2 |

![Vehicle clean](charts/vehicle_clean.svg)

Vehicles that fill much of the frame score just under 950 with the upstream file; raising only the largest box size moves them over at almost no cost in false alarms, and lowering the second fine size pays that cost back. The gain holds on both halves of the photos (found +5.4 and +3.4, clean −0.6 and −0.3). Costs: small vehicles 14.5 against 16.7, blurred no-vehicle frames 95.8 against 98.2 clean. Largest size +1.5 instead gives 35.1 / 94.7.

For the animal model (740) no setting was better on both counts across its states (Auto 950: upstream 16.8 / 94.5; Animal 900 / 800: 25.3 / 89.2); changes trade finds for false alarms about one for one. For the airplane model (754, 93 photos with an airplane) the best candidates gained under 2 points on one half of the photos and nothing on the other. Both stay as upstream ships them.

**Unchanged by this:** Auto vehicle (same threshold in Auto and Vehicle modes; the followed state scores within a point for all three files). People: at the track-start gate upstream's good-light lead over stock shrinks to a point (66% against 65% found) and its low-light lead holds (45% against 31% three stops under). The Animal and Vehicle accelerator models at Auto's 950 (video): level with stock in good light, well ahead in the dark.

Code and raw results for this section: `exp_pcnn_search.py`, `exp_bird_search.py`, `make_adjusted_anchor.py`, `cdnn/states_animal.py`, `cdnn/states_animal_grid.py`, `results/state-survey/`. The sections below are the original report; its bird and Auto animal charts now show the revised files in the idle / Auto state.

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

Auto never runs the bird or airplane detectors. In stills with AF held it runs the people detector plus the two Auto models (animal and vehicle), on alternate frames; in video it rotates the people, animal and vehicle accelerator models instead (see the update section).

The thresholds stored next to the models (941, 981, …) are *not* what the camera uses for bodies and heads. A model tuned against those lands at the wrong operating point; that is what the adjusted files correct. They change three or four confidence values in the model's last layer and nothing else.

## Auto mode

![Auto vehicle found](charts/auto_vehicle_found.svg)
![Auto vehicle clean](charts/auto_vehicle_clean.svg)

**Why:** upstream's vehicle model is far more willing to fire. On photos with a vehicle that looks like a big win. On photos without one it accepts something in 19% of frames in good light and 27% in noise. In Auto that means the camera leaving a person or an animal for a "vehicle" that is not there. Ours lowers the model's confidence until empty frames are as clean as stock. In good light it then finds vehicles about as often as stock; in noise and darkness it still finds two to ten times as many.

![Auto animal found](charts/auto_animal_found.svg)
![Auto animal clean](charts/auto_animal_clean.svg)

**Why:** here upstream errs the other way. Against Auto's strict 950 it is too cautious and picks up fewer new animals than stock in good light. Raising its confidence on the small box sizes gives more finds than upstream in every condition while keeping false alarms well below stock in good light, noise and blur. The cost is a few more false alarms than stock in the dark, where stock is quiet mostly because it sees nothing.

![People found](charts/people_found.svg)

**Why no change:** upstream's people model is better than stock in every condition at a similar false-alarm rate (83% of empty frames clean, stock 82%). Fine-tuning it further did not beat it at an equal false-alarm rate.

## Birds mode

![Bird body](charts/bird_body.svg)
![Bird eye](charts/bird_eye.svg)
![Bird clean](charts/bird_clean.svg)

Upstream offers two bird files. Both find eyes more often than stock and fire far less on frames without a bird. V2 keeps more bodies; V3 is the quietest.

**Why ours:** V3's confidence sits close to the camera's 800 threshold, so small and dark birds and their eyes fall just under it. Raising the confidence of the eye-sized boxes by 0.75 and of the head-sized and smallest body-sized boxes by 0.25 moves many of them over. The result finds bodies about as often as V2, finds eyes more often than either, and sits between V2 and V3 for quietness (see the update section for the AF-active state).

On everyday photos (birds that are small in the frame, flocks, partly hidden birds) stock still finds a bird more often: 52% against 38% for ours and for V2, and 33% for V3. That is the price of the 96% clean rate; stock gets there by also accepting something in a quarter of frames with no bird.

## Animal, Vehicle and Airplanes modes

![Animal found](charts/animal_found.svg)
![Vehicle found](charts/vehicle_found.svg)
![Airplane found](charts/airplane_found.svg)

Upstream is ahead of stock in every condition for all three. Empty frames stay as clean as stock for Animal (88% against 86%) and Vehicle (99% against 99%). The airplane model fires more readily: 93% of empty frames clean against 98.5%, and 77% against 96% three stops under.

**Why no overall change:** raising or lowering upstream's overall confidence for these three only trades finds for false alarms along the same curve. (A later per-box-size search found one exception, the vehicle model's largest box size; see the update section.) For example, lowering the airplane model's confidence by 1.0 gives 77% found and 96% clean, still ahead of stock on finds. There is no setting that is better on both counts, so the upstream files stay as they are.

## What else was tried

- **Mixing stock and upstream weights.** A weighted average of the two is a working model, but it lands in between them on every measure.
- **Fine-tuning.** Each model was trained to give its good-light answer on darkened, noisy and blurred copies of 2,400–3,600 separate photos, with hand-drawn outlines used to silence false alarms. The tuned models found more subjects but fired more on empty frames; at an equal false-alarm rate they were level with upstream. Upstream's models are already well trained, and a short fine-tune on a few thousand photos does not improve on them.
- **Per-class adjustments** gave at most one or two points over one overall confidence change. Per-box-size adjustments did the same when judged at one camera state only; judged across the states in the update section they are what the revised bird and Auto animal files use.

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
| `make_adjusted.py`, `make_adjusted_anchor.py`, `cdnn/make_adjusted_cdnn.py` | Write the adjusted files from the upstream files |
| `exp_bird_search.py`, `exp_pcnn_search.py`, `cdnn/states_animal.py`, `cdnn/states_animal_grid.py` | The searches behind the update section |
| `tnet.py`, `train.py`, `evalkit.py`, `exp_*.py` | The fine-tuning and blending experiments |
| `results/` | Raw results, compressed |

Recreate the adjusted files from the upstream ones:

```
python make_adjusted_anchor.py ../e7_weights/ipu/pcnnp_744_bird.bin ../optimized_models/ipu/PCNNP744_V3.BIN PCNNP744_V3_CAL.BIN 0.75 0.25 0.25 0 0
E7_FIELDS=13 python make_adjusted_anchor.py ../e7_weights/ipu/pcnnp_750_vehicle.bin ../optimized_models/ipu/PCNNP750.BIN PCNNP750_CAL.BIN 0 -0.5 0 1.0
python cdnn/make_adjusted_cdnn.py animal  ../optimized_models/neupro_s/QDATA_ANI.BIN QDATA_ANI_CAL.BIN 0,0,4=+0.75 0,1,4=+0.75 1,0,4=-0.25
python cdnn/make_adjusted_cdnn.py vehicle ../optimized_models/neupro_s/QDATA_VEH.BIN QDATA_VEH_CAL.BIN
```

These four commands reproduce `optimized_models/ipu/PCNNP744_V3_CAL.BIN`, `optimized_models/ipu/PCNNP750_CAL.BIN`, `optimized_models/neupro_s/QDATA_ANI_CAL.BIN` and `optimized_models/neupro_s/QDATA_VEH_CAL.BIN` byte for byte (check with `SHA256SUMS.txt`). In this report "ours" for Birds, Vehicle, Auto animal and Auto vehicle means these files.

The score tables are read from your own copy of the firmware; no firmware or Nikon model data is in this folder.

## Credits and licence

The model-stream grammar, the arithmetic rules and the bird decoder logic come from the public resource744 reproduction by WonderLantern (https://github.com/WonderLantern/e7-bird-network); the code here is an independent implementation checked against that project's published reference data.

Code in this folder: AGPL-3.0-only. The model files elsewhere in this repository are not covered by that statement.
