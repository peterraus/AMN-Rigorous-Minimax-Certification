# Reproduction instructions

## 1. Environment

The previously verified numerical environment is Python 3.14.0, NumPy 2.5.5, SciPy 1.18.1 and python-flint 0.9.0. The historical A–D run records macOS 27.2.1 arm64. That platform metadata describes the archived run; it is not asserted as the only supported operating system. A new platform must support the exact Python and numerical wheels and should be recorded with its results.

From the package root, create an isolated environment:

```sh
python3.14 -m venv .venv
. .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -c 'import sys,numpy,scipy,flint; print(sys.version); print(numpy.__version__,scipy.__version__,flint.__version__)'
```

Do not install dependencies globally. Confirm the printed versions match `3.14.0`, `2.5.5`, `1.18.1`, and `0.9.0` before comparing results. This package does not include a binary environment lock or container.

## 2. Integrity and unit tests

```sh
python tools/verify_manifest.py
PYTHONPATH="$PWD/src/04_Simulations/switched_bank_v09/certification_v1_3b:$PWD/src/04_Simulations/switched_bank_v09/certification_v1_8c_ablation" \
  python -m unittest discover -s tests -v
```

The tests exercise the R-003B Arb certifier on small synthetic two-ports and verify the archived 256-bit A–D margin calculations. They do not run component optimization or the full R-004/A–D reproduction.

## 3. R-004 certificates for the two fixed candidates

From the package root, write generated files under `outputs/`; do not overwrite `src/` or `reference_results/`.

```sh
mkdir -p outputs
python tools/audit_candidate_selection.py > outputs/selection_audit.json
python src/04_Simulations/switched_bank_v09/certification_v1_4a/minimax_certifier.py \
  --max-cells 1025 --precision 128 \
  --output outputs/R004_fresh.json
python tools/compare_reference.py r004 outputs/R004_fresh.json
```

This command reruns the fixed-candidate interval certificates for binary seed 110 and nonbinary seed 102. It does not repeat candidate search. The 40 seed JSON files allow the saved selection provenance to be inspected; do not describe their presence as a newly reproduced optimizer campaign.

The R-004 stopping target is `1e-4`. Each result is certified only if the rigorous Arb gap meets that target; a `resource_limit` status is not a certificate.

## 4. A–D ablations

```sh
mkdir -p outputs
python src/04_Simulations/switched_bank_v09/certification_v1_8c_ablation/run_ablation.py \
  --max-cells 1025 --precision 128 --gap-target 1e-4 \
  --output outputs/ablation_A-D_fresh.json
PYTHONPATH="$PWD/src/04_Simulations/switched_bank_v09/certification_v1_8c_ablation" python - <<'PY'
import json
from pathlib import Path
from flint import ctx
from margin_integrity import calculate_margin_records
payload=json.loads(Path('outputs/ablation_A-D_fresh.json').read_text())
with ctx.workprec(256):
    Path('outputs/margins_fresh.json').write_text(
        json.dumps(calculate_margin_records(payload['results']), indent=2) + '\n')
PY
python tools/compare_reference.py ablation outputs/ablation_A-D_fresh.json
python tools/compare_reference.py margins outputs/margins_fresh.json
```

The margin decision is `lower(L_nonbinary - U_binary) > 0`, computed from serialized Arb balls at 256-bit precision. Do not subtract displayed decimal midpoints. A and B/C/D retain their archived statuses and individual gap-target distinctions; consult `reference_results/` and the ablation documentation.

## 5. Comparing and interpreting outputs

`tools/compare_reference.py` compares numerical/certificate fields and embedded input hashes to the archived references while ignoring only elapsed time, CPU time, peak traced memory, and outer run timestamps. An input hash mismatch or a mismatch in Arb enclosures, status, witness, cell count, or algorithmic record should be investigated before claiming reproduction. A different resource limit or environment can change status and is not an exact reproduction.

The R-004 source records use 128-bit Arb/Acb for certificate runs; A–D margins use 256-bit Arb. Arb's displayed decimal strings are ball representations, not rounded point estimates. CPU time, peak memory, runtime and timestamps are expected to vary. The original archive does not specify a universal RAM/time requirement; use a machine with enough memory for the full unresolved-cell result records, and preserve all command output and environment metadata.

## 6. What this package does not reproduce

- It does not rerun the differential-evolution candidate search or perform component optimization.
- It does not certify global separation over either design family. Only two fixed synthetic candidates are compared.
- It does not certify continuous-frequency performance, measured hardware behavior, or real component tolerances.
- A–D results are the stated four strategy variants under a fixed budget; D differs from C in multiple ways and does not isolate a single causal feature.
- No original papers, raw hardware data, or external datasets are included.
