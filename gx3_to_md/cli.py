r"""cli.py - command line front door.   Usage:

    python -m gx3_to_md path\to\project.gx3 -o path\to\output_folder
"""

import argparse
import sys

from .exporter import export_project


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="gx3_to_md",
        description="Convert a GX Works3 .gx3 project into one AI-readable Markdown file (read-only).",
    )
    parser.add_argument("gx3_file", help="path to the .gx3 project (use a copy)")
    parser.add_argument("-o", "--output", default="output",
                        help="folder for the Markdown file (default: ./output)")
    args = parser.parse_args(argv)

    try:
        out_file = export_project(args.gx3_file, args.output)
    except FileNotFoundError as err:
        print(f"Error: {err}", file=sys.stderr)
        return 1
    except Exception as err:  # unreadable/password-protected project, library failure...
        print(f"Error: could not convert the project ({type(err).__name__}: {err}).", file=sys.stderr)
        return 2

    print(f"Wrote {out_file}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
