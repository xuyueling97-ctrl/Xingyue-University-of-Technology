# -*- coding: utf-8 -*-
"""Independent synthetic legacy archive fixture for the public edition.

CRV-01/02 (XUT-AET-V043-PUB-01): the internal private archive fixture cannot be
published. This fixture generates a small in-memory ZIP of *synthetic legacy*
taskbook instances derived from the public examples at runtime, using only the
Python standard library. No private archive, _admin original or internal test
workspace file is read or copied.

The synthetic legacy documents deliberately use schema_version 1.0 and an
embedded approval field so that strict V2 validation rejects them while their
task bodies remain byte-equivalent to the published V2 examples.
"""
import io
import json
from contextlib import contextmanager
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

REPO = Path(__file__).resolve().parents[1]
PREFIX = "SYNTHETIC_LEGACY_PUBLIC_FIXTURE/"
EXAMPLE_NAMES = tuple(
    "Taskbook-Templates/examples/" + p.name
    for p in sorted((REPO / "Taskbook-Templates" / "examples").glob("*.json"))
)


@contextmanager
def legacy_zip(sample_member_suffix="Taskbook-Templates/examples/t1-general.json"):
    if not any(name.endswith(sample_member_suffix) for name in EXAMPLE_NAMES):
        raise AssertionError("synthetic fixture lacks member " + sample_member_suffix)
    buffer = io.BytesIO()
    with ZipFile(buffer, "w", ZIP_DEFLATED) as zf:
        for name in EXAMPLE_NAMES:
            doc = json.loads((REPO / name).read_text(encoding="utf-8"))
            legacy = dict(doc)
            legacy["schema_version"] = "1.0"
            legacy["authorization"] = {"status": "APPROVED"}
            legacy["tasks"] = list(doc["tasks"]) + list(doc.get("reference_plan", []))
            legacy.pop("reference_plan", None)
            legacy.pop("environment", None)
            zf.writestr(PREFIX + name, json.dumps(legacy, ensure_ascii=False, indent=2))
    buffer.seek(0)
    with ZipFile(buffer) as zf:
        yield zf, PREFIX


def legacy_archive():
    """Optional on-disk legacy archive locator; public edition has none."""
    return None
