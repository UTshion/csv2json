"""Run: PYTHONPATH=src python3 -m unittest discover -s tests"""

import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from csv2json import progress

SRC = Path(__file__).resolve().parent.parent / "src"


class Terminal(io.StringIO):
    encoding = "utf-8"

    def isatty(self):
        return True


class Layout(unittest.TestCase):
    def test_line_never_wraps(self):
        for columns in (10, 20, 40, 80, 200):
            for total in (None, 1000):
                line = progress.layout(
                    columns, "▬╍╍╍", "Reading とても長い名前の売上データ.csv", "詳細", 420, total, 3
                )
                self.assertLess(progress.width("".join(t for t, _ in line)), columns)

    def test_bar_grows_by_eighths(self):
        self.assertEqual(progress.bar(0, 4), ("", "····"))
        self.assertEqual(progress.bar(0.5, 4), ("██", "··"))
        self.assertEqual(progress.bar(0.28125, 4), ("█▏", "··"))
        self.assertEqual(progress.bar(1, 4), ("████", ""))


class Drawing(unittest.TestCase):
    def draw(self, env):
        out = Terminal()
        console = mock.patch.object(progress, "_windows_escapes", return_value=True)  # the fake terminal has no handle
        with mock.patch.dict(os.environ, env, clear=True), mock.patch.object(progress, "DELAY_SECONDS", 0), console:
            with progress.Progress("reading", "Reading", total=4, stream=out) as p:
                p.done = 2
                if p.active:
                    p._draw()
        return out.getvalue()

    def test_cursor_comes_back(self):
        text = self.draw({"TERM": "xterm"})
        self.assertIn(" 50%", text)
        self.assertTrue(text.endswith(progress.SHOW))

    def test_quiet_in_ci_and_dumb_terminals(self):
        self.assertEqual(self.draw({"TERM": "xterm", "CI": "true"}), "")
        self.assertEqual(self.draw({"TERM": "dumb"}), "")

    def test_no_color(self):
        text = self.draw({"TERM": "xterm", "NO_COLOR": "1"})
        self.assertNotIn(progress.ACCENT, text)
        self.assertNotIn(progress.DIM, text)


class Command(unittest.TestCase):
    def test_piped_output_is_only_the_file_list(self):
        with tempfile.TemporaryDirectory() as d:
            files = Path(d) / "csv_files"
            files.mkdir()
            (files / "a.csv").write_text("名前,x\n値,1\n", encoding="utf-8")
            (files / "b.csv").write_text("", encoding="utf-8")
            done = subprocess.run(
                [sys.executable, "-m", "csv2json", "--all"], cwd=d, capture_output=True, text=True,
                env={**os.environ, "PYTHONPATH": str(SRC)},
            )
            self.assertEqual((done.returncode, done.stderr), (0, ""))
            self.assertEqual(len(done.stdout.splitlines()), 2)
            with open(Path(d) / "output" / "a.json", encoding="utf-8") as f:
                self.assertEqual(json.load(f), [{"名前": "値", "x": "1"}])


if __name__ == "__main__":
    unittest.main()
