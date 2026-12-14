"""Test helpers that load hass_cta pure-Python modules without requiring HA Core."""

from __future__ import annotations

import pathlib
import sys
import types

COMPONENT_DIR = (
    pathlib.Path(__file__).resolve().parents[1] / "custom_components" / "hass_cta"
)

if "hass_cta" not in sys.modules:
    pkg = types.ModuleType("hass_cta")
    pkg.__path__ = [str(COMPONENT_DIR)]
    sys.modules["hass_cta"] = pkg
