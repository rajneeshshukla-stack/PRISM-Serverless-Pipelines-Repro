# Verifying the RFC 3161 time stamp of the protocol freeze

Files (this folder): `PROTOCOL_FREEZE_MANIFEST.json` (SHA-256 of every frozen file), `PROTOCOL_FREEZE_MANIFEST.tsq` (request), `PROTOCOL_FREEZE_MANIFEST.tsr`
(reply of the DigiCert time-stamping authority), `PROTOCOL_FREEZE_MANIFEST.tsr.txt` (its text form) and `tsa_chain.pem` (the authority's certificate and
intermediate, without the root).

Command (OpenSSL 3.5, run from this folder; checked on 2026-12-09):

    openssl ts -verify -data PROTOCOL_FREEZE_MANIFEST.json -in PROTOCOL_FREEZE_MANIFEST.tsr -untrusted tsa_chain.pem -CAfile <system CA bundle>

with `<system CA bundle>` any bundle that holds DigiCert's root (here Git for Windows' `/usr/ssl/certs/ca-bundle.crt`). Output: `Verification: OK`.
`openssl ts -reply -in PROTOCOL_FREEZE_MANIFEST.tsr -text` shows `Time stamp: Dec  9 04:41:42 2026 GMT`, hash algorithm SHA-256, policy 2.16.840.1.114412.7.1.

Using `tsa_chain.pem` as the CA file instead (`-CAfile tsa_chain.pem`) fails with "unable to get issuer certificate", because the file holds no root
certificate; the chain must be given as untrusted intermediates. No revocation check is made offline.

What the stamp proves: the manifest, and through its hashes the protocol, plans, seed list, analysis and simulation code at commit 460e662, existed at
04:41:42 GMT, before the first output of the held-out run (04:42:20Z). The later selection locks carry no third-party time: that they preceded the test
weeks rests on git commit times and on the fact that every selection follows from validation outputs alone (all 780 selections of confirmatory_B and
confirmatory_A are reproduced by applying the tuning rule to their own validation rows), and every test file records the hash of its selection and of the lock.
