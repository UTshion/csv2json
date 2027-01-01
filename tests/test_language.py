"""Run: PYTHONPATH=src python3 -m unittest discover -s tests"""

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from csv2json import lang

SRC = Path(__file__).resolve().parent.parent / "src"
JAPANESE = r"[ぁ-んァ-ヶ一-龠]"


class Choice(unittest.TestCase):
    def setUp(self):
        self.addCleanup(setattr, lang, "LANG", "en")
        system = mock.patch.object(lang, "system_language", return_value=None)
        self.system = system.start()
        self.addCleanup(system.stop)

    def choose(self, *argv, **env):
        return lang.choose(list(argv), "CSV2JSON_LANG", env)

    def test_names(self):
        for name, want in {"ja": "ja", "ja_JP.UTF-8": "ja", "ja-JP": "ja", "Japanese_Japan.932": "ja",
                           "en_US.UTF-8": "en", "C": "en", "jav": "en", "fr": "en", "": None, "auto": None}.items():
            self.assertEqual(lang.language_of(name), want, name)

    def test_order(self):
        self.assertEqual(self.choose("--lang", "en", CSV2JSON_LANG="ja"), "en")
        self.assertEqual(self.choose("--lang=ja", LANG="en_US.UTF-8"), "ja")
        self.assertEqual(self.choose("--lang=auto", CSV2JSON_LANG="ja", LANG="en_US.UTF-8"), "ja")
        self.assertEqual(self.choose(LC_ALL="C", LANG="ja_JP.UTF-8"), "en")
        self.assertEqual(self.choose(LC_MESSAGES="ja_JP.UTF-8", LANG="en_US.UTF-8"), "ja")
        self.assertEqual(self.choose(LANGUAGE="ja:en", LANG="en_US.UTF-8"), "ja")
        self.assertEqual(self.choose(), "en")
        self.system.return_value = "ja"
        self.assertEqual(self.choose(), "ja")
        self.assertEqual(self.choose(LANG="en_US.UTF-8"), "en")

    def test_the_real_system_answers(self):
        mock.patch.stopall()
        self.assertIn(lang.system_language(), ("ja", "en", None))


class Command(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)

    def run_cli(self, *args, **env):
        clean = {k: v for k, v in os.environ.items() if not k.startswith(("LC_", "LANG", "CSV2JSON"))}
        done = subprocess.run(
            [sys.executable, "-m", "csv2json", *args], cwd=self.dir, capture_output=True, encoding="utf-8",
            env={**clean, "PYTHONPATH": str(SRC), "PYTHONIOENCODING": "utf-8", "LANG": "en_US.UTF-8", **env},
        )
        return done.returncode, done.stdout, done.stderr

    def both(self, *args):
        en, ja = self.run_cli(*args, "--lang", "en"), self.run_cli(*args, "--lang", "ja")
        self.assertEqual(en[0], ja[0])
        self.assertNotRegex(en[1] + en[2], JAPANESE)
        self.assertRegex(ja[1] + ja[2], JAPANESE)
        return en, ja

    def test_help_and_errors(self):
        self.assertEqual(self.both("--help")[1][0], 0)
        self.assertEqual(self.both("missing.csv")[1][0], 1)
        self.assertEqual(self.both("--all")[1][0], 1)
        self.assertEqual(self.both("--format", "xml")[1][0], 2)
        self.assertEqual(self.both("--indent", "x")[1][0], 2)
        self.assertEqual(self.run_cli("--lang", "fr")[0], 2)

    def test_environment(self):
        self.assertRegex(self.run_cli("missing.csv", LANG="ja_JP.UTF-8")[2], JAPANESE)
        self.assertRegex(self.run_cli("missing.csv", CSV2JSON_LANG="ja")[2], JAPANESE)
        self.assertNotRegex(self.run_cli("missing.csv", CSV2JSON_LANG="en", LANG="ja_JP.UTF-8")[2], JAPANESE)

    def test_output_that_cannot_hold_japanese(self):
        code, out, _ = self.run_cli("--help", "--lang", "ja", PYTHONIOENCODING="cp1252")
        self.assertEqual(code, 0)
        self.assertRegex(out, JAPANESE)

    def test_files_are_the_same(self):
        (self.dir / "csv_files").mkdir()
        (self.dir / "csv_files" / "a.csv").write_text("名前,x\n値,1\n", encoding="utf-8")
        for fmt in ("json", "jsonl", "txt"):
            made = []
            for code in ("en", "ja"):
                code_, out, err = self.run_cli("--all", "--format", fmt, "--lang", code)
                self.assertEqual((code_, err), (0, ""))
                made.append((out, (self.dir / "output" / f"a.{fmt}").read_bytes()))
            self.assertEqual(made[0], made[1])


if __name__ == "__main__":
    unittest.main()
