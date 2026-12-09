# Sanitized AWS Lambda measurements (R2-Maj-26)

Invocation-level records of the two AWS runs reported in the article, with every account identifier, request identifier, ARN, log-stream name and resource name
removed. Records, documents, execution environments, visits and batches are numbered in order of appearance, so they cannot be mapped back to the raw logs.

| File | Rows | What |
|---|---|---|
| `calibration_invocations.csv` | 20,992 | the measurement campaign of 22 Nov 2026 (four stages × four memory sizes; warm and forced-cold invocations): durations, billed durations, Init Duration, memory used |
| `replay_records.csv` | 646 | the live replay of 25 Nov 2026, one row per document and arm (on demand, PRISM): document length, end-to-end time, deadline met, workflow billing |
| `replay_stages.csv` | 2,584 | the same replay, one row per stage execution: memory, cold or warm, provisioned or on demand, durations |

`round3/analysis/aws_sanitized_extract.py` made these files from the private raw records; `round3/analysis/aws_sanitized_verify.py` recomputes from them the 18
values the article reports (all 18 agree, `04_results/tables/R3-T02_aws_verification.csv`). The raw logs, CloudTrail records and billing exports are withheld
because they contain account identifiers. Checksums: `SHA256SUMS`.
