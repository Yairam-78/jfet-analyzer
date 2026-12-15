# jfet-analyzer

โปรแกรม Python สำหรับวิเคราะห์ **N-channel JFET** ตามแบบจำลอง Shockley (Lab 05 · ENG29 2121)
คำนวณ **Transfer Characteristic** `ID(VGS)` และหา **Q-point ของ DC Self-Bias**
พร้อมตรวจว่า JFET อยู่ในบริเวณอิ่มตัวจริงหรือไม่ ก่อนนำผลไปใช้

![Transfer characteristic](outputs/transfer_curve.png)

## Scope

- N-channel JFET หนึ่งตัว, แบบจำลอง Shockley, วิเคราะห์เฉพาะ DC
- รับค่าจาก CLI แบบระบุหน่วยชัดเจน (mA, kΩ, V) — ภายในโปรแกรมคำนวณเป็น SI ทั้งหมด
- ไม่รวม: AC analysis, MOSFET/P-JFET, GUI, การ fit ค่าจาก datasheet

## Requirements

- Python 3.10 ขึ้นไป (พัฒนาบน 3.14.2)
- matplotlib

> บนเครื่องที่พัฒนา **ไม่มีคำสั่ง `python` ใน PATH** ให้ใช้ `py` หรือเรียก `.venv\Scripts\python.exe` ตรง ๆ ตามตัวอย่างด้านล่าง

## Install

```powershell
cd jfet-analyzer
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

## Run

### 1. Transfer Curve ทั้งเส้น (สร้างกราฟ)

```powershell
.\.venv\Scripts\python.exe src\jfet_model.py --idss 8 --vp -4 --points 41
```

### 2. Transfer ที่ VGS ค่าเดียว

```powershell
.\.venv\Scripts\python.exe src\jfet_model.py --idss 8 --vp -4 --vgs -2
```

```
   VGS (V)    ID (mA)  status
    -2.000      2.000  Active
```

### 3. Self-Bias Q-point

```powershell
.\.venv\Scripts\python.exe src\self_bias.py --vdd 15 --rd 2 --rs 1 --idss 8 --vp -4
```

```
Self-bias Q-point (N-channel JFET, Shockley model)
VDD = 15.000 V   RD = 2.000 kOhm   RS = 1.000 kOhm
IDSS = 8.000 mA   VP = -4.000 V
root search: bisection on ID in [0.000, 4.000] mA

IDQ  = 2.000 mA
VGSQ = -2.000 V
VDSQ = 9.000 V

Region check : PASS  (VDSQ 9.000 V >= VGSQ - VP 2.000 V)
Status       : Saturation
```

### 4. กราฟที่แสดง Q-point บนเส้น Transfer

```powershell
.\.venv\Scripts\python.exe src\plot_qpoint.py --vdd 15 --rd 2 --rs 1 --idss 8 --vp -4
```

```
IDQ  = 2.000 mA
VGSQ = -2.000 V
VDSQ = 9.000 V
Status       : Saturation
plot written : outputs\transfer_curve_qpoint.png
```

กราฟนี้วาดเส้น Self-Bias (`ID = −VGS/RS`) ทับบนเส้น Shockley และทำจุด Q ไว้ที่จุดตัด เพื่อให้เห็นด้วยตาว่า Q-point ที่รายงานมาจากไหน

![Q-point on the transfer characteristic](outputs/transfer_curve_qpoint.png)

### 5. กรณีที่แบบจำลองใช้ไม่ได้ (ต้องขึ้น Warning)
```powershell
.\.venv\Scripts\python.exe src\self_bias.py --vdd 6 --rd 2 --rs 1 --idss 8 --vp -4
```

```
IDQ  = 2.000 mA
VGSQ = -2.000 V
VDSQ = 0.000 V

Region check : FAIL  (VDSQ 0.000 V < VGSQ - VP 2.000 V)
Status       : WARNING: Ohmic Region
WARNING: Ohmic Region -- these values come from the Shockley saturation model, ...
```

## Web UI

```powershell
.\.venv\Scripts\python.exe app.py
```

เปิด http://127.0.0.1:5000 — กรอก IDSS / VP / VDD / RD / RS แล้วกด **คำนวณ** จะได้ Q-point, เกณฑ์ตรวจบริเวณทำงาน, คำเตือน และกราฟที่มีจุด Q

ช่อง **"ตรวจ VGS เดี่ยว"** (ไม่บังคับ) ใช้ตรวจ Transfer ทีละจุดบนเว็บ — ใส่ `-2` จะได้ `2.000 mA`, ใส่ `1` จะขึ้นข้อความว่าอยู่นอกขอบเขตแบบจำลอง (เทียบเท่าเคส J1–J3 และ J6b ทาง CLI)

หน้าเว็บเรียกฟังก์ชันเดียวกับ CLI ทั้งหมด (`src/jfet_model.py`, `src/self_bias.py`) — ไม่มีสมการอยู่ใน `app.py` หรือ template

## Tests

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

ชุดทดสอบมี 8 การทดสอบ HTTP ครอบคลุมฟอร์มโหลดได้, Q-point ปกติ, VDD ต่ำขึ้น warning, VP ติดบวกถูกปฏิเสธ, ช่องว่าง, ข้อความไม่ใช่ตัวเลข, ตรวจ VGS เดี่ยว และ VGS ติดบวก

## Units

| ค่า | หน่วยที่กรอก | หน่วยภายใน (SI) |
|---|---|---|
| `--idss` | mA | A |
| `--vp`, `--vgs`, `--vdd` | V | V |
| `--rd`, `--rs` | kΩ | Ω |

ค่าที่แสดงบนหน้าจอเป็น **mA และ V** เสมอ — การแปลงหน่วยเกิดที่ขอบโปรแกรมเท่านั้น เพื่อไม่ให้เกิดการคูณ mA กับ Ω ปนกัน

## Model limits

- `VP` ต้องติดลบ (N-channel) — ค่าอื่นถูกปฏิเสธพร้อมข้อความ
- `VGS ≤ VP` → Cutoff (`ID = 0`), `VGS > 0` → นอกขอบเขตแบบจำลอง
- ผล Q-point จะถูกทำเครื่องหมาย `WARNING: Ohmic Region` ถ้า `VDS < VGS − VP` — ตัวเลขยังแสดงให้เห็นสาเหตุ แต่ไม่ใช่ Q-point ที่ใช้ได้

## How the Q-point is solved

โปรแกรมไม่ได้แก้สมการกำลังสองแล้วเลือกรากทีหลัง แต่ค้นหากระแสในช่วงที่ฟิสิกส์ยอมรับโดยตรง:

```
ID ∈ [0, |VP|/RS]        (เทียบเท่า VGS ∈ [VP, 0])
ID = 0        → VGS = 0   → ID_Shockley = IDSS   (ค่าคงเหลือ > 0)
ID = |VP|/RS  → VGS = VP  → ID_Shockley = 0      (ค่าคงเหลือ < 0)
→ ฟังก์ชันลดลงตลอดช่วง จึงมีรากเดียวและเป็นรากที่ใช้ได้เสมอ
```

## Project structure

```
jfet-analyzer/
├── app.py                 # Flask: อ่านฟอร์ม → เรียกโมดูล → render
├── src/
│   ├── jfet_model.py      # Transfer curve + plot
│   ├── self_bias.py       # Q-point solver + region check
│   └── plot_qpoint.py     # รวมสองส่วน: กราฟ curve + load line + Q
├── templates/
│   └── index.html         # แสดงผลเท่านั้น ไม่คำนวณ
├── static/
│   └── style.css
├── tests/
│   └── test_web.py        # HTTP-level checks (unittest)
├── docs/
│   ├── ideas.md           # ไอเดียก่อนใช้ AI + AI review
│   ├── design.md          # Requirements, I/O contract, architecture
│   └── validation.md      # เคส: Expected vs Observed
├── outputs/
│   ├── transfer_curve.png
│   ├── transfer_curve_qpoint.png
│   └── transfer_curve_idss10.png
├── AGENTS.md              # กติกาการแก้โค้ดในโปรเจกต์นี้
└── requirements.txt
```

## Verification

ผลตรวจทั้งหมดอยู่ใน [`docs/validation.md`](docs/validation.md) — รันซ้ำได้ด้วยคำสั่งในหัวข้อ 1 ของไฟล์นั้น
สรุป: 13 เคส PASS (J1–J6, AC-08 … AC-13) โดย Expected คำนวณด้วยมือก่อนรันโปรแกรม
