import io
import random
import subprocess
import sys
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest.mock import patch

from vin_check import cli

ALLOWLIST = b"0123456789ABCDEFGHJKLMNPRSTUVWXYZ"
VALUES = dict(zip(ALLOWLIST, (0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 1, 2, 3, 4, 5, 6, 7, 8, 1, 2, 3, 4, 5, 7, 9, 2, 3, 4, 5, 6, 7, 8, 9)))
WEIGHTS = (8, 7, 6, 5, 4, 3, 2, 10, 0, 9, 8, 7, 6, 5, 4, 3, 2)
CLEAN = b"1G4AH59H45G118341"
USAGE = (2, "", "usage: vin-check <path>\n")
HELP = (0, "vin-check <path>\nCheck one saved 17-character VIN using the integer remainder from 49 CFR 565.15.\n", "")


def check_character(vin):
    return b"0123456789X"[sum(VALUES[c] * w for c, w in zip(vin, WEIGHTS)) % 11]


class CliTests(unittest.TestCase):
    def invoke(self, args, data=b"", mode=0o100644, lstat_error=None):
        out, err = io.StringIO(), io.StringIO()
        with patch.object(sys, "argv", ["vin-check"] + args), \
             patch.object(cli.os, "lstat", side_effect=lstat_error, return_value=type("Stat", (), {"st_mode": mode})()) as stat, \
             patch.object(cli.os, "open", return_value=42) as opened, \
             patch.object(cli.os, "read", return_value=data) as read, \
             patch.object(cli.os, "close") as close, \
             redirect_stdout(out), redirect_stderr(err):
            result = cli.main()
        return (result, out.getvalue(), err.getvalue()), stat, opened, read, close

    def data_result(self, data):
        result, _, opened, read, close = self.invoke(["file"], data)
        opened.assert_called_once_with("file", cli.os.O_RDONLY)
        read.assert_called_once_with(42, 65)
        close.assert_called_once_with(42)
        return result

    def assert_error(self, data, error):
        self.assertEqual(self.data_result(data), (1, "error " + error + "\n", ""))

    def test_no_args_usage(self):
        result, stat, _, _, _ = self.invoke([])
        self.assertEqual(result, USAGE)
        stat.assert_not_called()

    def test_two_paths_usage(self):
        result, stat, opened, _, _ = self.invoke(["a", "b"])
        self.assertEqual(result, USAGE)
        stat.assert_not_called()
        opened.assert_not_called()

    def test_unknown_flag_usage(self):
        self.assertEqual(self.invoke(["--nope"])[0], USAGE)

    def test_newline_in_flag_usage(self):
        self.assertEqual(self.invoke(["--nope\nx"])[0], USAGE)

    def test_help_short(self):
        result, stat, _, _, _ = self.invoke(["-h"])
        self.assertEqual(result, HELP)
        stat.assert_not_called()

    def test_help_long(self):
        result, stat, _, _, _ = self.invoke(["--help"])
        self.assertEqual(result, HELP)
        stat.assert_not_called()

    def test_help_with_path(self):
        result, stat, _, _, _ = self.invoke(["-h", "missing"])
        self.assertEqual(result, USAGE)
        stat.assert_not_called()

    def test_path_newline_usage(self):
        self.assertEqual(self.invoke(["a\nb"])[0], USAGE)

    def test_path_cr_usage(self):
        self.assertEqual(self.invoke(["a\rb"])[0], USAGE)

    def test_path_nul_usage(self):
        self.assertEqual(self.invoke(["a\0b"])[0], USAGE)

    def test_dash_is_filename(self):
        result, stat, _, _, _ = self.invoke(["-"], lstat_error=FileNotFoundError())
        self.assertEqual(result, (1, "error unreadable\n", ""))
        stat.assert_called_once_with("-")

    def test_missing_unreadable(self):
        self.assertEqual(self.invoke(["missing"], lstat_error=FileNotFoundError())[0], (1, "error unreadable\n", ""))

    def test_symlink_not_opened(self):
        result, _, opened, _, _ = self.invoke(["link"], mode=0o120777)
        self.assertEqual(result, (1, "symlink: link\n", ""))
        opened.assert_not_called()

    def test_directory_unreadable(self):
        result, _, opened, _, _ = self.invoke(["dir"], mode=0o040755)
        self.assertEqual(result, (1, "error unreadable\n", ""))
        opened.assert_not_called()

    def test_nonregular_unreadable(self):
        self.assertEqual(self.invoke(["pipe"], mode=0o010600)[0], (1, "error unreadable\n", ""))

    def test_clean_sample_bytes(self):
        with open("samples/clean.txt", "rb") as sample:
            self.assertEqual(self.data_result(sample.read()), (0, "vin " + CLEAN.decode() + "\n", ""))

    def test_clean_sample_no_lf(self):
        self.assertEqual(self.data_result(CLEAN), (0, "vin " + CLEAN.decode() + "\n", ""))

    def test_fail_sample_bytes(self):
        with open("samples/fail-check.txt", "rb") as sample:
            self.assert_error(sample.read(), "bad-check")

    def test_only_check_character_4_passes(self):
        for char in b"0123456789X":
            vin = CLEAN[:8] + bytes([char]) + CLEAN[9:]
            expected = (0, "vin " + vin.decode() + "\n", "") if char == ord("4") else (1, "error bad-check\n", "")
            self.assertEqual(self.data_result(vin), expected)

    def test_last_character_change_bad_check(self):
        self.assert_error(b"1G4AH59H45G118342", "bad-check")

    def test_every_allowlisted_character_can_appear(self):
        for char in ALLOWLIST:
            vin = bytes([char]) + CLEAN[1:]
            vin = vin[:8] + bytes([check_character(vin)]) + vin[9:]
            self.assertEqual(self.data_result(vin), (0, "vin " + vin.decode() + "\n", ""))

    def test_module_entry(self):
        proc = subprocess.run([sys.executable, "-B", "-m", "vin_check", "samples/clean.txt"], capture_output=True, text=True)
        self.assertEqual((proc.returncode, proc.stdout, proc.stderr), (0, "vin " + CLEAN.decode() + "\n", ""))

    def test_cli_module_entry(self):
        proc = subprocess.run([sys.executable, "-B", "-m", "vin_check.cli", "samples/clean.txt"], capture_output=True, text=True)
        self.assertEqual((proc.returncode, proc.stdout, proc.stderr), (0, "vin " + CLEAN.decode() + "\n", ""))

    def test_fuzz_seed_3112(self):
        rng = random.Random(3112)
        for index in range(200):
            alphabet = bytes(range(256)) if index % 20 == 0 else ALLOWLIST + b"ioq -\n\r"
            limit = 80 if index % 20 == 0 else 40
            data = bytes(rng.choice(alphabet) for _ in range(rng.randint(0, limit)))
            result, out, err = self.data_result(data)
            self.assertEqual(err, "")
            self.assertIn(result, (0, 1))
            if result == 0:
                vin = data[:-1] if data.endswith(b"\n") else data
                self.assertEqual(out, "vin " + vin.decode("ascii") + "\n")
                self.assertEqual(vin[8], check_character(vin))
            else:
                self.assertIn(out, ("error too-large\n", "error bad-char\n", "error bad-length\n", "error bad-check\n"))


ERROR_CASES = {
    "65_too_large": (b"1" * 65, "too-large"),
    "64_digits_bad_length": (b"1" * 64, "bad-length"),
    "63_digits_plus_lf_bad_length": (b"1" * 63 + b"\n", "bad-length"),
    "empty_bad_length": (b"", "bad-length"),
    "16_legal_bad_length": (b"1G4AH59H45G11834", "bad-length"),
    "18_legal_bad_length": (b"1G4AH59H45G1183411", "bad-length"),
    "hyphen_17_bad_char": (b"1G4AH59H4-G118341", "bad-char"),
    "short_hyphen_bad_char": (b"1-", "bad-char"),
    "space_bad_char": (CLEAN[:8] + b" " + CLEAN[9:], "bad-char"),
    "tab_bad_char": (CLEAN[:8] + b"\t" + CLEAN[9:], "bad-char"),
    "lowercase_bad_char": (b"1g4AH59H45G118341", "bad-char"),
    "I_bad_char": (b"1G4AH59HI5G118341", "bad-char"),
    "O_bad_char": (b"1G4AH59HO5G118341", "bad-char"),
    "Q_bad_char": (b"1G4AH59HQ5G118341", "bad-char"),
    "crlf_bad_char": (CLEAN + b"\r\n", "bad-char"),
    "two_lf_bad_char": (CLEAN + b"\n\n", "bad-char"),
    "nul_bad_char": (CLEAN[:16] + b"\0", "bad-char"),
    "non_ascii_bad_char": (b"\xc3" + CLEAN[1:], "bad-char"),
}


def make_error_test(data, error):
    def test(self):
        self.assert_error(data, error)
    return test


for name, (data, error) in ERROR_CASES.items():
    setattr(CliTests, "test_" + name, make_error_test(data, error))


def make_pass_test(vin):
    def test(self):
        self.assertEqual(self.data_result(vin), (0, "vin " + vin.decode() + "\n", ""))
    return test


for remainder, vin in enumerate((b"0G4AH59H05G118343", b"0G4AH59H15G118349", b"0G4AH59H25G118344", b"1G4AH59H35G118346", b"1G4AH59H45G118341", b"0G4AH59H55G118340", b"0G4AH59H65G118346", b"1G4AH59H75G118351", b"0G4AH59H85G118347", b"0G4AH59H95G118342", b"1G4AH59HX5G118344")):
    setattr(CliTests, "test_pass_remainder_" + str(remainder), make_pass_test(vin))
