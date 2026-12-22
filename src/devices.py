"""Device transfer models for N-channel JFET, d-MOSFET, e-MOSFET.

All functions use SI units (V, A, ohm). UI/unit conversion happens at the edge.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

DeviceType = Literal["jfet", "dmosfet", "emosfet"]

DEVICE_LABELS: dict[DeviceType, str] = {
    "jfet": "N-channel JFET",
    "dmosfet": "N-channel Depletion MOSFET",
    "emosfet": "N-channel Enhancement MOSFET",
}


@dataclass(frozen=True)
class JfetParams:
    idss_a: float
    vp_v: float  # VGS(off), negative for N-channel

    def validate(self) -> None:
        if self.idss_a <= 0:
            raise ValueError("IDSS ต้องมากกว่า 0 mA")
        if self.vp_v >= 0:
            raise ValueError("VP (VGS(off)) ของ N-channel JFET ต้องติดลบ เช่น -4 V")


@dataclass(frozen=True)
class DmosfetParams:
    idss_a: float
    vp_v: float  # VGS(off), negative

    def validate(self) -> None:
        if self.idss_a <= 0:
            raise ValueError("IDSS ต้องมากกว่า 0 mA")
        if self.vp_v >= 0:
            raise ValueError("VP (VGS(off)) ของ N-channel d-MOSFET ต้องติดลบ เช่น -4 V")


@dataclass(frozen=True)
class EmosfetParams:
    vt_v: float
    k_a_per_v2: float  # A/V^2

    def validate(self) -> None:
        if self.vt_v <= 0:
            raise ValueError("VT ของ e-MOSFET (N-channel) ต้องมากกว่า 0 V")
        if self.k_a_per_v2 <= 0:
            raise ValueError("K ต้องมากกว่า 0 (หน่วย mA/V²)")


def shockley_id(idss_a: float, vp_v: float, vgs_v: float) -> float:
    """Shockley transfer for JFET/d-MOSFET. Returns ID (A).

    For JFET callers must ensure VGS is within allowed range (<=0 for ideal JFET gate).
    For d-MOSFET VGS may be positive. At/below VP returns 0.
    """
    if vgs_v <= vp_v:
        return 0.0
    return idss_a * (1.0 - vgs_v / vp_v) ** 2


def emosfet_id(vt_v: float, k_a_per_v2: float, vgs_v: float) -> float:
    """Square-law transfer for enhancement MOSFET. Returns ID (A)."""
    if vgs_v <= vt_v:
        return 0.0
    return k_a_per_v2 * (vgs_v - vt_v) ** 2


def device_current(device: DeviceType, params: object, vgs_v: float) -> float:
    if device == "jfet":
        assert isinstance(params, JfetParams)
        if vgs_v > 0:
            raise ValueError(
                "VGS ต้องไม่เกิน 0 V สำหรับ JFET N-channel (gate junction ต้องไม่ forward-bias ในแบบจำลองนี้)"
            )
        return shockley_id(params.idss_a, params.vp_v, vgs_v)
    if device == "dmosfet":
        assert isinstance(params, DmosfetParams)
        # d-MOSFET can operate with positive VGS (depletion mode device in enhancement region)
        return shockley_id(params.idss_a, params.vp_v, vgs_v)
    if device == "emosfet":
        assert isinstance(params, EmosfetParams)
        return emosfet_id(params.vt_v, params.k_a_per_v2, vgs_v)
    raise ValueError(f"Unknown device: {device}")


def saturation_vds_min(device: DeviceType, params: object, vgs_v: float) -> float:
    """Minimum VDS for saturation/pinch-off condition (V)."""
    if device in ("jfet", "dmosfet"):
        vp_v = params.vp_v  # type: ignore[attr-defined]
        return vgs_v - vp_v
    if device == "emosfet":
        vt_v = params.vt_v  # type: ignore[attr-defined]
        return vgs_v - vt_v
    raise ValueError(f"Unknown device: {device}")


def is_cutoff(device: DeviceType, params: object, vgs_v: float, id_a: float) -> bool:
    if device in ("jfet", "dmosfet"):
        vp_v = params.vp_v  # type: ignore[attr-defined]
        return vgs_v <= vp_v + 1e-12 or id_a <= 1e-12
    if device == "emosfet":
        vt_v = params.vt_v  # type: ignore[attr-defined]
        return vgs_v <= vt_v + 1e-12 or id_a <= 1e-12
    raise ValueError(f"Unknown device: {device}")


def transfer_curve(device: DeviceType, params: object, n: int = 241, vgs_min: float | None = None, vgs_max: float | None = None) -> list[dict[str, float]]:
    """Return points for transfer characteristic plot (VGS vs ID)."""
    if n < 2:
        raise ValueError("points must be >= 2")
    rows: list[dict[str, float]] = []
    if device in ("jfet", "dmosfet"):
        vp_v = params.vp_v  # type: ignore[attr-defined]
        idss_a = params.idss_a  # type: ignore[attr-defined]
        # JFET: show VP..0. d-MOSFET: show VP..|VP| (includes positive VGS region)
        default_max = 0.0 if device == "jfet" else abs(vp_v)
        default_min = vp_v
        lo = default_min if vgs_min is None else min(default_min, vgs_min)
        hi = default_max if vgs_max is None else max(default_max, vgs_max)
        # keep JFET plot from going far into positive unless explicitly needed
        if device == "jfet":
            hi = min(hi, max(0.5, default_max)) if vgs_max is None else hi
        for i in range(n):
            vgs = lo + (hi - lo) * i / (n - 1)
            id_a = shockley_id(idss_a, vp_v, vgs)
            rows.append({"vgs_v": vgs, "id_a": id_a})
        return rows
    if device == "emosfet":
        vt_v = params.vt_v  # type: ignore[attr-defined]
        k = params.k_a_per_v2  # type: ignore[attr-defined]
        default_max = max(vt_v * 3.0, vt_v + 5.0)
        default_min = 0.0
        lo = default_min if vgs_min is None else min(default_min, vgs_min)
        hi = default_max if vgs_max is None else max(default_max, vgs_max)
        for i in range(n):
            vgs = lo + (hi - lo) * i / (n - 1)
            rows.append({"vgs_v": vgs, "id_a": emosfet_id(vt_v, k, vgs)})
        return rows
    raise ValueError(f"Unknown device: {device}")
