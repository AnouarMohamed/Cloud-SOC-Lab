# Chain of custody

Complete one record per artifact. Record times in UTC using ISO 8601, for
example `YYYY-MM-DDTHH:MM:SSZ`. Store the completed record with the evidence
under the same case. Keep evidence, private records and receipts out of Git.

| Field | Value |
|---|---|
| Case ID and evidence ID | |
| Source asset and resource ID | |
| Collection operator and approval reference | |
| Acquisition start and finish in UTC | |
| Collection tool, version and method | |
| Artifact name, format and byte count | |
| SHA-256 of the acquired bytes | |
| EBS snapshot ID and completion status, if applicable | |
| Evidence bucket, object key and version ID | |
| Manifest object key and version ID | |
| Retention expires in UTC | |
| Verification operator and UTC time | |

| UTC time | From | To | Action and reason | Integrity verification |
|---|---|---|---|---|
| | | | | |

Record pending or failed acquisitions explicitly. Record an EBS snapshot as a
snapshot ID and hash any exported disk artifact separately. A snapshot does
not provide a memory capture or a single file checksum.
