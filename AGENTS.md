# AGENTS.md — กติกาสำหรับ AI Agent ในโปรเจกต์นี้

โปรเจกต์นี้เป็นงานเดี่ยว Lab 05 (ENG29 2121): N-channel JFET Transfer Characteristic + DC Self-Bias
กติกาต่อไปนี้มีผลกับทุกการแก้ไขโค้ดใน repository นี้

## สถาปัตยกรรม

- `src/jfet_model.py` — Transfer Characteristic ตามสมการ Shockley เท่านั้น (pure Python + matplotlib สำหรับวาดกราฟ)
- `src/self_bias.py` — หา Q-point ของ Self-Bias และตรวจ operating region
- ทั้งสองโมดูลรับ/คืนค่าใน **หน่วย SI (V, A, Ω)** ภายใน ถ้าจะแสดงเป็น mA/kΩ ให้แปลงที่ชั้นแสดงผลเท่านั้น
- ห้ามใส่สมการฟิสิกส์ในชั้นแสดงผล และห้ามฮาร์ดโค้ดตัวเลขผลลัพธ์
- ขอบเขต: DC, N-channel JFET หนึ่งตัว, แบบจำลอง Shockley — ห้ามเพิ่ม AC analysis, MOSFET, SPICE, เว็บแอป เว้นแต่เจ้าของโปรเจกต์สั่งชัดเจน

## กติกาทางวิศวกรรมที่ต้องบังคับในโค้ด

- `vp < 0` สำหรับ N-channel; `vp >= 0` ต้องถูกปฏิเสธพร้อมข้อความ ไม่ใช่ปล่อยให้คำนวณต่อ
- `vgs <= vp` → Cutoff (`id = 0`); `vgs > 0` → แจ้งว่านอกขอบเขตแบบจำลอง
- Self-Bias: แก้ `id = idss(1 - vgs/vp)^2` ร่วมกับ `vgs = -id*rs` แล้วเลือกเฉพาะรากที่ `vp <= vgs <= 0`
- ต้องตรวจ `vds >= vgs - vp` ก่อนอ้างว่าอยู่ใน Saturation; ถ้าไม่ผ่านให้คืน Warning ไม่ใช่ผลสำเร็จ

## รูปแบบผลลัพธ์

- ผลลัพธ์เป็น structured output (dict) พร้อมหน่วยและ status ไม่ใช่ string ที่ต้องมา parse
- ข้อความ error/warning ที่ผู้ใช้เห็นให้เป็นภาษาอังกฤษใน CLI (console บนเครื่องนี้เป็น cp874) แต่ comment ในโค้ดอธิบาย "ทำไม"

## การตรวจสอบ

- ทุกครั้งที่แก้สมการ ต้องรันเคสอ้างอิงและบันทึกผลลง `docs/validation.md` (Input → Expected → Observed → PASS/FAIL)
- ห้ามรายงานว่า "น่าจะผ่าน" — ต้องแสดงผลรันจริง
- ใบงานนี้ไม่บังคับ unit test framework; ถ้าเพิ่ม ให้ใช้ `unittest` จาก stdlib เท่านั้น

## Git

- ห้าม commit `.venv/`, `__pycache__/`, `.env` หรือ credential
- commit message ใช้รูปแบบ `feat:`, `fix:`, `docs:`, `test:`, `refactor:`
