"""ดึงไฟล์จากโฟลเดอร์ Google Drive ของร้าน — "อัปเดตเอง" แบบที่เป็นเรื่องจริง

ร้านโยนไฟล์ที่ export จาก Shopee / Lazada / POS หรือไฟล์สต๊อก ลงโฟลเดอร์เดียวใน Drive
ระบบดึงมาอัปเดตให้เอง ไม่ต้องเปิดแอปและไม่ต้องกดปุ่ม

การต่อ Google ใช้ **service account** แล้วแชร์โฟลเดอร์ให้อีเมลของ service account นั้น
คีย์อ่านจาก Secrets เท่านั้น (`GOOGLE_SERVICE_ACCOUNT_JSON`) ไม่เก็บลงรีโพ

กันโหลดซ้ำด้วยการจำ `file id + modifiedTime` ของไฟล์ที่โหลดไปแล้วไว้ในตาราง `app_meta`
ไฟล์เดิมจึงไม่ถูกดึงซ้ำ ส่วนไฟล์ที่ถูกแก้บน Drive (เวลาแก้ไขเปลี่ยน) จะถูกดึงใหม่

โมดูลนี้รับ "client" เข้ามาได้ จึงเทสต์ได้โดยไม่ต้องต่อ Google จริง
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

from . import storage
from .config import RAW_DIR, SETTINGS

META_SEEN = "drive_seen"
META_LAST_SYNC = "drive_last_sync"

#: นามสกุลไฟล์ที่ระบบอ่านได้
ALLOWED_SUFFIXES = (".csv", ".xlsx", ".xls")

#: Google Sheets ไม่ใช่ไฟล์จริง ต้องสั่ง export ออกมาเป็น .csv ก่อน
SHEET_MIME = "application/vnd.google-apps.spreadsheet"
EXPORT_MIME = "text/csv"

SCOPES = ("https://www.googleapis.com/auth/drive.readonly",)


@dataclass
class SyncResult:
    """ผลการดึงไฟล์หนึ่งรอบ — ใช้บอกสถานะบนหน้าข้อมูลด้วย"""

    configured: bool = False
    found: int = 0
    downloaded: list[str] = field(default_factory=list)
    skipped: list[str] = field(default_factory=list)
    error: str = ""

    @property
    def ok(self) -> bool:
        return self.configured and not self.error


def is_configured() -> bool:
    return bool(SETTINGS.gdrive_folder_id and SETTINGS.google_service_account_json)


# ---------------------------------------------------------------- ตัวต่อ Google จริง

class GoogleDriveClient:
    """ห่อ Google Drive API ไว้บาง ๆ ให้เหลือแค่ 2 อย่างที่เราต้องใช้"""

    def __init__(self, folder_id: str, credentials_json: str):
        from google.oauth2.service_account import Credentials  # noqa: PLC0415
        from googleapiclient.discovery import build             # noqa: PLC0415

        info = json.loads(credentials_json)
        creds = Credentials.from_service_account_info(info, scopes=list(SCOPES))
        self._service = build("drive", "v3", credentials=creds, cache_discovery=False)
        self.folder_id = folder_id

    def list_files(self) -> list[dict]:
        files: list[dict] = []
        token = None
        while True:
            resp = self._service.files().list(
                q=f"'{self.folder_id}' in parents and trashed = false",
                fields="nextPageToken, files(id, name, modifiedTime, mimeType)",
                pageSize=200, pageToken=token,
                supportsAllDrives=True, includeItemsFromAllDrives=True,
            ).execute()
            files.extend(resp.get("files", []))
            token = resp.get("nextPageToken")
            if not token:
                break
        return files

    def download(self, file_id: str, mime_type: str, dest: Path) -> None:
        from googleapiclient.http import MediaIoBaseDownload      # noqa: PLC0415

        if mime_type == SHEET_MIME:
            request = self._service.files().export_media(fileId=file_id, mimeType=EXPORT_MIME)
        else:
            request = self._service.files().get_media(fileId=file_id, supportsAllDrives=True)
        with open(dest, "wb") as fh:
            downloader = MediaIoBaseDownload(fh, request)
            done = False
            while not done:
                _, done = downloader.next_chunk()


def get_client():
    """สร้างตัวต่อ Google จากค่าใน Secrets — ไม่ได้ตั้งค่าไว้ก็คืน None"""
    if not is_configured():
        return None
    return GoogleDriveClient(SETTINGS.gdrive_folder_id, SETTINGS.google_service_account_json)


# ---------------------------------------------------------------- ตัวจำว่าโหลดอะไรไปแล้ว

def _load_seen(engine=None) -> dict[str, str]:
    try:
        raw = storage.get_meta(META_SEEN, "", engine) or ""
        return json.loads(raw) if raw else {}
    except Exception:       # noqa: BLE001 — จำไม่ได้ก็แค่โหลดใหม่ ไม่ควรล้มทั้งรอบ
        return {}


def _save_seen(seen: dict[str, str], engine=None) -> None:
    storage.set_meta(META_SEEN, json.dumps(seen, ensure_ascii=False), engine)


def target_name(entry: dict) -> str:
    """ชื่อไฟล์ที่จะเขียนลงเครื่อง — Google Sheets กลายเป็น .csv"""
    name = str(entry.get("name", "")).strip() or str(entry.get("id", "file"))
    name = Path(name).name                       # กัน path แปลก ๆ จากชื่อไฟล์บน Drive
    if entry.get("mimeType") == SHEET_MIME and not name.lower().endswith(".csv"):
        return f"{name}.csv"
    return name


def is_usable(entry: dict) -> bool:
    """ไฟล์ที่ระบบอ่านได้เท่านั้น — รูปภาพหรือ PDF ในโฟลเดอร์ให้ข้ามไปเฉย ๆ"""
    if entry.get("mimeType") == SHEET_MIME:
        return True
    return target_name(entry).lower().endswith(ALLOWED_SUFFIXES)


# ---------------------------------------------------------------- ดึงไฟล์หนึ่งรอบ

def sync(folder: Path | str = RAW_DIR, engine=None, client=None) -> SyncResult:
    """ดึงไฟล์ใหม่หรือไฟล์ที่ถูกแก้จากโฟลเดอร์ Drive มาไว้ที่ `folder`

    ไม่ได้ตั้งค่า Drive ไว้ = ไม่ทำอะไรเลย (คืน configured=False) ไม่ใช่ความผิดพลาด
    """
    client = client or get_client()
    if client is None:
        return SyncResult(configured=False)

    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    result = SyncResult(configured=True)

    try:
        entries = client.list_files()
    except Exception as exc:    # noqa: BLE001 — Drive ล่มต้องไม่ทำให้ข้อมูลเดิมใช้ไม่ได้
        result.error = str(exc)
        return result

    usable = [e for e in entries if is_usable(e)]
    result.found = len(usable)
    seen = _load_seen(engine)

    for entry in usable:
        file_id = str(entry.get("id", ""))
        stamp = str(entry.get("modifiedTime", ""))
        name = target_name(entry)
        dest = folder / name
        if seen.get(file_id) == stamp and dest.exists():
            result.skipped.append(name)
            continue
        try:
            client.download(file_id, entry.get("mimeType", ""), dest)
        except Exception as exc:    # noqa: BLE001 — ไฟล์เสียหนึ่งไฟล์ ต้องไม่ล้มทั้งรอบ
            result.error = f"{name}: {exc}"
            continue
        seen[file_id] = stamp
        result.downloaded.append(name)

    try:
        _save_seen(seen, engine)
        storage.set_meta(META_LAST_SYNC, _now(), engine)
    except Exception:       # noqa: BLE001 — จดไม่ได้ก็ยังถือว่าดึงไฟล์สำเร็จ
        pass
    return result


def _now() -> str:
    import datetime as dt     # noqa: PLC0415

    return dt.datetime.now().isoformat(timespec="seconds")


def last_sync(engine=None) -> str:
    try:
        return storage.get_meta(META_LAST_SYNC, "", engine) or ""
    except Exception:       # noqa: BLE001
        return ""
