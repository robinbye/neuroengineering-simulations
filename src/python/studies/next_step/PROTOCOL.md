# Rules of the test, fixed in advance

Written and committed before any model was compared with the recordings. What was known by then:
the layout of the files, the paper and documentation that come with them, and the first sample
of one file.

## Why

The 2015 paper proposes that a movement is a series of submovements, planned about every 100 ms,
each along a geodesic of the arm's kinetic-energy metric. Klein et al. (2022, doi
10.1109/IROS47612.2022.9982127) found that geodesics fit pieces of recorded movements well. But the
ends of each piece came from the recording, and almost any smooth curve fits well in short pieces. Here the
geodesic has to predict movement that it has not seen.

## Data

3D-ARM-Gaze (Lento et al. 2024, doi 10.1038/s41597-024-03765-4; zenodo.org/records/11202159,
version 1.0.3): 20 people, seated, right arm free apart from three small trackers, moving a virtual
bottle between targets, about 90 samples per second.

- Phases `test_RNP_after_pauses` and `test_RNP_after_targets_pairs`, up to 200 movements each per
  person. The authors' own rules for leaving out samples are used (pauses, returns to the
  neutral posture, repeated targets, frozen or jumping sensors, targets that were not reached).
- From the "virtual" arm, which follows the trackers: shoulder, elbow and wrist. Elbow and wrist are
  taken from the shoulder. The posture is the direction of the upper arm, the direction in which the
  forearm bends, and the elbow's angle. The room is the frame, since inertia refers to the room.
- Time is put on an even grid of 100 samples per second by linear interpolation. No smoothing.
- Left out: elbow angles under 15 or over 165 degrees, where the bend has no clear direction.

## Question 1: does one step's geodesic predict the next step?

Three postures 100 ms apart: A, B, C. Each model draws its path from A to B and continues it past B.
Nothing is fitted, and C is not used.

**Models**

1. **Geodesic** of the kinetic-energy metric (Biess et al. 2011, scaled to the person's segment lengths).
2. **Straight in joint angles**: the four angles of the data's authors, each at a constant rate.
3. **Constant turning**: the upper arm turns about a fixed axis and the elbow at a constant rate. This
   is the geodesic of an arm without inertial coupling, so the difference from model 1 is due to the inertia alone.
4. **Straight hand**: the wrist goes on in a straight line, and the elbow's turn around the line from the shoulder
   to the wrist changes at a constant rate.

**Steps used.** Windows start every 100 ms from the first sample of a movement. Elbow and wrist
together (root of the summed squares) must move at least 3 cm in each of the two steps.

**Score.** The papers' geodesics give the path, and the speed along it is planned separately. So speed is left out: the
error is the shortest distance from C to the model's continued path, elbow and wrist
together. For each person: root mean square of the errors over root mean square of the distance from B to C, in per cent.

**Main comparison.** Geodesic against each of the other three, as paired differences between people: 95 %
bootstrap interval (10,000 draws of people) and Wilcoxon's test. "Better" only if the interval excludes zero.

**Second measure: the share of the predicted bend.** Where the geodesic and constant turning part, how far does the
recording go the geodesic's way? The slope through zero of (C − constant turning) on (geodesic − constant
turning): 1 if the inertia bends the path as predicted, 0 if it does not. This can show an effect
that is small beside the size of the errors. The same slope is given for the straight hand and for the joint angles.

**Repeated with:** steps of 50, 150 and 200 ms; the first half and the second half of each movement; the forearm's mass
75 % and 125 %; another choice of joint angles (direction of the upper arm, its height, its twist); the
trunk as frame. The conclusion holds only if none of these reverses it.

**Can the test tell?** Made-up movements that follow each model in turn, on the recorded starts and steps with
added noise of 1 mm, must give the lowest error for the model that made them.

## Question 2: are the changes about 100 ms apart?

If a new plan starts every 100 ms, the acceleration changes abruptly at those times. The measure is the squared
rate of change of the wrist's acceleration, and its correlation with itself after a delay: a rhythm of 100 ms gives a
peak at 100 ms. The number tested is the correlation at 100 ms minus the mean of those at 50 and 150 ms.
Ordinary tremor of 8 to 12 Hz does not give this, since its square repeats twice as fast.

**First on made-up movements**: planned anew every 100 ms by least squared acceleration, with a seen target that is off by
a new random error of 1 or 3 cm each time, sampled at 90 per second, with 0.5 or 1 mm of noise. The same with
intervals drawn at random between 50 and 150 ms. If the measure cannot tell the two apart, the recordings
are not tested, and the answer is that these data cannot decide.

## Changes after the rules were fixed

**Reached targets.** The count of reached targets goes up on a target's last sample in one phase but earlier in the
other. The first version of the reader missed the second case and dropped that phase. Corrected before any
model was run.

**Timing on the trackers' own samples.** An even grid of 100 samples per second beats with 90 samples per second every
100 ms, which looks like the rhythm that is searched for. The made-up movements showed this before the recordings
were looked at.

**The made-up movements for timing** also got the smoothing of slow muscles, the noise measured while the arm was still
(0.04 mm), and errors in the time stamps, which matter more. In most of these cases the measure can tell regular
from random plans, but not in all. The rules ask for yes or no. The recordings were tested, and only a rhythm that
is found would count: finding none is no proof against it.

**A closer look** at the geodesic against the straight hand (`closer.py`) was added after the main result was known.
