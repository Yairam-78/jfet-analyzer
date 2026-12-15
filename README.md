# jfet-analyzer

โปรแกรม Python สำหรับ N-channel JFET (Lab 05 · ENG29 2121)
คำนวณ **Transfer Characteristic** ตามสมการ Shockley และหา **Q-point ของ DC Self-Bias**
พร้อมตรวจว่าแบบจำลองยังใช้ได้หรือไม่ (Operating Region Check)

## Requirements

- Python 3.10 ขึ้นไป (พัฒนาบน 3.14.2)
- matplotlib (ติดตั้งผ่าน `requirements.txt`)

> บนเครื่องนี้ไม่มีคำสั่ง `python` ใน PATH ให้ใช้ `py` หรือเรียก `.venv\Scripts\python.exe` ตรง ๆ

## Install

```powershell
cd jfet-analyzer
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

## Run

```powershell
# Transfer curve (สร้างกราฟที่ outputs/transfer_curve.png)
.\.venv\Scripts\python.exe src\jfet_model.py --idss 8 --vp -4

# Self-bias Q-point
.\.venv\Scripts\python.exe src\self_bias.py --vdd 15 --rd 2 --rs 1 --idss 8 --vp -4
```

## Example Output

> เติมใน Step 5–6 ด้วยผลรันจริง (ห้ามคัดลอกค่าที่คาดไว้)

## Docs

- [`docs/ideas.md`](docs/ideas.md) — ไอเดียของนักศึกษา (ก่อนใช้ AI) + AI review
- [`docs/design.md`](docs/design.md) — Requirements, I/O Contract, Architecture
- [`docs/validation.md`](docs/validation.md) — ตารางตรวจผลกับสมการ
