"""reader.py - the ONLY file in this project that talks to the gx3cli library.

Why keep it in one place? If the library changes (or we ever have to replace it),
this is the single file we need to fix. Everything else in the project works with
plain Python data (dictionaries, lists) and never imports gx3cli.
"""

from pathlib import Path

from gx3cli.gx3_comment_store import read_comment_records
from gx3cli.gx3_project_paths import resolve_project_root


def open_project(gx3_file: Path) -> Path:
    """Unpack a .gx3 file and return the folder it was unpacked into.

    The library unpacks into a hidden '.gx3_cache' folder next to the original
    file. The original is only read, never changed.
    """
    return resolve_project_root(gx3_file)


def read_comment_files(root: Path) -> dict[str, dict[str, dict[int, str]]]:
    """Read every device-comment database (*_DC.db) in the unpacked project.

    Returns a dictionary shaped like this:

        {
          "8169cf3c1ff935e0_DC.db": {                  <- one entry per comment file
              "M200": {5: "ユニット上昇端", 6: "UNIT UP END"},   <- device -> {language number: text}
              "M201": {...},
          },
          "93999baa25968e64_DC.db": {...},
        }

    We keep the language numbers (the 5 and 6) instead of guessing which language
    is which, because a file can hold more than one language.
    """
    all_files = {}

    # sorted() makes the order the same every run, so the output is repeatable.
    for db_file in sorted(root.rglob("*_DC.db")):
        comments_in_file = {}

        # The library gives us (device name, internal key, texts) for each comment.
        # We don't need the internal key, so we name it _key (a Python convention
        # meaning "I know this exists and I'm ignoring it").
        for device_name, _key, texts in read_comment_records(db_file):
            comments_in_file[device_name] = dict(texts)

        all_files[db_file.name] = comments_in_file

    return all_files
