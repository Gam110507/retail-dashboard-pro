"""อัปเดตข้อมูลหนึ่งรอบจากบรรทัดคำสั่ง (ใช้กับ cron / Task Scheduler / GitHub Actions)

    python scripts/run_etl.py                 # อ่านไฟล์จาก data/raw
    python scripts/run_etl.py --folder D:/ยอดขาย
    python scripts/run_etl.py --if-stale      # อัปเดตเฉพาะเมื่อข้อมูลเก่ากว่ากำหนด

คืนค่า exit code 0 เมื่อสำเร็จ, 1 เมื่อด่านตรวจไม่ผ่าน, 2 เมื่อเกิดข้อผิดพลาด
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from retaildash import etl  # noqa: E402
from retaildash.config import RAW_DIR, SETTINGS  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser(description="อัปเดตข้อมูลยอดขายหนึ่งรอบ")
    ap.add_argument("--folder", default=str(RAW_DIR), help="โฟลเดอร์ไฟล์ข้อมูลดิบ")
    ap.add_argument("--if-stale", action="store_true", help="อัปเดตเฉพาะเมื่อข้อมูลเก่ากว่ากำหนด")
    args = ap.parse_args()

    print(f"ฐานข้อมูล : {'PostgreSQL' if SETTINGS.using_postgres else 'SQLite (ในเครื่อง)'}")
    print(f"โฟลเดอร์  : {args.folder}")

    if args.if_stale and not etl.is_stale():
        print("ข้อมูลยังใหม่อยู่ ไม่ต้องอัปเดต")
        return 0

    try:
        report = etl.run(args.folder)
    except Exception as exc:  # noqa: BLE001
        print(f"ผิดพลาด: {exc}")
        return 2

    if report.drive.configured:
        print(f"Google Drive : เจอ {report.drive.found} ไฟล์ · "
              f"ดึงใหม่ {len(report.drive.downloaded)} ไฟล์"
              + (f" · ผิดพลาด {report.drive.error}" if report.drive.error else ""))
    print(f"รอบที่    : {report.run_id}")
    print(f"อ่านได้   : {report.rows_in:,} แถว จาก {len(report.sources)} แหล่ง "
          f"({', '.join(report.sources)})")
    print(f"เพิ่มใหม่ : {report.rows_new:,} แถว")
    if not report.clean_log.empty:
        print("\nสิ่งที่ทำความสะอาด")
        for _, r in report.clean_log.iterrows():
            if r["rule"] != "รวมเข้าระบบ":
                print(f"  - {r['source']:7s} {r['rule']}: {r['rows']:,} แถว")
    print("\nด่านตรวจคุณภาพ")
    for c in report.checks:
        print(f"  [{'ผ่าน' if c['ผ่าน'] else 'ไม่ผ่าน'}] {c['ด่านตรวจ']} — {c['รายละเอียด']}")

    if report.status == "warning":
        print(f"\nเตือน: {report.message}")
        return 1
    print("\nอัปเดตเรียบร้อย")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
