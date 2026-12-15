"""Flask front end for the JFET analyzer.

Responsibility split:
- this module reads the form, converts display units (mA, kOhm) to SI, calls the
  model functions, and renders. No engineering equation lives here.
- ``src/`` holds every calculation.
- ``templates/`` renders only; it never computes a value.

Invalid input returns HTTP 200 with a Thai message on the same page, matching the
rule that a form mistake is not a server error.
"""

from __future__ import annotations

import base64
import sys
from pathlib import Path

from flask import Flask, render_template, request

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from jfet_model import drain_current, render_transfer_png, sweep_transfer  # noqa: E402
from self_bias import solve_qpoint  # noqa: E402

app = Flask(__name__)

DEFAULTS: dict[str, str] = {
    "idss_ma": "8.0",
    "vp_v": "-4.0",
    "vdd_v": "15.0",
    "rd_kohm": "2.0",
    "rs_kohm": "1.0",
    "vgs_check": "",
}

MAIN_FIELDS: tuple[str, ...] = ("idss_ma", "vp_v", "vdd_v", "rd_kohm", "rs_kohm")

FIELD_LABELS: dict[str, str] = {
    "idss_ma": "IDSS (mA)",
    "vp_v": "VP (V)",
    "vdd_v": "VDD (V)",
    "rd_kohm": "RD (kΩ)",
    "rs_kohm": "RS (kΩ)",
}

# Model functions raise English messages; the page is Thai, so translate the
# known ones and fall back to the original text for anything unexpected.
ERROR_TH: dict[str, str] = {
    "idss must be greater than 0 mA": "IDSS ต้องมากกว่า 0 mA",
    "vp must be negative for an N-channel JFET": (
        "VP ของ N-channel JFET ต้องติดลบ (เช่น -4) ไม่ใช่ค่าบวกหรือศูนย์"
    ),
    "vdd must be greater than 0 V": "VDD ต้องมากกว่า 0 V",
    "rd must be greater than 0 ohm": "RD ต้องมากกว่า 0 kΩ",
    "rs must be greater than 0 ohm": "RS ต้องมากกว่า 0 kΩ",
}

TABLE_STRIDE = 5  # Show every 5th sample so the table stays readable.


def _parse_number(field: str, raw: str, errors: list[str]) -> float | None:
    label = FIELD_LABELS[field]
    text = raw.strip()
    if not text:
        errors.append(f"กรุณากรอก {label}")
        return None
    try:
        return float(text)
    except ValueError:
        errors.append(f"{label} ต้องเป็นตัวเลข เช่น 8 หรือ -4")
        return None


def _format_rows(rows: list[dict[str, float | str]]) -> list[dict[str, str]]:
    return [
        {
            "vgs": f"{row['vgs_v']:.2f}",
            "id_ma": f"{row['id_a'] * 1000.0:.3f}",
            "status": "Cutoff" if row["status"] == "Cutoff" else "Active",
        }
        for index, row in enumerate(rows)
        if index % TABLE_STRIDE == 0
    ]


def _check_vgs(values: dict[str, float], vgs_v: float) -> tuple[dict[str, str] | None, str]:
    """Evaluate one VGS with the transfer model; return (result, thai_error)."""
    try:
        id_a = drain_current(values["idss_ma"] / 1000.0, values["vp_v"], vgs_v)
    except ValueError:
        return None, (
            "VGS อยู่นอกขอบเขตแบบจำลอง: ต้องอยู่ในช่วง VP ≤ VGS ≤ 0 "
            "(ค่า VGS ที่ติดบวกใช้สมการ Shockley ของ Lab นี้ไม่ได้)"
        )
    return {
        "vgs": f"{vgs_v:.2f}",
        "id_ma": f"{id_a * 1000.0:.3f}",
        "status": "Cutoff" if vgs_v <= values["vp_v"] else "Active",
    }, ""


def _build_result(values: dict[str, float]) -> dict[str, object]:
    idss_a = values["idss_ma"] / 1000.0
    vp_v = values["vp_v"]
    rd_ohm = values["rd_kohm"] * 1000.0
    rs_ohm = values["rs_kohm"] * 1000.0

    rows = sweep_transfer(idss_a, vp_v, 41)
    qpoint = solve_qpoint(
        vdd_v=values["vdd_v"],
        rd_ohm=rd_ohm,
        rs_ohm=rs_ohm,
        idss_a=idss_a,
        vp_v=vp_v,
    )

    warnings_th: list[str] = []
    if not qpoint["is_saturation"]:
        warnings_th.append(
            "วงจรนี้ไม่อยู่ในบริเวณอิ่มตัว: VDS ที่ได้น้อยกว่า VGS − VP "
            "ค่าที่แสดงจึงมาจากสมมติฐาน Shockley และใช้เป็น Q-point จริงไม่ได้"
        )
    if qpoint["vdsq_v"] < 0:
        warnings_th.append(
            "VDS ติดลบ แปลว่าวงจรจ่ายกระแสตามที่แบบจำลองบอกไม่ได้ "
            "กระแสจริงจะถูกจำกัดด้วย RD + RS"
        )

    png = render_transfer_png(rows, idss_a, vp_v, qpoint=qpoint, rs_ohm=rs_ohm)

    return {
        "idq_ma": f"{qpoint['idq_a'] * 1000.0:.3f}",
        "vgsq_v": f"{qpoint['vgsq_v']:.3f}",
        "vdsq_v": f"{qpoint['vdsq_v']:.3f}",
        "vds_min_v": f"{qpoint['vds_min_v']:.3f}",
        "is_saturation": qpoint["is_saturation"],
        "status_th": "อิ่มตัว (Saturation)" if qpoint["is_saturation"] else "ไม่อิ่มตัว (Ohmic Region)",
        "warnings": warnings_th,
        "rows": _format_rows(rows),
        "image": base64.b64encode(png).decode("ascii"),
        "points": len(rows),
    }


@app.route("/", methods=["GET", "POST"])
def index() -> str:
    form = dict(DEFAULTS)
    errors: list[str] = []
    result: dict[str, object] | None = None
    vgs_result: dict[str, str] | None = None
    vgs_error = ""

    if request.method == "POST":
        form = {field: request.form.get(field, "") for field in DEFAULTS}
        values: dict[str, float] = {}
        for field in MAIN_FIELDS:
            parsed = _parse_number(field, form[field], errors)
            if parsed is not None:
                values[field] = parsed

        raw_vgs = form["vgs_check"].strip()
        vgs_value: float | None = None
        if raw_vgs:
            try:
                vgs_value = float(raw_vgs)
            except ValueError:
                vgs_error = "VGS ที่จะตรวจต้องเป็นตัวเลข เช่น -2 หรือ 0"

        if not errors:
            try:
                result = _build_result(values)
                if vgs_value is not None:
                    vgs_result, vgs_error = _check_vgs(values, vgs_value)
            except ValueError as error:
                errors.append(
                    ERROR_TH.get(str(error), f"คำนวณไม่ได้: {error}")
                )
            except RuntimeError as error:
                # Solver invariants should never fire for a valid input; show it
                # instead of pretending a result exists.
                errors.append(f"เกิดข้อผิดพลาดภายในโปรแกรม: {error}")

    return render_template(
        "index.html",
        form=form,
        errors=errors,
        result=result,
        vgs_result=vgs_result,
        vgs_error=vgs_error,
    )


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
