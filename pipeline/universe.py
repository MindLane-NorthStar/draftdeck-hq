"""Consistent class-inclusion rule (spec 3.10 / 5.1).

Rule: every drafted player is in; an undrafted player is in only if they reached
the NFL (>= 1 snap). We don't have a snap count in the handoff, so career AV is
used as the appearance proxy: an undrafted player with a non-null, positive
career AV demonstrably played. This collapses the swerving per-class UDFA
denominators (2015: 487 UDFAs vs ~240 neighbours) onto one definition.

The junk "OTH" group (two null-position rows) is dropped here as well (spec 3.11).
Nothing is deleted from the frame — rows get an `in_universe` flag and a reason,
so the QA report can show exactly what the rule kept and dropped.
"""
from __future__ import annotations
import pandas as pd

from . import config


def apply_universe(ros: pd.DataFrame) -> pd.DataFrame:
    ros = ros.copy()
    carav = pd.to_numeric(ros["carav"], errors="coerce")

    is_oth     = ros["grp"].isin(config.DROP_GROUPS)
    drafted    = ros["drafted"]
    udfa_snap  = (~drafted) & carav.notna() & (carav > 0)

    reason = pd.Series("excluded:udfa_no_nfl_snap", index=ros.index)
    reason[drafted]   = "included:drafted"
    reason[udfa_snap] = "included:udfa_with_av"
    reason[is_oth]    = "excluded:junk_position_group"

    ros["in_universe"]    = (drafted | udfa_snap) & ~is_oth
    ros["universe_reason"] = reason
    return ros
