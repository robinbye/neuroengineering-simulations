# Do people reach along geodesics?

The theory says that a movement that needs no extra muscular work follows a geodesic
of the arm's kinetic-energy metric. This study asks whether recorded hand paths
look like such geodesics, or are described as well by something simpler. The
rules were written down before any model was compared with a recording, in
[PROTOCOL.md](PROTOCOL.md), which also lists what changed later.

## Result

**Partly.** Geodesics predict that hand paths bend, and which way. With measured joint
angles, or with a heavy object that people both see and feel, a geodesic describes
the path clearly better than a straight hand path. With measured joint angles it is not
clearly better than a straight line in the joint angles, and people bend more than
the geodesic. In short reaches in front of the body, geodesic and straight hand path are level.

![Comparison](comparison.png)

Error is the average distance between the recorded path and the model, in per cent
of the length of the reach. Lower is better.

| | People | Movements used | Geodesic | Straight in joint angles | Straight hand path |
|---|---|---|---|---|---|
| Pointing, joint angles measured | 17 | 996 | **4.8** | 5.6 | 7.1 |
| Free reaches, shoulder unknown | 20 | 18,645 | 1.32 | 1.64 | 1.33 |
| Heavy object, seen and felt | 8 | 3,706 | **6.5** | 8.6 | 8.0 |
| Heavy object, felt but not seen | 8 | 3,761 | 8.6 | 12.0 | **4.5** |
| Point mass (a control) | 8 | 3,814 | 8.9 | 12.5 | **4.1** |

Movements used are from all ten practice blocks; the errors for the objects are from
blocks 6 to 10. The object models have nothing to adjust. For the free reaches,
the geodesic and the joint line may each choose a shoulder and an arm size.

* **Pointing, joint angles measured** (data set C, 61 cm on average, in three
  dimensions). This was added to settle what the unknown shoulder left open, and no model
  is fitted. The geodesic beats the straight hand path by 2.2 points (95 % interval 1.7
  to 2.8; 16 of 17 people), and still does with every other inertia and joint zero that was
  tried (figure below). Against the joint line it is ahead by 0.7, which is not
  certain (interval -0.2 to 1.7; 10 of 17). The paths bend 1.4 times as much as the
  geodesic (1.2 to 1.7). For the elbow's path the two are close (1.27 and 1.19).
* **Heavy object, seen and felt.** The geodesic beats the straight hand path by 1.5
  points (95 % interval 0.4 to 2.6; 7 of 8 people) and the joint line by 2.1 (1.3 to
  2.7; 8 of 8). The paths have 0.70 of the geodesic's bend (0.55 to 0.88). This
  is learned: 0.26 in the first block, 0.78 in the last.
* **Same object, not seen.** People feel the same inertia but see only a dot. They
  move almost straight (0.14 of the bend), so inertia alone does not produce the
  geodesic.
* **Point mass.** It has no preferred curve: its own geodesics are straight lines, and
  the paths are nearly straight. It is scored here against the heavy object's geodesics, as a
  control.
* **Free reaches.** Geodesic and straight line are level (difference -0.01, interval
  -0.13 to 0.09; 9 of 20 people). The geodesic does beat the joint line (18 of
  20). The paths bend 0.43 of the geodesic's way (0.28 to 0.58), but only if the
  shoulder is chosen to suit them. With the targets to the left of the right
  shoulder (100 degrees or more in panel d), as when they are in front of the
  body, the average bend mostly goes slightly the *other* way.

![Pointing with measured joint angles](comparison_c.png)

### Two tests that need no body measurements

* A geodesic is the same line in both directions. Recorded paths out and back
  differ by 0.84 % of the reach in free reaches, against 0.30 % by chance, and by
  3.9 % against 0.9 % with the heavy object. So no geodesic model of this kind can be the full account.
* A geodesic does not depend on speed. Slow and fast free reaches differ by 0.53 %,
  against 0.28 % by chance.

### How far to trust it

* The method can tell the models apart. In simulated people who follow one model
  exactly, with each person's real variability added, the true model won for
  every one of the 61 people.
* Making the forearm half or twice as heavy leaves the free-reach result unchanged
  (0.43 and 0.42 of the bend).
* Adding the person's own arm to the heavy object, at five possible shoulder
  positions, changes 0.70 little (0.75 to 0.80, from the average paths).
* Mirrored free reaches still get 0.14 of the bend, and fit worse than a straight
  line, so some but not all of the 0.43 is flexibility.
* Free reaches are nearly straight, 1 to 2 % off a line, and the least error that
  any model could reach is about 1.1 %. There is little left to explain there.
* All 20 people got the largest arm allowed (1.1 times the 2015 paper's), probably because geodesics
  are straighter for a longer arm. The shoulder was not measured. This is the
  main weakness of the free-reach comparison.
* A first result for data set C used wrong shoulder axes and was withdrawn, see
  [PROTOCOL.md](PROTOCOL.md). The conclusion stayed the same after the correction. The recorded zero of
  shoulder flexion seems to be off by about 20 degrees. That was estimated
  from the targets alone, which had to be in the same place in both conditions.
* In data set C people wore an exoskeleton that adds an unstated
  inertia. In four of the nine variations (a light forearm, a heavy upper arm, motors, another
  elbow zero) the geodesic also beats the joint line; in the other five it does not
  clearly. Knowing the exoskeleton's real inertia and zeros could decide it.
* When the exoskeleton resists the movement ("Viscous"), no model is clearly best (7.1, 8.7 and
  8.0). The theory makes no claim there, since the motion is not free of outside forces.
* The segment lengths in data set C are the source's, the same for everyone.
* Eight people per group is few.
* Only the path is compared, not the timing. A geodesic at constant energy starts at full
  speed, which no hand does; minimum jerk fits the timing better for all 44 people in A and B.
* Gravity is left out. In A and B the arm has two joints and moves in a plane; in C it has four.

### Compared with earlier work

[Klein, Jaquier, Meixner and Asfour (2022)](https://arxiv.org/abs/2208.01372) compared five recorded motions with geodesics
of a seven-joint arm and found a good match. Each motion was cut into several
geodesic pieces, more than for the straight-line model it was compared with. Here each
reach is one piece, both joint models have the same freedom, all usable trials count and
the straight hand path is included. The arm here is simpler. The two studies therefore do not contradict each other.

The bend of the heavy-object group and the straight paths of the other two were
already reported by the authors of that data set. New here are the size of the
effect per person, the joint-line comparison and the direction test.

## A next step

Measured joint angles without an exoskeleton, with movements in both directions, would
separate the geodesic from the joint line. Recordings that should suit, but could not be downloaded here
or have not been opened: [reaches with joint angles of 9 adults](https://doi.org/10.6084/m9.figshare.26885002),
[a multimodal reaching data set](https://doi.org/10.1038/s41597-026-07019-3) and
[3D-ARM-Gaze](https://doi.org/10.5281/zenodo.10567365).

## Run it

```
pip install -e ".[test]"                             # from src/python
python studies/recorded_reaches/download.py          # data sets B and C, 116 MB
python studies/recorded_reaches/download.py --free   # free reaches, streams 16 GB
python studies/recorded_reaches/analyse.py           # one or two minutes
python studies/recorded_reaches/figure.py
python studies/recorded_reaches/four_joints.py       # data set C, about a minute
python studies/recorded_reaches/figure_c.py
```

`analyse.py` leaves out the free reaches if they have not been downloaded.
`results.json` and `results_c.json` hold the numbers above, per person.

## Data

The recordings are not in this repository. All are open under
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

* **Free reaches:** Srisrisawang and Müller-Putz, data set 2025-001 of
  BNCI Horizon 2020 ([paper](https://doi.org/10.1088/1741-2552/ada0ea)), read from the
  [NEMAR copy](https://doi.org/10.82901/nemar.nm000162). In that copy the names of three
  of the four directions are mixed up; `movements.py` corrects them.
* **Heavy object:** Farshchiansadegh, Melendez-Calderon, Ranganathan, Murphey and
  Mussa-Ivaldi (2016), [PLoS Computational Biology](https://doi.org/10.1371/journal.pcbi.1004861).
* **Pointing with joint angles:** Khoramshahi, Roby-Brami, Parry and Jarrassé (2022),
  [PLoS ONE](https://doi.org/10.1371/journal.pone.0278228), experiment 1.
