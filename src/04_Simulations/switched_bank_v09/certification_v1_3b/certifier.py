"""Rigorous R-003B ball-inclusion certifier for fixed AMN candidates.

All scalar and complex operations in the proof path use python-flint Arb/Acb
balls.  Decimal JSON configuration literals are interpreted as exact decimal
rationals; saved candidate coordinates are interpreted as their exact IEEE-754
binary64 values (the values recovered by JSON's round-trip float parser).
"""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
import hashlib
import json
import math
import os
from pathlib import Path
import platform
import sys
import tempfile
import time
from typing import Any

import flint
from flint import acb, arb, ctx
import numpy as np
import scipy


HERE = Path(__file__).resolve().parent
SIM_DIR = HERE.parent
RESULTS_DIR = SIM_DIR / "results" / "benchmark_v1_2a"
DEFAULT_REPORT = HERE / "ETA_0_5_CERTIFICATE.json"
START_PRECISION_BITS = 128
MAX_PRECISION_BITS = 2048
CERTIFIER_ID = "AMN-R003B-ARB-CERTIFIER-v1.3b"


class CertificationInputError(ValueError):
    """Input does not meet a precondition that can be checked rigorously."""


def _arb(value: Any) -> arb:
    """Convert exact decimal config values or exact binary64 vector values."""
    if isinstance(value, Decimal):
        return arb(str(value))
    if isinstance(value, (float, np.floating)):
        return arb(float(value))
    if isinstance(value, (int, np.integer)):
        return arb(int(value))
    if isinstance(value, str):
        return arb(value)
    raise TypeError(f"unsupported scalar input type: {type(value).__name__}")


def _acb(real: Any, imag: Any = 0) -> acb:
    return acb(_arb(real), _arb(imag))


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise CertificationInputError(message)


def _finite_real(x: arb, label: str) -> None:
    _require(x.is_finite(), f"{label} is not a finite Arb ball")


def _finite_complex(z: acb, label: str) -> None:
    _require(z.is_finite(), f"{label} is not a finite Acb ball")


def _excludes_zero(z: acb | arb, label: str) -> None:
    _require(not z.contains(0), f"{label} interval contains zero")


def _ball_record(x: arb) -> dict[str, str]:
    """Record the rigorous Arb enclosure and separate endpoint enclosures."""
    with ctx.workprec(256):
        return {
            "ball": str(x),
            "lower_endpoint_ball_enclosure": str(x.lower()),
            "upper_endpoint_ball_enclosure": str(x.upper()),
        }


def _acb_record(z: acb) -> str:
    with ctx.workprec(256):
        return str(z)


def _decimal_text(value: Any) -> str:
    d = value if isinstance(value, Decimal) else Decimal(str(value))
    text = format(d, "f")
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return text or "0"


@dataclass(frozen=True)
class StateCertificate:
    status: str
    precision_bits: int
    alpha: acb
    beta: acb
    u: arb
    center: acb
    t_max: arb
    center_distance: arb
    radius: arb | None
    margin: arb | None
    checks: dict[str, bool]
    reason: str | None = None

    def as_dict(self) -> dict[str, Any]:
        return {
            "status": self.status,
            "precision_bits": self.precision_bits,
            "alpha_acb": _acb_record(self.alpha),
            "beta_acb": _acb_record(self.beta),
            "u": _ball_record(self.u),
            "center": {"real": _ball_record(self.center.real),
                       "imag": _ball_record(self.center.imag)},
            "T_max": _ball_record(self.t_max),
            "center_distance_to_50_ohm": _ball_record(self.center_distance),
            "radius_eta_0_5": _ball_record(self.radius) if self.radius is not None else None,
            "margin_r_minus_d_minus_R": _ball_record(self.margin) if self.margin is not None else None,
            "margin_strictly_positive": self.status == "certified",
            "checks": self.checks,
            "reason": self.reason,
        }


def certify_abcd(
    matrix: tuple[tuple[acb, acb], tuple[acb, acb]],
    source_ohm: acb,
    *,
    eta: arb,
    domain_center_ohm: acb,
    domain_radius: arb,
    start_precision_bits: int = START_PRECISION_BITS,
    max_precision_bits: int = MAX_PRECISION_BITS,
) -> StateCertificate:
    """Enclose R-003B quantities and certify one whole-domain ball inclusion.

    Ambiguous comparisons trigger precision doubling. No midpoint is used to
    decide any sign, denominator, passivity, or inclusion condition.
    """
    if start_precision_bits < 64 or max_precision_bits < start_precision_bits:
        raise ValueError("invalid precision range")
    precision = start_precision_bits
    last_reason = "interval comparisons remained undecided"
    while precision <= max_precision_bits:
        with ctx.workprec(precision):
            a, b = matrix[0]
            c_abcd, d = matrix[1]
            for label, value in (("A", a), ("B", b), ("C", c_abcd), ("D", d),
                                 ("source impedance", source_ohm)):
                _finite_complex(value, label)
            _finite_real(eta, "eta")
            _finite_real(domain_radius, "domain radius")
            _require(eta > 0, "eta must be strictly positive")
            _require(domain_radius >= 0, "domain radius must be nonnegative")
            _require(source_ohm.real > 0, "source resistance must be strictly positive")

            alpha = a + source_ohm * c_abcd
            beta = b + source_ohm * d
            _finite_complex(alpha, "alpha")
            _finite_complex(beta, "beta")
            _excludes_zero(alpha, "alpha denominator")
            reference_resistance = source_ohm.real
            forward_transmission_denominator = (
                a + b / reference_resistance + c_abcd * reference_resistance + d)
            _finite_complex(forward_transmission_denominator,
                            "forward-transmission denominator")
            _excludes_zero(forward_transmission_denominator,
                           "forward-transmission denominator")

            u = (alpha * beta.conjugate()).real
            _finite_real(u, "u")
            if not (u > 0):
                last_reason = "u is not rigorously separated from zero on the positive side"
                precision *= 2
                continue

            center = beta.conjugate() / alpha.conjugate()
            _finite_complex(center, "center")
            center_positive = bool(center.real > 0)
            if not center_positive:
                last_reason = "center real part is not rigorously positive"
                precision *= 2
                continue

            t_max = source_ohm.real / u
            _finite_real(t_max, "T_max")
            if not (t_max > 0 and t_max <= 1):
                last_reason = "T_max is not rigorously contained in (0, 1]"
                precision *= 2
                continue

            distance_denominator = center + domain_center_ohm.conjugate()
            _finite_complex(distance_denominator, "hyperbolic-distance denominator")
            _excludes_zero(distance_denominator, "hyperbolic-distance denominator")
            ratio = abs((center - domain_center_ohm) / distance_denominator)
            _finite_real(ratio, "hyperbolic-distance ratio")
            if not (ratio >= 0 and ratio < 1):
                last_reason = "hyperbolic-distance ratio is not rigorously in [0, 1)"
                precision *= 2
                continue
            center_distance = 2 * ratio.atanh()
            _finite_real(center_distance, "hyperbolic center distance")

            if not (t_max >= eta):
                if t_max < eta:
                    return StateCertificate(
                        "empty_ball", precision, alpha, beta, u, center, t_max,
                        center_distance, None, None,
                        {"alpha_excludes_zero": True, "u_positive": True,
                         "forward_transmission_denominator_excludes_zero": True,
                         "center_real_positive": True, "T_max_in_(0,1]": True,
                         "distance_ratio_in_[0,1)": True, "T_max_ge_eta": False},
                        "T_max is rigorously below eta; the R-003B level set is empty.",
                    )
                last_reason = "T_max versus eta is undecided"
                precision *= 2
                continue

            radius = 2 * (t_max / eta).sqrt().acosh()
            _finite_real(radius, "coverage radius")
            margin = radius - center_distance - domain_radius
            _finite_real(margin, "inclusion margin")
            checks = {
                "alpha_excludes_zero": True,
                "forward_transmission_denominator_excludes_zero": True,
                "u_positive": True,
                "center_real_positive": True,
                "T_max_in_(0,1]": True,
                "distance_ratio_in_[0,1)": True,
                "T_max_ge_eta": True,
            }
            if margin > 0:
                return StateCertificate("certified", precision, alpha, beta, u, center,
                                        t_max, center_distance, radius, margin, checks)
            if margin < 0:
                return StateCertificate(
                    "condition_false", precision, alpha, beta, u, center, t_max,
                    center_distance, radius, margin, checks,
                    "The sufficient single-ball whole-domain inclusion condition is false; this alone does not disprove union coverage.",
                )
            last_reason = "margin interval contains zero"
        precision *= 2

    # Recompute at max precision to return a reviewable enclosure when possible.
    precision = max_precision_bits
    with ctx.workprec(precision):
        a, b = matrix[0]
        c_abcd, d = matrix[1]
        alpha = a + source_ohm * c_abcd
        beta = b + source_ohm * d
        u = (alpha * beta.conjugate()).real
        if alpha.contains(0) or not (u > 0):
            raise CertificationInputError(last_reason)
        center = beta.conjugate() / alpha.conjugate()
        t_max = source_ohm.real / u
        denominator = center + domain_center_ohm.conjugate()
        if denominator.contains(0):
            raise CertificationInputError(last_reason)
        ratio = abs((center - domain_center_ohm) / denominator)
        if not (ratio >= 0 and ratio < 1) or not (t_max > 0 and t_max <= 1):
            raise CertificationInputError(last_reason)
        center_distance = 2 * ratio.atanh()
        radius = 2 * (t_max / eta).sqrt().acosh() if t_max >= eta else None
        margin = radius - center_distance - domain_radius if radius is not None else None
    return StateCertificate(
        "undecided", precision, alpha, beta, u, center, t_max, center_distance,
        radius, margin,
        {"alpha_excludes_zero": True, "u_positive": True,
         "forward_transmission_denominator_excludes_zero": True,
         "center_real_positive": bool(center.real > 0),
         "T_max_in_(0,1]": bool(t_max > 0 and t_max <= 1),
         "distance_ratio_in_[0,1)": bool(ratio >= 0 and ratio < 1),
         "T_max_ge_eta": bool(t_max >= eta)},
        last_reason,
    )


def _matmul(left: tuple[tuple[acb, acb], tuple[acb, acb]],
            right: tuple[tuple[acb, acb], tuple[acb, acb]]):
    return tuple(tuple(sum((left[i][k] * right[k][j] for k in range(2)), acb(0))
                       for j in range(2)) for i in range(2))


def _p(y: acb):
    one, zero = acb(1), acb(0)
    return ((one, zero), (y, one))


def _s(z: acb):
    one, zero = acb(1), acb(0)
    return ((one, z), (zero, one))


def _read_config(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"), parse_float=Decimal)


def _make_branches(config: dict[str, Any], family: str, vector: list[float]) -> list[dict[str, Any]]:
    caps = config["capacitance_families"]
    comp = config["synthetic_component_parameters"]
    bank_total = _arb(caps["per_bank_total_f"])
    deltas: list[arb] = []
    if family == "binary":
        per_bank = caps["binary_delta_c_per_bank_f"]
        for _ in range(3):
            deltas.extend([_arb(per_bank[0]), _arb(per_bank[1])])
    elif family == "nonbinary":
        for q_float in vector[2:]:
            q = _arb(q_float)  # exact binary64 value recovered from the run file
            ratio = _arb("0.2") + _arb("0.6") * q
            delta_1 = bank_total * ratio
            deltas.extend([delta_1, bank_total - delta_1])
    else:
        raise CertificationInputError(f"unsupported family: {family}")

    branches = []
    for bit in range(6):
        coff = _arb(comp["coff_f_by_bit"][bit])
        ron = _arb(comp["ron_ohm_by_bit"][bit])
        rc = _arb(comp["rc_ohm_by_bit"][bit])
        goff = _arb(comp["goff_s_by_bit"][bit])
        delta = deltas[bit]
        _require(ron >= 0 and rc >= 0 and coff >= 0 and goff >= 0 and delta > 0,
                 f"branch {bit} violates passive component constraints")
        con = coff + delta
        _require(con > 0, f"branch {bit} ON capacitance is not strictly positive")
        branches.append({"ron": ron, "rc": rc, "coff": coff,
                         "goff": goff, "con": con})
    return branches


def _double_precision_margin_check(config: dict[str, Any], family: str,
                                   vector: list[float], frequency: Any,
                                   code: tuple[int, ...]) -> float:
    """Non-certifying comparison against the locked binary64 model only."""
    if str(SIM_DIR) not in sys.path:
        sys.path.insert(0, str(SIM_DIR))
    from model import Branch, Parameters, hyperbolic_data, ladder

    # Reparse default floats intentionally: this comparison mirrors the
    # benchmark's IEEE-754 path and is never used by any interval decision.
    float_cfg = json.loads((SIM_DIR / "benchmark_config.json").read_text(encoding="utf-8"))
    comp = float_cfg["synthetic_component_parameters"]
    lo, hi = map(float, comp["inductance_bounds_h"])
    l1 = lo + vector[0] * (hi - lo)
    l2 = lo + vector[1] * (hi - lo)
    if family == "binary":
        pairs = [tuple(map(float, float_cfg["capacitance_families"]["binary_delta_c_per_bank_f"]))] * 3
    else:
        total = float(float_cfg["capacitance_families"]["per_bank_total_f"])
        pairs = []
        for q in vector[2:]:
            ratio = 0.2 + 0.6 * q
            pairs.append((total * ratio, total * (1.0 - ratio)))
    banks = []
    for bank_index, pair in enumerate(pairs):
        branches = []
        for local, delta in enumerate(pair):
            bit = 2 * bank_index + local
            coff = float(comp["coff_f_by_bit"][bit])
            branches.append(Branch(
                bit, coff + delta, float(comp["ron_ohm_by_bit"][bit]),
                float(comp["rc_ohm_by_bit"][bit]), coff,
                float(comp["goff_s_by_bit"][bit]),
            ))
        banks.append(tuple(branches))
    model_cfg = float_cfg["model"]
    params = Parameters(
        complex(*model_cfg["source_ohm"]), l1, l2,
        *map(float, comp["inductor_q_by_element"]), tuple(banks),
        float(model_cfg["frequencies_hz"][0]),
    )
    matrix = ladder(params, code, float(frequency))
    data = hyperbolic_data(matrix, params.source_ohm,
                           float(float_cfg["objective"]["coverage_threshold_eta_min"]))
    center = data["center"]
    domain_center = complex(*float_cfg["load_domain"]["center_ohm"])
    distance = 2.0 * math.atanh(abs((center - domain_center) /
                                    (center + domain_center.conjugate())))
    return float(data["coverage_radius"] - distance -
                 float(float_cfg["load_domain"]["hyperbolic_radius"]))


def build_abcd(config: dict[str, Any], family: str, vector: list[float], frequency: Any,
               code: tuple[int, ...]):
    """Interval implementation of P(Y1)S(Z1)P(Y2)S(Z2)P(Y3)."""
    _require(len(code) == 6 and all(bit in (0, 1) for bit in code), "invalid switch code")
    if len(vector) != (2 if family == "binary" else 5):
        raise CertificationInputError("wrong normalized parameter-vector length")
    _require(all(math.isfinite(x) and 0.0 <= x <= 1.0 for x in vector),
             "candidate vector is nonfinite or outside [0,1]")

    comp = config["synthetic_component_parameters"]
    l_bounds = comp["inductance_bounds_h"]
    l_min, l_max = _arb(l_bounds[0]), _arb(l_bounds[1])
    l1 = l_min + _arb(vector[0]) * (l_max - l_min)
    l2 = l_min + _arb(vector[1]) * (l_max - l_min)
    q1, q2 = (_arb(x) for x in comp["inductor_q_by_element"])
    _require(l1 > 0 and l2 > 0 and q1 > 0 and q2 > 0,
             "inductance and inductor Q must be strictly positive")
    branches = _make_branches(config, family, vector)
    f = _arb(frequency)
    omega = 2 * arb.pi() * f
    _require(f > 0 and omega > 0, "frequency must be strictly positive")
    j = acb(0, 1)
    one = acb(1)

    bank_y = []
    for bank in range(3):
        y = acb(0)
        for local in range(2):
            bit = 2 * bank + local
            br = branches[bit]
            if code[bit]:
                cap_denominator = j * omega * br["con"]
                _finite_complex(cap_denominator, f"branch {bit} capacitor denominator")
                _excludes_zero(cap_denominator, f"branch {bit} capacitor denominator")
                z_cap = 1 / cap_denominator
                z_on = acb(br["ron"] + br["rc"]) + z_cap
                _finite_complex(z_on, f"branch {bit} ON impedance")
                _excludes_zero(z_on, f"branch {bit} ON impedance")
                y += 1 / z_on
            else:
                y += acb(br["goff"], omega * br["coff"])
        bank_y.append(y)

    z1 = acb(omega * l1 / q1, omega * l1)
    z2 = acb(omega * l2 / q2, omega * l2)
    matrix = ((one, acb(0)), (acb(0), one))
    for factor in (_p(bank_y[0]), _s(z1), _p(bank_y[1]), _s(z2), _p(bank_y[2])):
        matrix = _matmul(matrix, factor)
    for label, value in zip(("A", "B", "C", "D"),
                            (matrix[0][0], matrix[0][1], matrix[1][0], matrix[1][1])):
        _finite_complex(value, f"ABCD {label}")
    return matrix


def _select_official_candidates(config: dict[str, Any], report: dict[str, Any]) -> dict[str, dict[str, Any]]:
    opt = config["optimizer_future_only"]
    expected_config_hash = hashlib.sha256((SIM_DIR / "benchmark_config.json").read_bytes()).hexdigest()
    seeds = range(int(opt["restart_seeds_inclusive"][0]), int(opt["restart_seeds_inclusive"][1]) + 1)
    tie_tol = 1e-12
    selected = {}
    for family in ("binary", "nonbinary"):
        rows = []
        for seed in seeds:
            path = RESULTS_DIR / f"{family}_seed_{seed}.json"
            run = json.loads(path.read_text(encoding="utf-8"))
            if run["family"] != family or int(run["seed"]) != seed:
                raise CertificationInputError(f"run identity mismatch: {path.name}")
            if run.get("git_commit") != "9bc2c0eff270b3fe19cb072ba6bed4fe0eef85ce":
                raise CertificationInputError(f"run base commit mismatch: {path.name}")
            if run.get("config_sha256") != expected_config_hash:
                raise CertificationInputError(f"run configuration hash mismatch: {path.name}")
            if (run.get("nfev") != run.get("external_call_count") or
                    run.get("nfev", MAX_PRECISION_BITS + 1) > int(opt["max_evaluations_per_restart"]) or
                    run.get("nfev") != len(run.get("candidate_evaluations", []))):
                raise CertificationInputError(f"run evaluation counters/budget mismatch: {path.name}")
            if run.get("error_counts") != {"expected_numerical_failures": 0, "invalid_candidates": 0}:
                raise CertificationInputError(f"official run contains invalid or failed candidates: {path.name}")
            if any(row.get("status") != "valid" for row in run["candidate_evaluations"]):
                raise CertificationInputError(f"candidate history hides an invalid status: {path.name}")
            records = run["candidate_evaluations"]
            best_record = records[0]
            for candidate in records[1:]:
                delta = float(candidate["J_train"]) - float(best_record["J_train"])
                candidate_vector = tuple(float(x) for x in candidate["vector"])
                incumbent_vector = tuple(float(x) for x in best_record["vector"])
                if delta > tie_tol or (abs(delta) <= tie_tol and candidate_vector < incumbent_vector):
                    best_record = candidate
            if (tuple(float(x) for x in run["locked_vector_normalized"]) !=
                    tuple(float(x) for x in best_record["vector"]) or
                    float(run["J_train_total"]) != float(best_record["J_train"])):
                raise CertificationInputError(f"run winner is not its saved J_train winner: {path.name}")
            if any("validation" in key.lower() for row in records for key in row):
                raise CertificationInputError(f"validation field appears in candidate-selection history: {path.name}")
            rows.append(run)
        winner = rows[0]
        for run in rows[1:]:
            delta = float(run["J_train_total"]) - float(winner["J_train_total"])
            candidate_vector = tuple(float(x) for x in run["locked_vector_normalized"])
            winner_vector = tuple(float(x) for x in winner["locked_vector_normalized"])
            if delta > tie_tol or (abs(delta) <= tie_tol and
                                   (candidate_vector < winner_vector or
                                    (candidate_vector == winner_vector and run["seed"] < winner["seed"]))):
                winner = run
        stated = report["best_training_selected_candidate_per_family"][family]
        if int(stated["seed"]) != int(winner["seed"]):
            raise CertificationInputError(f"report-selected seed disagrees for {family}")
        if tuple(float(x) for x in stated["normalized_vector"]) != tuple(
                float(x) for x in winner["locked_vector_normalized"]):
            raise CertificationInputError(f"report vector disagrees with official run for {family}")
        selected[family] = winner
    return selected


def _input_hashes() -> dict[str, str]:
    files = [
        SIM_DIR / "BENCHMARK_PROTOCOL.md",
        SIM_DIR / "benchmark_config.json",
        SIM_DIR / "model.py",
        SIM_DIR / "optimization_engine.py",
        SIM_DIR / "de_adapter.py",
        SIM_DIR / "benchmark_fixture.py",
        HERE / "certifier.py",
        HERE / "test_certifier.py",
        RESULTS_DIR / "FULL_BENCHMARK_REPORT.md",
        RESULTS_DIR / "FULL_BENCHMARK_REPORT.json",
        SIM_DIR.parent.parent / "03_Results_Registry" / "RESULTS.md",
        SIM_DIR.parent.parent / "02_Research_Tracks" / "ABCD_COVERAGE_V08.md",
    ]
    files.extend(RESULTS_DIR / f"{family}_seed_{seed}.json"
                 for family in ("binary", "nonbinary") for seed in range(101, 121))
    hashes = {}
    for path in files:
        if not path.is_file():
            raise FileNotFoundError(f"required certification input missing: {path}")
        rel = path.relative_to(SIM_DIR.parent.parent).as_posix()
        hashes[rel] = hashlib.sha256(path.read_bytes()).hexdigest()
    return hashes


def run_certification(*, report_path: Path = DEFAULT_REPORT) -> dict[str, Any]:
    config_path = SIM_DIR / "benchmark_config.json"
    config_bytes = config_path.read_bytes()
    config = _read_config(config_path)
    opt_versions = config["optimizer_future_only"]
    if sys.version.split()[0] != str(opt_versions["python_version"]):
        raise CertificationInputError("Python version differs from the locked optimizer environment")
    if np.__version__ != str(opt_versions["numpy_version"]) or scipy.__version__ != str(opt_versions["scipy_version"]):
        raise CertificationInputError("NumPy/SciPy version differs from the locked optimizer environment")
    if not hasattr(flint, "arb") or not hasattr(flint, "acb"):
        raise CertificationInputError("python-flint does not expose Arb and Acb")
    official_report_path = RESULTS_DIR / "FULL_BENCHMARK_REPORT.json"
    official_report = json.loads(official_report_path.read_text(encoding="utf-8"))
    if official_report.get("benchmark_config_sha256") != hashlib.sha256(config_bytes).hexdigest():
        raise CertificationInputError("official benchmark report configuration hash mismatch")
    selected = _select_official_candidates(config, official_report)
    frequencies = config["model"]["frequencies_hz"]
    source_data = config["model"]["source_ohm"]
    source = _acb(source_data[0], source_data[1])
    center = _acb(config["load_domain"]["center_ohm"][0],
                  config["load_domain"]["center_ohm"][1])
    radius = _arb(config["load_domain"]["hyperbolic_radius"])
    eta = _arb(config["objective"]["coverage_threshold_eta_min"])
    codes = [tuple((mask >> bit) & 1 for bit in range(6)) for mask in range(64)]

    started = time.perf_counter()
    cases = []
    margin_values: list[tuple[dict[str, Any], arb]] = []
    double_precision_differences: list[float] = []
    for family in ("binary", "nonbinary"):
        run = selected[family]
        vector = [float(x) for x in run["locked_vector_normalized"]]
        for frequency in frequencies:
            for index, code in enumerate(codes):
                precision = START_PRECISION_BITS
                result = None
                last_exception = None
                while precision <= MAX_PRECISION_BITS:
                    try:
                        with ctx.workprec(precision):
                            matrix = build_abcd(config, family, vector, frequency, code)
                            result = certify_abcd(
                                matrix, source, eta=eta, domain_center_ohm=center,
                                domain_radius=radius,
                                start_precision_bits=precision,
                                max_precision_bits=precision,
                            )
                        if result.status == "undecided":
                            precision *= 2
                            continue
                        break
                    except (ZeroDivisionError, ValueError, ArithmeticError) as exc:
                        last_exception = f"{type(exc).__name__}: {exc}"
                        precision *= 2
                if result is None:
                    raise CertificationInputError(
                        f"could not evaluate {family}/{run['seed']}/{frequency}/{code}: {last_exception}")
                item = {
                    "family": family,
                    "selected_seed": int(run["seed"]),
                    "normalized_vector_binary64_hex": [float(x).hex() for x in vector],
                    "normalized_vector_json_float": vector,
                    "frequency_hz_exact_decimal": _decimal_text(frequency),
                    "code_bits_lsb_first": list(code),
                    "code_index": index,
                    **result.as_dict(),
                }
                # Consistency only: this value is not used to certify or select.
                double_margin = _double_precision_margin_check(
                    config, family, vector, frequency, code)
                interval_midpoint = float(result.margin.mid()) if result.margin is not None else None
                difference = (abs(double_margin - interval_midpoint)
                              if interval_midpoint is not None else None)
                item["double_precision_margin_consistency_only"] = {
                    "margin": double_margin,
                    "absolute_difference_from_Arb_midpoint": difference,
                    "used_for_certification": False,
                }
                item["construction_preconditions"] = {
                    "passive_RLC_elements_proved_by_interval_component_signs": True,
                    "inductances_and_Q_strictly_positive": True,
                    "branch_ON_capacitances_strictly_positive": True,
                    "all_ON_branch_and_component_denominators_exclude_zero": True,
                    "all_ABCD_entries_finite": True,
                    "scope": "Each flag is set only after the corresponding Arb/Acb check in build_abcd or certify_abcd succeeds.",
                }
                if difference is not None:
                    double_precision_differences.append(difference)
                cases.append(item)
                if result.margin is not None:
                    margin_values.append((item, result.margin))

    counts = {status: sum(case["status"] == status for case in cases)
              for status in ("certified", "condition_false", "empty_ball", "undecided")}
    if len(cases) != 384:
        raise RuntimeError(f"expected 384 state-frequency cases, got {len(cases)}")
    report = {
        "schema": "AMN-R003B-eta0.5-certificate-v1.3b",
        "certifier_id": CERTIFIER_ID,
        "scope": {
            "claim": "For each selected candidate, each of 64 state codes, and each configured frequency, the R-003B eta=0.5 ball contains the entire closed Omega=B_H(50 ohm, 0.5).",
            "eta_exact_decimal": str(config["objective"]["coverage_threshold_eta_min"]),
            "domain_center_exact_decimal_ohm": [str(x) for x in config["load_domain"]["center_ohm"]],
            "domain_radius_exact_decimal": str(config["load_domain"]["hyperbolic_radius"]),
            "candidate_selection": "Selected solely by highest saved J_train across official restart files, honoring the configured 1e-12 vector/seed tie rule. Saved binary64 parameter coordinates are used exactly as their IEEE-754 binary values.",
            "configuration_interpretation": "JSON numeric literals are parsed as exact decimal rationals and enclosed by Arb; saved candidate vector coordinates are converted from the exact binary64 values recovered by JSON round-trip parsing.",
            "hardware_scope": "Specified synthetic mathematical circuit model and exact inputs only; no measured hardware claim.",
            "passivity_basis": "The interval ABCD cascade is built only from branch elements whose intervals prove nonnegative Ron, RC, Coff, and Goff, strictly positive ON capacitance, and strictly positive inductance and Q. These series/shunt RLC elements and their cascade are passive; T_max in (0,1] is checked independently as a consequence required by R-003B.",
            "scientific_novelty_claim": False,
        },
        "reproducibility": {
            "git_commit": subprocess_check_output(["git", "rev-parse", "HEAD"]),
            "git_branch": subprocess_check_output(["git", "branch", "--show-current"]),
            "python": sys.version.split()[0],
            "numpy": np.__version__,
            "scipy": scipy.__version__,
            "python_flint": getattr(flint, "__version__", "unknown"),
            "platform": platform.platform(),
            "machine": platform.machine(),
            "initial_precision_bits": START_PRECISION_BITS,
            "maximum_precision_bits": MAX_PRECISION_BITS,
            "precision_escalation": "double working precision until every comparison is decided or 2048 bits is reached",
            "interval_serialization_precision_bits": 256,
            "arithmetic": "FLINT Arb/Acb ball arithmetic; all sign, zero-exclusion, passivity, and margin decisions use interval predicates, never midpoints",
            "rounding_rule": "Arb/Acb balls enclose input-conversion and arithmetic rounding error; JSON decimal literals are parsed as decimal strings, while saved float coordinates are converted as exact binary64 values. Serialized interval balls and endpoint enclosures are emitted at 256-bit formatting precision.",
            "input_sha256": _input_hashes(),
            "certifier_source_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            "certifier_test_sha256": hashlib.sha256((HERE / "test_certifier.py").read_bytes()).hexdigest(),
            "benchmark_config_sha256": hashlib.sha256(config_bytes).hexdigest(),
        },
        "summary": {
            "case_count": len(cases),
            "case_counts": counts,
            "all_384_certified": counts["certified"] == 384,
            "double_precision_consistency_check_only": {
                "case_count": len(double_precision_differences),
                "max_abs_difference_from_Arb_midpoint": max(double_precision_differences),
                "used_to_make_any_certificate_decision": False,
            },
            "minimum_margin_ball": None,
            "elapsed_seconds": time.perf_counter() - started,
        },
        "cases": cases,
    }
    # Report the minimum lower endpoint by Arb comparison at working precision.
    min_case = None
    min_margin = None
    for case, margin in margin_values:
        if case["status"] != "certified":
            continue
        # Arb comparison is decisive only when the whole margin ball is ordered.
        if min_margin is None or margin.lower() < min_margin.lower():
            min_margin, min_case = margin, case
    if min_case is not None:
        minimum_record = _ball_record(min_margin)
        report["summary"]["minimum_margin_ball"] = _ball_record(min_margin)
        report["summary"]["minimum_margin_case"] = {
            "family": min_case["family"], "selected_seed": min_case["selected_seed"],
            "frequency_hz": min_case["frequency_hz_exact_decimal"],
            "code_bits_lsb_first": min_case["code_bits_lsb_first"],
            "lower_endpoint_ball_enclosure": minimum_record["lower_endpoint_ball_enclosure"],
            "margin_ball": min_case["margin_r_minus_d_minus_R"]["ball"],
        }

    _atomic_json_write(report_path, report)
    return report


def subprocess_check_output(args: list[str]) -> str:
    import subprocess
    return subprocess.check_output(args, cwd=SIM_DIR.parent.parent, text=True).strip()


def _atomic_json_write(path: Path, value: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = (json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n").encode()
    fd, tmp = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(tmp, path)
        directory_fd = os.open(path.parent, os.O_RDONLY)
        try:
            os.fsync(directory_fd)
        finally:
            os.close(directory_fd)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


if __name__ == "__main__":
    result = run_certification()
    print(json.dumps({
        "report": str(DEFAULT_REPORT),
        "case_count": result["summary"]["case_count"],
        "case_counts": result["summary"]["case_counts"],
        "minimum_margin_case": result["summary"]["minimum_margin_case"],
    }, indent=2))
