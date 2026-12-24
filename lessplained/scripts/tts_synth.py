#!/usr/bin/env python3
"""Compatibility entry point for the corrected Ep01 narration pipeline.

The implementation lives in ``narration_pipeline.py`` so voice WAVs, cue
 timings, SRTs, explicit pauses, and cache keys cannot diverge between two
entry points.  Existing callers may continue to invoke this file.
"""
from narration_pipeline import main


if __name__ == "__main__":
    main()
