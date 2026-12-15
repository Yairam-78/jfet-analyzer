"""Compose the transfer curve and the self-bias solution into one figure.

This module only combines the two models; it holds no physics of its own, so
``jfet_model.py`` and ``self_bias.py`` stay independent and testable separately.

CLI units: vdd in V, rd and rs in kOhm, idss in mA, vp in V.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from jfet_model import plot_transfer, sweep_transfer
from self_bias import solve_qpoint


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Plot the JFET transfer curve together with the self-bias Q-point.",
        epilog="CLI units: vdd in V, rd and rs in kOhm, idss in mA, vp in V.",
    )
    parser.add_argument("--vdd", type=float, required=True, help="supply voltage in V")
    parser.add_argument("--rd", type=float, required=True, help="drain resistor in kOhm")
    parser.add_argument("--rs", type=float, required=True, help="source resistor in kOhm")
    parser.add_argument("--idss", type=float, required=True, help="IDSS in mA")
    parser.add_argument("--vp", type=float, required=True, help="VP in V (must be negative)")
    parser.add_argument("--points", type=int, default=41, help="number of curve samples")
    parser.add_argument(
        "--out",
        type=Path,
        default=Path("outputs/transfer_curve_qpoint.png"),
        help="PNG output path",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    idss_a = args.idss / 1000.0
    rs_ohm = args.rs * 1000.0

    try:
        rows = sweep_transfer(idss_a, args.vp, args.points)
        qpoint = solve_qpoint(
            vdd_v=args.vdd,
            rd_ohm=args.rd * 1000.0,
            rs_ohm=rs_ohm,
            idss_a=idss_a,
            vp_v=args.vp,
        )
    except ValueError as error:
        print(f"Input error: {error}", file=sys.stderr)
        return 2

    saved_to = plot_transfer(
        rows,
        idss_a,
        args.vp,
        args.out,
        qpoint=qpoint,
        rs_ohm=rs_ohm,
    )

    print(f"IDQ  = {qpoint['idq_a'] * 1000.0:.3f} mA")
    print(f"VGSQ = {qpoint['vgsq_v']:.3f} V")
    print(f"VDSQ = {qpoint['vdsq_v']:.3f} V")
    print(f"Status       : {qpoint['status']}")
    for warning in qpoint["warnings"]:
        print(warning)
    print(f"plot written : {saved_to}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
