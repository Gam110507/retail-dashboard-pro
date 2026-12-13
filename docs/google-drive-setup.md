# ต่อโฟลเดอร์ Google Drive ให้ข้อมูลอัปเดตเอง

ทำครั้งเดียว หลังจากนั้นร้านแค่ **โยนไฟล์ลงโฟลเดอร์** ระบบจะดึงไปอัปเดตให้เองทุก 6 ชั่วโมง
ไม่ต้องเปิดแอป ไม่ต้องกดปุ่ม

ใช้เวลาประมาณ 10 นาที ทำตามทีละข้อได้เลย

---

## 1. สร้างโฟลเดอร์ใน Google Drive

สร้างโฟลเดอร์เดียวสำหรับงานนี้ เช่น **"ไฟล์ยอดขายส่งแดชบอร์ด"**
ไฟล์ที่วางได้: `.csv` `.xlsx` `.xls` และ Google Sheets (ระบบแปลงให้เอง)
ไฟล์สต๊อกให้ตั้งชื่อให้มีคำว่า **stock** หรือ **คงเหลือ**

เปิดโฟลเดอร์แล้วดูที่แถบที่อยู่ของเบราว์เซอร์

```
https://drive.google.com/drive/folders/1AbCdEfGhIjKlMnOpQrStUv
                                       └── ส่วนนี้คือ GDRIVE_FOLDER_ID
```

## 2. สร้าง service account (บัญชีของระบบ)

1. เข้า <https://console.cloud.google.com/> แล้วสร้างโปรเจกต์ใหม่ (ตั้งชื่ออะไรก็ได้)
2. ไปที่ **APIs & Services → Library** ค้นหา **Google Drive API** แล้วกด **Enable**
3. ไปที่ **APIs & Services → Credentials → Create credentials → Service account**
   ตั้งชื่อเช่น `retail-dashboard` แล้วกด Done
4. คลิกชื่อ service account ที่เพิ่งสร้าง → แท็บ **Keys → Add key → Create new key → JSON**
   ไฟล์ `.json` จะถูกดาวน์โหลดมา **เก็บไว้ดี ๆ อย่าอัปโหลดขึ้น GitHub**
5. ในไฟล์นั้นมีบรรทัด `"client_email": "....iam.gserviceaccount.com"` — คัดลออีเมลนี้ไว้

## 3. แชร์โฟลเดอร์ให้ service account

กลับไปที่โฟลเดอร์ใน Google Drive → **แชร์** → วางอีเมล `...iam.gserviceaccount.com`
ให้สิทธิ์ **ผู้อ่าน (Viewer)** ก็พอ แล้วกดส่ง

## 4. ใส่ค่าใน Streamlit Cloud

ที่แอป → **Settings → Secrets** เพิ่ม 2 บรรทัดนี้ (ต่อจากของเดิม)

```toml
GDRIVE_FOLDER_ID = "1AbCdEfGhIjKlMnOpQrStUv"

GOOGLE_SERVICE_ACCOUNT_JSON = '''
{
  "type": "service_account",
  "project_id": "...",
  ... วางเนื้อไฟล์ .json ทั้งก้อนตรงนี้ ...
}
'''
```

กด Save แอปจะรีสตาร์ตเอง หน้า **ข้อมูล** จะมีกล่อง "โฟลเดอร์ Google Drive ของร้าน"
ขึ้นว่า **เชื่อมต่อแล้ว** และกด "ดึงจาก Google Drive ตอนนี้" เพื่อลองได้ทันที

## 5. ใส่ค่าใน GitHub (เพื่อให้อัปเดตเองแม้ไม่มีใครเปิดแอป)

ที่รีโพ → **Settings → Secrets and variables → Actions → New repository secret**
ใส่ 3 ตัวนี้

| ชื่อ secret | ค่า |
|---|---|
| `DATABASE_URL` | ลิงก์ฐานข้อมูล Neon (ตัวเดียวกับที่ใส่ใน Streamlit) |
| `GDRIVE_FOLDER_ID` | รหัสโฟลเดอร์จากข้อ 1 |
| `GOOGLE_SERVICE_ACCOUNT_JSON` | เนื้อไฟล์ `.json` ทั้งก้อน |

เสร็จแล้ว GitHub Actions จะทำงานทุก 6 ชั่วโมง (ดูได้ที่แท็บ **Actions**)
หรือกด **Run workflow** เพื่อสั่งทำงานทันที

---

## ระบบจำอะไรไว้บ้าง

- จำ `รหัสไฟล์ + เวลาที่แก้ไขล่าสุด` ของไฟล์ที่ดึงไปแล้ว → **ไฟล์เดิมไม่ถูกนับซ้ำ**
- ไฟล์ที่ถูกแก้บน Drive จะถูกดึงใหม่ให้เอง
- ยอดขายเขียนแบบ upsert อยู่แล้ว ต่อให้ดึงซ้ำยอดก็ไม่บวม

## ถ้าไม่ต่อ Google Drive

ไม่ต้องตั้งค่าอะไรเลย แอปจะซ่อนส่วนนี้และไม่เคลมว่าอัปเดตเอง
อัปโหลดไฟล์ที่หน้า **ข้อมูล** แล้วระบบรวมเข้าระบบให้ทันทีเหมือนเดิม

## ข้อควรระวัง

- ไฟล์คีย์ `.json` และลิงก์ฐานข้อมูล **ห้าม commit ลงรีโพ** ใส่ไว้ใน Secrets เท่านั้น
- ถ้าคีย์หลุด ให้เข้า Google Cloud Console → Keys → ลบคีย์เดิม แล้วสร้างใหม่
