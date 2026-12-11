# Time stamp of the protocol freeze (PROTOCOL_v3)

These files were written when PROTOCOL_v3 was frozen on 2026-12-09 at 04:41:41-04:41:53 UTC (commit 460e662, tag `protocol-v3-frozen`), except
`TIMESTAMP_VERIFICATION.md`, written later that day. They are added here byte for byte; `.gitattributes` turns off line-ending conversion, because
the time stamp binds the exact bytes of the manifest. The commit that adds them is later than the freeze: the time is evidenced by the RFC 3161
time stamp of an independent authority, not by any commit date.

| File | Content |
|---|---|
| `PROTOCOL_FREEZE_MANIFEST.json` | SHA-256 of every frozen file: protocol, plans, seed list, analysis and simulation code at commit 460e662 |
| `PROTOCOL_FREEZE_MANIFEST.sha256` | SHA-256 of the manifest (7e03a3453cb0b2379e84a39edb0c00aca0b610c9e1d90796830d72ee4347f722) |
| `manifest_line.txt` | the frozen commit and the manifest's SHA-256 on one line |
| `PROTOCOL_FREEZE_MANIFEST.tsq` | the time-stamp request (SHA-256 of the manifest) |
| `PROTOCOL_FREEZE_MANIFEST.tsr` | the signed reply of DigiCert's time-stamping authority |
| `PROTOCOL_FREEZE_MANIFEST.tsr.txt` | its text form: `Time stamp: Dec  9 04:41:42 2026 GMT` |
| `tsa_chain.pem` | the authority's certificates: its own, an intermediate and a cross-signed DigiCert root (not a trust anchor: verification needs a CA bundle that holds DigiCert's root) |
| `TIMESTAMP_VERIFICATION.md` | how to verify the stamp offline, and what it proves |

The held-out run of Round 3 started at 04:42:20 UTC and wrote its first output at 04:42:46 UTC, after the time stamp (TIMESTAMP_VERIFICATION.md,
written before this README, calls the start the first output). `SHA256SUMS` gives the SHA-256 of every file in this folder.
