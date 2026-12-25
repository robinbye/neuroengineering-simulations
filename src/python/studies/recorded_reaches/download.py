"""Fetch the open data sets into ``data/`` (not kept in the repository).

    python studies/recorded_reaches/download.py          # B and C, 116 MB
    python studies/recorded_reaches/download.py --free   # A as well

Data set A lies in EEG files of 16 GB in total. They are read as a stream and only
the position of the hand is kept (about 10 MB), so little disk space is needed.
"""

from __future__ import annotations

import argparse
import csv
import re
import urllib.request
from concurrent.futures import ThreadPoolExecutor

import numpy as np

from movements import DATA

B_URL = "https://pmc-oa-opendata.s3.amazonaws.com/PMC4818082.1/pcbi.1004861.s002.zip"
C_URL = "https://pmc-oa-opendata.s3.amazonaws.com/PMC9757603.1/pone.0278228.s002.zip"
A_TEXT = "https://raw.githubusercontent.com/nemarDatasets/nm000162/v1.0.3/"
A_FILES = "https://nemar.s3.us-east-2.amazonaws.com/nm000162/objects/"
KEEP = 10  # every 10th of 500 samples per second; the camera gave 30


def read(url):
    with urllib.request.urlopen(url, timeout=120) as r:
        return r.read()


def exactly(stream, n):
    parts = bytearray()
    while len(parts) < n:
        part = stream.read(n - len(parts))
        if not part:
            raise OSError("the download was cut off")
        parts += part
    return bytes(parts)


def person(number: int):
    out = DATA / "A" / f"person{number:02d}.npz"
    if out.exists():
        return
    stem = f"sub-{number}/ses-0/eeg/sub-{number}_ses-0_task-imagery_run-0_"
    events = list(csv.DictReader(
        read(A_TEXT + stem + "events.tsv").decode("utf-8-sig").splitlines(), delimiter="\t"))
    key = re.search(r"SHA256E-\S+", read(A_TEXT + stem + "eeg.bdf").decode()).group()
    with urllib.request.urlopen(A_FILES + key, timeout=120) as stream:
        head = exactly(stream, 256)
        records, signals = int(head[236:244]), int(head[252:256])
        table = exactly(stream, 256 * signals).decode("latin1")

        def column(start, width):
            return [table[start * signals + width * i:][:width].strip() for i in range(signals)]

        names, rates = column(0, 16), [int(v) for v in column(216, 8)]
        low, high, dlow, dhigh = ([float(v) for v in column(c, 8)] for c in (104, 112, 120, 128))
        offset = np.r_[0, np.cumsum(rates)] * 3
        found = {}
        want = [names.index(n) for n in ("x", "y", "validity", "targetPosX", "targetPoxY")]
        parts = {i: [] for i in want}
        for _ in range(records):
            block = exactly(stream, int(offset[-1]))
            for i in want:
                raw = np.frombuffer(block[offset[i]:offset[i + 1]], np.uint8).reshape(-1, 3)
                raw = raw[::KEEP].astype(np.int32)
                v = raw[:, 0] | raw[:, 1] << 8 | raw[:, 2] << 16
                parts[i].append(np.where(v >= 1 << 23, v - (1 << 24), v))
        for i in want:
            v = np.concatenate(parts[i])
            v = (v - dlow[i]) * (high[i] - low[i]) / (dhigh[i] - dlow[i]) + low[i]
            found[names[i]] = v.astype(np.float32)
    onset = np.array([float(e["onset"]) for e in events])
    rate = rates[want[0]] / KEEP
    target = np.stack([found["targetPosX"], found["targetPoxY"]], -1)
    out.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(
        out, x=found["x"], y=found["y"], valid=found["validity"], rate=rate, onset=onset,
        target=target[((onset - 0.1) * rate).astype(int)], label=np.array([e["trial_type"] for e in events]))
    print("person", number, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--free", action="store_true", help="also stream data set A (16 GB)")
    args = parser.parse_args()
    DATA.mkdir(exist_ok=True)
    for name, url in (("B", B_URL), ("C", C_URL)):
        if not (DATA / f"{name}.zip").exists():
            (DATA / f"{name}.zip").write_bytes(read(url))
            print("data set", name)
    if args.free:
        with ThreadPoolExecutor(4) as pool:
            list(pool.map(person, range(1, 21)))
