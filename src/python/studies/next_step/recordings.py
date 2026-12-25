"""Read the arm movements of 3D-ARM-Gaze (Lento et al. 2024) from its zip file.

    python recordings.py DBAS22_DataOnline.zip

keeps, for each person, the positions of shoulder, elbow and wrist during valid movements
in ``data/s<number>.npz``. The zip (4.7 GB) comes from https://zenodo.org/records/11202159.
"""

from __future__ import annotations

import json
import re
import sys
import zipfile
from multiprocessing import Pool
from pathlib import Path

import numpy as np

DATA = Path(__file__).parent / "data"
PHASES = "test_RNP_after_pauses", "test_RNP_after_targets_pairs"
POSITIONS = "shouVirtPos", "elbVirtPos", "wriVirtPos"
NUMBERS = "timestamp", "tgtNumber", "nbTgtsValidated", "expeInPause", "returnInitNeutralPosture"
FIELDS = {name: re.compile(rb'"%s":([^,}]+)' % name.encode()) for name in NUMBERS}
TRIPLES = {name: re.compile(rb'"%s":\{"x":([^,]+),"y":([^,]+),"z":([^}]+)\}' % name.encode()) for name in POSITIONS}
TRUNK = re.compile(rb'"armRootQuat":\{"x":([^,]+),"y":([^,]+),"z":([^,]+),"w":([^}]+)\}')


def value(text):
    return {b"true": 1.0, b"false": 0.0}.get(text) if text in (b"true", b"false") else float(text)


def read_phase(archive, person, phase):
    """Columns of all samples of a phase. There is one sample on each line."""
    root = f"DBAS22_DataOnline/s{person}/"
    rows = []
    with archive.open(root + phase + ".json") as lines:
        for line in lines:
            if b'"timestamp"' not in line:
                continue
            line = line.replace(b" ", b"")
            rows.append([value(p.search(line)[1]) for p in FIELDS.values()]
                        + [float(x) for p in TRIPLES.values() for x in p.search(line).groups()]
                        + [float(x) for x in TRUNK.search(line).groups()])
    excluded = json.loads(archive.read(f"{root}exclude_targets_{phase}.json"))
    return np.array(rows), excluded["targets"]


def movements(rows, excluded, pairs):
    """Cut a phase into movements, one for each target, by the rules of the data's authors."""
    target, validated, pause, returning = rows[:, 1], rows[:, 2], rows[:, 3] > 0, rows[:, 4] > 0
    left_out = pause | returning
    for shift in 1, 2:
        left_out[shift:] |= pause[:-shift]
    left_out[:2] = True
    found, numbers = [], np.unique(target)
    for number in numbers[(numbers >= 0) & (numbers != target[-1])]:
        at = np.flatnonzero(target == number)
        if number in excluded or len(at) < 2 or validated[at[-1]] == validated[at[0]]:
            continue
        if pairs and returning[target == number - 1].any():
            continue  # the same target again, after the return to the neutral posture
        at = at[~left_out[at]]
        if len(at) > 30 and np.all(np.diff(at) == 1):
            found.append(rows[at])
    return found


def person(job):
    path, number = job
    DATA.mkdir(exist_ok=True)
    kept, facts = {}, {}
    with zipfile.ZipFile(path) as archive:
        info = json.loads(archive.read(f"DBAS22_DataOnline/s{number}/subj_info.json"))
        for p, phase in enumerate(PHASES):
            rows, excluded = read_phase(archive, number, phase)
            cut = movements(rows, excluded, p == 1)
            facts[phase] = len(rows), len(np.unique(rows[:, 1])), len(cut)
            for i, m in enumerate(cut):
                kept[f"{p}_{i}"] = np.c_[m[:, 0], m[:, 5:]]
    hand = np.linalg.norm(list(info["wri2arrow"].values()))
    np.savez_compressed(DATA / f"s{number}.npz", lengths=[info["uArm"], info["fArm"], hand], **kept)
    return number, facts


if __name__ == "__main__":
    with Pool(4) as pool:
        for number, facts in pool.imap_unordered(person, [(sys.argv[1], n) for n in range(1, 21)]):
            print(number, facts, flush=True)
