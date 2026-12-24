import base64
import json
import os
from pathlib import Path

from PyQt6.QtCore import QStandardPaths
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.primitives import hashes

try:
    import win32crypt
    HAS_DPAPI = True
except ImportError:
    HAS_DPAPI = False


CONFIG_DIR = Path(QStandardPaths.writableLocation(
    QStandardPaths.StandardLocation.AppConfigLocation
)) / "Safarium"
CONFIG_DIR.mkdir(parents=True, exist_ok=True)
PASSWORDS_FILE = CONFIG_DIR / "passwords.json"
SALT_FILE = CONFIG_DIR / "salt.bin"
KEY_FILE = CONFIG_DIR / "key.bin"
DPAPI_FILE = CONFIG_DIR / "key.dpapi"


class Crypto:
    """رمزنگاری AES-256-GCM با PBKDF2 (۶۰۰٬۰۰۰ تکرار) و محافظت DPAPI"""

    ITERATIONS = 600_000

    def __init__(self):
        self._aesgcm = None
        self._init_key()

    def _init_key(self):
        # salt: تصادفی، ذخیره در فایل
        if SALT_FILE.exists():
            salt = SALT_FILE.read_bytes()
        else:
            salt = os.urandom(16)
            SALT_FILE.write_bytes(salt)

        # کلید اصلی: با DPAPI محافظت می‌شود
        if HAS_DPAPI:
            master = self._load_or_create_dpapi_key()
        else:
            # fallback: بدون DPAPI (کلید خام)
            master = self._load_or_create_plain_key()

        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt,
            iterations=self.ITERATIONS,
        )
        key = kdf.derive(master)
        self._aesgcm = AESGCM(key)

    def _load_or_create_dpapi_key(self):
        """کلید با DPAPI محافظت می‌شود (وابسته به کاربر ویندوز)"""
        if DPAPI_FILE.exists():
            try:
                encrypted = DPAPI_FILE.read_bytes()
                master = win32crypt.CryptUnprotectData(encrypted, None, None, None, 0)[1]
                if len(master) == 32:
                    return master
            except Exception:
                pass

        # ساخت کلید جدید
        master = os.urandom(32)
        try:
            encrypted = win32crypt.CryptProtectData(master, "Safarium", None, None, None, 0)
            DPAPI_FILE.write_bytes(encrypted)
        except Exception:
            # اگر DPAPI شکست خورد، fallback
            KEY_FILE.write_bytes(master)
        return master

    def _load_or_create_plain_key(self):
        if KEY_FILE.exists():
            master = KEY_FILE.read_bytes()
            if len(master) == 32:
                return master
        master = os.urandom(32)
        KEY_FILE.write_bytes(master)
        return master

    def encrypt(self, text: str) -> str:
        nonce = os.urandom(12)
        ct = self._aesgcm.encrypt(nonce, text.encode("utf-8"), None)
        return base64.b64encode(nonce + ct).decode("utf-8")

    def decrypt(self, token: str) -> str:
        try:
            raw = base64.b64decode(token)
            nonce = raw[:12]
            ct = raw[12:]
            return self._aesgcm.decrypt(nonce, ct, None).decode("utf-8")
        except Exception:
            return ""


class PasswordManager:
    def __init__(self, crypto: Crypto):
        self.crypto = crypto
        self.data = {}
        self.load()

    def load(self):
        if PASSWORDS_FILE.exists():
            try:
                with open(PASSWORDS_FILE, "r", encoding="utf-8") as f:
                    self.data = json.load(f)
            except Exception:
                self.data = {}

    def save(self):
        try:
            with open(PASSWORDS_FILE, "w", encoding="utf-8") as f:
                json.dump(self.data, f, ensure_ascii=False, indent=2)
        except Exception:
            pass

    def add(self, origin: str, username: str, password: str):
        entries = self.data.setdefault(origin, [])
        for e in entries:
            if e["user"] == username:
                e["pass"] = self.crypto.encrypt(password)
                self.save()
                return
        entries.append({
            "user": username,
            "pass": self.crypto.encrypt(password)
        })
        self.save()

    def get_for_origin(self, origin: str):
        entries = self.data.get(origin, [])
        return [{"user": e["user"], "pass": self.crypto.decrypt(e["pass"])} for e in entries]