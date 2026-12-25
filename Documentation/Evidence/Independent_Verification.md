# Independent verification

SafeStream Replay Bench 1.0.0 · `MAJ-20261211-03-R02` · 2026-12-25 UTC+08:00

Quality used the Windows 11 x64 host with build 26300 and CPython 3.14.11. The independent tests called the normal command-line interface. Test expectations came from fixture bytes and the acceptance contract.

| File | SHA-256 |
| --- | --- |
| [Source entry](../../Codes/safestream_replay.py) | `9E60C7F0DF04C14F85079E59AADC6D67880814E411B4870402305A9FED7F24C6` |
| [Independent tests](../../Codes/tests/test_acceptance.py) | `EE53A39AE56CC64A8011966B19255123008DF9ED8000C203F2F7EFB5301BB12B` |
| [Private ZIP](../../Assets/Packages/SafeStream_Replay_Bench-1.0.0-windows-x64.zip) | `B6DAC68026BD0520E0363A0F69E6F727531346B6F90EBCAB5660CB124DE18020` |

| Check | Result | Evidence |
| --- | --- | --- |
| AC-01 · Interrupted demo | Pass | Early committed A-101 at simulated 10 ms. Strict committed zero. Status was `incomplete`. |
| AC-02 · Full replay | Pass | Both policies committed A-101 and B-102 in order. Early times were 10 and 20 ms. Strict waited for end of input at 30 or 40 ms. |
| AC-03 · Boundaries and faults | Pass | The tests covered absent LF, cuts inside a Unicode character, malformed UTF-8, invalid records, duplicate members, terminal faults, and stream limits. |
| AC-04 · Exhaustive sweep | Pass | Each entry point matched 897 independently calculated prefix outcomes across two fixtures and three schedules. It made zero false commits. Each of six repeated sweeps returned identical results. |
| AC-05 · Launch and errors | Pass | The tests launched from a different working directory and used paths with spaces. Input bytes stayed unchanged. Bad requests returned nonzero status with a diagnostic. |
| Source suite | Pass | 10 tests in 21.131 s. Exit status 0. |
| Fresh ZIP suite | Pass | 10 tests in 15.448 s. Exit status 0. The child process had a System32-only `PATH`. The test removed the extracted files and generated inputs. |
| AC-06 · ZIP contents and cover | Pass | The 101 ZIP entries passed CRC checks. The ZIP contained the executable, bundled Python DLL, README, and third-party notices. The [generated cover](../../Assets/Portfolio/SafeStream_Replay_Bench.png) measured 1774 × 887 px and met the 1664:936 ratio. |
| AC-06 · Clean Windows system | UNABLE | The host runs Windows Home Single Language. No clean Windows test host was available. The package test used the existing host system. [Windows Sandbox requirements](https://learn.microsoft.com/en-us/windows/security/application-security/application-isolation/windows-sandbox/#windows-edition-and-licensing-requirements) |

The sweep oracle expected 792 incomplete, 102 invalid, and 3 complete outcomes on each entry point. It expected 645 early commits and 6 strict commits. The tests checked each commit's asset tag, byte boundary, and simulated time.

A separate one-record sweep produced 24,498 identical output bytes on two runs of each entry point. With the same restricted `PATH`, `where.exe` found no `python.exe`, `py.exe`, `node.exe`, or `git.exe`.

## Repeat the check

Run the command from the project root.

```powershell
& '.\Codes\.venv\Scripts\python.exe' -B -m unittest discover -s .\Codes\tests -p test_acceptance.py -v -f
```

Run this command from the project root to check the private ZIP.

```powershell
@'
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

root = Path.cwd()
package = root / "Assets/Packages/SafeStream_Replay_Bench-1.0.0-windows-x64.zip"
with TemporaryDirectory(prefix="fresh portable extraction ", dir=root) as temporary:
    directory = Path(temporary)
    with ZipFile(package) as archive:
        bad_entry = archive.testzip()
        if bad_entry is not None:
            raise RuntimeError(f"ZIP integrity check failed for {bad_entry}")
        archive.extractall(directory)
    env = os.environ.copy()
    env["SAFESTREAM_TEST_EXE"] = str(directory / "SafeStreamReplayBench.exe")
    env["SAFESTREAM_TEST_CLEAN_PATH"] = "1"
    command = [
        sys.executable, "-B", "-m", "unittest", "discover",
        "-s", "Codes/tests", "-p", "test_acceptance.py", "-v", "-f",
    ]
    exit_code = subprocess.run(command, cwd=root, env=env).returncode
raise SystemExit(exit_code)
'@ | & '.\Codes\.venv\Scripts\python.exe' -B -
```

## Test harness corrections

The starting AC-01 check exited with code 2 because the source entry did not yet exist. The first full test exposed a fixture that triggered the schedule byte limit before the chunk-count limit. Quality reduced the fixture size and checked both limits independently. The first ZIP suite stopped before launching the executable because the test used a case-sensitive lookup for `SystemRoot`. Quality fixed the lookup. Both final suites passed on the source and ZIP hashes above.
