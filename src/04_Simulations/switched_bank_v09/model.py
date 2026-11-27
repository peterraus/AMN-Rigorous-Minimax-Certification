"""Validated three-bank switched-capacitor ladder and R-003B utilities."""
from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Iterable, Sequence

Matrix = tuple[tuple[complex, complex], tuple[complex, complex]]


def _finite_real(value: float, label: str) -> None:
    if not math.isfinite(value):
        raise ValueError(f"{label} must be finite")


def _finite_complex(value: complex, label: str) -> None:
    if not (math.isfinite(complex(value).real) and math.isfinite(complex(value).imag)):
        raise ValueError(f"{label} must be finite")


def _validate_frequency(f_hz: float) -> None:
    _finite_real(f_hz, "frequency")
    if f_hz <= 0:
        raise ValueError("frequency must be positive")


def _validate_matrix(m: Matrix) -> None:
    if len(m) != 2 or any(len(row) != 2 for row in m):
        raise ValueError("ABCD matrix must be 2 by 2")
    for row in m:
        for value in row:
            _finite_complex(value, "ABCD entry")


def cascade(left: Matrix, right: Matrix) -> Matrix:
    _validate_matrix(left)
    _validate_matrix(right)
    return tuple(tuple(sum(left[i][k] * right[k][j] for k in range(2)) for j in range(2)) for i in range(2))  # type: ignore[return-value]


def series_impedance(z: complex) -> Matrix:
    _finite_complex(z, "series impedance")
    return ((1+0j, complex(z)), (0j, 1+0j))


def shunt_admittance(y: complex) -> Matrix:
    _finite_complex(y, "shunt admittance")
    return ((1+0j, 0j), (complex(y), 1+0j))


@dataclass(frozen=True)
class Branch:
    """One physical switch branch; bit_position is its stable code index (LSB=0)."""
    bit_position: int
    capacitance_f: float
    ron_ohm: float
    rcap_ohm: float
    coff_f: float
    goff_s: float

    def validate(self) -> None:
        if not isinstance(self.bit_position, int) or isinstance(self.bit_position, bool) or self.bit_position < 0:
            raise ValueError("bit_position must be a nonnegative integer")
        for label, value in (("C_on", self.capacitance_f), ("Ron", self.ron_ohm),
                             ("RC", self.rcap_ohm), ("Coff", self.coff_f), ("Goff", self.goff_s)):
            _finite_real(value, label)
        if self.capacitance_f <= 0 or self.coff_f < 0 or self.ron_ohm < 0 or self.rcap_ohm < 0 or self.goff_s < 0:
            raise ValueError("passive branch requires C_on>0 and all R, Coff, Goff >= 0")

    def admittance(self, f_hz: float, on: bool) -> complex:
        self.validate()
        _validate_frequency(f_hz)
        w = 2 * math.pi * f_hz
        if on:
            z = self.ron_ohm + self.rcap_ohm + 1 / (1j * w * self.capacitance_f)
            return 1 / z
        return self.goff_s + 1j * w * self.coff_f


@dataclass(frozen=True)
class Parameters:
    """Three ordered shunt banks and two series inductors.

    Each inner tuple is a bank. Each branch's bit_position maps it to exactly one
    element of the switch-code tuple. The topology requires at least one branch
    per bank; different banks may contain different positive branch counts.
    """
    source_ohm: complex
    l1_h: float
    l2_h: float
    q1: float
    q2: float
    banks: tuple[tuple[Branch, ...], tuple[Branch, ...], tuple[Branch, ...]]
    default_frequency_hz: float = 1.0e9

    @property
    def switch_count(self) -> int:
        return sum(len(bank) for bank in self.banks)

    @property
    def branches_by_bit(self) -> tuple[Branch, ...]:
        return tuple(sorted((branch for bank in self.banks for branch in bank), key=lambda b: b.bit_position))

    def validate(self, frequency_hz: float | None = None) -> None:
        _validate_frequency(self.default_frequency_hz if frequency_hz is None else frequency_hz)
        _finite_complex(self.source_ohm, "source impedance")
        if self.source_ohm.real <= 0:
            raise ValueError("source resistance must be positive")
        for label, value in (("L1", self.l1_h), ("L2", self.l2_h), ("Q1", self.q1), ("Q2", self.q2)):
            _finite_real(value, label)
        if min(self.l1_h, self.l2_h, self.q1, self.q2) <= 0:
            raise ValueError("L1, L2, Q1 and Q2 must be positive")
        if len(self.banks) != 3:
            raise ValueError("the ladder requires exactly three shunt banks")
        if any(len(bank) == 0 for bank in self.banks):
            raise ValueError("each shunt bank must contain at least one switch branch")
        branches = [branch for bank in self.banks for branch in bank]
        for branch in branches:
            branch.validate()
        positions = [branch.bit_position for branch in branches]
        if len(set(positions)) != len(positions):
            raise ValueError("every switch branch must have a unique bit_position")
        if sorted(positions) != list(range(len(positions))):
            raise ValueError("bit positions must be contiguous from 0 to switch_count-1")

    def passive(self) -> bool:
        try:
            self.validate()
        except (ValueError, TypeError, OverflowError):
            return False
        return True


def inductor_z(f_hz: float, inductance_h: float, q: float) -> complex:
    _validate_frequency(f_hz)
    _finite_real(inductance_h, "inductance")
    _finite_real(q, "inductor Q")
    if inductance_h <= 0 or q <= 0:
        raise ValueError("inductance and Q must be positive")
    w = 2 * math.pi * f_hz
    return w * inductance_h / q + 1j * w * inductance_h


def _validate_code(p: Parameters, code: Sequence[int]) -> tuple[int, ...]:
    p.validate()
    if len(code) != p.switch_count:
        raise ValueError(f"switch code must have {p.switch_count} bits")
    if any(not isinstance(bit, int) or isinstance(bit, bool) or bit not in (0, 1) for bit in code):
        raise ValueError("switch code entries must be integer 0 or 1")
    return tuple(code)


def code_string(p: Parameters, code: Sequence[int]) -> str:
    bits = _validate_code(p, code)
    return "".join(str(bits[i]) for i in reversed(range(len(bits))))


def ladder(p: Parameters, code: Sequence[int], frequency_hz: float | None = None) -> Matrix:
    """Return P(Y1)S(Z1)P(Y2)S(Z2)P(Y3), validating every public input."""
    f = p.default_frequency_hz if frequency_hz is None else frequency_hz
    p.validate(f)
    bits = _validate_code(p, code)
    bank_y = []
    for bank in p.banks:
        bank_y.append(sum((branch.admittance(f, bool(bits[branch.bit_position])) for branch in bank), 0j))
    factors = (shunt_admittance(bank_y[0]),
               series_impedance(inductor_z(f, p.l1_h, p.q1)),
               shunt_admittance(bank_y[1]),
               series_impedance(inductor_z(f, p.l2_h, p.q2)),
               shunt_admittance(bank_y[2]))
    out: Matrix = ((1+0j, 0j), (0j, 1+0j))
    for factor in factors:
        out = cascade(out, factor)
    _validate_matrix(out)
    return out


def transducer_power(m: Matrix, zs: complex, zl: complex) -> float:
    _validate_matrix(m)
    _finite_complex(zs, "source impedance")
    _finite_complex(zl, "load impedance")
    rs, rl = zs.real, zl.real
    if rs <= 0 or rl <= 0:
        raise ValueError("source and load resistances must be positive")
    a, b = m[0]; c, d = m[1]
    den = a * zl + b + zs * (c * zl + d)
    if abs(den) == 0:
        raise ValueError("transducer denominator is zero")
    return 4 * rs * rl / abs(den) ** 2


def hyperbolic_data(m: Matrix, zs: complex, eta_min: float, *, passivity_tolerance: float = 1e-10) -> dict:
    _validate_matrix(m)
    _finite_complex(zs, "source impedance")
    _finite_real(eta_min, "eta_min")
    _finite_real(passivity_tolerance, "passivity tolerance")
    if zs.real <= 0 or eta_min <= 0 or passivity_tolerance < 0:
        raise ValueError("Rs and eta_min must be positive and passivity tolerance nonnegative")
    a, b = m[0]; c, d = m[1]
    alpha, beta = a + zs*c, b + zs*d
    u = (alpha * beta.conjugate()).real
    if abs(alpha) == 0 or not math.isfinite(u) or u <= 0:
        raise ValueError("degenerate/non-passive ABCD state: alpha or u invalid")
    center = beta.conjugate() / alpha.conjugate()
    tmax = zs.real / u
    if not math.isfinite(tmax) or tmax > 1 + passivity_tolerance:
        raise ValueError(f"passivity violation: T_max={tmax}")
    radius = 2 * math.acosh(math.sqrt(tmax / eta_min)) if eta_min <= tmax else None
    return {"alpha": alpha, "beta": beta, "u": u, "center": center, "T_max": tmax, "coverage_radius": radius}


def enumerate_codes(p: Parameters) -> list[tuple[int, ...]]:
    p.validate()
    return [tuple((mask >> bit) & 1 for bit in range(p.switch_count)) for mask in range(1 << p.switch_count)]


def enumerate_states(p: Parameters, frequency_hz: float | None = None, eta_min: float = 0.5) -> list[tuple[tuple[int, ...], Matrix, dict]]:
    f = p.default_frequency_hz if frequency_hz is None else frequency_hz
    p.validate(f)
    return [(code, ladder(p, code, f), hyperbolic_data(ladder(p, code, f), p.source_ohm, eta_min)) for code in enumerate_codes(p)]


def direct_vs_factorized(m: Matrix, zs: complex, zl: complex, eta_min: float = 0.5) -> tuple[float, float]:
    data = hyperbolic_data(m, zs, eta_min)
    direct = transducer_power(m, zs, zl)
    c = data["center"]
    cosh_sq = abs(zl + c.conjugate())**2 / (4 * zl.real * c.real)
    return direct, data["T_max"] / cosh_sq


@dataclass(frozen=True)
class EquivalenceTolerance:
    """Per-entry absolute tolerances: A,D dimensionless; B in ohms; C in siemens."""
    abs_a: float = 1e-10
    abs_b_ohm: float = 1e-8
    abs_c_siemens: float = 1e-10
    abs_d: float = 1e-10
    relative: float = 1e-8

    def validate(self) -> None:
        for name, value in vars(self).items():
            _finite_real(value, name)
            if value < 0:
                raise ValueError("equivalence tolerances must be nonnegative")


def matrices_equivalent_over_frequencies(p: Parameters, left: Sequence[int], right: Sequence[int],
                                         frequencies_hz: Sequence[float],
                                         tolerance: EquivalenceTolerance = EquivalenceTolerance()) -> bool:
    """Compare ABCD entries at all supplied frequencies using |Δ|≤atol+rtol·scale."""
    tolerance.validate()
    if not frequencies_hz:
        raise ValueError("at least one frequency is required for equivalence comparison")
    abs_tols = (tolerance.abs_a, tolerance.abs_b_ohm, tolerance.abs_c_siemens, tolerance.abs_d)
    for f in frequencies_hz:
        ml, mr = ladder(p, left, f), ladder(p, right, f)
        flat_l = (ml[0][0], ml[0][1], ml[1][0], ml[1][1])
        flat_r = (mr[0][0], mr[0][1], mr[1][0], mr[1][1])
        for a, b, atol in zip(flat_l, flat_r, abs_tols):
            if abs(a-b) > atol + tolerance.relative * max(abs(a), abs(b)):
                return False
    return True


def group_electrically_equivalent(p: Parameters, codes: Iterable[Sequence[int]], frequencies_hz: Sequence[float],
                                  tolerance: EquivalenceTolerance = EquivalenceTolerance()) -> list[list[tuple[int, ...]]]:
    """Deterministic representative-based grouping; tolerance proximity may be non-transitive."""
    p.validate()
    tolerance.validate()
    normalized = sorted({_validate_code(p, code) for code in codes}, key=lambda c: tuple(reversed(c)))
    groups: list[list[tuple[int, ...]]] = []
    for code in normalized:
        for group in groups:
            if matrices_equivalent_over_frequencies(p, group[0], code, frequencies_hz, tolerance):
                group.append(code)
                break
        else:
            groups.append([code])
    return groups
