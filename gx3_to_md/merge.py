"""merge.py - attaches comments to device addresses.

This file is pure Python: it never imports the gx3cli library, so we can test it
with tiny made-up dictionaries, no PLC project needed.
"""

import re


def lookup_comment(device, program_comments, common_comments):
    """Return the comment texts for one device, or None if it has no comment.

    device            - a device name like "M220"
    program_comments  - {device: {language number: text}} for the program being read
    common_comments   - the same shape, shared by all programs

    Return the {language number: text} dictionary for the device, or None.
    """
    # Rule: the more specific layer wins. A per-program comment is written for
    # that program, so it beats the common (project-wide) comment. If the program
    # has nothing for this device we fall back to the common one.
    # UNVERIFIED: not yet checked against what GX Works3 actually displays.
    if device in program_comments:
        return program_comments[device]
    if device in common_comments:
        return common_comments[device]
    return None


def split_layers(comment_files):
    """Split {file name: {device: texts}} into (common, per_program).

    In the sample the biggest comment file is the project-wide (common) one and
    the others are per-program. All the per-program files are merged into one
    dictionary (files in name order; the first file to mention a device wins).
    UNVERIFIED: which program owns which per-program file is not known yet, so
    the per-program layer is applied to every program.
    """
    if not comment_files:
        return {}, {}
    names = sorted(comment_files, key=lambda n: (-len(comment_files[n]), n))
    common = comment_files[names[0]]
    per_program = {}
    for name in sorted(names[1:]):
        for device, texts in comment_files[name].items():
            per_program.setdefault(device, texts)
    return common, per_program


def comment_text(texts):
    """Turn {language number: text} into one display string.

    The sample shows language 5 and 6 do NOT reliably mean Japanese/English, so
    we keep every distinct non-empty text, in language-number order, joined by " / ".
    Example: {5: "ユニット上昇端", 6: "UNIT UP END"} -> "ユニット上昇端 / UNIT UP END"
    """
    parts = []
    for language in sorted(texts):
        text = (texts[language] or "").strip()
        if text and text not in parts:
            parts.append(text)
    return " / ".join(parts)


# ---------------------------------------------------------------------------
# Finding device names inside instruction text
# ---------------------------------------------------------------------------

# Devices whose address is written in hexadecimal (digits 0-9 and A-F).
_HEX_PREFIXES = ("SB", "SW", "DX", "DY", "X", "Y", "B", "W")
# Devices whose address is plain decimal. Z (index register) is left out on purpose.
_DEC_PREFIXES = ("LTC", "LTS", "LCC", "LCS", "STC", "STS", "LT", "LC", "ST",
                 "SM", "SD", "ZR", "M", "L", "F", "V", "D", "R", "T", "C", "S")

_DEVICE_RE = re.compile(
    r"(?<![A-Za-z0-9_\\.])"                                   # not in the middle of a word
    r"(?:(?P<hex>" + "|".join(_HEX_PREFIXES) + r")(?P<hexnum>[0-9A-F]+)"
    r"|(?P<dec>" + "|".join(_DEC_PREFIXES) + r")(?P<decnum>[0-9]+))"
    r"(?P<bit>\.[0-9A-F])?"                                   # bit of a word, like D0.1
    r"(?![0-9A-Za-z\\])"                                      # nothing glued on the end
    # (so "D100Z1", an indexed address, is skipped: its real address changes at runtime)
)
_BUFFER_RE = re.compile(r"(?<![A-Za-z0-9_])U[0-9A-F]+\\G[0-9]+(?![0-9A-Za-z])")
# "K4M0" means "4 digits of bits starting at M0"; drop the "K4" so M0 is found.
_DIGIT_SPEC_RE = re.compile(r"\bK[1-8](?=[A-Z])")


def device_names(text):
    """Return the device names found in a piece of instruction text, in order, no repeats.

    Works on operands ("K4M0", "D100", "U8\\G16629") and on whole conditions
    ("SM403 AND /M4503"). Constants (K10, H1F) are not devices and are ignored.
    """
    text = _DIGIT_SPEC_RE.sub(" ", text)
    found = []
    for match in _DEVICE_RE.finditer(text):
        found.append((match.start(), match.group(0)))
    for match in _BUFFER_RE.finditer(text):
        found.append((match.start(), match.group(0)))
    found.sort()
    names = []
    for _position, name in found:
        if name not in names:
            names.append(name)
    return names


def rung_devices(instruction):
    """All device names used by one instruction (its condition plus its operands)."""
    names = []
    # A plain coil (OUT M401) has no operands; its target is in "device".
    texts = [instruction.get("condition") or ""] + list(instruction.get("operands") or [])
    texts.append(instruction.get("device") or "")
    for text in texts:
        for name in device_names(text):
            if name not in names:
                names.append(name)
    return names


def natural_key(device):
    """Sort key so D2 comes before D10 and devices group by type (D..., M..., X...)."""
    match = re.fullmatch(r"([A-Z]+)([0-9A-F]+)(?:\.([0-9A-F]))?", device)
    if not match:  # e.g. buffer memory "U8\\G16629": just sort by text
        return ("~", 0, 0, device)
    prefix, number, bit = match.groups()
    base = 16 if prefix in _HEX_PREFIXES else 10
    return (prefix, int(number, base), int(bit, 16) if bit else -1, device)


if __name__ == "__main__":
    # A tiny self-check you can run with:  python gx3_to_md/merge.py
    common = {"M220": {5: "common text"}}
    program = {"M220": {5: "program text"}, "M0": {5: "only in program"}}

    print("M220 ->", lookup_comment("M220", program, common))
    print("M0   ->", lookup_comment("M0", program, common))
    print("X99  ->", lookup_comment("X99", program, common))
