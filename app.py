"""Flask front end for Lab 06 FET Bias & Q-Point Analyzer.

Responsibility split:
- This module reads the form, converts display units to SI, calls model/solver,
  and renders. No engineering equation lives here.
- ``src/`` holds calculations.
- ``templates/`` renders only.
"""
from __future__ import annotations

import base64
import sys
from pathlib import Path
from typing import Any

from flask import Flask, render_template, request

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from circuits import CASE_DEFS, CASE_ORDER, DEFAULT_INPUTS, FIELD_META, required_fields  # noqa: E402
from devices import DEVICE_LABELS, DmosfetParams, EmosfetParams, JfetParams  # noqa: E402
from fet_plot import plot_load_line, plot_transfer_bias  # noqa: E402
from solver import solve_case  # noqa: E402

app = Flask(__name__)


def _build_device_params(device: str, values_si: dict[str, float]):
    if device == "jfet":
        return JfetParams(idss_a=values_si["idss_a"], vp_v=values_si["vp_v"])
    if device == "dmosfet":
        return DmosfetParams(idss_a=values_si["idss_a"], vp_v=values_si["vp_v"])
    if device == "emosfet":
        return EmosfetParams(vt_v=values_si["vt_v"], k_a_per_v2=values_si["k_a_per_v2"])
    raise ValueError("Unknown device")


def _to_si(field: str, value: float) -> float:
    if field in ("rd_kohm", "rs_kohm", "r1_kohm", "r2_kohm"):
        return value * 1000.0
    if field == "rg_mohm":
        return value * 1_000_000.0
    if field == "idss_ma":
        return value / 1000.0
    if field == "k_ma_per_v2":
        return value / 1000.0  # mA/V^2 -> A/V^2
    return value


def _default_form(case_id: str) -> dict[str, str]:
    form = {name: "" for name in FIELD_META}
    for k, v in DEFAULT_INPUTS[case_id].items():
        form[k] = str(v)
    return form


def _parse_case_inputs(case_id: str, form: dict[str, str]) -> tuple[dict[str, float], list[str]]:
    values_si: dict[str, float] = {}
    errors: list[str] = []
    for field in required_fields(case_id):
        raw = (form.get(field) or "").strip()
        label = FIELD_META[field]["label"]
        if raw == "":
            errors.append(f"กรุณากรอก {label}")
            continue
        try:
            num = float(raw)
        except ValueError:
            errors.append(f"{label} ต้องเป็นตัวเลข")
            continue
        values_si[field.replace("_kohm", "_ohm").replace("_mohm", "_ohm").replace("_ma", "_a").replace("_ma_per_v2", "_a_per_v2")] = _to_si(field, num)
        # Keep original SI keys expected by solver/circuits
        if field == "vdd_v":
            values_si["vdd_v"] = num
        elif field == "vg_v":
            values_si["vg_v"] = num
        elif field == "vp_v":
            values_si["vp_v"] = num
        elif field == "vt_v":
            values_si["vt_v"] = num
        elif field == "rd_kohm":
            values_si["rd_ohm"] = num * 1000.0
        elif field == "rs_kohm":
            values_si["rs_ohm"] = num * 1000.0
        elif field == "r1_kohm":
            values_si["r1_ohm"] = num * 1000.0
        elif field == "r2_kohm":
            values_si["r2_ohm"] = num * 1000.0
        elif field == "rg_mohm":
            values_si["rg_ohm"] = num * 1_000_000.0
        elif field == "idss_ma":
            values_si["idss_a"] = num / 1000.0
        elif field == "k_ma_per_v2":
            values_si["k_a_per_v2"] = num / 1000.0
    return values_si, errors


def _format_result(case_id: str, result: dict[str, Any], values_si: dict[str, float]) -> dict[str, Any]:
    case = CASE_DEFS[case_id]
    device = case.device
    params = _build_device_params(device, values_si)
    transfer_png = plot_transfer_bias(case_id, device, params, values_si, result)
    load_png = plot_load_line(case_id, device, params, values_si, result)

    status_map = {
        "VALID_SATURATION": ("PASS", "ใช้งานได้ในช่วง Saturation (ตามแบบจำลอง)"),
        "CUTOFF": ("CUTOFF", "Cutoff / ไม่ได้นำกระแส"),
        "NOT_SATURATION": ("WARN", "อยู่นอกช่วง Saturation ที่แบบจำลองรับรอง"),
        "WARNING": ("WARN", "มีคำเตือน ตรวจสอบเงื่อนไขการใช้งาน"),
    }
    badge, status_th = status_map.get(result["status"], ("INFO", result["status"]))

    return {
        **result,
        "badge": badge,
        "status_th": status_th,
        "idq_ma": f"{result['idq_a'] * 1000.0:.4f}",
        "vgsq_v": f"{result['vgsq_v']:.4f}",
        "vdsq_v": f"{result['vdsq_v']:.4f}",
        "vg_v": f"{result['vg_v']:.4f}",
        "vs_v": f"{result['vs_v']:.4f}",
        "vd_v": f"{result['vd_v']:.4f}",
        "vds_min_v": f"{result['vds_min_v']:.4f}",
        "transfer_plot": base64.b64encode(transfer_png).decode("ascii"),
        "load_plot": base64.b64encode(load_png).decode("ascii"),
        "device_label": DEVICE_LABELS[device],
        "bias_label": case.title,
        "case_title": case.title,
        "case_description": case.description,
    }


def schematic_svg(case_id: str) -> str:
    case = CASE_DEFS[case_id]
    d = case.device
    b = case.bias
    # common styles
    s = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 420 280" role="img" aria-label="schematic">'
        '<style>text{font-family:Tahoma,Arial,sans-serif;font-size:13px;fill:#17344b}'
        '.l{stroke:#17344b;stroke-width:1.8;fill:none}.b{stroke:#17344b;stroke-width:1.5;fill:none}</style>'
    )
    # transistor symbol (simplified)
    # JFET: arrow on gate pointing in (n-channel). MOSFET: separate gate with channel.
    def fet_symbol(x=240,y=140):
        out = []
        # drain/source vertical line
        out.append(f'<line class="l" x1="{x}" y1="{y-45}" x2="{x}" y2="{y+45}"/>')
        # channel
        out.append(f'<line class="l" x1="{x-18}" y1="{y-25}" x2="{x-18}" y2="{y+25}"/>')
        # terminals
        out.append(f'<line class="l" x1="{x-18}" y1="{y-20}" x2="{x}" y2="{y-20}"/>') # drain
        out.append(f'<line class="l" x1="{x-18}" y1="{y+20}" x2="{x}" y2="{y+20}"/>') # source
        out.append(f'<line class="l" x1="{x-55}" y1="{y}" x2="{x-18}" y2="{y}"/>') # gate lead
        if d == 'jfet':
            # arrow pointing inward on gate (n-channel)
            out.append(f'<polygon points="{x-28},{y} {x-38},{y-5} {x-38},{y+5}" fill="#17344b"/>')
            out.append(f'<text x="{x-70}" y="{y-8}">G</text>')
        else:
            # MOSFET gate separated
            out.append(f'<line class="l" x1="{x-24}" y1="{y-25}" x2="{x-24}" y2="{y+25}"/>')
            out.append(f'<line class="l" x1="{x-55}" y1="{y}" x2="{x-24}" y2="{y}"/>')
            out.append(f'<text x="{x-70}" y="{y-8}">G</text>')
            if d == 'emosfet':
                # enhancement: dashed/broken channel hint via gaps (simplified)
                out.append(f'<text x="{x+8}" y="{y+5}" font-size="10">e</text>')
            else:
                out.append(f'<text x="{x+8}" y="{y+5}" font-size="10">d</text>')
        out.append(f'<text x="{x+6}" y="{y-28}">D</text>')
        out.append(f'<text x="{x+6}" y="{y+35}">S</text>')
        return '\n'.join(out)

    def resistor(x1,y1,x2,y2,label):
        # simple zigzag-ish box
        if x1==x2: # vertical
            mid=(y1+y2)/2
            return (f'<line class="l" x1="{x1}" y1="{y1}" x2="{x1}" y2="{mid-18}"/>'
                    f'<rect class="b" x="{x1-8}" y="{mid-18}" width="16" height="36" rx="2"/>'
                    f'<line class="l" x1="{x1}" y1="{mid+18}" x2="{x1}" y2="{y2}"/>'
                    f'<text x="{x1+12}" y="{mid+4}">{label}</text>')
        else:
            mid=(x1+x2)/2
            return (f'<line class="l" x1="{x1}" y1="{y1}" x2="{mid-18}" y2="{y1}"/>'
                    f'<rect class="b" x="{mid-18}" y="{y1-8}" width="36" height="16" rx="2"/>'
                    f'<line class="l" x1="{mid+18}" y1="{y1}" x2="{x2}" y2="{y1}"/>'
                    f'<text x="{mid-8}" y="{y1-12}">{label}</text>')

    def gnd(x,y):
        return (f'<line class="l" x1="{x}" y1="{y}" x2="{x}" y2="{y+10}"/>'
                f'<line class="l" x1="{x-15}" y1="{y+10}" x2="{x+15}" y2="{y+10}"/>'
                f'<line class="l" x1="{x-9}" y1="{y+16}" x2="{x+9}" y2="{y+16}"/>'
                f'<line class="l" x1="{x-3}" y1="{y+22}" x2="{x+3}" y2="{y+22}"/>')

    x,y = 250,140
    parts=[s]
    parts.append(fet_symbol(x,y))
    # VDD top rail
    parts.append(f'<line class="l" x1="40" y1="30" x2="360" y2="30"/>')
    parts.append(f'<text x="185" y="20" font-weight="700">VDD</text>')
    # RD
    parts.append(resistor(x,30,x,y-45,'RD'))
    # drain node to VD label
    parts.append(f'<circle cx="{x}" cy="{y-55}" r="3" fill="#17344b"/>')
    # source down
    src_bottom = y+45
    if b in ('self','voltage_divider') or (b=='fixed' and case_id in ('EE01','EE04','EE07')):
        rs_needed = not (b=='fixed' and DEFAULT_INPUTS.get(case_id,{}).get('rs_kohm',0)==0 and True)
    # determine RS presence by case/bias/default
    has_rs = b in ('self', 'voltage_divider') or (DEFAULT_INPUTS.get(case_id, {}).get('rs_kohm', 0) not in (0, 0.0))
    if has_rs:
        parts.append(resistor(x,src_bottom,x,src_bottom+60,'RS'))
        parts.append(gnd(x,src_bottom+60))
        parts.append(f'<circle cx="{x}" cy="{src_bottom}" r="3" fill="#17344b"/>')
        parts.append(f'<text x="{x+10}" y="{src_bottom+10}">VS</text>')
    else:
        parts.append(f'<line class="l" x1="{x}" y1="{src_bottom}" x2="{x}" y2="{src_bottom+40}"/>')
        parts.append(gnd(x,src_bottom+40))
    # gate side
    gx = x-55
    gy = y
    if b == 'fixed':
        parts.append(f'<line class="l" x1="{gx}" y1="{gy}" x2="{gx-40}" y2="{gy}"/>')
        parts.append(f'<line class="l" x1="{gx-40}" y1="{gy}" x2="{gx-40}" y2="{gy+40}"/>')
        parts.append(f'<text x="{gx-75}" y="{gy+15}">VGG</text>')
        parts.append(f'<line class="l" x1="{gx-55}" y1="{gy+40}" x2="{gx-25}" y2="{gy+40}"/>')
        parts.append(f'<line class="l" x1="{gx-50}" y1="{gy+46}" x2="{gx-30}" y2="{gy+46}"/>')
        parts.append(f'<text x="{gx-15}" y="{gy-8}">VG</text>')
        parts.append(f'<circle cx="{gx}" cy="{gy}" r="3" fill="#17344b"/>')
    elif b == 'self':
        parts.append(f'<line class="l" x1="{gx}" y1="{gy}" x2="{gx-50}" y2="{gy}"/>')
        parts.append(resistor(gx-50,gy,gx-50,gy+70,'RG'))
        parts.append(gnd(gx-50,gy+70))
        parts.append(f'<text x="{gx-20}" y="{gy-8}">VG≈0</text>')
    elif b == 'voltage_divider':
        parts.append(f'<line class="l" x1="{gx}" y1="{gy}" x2="{gx-50}" y2="{gy}"/>')
        parts.append(f'<line class="l" x1="{gx-50}" y1="{gy-60}" x2="{gx-50}" y2="{gy+60}"/>')
        parts.append(resistor(gx-50,30,gx-50,gy-20,'R1'))
        parts.append(resistor(gx-50,gy+20,gx-50,gy+110,'R2'))
        parts.append(gnd(gx-50,gy+110))
        parts.append(f'<circle cx="{gx-50}" cy="{gy}" r="3" fill="#17344b"/>')
        parts.append(f'<text x="{gx-20}" y="{gy-8}">VG</text>')
    elif b == 'feedback':
        # gate connects up then to drain node through RG
        parts.append(f'<line class="l" x1="{gx}" y1="{gy}" x2="{gx-40}" y2="{gy}"/>')
        parts.append(f'<line class="l" x1="{gx-40}" y1="{gy}" x2="{gx-40}" y2="{y-75}"/>')
        parts.append(f'<line class="l" x1="{gx-40}" y1="{y-75}" x2="{x-80}" y2="{y-75}"/>')
        parts.append(resistor(x-80,y-75,x-10,y-75,'RG'))
        parts.append(f'<line class="l" x1="{x-10}" y1="{y-75}" x2="{x}" y2="{y-75}"/>')
        parts.append(f'<line class="l" x1="{x}" y1="{y-75}" x2="{x}" y2="{y-45}"/>')
        parts.append(f'<circle cx="{x}" cy="{y-75}" r="3" fill="#17344b"/>')
        parts.append(f'<text x="{gx-20}" y="{gy-8}">VG=VD</text>')

    # VD/VS labels
    parts.append(f'<text x="{x+10}" y="{y-60}">VD</text>')
    parts.append('</svg>')
    return '\n'.join(parts)


app.jinja_env.globals['schematic_svg'] = schematic_svg


@app.route("/", methods=["GET", "POST"])
def index() -> str:
    case_id = request.values.get("case_id", "EE02")
    if case_id not in CASE_DEFS:
        case_id = "EE02"
    form = _default_form(case_id)
    errors: list[str] = []
    result: dict[str, Any] | None = None

    if request.method == "POST":
        # preserve submitted values for this case
        for field in FIELD_META:
            if field in request.form:
                form[field] = request.form.get(field, "")
        values_si, errors = _parse_case_inputs(case_id, form)
        if not errors:
            try:
                raw = solve_case(case_id, values_si).as_dict()
                result = _format_result(case_id, raw, values_si)
            except ValueError as e:
                errors.append(str(e))
            except Exception as e:
                errors.append(f"เกิดข้อผิดพลาดภายใน: {e}")

    cases = []
    for cid in CASE_ORDER:
        c = CASE_DEFS[cid]
        cases.append({
            "id": cid,
            "device": c.device,
            "bias": c.bias,
            "title": c.title,
            "description": c.description,
            "required_fields": required_fields(cid),
        })

    return render_template(
        "index.html",
        cases=cases,
        case_defs={cid: {"device": CASE_DEFS[cid].device, "bias": CASE_DEFS[cid].bias, "required_fields": required_fields(cid), "title": CASE_DEFS[cid].title} for cid in CASE_ORDER},
        defaults=DEFAULT_INPUTS,
        field_meta=FIELD_META,
        selected_case=case_id,
        form=form,
        errors=errors,
        result=result,
    )


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
