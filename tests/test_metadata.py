"""Validate integration JSON metadata files."""

from __future__ import annotations

import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
COMP = ROOT / "custom_components" / "hass_cta"


def test_manifest_and_hacs_json() -> None:
    """Verify manifest.json, brand assets, and hacs.json required fields."""
    manifest = json.loads((COMP / "manifest.json").read_text())
    assert manifest["domain"] == "hass_cta"
    assert manifest["config_flow"] is True
    assert manifest["iot_class"] == "local_polling"
    assert manifest["categories"] == ["climate.thermostats_heating"]
    assert any(r.startswith("pymodbus") for r in manifest["requirements"])
    assert (COMP / "brand" / "icon.png").is_file()
    assert (COMP / "brand" / "logo.png").is_file()

    hacs = json.loads((ROOT / "hacs.json").read_text())
    assert hacs["name"] == "CTA Heat Pump"


def test_strings_match_translations() -> None:
    """Ensure strings.json and translations/en.json stay in sync."""
    strings = json.loads((COMP / "strings.json").read_text())
    en = json.loads((COMP / "translations" / "en.json").read_text())
    assert strings == en
