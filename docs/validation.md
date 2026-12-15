# validation.md — ผลตรวจสอบกับสมการ

> ทุกค่าในคอลัมน์ **Expected** คำนวณด้วยมือ/เครื่องคิดเลขก่อนรันโปรแกรม
> คอลัมน์ **Observed** คัดลอกมาจาก output จริงของโปรแกรม (ไม่ได้คาดเดา)
> วันที่ตรวจ: 2026-12-15

## 1. คำสั่งที่ใช้รันซ้ำ

```powershell
# Transfer (ทีละจุด)
.\.venv\Scripts\python.exe src\jfet_model.py --idss 8 --vp -4 --vgs 0
.\.venv\Scripts\python.exe src\jfet_model.py --idss 8 --vp -4 --vgs -2
.\.venv\Scripts\python.exe src\jfet_model.py --idss 8 --vp -4 --vgs -4

# Transfer (ทั้งเส้น + กราฟ)
.\.venv\Scripts\python.exe src\jfet_model.py --idss 8 --vp -4 --points 41

# Self-bias Q-point
.\.venv\Scripts\python.exe src\self_bias.py --vdd 15 --rd 2 --rs 1 --idss 8 --vp -4
.\.venv\Scripts\python.exe src\self_bias.py --vdd 6  --rd 2 --rs 1 --idss 8 --vp -4
.\.venv\Scripts\python.exe src\self_bias.py --vdd 15 --rd 2 --rs 10 --idss 8 --vp -4

# เว็บแอป + ชุดทดสอบ HTTP
.\.venv\Scripts\python.exe app.py
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

## 2. ตารางผลตรวจ

| Case | อินพุต | Expected (คำนวณมือ) | Observed (ผลรันจริง) | ผล |
|---|---|---|---|---|
| **J1** ขอบบน | `IDSS = 8 mA`, `VP = −4 V`, `VGS = 0 V` | `ID = IDSS = 8.000 mA` | `0.000 V → 8.000 mA` (Active) | **PASS** |
| **J2** Cutoff | ค่าเดิม, `VGS = VP = −4 V` | `ID = 0.000 mA` | `-4.000 V → 0.000 mA` (Cutoff) | **PASS** |
| **J3** กลางช่วง | ค่าเดิม, `VGS = −2 V` | `ID = 8(1 − 0.5)² = 2.000 mA` | `-2.000 V → 2.000 mA` (Active) | **PASS** |
| **J4** Self-bias ปกติ | `VDD 15 V`, `RD 2 kΩ`, `RS 1 kΩ`, `IDSS 8 mA`, `VP −4 V` | `IDQ = 2.000 mA`, `VGSQ = −2.000 V`, `VDSQ = 9.000 V`, Saturation | `IDQ 2.000 mA`, `VGSQ -2.000 V`, `VDSQ 9.000 V`, `PASS (9 ≥ 2)`, `Saturation` | **PASS** |
| **J5** VDD ลดเหลือ 6 V | เปลี่ยนเฉพาะ `VDD = 6 V` | `IDQ = 2.000 mA` (ไม่ขึ้นกับ VDD), `VDSQ = 6 − 6 = 0.000 V`, ต้องได้ Warning | `IDQ 2.000 mA`, `VDSQ 0.000 V`, `FAIL (0 < 2)`, `WARNING: Ohmic Region` | **PASS** |
| **J6a** VP ผิดเครื่องหมาย | `VP = +4 V` | ปฏิเสธอินพุต ไม่คำนวณต่อ | `Input error: vp must be negative for an N-channel JFET`, exit `2` | **PASS** |
| **J6b** VGS นอกช่วง | `VGS = +1 V` | ปฏิเสธ ไม่ใช้สมการต่อ | `Input error: vgs=1 V is outside the model: this lab covers vp <= vgs <= 0`, exit `2` | **PASS** |
| **AC-09** กับดักรากที่ผิด | `VDD 15 V`, `RD 2 kΩ`, `RS 10 kΩ`, `IDSS 8 mA`, `VP −4 V` | `IDQ = 0.320 mA`, `VGSQ = −3.200 V`, `VDSQ = 11.160 V` | `IDQ 0.320 mA`, `VGSQ -3.200 V`, `VDSQ 11.160 V`, `PASS` | **PASS** |
| **AC-08** กราฟ | `--points 41` | 41 จุด, แกน `V_GS (V)` / `I_D (mA)` | `points sampled : 41 (from -4 V to 0 V)`, ไฟล์ `outputs/transfer_curve.png` | **PASS** |
| **AC-10** กราฟ Q-point | `src\plot_qpoint.py --vdd 15 --rd 2 --rs 1 --idss 8 --vp -4` | จุด Q ที่ `(−2.000 V, 2.000 mA)` และเส้น load line ตัดที่จุดเดียวกัน | `IDQ 2.000 mA`, `VGSQ -2.000 V`, ไฟล์ `outputs/transfer_curve_qpoint.png` ที่มีจุด Q ตรงตำแหน่งนั้น | **PASS** |
| **AC-11** เว็บ กรณีปกติ | POST ฟอร์ม `8 / -4 / 15 / 2 / 1` | HTTP 200 + `IDQ 2.000 mA` + ป้าย PASS + กราฟ | ตรวจด้วย `tests/test_web.py` และเปิดเบราว์เซอร์: PASS badge, Q-point 2.000/−2.000/9.000, กราฟมีจุด Q | **PASS** |
| **AC-12** เว็บ อินพุตผิด | POST ฟอร์ม `vp = +4` | HTTP 200 + ข้อความไทย "ต้องติดลบ" + ไม่มีผลลัพธ์ | HTTP 200, ข้อความ "VP ของ N-channel JFET ต้องติดลบ", ไม่มีส่วน Q-point | **PASS** |
| **AC-13** เว็บตรวจ VGS เดี่ยว | POST ฟอร์ม `8 / -4 / 15 / 2 / 1` + `vgs_check = -2` และ `vgs_check = +1` | `-2 V` → `2.000 mA` (Active); `+1 V` → ข้อความไทยว่าอยู่นอกขอบเขต + Q-point ยังแสดง | `-2`: การ์ด "ตรวจ Transfer ที่ VGS เดี่ยว" แสดง `2.000 mA`; `+1`: ขึ้น "VGS อยู่นอกขอบเขตแบบจำลอง..." และยังมีป้าย PASS ของ Q-point | **PASS** |

## 3. การแทนค่าด้วยมือ — Transfer (J3)

```
ID = IDSS (1 − VGS/VP)²
   = 8 mA × (1 − (−2 V)/(−4 V))²
   = 8 mA × (1 − 0.5)²
   = 8 mA × 0.25
   = 2.000 mA        → โปรแกรมรายงาน 2.000 mA   PASS
```

## 4. การแทนค่าด้วยมือ — Self-Bias (J4)

**ขั้นที่ 1 — ตั้งสมการสองเส้นให้เท่ากัน**
`VGS = −ID·RS` และ `RS = 1 kΩ` → `VGS[V] = −ID[mA]`
```
8 (1 − VGS/(−4))² = −VGS
ให้ x = −VGS/4   (0 ≤ x ≤ 1)
8 (1 − x)² = 4x
8 − 16x + 8x² = 4x
2x² − 5x + 2 = 0
x = (5 ± √(25 − 16)) / 4 = (5 ± 3) / 4  →  x = 0.5 หรือ x = 2
```

**ขั้นที่ 2 — เลือกรากทางฟิสิกส์**

| ราก | VGS | อยู่ใน `VP ≤ VGS ≤ 0`? | ผล |
|---|---|---|---|
| `x = 0.5` | `VGS = −2.000 V` | `−4 ≤ −2 ≤ 0` ✓ | **ใช้ได้ → ID = 2.000 mA** |
| `x = 2` | `VGS = −8.000 V` | `−8 < −4` ✗ | ทิ้ง (ไกลกว่า pinch-off ไปแล้ว) |

**ขั้นที่ 3 — หา VDS และตรวจบริเวณทำงาน**
```
VDS = VDD − ID (RD + RS) = 15 − 2 mA × 3 kΩ = 9.000 V
เงื่อนไขอิ่มตัว: VDS ≥ VGS − VP  →  9.000 ≥ (−2.000) − (−4.000) = 2.000 V  ✓
สรุป: Saturation, Q-point = (2.000 mA, −2.000 V, 9.000 V)  → ตรงกับโปรแกรม  PASS
```

## 5. เหตุผลที่โปรแกรมเลือกรากถูก (ไม่ต้องเดา)

โปรแกรมไม่ได้แก้ quadratic แล้วเลือกรากภายหลัง แต่ค้นหา `ID` ในหน้าต่างที่ฟิสิกส์ยอมรับคือ `ID ∈ [0, |VP|/RS]` ซึ่งเทียบเท่ากับ `VGS ∈ [VP, 0]` พอดี
ที่ `ID = 0` ค่าคงเหลือเป็น `+IDSS` และที่ `ID = |VP|/RS` ค่าคงเหลือติดลบ และฟังก์ชันลดลงตลอดช่วง → **มีรากเดียวและเป็นรากที่ใช้ได้เสมอ** (พิสูจน์เดียวกับใน `docs/ideas.md` หัวข้อ AI Review ข้อ 1)

## 6. กรณีที่แบบจำลองไม่ครอบคลุม (J5)

`VDD = 6 V` ให้ `VDSQ = 0.000 V` แต่เงื่อนไขอิ่มตัวต้องใช้ `VDS ≥ 2.000 V`
โปรแกรมจึงรายงาน `FAIL` + `WARNING: Ohmic Region` และระบุว่าเป็นค่าภายใต้สมมติฐาน Shockley ไม่ใช่ Q-point ที่ใช้ได้ — ตรงตาม AC-05 และตามที่ตกลงไว้ใน `docs/ideas.md`

## 7. หลักฐานประกอบ

- `outputs/transfer_curve.png` — กราฟ 41 จุด จาก `VGS = −4 V` ถึง `0 V`
- `outputs/transfer_curve_qpoint.png` — เส้น Shockley + เส้น Self-Bias + จุด Q ที่ `(−2 V, 2 mA)`
- `outputs/transfer_curve_idss10.png` — รันซ้ำด้วย `IDSS = 10 mA` เพื่อยืนยันว่ากราฟเปลี่ยนตามอินพุตจริง
- `tests/test_web.py` — 8 การทดสอบ HTTP (ฟอร์มโหลดได้, Q-point ถูก, VDD ต่ำขึ้น warning, VP บวกถูกปฏิเสธ, ช่องว่าง, ข้อความไม่ใช่ตัวเลข, ตรวจ VGS เดี่ยวถูกต้อง, VGS ติดบวกถูกปฏิเสธแต่ Q-point ยังแสดง)
