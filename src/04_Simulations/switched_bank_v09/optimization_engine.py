"""Objective engine for the locked AMN benchmark (no optimizer is run here)."""
from __future__ import annotations

from dataclasses import dataclass
import json
import math
from pathlib import Path
import time
from typing import Sequence

import numpy as np

from model import Branch, Parameters, enumerate_codes, hyperbolic_data, ladder
from verify_benchmark import generate_validation_points


DEFAULT_CONFIG = Path(__file__).with_name("benchmark_config.json")


class InvalidParameters(ValueError):
    """Parameter vector is malformed or outside its configured family bounds."""


class BenchmarkConfigurationError(RuntimeError):
    """The locked JSON or generated benchmark data is inconsistent."""


class EvaluationFailure(RuntimeError):
    """Expected candidate-specific numerical/passivity failure at a known check."""


@dataclass(frozen=True)
class EvaluationResult:
    value: float
    per_frequency: tuple[float, ...]
    critical_frequency_hz: float
    critical_load_ohm: complex
    critical_code: tuple[int, ...]
    point_count: int
    frequency_count: int
    code_count: int
    elapsed_seconds: float


class BenchmarkObjective:
    """Build states from benchmark_config and evaluate min_f min_Z max_k T.

    `evaluate_training` is the only objective intended for parameter selection.
    `evaluate_validation` exists for held-out reporting and must not feed a search.
    The verified circuit model supplies all ABCD matrices and R-003B checks.
    """

    def __init__(self, config_path: str | Path = DEFAULT_CONFIG):
        self.config_path = Path(config_path)
        try:
            self.config = json.loads(self.config_path.read_text(encoding="utf-8"))
        except Exception as exc:
            raise BenchmarkConfigurationError(f"cannot load benchmark JSON: {exc}") from exc
        self._validate_config()
        self.frequencies = tuple(float(x) for x in self.config["model"]["frequencies_hz"])
        self.codes = tuple(enumerate_codes(self._make_parameters("binary", self._binary_vector())))
        if len(self.codes) != int(self.config["model"]["nominal_codes"]):
            raise BenchmarkConfigurationError("configured nominal code count disagrees with model enumeration")
        self.training_loads = self._make_training_loads()
        _, _, self.validation_loads = generate_validation_points(self.config)

    def _validate_config(self) -> None:
        try:
            model = self.config["model"]
            cap = self.config["capacitance_families"]
            optimizer = self.config["optimizer_future_only"]
            training = self.config["training_set"]
            source = self.config["synthetic_component_parameters"]
            total = float(cap["per_bank_total_f"])
            low_min, low_max = map(float, cap["nonbinary_low_branch_bounds_f"])
            ratio1, ratio2 = map(float, cap["binary_delta_c_per_bank_f"])
            derived1 = total * float(cap["binary_member_ratio"][0]) / sum(cap["binary_member_ratio"])
            derived2 = total * float(cap["binary_member_ratio"][1]) / sum(cap["binary_member_ratio"])
            if not math.isclose(ratio1, derived1, rel_tol=0.0, abs_tol=1e-27):
                raise ValueError("binary branch 1 does not match configured ratio/budget")
            if not math.isclose(ratio2, derived2, rel_tol=0.0, abs_tol=1e-27):
                raise ValueError("binary branch 2 does not match configured ratio/budget")
            if not (low_min <= ratio1 <= low_max and low_min <= ratio2 <= low_max):
                raise ValueError("binary family is outside nonbinary branch bounds")
            if not math.isclose(total, low_min + low_max, rel_tol=0.0, abs_tol=1e-27):
                raise ValueError("nonbinary complementary branch bounds do not preserve bank budget")
            if model["switch_count"] != model["banks"] * model["switches_per_bank"]:
                raise ValueError("configured topology does not match switch count")
            if model["nominal_codes"] != 2 ** model["switch_count"]:
                raise ValueError("configured code count is not 2^switch_count")
            if len(model["frequencies_hz"]) != 3:
                raise ValueError("benchmark requires the locked three-frequency set")
            if training["point_count"] != 1 + training["radial_intervals"] * training["angles_per_ring"]:
                raise ValueError("training point count formula is inconsistent")
            if len(source["ron_ohm_by_bit"]) != model["switch_count"]:
                raise ValueError("component arrays do not match switch count")
            if optimizer["binary_dimension"] != 2 or optimizer["nonbinary_dimension"] != 5:
                raise ValueError("optimizer dimensions disagree with parameterizations")
        except (KeyError, TypeError, ValueError, ZeroDivisionError) as exc:
            raise BenchmarkConfigurationError(f"inconsistent benchmark configuration: {exc}") from exc

    def _binary_vector(self) -> tuple[float, float]:
        # Neutral midpoint of each configured inductance interval.
        return (0.5, 0.5)

    def _validate_vector(self, family: str, vector: Sequence[float]) -> np.ndarray:
        if family not in ("binary", "nonbinary"):
            raise InvalidParameters("family must be 'binary' or 'nonbinary'")
        expected = int(self.config["optimizer_future_only"][f"{family}_dimension"])
        try:
            x = np.asarray(vector, dtype=np.float64)
        except (TypeError, ValueError, OverflowError) as exc:
            raise InvalidParameters(f"parameter vector cannot be converted to float64: {exc}") from exc
        if x.shape != (expected,):
            raise InvalidParameters(f"{family} vector must have shape ({expected},)")
        if not np.isfinite(x).all():
            raise InvalidParameters("all normalized parameters must be finite")
        if np.any(x < 0.0) or np.any(x > 1.0):
            raise InvalidParameters("normalized parameters must lie in [0,1]")
        return x

    def _make_parameters(self, family: str, vector: Sequence[float]) -> Parameters:
        x = self._validate_vector(family, vector)
        config = self.config
        model = config["model"]
        components = config["synthetic_component_parameters"]
        caps = config["capacitance_families"]
        l_min, l_max = map(float, components["inductance_bounds_h"])
        l1 = l_min + float(x[0]) * (l_max - l_min)
        l2 = l_min + float(x[1]) * (l_max - l_min)
        bank_total = float(caps["per_bank_total_f"])
        if family == "binary":
            weights = tuple(float(v) for v in caps["binary_delta_c_per_bank_f"])
            bank_weights = (weights, weights, weights)
        else:
            lower_ratio = float(caps["nonbinary_low_branch_bounds_f"][0]) / bank_total
            upper_ratio = float(caps["nonbinary_low_branch_bounds_f"][1]) / bank_total
            # The affine map endpoints are derived from the locked branch bounds.
            if not math.isclose(lower_ratio, 0.2, abs_tol=1e-15) or not math.isclose(upper_ratio, 0.8, abs_tol=1e-15):
                raise BenchmarkConfigurationError("configured nonbinary ratio bounds no longer match the locked map")
            per_bank = []
            for q in x[2:]:
                ratio = lower_ratio + float(q) * (upper_ratio - lower_ratio)
                delta1 = bank_total * ratio
                per_bank.append((delta1, bank_total - delta1))
            bank_weights = tuple(per_bank)

        banks = []
        for bank_index, pair in enumerate(bank_weights):
            branches = []
            for branch_index, delta_c in enumerate(pair):
                bit = bank_index * 2 + branch_index
                coff = float(components["coff_f_by_bit"][bit])
                branches.append(Branch(
                    bit_position=bit,
                    capacitance_f=coff + float(delta_c),
                    ron_ohm=float(components["ron_ohm_by_bit"][bit]),
                    rcap_ohm=float(components["rc_ohm_by_bit"][bit]),
                    coff_f=coff,
                    goff_s=float(components["goff_s_by_bit"][bit]),
                ))
            banks.append(tuple(branches))
        source = complex(*model["source_ohm"])
        q1, q2 = map(float, components["inductor_q_by_element"])
        params = Parameters(source, l1, l2, q1, q2, tuple(banks), self.frequencies[0])
        # The normalized vector is already checked and the locked affine maps
        # preserve positive physical values. A model-validation error here is
        # a configuration/implementation problem, not a candidate penalty.
        params.validate()
        return params

    def parameter_vector_for_binary_member(self, binary_vector: Sequence[float]) -> tuple[float, ...]:
        """Embed a binary vector in the nonbinary coordinates with identical weights."""
        x = self._validate_vector("binary", binary_vector)
        caps = self.config["capacitance_families"]
        total = float(caps["per_bank_total_f"])
        binary_low = float(caps["binary_delta_c_per_bank_f"][0])
        low_ratio = float(caps["nonbinary_low_branch_bounds_f"][0]) / total
        high_ratio = float(caps["nonbinary_low_branch_bounds_f"][1]) / total
        q_member = (binary_low / total - low_ratio) / (high_ratio - low_ratio)
        return (float(x[0]), float(x[1]), q_member, q_member, q_member)

    def _make_training_loads(self) -> np.ndarray:
        spec = self.config["training_set"]
        center = complex(*self.config["load_domain"]["center_ohm"])
        radius = float(self.config["load_domain"]["hyperbolic_radius"])
        loads = [center]
        for m in range(1, int(spec["radial_intervals"]) + 1):
            rho = m * radius / int(spec["radial_intervals"])
            t = math.tanh(rho / 2.0)
            for j in range(int(spec["angles_per_ring"])):
                theta = 2.0 * math.pi * j / int(spec["angles_per_ring"])
                w = t * complex(math.cos(theta), math.sin(theta))
                loads.append(center * (1.0 + w) / (1.0 - w))
        result = np.asarray(loads, dtype=np.complex128)
        if result.shape != (int(spec["point_count"]),):
            raise BenchmarkConfigurationError("generated training load count disagrees with config")
        self._check_load_domain(result)
        return result

    def _check_load_domain(self, loads: np.ndarray) -> None:
        domain = self.config["load_domain"]
        center = complex(*domain["center_ohm"])
        radius = float(domain["hyperbolic_radius"])
        membership_tol = 1e-12
        if loads.ndim != 1 or not np.isfinite(loads.real).all() or not np.isfinite(loads.imag).all():
            raise BenchmarkConfigurationError("load set must be a finite one-dimensional complex array")
        if np.any(loads.real <= 0.0):
            raise BenchmarkConfigurationError("load set contains non-positive-real impedance")
        d = 2.0 * np.arctanh(np.abs((loads - center) / (loads + center.conjugate())))
        if not np.isfinite(d).all() or np.any(d > radius + membership_tol):
            raise BenchmarkConfigurationError("load set contains a point outside Omega")

    @staticmethod
    def _expected_nonfinite_matrix_error(exc: ValueError) -> bool:
        """Only model validation errors explicitly identifying nonfinite arithmetic."""
        return str(exc) in {
            "series impedance must be finite",
            "shunt admittance must be finite",
            "ABCD entry must be finite",
        }

    @staticmethod
    def _expected_r003b_error(exc: ValueError) -> bool:
        """Documented R-003B domain failures for a generated passive candidate."""
        message = str(exc)
        return (message.startswith("degenerate/non-passive ABCD state:")
                or message.startswith("passivity violation:")
                or message == "ABCD entry must be finite")

    def _state_matrices(self, family: str, vector: Sequence[float]) -> tuple[Parameters, np.ndarray]:
        params = self._make_parameters(family, vector)
        matrices = np.empty((len(self.frequencies), len(self.codes), 2, 2), dtype=np.complex128)
        eta = float(self.config["objective"]["coverage_threshold_eta_min"])
        tolerance = float(self.config["numerics"]["tmax_upper_tolerance"])
        for fi, frequency in enumerate(self.frequencies):
            # Parameters and frequencies are already validated from locked inputs;
            # a new validation/programming error here is not a candidate penalty.
            params.validate(frequency)
            for ki, code in enumerate(self.codes):
                try:
                    matrix = ladder(params, code, frequency)
                except ArithmeticError as exc:
                    raise EvaluationFailure(
                        f"ABCD arithmetic failure at frequency={frequency}, code={code}: {exc}"
                    ) from exc
                except ValueError as exc:
                    if not self._expected_nonfinite_matrix_error(exc):
                        raise
                    raise EvaluationFailure(
                        f"nonfinite ABCD arithmetic at frequency={frequency}, code={code}: {exc}"
                    ) from exc
                try:
                    hyperbolic_data(matrix, params.source_ohm, eta, passivity_tolerance=tolerance)
                except ArithmeticError as exc:
                    raise EvaluationFailure(
                        f"R-003B arithmetic failure at frequency={frequency}, code={code}: {exc}"
                    ) from exc
                except ValueError as exc:
                    if not self._expected_r003b_error(exc):
                        raise
                    raise EvaluationFailure(
                        f"R-003B candidate failure at frequency={frequency}, code={code}: {exc}"
                    ) from exc
                matrices[fi, ki] = matrix
        expected = (3, int(self.config["model"]["nominal_codes"]), 2, 2)
        if matrices.shape != expected:
            raise RuntimeError(f"ABCD sweep shape mismatch: {matrices.shape}, expected {expected}")
        if not np.isfinite(matrices.real).all() or not np.isfinite(matrices.imag).all():
            raise EvaluationFailure(f"nonfinite ABCD sweep values: {matrices.shape}")
        return params, matrices

    @staticmethod
    def _reduce_tensor(power: np.ndarray) -> tuple[float, np.ndarray, tuple[int, int, int]]:
        """Reduce T[load,frequency,code] as min_f min_Z max_code T."""
        if power.ndim != 3:
            raise RuntimeError("transducer-power tensor has invalid axes; expected (load,frequency,code)")
        if not np.isfinite(power).all():
            raise EvaluationFailure("transducer-power tensor contains nonfinite values")
        best_code_at_each_load_frequency = np.max(power, axis=2)
        per_frequency = np.min(best_code_at_each_load_frequency, axis=0)
        fi = int(np.argmin(per_frequency))
        zi = int(np.argmin(best_code_at_each_load_frequency[:, fi]))
        ki = int(np.argmax(power[zi, fi, :]))
        return float(per_frequency[fi]), per_frequency, (zi, fi, ki)

    def _evaluate(self, family: str, vector: Sequence[float], loads: np.ndarray) -> EvaluationResult:
        started = time.perf_counter()
        params, matrices = self._state_matrices(family, vector)
        self._check_load_domain(loads)
        zs = params.source_ohm
        rs = float(zs.real)
        z = loads[:, None, None]
        a = matrices[None, :, :, 0, 0]
        b = matrices[None, :, :, 0, 1]
        c = matrices[None, :, :, 1, 0]
        d = matrices[None, :, :, 1, 1]
        try:
            with np.errstate(over="raise", divide="raise", invalid="raise", under="ignore"):
                denominator = a * z + b + zs * (c * z + d)
                denom_abs_sq = np.abs(denominator) ** 2
                if not np.isfinite(denom_abs_sq).all() or np.any(denom_abs_sq == 0.0):
                    raise EvaluationFailure("nonfinite or zero transducer denominator")
                power = 4.0 * rs * z.real / denom_abs_sq
        except (FloatingPointError, ZeroDivisionError, OverflowError) as exc:
            raise EvaluationFailure(f"transducer-power calculation failed: {exc}") from exc
        if not np.isfinite(power).all():
            raise EvaluationFailure("transducer power contains NaN or infinity")
        tol = float(self.config["numerics"]["tmax_upper_tolerance"])
        if np.any(power < 0.0) or np.any(power > 1.0 + tol):
            raise EvaluationFailure("transducer power violates passive 0<=T<=1 tolerance")
        value, per_frequency, (zi, fi, ki) = self._reduce_tensor(power)
        return EvaluationResult(
            value=value,
            per_frequency=tuple(float(v) for v in per_frequency),
            critical_frequency_hz=self.frequencies[fi],
            critical_load_ohm=complex(loads[zi]),
            critical_code=self.codes[ki],
            point_count=int(loads.size),
            frequency_count=len(self.frequencies),
            code_count=len(self.codes),
            elapsed_seconds=time.perf_counter() - started,
        )

    def evaluate_training(self, family: str, vector: Sequence[float]) -> EvaluationResult:
        """Return J_train; this is the only method intended for parameter search."""
        return self._evaluate(family, vector, self.training_loads)

    def evaluate_validation(self, family: str, vector: Sequence[float]) -> EvaluationResult:
        """Return held-out J_val for reporting only, never for parameter selection."""
        return self._evaluate(family, vector, self.validation_loads)


def diagnostic_vectors(engine: BenchmarkObjective) -> tuple[tuple[float, ...], tuple[tuple[float, ...], ...]]:
    """Fixed midpoint inductances and predeclared bank ratios for train-only diagnostics."""
    binary = (0.5, 0.5)
    nonbinary = (
        (0.5, 0.5, 0.0, 0.0, 0.0),
        (0.5, 0.5, 0.5, 0.5, 0.5),
        (0.5, 0.5, 1.0, 1.0, 1.0),
        engine.parameter_vector_for_binary_member(binary),
    )
    return binary, nonbinary


def main() -> None:
    engine = BenchmarkObjective()
    binary, nonbinary = diagnostic_vectors(engine)
    rows = []
    for family, vectors in (("binary", (binary,)), ("nonbinary", nonbinary)):
        for vector in vectors:
            result = engine.evaluate_training(family, vector)
            rows.append({
                "family": family,
                "vector": list(vector),
                "J_train": result.value,
                "per_frequency": list(result.per_frequency),
                "critical_frequency_hz": result.critical_frequency_hz,
                "critical_load_ohm": [result.critical_load_ohm.real, result.critical_load_ohm.imag],
                "critical_code": list(result.critical_code),
                "states_evaluated": result.frequency_count * result.code_count,
                "elapsed_seconds": result.elapsed_seconds,
            })
    print(json.dumps({
        "protocol_id": engine.config["protocol_id"],
        "optimization_run": False,
        "validation_used_for_selection": False,
        "training_point_count": int(engine.training_loads.size),
        "diagnostics": rows,
    }, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
