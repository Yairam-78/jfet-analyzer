import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from solver import solve_case


def k(x):
    return x * 1000.0


def m(x):
    return x / 1000.0


def ma_per_v2(x):
    return x / 1000.0


class SolverCaseTests(unittest.TestCase):
    def assertCloseM(self, actual, expected, tol=1e-3, msg=""):
        self.assertTrue(abs(actual - expected) <= tol, f"{msg} expected {expected} got {actual}")

    def test_ee02_jfet_self_bias_reference(self):
        r = solve_case("EE02", {"vdd_v": 15, "rd_ohm": k(2), "rs_ohm": k(1), "idss_a": m(8), "vp_v": -4})
        self.assertCloseM(r.idq_a * 1000, 2.0)
        self.assertCloseM(r.vgsq_v, -2.0)
        self.assertCloseM(r.vdsq_v, 9.0)
        self.assertTrue(r.valid)
        self.assertTrue(r.is_saturation)
        self.assertFalse(r.is_cutoff)

    def test_ee03_jfet_voltage_divider_reference(self):
        r = solve_case("EE03", {"vdd_v": 15, "rd_ohm": k(1), "rs_ohm": k(1), "r1_ohm": k(400), "r2_ohm": k(100), "idss_a": m(8), "vp_v": -4})
        self.assertCloseM(r.idq_a * 1000, 4.127, tol=0.01)
        self.assertCloseM(r.vgsq_v, -1.127, tol=0.01)
        self.assertCloseM(r.vdsq_v, 6.746, tol=0.01)
        self.assertCloseM(r.vg_v, 3.0, tol=0.001)
        self.assertTrue(r.valid)

    def test_ee04_dmosfet_fixed_positive_vgs(self):
        r = solve_case("EE04", {"vdd_v": 15, "rd_ohm": k(0.5), "rs_ohm": 0, "vg_v": 1.0, "idss_a": m(8), "vp_v": -4})
        self.assertCloseM(r.idq_a * 1000, 12.5)
        self.assertCloseM(r.vgsq_v, 1.0)
        self.assertCloseM(r.vdsq_v, 8.75)
        self.assertTrue(r.valid)

    def test_ee06_dmosfet_voltage_divider_reference(self):
        r = solve_case("EE06", {"vdd_v": 15, "rd_ohm": k(0.5), "rs_ohm": k(0.2), "r1_ohm": k(400), "r2_ohm": k(100), "idss_a": m(8), "vp_v": -4})
        self.assertCloseM(r.idq_a * 1000, 11.266, tol=0.01)
        self.assertCloseM(r.vgsq_v, 0.7468, tol=0.01)
        self.assertTrue(r.is_saturation)

    def test_ee07_emosfet_fixed_reference(self):
        r = solve_case("EE07", {"vdd_v": 15, "rd_ohm": k(2), "rs_ohm": 0, "vg_v": 4.0, "vt_v": 2.0, "k_a_per_v2": ma_per_v2(1)})
        self.assertCloseM(r.idq_a * 1000, 4.0)
        self.assertCloseM(r.vgsq_v, 4.0)
        self.assertCloseM(r.vdsq_v, 7.0)
        self.assertTrue(r.valid)

    def test_ee08_emosfet_voltage_divider_reference(self):
        r = solve_case("EE08", {"vdd_v": 15, "rd_ohm": k(2), "rs_ohm": k(0.5), "r1_ohm": k(200), "r2_ohm": k(100), "vt_v": 2.0, "k_a_per_v2": ma_per_v2(0.5)})
        self.assertCloseM(r.idq_a * 1000, 2.0, tol=0.01)
        self.assertCloseM(r.vgsq_v, 4.0, tol=0.01)
        self.assertCloseM(r.vdsq_v, 10.0, tol=0.01)
        self.assertTrue(r.valid)

    def test_ee09_emosfet_feedback_reference_selects_physical_root(self):
        r = solve_case("EE09", {"vdd_v": 12, "rd_ohm": k(2), "rs_ohm": 0, "rg_ohm": 10_000_000, "vt_v": 2.0, "k_a_per_v2": ma_per_v2(1)})
        self.assertCloseM(r.idq_a * 1000, 4.0, tol=0.01)
        self.assertCloseM(r.vgsq_v, 4.0, tol=0.01)
        self.assertCloseM(r.vdsq_v, 4.0, tol=0.01)
        self.assertTrue(r.valid)

    def test_ee01_fixed_jfet_default(self):
        r = solve_case("EE01", {"vdd_v": 16, "rd_ohm": k(2), "rs_ohm": 0, "vg_v": -2.0, "idss_a": m(8), "vp_v": -4})
        self.assertCloseM(r.idq_a * 1000, 2.0)
        self.assertTrue(r.valid)

    def test_ee05_dmosfet_self_bias_default(self):
        r = solve_case("EE05", {"vdd_v": 18, "rd_ohm": k(1.5), "rs_ohm": k(0.8), "idss_a": m(10), "vp_v": -4})
        self.assertCloseM(r.idq_a * 1000, 2.5, tol=0.01)
        self.assertCloseM(r.vgsq_v, -2.0, tol=0.01)
        self.assertTrue(r.valid)

    def test_cutoff_when_vgs_below_vt(self):
        r = solve_case("EE07", {"vdd_v": 15, "rd_ohm": k(2), "rs_ohm": 0, "vg_v": 1.0, "vt_v": 2.0, "k_a_per_v2": ma_per_v2(1)})
        self.assertTrue(r.is_cutoff)
        self.assertFalse(r.valid)
        self.assertCloseM(r.idq_a * 1000, 0.0, tol=0.001)

    def test_not_saturation_warning_low_vdd(self):
        r = solve_case("EE02", {"vdd_v": 6, "rd_ohm": k(2), "rs_ohm": k(1), "idss_a": m(8), "vp_v": -4})
        self.assertCloseM(r.idq_a * 1000, 2.0)
        self.assertFalse(r.is_saturation)
        self.assertFalse(r.valid)
        self.assertTrue(any("Saturation" in w or "saturation" in w.lower() for w in r.warnings))


if __name__ == "__main__":
    unittest.main()
