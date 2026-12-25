# SafeStream Replay Bench

Replay an interrupted stream of synthetic extraction records. See which valid records each policy can keep and whether the stream completed.

## Run on Windows 11 x64

1. Download the [Windows x64 ZIP](Assets/Packages/SafeStream_Replay_Bench-1.0.0-windows-x64.zip).
2. Right-click the ZIP and select **Extract All**.
3. Open the folder that contains `SafeStreamReplayBench.exe`.
4. Click the File Explorer address bar, type `powershell`, and press **Enter**.
5. Run the demo.

```powershell
.\SafeStreamReplayBench.exe demo
```

Keep the executable and its `_internal` folder together. The ZIP contains its Python runtime. It runs offline.

The demo cuts the second record. Early commit reports one record at simulated 10 ms. Strict whole-envelope validation reports zero records. The stream status is `incomplete`.

Add `--format json` for a versioned report. Run `--help` to see all commands.

## Sample scenario · An interrupted inventory scan

A warehouse scanner sends two independent asset records. A-101 reaches the receiver at simulated 10 ms. The connection drops during B-102 at 20 ms. The receiver must decide whether it can keep A-101 or must wait for a complete batch.

Run these steps in PowerShell from the folder that contains the executable.

1. Run the interrupted scan.

   ```powershell
   .\SafeStreamReplayBench.exe demo
   ```

2. Check that early commit keeps A-101. Check that strict validation keeps zero records. Both policies report an incomplete stream.

   ```text
   Stream incomplete (partial_frame) at byte 90.
   End of input at 20 ms (simulated).
   Early: 1 committed
     "A-101" at 10 ms (simulated)
   Strict: 0 committed
   ```

3. Run the [complete replay walkthrough](Documentation/Usage.md#try-a-complete-replay) with a stream file and a timing schedule. In that one-record replay, both policies keep A-101. Early commit releases it at 10 ms. Strict validation releases it at 30 ms, after the terminal frame and end of input.

Use early commit when each record is usable on its own. Use strict validation when work depends on the entire batch being complete.

## Rebuild from source

Use CPython 3.14 x64 and PowerShell. The tested Python patch is 3.14.11. Run these commands from the repository root.

```powershell
py -3.14 -m venv .\Codes\.venv
.\Codes\.venv\Scripts\python.exe -m pip install --require-hashes -r .\Codes\requirements.lock
.\Codes\.venv\Scripts\python.exe -B .\Codes\safestream_replay.py demo
.\Codes\.venv\Scripts\python.exe -B -m unittest discover -s .\Codes\tests -v
.\Codes\.venv\Scripts\python.exe -B .\Codes\build_release.py
```

The build writes the ZIP to `Assets/Packages/`. Third-party notices ship inside the ZIP.

## Troubleshooting

- If Windows cannot load the executable, extract the full ZIP again. Launch from the extracted folder.
- If you get an input error, check the path and the schedule's offsets. Quote paths that contain spaces.
- If the stream is `incomplete`, check the last record delimiter and the terminal frame. Inspect the JSON report for the reason.
- If a policy has no commit, its first-commit time is `null` in JSON.

SafeStream checks one authored record schema. It does not infer record truth or simulate model generation. Reported timing uses the supplied schedule.
