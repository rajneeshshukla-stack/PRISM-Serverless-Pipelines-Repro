# Third-party notices

The authors' licences ([`LICENSE`](LICENSE), [`LICENSE-DATA.md`](LICENSE-DATA.md)) do not cover the third-party material listed
here. Each item keeps its own terms. Licences were checked at the sources on 13 Dec 2026.

## 1. Third-party code

The repository includes no third-party source code. None of its code files carries a third-party licence or copyright header.
The software depends on the packages below. They are installed separately and are **not redistributed**; each package ships
its own licence text. The tested versions are pinned in `round3/protocol/environment_lock_windows.txt` and, for the
`prism-repro` core, in `prism-repro/requirements.txt`. The AWS measurement pipeline was run with boto3 and botocore 1.44.9
(`prism-repro/aws_pipeline/LIVE_TEST.md`, `prism-repro/docs/revision/r61_live_plan_20261123/PLAN.md`). `prism-repro/THIRD_PARTY_NOTICES.md` covers the `prism-repro` package only.

| Package | Licence (from the package metadata) | Used by |
|---|---|---|
| NumPy | BSD-3-Clause (bundled parts: 0BSD, MIT, Zlib, CC0-1.0) | all |
| SciPy, pandas, scikit-learn, joblib, threadpoolctl, contourpy, cycler, kiwisolver, cloudpickle | BSD-3-Clause or BSD-style | all / their dependencies |
| python-dateutil | Apache-2.0 and BSD-3-Clause (its licence file) | dependency of pandas, matplotlib and botocore |
| matplotlib | Matplotlib licence (PSF-based) | figures |
| Pillow | MIT-CMU | graphical abstract and its check (`round3`) |
| tabulate, fonttools, pyparsing | MIT | tables, figures |
| packaging | Apache-2.0 or BSD-2-Clause | dependency |
| tzdata | Apache-2.0 | dependency |
| boto3, botocore, s3transfer | Apache-2.0 | AWS measurement pipeline (`prism-repro/aws_pipeline`) |
| jmespath, urllib3, six | MIT | dependencies of boto3 and botocore (six via python-dateutil) |

## 2. Third-party data redistributed in this repository

**Huawei Cloud serverless traces.** The files `prism-repro/data/real/huawei_fn*.csv` are derived from *Huawei Private 2023*, and
the files `prism-repro/data/real/huawei2025_region2_r29/r2_*.csv` from *Huawei Public Cloud Trace 2025*. Both traces were released
by Huawei's Systems Infrastructure Research (SIR) lab at https://github.com/sir-lab/data-release, whose README states "Licensed
under the Creative Commons Attribution 4.0 International (CC BY 4.0) license" (checked 25 Nov 2026 and 13 Dec 2026). The derived
files are shared under CC BY 4.0. Their source, papers and the changes made are given in `prism-repro/data/real/README.md` and
`prism-repro/data/real/huawei2025_region2_r29/README.md`, and reuse must keep that attribution. Papers:

- A. Joosen et al., "How does it function? Characterizing long-term trends in production serverless workloads," *Proc. ACM SoCC*,
  2023, doi:10.1145/3620678.3624783;
- "Serverless Cold Starts and Where to Find Them," *Proc. EuroSys*, 2025, doi:10.1145/3689031.3696073.

## 3. Third-party datasets used but not redistributed

Some result files are aggregates that the authors computed from the datasets below. The datasets themselves are not in the
repository. `prism-repro/docs/reproducibility/DATA_SOURCES.md` and `third_party_inputs.tsv` give how to obtain them, their
versions and the SHA-256 of each file used. Credit them when you reuse those aggregates.

| Dataset | Licence | Note |
|---|---|---|
| Huawei Public Cloud Trace 2025: cold starts (Regions 1-5) and the Region 2 runtime table | CC BY 4.0 (as in section 2) | |
| SeBS artifact (AWS Lambda, 2020), doi:10.5281/zenodo.5209001 | CC BY 4.0 (Zenodo record) | The copy used came from the artifact's GitHub repository (`spcl/serverless-benchmarks-artifact`, commit `22e8134`), which has no licence file. It was not checked byte for byte against the Zenodo archive. |
| Azure Functions Dataset 2019 (days 1-7 invocations), https://github.com/Azure/AzurePublicDataset | CC BY 4.0 (repository `LICENSE`) | The dataset page asks users to cite M. Shahrad et al., USENIX ATC 2020. |

## 4. Time-stamp authority material

The RFC 3161 reply `round3/protocol/freeze_timestamp/PROTOCOL_FREEZE_MANIFEST.tsr` and the certificates in `tsa_chain.pem` were
issued by the DigiCert time-stamping authority; `PROTOCOL_FREEZE_MANIFEST.tsr.txt` is the output of `openssl ts -reply -text` on
the reply. They are included unchanged so that the RFC 3161 time stamp
of the frozen protocol can be verified (`TIMESTAMP_VERIFICATION.md` in that folder). The authors do not license them.
