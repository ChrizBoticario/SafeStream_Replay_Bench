# Replay inputs and results

## Replay a stream

Supply a UTF-8 JSON text sequence and a JSON schedule. SafeStream uses a compact object profile of RFC 7464. Each frame starts with byte `0x1E` and ends with byte `0x0A`. Use one JSON object per frame.

| Frame | Example JSON object |
| --- | --- |
| Record | `{"kind":"record","asset_tag":"A-101","location":"Rack A"}` |
| Terminal | `{"kind":"end","record_count":1}` |

Use nonempty strings for the asset tag and location. Use one terminal frame after all records. Its count must match the number of records. Keep the stream free of bytes after the terminal frame.

The schedule has `version: 1`, a `chunks` array, and `end_time_ms`. Each entry has `end_byte` and `time_ms`. Offsets are cumulative and increase after each chunk. The last offset must equal the size of the stream in bytes. Times use nonnegative integers in milliseconds and must be in order. The end time must be at or after the last arrival.

```powershell
.\SafeStreamReplayBench.exe replay --stream .\inventory.jsonseq --schedule .\arrival.json --format json
```

To interrupt the replay, add `--cut-byte` with the number of bytes to deliver. A cut of `0` delivers nothing. Use `sweep` with the same stream and schedule options to replay all byte cuts. Pass `--format json` to see individual sweep results.

| Limit | Value |
| --- | --- |
| Stream input | 1 MiB |
| Input for exhaustive sweep | 4 KiB |
| Frame | 64 KiB |
| Records | 1024 |
| Schedule file | 128 KiB |
| Schedule entries | 4096 |

## Try a complete replay

Run this example from the extracted folder. It creates a temporary synthetic sample in that folder and removes it after replay.

```powershell
$sample = Join-Path (Get-Location).Path ([IO.Path]::GetRandomFileName())
$null = New-Item -ItemType Directory -Path $sample -ErrorAction Stop
try {
    $first = [char]30 + '{"kind":"record","asset_tag":"A-101","location":"Rack A"}' + [char]10
    $last = [char]30 + '{"kind":"end","record_count":1}' + [char]10
    $stream = Join-Path $sample 'inventory.jsonseq'
    $schedule = Join-Path $sample 'arrival.json'
    $encoding = [Text.UTF8Encoding]::new($false)
    [IO.File]::WriteAllText($stream, ($first + $last), $encoding)
    $manifest = @{
        version = 1
        chunks = @(
            @{ end_byte = $encoding.GetByteCount($first); time_ms = 10 }
            @{ end_byte = $encoding.GetByteCount($first + $last); time_ms = 20 }
        )
        end_time_ms = 30
    } | ConvertTo-Json -Depth 4
    [IO.File]::WriteAllText($schedule, $manifest, $encoding)
    .\SafeStreamReplayBench.exe replay --stream $stream --schedule $schedule --format json
} finally {
    foreach ($name in 'inventory.jsonseq', 'arrival.json') {
        $file = Join-Path $sample $name
        if (Test-Path -LiteralPath $file) { Remove-Item -LiteralPath $file }
    }
    Remove-Item -LiteralPath $sample
}
```

Both policies report `complete`. The early policy commits A-101 at 10 ms. The strict policy commits A-101 at 30 ms.

## Read the result

| Report value | Meaning |
| --- | --- |
| `complete` | One valid terminal frame ends the stream. Its record count matches. |
| `incomplete` | A required frame or final delimiter is missing at the cut. Earlier valid records can remain in the early report. |
| `invalid` | The delivered bytes violate the frame, record or terminal rules. Read the reason. |
| `early` | Accepts each independent record after it receives the final delimiter and passes validation. |
| `strict` | Accepts all records at end of input when the whole envelope passes validation. |

Stream faults are experiment results. Command errors, such as a missing file or an invalid schedule, produce a nonzero exit status.

The sweep uses nearest-rank percentiles. It counts runs with no commits separately. Paired deltas use runs with commits from both policies. The report uses simulated arrival times. Independent acceptance tests supply the oracle for false commits.

[RFC 7464](https://www.rfc-editor.org/rfc/rfc7464.html) · [JSON Schema Draft 2020-12](https://json-schema.org/draft/2020-12)
