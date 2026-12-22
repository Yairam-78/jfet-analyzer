"""Plotting helpers for Lab 06 FET analyzer."""
from __future__ import annotations

import io
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from circuits import CASE_DEFS, bias_line_points, node_voltages
from devices import device_current, saturation_vds_min, transfer_curve


def _device_label(device: str) -> str:
    return {"jfet": "JFET", "dmosfet": "d-MOSFET", "emosfet": "e-MOSFET"}.get(device, device)


def plot_transfer_bias(case_id: str, device: str, params: object, values_si: dict[str, float], result: dict[str, Any]) -> bytes:
    q_vgs = result.get("vgsq_v")
    # widen range to include Q point if needed
    rows = transfer_curve(device, params, n=301, vgs_min=q_vgs, vgs_max=q_vgs)
    vgs_vals = [r["vgs_v"] for r in rows]
    id_ma = [r["id_a"] * 1000.0 for r in rows]

    fig, ax = plt.subplots(figsize=(7.2, 4.8), dpi=140)
    ax.plot(vgs_vals, id_ma, color="#07766e", linewidth=2.4, label=f"{_device_label(device)} transfer")

    # bias line
    id_max = max(max(id_ma) / 1000.0, result["idq_a"] * 1.6, 0.001)
    # for fixed bias (vertical line) handle separately
    case = CASE_DEFS[case_id]
    if case.bias == "fixed":
        vgs_line = result["vgsq_v"]
        ax.plot([vgs_line, vgs_line], [0, id_max * 1000.0], color="#bd7332", linewidth=2.0, label="Bias line (VGS fixed)")
    else:
        # compute line across visible range
        # find id range where vgs stays in plot range
        pts = []
        for k in range(201):
            id_a = id_max * k / 200
            try:
                from circuits import bias_relation_vgs
                vgs = bias_relation_vgs(case_id, values_si, id_a)
            except Exception:
                continue
            pts.append((vgs, id_a * 1000.0))
        if pts:
            ax.plot([p[0] for p in pts], [p[1] for p in pts], color="#bd7332", linewidth=2.0, label="Bias line")

    # Q point
    if not result["is_cutoff"] and result.get("valid", False) or (result["idq_a"] >= 0 and not result["is_cutoff"]):
        q_vgs = result["vgsq_v"]
        q_id = result["idq_a"] * 1000.0
        # draw Q if it's within reasonable plot area
        ax.plot([q_vgs], [q_id], marker="o", markersize=9, color="#103658", markeredgecolor="white", markeredgewidth=1.5, zorder=5, label="Q-point")
        ax.annotate(f"Q ({q_vgs:.3f} V, {q_id:.3f} mA)", xy=(q_vgs, q_id), xytext=(8, 10), textcoords="offset points", fontsize=9, color="#103658", fontweight="bold")
        ax.plot([q_vgs, q_vgs], [0, q_id], color="#8095a2", linestyle="--", linewidth=1.0, alpha=0.8)
        ax.plot([min(vgs_vals), q_vgs], [q_id, q_id], color="#8095a2", linestyle="--", linewidth=1.0, alpha=0.8)

    # markers
    if device in ("jfet", "dmosfet"):
        vp = params.vp_v  # type: ignore[attr-defined]
        idss = params.idss_a * 1000.0  # type: ignore[attr-defined]
        ax.axvline(vp, color="#7a4b8f", linestyle=":", linewidth=1.2, alpha=0.8)
        ax.text(vp + 0.05, max(id_ma) * 0.05, f"VP={vp:g} V", color="#7a4b8f", fontsize=8.5)
        ax.axhline(idss, color="#b06030", linestyle=":", linewidth=1.0, alpha=0.7)
        ax.text(min(vgs_vals) + 0.05, idss + max(id_ma)*0.01, f"IDSS={idss:g} mA", color="#b06030", fontsize=8.5)
    else:
        vt = params.vt_v  # type: ignore[attr-defined]
        ax.axvline(vt, color="#7a4b8f", linestyle=":", linewidth=1.2, alpha=0.8)
        ax.text(vt + 0.05, max(id_ma) * 0.05, f"VT={vt:g} V", color="#7a4b8f", fontsize=8.5)

    ax.set_title(f"{case_id} {case.title} — Transfer / Bias Intersection")
    ax.set_xlabel("VGS (V)")
    ax.set_ylabel("ID (mA)")
    ax.grid(True, linestyle="--", alpha=0.35)
    ax.legend(loc="best", fontsize=8.5)
    # limits
    ax.set_xlim(min(vgs_vals) - 0.5, max(vgs_vals) + 0.5)
    ax.set_ylim(-max(id_ma) * 0.05, max(id_ma) * 1.15 if max(id_ma) > 0 else 1)
    fig.tight_layout()
    buf = io.BytesIO()
    fig.savefig(buf, format="png")
    plt.close(fig)
    return buf.getvalue()


def plot_load_line(case_id: str, device: str, params: object, values_si: dict[str, float], result: dict[str, Any]) -> bytes:
    vdd = values_si["vdd_v"]
    rd = values_si["rd_ohm"]
    rs = values_si["rs_ohm"]
    r_total = rd + rs
    id_sat = vdd / r_total if r_total > 0 else 0

    fig, ax = plt.subplots(figsize=(7.2, 4.8), dpi=140)
    # load line endpoints: (0, VDD/Rtotal) and (VDD, 0)
    ax.plot([0, vdd], [id_sat * 1000.0, 0], color="#4a6c9f", linewidth=2.4, label="DC load line")

    q_vds = result["vdsq_v"]
    q_id = result["idq_a"] * 1000.0
    ax.plot([q_vds], [q_id], marker="o", markersize=9, color="#103658", markeredgecolor="white", markeredgewidth=1.5, zorder=5, label="Q-point")
    ax.annotate(f"Q ({q_vds:.3f} V, {q_id:.3f} mA)", xy=(q_vds, q_id), xytext=(8, 10), textcoords="offset points", fontsize=9, color="#103658", fontweight="bold")
    ax.plot([q_vds, q_vds], [0, q_id], color="#8095a2", linestyle="--", linewidth=1.0, alpha=0.8)
    ax.plot([0, q_vds], [q_id, q_id], color="#8095a2", linestyle="--", linewidth=1.0, alpha=0.8)

    # saturation boundary marker on VDS axis
    vds_min = result["vds_min_v"]
    ax.axvline(vds_min, color="#a65a2c", linestyle=":", linewidth=1.3, alpha=0.9, label=f"VDS min = {vds_min:.3g} V")

    case = CASE_DEFS[case_id]
    ax.set_title(f"{case_id} {case.title} — DC Drain Load Line")
    ax.set_xlabel("VDS (V)")
    ax.set_ylabel("ID (mA)")
    ax.grid(True, linestyle="--", alpha=0.35)
    ax.legend(loc="best", fontsize=8.5)
    xmax = max(vdd, q_vds, vds_min) * 1.15
    ymax = max(id_sat * 1000.0, q_id) * 1.2 if max(id_sat * 1000.0, q_id) > 0 else 1
    ax.set_xlim(-xmax * 0.02, xmax)
    ax.set_ylim(-ymax * 0.05, ymax)
    fig.tight_layout()
    buf = io.BytesIO()
    fig.savefig(buf, format="png")
    plt.close(fig)
    return buf.getvalue()
