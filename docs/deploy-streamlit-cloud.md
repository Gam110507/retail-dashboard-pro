# ขึ้นเว็บฟรีบน Streamlit Community Cloud

ใช้เวลาประมาณ 10 นาที ไม่มีค่าใช้จ่าย และได้ลิงก์ที่เปิดจากมือถือได้ทันที

## 1. เตรียมรีโพ

```bash
git init
git add .
git commit -m "แดชบอร์ดยอดขายร้านค้าปลีก"
git remote add origin https://github.com/<ชื่อผู้ใช้>/retail-dashboard-pro.git
git push -u origin main
```

> ไฟล์ยอดขายจริงของลูกค้าไม่ถูกอัปขึ้น git เพราะ `.gitignore` กันโฟลเดอร์ `data/raw/` ไว้แล้ว
> ถ้าต้องการให้เว็บมีข้อมูลตั้งต้นสำหรับโชว์ ให้ใช้ไฟล์จาก `scripts/generate_demo_data.py` แทนของจริง

## 2. สร้างแอป

1. เข้า https://share.streamlit.io แล้วล็อกอินด้วย GitHub
2. กด **New app** เลือกรีโพนี้ branch `main` และตั้ง Main file path เป็น `app.py`
3. กด **Deploy**

## 3. ใส่ค่าตั้งค่า (Secrets)

ในหน้าแอป กด **Settings → Secrets** แล้ววางตามตัวอย่างใน `.streamlit/secrets.toml.example`

```toml
SHOP_NAME = "ชื่อร้านของลูกค้า"
REFRESH_EVERY_HOURS = "6"
FORECAST_HORIZON_DAYS = "30"
# DATABASE_URL = "postgresql+psycopg2://user:password@host:5432/retail?sslmode=require"
```

## 4. เลือกที่เก็บข้อมูล

| แบบ | เหมาะกับ | ข้อควรรู้ |
|---|---|---|
| **SQLite** (ไม่ตั้ง `DATABASE_URL`) | ร้านเดียว ไฟล์อัปโหลดเอง ใช้โชว์ผลงาน | ข้อมูลหายเมื่อแอปถูก restart เพราะดิสก์ของ Streamlit Cloud เป็นชั่วคราว ให้รัน ETL ใหม่หรือเก็บไฟล์ดิบไว้ในรีโพ |
| **PostgreSQL ฟรี** (Neon / Supabase / Railway) | ใช้งานจริงระยะยาว หลายคนเปิด | ข้อมูลอยู่ถาวร ตั้ง `DATABASE_URL` อย่างเดียว ไม่ต้องแก้โค้ด |

สร้างฐานข้อมูลฟรีที่ [neon.tech](https://neon.tech) แล้วคัดลอก connection string มาใส่ใน Secrets
โดยเปลี่ยนหัวให้เป็น `postgresql+psycopg2://` และต่อท้ายด้วย `?sslmode=require`

## 5. ตั้งให้ข้อมูลอัปเดตเองทุกวัน

เลือกทางใดทางหนึ่ง

**ก. GitHub Actions** (เหมาะกับข้อมูลที่อยู่ในรีโพหรือ PostgreSQL)
ไฟล์ `.github/workflows/etl-refresh.yml` ตั้งไว้ให้รันทุกวัน 06:10 น. เวลาไทย
เพิ่ม secret ชื่อ `DATABASE_URL` ที่ **Settings → Secrets and variables → Actions** ของรีโพ

**ข. Task Scheduler บนเครื่องร้าน** (เหมาะกับไฟล์ POS ที่ส่งออกลงเครื่อง)

```
โปรแกรม: C:\Python312\python.exe
อาร์กิวเมนต์: scripts\run_etl.py --if-stale
เริ่มใน: C:\retail-dashboard-pro
```

**ค. cron บน Linux/Mac**

```cron
10 6 * * * cd /opt/retail-dashboard-pro && /usr/bin/python3 scripts/run_etl.py --if-stale
```

## 6. ตรวจก่อนส่งมอบ

- [ ] เปิดลิงก์จากมือถือ ดูครบทุกหน้า ตัวอักษรไทยไม่ล้นกรอบ
- [ ] หน้า “ข้อมูลและการอัปเดต” แสดงเวลาอัปเดตล่าสุดถูกต้อง
- [ ] กดปุ่ม “อัปเดตข้อมูลตอนนี้” แล้วตัวเลขเปลี่ยนตามไฟล์ใหม่
- [ ] ด่านตรวจคุณภาพผ่านครบทุกข้อ
- [ ] ลองอัปโหลดไฟล์ของร้านเองหนึ่งไฟล์แล้วอัปเดตได้
