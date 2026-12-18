"""reader.py - the ONLY file in this project that talks to the gx3cli library.

Why keep it in one place? If the library changes (or we ever have to replace it),
this is the single file we need to fix. Everything else in the project works with
plain Python data (dictionaries, lists) and never imports gx3cli.
"""

from importlib import metadata
from pathlib import Path

from gx3cli import gx3_module_params, gx3_program_map, gx3_project_config, gx3_rung_text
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


def read_logic(root: Path) -> list[dict]:
    """Read every instruction of every program as a plain dictionary.

    Each dictionary has (among others): lddb (which program file), pos and step
    (where in the program), title (the rung comment), opcode, device, condition
    (what must be true for it to run) and operands. We ask the library for
    comments=False because we bind comments ourselves in merge.py.
    """
    items = gx3_rung_text.collect(root, comments=False)
    return gx3_rung_text.to_json(items)


def read_program_names(root: Path) -> dict[str, str]:
    """Map each ladder file name to the program name GX Works3 shows.

    Example: {"15ffb4d670d59dc5_LDDB.db": "IL", "3a16063a71bec043_LDDB.db": "001"}
    """
    program_map = gx3_program_map.load_program_map(root)
    names = {}
    for lddb_file in sorted(root.glob("*_LDDB.db")):
        names[lddb_file.name] = program_map.label(lddb_file.name)
    return names


def read_parameters(root: Path) -> dict:
    """Read the CPU / unit / network settings and every intelligent-module parameter.

    Returns {"sections": [{"title": str, "lines": [str]}], "modules": [dict]}.
    "sections" is text the library already formatted (we keep it as-is);
    "modules" holds one dictionary per module with its list of settings.
    """
    topics = ("cpu", "units", "network", "modules", "motion", "limits")
    sections = [
        {"title": section.title, "lines": _drop_tool_hints(section.lines)}
        for section in gx3_project_config.collect(root, topics)
    ]
    modules = gx3_module_params.as_data(gx3_module_params.find_modules(root))
    return {"sections": sections, "modules": modules}


def library_version() -> str:
    """Version of the gx3-cli-mcp library, for the export header."""
    try:
        return metadata.version("gx3-cli-mcp")
    except metadata.PackageNotFoundError:
        return "unknown"


def _drop_tool_hints(lines: list[str]) -> list[str]:
    """Remove the library's "run gx3-cli ..." hints; they mean nothing in the output.

    A line ending in ":" that introduces a hint (the next line mentions gx3-cli)
    is removed too, so no dangling headings are left behind.
    """
    kept = []
    for index, line in enumerate(lines):
        next_line = lines[index + 1] if index + 1 < len(lines) else ""
        if "gx3-cli" in line:
            continue
        if line.rstrip().endswith(":") and "gx3-cli" in next_line:
            continue
        kept.append(line)
    return kept
