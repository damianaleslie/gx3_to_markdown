"""exporter.py - the ONE core function. CLI, GUI and .exe are thin front doors to it.

Flow ("data first, text last"):
    1. reader.py   -> read everything from the .gx3 into plain Python data
    2. merge.py    -> bind comments to the devices each rung uses
    3. writer.py   -> turn the finished data into Markdown and write the file
"""

from datetime import datetime
from pathlib import Path

from . import merge, reader, writer


def _instruction_text(instruction):
    """One instruction as 'condition -> ACTION operands'."""
    opcode = instruction["opcode"]
    operands = instruction.get("operands") or []
    if not operands and instruction["device"]:
        operands = [instruction["device"]]
    # A bare coil has no opcode in the data; OUT is what GX Works3 calls it.
    action = " ".join([opcode or "OUT", *operands]).strip()
    return f"{instruction['condition']} -> {action}"


def build_project_data(gx3_path, root, now=None):
    """Read the unpacked project at `root` and assemble the dictionary writer.py expects."""
    comment_files = reader.read_comment_files(root)
    common, per_program = merge.split_layers(comment_files)

    names = reader.read_program_names(root)
    instructions = reader.read_logic(root)

    # Group instructions into programs, then rungs (same program file + same row offset).
    by_program = {}
    for instruction in instructions:
        by_program.setdefault(instruction["lddb"], {}).setdefault(instruction["pos"], []).append(instruction)

    devices = {}  # device -> {"comment", "alternate", "used_in"}
    programs = []
    for lddb in sorted(by_program, key=lambda f: (names.get(f, f), f)):
        rungs = []
        for pos in sorted(by_program[lddb]):
            group = by_program[lddb][pos]
            rung_devices = []
            for instruction in group:
                for device in merge.rung_devices(instruction):
                    if device not in rung_devices:
                        rung_devices.append(device)
                    info = devices.setdefault(device, _device_info(device, per_program, common))
                    info["used_in"] += 1
            rungs.append({
                "step": group[0]["step"],
                "pos": pos,
                "title": next((i["title"] for i in group if i["title"]), ""),
                "instructions": [
                    {"text": _instruction_text(i), "diagnostic": i.get("diagnostic", "")} for i in group
                ],
                "devices": rung_devices,
                "comments": {d: devices[d]["comment"] for d in rung_devices},
                "overridden": [d for d in rung_devices if devices[d]["overridden"]],
            })
        programs.append({"name": names.get(lddb, lddb), "rungs": rungs})

    return {
        "name": Path(gx3_path).stem,
        "source": str(gx3_path),
        "exported": (now or datetime.now()).strftime("%Y-%m-%d %H:%M"),
        "library_version": reader.library_version(),
        "programs": programs,
        "devices": devices,
        "parameters": reader.read_parameters(root),
    }


def _device_info(device, per_program, common):
    """Everything known about one device's comment, from both layers.

    comment          - the text we show (chosen by merge.lookup_comment)
    source           - "program", "common" or "none": which layer it came from
    program_comment  - the per-program text, or "" if that layer has none
    common_comment   - the common text, or "" if that layer has none
    overridden       - True when BOTH layers have text and they differ, i.e. the
                       per-program text hides a different common text
    """
    chosen = merge.lookup_comment(device, per_program, common)
    program_text = merge.comment_text(per_program[device]) if device in per_program else ""
    common_text = merge.comment_text(common[device]) if device in common else ""
    if chosen is None:
        source = "none"
    else:
        source = "program" if device in per_program else "common"
    return {
        "comment": merge.comment_text(chosen) if chosen else "",
        "source": source,
        "program_comment": program_text,
        "common_comment": common_text,
        "overridden": bool(program_text and common_text and program_text != common_text),
        "used_in": 0,
    }


def export_project(gx3_path, output_folder):
    """Convert one .gx3 file into '<name>.md' inside output_folder. Returns the Markdown path.

    Read-only with respect to the project: the .gx3 is only read (the library
    unpacks it into a .gx3_cache folder next to it). Nothing talks to a PLC.
    """
    gx3_path = Path(gx3_path)
    if not gx3_path.is_file():
        raise FileNotFoundError(f"No such file: {gx3_path}")
    output_folder = Path(output_folder)
    output_folder.mkdir(parents=True, exist_ok=True)

    root = reader.open_project(gx3_path)
    project = build_project_data(gx3_path, root)
    markdown = writer.write_markdown(project)

    out_file = output_folder / f"{gx3_path.stem}.md"
    out_file.write_text(markdown, encoding="utf-8")  # utf-8 explicitly: comments are Japanese
    return out_file
