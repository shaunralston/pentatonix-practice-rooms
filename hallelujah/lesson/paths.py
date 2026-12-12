"""All external inputs and generated outputs are relative to the lesson folder."""

from pathlib import Path

ROOT = Path(__file__).resolve().parent
INPUTS = ROOT / "inputs"
BUILD = ROOT / "build"
RECORDING = INPUTS / "recording.mp4"
FONTS = {
    "s": "OpenSans-Regular.ttf",
    "sb": "OpenSans-Semibold.ttf",
    "bd": "OpenSans-Bold.ttf",
    "n": "DejaVuSans.ttf",
    "nb": "DejaVuSans-Bold.ttf",
    "m": "DejaVuSansMono.ttf",
    "d": "CormorantGaramond.ttf",
    "mu": "Bravura.otf",
}


def font_paths():
    """Load the exact filenames, with an alternative TTF for the notation face."""
    result = {k: INPUTS / "fonts" / name for k, name in FONTS.items()}
    if not result["mu"].is_file() and result["mu"].with_suffix(".ttf").is_file():
        result["mu"] = result["mu"].with_suffix(".ttf")
    return result
