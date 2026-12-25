# Array replay qualification

MAJ-20261211-03-R02 · Intake and delivery plan R0 · 2026-12-25

## Result

The existing parser and validator reproduced early commits in all six cases. The whole-envelope policy waited until the complete envelope passed validation. The comparison supports the policy question and strengthens the case for reuse. The framed receipt and the reproducible replay workflow are the scope of the proposed extension.

| Check | Result | Evidence |
| --- | --- | --- |
| Pinned comparator | Pass | CPython 3.14.11 on Windows x64. ijson 3.6.0 with `yajl2_c`. jsonschema 4.26.0 with Draft 2020-12. |
| Matched replay | Pass | Both arms used the same bytes, byte cuts, schema for each record, simulated schedule, and end event in each case. |
| Independent expected results | Pass | The study declared expected commits before invoking either parser. Both arms matched all six expectations. |
| Interruption reporting | Pass | ijson signaled `IncompleteJSONError` on close for all four cuts. The whole parser reported JSON or Unicode decoding errors. |
| Scope of evidence | Limited | The experiment covers one synthetic inventory workflow and one ijson backend. AI SDK execution, practitioner adoption, and real latency remain open. |

## Method

Put the same R0 inventory records in a compact UTF-8 `{"elements":[A,B]}` envelope. Use assets A-101 at `Rack A` and B-102 at `Dépôt B`. Use cumulative byte offsets. Deliver bytes through offsets 69, 70, 112, 122, 131 and 133 at 9, 10, 20, 25, 27 and 30 ms. End each case at its recorded time. For the invalid-record case, use integer 7 for B's location. Deliver offsets 69, 70, 121 and 123 at 9, 10, 27 and 30 ms.

For the early arm, call `ijson.get_backend("yajl2_c").items_coro(pending, "elements.item")`. Feed each chunk and read the pending records. Use `Draft202012Validator` to check each full record before reporting a commit. Close the coroutine at end of input and record any parser error.

For the strict arm, buffer the same chunks until end of input. Decode UTF-8 strictly. Parse JSON with duplicate member names and non-JSON number constants rejected. Use the same record schema in the whole-envelope validator. Commit only after envelope validation passes. The array envelope uses its closing delimiters and the explicit replay end event. The RS/LF experiment tests the separate framed completion contract.

## Observations

Times are simulated milliseconds. A and B refer to the two asset tags.

| Scenario | Bytes received | ijson plus record validation | Whole-envelope validation | Observed issue |
| --- | ---: | --- | --- | --- |
| Complete input | 133 | A at 10, B at 27 | A and B at 30 | None |
| Cut directly after A's closing brace | 70 | A at 10 | Zero commits | ijson incomplete on close. Whole JSON incomplete. |
| Cut inside B | 112 | A at 10 | Zero commits | ijson incomplete on close. Whole JSON incomplete. |
| Cut inside the first multibyte character in B | 122 | A at 10 | Zero commits | ijson incomplete on close. Whole UTF-8 decode fails. |
| Cut after B's closing brace and before the envelope closes | 131 | A at 10, B at 27 | Zero commits | ijson incomplete on close. Whole JSON incomplete. |
| Complete input with an invalid B location | 123 | A at 10 | Zero commits | B fails record validation. The complete envelope fails schema validation. |

The full array test gives a 20 ms difference in first-commit time on the declared schedule. This number comes from the logical arrival times. Compare only within this encoding. The RS/LF case uses a different sequence of bytes and a different completion contract.

For the inventory task, the existing early arm preserves A after an interruption inside B. The engineer still needs a consistent report of which input arrived, where it stopped, which validation rule applied, which records were kept, and how each policy responded. Keep that report and the fixed profile in scope. Use the existing JSON parser and schema validator. This comparison does not establish a unique parser capability or user adoption.

## Reproduction and custody

The run used `uv` 0.14.0. Install the pinned comparators in the isolated `Plugins_Tools/Applications/ijson-qualification-3.6.0/venv` tool environment. Its colocated uv cache supports reuse. The probe used the tool environment's `Scripts/python.exe -B -` with in-memory bytes. Raw evidence contains the schema, times, input hashes, expected commits, observed commits, errors, and resolved package versions. No sample or harness files were retained. Full ASD-STE100 dictionary review is pending.

- [Retained array observations](Qualification-ijson-3.6.0.json)
- [Matched RS/LF qualification](Qualification.md)
- [ijson push interfaces](https://github.com/ICRAR/ijson#push-interfaces) · [Pinned ijson release](https://pypi.org/project/ijson/3.6.0/)
- [Draft 2020-12 validator documentation](https://python-jsonschema.readthedocs.io/en/v4.26.0/validate/#versioned-validators)
