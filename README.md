# FET Bias & Q-Point Analyzer (Lab 06)

โปรเจกต์ต่อยอดจาก Lab 5 (`jfet-analyzer`) สำหรับรายวิชา **ENG29 2121 Computer Programming for Electrical Engineers**  
หัวข้อ **Lab 06: Engineering Requirements — FET Bias & Q-Point Analyzer**

โปรแกรมนี้วิเคราะห์ DC bias ของ N-channel FET 3 ตระกูล (**JFET, d-MOSFET, e-MOSFET**) ครอบคลุมกรณี **EE01–EE09** ตามใบงาน แล้วคำนวณจุดทำงาน `IDQ, VGSQ, VDSQ` พร้อมแรงดันโหนด `VG, VS, VD`, ตรวจเงื่อนไขโมเดล/Operating Region, และแสดงกราฟ:

- **Transfer Characteristic + Bias Line** (แกน `VGS-ID`) เพื่อดูจุดตัด Q
- **DC Drain Load Line** (แกน `VDS-ID`) พร้อมจุด Q

> ขอบเขต: N-channel DC bias analysis (ideal Shockley/square-law model) สำหรับการเรียนรู้เชิงวิศวกรรมอิเล็กทรอนิกส์ ไม่ใช่ AC small-signal analysis

## Scope (EE01–EE09)

| Case | Device | Bias | Required inputs |
|---|---|---|---|
| EE01 | JFET | Fixed Bias | VDD, RD, RS, VG(VGG), IDSS, VP |
| EE02 | JFET | Self-Bias | VDD, RD, RS, IDSS, VP |
| EE03 | JFET | Voltage-Divider Bias | VDD, RD, RS, R1, R2, IDSS, VP |
| EE04 | d-MOSFET | Fixed Bias | VDD, RD, RS, VG(VGG), IDSS, VP |
| EE05 | d-MOSFET | Self-Bias | VDD, RD, RS, IDSS, VP |
| EE06 | d-MOSFET | Voltage-Divider Bias | VDD, RD, RS, R1, R2, IDSS, VP |
| EE07 | e-MOSFET | Fixed Bias | VDD, RD, RS, VG(VGG), VT, K |
| EE08 | e-MOSFET | Voltage-Divider Bias | VDD, RD, RS, R1, R2, VT, K |
| EE09 | e-MOSFET | Drain-Feedback Bias | VDD, RD, RS, RG, VT, K |

## Engineering Model

### Device equations
- **JFET / d-MOSFET (Shockley):** `ID = IDSS * (1 - VGS/VP)^2` (เมื่ออยู่ในช่วงโมเดล)
  - ใช้ `VP = VGS(off) < 0` สำหรับ N-channel
  - JFET: ไม่ยอมรับ `VGS > 0` (นอกขอบเขตโมเดลที่ใช้)
  - d-MOSFET: อนุญาต `VGS` เป็นบวก/ศูนย์/ลบได้ตามแบบจำลอง depletion-mode
- **e-MOSFET (square-law):** `ID = K * (VGS - VT)^2` เมื่อ `VGS > VT`
  - `VGS <= VT` => **Cutoff** (`ID = 0`)

### Bias relations
- **Fixed Bias:** `VGS = VG - ID*RS` (source grounded เมื่อ `RS=0`)
- **Self-Bias:** `VG = 0`, `VGS = -ID*RS`
- **Voltage-Divider Bias:** `VG = VDD*R2/(R1+R2)`, `VGS = VG - ID*RS`
- **Drain-Feedback Bias (e-MOSFET, IG≈0):** `VG ≈ VD = VDD - ID*RD`, `VGS = VG - ID*RS`

### Circuit / region checks
- `VS = ID*RS`
- `VD = VDD - ID*RD`
- `VDS = VDD - ID*(RD+RS)`
- Saturation check: `VDS >= VGS - VP` (JFET/d-MOSFET), `VDS >= VGS - VT` (e-MOSFET)

ถ้าไม่ผ่านเงื่อนไขโมเดล/region หรือไม่มีรากที่เป็นไปได้ ระบบจะแสดง **warning/cutoff** และไม่ยืนยันว่าเป็น Q-point ที่ใช้งานได้

## Project Structure

```text
jfet-analyzer/
├── app.py                  # Flask UI (รับ input, แปลงหน่วย, เรียก src/, render)
├── src/
│   ├── devices.py          # โมเดลอุปกรณ์ JFET/d-MOSFET/e-MOSFET
│   ├── circuits.py         # นิยาม EE01–EE09, bias relations, node voltages
│   ├── solver.py           # solver จุดตัด device+bias + physical root + warnings
│   ├── fet_plot.py         # กราฟ Transfer/Bias และ DC Load Line
│   ├── jfet_model.py       # (Lab 5 legacy API, ยังใช้ใน tests เดิม)
│   ├── self_bias.py        # (Lab 5 legacy API)
│   └── plot_qpoint.py      # (Lab 5 legacy CLI plot)
├── templates/
│   └── index.html          # Web UI (เลือกเคส, ฟอร์ม, ผลลัพธ์, กราฟ, schematic)
├── static/
│   └── style.css
├── tests/
│   ├── test_web.py         # Web tests (Lab 06)
│   └── test_solver_cases.py# Solver reference cases EE01–EE09 + warnings
├── docs/
│   ├── validation_lab06.md # หลักฐานตรวจสอบ Lab 06
│   ├── validation.md       # หลักฐาน Lab 05 เดิม
│   ├── design.md           # design notes (Lab 05)
│   └── ideas.md
├── outputs/
│   └── lab06/              # กราฟตัวอย่าง EE01–EE09 + sensitivity/warning
└── requirements.txt
```

## Requirements

- Python 3.10+ (ทดสอบบน 3.14)
- `matplotlib`
- `Flask`

## Install (Windows PowerShell)

```powershell
cd jfet-analyzer
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

## Run Web App

```powershell
.\.venv\Scripts\python.exe app.py
```

เปิดเบราว์เซอร์ที่ `http://127.0.0.1:5000`

การใช้งาน:
1. เลือกเคส `EE01–EE09`
2. กรอกพารามิเตอร์ (หน่วยตามช่อง: V, kΩ, MΩ, mA, mA/V²)
3. กด **คำนวณ Q-point**
4. ดูผล `IDQ, VGSQ, VDSQ, VG, VS, VD`, สถานะ/คำเตือน, สมการที่ใช้, schematic และกราฟ 2 แบบ
5. เปลี่ยนค่าแล้วคำนวณใหม่เพื่อทำ sensitivity study (เช่น RS, VG, VT, VDD)

## Tests

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

ชุดทดสอบครอบคลุม:
- เคสอ้างอิง EE01–EE09 (solver)
- กรณี cutoff (`VGS <= VT`)
- กรณีไม่ผ่าน saturation (model warning)
- Web form: โหลดหน้า, คำนวณเคสตัวอย่าง, กราฟแสดงผล, input invalid, warning/cutoff

## Validation / Evidence

ดูรายละเอียดใน [`docs/validation_lab06.md`](docs/validation_lab06.md)

สรุปผลอ้างอิงที่ตรวจแล้ว:
- EE02 JFET self-bias: `IDQ=2.000 mA, VGSQ=-2.000 V, VDSQ=9.000 V` (PASS)
- EE03 JFET divider: `IDQ=4.127 mA, VGSQ=-1.127 V, VDSQ=6.746 V, VG=3.000 V` (PASS)
- EE04 d-MOSFET fixed (`VGS=+1V`): `IDQ=12.500 mA, VDSQ=8.750 V` (PASS)
- EE07 e-MOSFET fixed: `IDQ=4.000 mA, VGSQ=4.000 V, VDSQ=7.000 V` (PASS); `VG=1V < VT` => CUTOFF
- EE08 e-MOSFET divider: `IDQ=2.000 mA, VGSQ=4.000 V, VDSQ=10.000 V` (PASS)
- EE09 e-MOSFET drain feedback: `IDQ=4.000 mA, VGSQ=4.000 V, VDSQ=4.000 V` (PASS, physical root)

ไฟล์กราฟตัวอย่างอยู่ใน `outputs/lab06/`

## Notes (defaults for EE01/EE05)

ใบงานกำหนดให้เลือกค่าที่เหมาะสมสำหรับ EE01/EE05 ได้ โดยต้องอธิบายได้:
- **EE01 (JFET fixed):** `VDD=16V, RD=2kΩ, RS=0, VG=-2V, IDSS=8mA, VP=-4V` -> ได้ Q ใน saturation ชัดเจน
- **EE05 (d-MOSFET self):** `VDD=18V, RD=1.5kΩ, RS=0.8kΩ, IDSS=10mA, VP=-4V` -> ได้ Q ใน saturation ชัดเจน

สามารถเปลี่ยนค่าใน UI เพื่อทดสอบกรณีอื่นได้

## Submission Checklist (Lab 06)

- [x] เลือก/คำนวณเคส EE01–EE09 ได้
- [x] แสดง `IDQ, VGSQ, VDSQ, VG, VS, VD` และสถานะ
- [x] กราฟ Transfer+Bia s line และ DC Load Line พร้อม Q
- [x] มี warning/cutoff และกรณี sensitivity
- [x] มีชุดทดสอบและเอกสาร validation
- [ ] แนบลิงก์ GitHub repo + หลักฐานหน้าจอการใช้งานจริงตอนส่งงาน
