"""Extract the v1 roster from the embedded `const D=[...]` array.

This mirrors the Stage A diagnostic's parse so the universe is identical, then
adds the normalized name/school keys the rest of the pipeline joins on.
"""
from __future__ import annotations
import json
import pandas as pd

from . import config
from .util import norm_name, norm_school


def load_roster() -> pd.DataFrame:
    D = None
    with open(config.INDEX_HTML, encoding="utf-8") as fh:
        for line in fh:
            if line.lstrip().startswith("const D="):
                D = json.loads(line.split("const D=", 1)[1].rstrip().rstrip(";"))
                break
    if D is None:
        raise RuntimeError("could not find `const D=[...]` in index.html")

    ros = pd.DataFrame(D, columns=config.ROSTER_COLS)
    ros["rid"]      = range(len(ros))            # stable id; survives every merge
    ros["name_n"]   = ros["player"].map(norm_name)
    ros["school_n"] = ros["college"].map(norm_school)
    ros["drafted"]  = ros["pick"].notna()
    # final pre-draft college season — the point-in-time hard cap for all
    # college features. Combine is pre-draft by definition and not capped here.
    ros["final_college_season"] = ros["year"] - 1
    return ros
