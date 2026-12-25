# SafeStream Replay Bench 1.0.0

Private acceptance packet · MAJ-20261211-03-R02 · 2026-12-25 · Workflow V2.0 · Acceptance contract AC0

## Try the interrupted stream

An extraction engineer needs to know which inventory records are usable after an interruption. The synthetic demo models a cut inside the second record. The first record identifies asset A-101 at Rack A.

1. Extract the [Windows x64 ZIP](../Assets/Packages/SafeStream_Replay_Bench-1.0.0-windows-x64.zip).
2. Open PowerShell in the extracted folder.
3. Run the demo.

```powershell
.\SafeStreamReplayBench.exe demo
```

The demo met its expected result. The stream is `incomplete`. Early commit reports A-101 at simulated 10 ms. The strict policy reports zero commits. The process exits after the report. Run the command again to repeat the demo. Use Ctrl+C to interrupt a running command.

## Evidence

| Check | Observed result | Evidence |
| --- | --- | --- |
| AC-01 · Interrupted demo | Pass. The retained report shows A-101 and a cut at byte 90. | [Dry run](Evidence/Release_Dry_Run.json) |
| AC-02 · Complete replay | Pass. Independent tests passed the complete two-record replay. The packaged one-record walkthrough also passed at 10 ms early and 30 ms strict. | [Independent checks](Evidence/Independent_Verification.md), [dry run](Evidence/Release_Dry_Run.json) |
| AC-03 · Boundaries and faults | Pass. The independent checks exercised incomplete data, invalid records, terminal errors and stream limits. | [Independent checks](Evidence/Independent_Verification.md) |
| AC-04 · Exhaustive sweep | Pass. The source and packaged CLI each matched 897 independently calculated prefixes. The checks found zero false commits and stable results on repeat. | [Independent checks](Evidence/Independent_Verification.md) |
| AC-05 · User path and input errors | Pass. All ten tests passed through the source and through the freshly extracted executable. | [Independent checks](Evidence/Independent_Verification.md) |
| AC-06 · Independent package | Partial. Fresh extraction and the published walkthrough passed with system-only PATH on Windows 11 Home x64. A clean Windows environment without developer tools installed was unavailable. | [Dry run](Evidence/Release_Dry_Run.json) |
| ZIP and notices | Pass. All 101 entries passed CRC inspection. The executable, Python DLL and Visual C++ runtime DLL are x64. The archive includes CPython and 12 locked dependency notices. | [Build lock](../Codes/requirements.lock), [ZIP](../Assets/Packages/SafeStream_Replay_Bench-1.0.0-windows-x64.zip) |
| Portfolio dimensions | Pass. The PNG is 1774 × 887 pixels at 2:1. It is generated cover art. | [Portfolio cover](../Assets/Portfolio/SafeStream_Replay_Bench.png) |

The archive contains the same README and usage guide as the source folder. Release review found the package, cover, source, tests, and evidence under the project root. No test stream or temporary extraction remained in the reviewed tree.

### Verified revision

| File | SHA-256 |
| --- | --- |
| ZIP | `b6dac68026bd0520e0363a0f69e6f727531346b6f90ebcab5660cb124de18020` |
| Executable | `9f4c311e8e50aa400f615142df9f53ae4503aba6319e2890c355bb51043a2f40` |
| Source entry point | `9e60c7f0df04c14f85079e59aadc6d67880814e411b4870402305a9fed7f24c6` |
| Independent tests | `ee53a39ae56cc64a8011966b19255123008df9ed8000c203f2f7efb5301bb12b` |
| Dependency lock | `bdea7651413863deb3559b19de2929eacb762a6b99c8c9323c0f4265e7700b99` |

## Scope and decisions

- SafeStream replays one synthetic inventory schema. It uses a local CLI and simulated arrival times. See the [usage guide](Usage.md).
- The [jq comparison](Evidence/Qualification.md) and [ijson comparison](Evidence/Qualification-ijson.md) support the scoped experiment. Formal Major qualification remains **Needs evidence**. Practitioner workflow validation remains open.
- A working package is available for private use. Full release readiness remains pending the clean Windows check in AC-06.
- Owner V1 acceptance and publication permission remain pending. Bring feedback to the same project chat.
- This packet uses the factory's short instructions and terms. Full ASD-STE100 Issue 9 dictionary review remains open.
