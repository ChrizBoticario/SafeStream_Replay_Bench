# Framed replay qualification

MAJ-20261211-03-R02 · Intake and delivery plan R0 · 2026-12-25

## Result

The matched test found five cases where jq output exposed a record that the early commit policy must withhold. A record-shape check after jq could distinguish a wrong field type. It could also read a wrong terminal count. To distinguish all cases, the replay report needs the original frame bytes and the terminal rules.

Recommend a narrow extension of the local parsing and validation workflow. Use a standard JSON parser and the pinned Draft 2020-12 validator. Add only the framed profile, simulated schedule, commit policies and receipt. The jq binary is a qualification tool.

| Check | Result | Evidence |
| --- | --- | --- |
| Tool integrity and launch | Pass | Official Windows x64 executable returned `jq-1.8.2`. SHA-256 matched the upstream checksum. |
| Matched input | Pass | Ran jq on each of 12 exact byte streams used in the R0 expectations. |
| Raw jq as the commit receipt | Insufficient | Exit status was 0 in all cases. Five cases exposed extra record candidates after checking record shape. |
| Representative synthetic workflow | Demonstrated | An interrupted inventory replay identifies A-101 as usable under the early policy. The strict baseline releases zero records. |
| Representative human workflow and array comparators | Open | Practitioner participation and the pinned AI SDK and ijson runs are pending. |

## Method

Freeze the expected stream status, committed asset tags and simulated times before the run. Use the R0 field names and the compact UTF-8 frame profile. Prepend RS and append LF to each compact JSON object.

| Frame | Body | Cumulative end offset | Arrival |
| --- | --- | ---: | ---: |
| A | `{"kind":"record","asset_tag":"A-101","location":"Rack A"}` | 59 | 10 ms |
| B | `{"kind":"record","asset_tag":"B-102","location":"Dépôt B"}` | 121 | 20 ms |
| Terminal | `{"kind":"end","record_count":2}` | 154 | 30 ms |

End the complete stream at 30 ms. For each variant, pipe the exact bytes to `jq-windows-amd64.exe -b -c --seq .`. Run the process with Python 3.11.5 on Windows x64 build 26300. Record stdout bytes, stderr, exit status and the input hash. Check each parsed record against the R0 type and field rules without coercion. The declared schedule supplies reference times. The run measures output behavior and preserves no wall-clock latency claims.

## Observations

A and B mean A-101 and B-102. The jq column lists record candidates after the shape check.

| Input | Required status | Expected early | Expected strict | jq candidates | Observed jq behavior |
| --- | --- | --- | --- | --- | --- |
| Complete 154-byte stream | complete | A, B | A, B | A, B | Emits terminal count 2. |
| Cut at byte 101 inside B | incomplete | A | None | A | Warns at EOF. |
| Cut at byte 111 inside the first multibyte character in B | incomplete | A | None | A | Warns at EOF. |
| Cut at byte 58 before A's LF | incomplete | None | None | A | Emits A without a warning. |
| Cut at byte 120 before B's LF | incomplete | A | None | A, B | Emits B without a warning. |
| Cut at byte 121 after B's LF | incomplete | A, B | None | A, B | Emits both records without a terminal. |
| Replace B's location with the integer 7 | invalid | A | None | A | jq emits B. The shape check rejects it. |
| Replace B's first multibyte character with byte `0xFF` | invalid | A | None | A, B | jq replaces the bad byte with U+FFFD. |
| Add a second location member to B | invalid | A | None | A, B | jq retains the last value without a warning. |
| Insert a framed `{"kind":"record",}` before B | invalid | A | None | A, B | jq reports a parse error and resumes at the next RS. |
| Change the terminal count to 3 | invalid | A, B | None | A, B | jq emits count 3 and has no matching-count rule. |
| Append one space to the complete stream | invalid | A, B | None | A, B | Stdout, stderr and exit status equal the complete case. |

The selected synthetic task is to decide which inventory rows to keep after the byte-101 interruption. The policy oracle gives the engineer A at 10 ms. It holds B and marks the run incomplete. In the same case, jq yields A and a warning. The comparable missing-LF and invalid-byte cases show why emitted values and the process exit code are insufficient as the decision rule.

Keep source offsets and frame termination through the report. Check UTF-8 and object member uniqueness before normalization. Check schema validity and stop on the first rejected complete frame. Check the terminal count and reject trailing bytes. The existing validator supplies the schema rules. The extension supplies the replay and application rules.

The run did not test the application or substitute for independent acceptance. A separate evaluator owns current Major qualification. Full ASD-STE100 dictionary review is pending.

## Evidence

- [Retained jq observations](Qualification-jq-1.8.2.json)
- [R0 delivery and input contract](../Intake_and_Delivery_Plan.md)
- [Official release](https://github.com/jqlang/jq/releases/tag/jq-1.8.2) and [published SHA-256](https://raw.githubusercontent.com/jqlang/jq/master/sig/v1.8.2/sha256sum.txt)
- [jq 1.8 manual](https://jqlang.org/manual/#invoking-jq) and [RFC 7464](https://www.rfc-editor.org/rfc/rfc7464.html)
