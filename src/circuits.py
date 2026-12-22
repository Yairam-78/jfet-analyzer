"""Bias circuit definitions and calculations for Lab 06 (EE01-EE09).

All calculations are in SI units (V, A, ohm).
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from devices import DeviceType

BiasType = Literal["fixed", "self", "voltage_divider", "feedback"]


@dataclass(frozen=True)
class CaseDef:
    case_id: str
    device: DeviceType
    bias: BiasType
    title: str
    description: str


CASE_DEFS: dict[str, CaseDef] = {
    "EE01": CaseDef("EE01", "jfet", "fixed", "JFET Fixed Bias", "กำหนด VGS จาก Gate Bias โดย Source ต่อลงกราวด์"),
    "EE02": CaseDef("EE02", "jfet", "self", "JFET Self-Bias", "VG≈0 และ VGS = -ID*RS"),
    "EE03": CaseDef("EE03", "jfet", "voltage_divider", "JFET Voltage-Divider Bias", "VG จาก R1,R2 และ VGS = VG - ID*RS"),
    "EE04": CaseDef("EE04", "dmosfet", "fixed", "d-MOSFET Fixed Bias", "ศึกษากรณี VGS ลบ/ศูนย์/บวกตามขอบเขตโมเดล"),
    "EE05": CaseDef("EE05", "dmosfet", "self", "d-MOSFET Self-Bias", "Source resistor feedback กำหนดจุดทำงาน"),
    "EE06": CaseDef("EE06", "dmosfet", "voltage_divider", "d-MOSFET Voltage-Divider Bias", "VG จาก divider และ VGS = VG - ID*RS"),
    "EE07": CaseDef("EE07", "emosfet", "fixed", "e-MOSFET Fixed Bias", "Gate bias ต้องสัมพันธ์กับ VT"),
    "EE08": CaseDef("EE08", "emosfet", "voltage_divider", "e-MOSFET Voltage-Divider Bias", "VG จาก divider และ VGS = VG - ID*RS"),
    "EE09": CaseDef("EE09", "emosfet", "feedback", "e-MOSFET Drain-Feedback Bias", "Gate ต่อ Drain ผ่าน RG, VGS≈VD = VDD - ID*RD"),
}

CASE_ORDER = ["EE01", "EE02", "EE03", "EE04", "EE05", "EE06", "EE07", "EE08", "EE09"]


# Default/reference inputs (display units documented in README/UI):
# V, kOhm, mA, mA/V^2
DEFAULT_INPUTS: dict[str, dict[str, float]] = {
    # EE01: chosen reasonable default (saturation, VG negative). VDD=16,RD=2,VG=-2,IDSS=8,VP=-4
    "EE01": {"vdd_v": 16.0, "rd_kohm": 2.0, "rs_kohm": 0.0, "vg_v": -2.0, "idss_ma": 8.0, "vp_v": -4.0},
    # EE02: from lab spec
    "EE02": {"vdd_v": 15.0, "rd_kohm": 2.0, "rs_kohm": 1.0, "idss_ma": 8.0, "vp_v": -4.0},
    # EE03: from lab spec
    "EE03": {"vdd_v": 15.0, "rd_kohm": 1.0, "rs_kohm": 1.0, "r1_kohm": 400.0, "r2_kohm": 100.0, "idss_ma": 8.0, "vp_v": -4.0},
    # EE04: from lab spec (VGS positive)
    "EE04": {"vdd_v": 15.0, "rd_kohm": 0.5, "rs_kohm": 0.0, "vg_v": 1.0, "idss_ma": 8.0, "vp_v": -4.0},
    # EE05: chosen reasonable default (d-MOSFET self-bias). VDD=18,RD=1.5,RS=0.8,IDSS=10,VP=-4 => IDQ~2.82mA,VGSQ~-2.26V
    "EE05": {"vdd_v": 18.0, "rd_kohm": 1.5, "rs_kohm": 0.8, "idss_ma": 10.0, "vp_v": -4.0},
    # EE06: from lab spec
    "EE06": {"vdd_v": 15.0, "rd_kohm": 0.5, "rs_kohm": 0.2, "r1_kohm": 400.0, "r2_kohm": 100.0, "idss_ma": 8.0, "vp_v": -4.0},
    # EE07: from lab spec
    "EE07": {"vdd_v": 15.0, "rd_kohm": 2.0, "rs_kohm": 0.0, "vg_v": 4.0, "vt_v": 2.0, "k_ma_per_v2": 1.0},
    # EE08: from lab spec
    "EE08": {"vdd_v": 15.0, "rd_kohm": 2.0, "rs_kohm": 0.5, "r1_kohm": 200.0, "r2_kohm": 100.0, "vt_v": 2.0, "k_ma_per_v2": 0.5},
    # EE09: from lab spec (RG large, IG~0; not needed for ideal DC calc but shown)
    "EE09": {"vdd_v": 12.0, "rd_kohm": 2.0, "rs_kohm": 0.0, "rg_mohm": 10.0, "vt_v": 2.0, "k_ma_per_v2": 1.0},
}


def required_fields(case_id: str) -> list[str]:
    bias = CASE_DEFS[case_id].bias
    device = CASE_DEFS[case_id].device
    fields = ["vdd_v", "rd_kohm", "rs_kohm"]
    if bias == "fixed":
        fields.append("vg_v")
    if bias == "voltage_divider":
        fields.extend(["r1_kohm", "r2_kohm"])
    if bias == "feedback":
        fields.append("rg_mohm")
    if device in ("jfet", "dmosfet"):
        fields.extend(["idss_ma", "vp_v"])
    else:
        fields.extend(["vt_v", "k_ma_per_v2"])
    return fields


FIELD_META: dict[str, dict[str, str]] = {
    "vdd_v": {"label": "VDD (V)", "unit": "V"},
    "rd_kohm": {"label": "RD (kΩ)", "unit": "kΩ"},
    "rs_kohm": {"label": "RS (kΩ)", "unit": "kΩ"},
    "rg_mohm": {"label": "RG (MΩ)", "unit": "MΩ"},
    "r1_kohm": {"label": "R1 (kΩ)", "unit": "kΩ"},
    "r2_kohm": {"label": "R2 (kΩ)", "unit": "kΩ"},
    "vg_v": {"label": "VGG / VG (V)", "unit": "V"},
    "idss_ma": {"label": "IDSS (mA)", "unit": "mA"},
    "vp_v": {"label": "VP = VGS(off) (V)", "unit": "V"},
    "vt_v": {"label": "VT (V)", "unit": "V"},
    "k_ma_per_v2": {"label": "K (mA/V²)", "unit": "mA/V²"},
}


def vg_source_voltage(case_id: str, values_si: dict[str, float]) -> float | None:
    """Return VG (V) for divider cases, else None."""
    bias = CASE_DEFS[case_id].bias
    if bias == "voltage_divider":
        vdd = values_si["vdd_v"]
        r1 = values_si["r1_ohm"]
        r2 = values_si["r2_ohm"]
        return vdd * r2 / (r1 + r2)
    if bias == "fixed":
        return values_si["vg_v"]
    if bias == "self":
        return 0.0
    if bias == "feedback":
        return None  # depends on VD
    return None


def node_voltages(case_id: str, values_si: dict[str, float], id_a: float, vgs_v: float) -> dict[str, float]:
    bias = CASE_DEFS[case_id].bias
    vdd = values_si["vdd_v"]
    rd = values_si["rd_ohm"]
    rs = values_si["rs_ohm"]
    vs = id_a * rs
    vd = vdd - id_a * rd
    vds = vdd - id_a * (rd + rs)
    if bias == "voltage_divider":
        vg = vg_source_voltage(case_id, values_si)
        assert vg is not None
    elif bias == "fixed":
        vg = values_si["vg_v"]
    elif bias == "self":
        vg = 0.0
    elif bias == "feedback":
        vg = vd  # IG ~ 0
    else:
        vg = vgs_v + vs
    return {"vg_v": vg, "vs_v": vs, "vd_v": vd, "vds_v": vds}


def bias_relation_vgs(case_id: str, values_si: dict[str, float], id_a: float) -> float:
    """VGS implied by the bias network for a given drain current."""
    bias = CASE_DEFS[case_id].bias
    if bias == "fixed":
        # source grounded
        return values_si["vg_v"] - id_a * values_si["rs_ohm"]
    if bias == "self":
        return -id_a * values_si["rs_ohm"]
    if bias == "voltage_divider":
        vg = vg_source_voltage(case_id, values_si)
        assert vg is not None
        return vg - id_a * values_si["rs_ohm"]
    if bias == "feedback":
        # Drain tied to gate through RG (IG≈0): VG = VD = VDD - ID*RD.
        # VGS = VG - VS = VDD - ID*RD - ID*RS.
        return values_si["vdd_v"] - id_a * (values_si["rd_ohm"] + values_si["rs_ohm"])
    raise ValueError(f"Unknown bias: {bias}")


def bias_line_points(case_id: str, values_si: dict[str, float], id_max_a: float, n: int = 2) -> list[dict[str, float]]:
    """Return points for bias relation on VGS-ID plane.

    For most biases this is a line (2 points enough). We return a small list.
    """
    points = []
    # use id from 0 to a sensible max
    ids = [0.0, id_max_a] if n <= 2 else [id_max_a * i / (n - 1) for i in range(n)]
    for id_a in ids:
        vgs = bias_relation_vgs(case_id, values_si, id_a)
        points.append({"id_a": id_a, "vgs_v": vgs})
    return points
