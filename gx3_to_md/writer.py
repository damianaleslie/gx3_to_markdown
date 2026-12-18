"""writer.py - turns plain Python data into the final Markdown text.

Pure Python (no gx3cli import). It receives one dictionary, built by exporter.py:

    project = {
      "name": "Stud-Bolt-Tightening-L3",       # file name without .gx3
      "source": "C:\\...\\file.gx3",
      "exported": "2026-12-18 10:00",
      "library_version": "0.4.0",
      "programs": [                              # in display order
          {"name": "001", "rungs": [ {...rung...}, ... ]},
      ],
      "devices": {"M200": {"comment", "source", "program_comment", "common_comment",
                           "overridden", "used_in"}},
      "parameters": {"sections": [...], "modules": [...]},
    }

and each rung is:

    {"step": 5, "pos": 2048, "title": "rung comment",
     "instructions": [ {"opcode", "text", "diagnostic"} ],   # text = "condition -> action"
     "devices": ["M0", "D100"],                              # devices used, in order
     "comments": {"M0": "text or None"},
     "overridden": ["M0"]}          # devices whose per-program comment hides a different common one
"""

from .merge import natural_key

LEGEND = """\
- `A -> OUT Y10` reads: when condition `A` is true, the instruction on the right runs.
- `/X1` is a normally-closed (NC) contact: true when `X1` is OFF. `X1` alone is normally-open (true when ON).
- `AND` = contacts in series, `OR` = contacts in parallel. A leading `P` means a rising-edge (pulse) contact.
- `TRUE` means no condition: the instruction runs every scan.
- Device prefixes: X input, Y output, M internal relay, L latch relay, B link relay, D data register,
  W link register, T timer, C counter, SM/SD special relay/register, `U8\\G16629` = buffer memory of unit U8.
- Comments are shown as stored in the project. A device can have text in more than one language;
  all distinct texts are shown separated by ` / `. (Language numbers 5/6 are not reliably Japanese/English.)
- Two comment layers exist: PROGRAM comments and COMMON (project-wide) comments. When both exist, the
  program comment is shown. A device marked `*` has a program comment that differs from its common comment;
  the Device dictionary lists both texts for it. (Which layer GX Works3 itself prefers is not yet verified.)
- Indexed addresses such as `D100Z1` are not given a comment, because the real address changes at runtime.
- `step` is the step number GX Works3 shows; `pos` is the internal row offset."""


def _anchor(text):
    """Make a Markdown link anchor for a heading (GitHub style, simplified)."""
    keep = [c.lower() if c.isalnum() else "-" for c in text]
    return "".join(keep).strip("-")


def write_markdown(project):
    """Return the whole Markdown document as one string."""
    out = []
    add = out.append

    programs = project["programs"]
    rung_count = sum(len(p["rungs"]) for p in programs)

    # --- 1. Header --------------------------------------------------------
    add(f"# GX Works3 project export: {project['name']}")
    add("")
    add(f"- Source file: `{project['source']}`")
    add(f"- Exported: {project['exported']}")
    add(f"- Programs: {len(programs)}   Rungs: {rung_count}   Devices used: {len(project['devices'])}")
    add(f"- Converted by gx3_to_md using gx3-cli-mcp {project['library_version']}")
    add("")
    add("> **Advisory static analysis.** This text was decoded from the project file without "
        "GX Works3 and without a PLC. Anything marked `diagnostic` was not fully decoded. "
        "Verify important details in GX Works3.")
    add("")

    # --- 2. Legend --------------------------------------------------------
    add("## How to read this file")
    add("")
    add(LEGEND)
    add("")

    # --- 3. Table of contents --------------------------------------------
    add("## Contents")
    add("")
    for program in programs:
        title = f"Program {program['name']}"
        add(f"- [{title}](#{_anchor(title)}) ({len(program['rungs'])} rungs)")
    add("- [Device dictionary](#device-dictionary)")
    add("- [Parameters](#parameters)")
    add("")

    # --- 4. Programs ------------------------------------------------------
    for program in programs:
        add(f"## Program {program['name']}")
        add("")
        for rung in program["rungs"]:
            where = f"step {rung['step']}" if rung["step"] is not None else f"pos {rung['pos']}"
            title = f" - {rung['title'].strip()}" if rung["title"].strip() else ""
            add(f"### {program['name']} / {where}{title}")
            add("")
            add("```")
            for instruction in rung["instructions"]:
                line = instruction["text"]
                if instruction["diagnostic"]:
                    line += f"   # diagnostic: {instruction['diagnostic']}"
                add(line)
            add("```")
            described = [d for d in rung["devices"] if rung["comments"].get(d)]
            if described:
                add("")
                add("Devices: " + "; ".join(
                    f"`{d}`{'*' if d in rung['overridden'] else ''} {rung['comments'][d]}" for d in described))
            add("")

    # --- 5. Device dictionary --------------------------------------------
    add("## Device dictionary")
    add("")
    overridden = [d for d, i in project["devices"].items() if i["overridden"]]
    add("Every device used in the logic, with its comment. `Used` = number of instructions using it.")
    add("`Source` says which layer the shown comment came from. "
        f"{len(overridden)} device(s) are marked `program (overrides common)`: both texts are listed.")
    add("")
    add("| Device | Comment shown | Source | Program comment | Common comment | Used |")
    add("|---|---|---|---|---|---|")
    for device in sorted(project["devices"], key=natural_key):
        info = project["devices"][device]
        source = info["source"]
        if info["overridden"]:
            source = "program (overrides common)"
        elif info["source"] == "none":
            source = "no comment"
        add(f"| `{device}` | {_cell(info['comment'])} | {source} | "
            f"{_cell(info['program_comment'])} | {_cell(info['common_comment'])} | {info['used_in']} |")
    add("")

    # --- 6. Parameters ----------------------------------------------------
    add("## Parameters")
    add("")
    parameters = project["parameters"]
    for section in parameters["sections"]:
        add(f"### {section['title']}")
        add("")
        add("```")
        out.extend(line.rstrip() for line in section["lines"])
        while out[-1] == "":  # no blank lines at the end of the block
            out.pop()
        add("```")
        add("")
    if parameters["modules"]:
        add("### Intelligent module parameter values")
        add("")
        for module in parameters["modules"]:
            add(f"#### {module['model'] or module['parameter_db']} "
                f"(base {module['base']}, slot {module['slot']}, head I/O {module['head_io']}, "
                f"buffer {module['buffer_unit']})")
            add("")
            if module["note"]:
                add(module["note"])
                add("")
            if module["settings"]:
                add("```")
                for s in module["settings"]:
                    index = f" [{s['index']}]" if s["index"] not in ("", "1", "None") else ""
                    add(f"{s['table']}.{s['label']}{index} = {s['value']}")
                add("```")
                add("")

    return "\n".join(out) + "\n"


def _cell(text):
    """Make text safe inside a Markdown table cell."""
    return text.replace("|", "\\|").replace("\n", " ")
