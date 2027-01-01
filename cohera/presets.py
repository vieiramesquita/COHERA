"""Preset configuration loader for COHERA (Landsat 30 m & Sentinel-2 10 m)."""
import os
import yaml

_CONFIG_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "configs"))

_PRESET_MAP = {
    "landsat30": "cohera_landsat30.yaml",
    "landsat": "cohera_landsat30.yaml",
    "l30": "cohera_landsat30.yaml",
    "sentinel2_10m": "cohera_s2_10m.yaml",
    "sentinel2": "cohera_s2_10m.yaml",
    "s2": "cohera_s2_10m.yaml",
}


def list_presets():
    """Return canonical preset names available in configs/."""
    return ["landsat30", "sentinel2_10m"]


def load_preset(name="landsat30"):
    """Load a YAML preset dictionary by canonical name or direct file path."""
    if os.path.isfile(name):
        path = name
    else:
        key = name.strip().lower()
        if key not in _PRESET_MAP:
            raise ValueError(f"Unknown preset '{name}'. Available: {list_presets()}")
        path = os.path.join(_CONFIG_DIR, _PRESET_MAP[key])
    with open(path, "r", encoding="utf-8") as fp:
        return yaml.safe_load(fp)
