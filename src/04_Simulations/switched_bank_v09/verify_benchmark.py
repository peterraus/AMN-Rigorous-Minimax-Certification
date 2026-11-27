#!/usr/bin/env python3
"""Read-only checks for the AMN benchmark definition; never imports model.py."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
import platform
import sys

import numpy as np
import scipy
from scipy.optimize import differential_evolution
from scipy.stats import qmc


CONFIG_PATH = Path(__file__).with_name("benchmark_config.json")
PROTOCOL_PATH = Path(__file__).with_name("BENCHMARK_PROTOCOL.md")


def load_config() -> dict:
    return json.loads(CONFIG_PATH.read_text(encoding="utf-8"))


def generate_validation_points(config: dict) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    spec = config["validation"]
    rng = np.random.Generator(np.random.PCG64(spec["seed"]))
    engine = qmc.Sobol(d=spec["sobol_dimension"], scramble=spec["scramble"],
                       bits=spec["sobol_bits"], rng=rng)
    uv = engine.random(spec["point_count"])
    if uv.dtype != np.float64 or uv.shape != (spec["point_count"], spec["sobol_dimension"]):
        raise AssertionError(f"unexpected Sobol array {uv.dtype} {uv.shape}")
    if not np.isfinite(uv).all() or not ((uv >= 0.0) & (uv < 1.0)).all():
        raise AssertionError("Sobol coordinates must be finite and in [0,1)")

    radius = float(config["load_domain"]["hyperbolic_radius"])
    center = complex(*config["load_domain"]["center_ohm"])
    radial_u, angular_u = uv[:, 0], uv[:, 1]
    rho = np.arccosh(1.0 + radial_u * (np.cosh(radius) - 1.0))
    theta = 2.0 * np.pi * angular_u
    w = np.tanh(rho / 2.0) * np.exp(1j * theta)
    z = center * (1.0 + w) / (1.0 - w)
    rho_check = 2.0 * np.arctanh(np.abs((z - center) / (z + center.conjugate())))
    if not (np.isfinite(rho).all() and np.isfinite(z).all() and np.isfinite(rho_check).all()):
        raise AssertionError("nonfinite transformed validation point")
    if np.any(rho >= radius) or np.any(z.real <= 0.0) or np.any(rho_check > radius + 1e-12):
        raise AssertionError("validation point lies outside Omega")
    return uv, rho, z


def sha256_le_f64(values: np.ndarray) -> str:
    canonical = np.asarray(values, dtype="<f8", order="C")
    return hashlib.sha256(canonical.tobytes(order="C")).hexdigest()


def sobol_record(config: dict) -> dict:
    uv, rho, z = generate_validation_points(config)
    z_coordinates = np.column_stack((z.real, z.imag))
    return {
        "python": sys.version.split()[0],
        "numpy": np.__version__,
        "scipy": scipy.__version__,
        "platform": platform.platform(),
        "machine": platform.machine(),
        "point_count": int(z.size),
        "sobol_dtype": str(uv.dtype),
        "load_coordinate_dtype": str(z.dtype),
        "sobol_pairs_sha256_le_f64": sha256_le_f64(uv),
        "load_coordinates_re_im_sha256_le_f64": sha256_le_f64(z_coordinates),
        "rho_min": float(rho.min()),
        "rho_max": float(rho.max()),
        "max_domain_residual": float((rho - config["load_domain"]["hyperbolic_radius"]).max()),
    }


def check_objective_order() -> dict:
    # The deliberate frequency/load cross-over makes the two policies differ.
    # Axes are (frequency, load, code).
    t = np.array([
        [[0.9, 0.1], [0.2, 0.3]],
        [[0.2, 0.3], [0.8, 0.1]],
    ], dtype=np.float64)
    intended = min(float(t[f, z, :].max()) for f in range(2) for z in range(2))
    pooled_frequency = min(float(t[:, z, :].max()) for z in range(2))
    if not math.isclose(intended, 0.3) or not math.isclose(pooled_frequency, 0.8):
        raise AssertionError((intended, pooled_frequency))
    if not intended < pooled_frequency:
        raise AssertionError("synthetic regression failed to distinguish policies")
    return {"min_f_min_Z_max_s": intended, "min_Z_max_f_s": pooled_frequency}


def check_definition_consistency(config: dict) -> dict:
    objective = config["objective"]
    protocol = PROTOCOL_PATH.read_text(encoding="utf-8")
    if config["protocol_id"] != "AMN-SWITCHED-BANK-BENCHMARK-v1.0d" or "v1.0d" not in protocol:
        raise AssertionError("protocol revision identifiers disagree")
    expected = "min_f min_{Z in Omega} max_{s=k in K} T_s(Z,f;p)"
    if objective["continuous"] != expected:
        raise AssertionError("JSON continuous objective changed or is inconsistent")
    for key in ("training_estimate", "validation_estimate"):
        if not objective[key].startswith("min_f min_{Z in") or "max_{s=k in K}" not in objective[key]:
            raise AssertionError(f"wrong quantifier order in {key}")
    if not objective["robustness_estimate"].startswith("per_draw min_f min_{Z in"):
        raise AssertionError("wrong robustness quantifier order")
    if "J(p)=min_f min_{Z∈Ω} max_s" not in protocol:
        raise AssertionError("Markdown objective does not match the JSON policy")
    if "J_Q,f(p)=min_{Z∈Q} max_{k∈K}" not in protocol:
        raise AssertionError("Markdown finite-set objective is missing")
    if "max_{s=k in K}" not in objective["training_estimate"] or "max_{s=k in K}" not in objective["validation_estimate"]:
        raise AssertionError("train/validation do not use the same state policy")
    training = config["training_set"]
    if 1 + training["radial_intervals"] * training["angles_per_ring"] != training["point_count"]:
        raise AssertionError("training point count is inconsistent")
    validation = config["validation"]
    if validation["point_count"] != 10000 or validation["boundary_points_in_validation"]:
        raise AssertionError("validation count or boundary policy mismatch")
    for token in ("1 281 punkter", "20 koncentriska ringar", "64 vinklar", "10 000 inre punkter",
                  validation["sobol_pairs_sha256_le_f64"], validation["load_coordinates_re_im_sha256_le_f64"]):
        if token not in protocol:
            raise AssertionError(f"Markdown missing configuration detail: {token}")
    optimizer = config["optimizer_future_only"]
    if (1 + optimizer["max_generations"]) * optimizer["population_size"] != optimizer["max_evaluations_per_restart"]:
        raise AssertionError("optimizer per-restart budget mismatch")
    if optimizer["restart_count"] * optimizer["max_evaluations_per_restart"] != optimizer["max_evaluations_per_family"]:
        raise AssertionError("optimizer family budget mismatch")
    return check_objective_order()


def run_budget_once(seed: int, dimension: int, config: dict) -> dict:
    spec = config["optimizer_future_only"]
    init_rng = np.random.Generator(np.random.PCG64(seed))
    init = qmc.Sobol(d=dimension, scramble=True, bits=32, rng=init_rng).random_base2(6)
    de_rng = np.random.Generator(np.random.PCG64(seed))
    target = np.linspace(0.23, 0.77, dimension, dtype=np.float64)
    calls = 0

    def objective(x: np.ndarray) -> float:
        nonlocal calls
        calls += 1
        # A deterministic synthetic maximization score with nonzero spread.
        score = 1.0 - float(np.sum((np.asarray(x) - target) ** 2)) / dimension
        return -score

    class PlateauStop:
        def __init__(self) -> None:
            self.previous_best: float | None = None
            self.stagnant = 0

        def __call__(self, intermediate_result) -> bool:
            best_score = -float(intermediate_result.fun)
            if self.previous_best is not None and best_score - self.previous_best < spec["early_stop_threshold"]:
                self.stagnant += 1
            else:
                self.stagnant = 0
            self.previous_best = best_score
            return self.stagnant >= spec["early_stop_generations"]

    result = differential_evolution(
        objective,
        bounds=[(0.0, 1.0)] * dimension,
        strategy=spec["strategy"],
        maxiter=spec["max_generations"],
        popsize=spec["population_size"],
        tol=spec["tol"],
        mutation=spec["mutation"],
        recombination=spec["recombination"],
        rng=de_rng,
        callback=PlateauStop(),
        polish=spec["polish"],
        init=init,
        atol=spec["atol"],
        updating=spec["updating"],
        workers=spec["workers"],
        vectorized=spec["vectorized"],
    )
    if calls != result.nfev:
        raise AssertionError(f"counter={calls}, scipy nfev={result.nfev}")
    if calls > spec["max_evaluations_per_restart"]:
        raise AssertionError(f"evaluation budget exceeded: {calls}")
    if calls < spec["population_size"] or (calls - spec["population_size"]) % spec["population_size"]:
        raise AssertionError(f"unexpected partial-generation evaluation count: {calls}")
    return {"x": np.asarray(result.x).tolist(), "fun": float(result.fun), "nfev": int(result.nfev)}


def check_optimizer_budget(config: dict) -> list[dict]:
    spec = config["optimizer_future_only"]
    if spec["polish"] is not False or spec["workers"] != 1 or spec["vectorized"] is not False:
        raise AssertionError("budget test requires polish off and serial scalar calls")
    if (1 + spec["max_generations"]) * spec["population_size"] != spec["max_evaluations_per_restart"]:
        raise AssertionError("configured generation and population budget mismatch")
    if spec["restart_count"] * spec["max_evaluations_per_restart"] != spec["max_evaluations_per_family"]:
        raise AssertionError("configured family budget mismatch")
    results = []
    seeds = (spec["restart_seeds_inclusive"][0], spec["restart_seeds_inclusive"][1])
    for dimension in (spec["binary_dimension"], spec["nonbinary_dimension"]):
        for seed in seeds:
            first = run_budget_once(seed, dimension, config)
            second = run_budget_once(seed, dimension, config)
            if first != second:
                raise AssertionError(f"non-deterministic DE run for dimension {dimension}, seed {seed}")
            results.append({"dimension": dimension, "seed": seed, **first})
    return results


def check_recorded_verification(config: dict, sobol: dict, order: dict, budget: list[dict]) -> None:
    validation = config["validation"]
    record = config["verification_record"]
    env = record["environment"]
    if (sobol["python"], sobol["numpy"], sobol["scipy"], sobol["platform"], sobol["machine"]) != (
        env["python"], env["numpy"], env["scipy"], env["platform"], env["machine"]
    ):
        raise AssertionError("verification environment record differs from active interpreter")
    for key in ("sobol_pairs_sha256_le_f64", "load_coordinates_re_im_sha256_le_f64"):
        if sobol[key] != validation[key]:
            raise AssertionError(f"recorded Sobol checksum mismatch: {key}")
    expected_order = record["objective_order_regression"]
    if order["min_f_min_Z_max_s"] != expected_order["intended_min_f_min_Z_max_s"]:
        raise AssertionError("objective regression result differs from recorded result")
    counts = {f"{item['dimension']}/{item['seed']}": item["nfev"] for item in budget}
    expected_counts = record["synthetic_de_budget_test"]["nfev_by_dimension_and_seed"]
    if counts != expected_counts:
        raise AssertionError(f"budget test count mismatch: {counts} != {expected_counts}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--sobol-only", action="store_true", help="emit canonical Sobol record only")
    args = parser.parse_args()
    config = load_config()
    if sys.version.split()[0] != config["validation"]["python_version"]:
        raise SystemExit("Python version does not match locked benchmark environment")
    if np.__version__ != config["validation"]["numpy_version"]:
        raise SystemExit("NumPy version does not match locked benchmark environment")
    if scipy.__version__ != config["validation"]["scipy_version"]:
        raise SystemExit("SciPy version does not match locked benchmark environment")
    if args.sobol_only:
        print(json.dumps(sobol_record(config), sort_keys=True, separators=(",", ":")))
        return
    sobol = sobol_record(config)
    order = check_definition_consistency(config)
    budget = check_optimizer_budget(config)
    check_recorded_verification(config, sobol, order, budget)
    record = {
        "sobol": sobol,
        "objective_order_regression": order,
        "synthetic_optimizer_budget_tests": budget,
        "switched_bank_model_imported": False,
        "optimization_results_generated": False,
    }
    print(json.dumps(record, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
