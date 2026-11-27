"""Unit tests for rigorous R-003B interval certification."""
from __future__ import annotations

import math
import unittest

from flint import acb, arb, ctx

from certifier import CertificationInputError, certify_abcd


ETA = arb("0.5")
Z0 = acb(arb("50"), arb("0"))
R_DOMAIN = arb("0.5")
ZS_50 = acb(arb("50"), arb("0"))


def matrix(a, b, c, d):
    return ((acb(a), acb(b)), (acb(c), acb(d)))


def certify(m, zs=ZS_50, *, start=128, maximum=1024):
    return certify_abcd(m, zs, eta=ETA, domain_center_ohm=Z0,
                        domain_radius=R_DOMAIN,
                        start_precision_bits=start,
                        max_precision_bits=maximum)


def series_resistance_margin(resistance: float) -> float:
    tmax = 50.0 / (50.0 + resistance)
    radius = 2.0 * math.acosh(math.sqrt(tmax / 0.5))
    center_distance = 2.0 * math.atanh(resistance / (100.0 + resistance))
    return radius - center_distance - 0.5


def near_zero_series_resistance() -> float:
    lo, hi = 0.0, 50.0
    for _ in range(100):
        mid = (lo + hi) / 2.0
        if series_resistance_margin(mid) > 0:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2.0


class R003BCertifierTests(unittest.TestCase):
    def test_identity_twoport(self):
        result = certify(matrix(1, 0, 0, 1))
        self.assertEqual(result.status, "certified")
        self.assertTrue(result.t_max == 1)
        self.assertTrue(result.center_distance == 0)
        self.assertTrue(result.margin > 0)

    def test_passive_series_resistance(self):
        result = certify(matrix(1, 10, 0, 1))
        self.assertEqual(result.status, "certified")
        self.assertTrue(result.t_max < 1)
        self.assertTrue(result.center.real > 0)
        self.assertTrue(result.margin > 0)

    def test_reactive_series_component(self):
        result = certify(matrix(1, acb(0, 15), 0, 1))
        self.assertEqual(result.status, "certified")
        self.assertTrue(result.t_max == 1)
        self.assertTrue(result.center.imag < 0)
        self.assertTrue(result.margin > 0)

    def test_complex_source_impedance(self):
        zs = acb(arb("50"), arb("10"))
        result = certify(matrix(1, 0, 0, 1), zs)
        self.assertEqual(result.status, "certified")
        self.assertTrue(result.center.real > 0)
        self.assertTrue(result.margin > 0)

    def test_near_zero_margin_is_not_decided_by_midpoint(self):
        r0 = near_zero_series_resistance()
        result = certify(matrix(1, arb(repr(r0)), 0, 1))
        self.assertIn(result.status, ("certified", "condition_false"))
        self.assertIsNotNone(result.margin)
        self.assertTrue(result.margin.abs_upper() < arb("1e-12"))

    def test_uncertain_near_zero_margin_escalates_then_reports_undecided(self):
        r0 = near_zero_series_resistance()
        uncertain_r = arb(f"[{r0:.17g} +/- 1e-8]")
        result = certify(matrix(1, uncertain_r, 0, 1), start=128, maximum=512)
        self.assertEqual(result.status, "undecided")
        self.assertEqual(result.precision_bits, 512)
        self.assertFalse(result.margin > 0)
        self.assertFalse(result.margin < 0)

    def test_degenerate_alpha_is_rejected(self):
        with self.assertRaises(CertificationInputError):
            certify(matrix(-50, 1, 1, 1))

    def test_nonpassive_tmax_above_one_is_rejected(self):
        with self.assertRaises(CertificationInputError):
            certify(matrix(1, -10, 0, 1))

    def test_higher_precision_enclosures_overlap_and_tighten(self):
        m = matrix(1, 10, 0, 1)
        lo = certify(m, start=128, maximum=128)
        hi = certify(m, start=256, maximum=256)
        self.assertEqual(lo.status, "certified")
        self.assertEqual(hi.status, "certified")
        self.assertTrue(lo.margin.overlaps(hi.margin))
        self.assertTrue(lo.margin.rad() > hi.margin.rad())


if __name__ == "__main__":
    unittest.main()
