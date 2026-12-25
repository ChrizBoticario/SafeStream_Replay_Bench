"""Compare record-early and whole-envelope commit policies offline."""

import argparse
from bisect import bisect_left, bisect_right
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
import json
from pathlib import Path

from jsonschema import Draft202012Validator, ValidationError


VERSION = 1
RECORD_SEPARATOR = b"\x1e"
LINE_FEED = b"\x0a"
MAX_STREAM = 1024 * 1024
MAX_FRAME = 64 * 1024
MAX_SCHEDULE = 128 * 1024
MAX_SWEEP = 4 * 1024
MAX_RECORDS = 1024
MAX_CHUNKS = 4096

RECORD_SCHEMA = {
    "type": "object",
    "properties": {
        "kind": {"const": "record"},
        "asset_tag": {"type": "string", "minLength": 1},
        "location": {"type": "string", "minLength": 1},
    },
    "required": ["kind", "asset_tag", "location"],
    "additionalProperties": False,
}
TERMINAL_SCHEMA = {
    "type": "object",
    "properties": {
        "kind": {"const": "end"},
        "record_count": {"type": "integer", "minimum": 0, "maximum": MAX_RECORDS},
    },
    "required": ["kind", "record_count"],
    "additionalProperties": False,
}
RECORD_VALIDATOR = Draft202012Validator(RECORD_SCHEMA)
TERMINAL_VALIDATOR = Draft202012Validator(TERMINAL_SCHEMA)
ENVELOPE_VALIDATOR = Draft202012Validator({
    "type": "object",
    "properties": {
        "records": {"type": "array", "items": RECORD_SCHEMA, "maxItems": MAX_RECORDS},
        "terminal": TERMINAL_SCHEMA,
    },
    "required": ["records", "terminal"],
    "additionalProperties": False,
})


class InputError(ValueError):
    """An input file, argument or schedule cannot be used for replay."""


@dataclass(frozen=True)
class Schedule:
    offsets: tuple[int, ...]
    times_ms: tuple[int, ...]
    end_time_ms: int

    def arrival_time(self, end_byte):
        return self.times_ms[bisect_left(self.offsets, end_byte)]

    def end_time_at(self, cut_byte, size):
        if cut_byte == size:
            return self.end_time_ms
        return self.arrival_time(cut_byte) if cut_byte else 0


@dataclass(frozen=True)
class Record:
    event: dict
    end_byte: int

    def commit_at(self, time_ms):
        return {
            "asset_tag": self.event["asset_tag"],
            "location": self.event["location"],
            "frame_end_byte": self.end_byte,
            "time_ms": time_ms,
        }


@dataclass(frozen=True)
class ScanResult:
    records: tuple[Record, ...]
    terminal_byte: int | None = None
    fault: tuple[int, str] | None = None


def object_with_unique_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON member")
        result[key] = value
    return result


def reject_nonfinite(_token):
    raise ValueError("non-finite number token")


def decode_json(data):
    return json.loads(
        data.decode("utf-8"),
        object_pairs_hook=object_with_unique_keys,
        parse_constant=reject_nonfinite,
        parse_float=Decimal,
    )


def read_limited(path, label, limit):
    try:
        if not path.is_file():
            raise InputError(f"{label} is missing or is not a file: {path}")
        with path.open("rb") as source:
            data = source.read(limit + 1)
    except OSError as error:
        raise InputError(f"Cannot read {label} {path}: {error.strerror}") from error
    if len(data) > limit:
        raise InputError(f"{label} exceeds the {limit}-byte limit")
    return data


def decode_schedule(data, size):
    try:
        value = decode_json(data)
    except (ValueError, RecursionError, InvalidOperation) as error:
        raise InputError(f"Invalid schedule JSON: {error}") from error
    if not isinstance(value, dict) or set(value) != {"version", "chunks", "end_time_ms"}:
        raise InputError("Schedule must contain version, chunks and end_time_ms")
    if type(value["version"]) is not int or value["version"] != VERSION:
        raise InputError(f"Unsupported schedule version. Use {VERSION}")
    chunks = value["chunks"]
    if not isinstance(chunks, list) or len(chunks) > MAX_CHUNKS:
        raise InputError(f"Schedule chunks must be an array of at most {MAX_CHUNKS} entries")
    offsets = []
    times_ms = []
    previous_offset = previous_time = 0
    for number, chunk in enumerate(chunks, start=1):
        if not isinstance(chunk, dict) or set(chunk) != {"end_byte", "time_ms"}:
            raise InputError(f"Schedule chunk {number} must contain end_byte and time_ms")
        offset = chunk["end_byte"]
        arrival = chunk["time_ms"]
        if type(offset) is not int or not previous_offset < offset <= size:
            raise InputError(f"Invalid byte offset in schedule chunk {number}")
        if type(arrival) is not int or arrival < previous_time:
            raise InputError(f"Invalid arrival time in schedule chunk {number}")
        offsets.append(offset)
        times_ms.append(arrival)
        previous_offset = offset
        previous_time = arrival
    if previous_offset != size:
        raise InputError("Last schedule byte offset must equal the stream size")
    end_time = value["end_time_ms"]
    if type(end_time) is not int or end_time < previous_time:
        raise InputError("Schedule end time must be an integer at or after the last arrival")
    return Schedule(tuple(offsets), tuple(times_ms), end_time)


def scan_stream(source):
    """Find all validated prefix records and the first definite fault."""
    records = []
    offset = 0
    size = len(source)
    while offset < size:
        if not source.startswith(RECORD_SEPARATOR, offset):
            return ScanResult(tuple(records), fault=(offset + 1, "missing_record_separator"))
        boundary = min(size, offset + MAX_FRAME)
        line_feed = source.find(LINE_FEED, offset + 1, boundary)
        next_separator = source.find(
            RECORD_SEPARATOR, offset + 1, line_feed if line_feed != -1 else boundary
        )
        if next_separator != -1:
            return ScanResult(tuple(records), fault=(next_separator + 1, "missing_frame_lf"))
        if line_feed == -1:
            if boundary == offset + MAX_FRAME:
                return ScanResult(tuple(records), fault=(boundary, "frame_limit_exceeded"))
            break

        end_byte = line_feed + 1
        try:
            frame = decode_json(source[offset + 1:line_feed])
            if isinstance(frame, dict) and frame.get("kind") == "end":
                TERMINAL_VALIDATOR.validate(frame)
                if frame["record_count"] != len(records):
                    return ScanResult(tuple(records), fault=(end_byte, "terminal_count_mismatch"))
                ENVELOPE_VALIDATOR.validate({
                    "records": [record.event for record in records],
                    "terminal": frame,
                })
                fault = (end_byte + 1, "trailing_bytes") if end_byte < size else None
                return ScanResult(tuple(records), terminal_byte=end_byte, fault=fault)
            RECORD_VALIDATOR.validate(frame)
            frame["asset_tag"].encode("utf-8")
            frame["location"].encode("utf-8")
        except UnicodeError:
            return ScanResult(tuple(records), fault=(end_byte, "invalid_unicode"))
        except ValidationError:
            return ScanResult(tuple(records), fault=(end_byte, "schema_validation_failed"))
        except (ValueError, RecursionError, InvalidOperation):
            return ScanResult(tuple(records), fault=(end_byte, "invalid_json"))
        if len(records) == MAX_RECORDS:
            return ScanResult(tuple(records), fault=(end_byte, "record_limit_exceeded"))
        records.append(Record(frame, end_byte))
        offset = end_byte
    return ScanResult(tuple(records))


def policy_result(commits):
    return {"commits": commits, "first_commit_ms": commits[0]["time_ms"] if commits else None}


def replay(scan, schedule, cuts, size):
    """Yield receipts as progressively longer prefixes reach end of input."""
    record_ends = [record.end_byte for record in scan.records]
    early_records = [
        record.commit_at(schedule.arrival_time(record.end_byte)) for record in scan.records
    ]
    for cut in cuts:
        early = early_records[:bisect_right(record_ends, cut)]
        end_time = schedule.end_time_at(cut, size)
        error_byte = None
        strict = []
        if scan.fault is not None and scan.fault[0] <= cut:
            status = "invalid"
            error_byte, reason = scan.fault
        elif scan.terminal_byte == cut:
            status, reason = "complete", "validated_terminal"
            strict = [record.commit_at(end_time) for record in scan.records]
        else:
            status = "incomplete"
            last_frame_end = early[-1]["frame_end_byte"] if early else 0
            reason = "partial_frame" if cut > last_frame_end else "missing_terminal"
        yield {
            "version": VERSION,
            "cut_byte": cut,
            "end_time_ms": end_time,
            "timing_basis": "simulated",
            "status": status,
            "reason": reason,
            "error_byte": error_byte,
            "early": policy_result(early),
            "strict": policy_result(strict),
        }


def percentiles(samples):
    ordered = sorted(samples)
    count = len(ordered)
    return {
        "sample_count": count,
        "p50": ordered[(50 * count - 1) // 100] if count else None,
        "p95": ordered[(95 * count - 1) // 100] if count else None,
    }


def summarize_policy(policy, runs):
    results = [run[policy] for run in runs]
    samples = [
        result["first_commit_ms"] for result in results if result["first_commit_ms"] is not None
    ]
    return {
        "committed_records": sum(len(result["commits"]) for result in results),
        "runs_with_commits": len(samples),
        "runs_without_commits": len(runs) - len(samples),
        "commit_yield": {"numerator": len(samples), "denominator": len(runs)},
        "first_commit_ms": percentiles(samples),
    }


def summarize(runs):
    status_counts = {"complete": 0, "incomplete": 0, "invalid": 0}
    paired = []
    for run in runs:
        status_counts[run["status"]] += 1
        early = run["early"]["first_commit_ms"]
        strict = run["strict"]["first_commit_ms"]
        if early is not None and strict is not None:
            paired.append(strict - early)
    paired_stats = percentiles(paired)
    return {
        "total_runs": len(runs),
        "status_counts": status_counts,
        "early": summarize_policy("early", runs),
        "strict": summarize_policy("strict", runs),
        "paired": {
            "sample_count": paired_stats["sample_count"],
            "p50_ms": paired_stats["p50"],
            "p95_ms": paired_stats["p95"],
        },
        "percentile_method": "nearest_rank",
        "false_commits": None,
    }


def demo():
    def frame(value):
        body = json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        return RECORD_SEPARATOR + body + LINE_FEED

    first = frame({"kind": "record", "asset_tag": "A-101", "location": "Rack A"})
    second = frame({"kind": "record", "asset_tag": "B-102", "location": "Dépôt B"})
    terminal = frame({"kind": "end", "record_count": 2})
    source = first + second + terminal
    schedule = Schedule((len(first), len(first + second), len(source)), (10, 20, 30), 30)
    cut = len(first) + len(second) // 2
    return next(replay(scan_stream(source[:cut]), schedule, (cut,), len(source)))


def print_receipt(result):
    print(f"Stream {result['status']} ({result['reason']}) at byte {result['cut_byte']}.")
    if result["error_byte"] is not None:
        print(f"First detectable error at byte {result['error_byte']}.")
    print(f"End of input at {result['end_time_ms']} ms (simulated).")
    for policy in ("early", "strict"):
        commits = result[policy]["commits"]
        print(f"{policy.capitalize()}: {len(commits)} committed")
        for event in commits:
            print(f"  {json.dumps(event['asset_tag'])} at {event['time_ms']} ms (simulated)")


def print_sweep(summary):
    def display(value):
        return "n/a" if value is None else str(value)

    counts = ", ".join(f"{count} {status}" for status, count in summary["status_counts"].items())
    print(f"{summary['total_runs']} prefixes: {counts}.")
    print("First-commit times below are simulated milliseconds (nearest rank).")
    for policy in ("early", "strict"):
        value = summary[policy]
        times = value["first_commit_ms"]
        print(
            f"{policy.capitalize()}: {value['committed_records']} records, "
            f"{value['runs_with_commits']}/{summary['total_runs']} prefixes with commits, "
            f"p50={display(times['p50'])}, p95={display(times['p95'])}, n={times['sample_count']}."
        )
    paired = summary["paired"]
    print(
        f"Paired strict-minus-early: p50={display(paired['p50_ms'])}, "
        f"p95={display(paired['p95_ms'])}, n={paired['sample_count']}."
    )


def main():
    parser = argparse.ArgumentParser(
        prog="SafeStreamReplayBench", description=__doc__, allow_abbrev=False
    )
    commands = parser.add_subparsers(dest="command", required=True)
    descriptions = {
        "demo": "replay the built-in interrupted example",
        "replay": "compare policies for one stream prefix",
        "sweep": "compare policies at every byte boundary on a small stream",
    }
    for name, description in descriptions.items():
        command = commands.add_parser(
            name, help=description, description=description, allow_abbrev=False
        )
        command.add_argument("--format", choices=("text", "json"), default="text")
        if name != "demo":
            command.add_argument("--stream", type=Path, required=True, help="UTF-8 RS/LF input")
            command.add_argument("--schedule", type=Path, required=True, help="versioned JSON")
        if name == "replay":
            command.add_argument(
                "--cut-byte", type=int, help="number of bytes to deliver (default: entire stream)"
            )
    args = parser.parse_args()
    try:
        if args.command == "demo":
            result = demo()
        else:
            is_sweep = args.command == "sweep"
            source = read_limited(args.stream, "Stream", MAX_SWEEP if is_sweep else MAX_STREAM)
            size = len(source)
            schedule = decode_schedule(read_limited(args.schedule, "Schedule", MAX_SCHEDULE), size)
            cut = size if is_sweep or args.cut_byte is None else args.cut_byte
            if not 0 <= cut <= size:
                raise InputError(f"Cut byte must be in the range 0 to {size}")
            scan = scan_stream(source[:cut])
            if is_sweep:
                runs = list(replay(scan, schedule, range(size + 1), size))
                result = {"version": VERSION, "runs": runs, "summary": summarize(runs)}
            else:
                result = next(replay(scan, schedule, (cut,), size))
    except InputError as error:
        parser.error(str(error))
    if args.format == "json":
        print(json.dumps(result, allow_nan=False, separators=(",", ":")))
    elif args.command == "sweep":
        print_sweep(result["summary"])
    else:
        print_receipt(result)


if __name__ == "__main__":
    main()
