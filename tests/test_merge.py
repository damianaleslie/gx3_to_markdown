"""Tests for merge.py. Run from the project root with:  python -m unittest discover tests -v"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from gx3_to_md import merge  # noqa: E402


class LookupTests(unittest.TestCase):
    def setUp(self):
        self.common = {"M220": {5: "common"}, "X1": {5: "x one"}}
        self.program = {"M220": {5: "program"}}

    def test_program_beats_common(self):
        self.assertEqual(merge.lookup_comment("M220", self.program, self.common), {5: "program"})

    def test_falls_back_to_common(self):
        self.assertEqual(merge.lookup_comment("X1", self.program, self.common), {5: "x one"})

    def test_missing_is_none(self):
        self.assertIsNone(merge.lookup_comment("X99", self.program, self.common))


class SplitLayersTests(unittest.TestCase):
    def test_biggest_file_is_common(self):
        files = {"a_DC.db": {"M1": {5: "x"}}, "b_DC.db": {"M1": {5: "y"}, "M2": {5: "z"}}}
        common, program = merge.split_layers(files)
        self.assertEqual(common, files["b_DC.db"])
        self.assertEqual(program, {"M1": {5: "x"}})

    def test_empty(self):
        self.assertEqual(merge.split_layers({}), ({}, {}))


class CommentTextTests(unittest.TestCase):
    def test_joins_languages_and_drops_duplicates(self):
        self.assertEqual(merge.comment_text({5: "A", 6: "B"}), "A / B")
        self.assertEqual(merge.comment_text({5: "A", 6: "A"}), "A")
        self.assertEqual(merge.comment_text({5: " ", 6: "B"}), "B")


class DeviceNameTests(unittest.TestCase):
    def test_plain_and_conditions(self):
        self.assertEqual(merge.device_names("SM403 AND /M4503"), ["SM403", "M4503"])

    def test_constants_ignored(self):
        self.assertEqual(merge.device_names("K10"), [])
        self.assertEqual(merge.device_names("H1F"), [])
        self.assertEqual(merge.device_names("TRUE"), [])

    def test_indexed_skipped(self):
        self.assertEqual(merge.device_names("D100Z1"), [])
        self.assertEqual(merge.device_names("ZR0Z0"), [])

    def test_digit_specifier(self):
        self.assertEqual(merge.device_names("K4M0"), ["M0"])
        self.assertEqual(merge.device_names("K8Y20"), ["Y20"])

    def test_bit_of_word(self):
        self.assertEqual(merge.device_names("D0.1"), ["D0.1"])

    def test_hex_addresses(self):
        self.assertEqual(merge.device_names("Y1270 AND X12A0"), ["Y1270", "X12A0"])

    def test_buffer_memory(self):
        self.assertEqual(merge.device_names("U8\\G16629"), ["U8\\G16629"])

    def test_comparison_condition(self):
        self.assertEqual(merge.device_names("D> D450 K100 OR MEP(= K25 D5010)"), ["D450", "D5010"])

    def test_rung_devices_merges_condition_and_operands(self):
        ins = {"condition": "P M900", "operands": ["D450"]}
        self.assertEqual(merge.rung_devices(ins), ["M900", "D450"])

    def test_coil_target_in_device_field(self):
        ins = {"condition": "M461 AND /M463", "operands": None, "device": "Y41"}
        self.assertEqual(merge.rung_devices(ins), ["M461", "M463", "Y41"])

    def test_natural_sort(self):
        names = ["D10", "D2", "M1", "X1A", "X9"]
        self.assertEqual(sorted(names, key=merge.natural_key), ["D2", "D10", "M1", "X9", "X1A"])


if __name__ == "__main__":
    unittest.main()
