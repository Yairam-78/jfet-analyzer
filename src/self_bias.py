"""DC self-bias Q-point for an N-channel JFET (Shockley model).

All functions accept and return SI units (V, A, ohm); the CLI performs the
mA / kOhm conversion at its own boundary.

The Q-point is the intersection of two relations:
    Shockley : id = idss * (1 - vgs / vp) ** 2
    Self-bias: vgs = -id * rs
Substituting one into the other gives a quadratic in id, but the two roots are
not equally trustworthy: only the root with vp <= vgs <= 0 describes the device.
This module therefore searches the current directly inside that physical window
instead of picking a quadratic root after the fact.
"""

from __future__ import annotations

import argparse
import sys
from typing import TypedDict

from jfet_model import drain_current, validate_jfet


class QPoint(TypedDict):
    """Q-point in SI units plus the model-validity verdict."""

    idq_a: float
    vgsq_v: float
    vdsq_v: float
    vds_min_v: float
    is_saturation: bool
    status: str
    warnings: list[str]


def check_region(vdsq_v: float, vgsq_v: float, vp_v: float) -> tuple[bool, float]:
    """Return (is_saturation, vds_min_v) where vds_min_v = vgsq - vp."""
    vds_min_v = vgsq_v - vp_v
    # A tiny tolerance keeps a rounded 2.000 V from failing against 1.9999999 V.
    return vdsq_v >= vds_min_v - 1e-9, vds_min_v


def solve_qpoint(
    vdd_v: float,
    rd_ohm: float,
    rs_ohm: float,
    idss_a: float,
    vp_v: float,
    tol_a: float = 1e-12,
    max_iter: int = 200,
) -> QPoint:
    """Find the self-bias operating point and check the saturation assumption."""
    validate_jfet(idss_a, vp_v)
    if vdd_v <= 0:
        raise ValueError("vdd must be greater than 0 V")
    if rd_ohm <= 0:
        raise ValueError("rd must be greater than 0 ohm")
    if rs_ohm <= 0:
        raise ValueError("rs must be greater than 0 ohm")

    def residual(id_a: float) -> float:
        """Shockley current minus the current the bias network demands (A)."""
        vgs_v = -id_a * rs_ohm
        return drain_current(idss_a, vp_v, vgs_v) - id_a

    # At id = 0 the model delivers idss (residual > 0); at id = |vp| / rs the
    # gate is at vp so the model delivers 0 (residual < 0). The residual is
    # strictly decreasing, so exactly one root exists inside this bracket and
    # every id found here automatically satisfies vp <= vgs <= 0.
    low_a = 0.0
    high_a = -vp_v / rs_ohm

    f_low = residual(low_a)
    f_high = residual(high_a)
    if f_low < 0 or f_high > 0:
        # Unreachable for a valid N-channel JFET; failing loudly beats a wrong answer.
        raise RuntimeError(
            "internal error: the self-bias bracket does not contain a root "
            f"(f(0)={f_low:g} A, f({high_a:g})={f_high:g} A)"
        )

    for _ in range(max_iter):
        if high_a - low_a <= tol_a:
            break
        middle_a = 0.5 * (low_a + high_a)
        if residual(middle_a) > 0:
            low_a = middle_a
        else:
            high_a = middle_a
    else:
        raise RuntimeError(
            f"internal error: bisection did not converge in {max_iter} iterations"
        )

    idq_a = 0.5 * (low_a + high_a)
    vgsq_v = -idq_a * rs_ohm
    vdsq_v = vdd_v - idq_a * (rd_ohm + rs_ohm)
    is_saturation, vds_min_v = check_region(vdsq_v, vgsq_v, vp_v)

    warnings: list[str] = []
    if not is_saturation:
        warnings.append(
            "WARNING: Ohmic Region -- these values come from the Shockley "
            "saturation model, which does not apply here. Do not use them as a Q-point."
        )
    if vdsq_v < 0:
        warnings.append(
            "WARNING: VDSQ would be negative, so the bias network cannot deliver "
            "IDQ. The device has left saturation and ID is limited by RD + RS."
        )

    return QPoint(
        idq_a=idq_a,
        vgsq_v=vgsq_v,
        vdsq_v=vdsq_v,
        vds_min_v=vds_min_v,
        is_saturation=is_saturation,
        status="Saturation" if is_saturation else "WARNING: Ohmic Region",
        warnings=warnings,
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="N-channel JFET self-bias Q-point (Shockley model).",
        epilog="CLI units: vdd in V, rd and rs in kOhm, idss in mA, vp in V.",
    )
    parser.add_argument("--vdd", type=float, required=True, help="supply voltage in V")
    parser.add_argument("--rd", type=float, required=True, help="drain resistor in kOhm")
    parser.add_argument("--rs", type=float, required=True, help="source resistor in kOhm")
    parser.add_argument("--idss", type=float, required=True, help="IDSS in mA")
    parser.add_argument("--vp", type=float, required=True, help="VP in V (must be negative)")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    try:
        qpoint = solve_qpoint(
            vdd_v=args.vdd,
            rd_ohm=args.rd * 1000.0,
            rs_ohm=args.rs * 1000.0,
            idss_a=args.idss / 1000.0,
            vp_v=args.vp,
        )
    except ValueError as error:
        print(f"Input error: {error}", file=sys.stderr)
        return 2

    bracket_ma = -args.vp / args.rs  # |VP| / RS already has units of mA here.
    print("Self-bias Q-point (N-channel JFET, Shockley model)")
    print(f"VDD = {args.vdd:.3f} V   RD = {args.rd:.3f} kOhm   RS = {args.rs:.3f} kOhm")
    print(f"IDSS = {args.idss:.3f} mA   VP = {args.vp:.3f} V")
    print(f"root search: bisection on ID in [0.000, {bracket_ma:.3f}] mA")
    print()
    print(f"IDQ  = {qpoint['idq_a'] * 1000.0:.3f} mA")
    print(f"VGSQ = {qpoint['vgsq_v']:.3f} V")
    print(f"VDSQ = {qpoint['vdsq_v']:.3f} V")
    print()
    verdict = "PASS" if qpoint["is_saturation"] else "FAIL"
    comparison = ">=" if qpoint["is_saturation"] else "<"
    print(
        f"Region check : {verdict}  (VDSQ {qpoint['vdsq_v']:.3f} V {comparison} "
        f"VGSQ - VP {qpoint['vds_min_v']:.3f} V)"
    )
    print(f"Status       : {qpoint['status']}")
    for warning in qpoint["warnings"]:
        print(warning)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
