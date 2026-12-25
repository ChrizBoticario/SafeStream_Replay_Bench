# SafeStream Replay Bench

**Intake and delivery plan R0 · 2026-12-25 · MAJ-20261211-03-R02**

## Intake decision

The owner selected SafeStream and authorized intake and planning in this chat. The current handoff holds the Major candidate for evidence. The 84/100 pass is from the original review. Use Workflow V2.0 and Major criteria 2026-12-18.1. The next decision is reuse, extension, or continued hold. The project has no software revision or production queue claim.

Project root is `C:\Users\CHRIZ BOTICARIO\Agent_Workspace\Projects\SafeStream_Replay_Bench`. The parent resolved to the workspace's plain `Projects` directory. No prior project root existed at intake. The local search found historical candidate copies. It found no second active SafeStream project in the roots searched. Full chat history and duplicate coverage remain unverified.

Use the current handoff from `REFRESH-20261222-01`. Source note SHA-256 is `28C60171E00C1AF41BC041D8E2B3FBF38E7B26665162ED91DFDDCCF88B35B132`.

## User and result

A local extraction engineer needs to know which structured records can survive an interrupted run. The engineer replays an authored stream with a known schedule and cut point. The CLI shows the records each policy can commit, the time each policy can first commit, and the final stream status.

A commit is a report event. It has no external side effect. Each record must have all data needed for its own validation. If the intended workflow depends on cross-record validation, use the whole-envelope policy.

## Proposed delivery

| Item | Proposal |
| --- | --- |
| Interface and system | Offline command-line interface for Windows 11 x64. Use one Windows test host plus a clean acceptance environment. |
| Source entry point | `Codes/safestream_replay.py`. From the repository root run `py -3.14 -B .\Codes\safestream_replay.py demo` after installing locked build dependencies. Verify the exact Python patch during setup. |
| Download | Extract the entire `SafeStream_Replay_Bench-1.0.0-windows-x64.zip` folder. Keep the support files with the executable. The planned developer output is `Assets/Packages/SafeStream_Replay_Bench-1.0.0-windows-x64.zip`. |
| User launch | Open PowerShell in the extracted folder. Run `.\SafeStreamReplayBench.exe demo`. From another directory use `& 'C:\path with spaces\SafeStreamReplayBench.exe' demo`. |
| Runtime prerequisites | Windows 11 x64 and access to the extracted folder. Verify the bundled build in an environment without Python, Node.js, Git, Codex or Obsidian. The repository source ZIP uses the separate source launch instructions. |
| Replay | Run `.\SafeStreamReplayBench.exe replay --stream .\inventory.jsonseq --schedule .\arrival.json --cut-byte <N> --format json`. Replace `<N>` with a byte offset. Omit `--cut-byte` for the full stream. |
| Sweep | Run `.\SafeStreamReplayBench.exe sweep --stream .\inventory.jsonseq --schedule .\arrival.json --format json`. Use small fixtures for an exhaustive sweep. |
| Reports and storage | Write the summary or versioned JSON to standard output. Send command errors to standard error. Retain no inputs or cache. Preserve the original bytes. |
| Repository layout | Put code, configuration, dependency lock and tests in `Codes/`. Put guides and retained evidence in `Documentation/`. Put packages and the cover in `Assets/`. Keep the README and required repository metadata at the root. |
| Cleanup | Create any temporary test or extraction folder under the project root. Remove generated test inputs and temporary extractions after each check. Keep the regression definitions and required result evidence. |
| README and cover | Include supported systems, extraction, exact commands, first result, limits, troubleshooting, tests and rebuild. Save generated cover art in `Assets/Portfolio/` at 16:9 or wider. Check pixel dimensions against 1664:936. Label the art and any application screenshots. |

Use Python, a pinned `jsonschema` Draft 2020-12 validator, and a one-folder PyInstaller build. Use Python for the first comparison and packaging path to keep one runtime and one schema implementation. Revisit the archived Rust/Python split if measurement shows a material limit. Run PyInstaller on Windows x64. Lock and review the full dependency and build set. Include third-party notices. [Python support](https://devguide.python.org/versions/), [jsonschema validators](https://python-jsonschema.readthedocs.io/en/stable/validate/#versioned-validators), [PyInstaller one-folder mode](https://pyinstaller.org/en/stable/operating-mode.html#bundling-to-one-folder)

### Proposed input and output contract

- Use compact UTF-8 object frames. Start each frame with byte `0x1E` (RS). End each frame with byte `0x0A` (LF). Use one JSON object per frame. Require LF after every object in this profile. Reject duplicate member names and non-finite number tokens.
- Use one synthetic inventory schema. A record frame has `kind: "record"`, a nonempty string `asset_tag`, and a nonempty string `location`. A terminal frame has `kind: "end"` and an integer `record_count`. Reject additional properties. A record's validation must depend only on its own fields.
- Use a versioned JSON schedule. Include an ordered list of increasing cumulative byte offsets and nondecreasing integer arrival times in milliseconds. Include an explicit end-of-input time. Require the final offset to match the input size before any requested cut.
- Cap replay input at 1 MiB, one frame at 64 KiB and one manifest at 128 KiB. Cap the number of records at 1024 and schedule entries at 4096. Cap exhaustive sweeps at 4 KiB per input. Verify these limits before freezing the contract.
- A record can enter the early report when its LF arrives and validation passes. The strict baseline waits for all frames, validates the whole envelope against the same record schema, and checks the terminal count at end of input. Both policies consume the exact same bytes and schedule.
- Set the stream status to `complete` only if end of input follows one valid terminal frame with a matching count and no trailing bytes. A missing terminal or an unfinished frame yields `incomplete`. A fully framed bad record, a wrong count or bytes after the terminal yields `invalid`. Stop accepting new records on the first invalid frame. Preserve earlier valid early commits. The strict policy commits zero on an incomplete or invalid stream.
- Report input and report version, scenario or cut, stream status with reason, committed record IDs, simulated commit times and first-commit time per policy. Use JSON `null` when a policy has no commit. Emit nonzero exit status for an unreadable input, unsupported version, invalid schedule, or usage error. A represented stream fault yields a normal experiment report.
- Summarize counts of complete runs, observed commits and false commits when an independent oracle is available. Report commit yield and no-commit counts with explicit denominators. Give p50/p95 with a declared percentile method and sample count. Compare latency on paired cases where both policies commit. Label all schedule times as simulated.

RFC 7464 supplies framing and has no end-of-sequence marker. The stricter LF and terminal rules above belong to SafeStream. Draft 2020-12 supplies record and envelope validation. Byte framing and terminal state checks remain separate. [RFC 7464 §§2.1–2.4](https://www.rfc-editor.org/rfc/rfc7464.html), [RFC 8259 §§4, 6 and 8](https://www.rfc-editor.org/rfc/rfc8259.html), [JSON Schema Draft 2020-12](https://json-schema.org/draft/2020-12), [Python JSON compliance](https://docs.python.org/3/library/json.html#standard-compliance-and-interoperability)

## Proposed acceptance contract AC0

These are expected results. The independent Test Engineer must review the contract before build and own the acceptance scenarios. The Research Critic separately confirmed the interruption oracle at intake. The evaluator checks the final package through the normal entry point on the candidate revision.

| Check | User action and required result |
| --- | --- |
| AC-01 Interrupted demo | Use synthetic asset A-101 at `Rack A` and asset B-102 at `Dépôt B`. Deliver the first frame through LF at 10 ms. Stop inside the second object at 20 ms. Early commits A-101 once at 10 ms. Strict commits zero with first-commit time null. Both report `incomplete`. |
| AC-02 Full replay | Deliver A-101 at 10 ms and B-102 at 20 ms. Deliver the terminal with count 2 at 30 ms. End input at 30 ms. Both report `complete`. The early times are 10 and 20 ms. The strict times are both 30 ms. |
| AC-03 Boundaries and faults | Cut before the first LF, inside a UTF-8 character, between records and inside the terminal. Test a parseable object without LF and a schema-invalid closed record. Test wrong terminal count, duplicate terminal, trailing data, malformed UTF-8, duplicate member names and limits. Compare IDs, order, times and status to evaluator-owned expectations. |
| AC-04 Exhaustive sweep | Sweep every prefix from zero bytes through full length on small held-out fixtures. Run byte-by-byte, frame-sized and boundary-splitting schedules. Require zero false commits and exact terminal classifications. Verify deterministic JSON and report totals on a repeat run. |
| AC-05 User path and input errors | Run `--help`, the demo, replay and sweep from a fresh ZIP extraction. Test a path with spaces, another working directory, missing files, a bad schedule and an unsupported version. Require actionable errors, source preservation and test cleanup. |
| AC-06 Independent package | Run the same ZIP offline on Windows 11 x64 with developer tools absent. Follow the README through the first result. Verify bundled notices, ZIP contents, cover dimensions and recorded revision. |

## Qualification experiment

The methodological question is whether a reproducible receipt helps an extraction engineer decide what to keep after a known interruption. Existing tools already emit early validated elements. Investigate reuse of the parser and validator first. The 2026-12-22 refresh requires a matched comparator result and representative user or research workflow evidence.

1. Freeze the oracle before running any comparator.
2. Pin the packages and the `ijson` backend.
3. Compare commit policies on the same framed bytes, cuts, schema, and schedule.
4. Run `jq --seq` with strict validation on the same framed cases.
5. Preserve offsets and errors from the original byte stream.
6. Compare array tools on a separate identical array envelope and mapped arrival events.
7. Observe one representative engineer using the resulting receipt to decide which records to keep.

Use a minimum set with a full stream, a cut inside record two, a missing LF, an invalid record and a wrong count. Add byte cuts through a multibyte character. Record each comparator's receipt fields and the extra work the engineer needs. Use only logical event comparisons across encodings. Use identical bytes for reported timing deltas.

Use one two-hour feasibility session at zero incremental spend after the owner authorizes the next work. Select reuse if an existing workflow gives the engineer the required result. Propose a narrow extension if a small adapter supplies the missing receipt. Consider a standalone build only when the comparison and the representative task establish a material residual need. Keep the hold if evidence remains unclear. Use a separate Major eligibility decision before queue admission.

### Source ledger

Sources were reopened on 2026-12-25. Read the research findings in their original scope. The comparisons below describe documented behavior.

| Source and locator | Relevance and limit |
| --- | --- |
| [JSONSchemaBench v2](https://arxiv.org/html/2501.10868v2), §§4–6 | Primary research context for decoder performance, schema coverage and quality. It does not measure this application commit rule. |
| [StructureBench](https://ijcai.org/proceedings/2026/267), abstract and §1 | Independent research on structure and semantic quality for on-device generation. It does not establish replay adoption. |
| [RFC 7464](https://www.rfc-editor.org/rfc/rfc7464.html), §§2.1–2.4 | Primary framing standard. A terminal count and receipt are application decisions. |
| [AI SDK structured data](https://ai-sdk.dev/docs/ai-sdk-core/generating-structured-data) and [testing](https://ai-sdk.dev/docs/ai-sdk-core/testing) | Strong counterexample to broad early-validation novelty. `elementStream` emits validated completed elements. The mock model supports an offline comparison. Verify the pinned version's item boundaries and end events. |
| [ijson](https://github.com/ICRAR/ijson#push-interfaces) and [jsonschema](https://python-jsonschema.readthedocs.io/en/stable/validate/#versioned-validators) | Closest offline array parser and record validator. Check incomplete detection for the pinned backend. An adapter owns completion rules and the receipt. |
| [jq 1.8 manual](https://jqlang.org/manual/v1.8/#invoking-jq), `--seq` | Same wire format. Parser diagnostics and recovery can omit malformed input from its output. Preserve source offsets and framing diagnostics independently. |
| [Pydantic experimental partial validation](https://pydantic.dev/docs/validation/latest/concepts/experimental/#partial-validation) | Earlier handoff link was carried forward. Partial values can ignore last-element errors. Use only as a preview comparator. |
| [stream-schema](https://github.com/tylergibbs1/stream-schema) and [vectorjson](https://github.com/teamchong/vectorjson) | Upstream examples of incremental schema validation and field streaming. Receipt equivalence is unverified. |
| [Grafana AI SDK conformance](https://github.com/grafana/ai-sdk/blob/main/CONTRIBUTING.md#conformance-first-tdd) | Supporting evidence that replay already has practical uses. Its goal is parity and conformance. |
| [llama.cpp](https://github.com/ggml-org/llama.cpp) | Optional model producer in the archived brief. Exclude model execution and distribution from V1. |

The existing manual alternative is to inspect parser output and validate an envelope after replay. Its effort and error rate are unknown. The demonstrated portfolio type overlaps PantryPath. The proposed contribution is interruption classification and commit-policy comparison. Frequency, unmet demand, comparable effort, package rights and full duplicate history remain open. Google Trends Explore did not return usable data. No trend or demand claim enters the decision.

## Intake assignments and disposition

Main Codex limited each assignment to one read-only review of about five minutes. Each used the confirmed project root and no write path. Each received the dated handoff, current Major criteria, evidence objective and receiver. Each used the research-gap-to-software skill and official sources. The authors used no product execution, installation, paid calls or credentials.

| Assignment | Result received by Main Codex |
| --- | --- |
| Researcher `factory_researcher` | Confirmed direct same-wire jq reuse and a documented offline AI SDK comparator. Proposed separate matched framed and array experiments. Returned sources and a stopping rule. |
| Research Critic `factory_research_critic` | Confirmed the interruption oracle independently. Identified missing LF and trailing bytes after the terminal as decisive controls. Challenged the value of a separate implementation. |
| Opportunity Evaluator `factory_opportunity_evaluator` | Returned **Needs evidence** under Major criteria 2026-12-18.1. Cited the missing matched comparator run, representative workflow evidence, technical feasibility, effort, and distribution rights. No second candidate appeared in the checked records. Main Codex received and retained the hold. |

Research evidence supports a proposed experiment. The next qualification handoff requires results from that experiment. The two-hour experiment limit and Windows delivery target are Main Codex proposals.

## Factory route and controls

Select the **Standard** route for a new workflow and independent verification. Record the owner checkpoint in this chat and the Research Department run log. Use the local Obsidian vault for department logs.

1. **01 Intake, Main Codex.** Record the selected candidate, scope, source revision, tools and open gates. Exit with this intake and its linked log.
2. **02–03 Researcher, Research Critic and Opportunity Evaluator.** Review reuse and the current evidence. Exit with a current signed disposition based on the comparison and the Major gates.
3. **04–05 Main Codex, Product Planner and Software Architect as needed.** Check owner build instruction, dependencies and production capacity. Freeze the profile, reuse decision, source entry point and independent acceptance oracle. Exit with a versioned contract.
4. **06 Engineering Builder.** Implement the normal entry point, frame rules, validators, reports and CLI checks. Exit with a runnable first workflow and revision-specific developer evidence.
5. **07 Quality Test Engineer.** Run the package through the required scenarios on that revision. Use an Independent Reviewer for material correctness or security findings. Exit with an independent result.
6. **08 Engineering Debugger or Builder.** Repair scoped failures. Return each repaired revision to Quality. Escalate after three unsuccessful attempts at the same blocker or when the approved time expires.
7. **09–10 Release Manager and Main Codex.** Prepare a private ZIP and evidence packet. Record the owner’s V1 decision. Request publication authority separately. Involve Harness only for a verified factory issue.

Historical delivery estimate was 8–10 weeks. Use it as a provisional planning range pending the reuse result and a comparable effort estimate. Scope V1 to one record schema, one binary framing profile and one platform. Exclude live generation, customer data, production writes, a server, a GUI and hosted services. The $0 incremental target assumes local CPU and public dependencies. Confirm package licenses, support files and clean Windows x64 test access during planning.

The Builder owns implementation paths. Quality owns the frozen expected results and the trusted checks. The current shared runtime provides role separation through assignment. File write restrictions, restart recovery and automatic dispatch have not been demonstrated. Use interactive handoffs and evaluator custody for reviews. If engineering requires enforced isolation, verify it before relying on it.

### Notes read and capabilities

- Factory files read for this stage include Owner Desk, Workflow Guide 00–05, Main Codex README, skill routing, specialist roster, Shared Handoff Contract, Department Log Template, Local Execution Playbook, Project Guide Prompt and Project Checklist Prompt.
- Read the candidate, dated refresh, Major criteria, research protocol sections, Qualification Handoff, Planning Handoff and evidence-selection reference. Checked six department indexes and applicable downstream stage and handoff sections.
- Checked `.agents/skills` and `.claude/skills`. Applied `research-gap-to-software` to the source ledger, reuse question and evidence gate. Use the factory testing and image-generation skills later if the work reaches those stages. ImageGen is exposed. The portfolio work is pending.
- Windows 11 Home x64 build 26300, Python 3.11.5 x64, pip 25.1.1, Node.js 24.18.1 and Git 2.49.0 were observed. PyPI returned package versions. The upstream ijson GitHub page returned HTTP 200 through the Windows shell.
- `ijson`, `jsonschema`, PyInstaller and `jq` were absent from the probed interpreter or PATH. A supported package-build Python and clean acceptance host remain to be verified. Use the existing interpreter for a small comparator only if dependency checks allow it. Use pinned Windows tooling for delivery. No package install was required for intake.
- Jev was considered. The known constraints and the read-only specialist review gave a direct decision path at zero incremental spend.
- Applied short instructions and consistent terms from the factory's ASD-STE100 Issue 9 guidance. Full dictionary review remains open. [Issue 9 overview](https://www.asd-ste100.org/about_STE.html)

**Checkpoint:** Current qualification needs evidence. Engineering readiness is pending. Owner V1 acceptance is pending. Publication permission is pending.

