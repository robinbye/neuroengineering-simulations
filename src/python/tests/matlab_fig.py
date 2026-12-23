"""Read curves from Matlab .fig files, which are ordinary .mat files inside."""

from pathlib import Path

import numpy as np
from scipy.io import loadmat

MATLAB = Path(__file__).resolve().parents[2] / "matlab"


def axes_curves(relative_path):
    """List of axes; each is a list of (n, 2) or (n, 3) curves in drawing order.

    Single points, text and other objects are left out.
    """
    data = loadmat(MATLAB / relative_path, squeeze_me=True, struct_as_record=False)
    root = next(v for k, v in data.items() if k.startswith("hgS_"))
    found = []

    def visit(objects):
        for h in np.atleast_1d(objects):
            if str(h.type) == "axes":
                found.append([])
            p = h.properties
            if hasattr(p, "XData") and np.size(p.XData) > 1:
                parts = [p.XData, p.YData]
                if np.size(getattr(p, "ZData", [])):
                    parts.append(p.ZData)
                found[-1].append(np.column_stack(parts).astype(float))
            children = getattr(h, "children", None)
            if children is not None and np.size(children):
                visit(children)

    visit(root)
    return [a for a in found if a]
