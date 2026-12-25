# Rules of the comparison, fixed in advance

Written and committed before any model was compared with the recordings. What
had been seen by then: the published figures of data set B, a plot of some raw
hand paths of one participant of data set A, and the start and end points in
data set B (needed to find its coordinate system).

**Question.** Does a geodesic of the kinetic-energy metric describe the path of
a single point-to-point reach better than simple alternatives?

## Data

* **A. Free reaches.** BNCI 2025-001 (Srisrisawang and Müller-Putz, CC BY 4.0):
  20 people, about 960 cued reaches each, out from a centre and back again, in 4
  directions, at 2 distances and 2 speeds. A camera above the hand followed a
  marker on the index finger, in pixels, at 30 Hz. The position of the shoulder,
  the length of the arm and the scale of the camera are **not** given.
* **B. Moving a virtual object.** Farshchiansadegh et al. 2016 (CC BY 4.0):
  24 people, 480 reaches each between 3 targets, holding a robot handle. The
  robot made the handle feel like the end of a two-link pendulum (groups 1
  and 2) or like a 15 kg point mass (group 3). Groups 1 and 3 saw the pendulum,
  group 2 only a dot. The inertia of the object is known **exactly**, which is
  never so for an arm.

## Models of the path

Every model passes through the measured start and end of the same movement, so
none has a parameter that is set per movement.

1. **Geodesic** of the kinetic-energy metric (exact, not the 50 ms steps of the
   Simulink model).
2. **Joint line**: straight line in joint-angle space.
3. **Hand line**: straight line of the hand. The minimum-jerk model predicts the
   same path, so they are one model as far as the path is concerned.

## Score

Each path is resampled to 101 points at equal distances along its length. The
error is the root-mean-square distance between matching points, divided by the
distance from start to end, in per cent. The errors of one person are averaged
within each condition and then over conditions, so each person counts once.
Models are compared by the paired difference between people: mean, 95 % bootstrap
interval (10 000 resamples of people) and Wilcoxon signed-rank test. A model is
called better only if the interval excludes zero.

**Gain.** The sideways deviation from the hand line is regressed on the
deviation that the geodesic predicts, through zero. 1 means that people follow
the geodesic, 0 that they follow the hand line.

## Which movements count

A movement starts and ends where the hand's speed passes 10 % of its peak
(the rule of the 2016 paper), after a 6 Hz low-pass filter. All movements are
used except those with missing tracking, a duration under 0.2 s or over 4 s, a
path more than 1.5 times the distance between its ends, and in A those more
than 45 degrees off the cued direction or shorter than 40 pixels. The number
left out is reported.

## Body measurements

* **A.** Unknown shoulder and scale: for each person, the shoulder position and
  the size of the arm are chosen to give the smallest error on the average paths
  of the odd-numbered movements, and the score is taken on the even-numbered
  ones. **The geodesic and the joint line each get their own best choice**, from
  the same plausible range, so they are equally flexible. The hand line has
  nothing to choose. This favours the two arm models over the hand line.
  Masses and inertias are those of the 2015 paper (Biess et al.). They are then
  varied: forearm mass and inertia by a factor 0.5 to 2, and people's results
  recomputed. The gain is also reported over the whole range without any choice.
* **B.** The object has no unknowns. The score is taken in blocks 6 to 10, after
  practice, and shown for all 10 blocks. As a check of sensitivity, the inertia
  of a human arm is added to that of the object.

## Tests that need no body measurements

A geodesic is the same path in both directions and at every speed, whatever the
inertia. So for data set A, the average path out is compared with the path
back, and slow with fast, against the difference between two random halves of
the same movements.

## Can the test tell the models apart?

Simulated people who follow each model exactly, with the real start and end
points and sideways noise of the size found in the recordings, go through the
same analysis. If it does not give back the model that made the data, the result
for that data set is reported as undecided.

## Timing

Secondary. The progress along the path over time is compared with a minimum-jerk
profile and with the constant kinetic energy of an unforced geodesic.

## Changes after the rules were fixed

Made while reading the data, before any model was compared with a recording:

* In data set A each cue asks for **one** movement, not two, so there are about
  480 out and 480 back per person.
* The published conversion of data set A names the directions wrongly (see
  `movements.py`). They are renamed after the codebook of the original data.
* The notes of the conversion give the real size of the movements, 8.7 and
  15.6 cm on average. That fixes the scale of the camera at 1412 pixels per metre.
  Only the shoulder position and a size of the arm between 0.9 and 1.1 times that of
  the 2015 paper are left to choose. The marker sat on the index finger, so the
  hand is taken to be 0.43 m from the elbow instead of 0.345 m; the inertia is
  unchanged.

Made after the first run of the comparison:

* A shoulder position is skipped if the arm would have to stretch to within 2 cm of
  its full length to reach a target. A first trial on one person showed missing values there.
* A mirrored version of data set A was added as a control, because the
  camera's orientation is not stated and a curve could match the arm by chance.

## Data set C: measured joint angles

Added on 2026-12-25, after the results for A and B were known, because the unknown
shoulder in A could change its outcome. These rules were committed before any model was
compared with data set C. Until then only its layout, its joint angles' geometry and the number of
movements had been looked at.

**Data.** Experiment 1 of a 2022 study in PLoS ONE
([doi 10.1371/journal.pone.0278228](https://doi.org/10.1371/journal.pone.0278228), CC BY 4.0): 17 people
point at three targets (high, forward, inward), about 20 times each. They wear an exoskeleton
(ABLE) that measures three shoulder angles and the elbow angle, and carries its
own weight. The wrist is fixed. There are two conditions, "Natural" (the
exoskeleton only follows) and "Viscous" (it resists). Only "Natural" is a test
of the theory. "Viscous" is reported beside it.

**Geometry.** The Jacobians in the file show an upper arm of 0.357 m and 0.49 m from elbow to
fingertip for everyone. They fit the recorded angles to within rounding, apart from the sign of
one column. So hand and elbow follow from the angles, and the shoulder is at the origin.

**Models.** Nothing is fitted. Each model joins the measured first and last posture:

1. the geodesic of the four-joint arm,
2. a straight line in the four recorded angles,
3. a straight hand path (minimum jerk follows the same path).

The arm's mass and inertia are those of the 2015 paper. The upper arm's centre of
mass and inertia are scaled to its length; the forearm's stay as they are. Inertia
about a segment's own length, which that paper lacks, is taken as that of a
cylinder: 0.0026 and 0.0013 kg m².

**Movements.** From the first to the last sample with a hand speed above 10 % of the
peak around that peak. Left out: a path longer than 1.5 times the
distance from start to end, or a distance under 10 cm.

**Score.** As for A and B, now in three dimensions: RMS distance between hand paths at 101
equal steps of path length, in per cent of the distance; averaged within a target, then over
targets, then over people; paired differences with bootstrap intervals and Wilcoxon
tests; "better" only if the interval excludes zero. The share of the geodesic's bend uses the deviation from the
straight hand path as a vector. Secondary: the same error for the elbow, geodesic against joint line.

**Sensitivity.** The exoskeleton adds inertia that the source does not state. The comparison is repeated
with the forearm's mass and inertia times 0.5 and 2, the upper arm's times 2, both
lengthwise inertias times 10, and 0.1 kg m² added to the rate of each of the four angles (motors).
The conclusion holds only if it is the same in all of these.

**Model recovery.** Simulated people follow each model exactly, plus each person's own
deviations from their average path to the same target. If the true model does not
win, the result is "undecided".

### Correction of data set C (2026-12-25, after its first result)

The first result for data set C used a wrong shoulder and is withdrawn. The geometry had been taken from the Jacobians in
the file. The paper describes other axes, in words and in its Figure 4: elevation about the
front-back axis, then rotation about the vertical axis, then flexion about the sideways axis, then the elbow.

Both conditions used the same targets, which tells the two apart without any model of
movement. With the Jacobians' axes, a person's average end point for a target moves 35 cm
between conditions; with the paper's axes, 14 cm (smaller for all 17 people). The end points of single
movements also scatter less (2.3 cm instead of 3.3), and the third target then lies
inward, as the paper says. A fixed 20 degrees added to the flexion angle brings
the 14 cm down to 5 (10 degrees: 9; 30 degrees: 7), so the recorded zero is probably not a hanging arm.

New rules, committed before the comparison was repeated:

* The paper's axes are used, with 20 degrees added to flexion for everyone.
* The comparison is repeated with 0, 10 and 30 degrees, and with 20 degrees added to the
  elbow instead (7 cm). A conclusion holds only if it is the same in these and in all inertias above.
* Everything else stays as it was.

### Data set C set aside (2026-12-25, after its corrected result)

The exoskeleton adds to the mass-inertia matrix by an amount that the source does not state. Robin Bye
decided to leave these recordings out for now. The result is still reported in the README,
apart from the conclusion. This was decided with the result known.
