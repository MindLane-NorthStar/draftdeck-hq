"""DraftDeck HQ feature pipeline (Phase 7b).

Assembles a strictly point-in-time, position-aware pre-draft feature table for
the v1 roster and emits a QA coverage report. It deliberately stops before
stage-two training (see run.py) so the training-window start year can be set
from the coverage numbers.

Run `python -m pipeline.run` from the project root.
"""
__all__ = ["config", "util", "aliases", "extract", "universe", "target",
           "ids", "cfbd", "features", "qa_report", "run",
           "market_curve", "model_features", "stage_two", "recalibrate",
           "calibration", "validate", "apex_v2"]
