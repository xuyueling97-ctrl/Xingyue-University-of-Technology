# -*- coding: utf-8 -*-
"""Public-edition archive fixture: resolves optional archive relative to sandbox only."""
from pathlib import Path
REPO = Path(__file__).resolve().parents[1]
ARCHIVE_CANDIDATES = [REPO / "fixtures" / "AET_V0.321.zip"]
def legacy_archive():
    for p in ARCHIVE_CANDIDATES:
        if p.is_file():
            return p
    return None
