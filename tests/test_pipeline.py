import datetime as dt
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "src")]

import build  # noqa: E402
from metrics import summarize  # noqa: E402
from parse import InvalidExport, parse_export  # noqa: E402
from seasons import season_label, season_start  # noqa: E402

HEAD = "id,status,check_in,guests,bed_nights,total,created_on,channel\n"
ROW = "a1,Confirmed,2026-12-10,2,6,3000,2026-08-01,Direct\n"


class ParseTest(unittest.TestCase):
    def test_both_formats_give_the_same_record(self):
        other = (HEAD + ROW).replace(",", ";").replace("2026-12-10", "10/12/2026").replace("2026-08-01", "01/08/2026")
        self.assertEqual(parse_export((HEAD + ROW).encode()), parse_export(other.encode()))

    def test_repeated_id_is_counted_once(self):
        self.assertEqual(len(parse_export((HEAD + ROW + ROW).encode())), 1)

    def test_rejects_missing_columns(self):
        with self.assertRaisesRegex(InvalidExport, "missing columns"):
            parse_export(b"id,status\n1,Confirmed\n")

    def test_rejects_a_file_with_many_bad_rows(self):
        with self.assertRaisesRegex(InvalidExport, "could not be read"):
            parse_export((HEAD + ROW + ROW.replace("a1", "a2").replace("2026-12-10", "soon")).encode())


class MetricsTest(unittest.TestCase):
    def test_tentative_nights_stay_out_of_confirmed(self):
        rows = parse_export((HEAD + ROW + ROW.replace("a1,Confirmed", "a2,Tentative")).encode())
        s = summarize(rows, rows, dt.date(2026, 11, 1), dt.date(2025, 11, 1), dt.date(2026, 12, 1), ["Direct"])
        self.assertEqual((s["nights"], s["tentative"], s["rate"]), (6, 6, 500))
        self.assertEqual(s["pacing"][-1], 6)

    def test_season_changes_in_may(self):
        self.assertEqual(season_label(season_start(dt.date(2027, 4, 30))), "26/27")
        self.assertEqual(season_label(season_start(dt.date(2027, 5, 1))), "27/28")


class BuildTest(unittest.TestCase):
    def run_build(self, failing):
        with tempfile.TemporaryDirectory() as d, mock.patch.object(build.time, "sleep"), \
                mock.patch.dict(os.environ, {"SIMULATE_FAILURE": failing}), mock.patch.object(build, "alert"):
            out = Path(d) / "index.html"
            try:
                return build.build(dt.date(2026, 12, 1), out), out.read_text(encoding="utf-8")
            except SystemExit:
                return None, out.exists()

    def test_healthy_run_has_no_problems(self):
        self.assertEqual(self.run_build("")[0], [])

    def test_one_broken_source_does_not_block_the_rest(self):
        problems, html = self.run_build("cedar")
        self.assertEqual(len(problems), 1)
        self.assertIn("Northwind Lodge", html)

    def test_nothing_is_written_when_every_source_fails(self):
        self.assertEqual(self.run_build("north,cedar,summit"), (None, False))

    def test_builds_on_any_week_of_the_year(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.object(build, "alert"):
            for week in range(53):
                build.build(dt.date(2027, 1, 1) + dt.timedelta(weeks=week), Path(d) / "i.html")


if __name__ == "__main__":
    unittest.main()
