"""Solve DC Q-point for supported FET bias cases (EE01-EE09).

All values in SI units (V, A, ohm).
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from circuits import CASE_DEFS, bias_relation_vgs, node_voltages
from devices import (
    DeviceType,
    DmosfetParams,
    EmosfetParams,
    JfetParams,
    device_current,
    is_cutoff,
    saturation_vds_min,
)


@dataclass
class SolveResult:
    case_id: str
    device: DeviceType
    bias: str
    idq_a: float
    vgsq_v: float
    vdsq_v: float
    vg_v: float
    vs_v: float
    vd_v: float
    vds_min_v: float
    is_saturation: bool
    is_cutoff: bool
    valid: bool
    status: str
    warnings: list[str]
    notes: list[str]
    equation_summary: list[str]

    def as_dict(self) -> dict[str, Any]:
        return {
            "case_id": self.case_id,
            "device": self.device,
            "bias": self.bias,
            "idq_a": self.idq_a,
            "vgsq_v": self.vgsq_v,
            "vdsq_v": self.vdsq_v,
            "vg_v": self.vg_v,
            "vs_v": self.vs_v,
            "vd_v": self.vd_v,
            "vds_min_v": self.vds_min_v,
            "is_saturation": self.is_saturation,
            "is_cutoff": self.is_cutoff,
            "valid": self.valid,
            "status": self.status,
            "warnings": self.warnings,
            "notes": self.notes,
            "equation_summary": self.equation_summary,
        }


def _validate_common(values_si: dict[str, float]) -> None:
    if values_si["vdd_v"] <= 0:
        raise ValueError("VDD ต้องมากกว่า 0 V")
    if values_si["rd_ohm"] < 0:
        raise ValueError("RD ต้องไม่ติดลบ")
    if values_si["rs_ohm"] < 0:
        raise ValueError("RS ต้องไม่ติดลบ")
    # RD/RS zero allowed in some fixed/feedback cases? RD must be >0 for meaningful amplifier/load line; allow 0? better require >0 for RD except maybe none.
    if values_si["rd_ohm"] <= 0:
        raise ValueError("RD ต้องมากกว่า 0 Ω")
    if values_si["rs_ohm"] < 0:
        raise ValueError("RS ต้องไม่ติดลบ")
    if CASE_DEFS.get(values_si.get("_case_id", ""), None):
        pass


def _check_bias_inputs(case_id: str, values_si: dict[str, float]) -> None:
    bias = CASE_DEFS[case_id].bias
    if values_si.get("rs_ohm", 0) < 0:
        raise ValueError("RS ต้องไม่ติดลบ")
    if bias == "self" and values_si.get("rs_ohm", 0) <= 0:
        raise ValueError("RS ต้องมากกว่า 0 Ω สำหรับ Self-Bias")
    if bias == "voltage_divider":
        if values_si.get("r1_ohm", 0) <= 0 or values_si.get("r2_ohm", 0) <= 0:
            raise ValueError("R1 และ R2 ต้องมากกว่า 0 Ω")
    if bias == "feedback":
        if values_si.get("rg_ohm", 0) <= 0:
            raise ValueError("RG ต้องมากกว่า 0 Ω")
    if bias == "fixed":
        # VG can be any value; JFET validity checked during solve/model.
        pass


def build_device_params(device: DeviceType, values_si: dict[str, float]) -> JfetParams | DmosfetParams | EmosfetParams:
    if device == "jfet":
        p = JfetParams(idss_a=values_si["idss_a"], vp_v=values_si["vp_v"])
        p.validate()
        return p
    if device == "dmosfet":
        p = DmosfetParams(idss_a=values_si["idss_a"], vp_v=values_si["vp_v"])
        p.validate()
        return p
    if device == "emosfet":
        p = EmosfetParams(vt_v=values_si["vt_v"], k_a_per_v2=values_si["k_a_per_v2"])
        p.validate()
        return p
    raise ValueError(f"Unknown device: {device}")


def _solve_for_id(case_id: str, device: DeviceType, params: object, values_si: dict[str, float]) -> tuple[float, float, list[str]]:
    """Return (idq_a, vgsq_v, notes)."""
    notes: list[str] = []
    bias = CASE_DEFS[case_id].bias

    # Fixed bias with RS may still need iteration; but usually RS is given.
    # General approach: solve residual f(id)=device_current(device,params,vgs(id)) - id = 0
    def vgs_of(id_a: float) -> float:
        return bias_relation_vgs(case_id, values_si, id_a)

    def residual(id_a: float) -> float:
        vgs = vgs_of(id_a)
        return device_current(device, params, vgs) - id_a

    # Determine search bracket [0, id_hi]
    id_hi = values_si["vdd_v"] / max(values_si["rd_ohm"] + values_si["rs_ohm"], 1e-12)
    # Also ensure vgs range covers possible device conduction.
    # For JFET/dmos, if vgs(id_hi) much below vp, that's fine.
    # scan to find sign change / candidate brackets
    # endpoint guard (some JFET divider configs make VGS(id=0) > 0, which is invalid for JFET model)
    try:
        _ = vgs_of(0.0)
    except ValueError:
        pass

    # find candidate roots by scanning
    n_scan = 2000
    ids = [id_hi * i / n_scan for i in range(n_scan + 1)]
    res = []
    for id_a in ids:
        try:
            res.append(residual(id_a))
        except ValueError:
            # invalid VGS for this device model in this region (e.g. JFET vgs > 0)
            res.append(float("nan"))

    candidates: list[float] = []
    # root at 0?
    if abs(res[0]) <= 1e-9:
        candidates.append(0.0)
    for i in range(len(ids) - 1):
        a, b = ids[i], ids[i + 1]
        fa, fb = res[i], res[i + 1]
        if any(map(lambda x: x != x, [fa, fb])):  # nan
            # try to detect crossing by skipping nan segments
            continue
        if fa == 0:
            candidates.append(a)
        if fa * fb < 0:
            root = _bisect(lambda x: residual(x), a, b, fa, fb)
            candidates.append(root)
    # include endpoint
    if abs(res[-1]) <= 1e-9:
        candidates.append(ids[-1])

    # dedupe
    uniq: list[float] = []
    for c in candidates:
        if not any(abs(c - u) <= 1e-7 for u in uniq):
            uniq.append(c)

    # choose physical root
    physical: list[tuple[float, float]] = []
    for id_a in uniq:
        if id_a < -1e-9:
            continue
        id_a = max(0.0, id_a)
        try:
            vgs = vgs_of(id_a)
            id_model = device_current(device, params, vgs)
        except ValueError as e:
            notes.append(str(e))
            continue
        if abs(id_model - id_a) > 1e-5:
            continue
        # physical checks
        if not _is_physical(case_id, device, params, values_si, id_a, vgs):
            continue
        physical.append((id_a, vgs))

    if not physical:
        # maybe cutoff solution at 0 is valid if vgs gives cutoff
        try:
            vgs = vgs_of(0.0)
            # allow JFET/dmos cutoff; for JFET vgs must be <=0
            if device == "jfet" and vgs > 0:
                raise ValueError("VGS > 0 สำหรับ JFET ไม่อยู่ในขอบเขตแบบจำลอง")
            id_model = device_current(device, params, vgs)
            if id_model <= 1e-9 and _is_physical_cutoff(case_id, device, params, values_si, 0.0, vgs):
                return 0.0, vgs, notes
        except ValueError:
            pass
        # no solution
        raise ValueError("ไม่พบจุดทำงานที่เป็นไปได้ทางฟิสิกส์จากสมการอุปกรณ์และสมการไบอัส (ตรวจค่าพารามิเตอร์/ช่วงโมเดล)")

    # prefer non-zero saturation-capable root when multiple; but choose the one that passes region best
    # For feedback eMOSFET there can be two mathematical roots; select one with valid region and sensible node voltages.
    def score(item: tuple[float, float]) -> tuple[int, int, float]:
        id_a, vgs = item
        nodes = node_voltages(case_id, values_si, id_a, vgs)
        vds_min = saturation_vds_min(device, params, vgs)
        sat = nodes["vds_v"] >= vds_min - 1e-9
        not_cutoff = 0 if is_cutoff(device, params, vgs, id_a) else 1
        # prefer saturation and non-cutoff
        return (1 if sat else 0, not_cutoff, -abs(id_a))

    physical.sort(key=score, reverse=True)
    if len(physical) > 1:
        notes.append(f"พบคำตอบทางคณิตศาสตร์ {len(physical)} ค่า เลือกค่าที่เป็น physical root และสอดคล้องกับเงื่อนไขการทำงานมากที่สุด")
    return physical[0][0], physical[0][1], notes


def _is_physical(case_id: str, device: DeviceType, params: object, values_si: dict[str, float], id_a: float, vgs_v: float) -> bool:
    nodes = node_voltages(case_id, values_si, id_a, vgs_v)
    # Basic physical sanity checks. Negative VDS is mathematically possible from equations
    # but not a usable operating point; keep it selectable only so we can report a warning.
    if nodes["vd_v"] < -1e-6 or nodes["vd_v"] > values_si["vdd_v"] + 1e-6:
        # allow if caused only by negative VDS edge cases? keep conservative
        pass
    if nodes["vs_v"] < -1e-6 or nodes["vs_v"] > values_si["vdd_v"] + 1e-6:
        return False
    # device-specific gate constraint
    if device == "jfet" and vgs_v > 1e-9:
        return False
    if device == "emosfet" and vgs_v < -1e-9:
        # unusual for this circuit set but not impossible in equations; reject as not expected
        return False
    return True


def _is_physical_cutoff(case_id: str, device: DeviceType, params: object, values_si: dict[str, float], id_a: float, vgs_v: float) -> bool:
    try:
        nodes = node_voltages(case_id, values_si, id_a, vgs_v)
    except Exception:
        return False
    if nodes["vds_v"] < -1e-6:
        return False
    if device == "jfet" and vgs_v > 1e-9:
        return False
    return True


def _cutoff_vgs(device: DeviceType, params: object) -> float:
    if device in ("jfet", "dmosfet"):
        return params.vp_v  # type: ignore[attr-defined]
    return params.vt_v  # type: ignore[attr-defined]


def _bisect(func, a: float, b: float, fa: float, fb: float, tol: float = 1e-12, max_iter: int = 200) -> float:
    lo, hi = a, b
    flo, fhi = fa, fb
    for _ in range(max_iter):
        mid = 0.5 * (lo + hi)
        fmid = func(mid)
        if abs(hi - lo) <= tol or abs(fmid) <= 1e-12:
            return mid
        if flo * fmid <= 0:
            hi, fhi = mid, fmid
        else:
            lo, flo = mid, fmid
    return 0.5 * (lo + hi)


def solve_case(case_id: str, values_si: dict[str, float]) -> SolveResult:
    if case_id not in CASE_DEFS:
        raise ValueError(f"ไม่รู้จักเคส {case_id}")
    case = CASE_DEFS[case_id]
    device = case.device
    bias = case.bias
    _check_bias_inputs(case_id, values_si)
    if values_si["vdd_v"] <= 0:
        raise ValueError("VDD ต้องมากกว่า 0 V")
    if values_si["rd_ohm"] <= 0:
        raise ValueError("RD ต้องมากกว่า 0 Ω")
    if values_si["rs_ohm"] < 0:
        raise ValueError("RS ต้องไม่ติดลบ")

    params = build_device_params(device, values_si)
    warnings: list[str] = []
    notes: list[str] = []
    equations = _equation_summary(case_id)

    try:
        idq_a, vgsq_v, solve_notes = _solve_for_id(case_id, device, params, values_si)
        notes.extend(solve_notes)
    except ValueError as e:
        # Return a non-valid result shell? better raise to UI but UI should show warning.
        raise

    nodes = node_voltages(case_id, values_si, idq_a, vgsq_v)
    vdsq_v = nodes["vds_v"]
    vds_min_v = saturation_vds_min(device, params, vgsq_v)
    sat = vdsq_v >= vds_min_v - 1e-9
    cutoff = is_cutoff(device, params, vgsq_v, idq_a)

    if cutoff:
        warnings.append("อุปกรณ์อยู่ในสภาวะ Cutoff (ID ≈ 0) ตามแบบจำลองที่ใช้")
    if not sat and not cutoff:
        if device in ("jfet", "dmosfet"):
            warnings.append(
                f"ไม่ผ่านเงื่อนไข Saturation: VDSQ = {vdsq_v:.4g} V ต้อง >= VGSQ - VP = {vds_min_v:.4g} V"
            )
        else:
            warnings.append(
                f"ไม่ผ่านเงื่อนไข Saturation: VDSQ = {vdsq_v:.4g} V ต้อง >= VGSQ - VT = {vds_min_v:.4g} V"
            )
    if vdsq_v < -1e-9:
        warnings.append("VDS ติดลบ แสดงว่าจุดที่คำนวณไม่สอดคล้องกับวงจรจริงภายใต้แบบจำลองนี้")
    if device == "jfet" and vgsq_v > 1e-9:
        warnings.append("VGS เป็นบวก ซึ่งอยู่นอกขอบเขตการใช้งาน JFET N-channel แบบปกติ")

    valid = (not cutoff) and sat and (vdsq_v >= -1e-9)
    if cutoff:
        status = "CUTOFF"
    elif not sat:
        status = "NOT_SATURATION"
    elif warnings:
        status = "WARNING"
    else:
        status = "VALID_SATURATION"

    # Notes for teaching
    if device == "dmosfet":
        notes.append("d-MOSFET ใช้ Shockley model ได้ทั้ง VGS ลบ/ศูนย์/บวก (ต่างจาก JFET)")
    if device == "emosfet":
        notes.append("e-MOSFET ใช้สมการ ID = K(VGS-VT)^2 และต้องมี VGS > VT จึงจะนำกระแส")
    if bias == "feedback":
        notes.append("Drain-feedback (source grounded): VGS ≈ VD = VDD - ID*RD (สมมติ IG ≈ 0)")

    return SolveResult(
        case_id=case_id,
        device=device,
        bias=bias,
        idq_a=idq_a,
        vgsq_v=vgsq_v,
        vdsq_v=vdsq_v,
        vg_v=nodes["vg_v"],
        vs_v=nodes["vs_v"],
        vd_v=nodes["vd_v"],
        vds_min_v=vds_min_v,
        is_saturation=sat,
        is_cutoff=cutoff,
        valid=valid,
        status=status,
        warnings=warnings,
        notes=notes,
        equation_summary=equations,
    )


def _equation_summary(case_id: str) -> list[str]:
    case = CASE_DEFS[case_id]
    eqs: list[str] = []
    if case.device in ("jfet", "dmosfet"):
        eqs.append("Device: ID = IDSS * (1 - VGS/VP)^2")
        eqs.append("Saturation check: VDS >= VGS - VP")
    else:
        eqs.append("Device: ID = K * (VGS - VT)^2 (เมื่อ VGS > VT)")
        eqs.append("Cutoff: VGS <= VT => ID = 0")
        eqs.append("Saturation check: VDS >= VGS - VT")
    if case.bias == "fixed":
        eqs.append("Bias: VGS = VG - ID*RS")
    elif case.bias == "self":
        eqs.append("Bias: VG = 0, VGS = -ID*RS")
    elif case.bias == "voltage_divider":
        eqs.append("Bias: VG = VDD*R2/(R1+R2), VGS = VG - ID*RS")
    elif case.bias == "feedback":
        eqs.append("Bias (drain-feedback): VGS = VD = VDD - ID*RD")
    eqs.append("Circuit: VS = ID*RS, VD = VDD - ID*RD, VDS = VDD - ID*(RD+RS)")
    return eqs
