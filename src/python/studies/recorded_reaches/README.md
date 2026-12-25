# Do people reach along geodesics?

The theory says that a movement that needs no extra muscular work follows a geodesic
of the arm's kinetic-energy metric. This study asks whether recorded hand paths
look like such geodesics, or are described as well by something simpler. The
rules were written down before any model was compared with a recording, in
[PROTOCOL.md](PROTOCOL.md), which also lists what changed later.

## Result

**Only under special conditions.** People come close to the geodesic when they move a heavy object that they
both see and feel. In ordinary reaching, a geodesic describes the path no better than a
straight line does. The shoulder was not measured in the ordinary reaches, so that part is less certain.

This rests on two sets of recordings, of 44 people. A third set, recorded with an
exoskeleton, was also analysed but is [set aside](#set-aside-pointing-with-an-exoskeleton).

![Comparison](comparison.png)

Error is the average distance between the recorded path and the model, in per cent
of the length of the reach. Lower is better.

| | People | Movements used | Geodesic | Straight in joint angles | Straight hand path |
|---|---|---|---|---|---|
| Free reaches, shoulder unknown | 20 | 18,645 | 1.32 | 1.64 | 1.33 |
| Heavy object, seen and felt | 8 | 3,706 | **6.5** | 8.6 | 8.0 |
| Heavy object, felt but not seen | 8 | 3,761 | 8.6 | 12.0 | **4.5** |
| Point mass (a control) | 8 | 3,814 | 8.9 | 12.5 | **4.1** |

Movements used are from all ten practice blocks; the errors for the objects are from
blocks 6 to 10. The object models have nothing to adjust. For the free reaches,
the geodesic and the joint line may each choose a shoulder and an arm size.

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

### Two tests that need no body measurements

* A geodesic is the same line in both directions. Recorded paths out and back
  differ by 0.84 % of the reach in free reaches, against 0.30 % by chance, and by
  3.9 % against 0.9 % with the heavy object. So no geodesic model of this kind can be the full account.
* A geodesic does not depend on speed. Slow and fast free reaches differ by 0.53 %,
  against 0.28 % by chance.

### How far to trust it

* The method can tell the models apart. In simulated people who follow one model
  exactly, with each person's real variability added, the true model won for
  every one of the 44 people.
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
* Eight people per group is few.
* Only the path is compared, not the timing. A geodesic at constant energy starts at full
  speed, which no hand does; minimum jerk fits the timing better for all 44 people.
* The arm has two joints and moves in a horizontal plane, without gravity.

### Compared with earlier work

[Klein, Jaquier, Meixner and Asfour (2022)](https://arxiv.org/abs/2208.01372) compared five recorded motions with geodesics
of a seven-joint arm and found a good match. Each motion was cut into several
geodesic pieces, more than for the straight-line model it was compared with. Here each
reach is one piece, both joint models have the same freedom, all usable trials count and
the straight hand path is included. The arm here is simpler, and joint angles were not recorded. The two studies therefore do not contradict each other.

The bend of the heavy-object group and the straight paths of the other two were
already reported by the authors of that data set. New here are the size of the
effect per person, the joint-line comparison and the direction test.

## Set aside: pointing with an exoskeleton

Data set C has what the free reaches lack: measured shoulder and elbow angles, of 17
people pointing at three targets. But they wore an exoskeleton. It adds its own inertia to the arm's
mass-inertia matrix, so the geodesics of the arm alone are not the ones the theory
predicts for these movements, and the source does not state how much it adds. Robin
Bye therefore set these recordings aside on 2026-12-25, after seeing the result. They do not count
in the result above.

What the analysis gave, using the inertia of the arm alone: error 4.8 % for the geodesic, 5.6 % for the joint line and
7.1 % for the straight hand path (996 movements). The geodesic beat the straight hand path for 16 of 17 people;
its lead over the joint line was not certain (0.7 points, interval -0.2 to 1.7). The paths
bent 1.4 times as much as the geodesic. The figure repeats this with other guesses of inertia
and joint zeros. A first version had used wrong shoulder axes and was withdrawn, see [PROTOCOL.md](PROTOCOL.md).
If the exoskeleton's inertia becomes known, `four_joints.py` can take it into account.

![Pointing with an exoskeleton, set aside](comparison_c.png)

## A next step

Joint angles measured on a free arm, with movements in both directions, would remove the guess
about the shoulder. Recordings that should suit, but could not be downloaded here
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
python studies/recorded_reaches/four_joints.py       # the set-aside data, about a minute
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
* **Pointing with an exoskeleton (set aside):** Khoramshahi, Roby-Brami, Parry and Jarrassé (2022),
  [PLoS ONE](https://doi.org/10.1371/journal.pone.0278228), experiment 1.
