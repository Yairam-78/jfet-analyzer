# design.md — JFET-analyzer (Lab 05)

> ที่มา: `docs/ideas.md` (Before AI + AI Review) และการตัดสินใจ 4 ข้อใน Step 3
> การตัดสินใจที่ AI เติมให้และยังไม่ได้มาจาก `ideas.md` จะทำเครื่องหมาย `⚠️` ไว้ให้ตรวจ

---

## 1. Problem Statement

นักศึกษาต้องหาจุดทำงาน Q ของวงจร N-channel JFET self-bias ด้วยมือ โดยเดาค่า ID แล้วแทนกลับในสมการ Shockley สลับกับ `VGS = −ID·RS` หลายรอบ จนไม่มั่นใจว่าค่าที่หยุดคือคำตอบจริงหรือแค่ค่าใกล้เคียง และไม่มีเครื่องมือบอกว่าค่าที่ได้ยังอยู่ในเงื่อนไขที่แบบจำลองใช้ได้หรือไม่
โปรแกรมนี้แก้สมการให้ในครั้งเดียว รายงาน `IDQ`, `VGSQ`, `VDSQ` พร้อมเกณฑ์ตรวจสอบ และเตือนเมื่อวงจรไม่อยู่ในบริเวณอิ่มตัว เพื่อให้ตรวจคำตอบก่อนต่อวงจรจริงได้เร็วขึ้น

## 2. Functional Requirements

| ID | ข้อกำหนด | Input | Output |
|---|---|---|---|
| FR-01 | รับพารามิเตอร์ JFET และสร้างชุดข้อมูล Transfer Curve ตั้งแต่ `VGS = VP` ถึง `0 V` จำนวน N จุด | `idss`, `vp`, `points` | list ของ `(vgs_v, id_a)` |
| FR-02 | คำนวณกระแส `ID` ที่ `VGS` หนึ่งค่าตามสมการ Shockley และจัดการขอบเขต: `VGS ≤ VP` → `ID = 0` (Cutoff), `VGS > 0` → ปฏิเสธ | `idss`, `vp`, `vgs` | `id_a` หรือ error |
| FR-03 | ตรวจสอบค่าอินพุตก่อนคำนวณทุกครั้ง และแจ้งว่าช่องไหนผิด | พารามิเตอร์ทั้งหมด | error message ระบุชื่อช่อง + เหตุผล |
| FR-04 | หา Q-point ของ self-bias จาก `VGS = −ID·RS` ร่วมกับ Shockley โดยเลือกรากในช่วง `VP ≤ VGS ≤ 0` | `vdd`, `rd`, `rs`, `idss`, `vp` | `IDQ`, `VGSQ`, `VDSQ` |
| FR-05 | ตรวจ operating region ด้วยเงื่อนไข `VDS ≥ VGS − VP` และคืนสถานะ | ผลจาก FR-04 | `Saturation` หรือ `Warning: Ohmic Region` + เกณฑ์เทียบ |
| FR-06 | แสดงผล Q-point เป็นข้อความที่มีหน่วยครบ และแสดงเกณฑ์ `VDSQ ≥ VGSQ − VP` คู่กันเสมอทั้งกรณีผ่านและไม่ผ่าน | ผลจาก FR-04, FR-05 | ข้อความบน stdout |
| FR-07 | วาดกราฟ `ID (mA)` – `VGS (V)` พร้อมแกนและหน่วย และบันทึกเป็นไฟล์ PNG | ผลจาก FR-01 | `outputs/transfer_curve.png` |
| FR-08 | แสดง Q-point บนกราฟ Transfer พร้อมเส้น Self-Bias load line (`ID = −VGS/RS`) เพื่อให้เห็นจุดตัดของสองสมการ | ผลจาก FR-01, FR-04 | `outputs/transfer_curve_qpoint.png` |
| FR-09 | หน้าเว็บรับค่า 5 พารามิเตอร์ แล้วแสดง Q-point, เกณฑ์ตรวจ, คำเตือน และกราฟ โดยเรียกฟังก์ชันเดียวกับ CLI | ฟอร์ม HTML (mA, kΩ, V) | หน้า HTML + กราฟ PNG (data URI) |
| FR-10 | หน้าเว็บมีช่อง "ตรวจ VGS เดี่ยว" (ไม่บังคับ) เพื่อตรวจ Transfer ทีละจุดบนเว็บได้ รวมถึงกรณี `VGS > 0` ที่ต้องถูกปฏิเสธ โดย Q-point ยังแสดงตามปกติ | `vgs_check` (V) ถ้ากรอก | การ์ดผล ID/สถานะ หรือข้อความไทยว่าอยู่นอกขอบเขต |

## 3. Non-functional Requirements

| ID | ข้อกำหนด | ตรวจอย่างไร |
|---|---|---|
| NFR-01 | ทุกค่าที่แสดงต้องมีหน่วยกำกับ และหน่วยภายในโปรแกรมเป็น SI (V, A, Ω) ทั้งหมด การแปลงเป็น mA/kΩ เกิดที่ชั้นแสดงผลเท่านั้น | อ่าน output และตรวจว่าไม่มีตัวเลขลอย بدونหน่วย; ตรวจว่าไม่มีการคูณ mA กับ Ω ในโค้ด |
| NFR-02 | ค่าอินพุตผิดต้องไม่ถูกนำไปคำนวณต่อ ต้องแจ้งช่องที่ผิดและจบการทำงาน (exit code ≠ 0) | รันด้วย `--vp 4` แล้วต้องไม่พิมพ์ผลลัพธ์ตัวเลขใด ๆ ออกมา |
| NFR-03 | รันซ้ำได้ผลเดิม ทำงานได้โดยไม่ต้องต่อ network และใช้เฉพาะ Python standard library + matplotlib | รันคำสั่งเดิม 2 ครั้งเทียบผล; ตรวจ import |
| NFR-04 | ข้อความบน CLI เป็นภาษาอังกฤษ ASCII เพื่อไม่ให้เพี้ยนบน console codepage 874 | รันบน PowerShell แล้วอ่านได้ |
| NFR-05 | ฟอร์มเว็บที่กรอกผิดต้องตอบ HTTP 200 พร้อมข้อความไทยที่ระบุช่องผิด ไม่ใช้ 400/500 และไม่แสดงผลลัพธ์ค้างไว้ | POST ค่าผิดแล้วตรวจ status code และการมี/ไม่มีส่วนผลลัพธ์ |

## 4. Acceptance Criteria

| ID | เคส | Input | Expected Behavior |
|---|---|---|---|
| AC-01 | J1 — ขอบบนของ Transfer | `idss = 8 mA`, `vp = −4 V`, `vgs = 0 V` | `ID = 8.000 mA` (±0.001) |
| AC-02 | J2 — Cutoff | ค่าเดิม, `vgs = vp = −4 V` | `ID = 0.000 mA` และระบุสถานะ Cutoff |
| AC-03 | J3 — กลางช่วง | ค่าเดิม, `vgs = −2 V` | `ID = 2.000 mA` (±0.001) |
| AC-04 | J4 — Self-bias ปกติ | `vdd = 15 V`, `rd = 2 kΩ`, `rs = 1 kΩ`, `idss = 8 mA`, `vp = −4 V` | `IDQ = 2.000 mA`, `VGSQ = −2.000 V`, `VDSQ = 9.000 V`, สถานะ `Saturation` เพราะ `9 ≥ 2` |
| AC-05 | J5 — แบบจำลองไม่ครอบคลุม | เปลี่ยนเฉพาะ `vdd = 6 V` | ยังแสดง `IDQ = 2.000 mA`, `VDSQ = 0.000 V` **พร้อม** `WARNING: Ohmic Region` และบรรทัดเทียบ `0.000 V < 2.000 V` — ห้ามรายงานว่า Saturation |
| AC-06 | J6a — VP ผิดเครื่องหมาย | `vp = +4 V` | ข้อความ error ว่า `vp` ต้องติดลบ และไม่มีผลลัพธ์ตัวเลขใด ๆ |
| AC-07 | J6b — VGS นอกช่วง | `vgs = +1 V` | แจ้งว่าอยู่นอกขอบเขตแบบจำลอง ไม่ใช้สมการ Shockley ต่อ |
| AC-08 | หน่วยและกราฟ | `--idss 8 --vp -4 --points 41` | ได้ `outputs/transfer_curve.png` ที่แกน X = VGS (V), แกน Y = ID (mA), มี 41 จุด ตั้งแต่ −4 ถึง 0 V |
| AC-09 | รากที่ถูกต้อง | `rs = 10 kΩ` กับค่า J4 ที่เหลือ | `IDQ = 0.320 mA`, `VGSQ = −3.200 V` — ต้องไม่คืนราก `0.5 mA` ที่ให้ `VGS = −5 V` ซึ่งหลุดช่วง |
| AC-10 | กราฟ Q-point + load line | `--vdd 15 --rd 2 --rs 1 --idss 8 --vp -4` ผ่าน `src/plot_qpoint.py` | ได้ `outputs/transfer_curve_qpoint.png` ที่มีจุด Q อยู่ที่ `(−2.000 V, 2.000 mA)` และเส้น Self-Bias ตัดกับเส้น Shockley ที่จุดเดียวกัน |
| AC-11 | หน้าเว็บกรณีปกติ | POST `idss=8, vp=-4, vdd=15, rd=2, rs=1` | HTTP 200, แสดง `IDQ = 2.000 mA`, ป้าย `PASS`, และกราฟฝังในหน้า |
| AC-12 | หน้าเว็บกรณีอินพุตผิด | POST `vp=+4` | HTTP 200, ข้อความไทย "VP ... ต้องติดลบ", และไม่มีส่วนผลลัพธ์ Q-point |
| AC-13 | หน้าเว็บตรวจ VGS เดี่ยว | POST `vgs_check=-2` แล้ว `vgs_check=+1` | `-2 V` → `2.000 mA` (Active); `+1 V` → ข้อความไทยว่าอยู่นอกขอบเขต และ Q-point ยังแสดง (เพราะ VGS ที่ผิดไม่ทำให้ Q-point ของวงจรเสีย) |

> ⚠️ เติมโดย AI — โปรดตรวจ: AC-09 มาจากการวิเคราะห์ใน Step 2 (สมการ `50y² − 41y + 8 = 0`) ไม่ได้อยู่ในใบงาน ถ้าไม่ต้องการให้ตัดออกได้

## 5. Input / Output Contract

**หน่วย:** พารามิเตอร์ที่รับเข้าทาง CLI ใช้หน่วยอ่านง่าย (mA, kΩ, V) แล้วแปลงเป็น SI ทันทีที่ขอบของโปรแกรม — ภายใน `jfet_model.py` และ `self_bias.py` **ทุกค่าเป็น SI เท่านั้น**

### Input

| ชื่อ | CLI unit | SI unit | ช่วงที่ยอมรับ | ความหมาย |
|---|---|---|---|---|
| `idss` | mA | A | `> 0` | กระแสอิ่มตัวสูงสุด |
| `vp` | V | V | `< 0` | Pinch-off voltage (N-channel) |
| `vdd` | V | V | `> 0` | แรงดันแหล่งจ่าย |
| `rd` | kΩ | Ω | `> 0` | ตัวต้านทาน Drain |
| `rs` | kΩ | Ω | `> 0` | ตัวต้านทาน Source |
| `vgs` | V | V | `vp ≤ vgs ≤ 0` | แรงดัน Gate–Source |
| `points` | จำนวนเต็ม | — | `≥ 2` | จำนวนจุดของ Transfer Curve |

### Output

```python
# Transfer
{"vgs_v": float, "id_a": float, "status": "Active" | "Cutoff"}

# Q-point
{
  "idq_a": float, "vgsq_v": float, "vdsq_v": float,
  "vds_min_v": float,          # = vgsq_v - vp
  "is_saturation": bool,
  "status": "Saturation" | "Warning: Ohmic Region",
  "warnings": [str],
}
```

**กรณีที่โปรแกรมให้คำตอบอย่างน่าเชื่อถือไม่ได้:**
1. อินพุตผิดช่วง (FR-03) → ไม่คำนวณต่อ, exit code `2`
2. `VDS < VGS − VP` → **ยังแสดงตัวเลข** ตามการตัดสินใจใน `ideas.md` แต่ติดป้าย `Warning: Ohmic Region`, แสดงเกณฑ์เทียบ, และห้ามนำค่าไปใช้คำนวณต่อ
3. หารากไม่เจอทั้งที่ sign-change ผ่าน → ถือเป็นบั๊กของโค้ด (ไม่ใช่สถานะทางฟิสิกส์) ให้ error ภายในพร้อมค่า `f` ที่ขอบทั้งสอง

## 6. Architecture / Data Flow

```mermaid
flowchart LR
    W["Web form<br/>templates/index.html"] --> A2["app.py<br/>อ่านฟอร์ม + แปลงหน่วย → SI"]
    A2 --> B
    A["CLI (argparse)<br/>mA, kΩ, V"] --> B["Validate<br/>range + sign"]
    B -->|ผิด| E["Error message<br/>ระบุช่อง<br/>exit 2"]
    B -->|ผ่าน| C["แปลงหน่วย → SI"]
    C --> D1["jfet_model<br/>drain_current()<br/>sweep_transfer()"]
    C --> D2["self_bias<br/>solve_qpoint()"]
    D2 --> F["check_region<br/>VDS ≥ VGS − VP"]
    D1 --> G["Formatter<br/>SI → mA, V"]
    F --> G
    G --> H["stdout<br/>ตาราง + เกณฑ์เทียบ"]
    D1 --> I["Plot<br/>outputs/transfer_curve.png"]
    D1 --> K["plot_qpoint<br/>curve + load line + Q"]
    F --> K
    K --> L["outputs/transfer_curve_qpoint.png"]
    F -->|ไม่ผ่าน| J["WARNING<br/>Ohmic Region"]
    J --> H
```

### หน้าที่ของแต่ละโมดูล

| โมดูล | ฟังก์ชัน | รับ | คืน |
|---|---|---|---|
| `src/jfet_model.py` | `drain_current(idss, vp, vgs)` | SI ทั้งหมด | `id_a` หรือ raises `ValueError` |
| `src/jfet_model.py` | `sweep_transfer(idss, vp, points)` | SI | `list[dict]` ตาม Output contract |
| `src/jfet_model.py` | `plot_transfer(rows, path, qpoint=None, rs_ohm=None)` | ผลจาก `sweep_transfer` (+ Q-point ถ้ามี) | เขียนไฟล์ PNG |
| `src/self_bias.py` | `solve_qpoint(vdd, rd, rs, idss, vp)` | SI | dict ตาม Output contract |
| `src/self_bias.py` | `check_region(vdsq, vgsq, vp)` | SI | `(bool, vds_min_v)` |
| `src/plot_qpoint.py` | — (composition only) | พารามิเตอร์วงจร | เรียกทั้งสองโมดูลแล้ววาดกราฟ Q-point |
| `app.py` | `index()` | ฟอร์ม HTML | แปลงหน่วย → เรียกโมดูล → render (ไม่มีสมการ) |
| `templates/index.html` | — (display only) | ค่าที่ `app.py` เตรียมไว้ | HTML |

**เหตุผลการเลือกโครงสร้างนี้**

1. แยก Transfer ออกจาก Self-Bias เพราะตรวจสอบแยกกันได้ (AC-01–03 ตรวจ transfer, AC-04–05 ตรวจ self-bias) ทำให้รู้ว่าผิดที่ส่วนไหน
2. เก็บ SI ภายในทั้งหมด เพราะบั๊กที่พบบ่อยที่สุดในโจทย์นี้คือการคูณ mA กับ Ω แล้วได้ผลผิดพันเท่า — ถ้าแปลงหน่วยแค่ที่ขอบโปรแกรม จุดที่พลาดได้มีจุดเดียว
3. ใช้ bisection บนช่วง `ID ∈ [0, |VP|/RS]` ซึ่งพิสูจน์แล้วว่ามีรากเดียว (ดู `ideas.md` AI Review ข้อ 1) จึงไม่ต้องเดารากจากสมการกำลังสอง
4. ให้ `solve_qpoint` คืน dict พร้อม `warnings` แทนการ print เองในฟังก์ชัน เพื่อให้ทดสอบและนำไปวาดกราฟต่อได้

---

## 7. Out-of-Scope

- AC analysis, ความถี่, Bode plot — ใบงานกำหนดขอบเขต DC
- MOSFET, P-channel JFET — คนละแบบจำลอง
- GUI แบบ desktop / mobile app — เว็บครอบคลุมการใช้งานแล้ว
- การ fit ค่าจาก datasheet จริง — ใช้ค่าที่ผู้ใช้ป้อน
- ระบบ login / ฐานข้อมูล — ไม่เกี่ยวกับการพิสูจน์ว่าคำนวณถูก

---

## 8. การอนุมัติแบบ

> **Design reviewed and approved by me** — 2026-12-15
>
> เหตุผล: โครงสร้างแยก Transfer กับ Self-Bias ทำให้ตรวจผลกับสมการได้ทีละส่วน และการเก็บหน่วย SI ภายในโปรแกรมลดโอกาสผิดหน่วย ซึ่งเป็นความเสี่ยงที่ผมระบุไว้เองใน `ideas.md` (B5 ข้อ 2)
>
> ลงชื่อ: **Yairam-78** (เจ้าของโปรเจกต์)
>
> **อัปเดตแบบ 2026-12-15:** เพิ่ม FR-09 (หน้าเว็บ) และ NFR-05 ตามคำสั่งเจ้าของโปรเจกต์
> โดยชั้นเว็บเรียกฟังก์ชันเดิมใน `src/` ทั้งหมด ไม่มีสมการใหม่และไม่คำนวณตัวเลขใน template
> (หมายเหตุ: ใบงานไม่บังคับเว็บ — ส่วนนี้เป็นการเพิ่มขอบเขตโดยสมัครใจ)
