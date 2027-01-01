"""CLI interface for COHERA (Contextual Harmonization & Ecological Regularization Architecture)."""
import argparse
import json
import sys
from cohera import __version__, list_presets, load_preset


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="cohera",
        description="COHERA — Contextual Harmonization & Ecological Regularization Architecture (TLMG + Guards + TPS)",
    )
    parser.add_argument("--version", action="version", version=f"cohera {__version__}")
    sub = parser.add_subparsers(dest="command")

    p_presets = sub.add_parser("presets", help="List available sensor presets or inspect a preset YAML.")
    p_presets.add_argument("--show", type=str, default="", help="Preset name (landsat30 | sentinel2_10m) to print as JSON.")

    args = parser.parse_args(argv)
    if args.command == "presets":
        if args.show:
            cfg = load_preset(args.show)
            print(json.dumps(cfg, indent=2, ensure_ascii=False))
        else:
            print("Available presets:", ", ".join(list_presets()))
        return 0

    parser.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
