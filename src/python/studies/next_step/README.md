# Does one 0.1 s step predict the next?

A test of the 2015 paper's idea that movements are chains of short submovements along geodesics of the arm's
kinetic-energy metric. The rules were fixed first: [PROTOCOL.md](PROTOCOL.md). The analysis was made by
Claude, an AI model from Anthropic, with Robin T. Bye guiding the process, and has not yet been checked by the authors.

**Data:** 3D-ARM-Gaze ([Lento et al. 2024](https://doi.org/10.1038/s41597-024-03765-4)): 20 people move a
virtual bottle between targets with a free arm. 29,534 windows of 0.2 s from about 7,700 movements.

**Test:** draw each model's path through two postures 0.1 s apart, continue it, and measure how far the arm is from it 0.1 s
later. Nothing is fitted. Speed is left out, since the paper plans it separately.

![Errors of the four models](prediction.png)

## Prediction

| Model | Error, % of the distance moved | Geodesic better in |
|---|---|---|
| **Geodesic** | **25.6** (23.9 to 27.3) | |
| Straight hand path | 26.2 (24.3 to 28.0) | 12 of 20 people |
| Constant turning, no inertia | 33.6 (31.5 to 35.7) | 20 of 20 |
| Straight in joint angles | 34.5 (32.5 to 36.4) | 20 of 20 |

- **The arm's inertia shows in how it moves.** The geodesic beats both joint models in every person and in every
  variant (steps of 50 to 200 ms, halves of the movement, forearm mass, other joint angles, trunk as frame). Constant turning is
  the same calculation without inertial coupling, so the difference is due to the inertia. The arm bends the
  geodesic's way by 1.25 times the predicted amount (1.17 to 1.33).
- **The geodesic and the straight hand path are level.** The mean difference is 0.6 points (0.1 to 1.2), but
  only 12 of 20 people show it, Wilcoxon's test does not (p = 0.25), and it is gone with steps of 150 or 200 ms and in
  the second half of the movement. The two paths are much alike, but not the same: on made-up movements the
  test tells them apart by 5 points.
- **A closer look, not planned in advance** (`closer.py`): the elbow follows the geodesic (share 0.96, against −0.18
  for the straight hand model), while the wrist lies between the two (0.56 and 0.57). The model of a straight hand needs a rule for the
  elbow, and ours (its turn changes at a constant rate) is only one of many.
- **Much is left over.** Movements made up to follow a geodesic exactly, with 1 mm of noise, give an error of 8 %, not 26 %. People
  steer within 0.1 s in ways that no model here foresees.

## Timing

**No sign of a 0.1 s rhythm, but no proof against it.** The correlation of the changes in acceleration has no peak at
100 ms (−0.06, −0.07 to −0.05; 18 people, 4,169 movements without gaps). Made-up movements with a new plan every
100 ms give 0.08 to 0.35 in most cases. With small corrections, slow muscles and
time stamps that are 1 ms wrong, they give −0.03, and there regular and random plans look the same. The prediction test does not
decide it either: it comes out the same with steps of 50 ms.

## Limits

- The segments' inertia is that of Biess et al. (2011), scaled to each person's lengths. Gravity, the wrist, the
  forearm's own turning, and the acceleration of the shoulder are left out.
- The targets also fix the hand's direction, which can bend the path.
- The trackers' software filters the positions in a way that is not described.

## Run it

Download `DBAS22_DataOnline.zip` (4.7 GB) from [Zenodo](https://zenodo.org/records/11202159), then:

    python recordings.py DBAS22_DataOnline.zip
    python predict.py made-up
    python predict.py
    python closer.py
    python timing.py
    python figure.py
