"""merge.py - attaches comments to device addresses.

This file is pure Python: it never imports the gx3cli library, so we can test it
with tiny made-up dictionaries, no PLC project needed.
"""


def lookup_comment(device, program_comments, common_comments):
    """Return the comment texts for one device, or None if it has no comment.

    device            - a device name like "M220"
    program_comments  - {device: {language number: text}} for the program being read
    common_comments   - the same shape, shared by all programs

    Return the {language number: text} dictionary for the device, or None.
    """
    # TODO(human): decide the lookup order between program_comments and
    # common_comments, and return the right entry (or None).
    return None


if __name__ == "__main__":
    # A tiny self-check you can run with:  python gx3_to_md/merge.py
    common = {"M220": {5: "common text"}}
    program = {"M220": {5: "program text"}, "M0": {5: "only in program"}}

    print("M220 ->", lookup_comment("M220", program, common))
    print("M0   ->", lookup_comment("M0", program, common))
    print("X99  ->", lookup_comment("X99", program, common))
