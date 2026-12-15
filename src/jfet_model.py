"""N-channel JFET transfer characteristic according to the Shockley model.

Every function in this module accepts and returns SI units (V, A, ohm).
Converting user-facing mA / kOhm values happens in ``main()`` only, and the
conversion to mA for display happens in the CLI layer. Keeping the model in SI
leaves exactly one place where a unit mistake can happen.
"""

from __future__ import annotations

import argparse
import io
import sys
from pathlib import Path
from typing import BinaryIO, TypedDict

import matplotlib

matplotlib.use("Agg")  # The lab only needs a PNG file, so avoid requiring a display.
import matplotlib.pyplot as plt


class TransferPoint(TypedDict):
    """One sample of the transfer characteristic, in SI units."""

    vgs_v: float
    id_a: float
    status: str


def validate_jfet(idss_a: float, vp_v: float) -> None:
    """Reject parameters that have no physical meaning for an N-channel JFET."""
    if idss_a <= 0:
        raise ValueError("idss must be greater than 0 mA")
    if vp_v >= 0:
        raise ValueError("vp must be negative for an N-channel JFET")


def drain_current(idss_a: float, vp_v: float, vgs_v: float) -> float:
    """Return the drain current in ampere for one gate-source voltage.

    Raises ValueError for vgs > 0 because the Shockley model in this lab only
    covers VP <= VGS <= 0. At or below VP the channel is pinched off, so the
    current is reported as exactly zero instead of the square term, which would
    keep growing for vgs < vp.
    """
    validate_jfet(idss_a, vp_v)
    if vgs_v > 0:
        raise ValueError(
            f"vgs={vgs_v:g} V is outside the model: this lab covers vp <= vgs <= 0"
        )
    if vgs_v <= vp_v:
        return 0.0
    return idss_a * (1.0 - vgs_v / vp_v) ** 2


def sweep_transfer(idss_a: float, vp_v: float, points: int) -> list[TransferPoint]:
    """Sample the transfer curve from VGS = vp to VGS = 0 inclusive."""
    validate_jfet(idss_a, vp_v)
    if points < 2:
        raise ValueError("points must be at least 2")
    step_v = (0.0 - vp_v) / (points - 1)
    rows: list[TransferPoint] = []
    for index in range(points):
        vgs_v = vp_v + step_v * index
        id_a = drain_current(idss_a, vp_v, vgs_v)
        rows.append(
            TransferPoint(
                vgs_v=vgs_v,
                id_a=id_a,
                status="Cutoff" if vgs_v <= vp_v else "Active",
            )
        )
    return rows


def plot_transfer(
    rows: list[TransferPoint],
    idss_a: float,
    vp_v: float,
    output_path: Path | BinaryIO,
    vp_label: bool = True,
    qpoint: dict[str, float] | None = None,
    rs_ohm: float | None = None,
) -> Path | BinaryIO:
    """Draw ID (mA) against VGS (V) and write it to ``output_path``.

    ``qpoint`` is optional: when the caller already solved a self-bias operating
    point it is marked on the curve. ``rs_ohm`` draws the self-bias load line
    (ID = -VGS / RS) so the intersection can be checked by eye against the
    reported IDQ and VGSQ.
    """
    if isinstance(output_path, Path):
        output_path.parent.mkdir(parents=True, exist_ok=True)
    vgs_values = [row["vgs_v"] for row in rows]
    id_ma_values = [row["id_a"] * 1000.0 for row in rows]

    fig, axes = plt.subplots(figsize=(7.2, 4.6), dpi=140)
    axes.plot(vgs_values, id_ma_values, color="#07766e", linewidth=2.4, marker="o",
              markersize=3.2, label="Shockley model")

    if rs_ohm is not None:
        # ID = -VGS / RS is a straight line through the origin; drawing it makes
        # the "two equations, one solution" idea visible instead of abstract.
        line_vgs = [0.0, vp_v]
        line_ma = [0.0, -vp_v / rs_ohm * 1000.0]
        axes.plot(line_vgs, line_ma, color="#7a4b8f", linewidth=1.8, linestyle="--",
                  label=f"Self-bias line (RS = {rs_ohm / 1000.0:g} kOhm)")

    if qpoint is not None:
        q_vgs = qpoint["vgsq_v"]
        q_ma = qpoint["idq_a"] * 1000.0
        axes.plot([q_vgs, q_vgs], [0.0, q_ma], color="#a65a2c", linewidth=1.0,
                  linestyle=":", alpha=0.9)
        axes.plot([min(vgs_values), q_vgs], [q_ma, q_ma], color="#a65a2c",
                  linewidth=1.0, linestyle=":", alpha=0.9)
        axes.plot([q_vgs], [q_ma], marker="o", markersize=9, color="#a65a2c",
                  markeredgecolor="white", markeredgewidth=1.6, zorder=5,
                  label="Q-point")
        axes.annotate(
            f"Q ({q_ma:.3f} mA, {q_vgs:.3f} V)",
            xy=(q_vgs, q_ma),
            xytext=(10, 14),
            textcoords="offset points",
            color="#815025",
            fontsize=9.5,
            fontweight="bold",
        )

    axes.set_title("N-channel JFET Transfer Characteristic")
    axes.set_xlabel("V_GS (V)")
    axes.set_ylabel("I_D (mA)")
    axes.grid(True, linestyle="--", alpha=0.45)
    axes.axhline(idss_a * 1000.0, color="#b06030", linestyle=":", linewidth=1.3)
    axes.annotate(
        f"I_DSS = {idss_a * 1000.0:g} mA",
        xy=(vgs_values[len(vgs_values) // 2], idss_a * 1000.0),
        xytext=(4, 6),
        textcoords="offset points",
        color="#b06030",
        fontsize=9,
    )
    if vp_label:
        axes.axvline(vp_v, color="#7a4b8f", linestyle=":", linewidth=1.3)
        axes.annotate(
            f"V_P = {vp_v:g} V",
            xy=(vp_v, 0.0),
            xytext=(6, 8),
            textcoords="offset points",
            color="#7a4b8f",
            fontsize=9,
        )
    axes.set_xlim(min(vgs_values) - 0.3, max(vgs_values) + 0.3)
    axes.set_ylim(-0.4, idss_a * 1000.0 + 0.9)
    axes.legend(loc="upper left", fontsize=8.5)
    fig.tight_layout()
    fig.savefig(output_path)
    plt.close(fig)
    return output_path


def render_transfer_png(
    rows: list[TransferPoint],
    idss_a: float,
    vp_v: float,
    qpoint: dict[str, float] | None = None,
    rs_ohm: float | None = None,
) -> bytes:
    """Return the same figure as ``plot_transfer`` but as PNG bytes for the web UI."""
    buffer = io.BytesIO()
    plot_transfer(rows, idss_a, vp_v, buffer, qpoint=qpoint, rs_ohm=rs_ohm)
    return buffer.getvalue()


def _print_single_point(row: TransferPoint) -> None:
    print(f"{'VGS (V)':>10} {'ID (mA)':>10}  status")
    print(f"{row['vgs_v']:>10.3f} {row['id_a'] * 1000.0:>10.3f}  {row['status']}")


def _print_curve_summary(rows: list[TransferPoint], idss_a: float, vp_v: float) -> None:
    print(f"points sampled : {len(rows)} (from {vp_v:g} V to 0 V)")
    print(f"IDSS           : {idss_a * 1000.0:.3f} mA")
    print(f"VP             : {vp_v:.3f} V")
    print()
    print(f"{'VGS (V)':>10} {'ID (mA)':>10}  status")
    for row in rows:
        print(f"{row['vgs_v']:>10.3f} {row['id_a'] * 1000.0:>10.3f}  {row['status']}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="N-channel JFET transfer characteristic (Shockley model).",
        epilog="CLI units: idss in mA, vp and vgs in V.",
    )
    parser.add_argument("--idss", type=float, required=True, help="IDSS in mA")
    parser.add_argument("--vp", type=float, required=True, help="VP in V (must be negative)")
    parser.add_argument("--points", type=int, default=41, help="number of curve samples")
    parser.add_argument(
        "--vgs",
        type=float,
        default=None,
        help="evaluate one VGS (V) instead of sweeping the whole curve",
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=Path("outputs/transfer_curve.png"),
        help="PNG output path when sweeping",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    idss_a = args.idss / 1000.0
    vp_v = args.vp

    try:
        if args.vgs is not None:
            row = TransferPoint(
                vgs_v=args.vgs,
                id_a=drain_current(idss_a, vp_v, args.vgs),
                status="Cutoff" if args.vgs <= vp_v else "Active",
            )
            _print_single_point(row)
            return 0
        rows = sweep_transfer(idss_a, vp_v, args.points)
    except ValueError as error:
        print(f"Input error: {error}", file=sys.stderr)
        return 2

    _print_curve_summary(rows, idss_a, vp_v)
    saved_to = plot_transfer(rows, idss_a, vp_v, args.out)
    print(f"\nplot written   : {saved_to}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
