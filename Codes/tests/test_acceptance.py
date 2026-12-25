"""Independent acceptance checks through the public SafeStream CLI."""

import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest


PROJECT_ROOT = Path(__file__).resolve().parents[2]
SOURCE_ENTRY = PROJECT_ROOT / "Codes" / "safestream_replay.py"


def frame(body):
    payload = json.dumps(body, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    return b"\x1e" + payload + b"\n"


def record(asset_tag, location):
    return frame({"kind": "record", "asset_tag": asset_tag, "location": location})


def terminal(count):
    return frame({"kind": "end", "record_count": count})


class AcceptanceTests(unittest.TestCase):
    def setUp(self):
        executable = os.environ.get("SAFESTREAM_TEST_EXE")
        if executable:
            self.entry = [str(Path(executable).resolve(strict=True))]
        else:
            self.entry = [sys.executable, "-B", str(SOURCE_ENTRY)]

        temporary = self.enterContext(
            TemporaryDirectory(prefix="temporary acceptance ", dir=PROJECT_ROOT)
        )
        self.test_path = Path(temporary)
        self.working_path = self.test_path / "other working directory"
        self.working_path.mkdir()
        self.stream = self.test_path / "inventory stream.jsonseq"
        self.schedule = self.test_path / "arrival schedule.json"

    def cli(self, *args):
        env = os.environ.copy()
        if os.environ.get("SAFESTREAM_TEST_EXE") and os.environ.get(
            "SAFESTREAM_TEST_CLEAN_PATH"
        ):
            env["PATH"] = str(Path(os.environ["SystemRoot"]) / "System32")
            for variable in ("PYTHONHOME", "PYTHONPATH"):
                env.pop(variable, None)
        return subprocess.run(
            [*self.entry, *map(str, args)],
            cwd=self.working_path,
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=60,
        )

    def result(self, *args):
        observed = self.cli(*args)
        self.assertEqual(observed.returncode, 0, observed.stderr)
        self.assertFalse(observed.stderr.strip(), observed.stderr)
        return json.loads(observed.stdout)

    def write_case(self, parts, arrivals, end_time, version=1):
        self.assertEqual(len(parts), len(arrivals))
        payload = b"".join(parts)
        chunks = []
        end_byte = 0
        for part, arrival in zip(parts, arrivals, strict=True):
            end_byte += len(part)
            chunks.append({"end_byte": end_byte, "time_ms": arrival})
        schedule = {"version": version, "chunks": chunks, "end_time_ms": end_time}
        self.stream.write_bytes(payload)
        self.schedule.write_text(
            json.dumps(schedule, separators=(",", ":")), encoding="utf-8"
        )
        return payload

    def run_case(self, command="replay", *options):
        return self.result(
            command,
            "--stream",
            self.stream,
            "--schedule",
            self.schedule,
            "--format",
            "json",
            *options,
        )

    def assert_report(self, report, status, early, strict):
        self.assertEqual(report["version"], 1)
        self.assertEqual(report["status"], status)
        self.assertIsInstance(report["reason"], str)
        self.assertEqual(report["timing_basis"], "simulated")
        for policy, expected in (("early", early), ("strict", strict)):
            result = report[policy]
            commits = [(event["asset_tag"], event["time_ms"]) for event in result["commits"]]
            self.assertEqual(commits, expected, policy)
            self.assertEqual(result["first_commit_ms"], expected[0][1] if expected else None)

    def assert_cli_error(self, args, expected_word):
        observed = self.cli(*args)
        self.assertNotEqual(observed.returncode, 0, observed.stdout)
        self.assertFalse(observed.stdout.strip(), observed.stdout)
        self.assertIn(expected_word, observed.stderr.lower())
        self.assertNotIn("traceback", observed.stderr.lower())

    def test_AC01_interrupted_demo(self):
        report = self.result("demo", "--format", "json")
        self.assert_report(report, "incomplete", [("A-101", 10)], [])

        human = self.cli("demo")
        self.assertEqual(human.returncode, 0, human.stderr)
        for label in ("incomplete", "early", "strict", "simulated", "a-101"):
            self.assertIn(label, human.stdout.lower())
        self.assertNotIn("B-102", human.stdout)

    def test_AC02_complete_replay(self):
        first = record("A-101", "Rack A")
        second = record("B-102", "Dépôt B")
        end = terminal(2)
        for end_time in (30, 40):
            with self.subTest(end_time=end_time):
                self.write_case([first, second, end], [10, 20, 30], end_time)
                self.assert_report(
                    self.run_case(),
                    "complete",
                    [("A-101", 10), ("B-102", 20)],
                    [("A-101", end_time), ("B-102", end_time)],
                )

    def test_AC03_incomplete_byte_boundaries(self):
        first = record("A-101", "Rack A")
        second = record("B-102", "Dépôt B")
        end = terminal(2)
        payload = self.write_case([first, second, end], [10, 20, 30], 30)
        accent_start = payload.index(b"\xc3\xa9")
        first_commit = [("A-101", 10)]
        both_commits = [*first_commit, ("B-102", 20)]
        cases = (
            ("empty prefix", 0, []),
            ("complete object missing LF", len(first) - 1, []),
            ("between records", len(first), first_commit),
            ("inside multibyte UTF-8", accent_start + 1, first_commit),
            ("inside terminal", len(first) + len(second) + 10, both_commits),
            ("terminal missing LF", len(payload) - 1, both_commits),
        )
        for case, cut, expected in cases:
            with self.subTest(case=case, cut=cut):
                report = self.run_case("replay", "--cut-byte", cut)
                self.assertEqual(report["cut_byte"], cut)
                self.assert_report(report, "incomplete", expected, [])

    def test_AC03_invalid_records_and_terminal(self):
        first = record("A-101", "Rack A")
        second = record("B-102", "Dépôt B")
        schema_failure = frame({"kind": "record", "asset_tag": "FAIL", "location": 1})
        invalid_utf8 = b'\x1e{"kind":"record","asset_tag":"FAIL","location":"\xc3X"}\n'
        duplicate_key = (
            b'\x1e{"kind":"record","asset_tag":"FAIL","location":1,"location":"Rack"}\n'
        )
        malformed_json = b'\x1e{"kind":"record",}\n'
        first_commit = [("A-101", 10)]
        both_commits = [*first_commit, ("B-102", 20)]
        cases = (
            (
                "invalid record then valid",
                [first, schema_failure, second, terminal(3)],
                first_commit,
            ),
            ("malformed UTF-8", [first, invalid_utf8, terminal(2)], first_commit),
            ("duplicate member", [first, duplicate_key, terminal(2)], first_commit),
            ("malformed JSON", [first, malformed_json, terminal(2)], first_commit),
            ("wrong count", [first, second, terminal(1)], both_commits),
            ("duplicate terminal", [first, second, terminal(2), terminal(2)], both_commits),
            ("trailing data", [first, second, terminal(2), b"x"], both_commits),
        )
        for case, parts, expected in cases:
            with self.subTest(case=case):
                end_time = 10 * len(parts)
                self.write_case(parts, range(10, end_time + 1, 10), end_time)
                report = self.run_case()
                self.assert_report(report, "invalid", expected, [])
                self.assertTrue(report["reason"].strip())

    def test_AC03_stream_limits(self):
        oversized = record("BIG", "a" * (64 * 1024))
        self.write_case([oversized], [10], 10)
        self.assert_report(self.run_case(), "invalid", [], [])

        records = [record(str(index), "Rack") for index in range(1025)]
        self.write_case([b"".join(records), terminal(1025)], [10, 20], 20)
        expected = [(str(index), 10) for index in range(1024)]
        self.assert_report(self.run_case(), "invalid", expected, [])

    def test_AC03_cut_after_terminal_before_trailing_bytes(self):
        first = record("A-101", "Rack A")
        end = terminal(1)
        self.write_case([first, end, b"x"], [10, 20, 30], 40)
        complete_prefix = self.run_case("replay", "--cut-byte", len(first) + len(end))
        self.assertEqual(complete_prefix["end_time_ms"], 20)
        self.assert_report(complete_prefix, "complete", [("A-101", 10)], [("A-101", 20)])
        self.assert_report(self.run_case(), "invalid", [("A-101", 10)], [])

    def test_AC04_sweep_oracle(self):
        first = record("BIN-7", "Étage")
        cases = (
            ("valid", record("BIN-9", "Aisle 8"), True),
            ("invalid", record("BIN-9", ""), False),
        )
        for name, second, valid in cases:
            end = terminal(2)
            original = first + second + end
            first_end = len(first)
            second_end = first_end + len(second)
            full_length = len(original)
            schedules = {
                "byte by byte": list(range(1, full_length + 1)),
                "frame sized": [first_end, second_end, full_length],
                "boundary splitting": [
                    first_end - 1,
                    first_end + 2,
                    second_end - 1,
                    second_end + 2,
                    full_length,
                ],
            }
            for schedule_name, offsets in schedules.items():
                with self.subTest(fixture=name, schedule=schedule_name):
                    starts = [0, *offsets[:-1]]
                    parts = [
                        original[start:stop]
                        for start, stop in zip(starts, offsets, strict=True)
                    ]
                    times = [3 * (index + 1) for index in range(len(parts))]
                    end_time = times[-1] + 7
                    self.write_case(parts, times, end_time)

                    first_time = next(
                        time for offset, time in zip(offsets, times) if offset >= first_end
                    )
                    second_time = next(
                        time for offset, time in zip(offsets, times) if offset >= second_end
                    )
                    output = self.run_case("sweep")
                    self.assertEqual(output, self.run_case("sweep"))
                    runs = output["runs"]
                    self.assertEqual([run["cut_byte"] for run in runs], list(range(full_length + 1)))

                    for cut, run in enumerate(runs):
                        expected_early = []
                        expected_strict = []
                        frame_ends = []
                        status = "incomplete"
                        if cut >= first_end:
                            expected_early.append(("BIN-7", first_time))
                            frame_ends.append(first_end)
                        if cut >= second_end:
                            if valid:
                                expected_early.append(("BIN-9", second_time))
                                frame_ends.append(second_end)
                            else:
                                status = "invalid"
                        if valid and cut == full_length:
                            status = "complete"
                            expected_strict = [("BIN-7", end_time), ("BIN-9", end_time)]
                        if cut == full_length:
                            cut_time = end_time
                        elif cut == 0:
                            cut_time = 0
                        else:
                            cut_time = next(
                                time for offset, time in zip(offsets, times) if offset >= cut
                            )
                        self.assert_report(run, status, expected_early, expected_strict)
                        self.assertEqual(run["end_time_ms"], cut_time)
                        self.assertEqual(
                            [event["frame_end_byte"] for event in run["early"]["commits"]],
                            frame_ends,
                        )
                        if expected_strict:
                            self.assertEqual(
                                [event["frame_end_byte"] for event in run["strict"]["commits"]],
                                [first_end, second_end],
                            )

                    total = full_length + 1
                    early_runs = total - first_end
                    strict_runs = int(valid)
                    second_runs = total - second_end if valid else 0
                    summary = output["summary"]
                    self.assertEqual(summary["total_runs"], total)
                    self.assertEqual(summary["percentile_method"], "nearest_rank")
                    self.assertIsNone(summary["false_commits"])
                    self.assertEqual(
                        summary["status_counts"],
                        {
                            "complete": strict_runs,
                            "incomplete": full_length if valid else second_end,
                            "invalid": 0 if valid else total - second_end,
                        },
                    )
                    cases_by_policy = (
                        ("early", early_runs, early_runs + second_runs, first_time),
                        ("strict", strict_runs, 2 * strict_runs, end_time if valid else None),
                    )
                    for policy, with_commit, committed, time in cases_by_policy:
                        section = summary[policy]
                        self.assertEqual(section["committed_records"], committed)
                        self.assertEqual(section["runs_with_commits"], with_commit)
                        self.assertEqual(section["runs_without_commits"], total - with_commit)
                        self.assertEqual(
                            section["commit_yield"],
                            {"numerator": with_commit, "denominator": total},
                        )
                        self.assertEqual(
                            section["first_commit_ms"],
                            {"sample_count": with_commit, "p50": time, "p95": time},
                        )
                    difference = end_time - first_time if valid else None
                    self.assertEqual(
                        summary["paired"],
                        {"sample_count": strict_runs, "p50_ms": difference, "p95_ms": difference},
                    )

    def test_AC05_launch_and_preserve_inputs(self):
        help_result = self.cli("--help")
        self.assertEqual(help_result.returncode, 0, help_result.stderr)
        for command in ("demo", "replay", "sweep"):
            self.assertIn(command, help_result.stdout.lower())

        stream = self.write_case([record("BIN-4", "Shelf"), terminal(1)], [4, 8], 11)
        schedule = self.schedule.read_bytes()
        original_entries = set(self.test_path.iterdir())
        self.assert_report(self.run_case(), "complete", [("BIN-4", 4)], [("BIN-4", 11)])
        self.assertEqual(self.stream.read_bytes(), stream)
        self.assertEqual(self.schedule.read_bytes(), schedule)
        self.assertEqual(set(self.test_path.iterdir()), original_entries)
        self.assertEqual(list(self.working_path.iterdir()), [])

    def test_AC05_invalid_requests(self):
        parts = [record("BIN-4", "Shelf"), terminal(1)]
        self.write_case(parts, [4, 8], 11)
        replay_args = ["replay", "--stream", self.stream, "--schedule", self.schedule]
        self.assert_cli_error(
            ["replay", "--stream", self.test_path / "missing.jsonseq", "--schedule", self.schedule],
            "missing.jsonseq",
        )
        self.assert_cli_error([*replay_args, "--cut-byte", "-1"], "cut")
        self.assert_cli_error([*replay_args, "--cut-byte", "9999"], "cut")

        self.schedule.write_text("{", encoding="utf-8")
        self.assert_cli_error(replay_args, "schedule")
        self.write_case(parts, [4, 8], 11, version=22)
        self.assert_cli_error(replay_args, "version")
        self.write_case(parts, [8, 4], 11)
        self.assert_cli_error(replay_args, "time")
        self.write_case(parts, [4, 8], 7)
        self.assert_cli_error(replay_args, "time")
        self.write_case(parts, [True, 8], 11)
        self.assert_cli_error(replay_args, "time")
        self.write_case([parts[0], b"", parts[1]], [4, 5, 8], 11)
        self.assert_cli_error(replay_args, "offset")
        self.write_case([parts[0]], [4], 11)
        self.stream.write_bytes(b"".join(parts))
        self.assert_cli_error(replay_args, "offset")

    def test_AC05_input_limits(self):
        replay_args = ["replay", "--stream", self.stream, "--schedule", self.schedule]
        self.write_case([b"x" * (128 * 1024 + 1)], [10], 10)
        self.schedule.write_bytes(b" " * (128 * 1024 + 1))
        self.assert_cli_error(replay_args, "schedule")
        self.assertEqual(self.schedule.stat().st_size, 128 * 1024 + 1)

        self.write_case([b"x" * (1024 * 1024 + 1)], [10], 10)
        self.assert_cli_error(replay_args, "stream")
        self.assertEqual(self.stream.stat().st_size, 1024 * 1024 + 1)

        self.write_case([b"x" * (4 * 1024 + 1)], [10], 10)
        self.assert_cli_error(["sweep", *replay_args[1:]], "sweep")

        self.write_case([b"x"] * 4097, [10] * 4097, 10)
        self.assertLessEqual(self.schedule.stat().st_size, 128 * 1024)
        self.assert_cli_error(replay_args, "chunk")


if __name__ == "__main__":
    unittest.main()
