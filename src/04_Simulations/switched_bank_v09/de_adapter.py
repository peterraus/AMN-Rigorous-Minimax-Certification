"""Budget-guarded SciPy differential-evolution adapter for the locked AMN run.

This module does not start a run at import time. Expected invalid candidates
are penalized and counted. Unexpected exceptions are deliberately propagated.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
import json
import math
from pathlib import Path
import re
import time
from types import TracebackType
from typing import Callable, Sequence

import numpy as np
from scipy.optimize import differential_evolution
from scipy.stats import qmc

from optimization_engine import BenchmarkObjective, EvaluationFailure, InvalidParameters


CONFIG_PATH = Path(__file__).with_name("benchmark_config.json")


class EvaluationBudgetExceeded(RuntimeError):
    """Raised before an objective call that would exceed the run budget."""


@dataclass(frozen=True)
class CandidateRecord:
    evaluation_number: int
    seed: int
    family: str
    vector: tuple[float, ...]
    j_train: float | None
    j_train_per_frequency: tuple[float, ...] | None
    objective_value: float
    status: str
    error_category: str | None
    reason: str | None


@dataclass(frozen=True)
class DERunResult:
    family: str
    seed: int
    best_vector: tuple[float, ...]
    best_j_train: float
    best_j_train_per_frequency: tuple[float, ...] | None
    scipy_nfev: int
    external_nfev: int
    invalid_count: int
    failure_count: int
    expected_numerical_failure_count: int
    completed_generations: int
    stop_reason: str
    elapsed_seconds: float
    scipy_message: str
    all_candidate_records: tuple[CandidateRecord, ...]

    def as_dict(self, include_records: bool = False) -> dict:
        out = asdict(self)
        if not include_records:
            out.pop("all_candidate_records")
        else:
            out["all_candidate_records"] = [asdict(r) for r in self.all_candidate_records]
        out["error_counts"] = {
            "invalid_candidates": self.invalid_count,
            "expected_numerical_failures": self.expected_numerical_failure_count,
        }
        out["error_log"] = [
            {
                "category": r.error_category,
                "description": r.reason,
                "seed": r.seed,
                "family": r.family,
                "evaluation_number": r.evaluation_number,
            }
            for r in self.all_candidate_records if r.error_category is not None
        ]
        return out


def _best_record(records: Sequence[CandidateRecord], tie_tolerance: float) -> CandidateRecord:
    valid = [r for r in records if r.status == "valid" and r.j_train is not None]
    if not valid:
        raise RuntimeError("DE run produced no valid candidate")
    best = valid[0]
    for candidate in valid[1:]:
        delta = candidate.j_train - best.j_train
        if delta > tie_tolerance:
            best = candidate
        elif abs(delta) <= tie_tolerance and candidate.vector < best.vector:
            best = candidate
    return best


def _safe_error_description(exc: Exception) -> str:
    """Produce short deterministic diagnostics without leaking local paths."""
    message = " ".join(str(exc).split())
    local_root = re.search(r"(?<!\w)/(?:Users|home|private|tmp|var|Volumes)/", message)
    if local_root:
        message = message[:local_root.start()] + "<path>"
    if re.search(r"(?i)(?:[A-Z]:\\Users\\|\\\\[^\\]+\\[^\\]+\\)", message):
        message = re.sub(r"(?i)(?:[A-Z]:\\Users\\|\\\\[^\\]+\\[^\\]+\\).*", "<path>", message)
    message = re.sub(r"(?<![\w])/(?:[^\s/:]+/)*[^\s/:]+", "<path>", message)
    return message[:240] or type(exc).__name__


def run_de(
    family: str,
    seed: int,
    objective: Callable[[str, Sequence[float]], float],
    *,
    config_path: str | Path = CONFIG_PATH,
    budget: int | None = None,
) -> DERunResult:
    """Run one locked DE restart; objective returns J_train (maximized)."""
    try:
        config = json.loads(Path(config_path).read_text(encoding="utf-8"))
        spec = config["optimizer_future_only"]
        dimension = int(spec[f"{family}_dimension"])
        if family not in ("binary", "nonbinary"):
            raise ValueError("family must be binary or nonbinary")
    except Exception as exc:
        raise ValueError(f"invalid locked optimizer configuration: {exc}") from exc

    population_size = int(spec["population_size"])
    maxiter = int(spec["max_generations"])
    evaluation_limit = int(spec["max_evaluations_per_restart"] if budget is None else budget)
    if evaluation_limit < population_size or evaluation_limit % population_size:
        raise ValueError("budget must fit the complete initial population and whole generations")
    if evaluation_limit > int(spec["max_evaluations_per_restart"]):
        raise ValueError("requested budget exceeds locked per-restart maximum")
    if evaluation_limit != population_size * (1 + maxiter) and budget is None:
        raise ValueError("locked DE budget is inconsistent with population and generation count")

    init_rng = np.random.Generator(np.random.PCG64(int(seed)))
    sobol_bits = int(config["validation"]["sobol_bits"])
    initial = qmc.Sobol(d=dimension, scramble=True, bits=sobol_bits, rng=init_rng).random_base2(6)
    if initial.shape != (population_size, dimension) or not np.isfinite(initial).all():
        raise RuntimeError("Sobol initialization did not produce the locked population")

    bounds = [tuple(map(float, spec["normalized_parameter_bounds"]))] * dimension
    invalid_penalty = float(spec["invalid_candidate_objective_for_minimization"])
    valid_j_upper = 1.0 + float(config["numerics"]["tmax_upper_tolerance"])
    count = 0
    invalid_count = 0
    failure_count = 0
    generation_count = 0
    low_improvement_generations = 0
    best_seen_j = -math.inf
    generation_anchor_j = -math.inf
    records: list[CandidateRecord] = []
    unexpected_exception: Exception | None = None
    unexpected_traceback: TracebackType | None = None
    started = time.perf_counter()

    def counted_negative_j(x: np.ndarray) -> float:
        nonlocal count, invalid_count, failure_count, best_seen_j, generation_anchor_j
        nonlocal unexpected_exception, unexpected_traceback
        if count >= evaluation_limit:
            raise EvaluationBudgetExceeded(
                f"evaluation {count + 1} would exceed locked budget {evaluation_limit}"
            )
        count += 1  # Count every attempt before any candidate validation/evaluation.
        vector = tuple(float(v) for v in x)
        if len(vector) != dimension or not all(math.isfinite(v) and 0.0 <= v <= 1.0 for v in vector):
            invalid_count += 1
            records.append(CandidateRecord(
                count, int(seed), family, vector, None, None, invalid_penalty,
                "invalid", "invalid_parameter", "outside normalized [0,1] bounds",
            ))
            return invalid_penalty
        try:
            raw_result = objective(family, vector)
            per_frequency = getattr(raw_result, "per_frequency", None)
            j = float(getattr(raw_result, "value", raw_result))
        except InvalidParameters as exc:
            invalid_count += 1
            records.append(CandidateRecord(
                count, int(seed), family, vector, None, None, invalid_penalty,
                "invalid", "invalid_parameter", _safe_error_description(exc),
            ))
            return invalid_penalty
        except EvaluationFailure as exc:
            failure_count += 1
            records.append(CandidateRecord(
                count, int(seed), family, vector, None, None, invalid_penalty,
                "failed_evaluation", "expected_numerical_failure", _safe_error_description(exc),
            ))
            return invalid_penalty
        except Exception as exc:
            # SciPy may wrap TypeError/ValueError from its map layer. Retain and
            # re-raise the original unexpected exception after the solver exits.
            unexpected_exception = exc
            unexpected_traceback = exc.__traceback__
            raise
        # Any other exception is an unexpected program error and must not be hidden.
        if not math.isfinite(j) or j < 0.0 or j > valid_j_upper:
            raise RuntimeError(f"objective returned out-of-range J={j!r}")
        best_seen_j = max(best_seen_j, j)
        normalized_per_frequency = (tuple(float(v) for v in per_frequency)
                                    if per_frequency is not None else None)
        records.append(CandidateRecord(
            count, int(seed), family, vector, j, normalized_per_frequency, -j,
            "valid", None, None,
        ))
        # SciPy evaluates the initial population first; anchor improvement at its best.
        if count == population_size:
            generation_anchor_j = best_seen_j
        return -j  # SciPy minimizes, so negate the benchmark's maximized J.

    def callback(intermediate_result) -> bool:
        nonlocal generation_count, low_improvement_generations, generation_anchor_j
        generation_count += 1
        improvement = best_seen_j - generation_anchor_j
        if improvement < float(spec["early_stop_threshold"]):
            low_improvement_generations += 1
        else:
            low_improvement_generations = 0
        generation_anchor_j = best_seen_j
        return low_improvement_generations >= int(spec["early_stop_generations"])

    kwargs = dict(
        func=counted_negative_j,
        bounds=bounds,
        strategy=spec["strategy"],
        maxiter=maxiter,
        popsize=population_size,
        tol=float(spec["tol"]),
        mutation=float(spec["mutation"]),
        recombination=float(spec["recombination"]),
        rng=np.random.Generator(np.random.PCG64(int(seed))),
        callback=callback,
        disp=False,
        polish=False,
        init=initial,
        atol=float(spec["atol"]),
        updating=spec["updating"],
        workers=int(spec["workers"]),
        vectorized=bool(spec["vectorized"]),
    )
    try:
        result = differential_evolution(**kwargs)
    except Exception:
        if unexpected_exception is not None:
            raise unexpected_exception.with_traceback(unexpected_traceback)
        raise
    elapsed = time.perf_counter() - started
    if int(result.nfev) != count:
        raise RuntimeError(f"SciPy nfev={result.nfev} disagrees with external count={count}")
    if count > evaluation_limit:
        raise RuntimeError("external counter detected a budget overrun")

    best = _best_record(records, float(spec["tie_break"].split("within ")[1].split()[0]))
    if low_improvement_generations >= int(spec["early_stop_generations"]):
        reason = "five_complete_generations_below_improvement_threshold"
    elif bool(result.success):
        reason = "scipy_zero_spread_termination"
    elif generation_count >= maxiter:
        reason = "max_generations"
    else:
        reason = f"scipy_termination: {result.message}"
    return DERunResult(
        family=family,
        seed=int(seed),
        best_vector=best.vector,
        best_j_train=float(best.j_train),
        best_j_train_per_frequency=best.j_train_per_frequency,
        scipy_nfev=int(result.nfev),
        external_nfev=count,
        invalid_count=invalid_count,
        failure_count=failure_count,
        expected_numerical_failure_count=failure_count,
        completed_generations=generation_count,
        stop_reason=reason,
        elapsed_seconds=elapsed,
        scipy_message=str(result.message),
        all_candidate_records=tuple(records),
    )


def run_locked_pilot() -> dict:
    """Run the four paired benchmark jobs and evaluate held-out scores afterward."""
    engine = BenchmarkObjective()
    rows = []
    for seed in (101, 120):
        for family in ("binary", "nonbinary"):
            run = run_de(family, seed, engine.evaluate_training)
            # Parameter selection is now frozen. Validation is called only here.
            val = engine.evaluate_validation(family, run.best_vector)
            params = engine._make_parameters(family, run.best_vector)
            from model import group_electrically_equivalent
            distinct = len(group_electrically_equivalent(params, engine.codes, engine.frequencies))
            rows.append({
                **run.as_dict(),
                "j_validation": val.value,
                "j_validation_per_frequency": list(val.per_frequency),
                "validation_elapsed_seconds": val.elapsed_seconds,
                "j_train_per_frequency": list(run.best_j_train_per_frequency or ()),
                "nominal_code_count": len(engine.codes),
                "numerically_distinct_state_count": distinct,
            })
    return {
        "label": "synthetic pilot; not continuously certified",
        "benchmark_commit": "f5d7e6db9fff9aa8058db1f15e1fb96a0d9a2321",
        "protocol_id": "AMN-SWITCHED-BANK-BENCHMARK-v1.0d",
        "environment": {"python": "3.14.0", "numpy": "2.5.5", "scipy": "1.18.1"},
        "optimizer_run_count": 4,
        "validation_used_for_selection": False,
        "settings_unchanged_from_locked_protocol": True,
        "runs": rows,
    }


if __name__ == "__main__":
    print(json.dumps(run_locked_pilot(), indent=2, sort_keys=True))
