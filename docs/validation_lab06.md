# Validation — Lab 06 FET Bias & Q-Point Analyzer

เอกสารนี้เป็นหลักฐานตรวจสอบเชิงวิศวกรรมสำหรับ Lab 06 (EE01–EE09)  
ระบบที่ทดสอบ: Flask Web UI + โมดูลคำนวณใน `src/` (`devices.py`, `circuits.py`, `solver.py`, `fet_plot.py`)

## 1. วิธีรันทดสอบ

จากโฟลเดอร์โปรเจกต์:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe app.py
```

เปิด `http://127.0.0.1:5000` แล้วเลือกเคส EE01–EE09 เพื่อคำนวณและดูกราฟ

## 2. ผลทดสอบอัตโนมัติ

คำสั่ง:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

ผลล่าสุด: **20 tests, OK** (solver reference cases + web behavior + warning/cutoff)

## 3. ครอบคลุม EE01–EE09 (Reference / Default Cases)

หน่วยอินพุต: V, kΩ, MΩ, mA, mA/V² (ภายในคำนวณเป็น SI)

| Case | Device / Bias | Input (หลัก) | IDQ (mA) | VGSQ (V) | VDSQ (V) | VG (V) | VS (V) | VD (V) | Status |
|---|---|---|---:|---:|---:|---:|---:|---:|---|
| EE01 | JFET Fixed | VDD=16, RD=2, RS=0, VG=-2, IDSS=8, VP=-4 | 2.0000 | -2.0000 | 12.0000 | -2.0000 | 0.0000 | 12.0000 | VALID_SATURATION |
| EE02 | JFET Self-Bias | VDD=15, RD=2, RS=1, IDSS=8, VP=-4 | 2.0000 | -2.0000 | 9.0000 | 0.0000 | 2.0000 | 11.0000 | VALID_SATURATION |
| EE03 | JFET Voltage Divider | VDD=15, RD=1, RS=1, R1=400, R2=100, IDSS=8, VP=-4 | 4.1270 | -1.1270 | 6.7460 | 3.0000 | 4.1270 | 10.8730 | VALID_SATURATION |
| EE04 | d-MOSFET Fixed | VDD=15, RD=0.5, RS=0, VG=+1, IDSS=8, VP=-4 | 12.5000 | 1.0000 | 8.7500 | 1.0000 | 0.0000 | 8.7500 | VALID_SATURATION |
| EE05 | d-MOSFET Self-Bias | VDD=18, RD=1.5, RS=0.8, IDSS=10, VP=-4 | 2.5000 | -2.0000 | 12.2500 | 0.0000 | 2.0000 | 14.2500 | VALID_SATURATION |
| EE06 | d-MOSFET Voltage Divider | VDD=15, RD=0.5, RS=0.2, R1=400, R2=100, IDSS=8, VP=-4 | 11.2660 | 0.7468 | 7.1138 | 3.0000 | 2.2532 | 9.3670 | VALID_SATURATION |
| EE07 | e-MOSFET Fixed | VDD=15, RD=2, RS=0, VG=4, VT=2, K=1 | 4.0000 | 4.0000 | 7.0000 | 4.0000 | 0.0000 | 7.0000 | VALID_SATURATION |
| EE08 | e-MOSFET Voltage Divider | VDD=15, RD=2, RS=0.5, R1=200, R2=100, VT=2, K=0.5 | 2.0000 | 4.0000 | 10.0000 | 5.0000 | 1.0000 | 11.0000 | VALID_SATURATION |
| EE09 | e-MOSFET Drain Feedback | VDD=12, RD=2, RS=0, RG=10M, VT=2, K=1 | 4.0000 | 4.0000 | 4.0000 | 4.0000 | 0.0000 | 4.0000 | VALID_SATURATION |

ไฟล์กราฟตัวอย่าง (สร้างจาก input จริงเดียวกัน):
- `outputs/lab06/EE01_transfer.png`, `outputs/lab06/EE01_loadline.png`
- ... ถึง ...
- `outputs/lab06/EE09_transfer.png`, `outputs/lab06/EE09_loadline.png`

## 4. ตัวอย่างตรวจสมการ (ละเอียด)

### 4.1 EE02 JFET Self-Bias (JFET/Shockley)
Input: `VDD=15V, RD=2kΩ, RS=1kΩ, IDSS=8mA, VP=-4V`

- Bias: `VGS = -ID*RS`
- Device: `ID = IDSS(1 - VGS/VP)^2 = 8mA*(1 - (-2)/(-4))^2 = 8mA*(0.5)^2 = 2mA`
- ได้ `VGSQ = -2V`, `IDQ = 2mA`
- `VS=ID*RS=2V`, `VD=VDD-ID*RD=11V`, `VDS=VDD-ID*(RD+RS)=9V`
- Region: `VDS (9V) >= VGS-VP (-2 - (-4)=2V)` => ผ่าน

ผลโปรแกรม: ตรงตามคำนวณ (`PASS/VALID_SATURATION`)

### 4.2 EE07 e-MOSFET Fixed Bias (square-law + VT)
Input: `VDD=15V, RD=2kΩ, RS=0, VG=4V, VT=2V, K=1 mA/V²`

- `VGS = VG = 4V > VT` => เปิด
- `ID = K(VGS-VT)^2 = 1*(4-2)^2 = 4mA`
- `VDS = VDD-ID*RD = 15 - 4mA*2kΩ = 7V`
- Region: `VDS (7V) >= VGS-VT (2V)` => ผ่าน

ผลโปรแกรม: ตรงตามคำนวณ

### 4.3 EE09 e-MOSFET Drain-Feedback Bias (feedback + physical root)
Input: `VDD=12V, RD=2kΩ, RS=0, RG=10MΩ, VT=2V, K=1 mA/V²`

- Feedback (IG≈0): `VGS ≈ VD = VDD - ID*RD = 12 - 2*ID(mA)`
- Device: `ID = K(VGS-VT)^2 = (10 - 2*ID)^2` (หน่วย mA)
- แก้สมการได้ราก `ID=4mA` และ `6.25mA`
- ราก `6.25mA` ให้ `VD = VGS = -0.5V` (ไม่เหมาะสมกับจุดทำงานที่ต้องการ/ขัดเงื่อนไขการใช้งาน)
- Physical root: `IDQ=4mA, VGSQ=VD=4V, VDSQ=4V`, ผ่าน `VDS >= VGS-VT` (`4>=2`)

ผลโปรแกรม: เลือกรากที่ถูกต้อง (`4mA, 4V, 4V`) และไม่เลือก root ที่ไม่เหมาะสม

## 5. Sensitivity Study (เปลี่ยนค่าแล้ว Q เปลี่ยน)

### EE02 เปลี่ยน RS (VDD=15, RD=2k, IDSS=8mA, VP=-4V)

| RS (kΩ) | IDQ (mA) | VGSQ (V) | VDSQ (V) | Status |
|---:|---:|---:|---:|---|
| 0.5 | 3.0557 | -1.5279 | 7.3607 | VALID_SATURATION |
| 1.0 | 2.0000 | -2.0000 | 9.0000 | VALID_SATURATION |
| 1.5 | 1.5086 | -2.2630 | 9.7197 | VALID_SATURATION |

สังเกต: เมื่อ `RS` เพิ่มขึ้น `VGS` ลบลงมากขึ้น (feedback/self-bias เข้มขึ้น) ทำให้ `IDQ` ลดลง และ `VDSQ` เพิ่มขึ้น (สอดคล้องกับสมการโหลด)

กราฟ: `outputs/lab06/EE02_rs_0_5_transfer.png`, `outputs/lab06/EE02_rs_1_0_transfer.png`, `outputs/lab06/EE02_rs_1_5_transfer.png`

## 6. Model Limit / Warning Cases

### 6.1 EE07 Cutoff (VGS ต่ำกว่า VT)
Input: `VDD=15, RD=2, RS=0, VG=1V, VT=2V, K=1mA/V²`

- `VGS=1V <= VT=2V` => Cutoff
- ผล: `IDQ=0mA, VGSQ=1V, VDSQ=15V`, status = `CUTOFF`

กราฟ: `outputs/lab06/EE07_cutoff_transfer.png`, `outputs/lab06/EE07_cutoff_loadline.png`

### 6.2 EE02 Model/Region Not Satisfied (VDD ต่ำเกิน)
Input: `VDD=6V, RD=2kΩ, RS=1kΩ, IDSS=8mA, VP=-4V`

- สมการให้ `IDQ=2mA, VGSQ=-2V, VDSQ=0V`
- แต่เงื่อนไข saturation ต้อง `VDS >= VGS-VP = 2V`
- `0V < 2V` => **NOT_SATURATION** (ระบบเตือน ไม่ยืนยันว่าเป็น Q-point ใช้งานได้)

กราฟ: `outputs/lab06/EE02_lowvdd_transfer.png`, `outputs/lab06/EE02_lowvdd_loadline.png`

## 7. หมายเหตุการออกแบบสำหรับการส่งงาน

- โปรแกรมแสดงค่า `VG, VS, VD` เพิ่มเติมเพื่อช่วยตรวจสมการโหนด
- กราฟทั้งสองสร้างจากผลคำนวณของ input ชุดเดียวกัน
- กรณี EE01/EE05 เป็นค่า default ที่เลือกให้ได้จุด Q ใน saturation ชัดเจน และสามารถแก้ค่าใน UI ได้
- การตรวจนี้เป็น DC ideal model ตามใบงาน; ต้องตีความร่วมกับข้อจำกัด operating region ทุกครั้ง
