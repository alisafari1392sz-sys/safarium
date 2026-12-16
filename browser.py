import base64
import json
import os
import re
from pathlib import Path

from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLineEdit, QPushButton, QTabWidget, QProgressBar,
    QStatusBar, QLabel, QFileDialog, QDialog, QFormLayout,
    QComboBox, QSpinBox, QDialogButtonBox, QCheckBox,
    QListWidget, QListWidgetItem, QMenu, QInputDialog,
    QMessageBox
)
from PyQt6.QtWebEngineWidgets import QWebEngineView
from PyQt6.QtWebEngineCore import (
    QWebEnginePage, QWebEngineProfile, QWebEngineDownloadRequest,
    QWebEngineUrlRequestInterceptor, QWebEngineSettings
)
from PyQt6.QtWebChannel import QWebChannel
from PyQt6.QtCore import QUrl, Qt, QFileInfo, QDir, QStandardPaths, QObject, pyqtSlot
from PyQt6.QtGui import QAction, QKeySequence, QIcon

try:
    from PyQt6.QtWebEngineCore import QWebEnginePermission
    HAS_PERMISSION_API = True
except ImportError:
    HAS_PERMISSION_API = False

from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.primitives import hashes

# ---------- مسیرها ----------
CONFIG_DIR = Path(QStandardPaths.writableLocation(
    QStandardPaths.StandardLocation.AppConfigLocation
)) / "Safarium"
CONFIG_DIR.mkdir(parents=True, exist_ok=True)
CONFIG_FILE = CONFIG_DIR / "settings.json"
BOOKMARKS_FILE = CONFIG_DIR / "bookmarks.json"
HISTORY_FILE = CONFIG_DIR / "history.json"
PASSWORDS_FILE = CONFIG_DIR / "passwords.json"
SESSION_FILE = CONFIG_DIR / "session.json"
SALT_FILE = CONFIG_DIR / "salt.bin"
KEY_FILE = CONFIG_DIR / "key.bin"

# ---------- تنظیمات پیش‌فرض ----------
DEFAULT_SETTINGS = {
    "theme": "dark",
    "homepage": "safarium://newtab",
    "search_engine": "google",
    "font_size": 13,
    "download_dir": str(Path.home() / "Downloads"),
    "block_ads": False,
    "save_passwords": False,
    "user_agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/130.0.0.0 Safari/537.36 Safarium/1.0"
    ),
}

SEARCH_ENGINES = {
    "google": "https://www.google.com/search?q={}",
    "duckduckgo": "https://duckduckgo.com/?q={}",
    "bing": "https://www.bing.com/search?q={}",
    "yandex": "https://yandex.com/search/?text={}",
}

THEME_COLORS = {
    "dark":     {"bg":"#1a1d27","bg2":"#22263a","fg":"#e8eaf0","muted":"#8b8fa8","accent":"#5865f2","border":"#2d3148"},
    "light":    {"bg":"#f5f6fa","bg2":"#ffffff","fg":"#1a1d27","muted":"#5a5f75","accent":"#5865f2","border":"#d0d4e0"},
    "midnight": {"bg":"#0b0d14","bg2":"#141824","fg":"#c7cbe0","muted":"#6b7188","accent":"#7c5cff","border":"#232a3d"},
    "forest":   {"bg":"#12211a","bg2":"#1a2e24","fg":"#d8e8dd","muted":"#7fa08c","accent":"#3fa86a","border":"#274538"},
    "sunset":   {"bg":"#1e1418","bg2":"#2b1c22","fg":"#f0d8d0","muted":"#a08088","accent":"#e06040","border":"#402630"},
}

NEWTAB_TEMPLATE = """
<!DOCTYPE html>
<html lang="fa" dir="rtl">
<head>
<meta charset="UTF-8">
<style>
  :root {{
    --bg: {bg}; --bg2: {bg2}; --fg: {fg};
    --muted: {muted}; --accent: {accent}; --border: {border};
  }}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{ height: 100%; background: var(--bg); color: var(--fg);
    font-family: 'Segoe UI', Tahoma, sans-serif; }}
  body {{ display: flex; flex-direction: column; align-items: center;
    justify-content: center; gap: 28px; padding: 40px 20px; }}
  .logo {{ font-size: 42px; font-weight: 700; letter-spacing: 1px; }}
  .logo span {{ color: var(--accent); }}
  .search {{ width: min(640px, 90vw); display: flex; gap: 8px; }}
  .search input {{ flex: 1; background: var(--bg2); color: var(--fg);
    border: 1px solid var(--border); border-radius: 22px;
    padding: 12px 20px; font-size: 15px; outline: none; }}
  .search input:focus {{ border-color: var(--accent); }}
  .search button {{ background: var(--accent); color: #fff; border: none;
    border-radius: 22px; padding: 0 24px; font-size: 15px; cursor: pointer; }}
  .shortcuts {{ display: grid; grid-template-columns: repeat(4, 1fr);
    gap: 12px; width: min(640px, 90vw); }}
  .shortcut {{ background: var(--bg2); border: 1px solid var(--border);
    border-radius: 14px; padding: 14px 10px; text-align: center;
    text-decoration: none; color: var(--fg); font-size: 13px;
    transition: transform .12s ease, border-color .12s ease; }}
  .shortcut:hover {{ transform: translateY(-2px); border-color: var(--accent); }}
  .shortcut .icon {{ font-size: 22px; display: block; margin-bottom: 6px; }}
  .footer {{ color: var(--muted); font-size: 12px; margin-top: 8px; }}
</style>
</head>
<body>
  <div class="logo">Safar<span>ium</span></div>
  <form class="search" onsubmit="return doSearch(event)">
    <input id="q" type="text" placeholder="جستجو در وب..." autocomplete="off" autofocus>
    <button type="submit">جستجو</button>
  </form>
  <div class="shortcuts">
    <a class="shortcut" href="https://www.youtube.com"><span class="icon">▶</span>YouTube</a>
    <a class="shortcut" href="https://github.com"><span class="icon">◉</span>GitHub</a>
    <a class="shortcut" href="https://www.wikipedia.org"><span class="icon">W</span>Wikipedia</a>
    <a class="shortcut" href="https://www.reddit.com"><span class="icon">R</span>Reddit</a>
  </div>
  <div class="footer">Safarium — مرورگر شخصی شما</div>
<script>
  function doSearch(e) {{
    e.preventDefault();
    const q = document.getElementById("q").value.trim();
    if (!q) return false;
    if (/^https?:\\/\\//.test(q) || (q.includes(".") && !q.includes(" "))) {{
      location.href = q.startsWith("http") ? q : "https://" + q;
    }} else {{
      const map = {{
        google: "https://www.google.com/search?q=",
        duckduckgo: "https://duckduckgo.com/?q=",
        bing: "https://www.bing.com/search?q=",
        yandex: "https://yandex.com/search/?text="
      }};
      location.href = (map["{engine}"] || map.google) + encodeURIComponent(q);
    }}
    return false;
  }}
</script>
</body>
</html>
"""

THEMES = {
    "dark": {"name": "تیره", "qss": """
QMainWindow, QWidget { background-color: #1a1d27; color: #e8eaf0;
    font-family: 'Segoe UI', 'Tahoma', sans-serif; }
QLineEdit { background-color: #22263a; color: #e8eaf0;
    border: 1px solid #2d3148; border-radius: 16px; padding: 6px 14px;
    selection-background-color: #5865f2; }
QLineEdit:focus { border: 1px solid #5865f2; }
QPushButton { background-color: #22263a; color: #e8eaf0; border: none;
    border-radius: 14px; padding: 6px 12px; min-width: 32px; }
QPushButton:hover { background-color: #2d3148; }
QPushButton:pressed { background-color: #5865f2; }
QTabWidget::pane { border: none; background-color: #0f1117; }
QTabBar::tab { background-color: #161927; color: #8b8fa8; padding: 8px 18px;
    margin-right: 2px; border-top-left-radius: 8px; border-top-right-radius: 8px;
    min-width: 80px; }
QTabBar::tab:selected { background-color: #1e2237; color: #e8eaf0; }
QTabBar::tab:hover:!selected { background-color: #1a1d27; }
QProgressBar { background-color: #22263a; border: none; border-radius: 2px;
    max-height: 4px; }
QProgressBar::chunk { background-color: #5865f2; border-radius: 2px; }
QStatusBar { background-color: #161927; color: #8b8fa8;
    border-top: 1px solid #2d3148; }
QMenu { background-color: #22263a; color: #e8eaf0; border: 1px solid #2d3148; }
QMenu::item:selected { background-color: #5865f2; }
QListWidget { background-color: #161927; border: none; color: #e8eaf0; }
QTextEdit { background-color: #161927; color: #e8eaf0; border: 1px solid #2d3148; }
""" },
    "light": {"name": "روشن", "qss": """
QMainWindow, QWidget { background-color: #f5f6fa; color: #1a1d27;
    font-family: 'Segoe UI', 'Tahoma', sans-serif; }
QLineEdit { background-color: #ffffff; color: #1a1d27;
    border: 1px solid #d0d4e0; border-radius: 16px; padding: 6px 14px; }
QLineEdit:focus { border: 1px solid #5865f2; }
QPushButton { background-color: #e4e7f0; color: #1a1d27; border: none;
    border-radius: 14px; padding: 6px 12px; min-width: 32px; }
QPushButton:hover { background-color: #d0d4e0; }
QPushButton:pressed { background-color: #5865f2; color: #fff; }
QTabWidget::pane { border: none; background-color: #ffffff; }
QTabBar::tab { background-color: #e4e7f0; color: #5a5f75; padding: 8px 18px;
    margin-right: 2px; border-top-left-radius: 8px; border-top-right-radius: 8px;
    min-width: 80px; }
QTabBar::tab:selected { background-color: #ffffff; color: #1a1d27; }
QProgressBar { background-color: #e4e7f0; border: none; border-radius: 2px;
    max-height: 4px; }
QProgressBar::chunk { background-color: #5865f2; border-radius: 2px; }
QStatusBar { background-color: #e4e7f0; color: #5a5f75; }
QMenu { background-color: #ffffff; color: #1a1d27; border: 1px solid #d0d4e0; }
QMenu::item:selected { background-color: #5865f2; color: #fff; }
QListWidget { background-color: #ffffff; border: none; color: #1a1d27; }
QTextEdit { background-color: #ffffff; color: #1a1d27; border: 1px solid #d0d4e0; }
""" },
    "midnight": {"name": "نیمه‌شب", "qss": """
QMainWindow, QWidget { background-color: #0b0d14; color: #c7cbe0;
    font-family: 'Segoe UI', 'Tahoma', sans-serif; }
QLineEdit { background-color: #141824; color: #c7cbe0;
    border: 1px solid #232a3d; border-radius: 16px; padding: 6px 14px;
    selection-background-color: #7c5cff; }
QLineEdit:focus { border: 1px solid #7c5cff; }
QPushButton { background-color: #141824; color: #c7cbe0; border: none;
    border-radius: 14px; padding: 6px 12px; min-width: 32px; }
QPushButton:hover { background-color: #1d2333; }
QPushButton:pressed { background-color: #7c5cff; }
QTabWidget::pane { border: none; background-color: #06070c; }
QTabBar::tab { background-color: #10131d; color: #6b7188; padding: 8px 18px;
    margin-right: 2px; border-top-left-radius: 8px; border-top-right-radius: 8px;
    min-width: 80px; }
QTabBar::tab:selected { background-color: #171b28; color: #c7cbe0; }
QProgressBar { background-color: #141824; border: none; border-radius: 2px;
    max-height: 4px; }
QProgressBar::chunk { background-color: #7c5cff; border-radius: 2px; }
QStatusBar { background-color: #10131d; color: #6b7188;
    border-top: 1px solid #232a3d; }
QMenu { background-color: #141824; color: #c7cbe0; border: 1px solid #232a3d; }
QMenu::item:selected { background-color: #7c5cff; }
QListWidget { background-color: #10131d; border: none; color: #c7cbe0; }
QTextEdit { background-color: #10131d; color: #c7cbe0; border: 1px solid #232a3d; }
""" },
    "forest": {"name": "جنگل", "qss": """
QMainWindow, QWidget { background-color: #12211a; color: #d8e8dd;
    font-family: 'Segoe UI', 'Tahoma', sans-serif; }
QLineEdit { background-color: #1a2e24; color: #d8e8dd;
    border: 1px solid #274538; border-radius: 16px; padding: 6px 14px;
    selection-background-color: #3fa86a; }
QLineEdit:focus { border: 1px solid #3fa86a; }
QPushButton { background-color: #1a2e24; color: #d8e8dd; border: none;
    border-radius: 14px; padding: 6px 12px; min-width: 32px; }
QPushButton:hover { background-color: #244035; }
QPushButton:pressed { background-color: #3fa86a; }
QTabWidget::pane { border: none; background-color: #0c1610; }
QTabBar::tab { background-color: #16261e; color: #7fa08c; padding: 8px 18px;
    margin-right: 2px; border-top-left-radius: 8px; border-top-right-radius: 8px;
    min-width: 80px; }
QTabBar::tab:selected { background-color: #1f3428; color: #d8e8dd; }
QProgressBar { background-color: #1a2e24; border: none; border-radius: 2px;
    max-height: 4px; }
QProgressBar::chunk { background-color: #3fa86a; border-radius: 2px; }
QStatusBar { background-color: #16261e; color: #7fa08c;
    border-top: 1px solid #274538; }
QMenu { background-color: #1a2e24; color: #d8e8dd; border: 1px solid #274538; }
QMenu::item:selected { background-color: #3fa86a; }
QListWidget { background-color: #16261e; border: none; color: #d8e8dd; }
QTextEdit { background-color: #16261e; color: #d8e8dd; border: 1px solid #274538; }
""" },
    "sunset": {"name": "غروب", "qss": """
QMainWindow, QWidget { background-color: #1e1418; color: #f0d8d0;
    font-family: 'Segoe UI', 'Tahoma', sans-serif; }
QLineEdit { background-color: #2b1c22; color: #f0d8d0;
    border: 1px solid #402630; border-radius: 16px; padding: 6px 14px;
    selection-background-color: #e06040; }
QLineEdit:focus { border: 1px solid #e06040; }
QPushButton { background-color: #2b1c22; color: #f0d8d0; border: none;
    border-radius: 14px; padding: 6px 12px; min-width: 32px; }
QPushButton:hover { background-color: #3d2830; }
QPushButton:pressed { background-color: #e06040; }
QTabWidget::pane { border: none; background-color: #150e11; }
QTabBar::tab { background-color: #24171c; color: #a08088; padding: 8px 18px;
    margin-right: 2px; border-top-left-radius: 8px; border-top-right-radius: 8px;
    min-width: 80px; }
QTabBar::tab:selected { background-color: #2e1c23; color: #f0d8d0; }
QProgressBar { background-color: #2b1c22; border: none; border-radius: 2px;
    max-height: 4px; }
QProgressBar::chunk { background-color: #e06040; border-radius: 2px; }
QStatusBar { background-color: #24171c; color: #a08088;
    border-top: 1px solid #402630; }
QMenu { background-color: #2b1c22; color: #f0d8d0; border: 1px solid #402630; }
QMenu::item:selected { background-color: #e06040; }
QListWidget { background-color: #24171c; border: none; color: #f0d8d0; }
QTextEdit { background-color: #24171c; color: #f0d8d0; border: 1px solid #402630; }
""" },
}


class Crypto:
    def __init__(self):
        self._aesgcm = None
        self._init_key()

    def _init_key(self):
        if SALT_FILE.exists():
            salt = SALT_FILE.read_bytes()
        else:
            salt = os.urandom(16)
            SALT_FILE.write_bytes(salt)

        if KEY_FILE.exists():
            master = KEY_FILE.read_bytes()
        else:
            master = os.urandom(32)
            KEY_FILE.write_bytes(master)

        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt,
            iterations=200000,
        )
        key = kdf.derive(master)
        self._aesgcm = AESGCM(key)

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


class Settings:
    def __init__(self):
        self._data = dict(DEFAULT_SETTINGS)
        self.load()

    def load(self):
        if CONFIG_FILE.exists():
            try:
                with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                    loaded = json.load(f)
                self._data.update(loaded)
            except Exception:
                pass
        if self._data.get("homepage") in (
            "https://www.google.com", "https://www.google.com/", "http://www.google.com"
        ):
            self._data["homepage"] = "safarium://newtab"
            self.save()

    def save(self):
        try:
            with open(CONFIG_FILE, "w", encoding="utf-8") as f:
                json.dump(self._data, f, ensure_ascii=False, indent=2)
        except Exception:
            pass

    def get(self, key, default=None):
        return self._data.get(key, default)

    def set(self, key, value):
        self._data[key] = value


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


class BookmarkStore:
    def __init__(self):
        self.items = []
        self.load()

    def load(self):
        if BOOKMARKS_FILE.exists():
            try:
                self.items = json.load(open(BOOKMARKS_FILE, encoding="utf-8"))
            except Exception:
                self.items = []

    def save(self):
        try:
            json.dump(self.items, open(BOOKMARKS_FILE, "w", encoding="utf-8"),
                      ensure_ascii=False, indent=2)
        except Exception:
            pass

    def add(self, title, url):
        if any(b["url"] == url for b in self.items):
            return
        self.items.append({"title": title or url, "url": url})
        self.save()

    def remove(self, url):
        self.items = [b for b in self.items if b["url"] != url]
        self.save()


class HistoryStore:
    def __init__(self):
        self.items = []
        self.load()

    def load(self):
        if HISTORY_FILE.exists():
            try:
                self.items = json.load(open(HISTORY_FILE, encoding="utf-8"))
            except Exception:
                self.items = []

    def save(self):
        try:
            json.dump(self.items[-2000:], open(HISTORY_FILE, "w", encoding="utf-8"),
                      ensure_ascii=False, indent=2)
        except Exception:
            pass

    def add(self, title, url):
        if not url or url.startswith("data:text/html") or url == "about:blank":
            return
        self.items.append({"title": title or url, "url": url})
        self.save()

    def clear(self):
        self.items = []
        self.save()


class AdBlocker(QWebEngineUrlRequestInterceptor):
    DEFAULT_AD_DOMAINS = {
        "doubleclick.net", "googlesyndication.com", "googleadservices.com",
        "google-analytics.com", "googletagmanager.com", "facebook.com/tr",
        "adservice.google.com", "ads.yahoo.com", "adnxs.com",
        "taboola.com", "outbrain.com", "criteo.com", "pubmatic.com",
        "rubiconproject.com", "openx.net", "casalemedia.com",
    }

    def __init__(self, enabled=False):
        super().__init__()
        self.enabled = enabled
        self.blocked_count = 0
        self._rules = []
        self._load_easylist()

    def _load_easylist(self):
        easylist_path = CONFIG_DIR / "easylist.txt"
        if not easylist_path.exists():
            return
        try:
            with open(easylist_path, "r", encoding="utf-8", errors="ignore") as f:
                for line in f:
                    line = line.strip()
                    if not line or line.startswith("!") or line.startswith("@@"):
                        continue
                    if "##" in line:
                        continue
                    pattern = line.replace(".", r"\.")
                    pattern = pattern.replace("*", ".*")
                    if pattern.startswith("||"):
                        pattern = r"^https?://([^/]*\.)?" + pattern[2:]
                    if pattern.startswith("|"):
                        pattern = "^" + pattern[1:]
                    if pattern.endswith("|"):
                        pattern = pattern[:-1] + "$"
                    try:
                        self._rules.append(re.compile(pattern, re.IGNORECASE))
                    except re.error:
                        pass
        except Exception:
            pass

    def interceptRequest(self, info):
        if not self.enabled:
            return
        url = info.requestUrl().toString()
        url_lower = url.lower()
        for domain in self.DEFAULT_AD_DOMAINS:
            if domain in url_lower:
                info.block(True)
                self.blocked_count += 1
                return
        for rule in self._rules:
            if rule.search(url):
                info.block(True)
                self.blocked_count += 1
                return


class PasswordBridge(QObject):
    def __init__(self, browser):
        super().__init__()
        self._browser = browser

    @pyqtSlot(str, str)
    def capture(self, user, password):
        view = self._browser.current_view()
        if not view:
            return
        origin = view.url().host()
        if origin:
            self._browser.passwords.add(origin, user, password)
            self._browser.status_label.setText(f"رمز ذخیره شد: {origin}")


class CustomWebPage(QWebEnginePage):
    def __init__(self, browser_window, profile=None, parent=None):
        super().__init__(profile, parent)
        self._browser = browser_window
        self._channel = QWebChannel(self)
        self._bridge = PasswordBridge(browser_window)
        self._channel.registerObject("safarium", self._bridge)
        self.setWebChannel(self._channel)

        try:
            self.permissionRequested.connect(self._on_permission_requested)
            print("permissionRequested connected OK")
        except Exception as e:
            print("permissionRequested connect FAILED:", e)

    def _on_permission_requested(self, permission):
        print("SIGNAL permissionRequested:", permission.permissionType())
        self._browser._handle_permission(permission)
class SettingsDialog(QDialog):
    def __init__(self, settings: Settings, parent=None):
        super().__init__(parent)
        self.settings = settings
        self.setWindowTitle("تنظیمات Safarium")
        self.setMinimumWidth(460)

        layout = QFormLayout(self)

        self.theme_combo = QComboBox()
        for key, theme in THEMES.items():
            self.theme_combo.addItem(theme["name"], key)
        idx = self.theme_combo.findData(settings.get("theme"))
        if idx >= 0:
            self.theme_combo.setCurrentIndex(idx)
        layout.addRow("تم:", self.theme_combo)

        self.home_edit = QLineEdit(settings.get("homepage"))
        layout.addRow("صفحه شروع:", self.home_edit)

        self.search_combo = QComboBox()
        self.search_combo.addItems(list(SEARCH_ENGINES.keys()))
        self.search_combo.setCurrentText(settings.get("search_engine"))
        layout.addRow("موتور جستجو:", self.search_combo)

        self.font_spin = QSpinBox()
        self.font_spin.setRange(10, 22)
        self.font_spin.setValue(settings.get("font_size"))
        layout.addRow("اندازه فونت:", self.font_spin)

        self.download_edit = QLineEdit(settings.get("download_dir"))
        layout.addRow("مسیر دانلود:", self.download_edit)

        self.ua_edit = QLineEdit(settings.get("user_agent"))
        layout.addRow("User-Agent:", self.ua_edit)

        self.block_check = QCheckBox("مسدودسازی تبلیغات")
        self.block_check.setChecked(settings.get("block_ads"))
        layout.addRow("", self.block_check)

        self.save_pass_check = QCheckBox("ذخیره خودکار رمز عبور")
        self.save_pass_check.setChecked(settings.get("save_passwords"))
        layout.addRow("", self.save_pass_check)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok |
            QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addRow(buttons)

    def get_values(self):
        return {
            "theme": self.theme_combo.currentData(),
            "homepage": self.home_edit.text().strip() or "safarium://newtab",
            "search_engine": self.search_combo.currentText(),
            "font_size": self.font_spin.value(),
            "download_dir": self.download_edit.text().strip(),
            "user_agent": self.ua_edit.text().strip() or DEFAULT_SETTINGS["user_agent"],
            "block_ads": self.block_check.isChecked(),
            "save_passwords": self.save_pass_check.isChecked(),
        }
class DeviceDialog(QDialog):
    """دیالوگ انتخاب دستگاه میکروفون/دوربین"""

    def __init__(self, kind: str, devices: list, parent=None):
        super().__init__(parent)
        self.kind = kind  # "audioinput" یا "videoinput"
        self.selected_device_id = None
        self.setWindowTitle(
            "انتخاب میکروفون" if kind == "audioinput" else "انتخاب دوربین"
        )
        self.setMinimumWidth(420)

        layout = QVBoxLayout(self)

        title = QLabel(
            "وب‌سایت درخواست دسترسی به میکروفون دارد.\nدستگاه مورد نظر را انتخاب کنید:"
            if kind == "audioinput"
            else "وب‌سایت درخواست دسترسی به دوربین دارد.\nدستگاه مورد نظر را انتخاب کنید:"
        )
        title.setWordWrap(True)
        layout.addWidget(title)

        self.combo = QComboBox()
        for d in devices:
            label = d.get("label") or f"دستگاه {d.get('deviceId', '')[:8]}"
            self.combo.addItem(label, d.get("deviceId"))
        layout.addWidget(self.combo)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok |
            QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def get_device_id(self):
        return self.combo.currentData()

class BrowserWindow(QMainWindow):
    def __init__(self, incognito=False):
        super().__init__()
        self.incognito = incognito
        self.settings = Settings()
        self.crypto = Crypto()
        self.passwords = PasswordManager(self.crypto)
        self.bookmarks = BookmarkStore()
        self.history = HistoryStore()
        self.downloads = []
        self.closed_tabs = []

        self.setWindowTitle("Safarium" + (" — ناشناس" if incognito else ""))
        self.resize(1280, 820)
        self.setWindowIcon(QIcon("icon.ico"))

        if incognito:
            self.profile = QWebEngineProfile(self)
        else:
            self.profile = QWebEngineProfile.defaultProfile()

        self.profile.setHttpUserAgent(self.settings.get("user_agent"))

        ws = self.profile.settings()
        ws.setAttribute(QWebEngineSettings.WebAttribute.JavascriptCanAccessClipboard, True)
        ws.setAttribute(QWebEngineSettings.WebAttribute.LocalStorageEnabled, True)

        self.ad_blocker = AdBlocker(self.settings.get("block_ads"))
        self.profile.setUrlRequestInterceptor(self.ad_blocker)

        self.profile.downloadRequested.connect(self.on_download_requested)

        self.back_btn = QPushButton("◀"); self.back_btn.setToolTip("عقب")
        self.forward_btn = QPushButton("▶"); self.forward_btn.setToolTip("جلو")
        self.reload_btn = QPushButton("⟳"); self.reload_btn.setToolTip("بارگذاری مجدد")
        self.new_tab_btn = QPushButton("+"); self.new_tab_btn.setToolTip("تب جدید (Ctrl+T)")
        self.bookmark_btn = QPushButton("☆"); self.bookmark_btn.setToolTip("بوکمارک (Ctrl+D)")
        self.downloads_btn = QPushButton("⬇"); self.downloads_btn.setToolTip("دانلودها (Ctrl+J)")
        self.history_btn = QPushButton("◷"); self.history_btn.setToolTip("تاریخچه (Ctrl+H)")
        self.settings_btn = QPushButton("⚙"); self.settings_btn.setToolTip("تنظیمات")

        self.address = QLineEdit()
        self.address.setPlaceholderText("جستجو یا وارد کردن آدرس...")
        self.address.returnPressed.connect(self.navigate_current)

        top_bar = QHBoxLayout()
        top_bar.setContentsMargins(8, 6, 8, 6)
        top_bar.setSpacing(4)
        for w in (self.back_btn, self.forward_btn, self.reload_btn,
                  self.new_tab_btn, self.address, self.bookmark_btn,
                  self.downloads_btn, self.history_btn, self.settings_btn):
            top_bar.addWidget(w, 1 if w is self.address else 0)

        self.progress = QProgressBar()
        self.progress.setRange(0, 100)
        self.progress.setTextVisible(False)
        self.progress.hide()

        self.tabs = QTabWidget()
        self.tabs.setTabsClosable(True)
        self.tabs.setMovable(True)
        self.tabs.tabCloseRequested.connect(self.close_tab)
        self.tabs.currentChanged.connect(self.on_tab_changed)

        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addLayout(top_bar)
        layout.addWidget(self.progress)
        layout.addWidget(self.tabs, 1)
        self.setCentralWidget(container)

        self.status = QStatusBar()
        self.setStatusBar(self.status)
        self.status_label = QLabel("آماده")
        self.status.addWidget(self.status_label)

        self.back_btn.clicked.connect(self._back)
        self.forward_btn.clicked.connect(self._forward)
        self.reload_btn.clicked.connect(self._reload)
        self.new_tab_btn.clicked.connect(lambda: self.add_tab(self.settings.get("homepage")))
        self.bookmark_btn.clicked.connect(self.add_bookmark)
        self.downloads_btn.clicked.connect(self.show_downloads)
        self.history_btn.clicked.connect(self.show_history)
        self.settings_btn.clicked.connect(self.open_settings)

        self._setup_shortcuts()
        self.apply_theme()

        if not self._restore_session():
            self.add_tab(self.settings.get("homepage"))

    def _build_newtab_html(self) -> str:
        theme_key = self.settings.get("theme", "dark")
        colors = THEME_COLORS.get(theme_key, THEME_COLORS["dark"])
        engine = self.settings.get("search_engine", "google")
        return NEWTAB_TEMPLATE.format(engine=engine, **colors)

    def _handle_permission(self, permission):
        if not HAS_PERMISSION_API:
            return

        ptype = permission.permissionType()
        origin = permission.origin().toString()

        labels = {
            QWebEnginePermission.PermissionType.MediaAudioCapture: "دسترسی به میکروفون",
            QWebEnginePermission.PermissionType.MediaVideoCapture: "دسترسی به دوربین",
            QWebEnginePermission.PermissionType.Geolocation: "دسترسی به موقعیت مکانی",
            QWebEnginePermission.PermissionType.Notifications: "نمایش اعلان‌ها",
            QWebEnginePermission.PermissionType.ClipboardReadWrite: "دسترسی به کلیپ‌بورد",
        }
        for attr in ("DesktopVideoCapture", "ScreenCapture", "DesktopAudioCapture"):
            val = getattr(QWebEnginePermission.PermissionType, attr, None)
            if val is not None:
                labels[val] = "اشتراک‌گذاری صفحه نمایش / صدا"

        label = labels.get(ptype, "دسترسی نامشخص")

        if permission.state() == QWebEnginePermission.State.Granted:
            return

        reply = QMessageBox.question(
            self,
            "درخواست مجوز",
            f"وب‌سایت «{origin}» درخواست {label} را دارد.\n\nآیا اجازه می‌دهید؟",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )

        if reply == QMessageBox.StandardButton.Yes:
            permission.grant()
            self.status_label.setText(f"مجوز داده شد: {label}")
        else:
            permission.deny()
            self.status_label.setText(f"مجوز رد شد: {label}")

    def check_webrtc(self, view):
        script = """
        (function() {
            return JSON.stringify({
                hasMediaDevices: !!navigator.mediaDevices,
                hasGetUserMedia: !!(navigator.mediaDevices && navigator.mediaDevices.getUserMedia),
                hasEnumerateDevices: !!(navigator.mediaDevices && navigator.mediaDevices.enumerateDevices),
                userAgent: navigator.userAgent
            });
        })();
        """
        view.page().runJavaScript(script, self._on_webrtc_result)

    def _on_webrtc_result(self, result):
        print("WebRTC status:", result)

    def _save_session(self):
        urls = []
        for i in range(self.tabs.count()):
            v = self.tabs.widget(i)
            if v and not self._is_newtab(v):
                urls.append(v.url().toString())
        try:
            json.dump(urls, open(SESSION_FILE, "w", encoding="utf-8"))
        except Exception:
            pass

    def _restore_session(self):
        if not SESSION_FILE.exists():
            return False
        try:
            urls = json.load(open(SESSION_FILE, encoding="utf-8"))
            for url in urls[:10]:
                self.add_tab(url, switch=False)
            return len(urls) > 0
        except Exception:
            return False

    def closeEvent(self, event):
        self._save_session()
        super().closeEvent(event)

    def _setup_shortcuts(self):
        actions = [
            ("Ctrl+T", lambda: self.add_tab(self.settings.get("homepage"))),
            ("Ctrl+W", lambda: self.close_tab(self.tabs.currentIndex())),
            ("Ctrl+Shift+T", self.reopen_closed_tab),
            ("Ctrl+L", lambda: (self.address.setFocus(), self.address.selectAll())),
            ("Ctrl+R", self._reload),
            ("F5", self._reload),
            ("Alt+Left", self._back),
            ("Alt+Right", self._forward),
            ("Ctrl+D", self.add_bookmark),
            ("Ctrl+H", self.show_history),
            ("Ctrl+J", self.show_downloads),
            ("Ctrl+F", self.find_in_page),
            ("Ctrl+P", self._print),
            ("Ctrl+S", self._save_page),
            ("Ctrl++", lambda: self._zoom(1.1)),
            ("Ctrl+=", lambda: self._zoom(1.1)),
            ("Ctrl+-", lambda: self._zoom(0.9)),
            ("Ctrl+0", lambda: self._zoom(1.0, reset=True)),
            ("F11", self._toggle_fullscreen),
            ("Ctrl+Shift+Delete", self.open_settings),
        ]
        for seq, slot in actions:
            act = QAction(self)
            act.setShortcut(QKeySequence(seq))
            act.triggered.connect(slot)
            self.addAction(act)

    def apply_theme(self):
        theme_key = self.settings.get("theme", "dark")
        theme = THEMES.get(theme_key, THEMES["dark"])
        qss = theme["qss"]
        font_size = self.settings.get("font_size", 13)
        qss = f"* {{ font-size: {font_size}px; }}\n" + qss
        self.setStyleSheet(qss)

        for i in range(self.tabs.count()):
            view = self.tabs.widget(i)
            if view and self._is_newtab(view):
                view.setHtml(self._build_newtab_html())

    def _is_newtab(self, view) -> bool:
        return view.url().toString().startswith("data:text/html")

    def current_view(self):
        return self.tabs.currentWidget()

    def add_tab(self, url="safarium://newtab", switch=True):
        view = QWebEngineView()
        page = CustomWebPage(self, self.profile, view)
        view.setPage(page)

        idx = self.tabs.addTab(view, "در حال بارگذاری...")
        if switch:
            self.tabs.setCurrentIndex(idx)

        if url.startswith("safarium://newtab"):
            view.setHtml(self._build_newtab_html())
        else:
            view.setUrl(QUrl(url))

        view.titleChanged.connect(lambda title, v=view: self.on_title_changed(v, title))
        view.urlChanged.connect(lambda u, v=view: self.on_url_changed(v, u))
        view.loadProgress.connect(lambda p, v=view: self.on_load_progress(v, p))
        view.loadFinished.connect(lambda ok, v=view: self.on_load_finished(v, ok))

        view.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        view.customContextMenuRequested.connect(
            lambda pos, v=view: self._context_menu(v, pos)
        )

        return view

    def close_tab(self, index):
        view = self.tabs.widget(index)
        if view:
            self.closed_tabs.append(view.url().toString())
        if self.tabs.count() <= 1:
            if view:
                view.setHtml(self._build_newtab_html())
            return
        widget = self.tabs.widget(index)
        self.tabs.removeTab(index)
        if widget:
            widget.deleteLater()

    def reopen_closed_tab(self):
        if not self.closed_tabs:
            return
        url = self.closed_tabs.pop()
        self.add_tab(url)

    def on_tab_changed(self, index):
        view = self.tabs.widget(index)
        if view:
            if self._is_newtab(view):
                self.address.setText("")
            else:
                self.address.setText(view.url().toString())
            self.address.setCursorPosition(0)

    def _context_menu(self, view, pos):
        menu = QMenu(self)
        menu.addAction("بازگشت", view.back)
        menu.addAction("جلو", view.forward)
        menu.addAction("بارگذاری مجدد", view.reload)
        menu.addSeparator()
        menu.addAction("کپی آدرس", lambda: self._copy(view.url().toString()))
        menu.addAction("باز کردن در تب جدید",
                       lambda: self.add_tab(view.url().toString()))
        menu.addSeparator()
        menu.addAction("بوکمارک", self.add_bookmark)
        menu.exec(view.mapToGlobal(pos))

    def _copy(self, text):
        from PyQt6.QtWidgets import QApplication
        QApplication.clipboard().setText(text)

    def on_title_changed(self, view, title):
        idx = self.tabs.indexOf(view)
        if idx >= 0:
            self.tabs.setTabText(idx, title[:30] if title else "بدون عنوان")
            if view is self.current_view() and title:
                self.history.add(title, view.url().toString())

    def on_url_changed(self, view, url):
        if view is self.current_view():
            if self._is_newtab(view):
                self.address.setText("")
            else:
                self.address.setText(url.toString())
            self.address.setCursorPosition(0)

    def on_load_progress(self, view, progress):
        if view is self.current_view():
            if 0 < progress < 100:
                self.progress.show()
                self.progress.setValue(progress)
            else:
                self.progress.hide()

    def on_load_finished(self, view, ok):
        if view is self.current_view():
            self.progress.hide()
            self.status_label.setText("بارگذاری کامل شد" if ok else "بارگذاری ناموفق")
        if ok and self.settings.get("save_passwords"):
            self._inject_password_capture(view)
            self._autofill_password(view)
        if ok:
            self.check_webrtc(view)

    def _inject_password_capture(self, view: QWebEngineView):
        origin = view.url().host()
        if not origin:
            return
        script = """
        (function() {
            function capture() {
                const p = document.querySelector('input[type="password"]');
                if (!p || !p.value) return;
                const form = p.closest('form');
                if (!form) return;
                let u = form.querySelector('input[type="email"], input[type="text"], input[name*="user"], input[name*="email"], input[name*="login"]');
                const user = u ? u.value : "";
                const pass = p.value;
                if (user || pass) {
                    if (window.safarium && window.safarium.capture) {
                        window.safarium.capture(user, pass);
                    }
                }
            }
            document.querySelectorAll('form').forEach(f => {
                f.addEventListener('submit', capture, true);
            });
        })();
        """
        view.page().runJavaScript(script)

    def _autofill_password(self, view: QWebEngineView):
        try:
            origin = view.url().host()
            entries = self.passwords.get_for_origin(origin)
            if not entries:
                return
            user, pwd = entries[-1]["user"], entries[-1]["pass"]
            script = f"""
            (function() {{
                const u = document.querySelector('input[type="email"], input[type="text"], input[name*="user"], input[name*="email"], input[name*="login"]');
                const p = document.querySelector('input[type="password"]');
                if (u && p) {{
                    u.value = {json.dumps(user)};
                    p.value = {json.dumps(pwd)};
                    u.dispatchEvent(new Event('input', {{bubbles:true}}));
                    p.dispatchEvent(new Event('input', {{bubbles:true}}));
                }}
            }})();
            """
            view.page().runJavaScript(script)
        except Exception:
            pass

    def _back(self):
        v = self.current_view()
        if v: v.back()

    def _forward(self):
        v = self.current_view()
        if v: v.forward()

    def _reload(self):
        v = self.current_view()
        if v: v.reload()

    def _zoom(self, factor, reset=False):
        v = self.current_view()
        if not v: return
        if reset:
            v.setZoomFactor(1.0)
        else:
            v.setZoomFactor(min(3.0, max(0.25, v.zoomFactor() * factor)))

    def _toggle_fullscreen(self):
        if self.isFullScreen():
            self.showNormal()
        else:
            self.showFullScreen()

    def find_in_page(self):
        v = self.current_view()
        if not v: return
        text, ok = QInputDialog.getText(self, "جستجو در صفحه", "متن:")
        if ok and text:
            v.findText(text)

    def _print(self):
        v = self.current_view()
        if v:
            v.page().printToPdf()

    def _save_page(self):
        v = self.current_view()
        if not v: return
        path, _ = QFileDialog.getSaveFileName(self, "ذخیره صفحه", "", "HTML (*.html)")
        if path:
            v.page().save(path, QWebEngineDownloadRequest.SavePageFormat.CompleteHtmlSaveFormat)

    def navigate_current(self):
        view = self.current_view()
        if not view:
            return
        text = self.address.text().strip()
        if not text:
            return
        if text.startswith("safarium://newtab"):
            view.setHtml(self._build_newtab_html())
            return
        if "://" not in text:
            if "." in text:
                text = "https://" + text
            else:
                engine = self.settings.get("search_engine", "google")
                template = SEARCH_ENGINES.get(engine, SEARCH_ENGINES["google"])
                text = template.format(text)
        view.setUrl(QUrl(text))

    def add_bookmark(self):
        v = self.current_view()
        if not v or self._is_newtab(v):
            return
        title = v.title() or v.url().toString()
        self.bookmarks.add(title, v.url().toString())
        self.status_label.setText(f"بوکمارک اضافه شد: {title}")

    def on_download_requested(self, download: QWebEngineDownloadRequest):
        if download.state() != QWebEngineDownloadRequest.State.DownloadRequested:
            return
        download_dir = self.settings.get("download_dir")
        if not download_dir or not os.path.isdir(download_dir):
            download_dir = str(Path.home() / "Downloads")
        suggested = QDir(download_dir).filePath(download.downloadFileName())
        path, _ = QFileDialog.getSaveFileName(self, "ذخیره فایل", suggested)
        if not path:
            download.cancel()
            return
        download.setDownloadDirectory(QFileInfo(path).path())
        download.setDownloadFileName(QFileInfo(path).fileName())
        download.accept()
        self.downloads.append(download)
        self.status_label.setText(f"دانلود شروع شد: {QFileInfo(path).fileName()}")
        download.receivedBytesChanged.connect(lambda d=download: self._on_download_progress(d))
        download.stateChanged.connect(lambda d=download: self._on_download_state(d))

    def _on_download_progress(self, download):
        total = download.totalBytes()
        received = download.receivedBytes()
        if total > 0:
            pct = int(received * 100 / total)
            self.status_label.setText(f"دانلود {download.downloadFileName()}: {pct}%")

    def _on_download_state(self, download):
        state = download.state()
        if state == QWebEngineDownloadRequest.State.DownloadCompleted:
            self.status_label.setText(f"دانلود کامل شد: {download.downloadFileName()}")
        elif state == QWebEngineDownloadRequest.State.DownloadCancelled:
            self.status_label.setText("دانلود لغو شد")
        elif state == QWebEngineDownloadRequest.State.DownloadInterrupted:
            self.status_label.setText("دانلود با خطا مواجه شد")

    def show_downloads(self):
        dialog = QDialog(self)
        dialog.setWindowTitle("دانلودها")
        dialog.resize(500, 300)
        layout = QVBoxLayout(dialog)
        lw = QListWidget()
        if not self.downloads:
            lw.addItem("هیچ دانلودی وجود ندارد")
        else:
            for d in self.downloads:
                total = d.totalBytes(); received = d.receivedBytes()
                pct = int(received * 100 / total) if total > 0 else 0
                lw.addItem(QListWidgetItem(f"{d.downloadFileName()} — {pct}% — {d.state().name}"))
        layout.addWidget(lw)
        dialog.exec()

    def show_history(self):
        dialog = QDialog(self)
        dialog.setWindowTitle("تاریخچه")
        dialog.resize(600, 400)
        layout = QVBoxLayout(dialog)
        lw = QListWidget()
        for item in reversed(self.history.items[-200:]):
            li = QListWidgetItem(f"{item['title']}  —  {item['url']}")
            li.setData(Qt.ItemDataRole.UserRole, item["url"])
            lw.addItem(li)
        lw.itemDoubleClicked.connect(lambda it: (
            self.add_tab(it.data(Qt.ItemDataRole.UserRole)),
            dialog.accept()
        ))
        layout.addWidget(lw)
        btn_clear = QPushButton("پاک کردن تاریخچه")
        btn_clear.clicked.connect(lambda: (self.history.clear(), lw.clear()))
        layout.addWidget(btn_clear)
        dialog.exec()

    def open_settings(self):
        dialog = SettingsDialog(self.settings, self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            values = dialog.get_values()
            for k, v in values.items():
                self.settings.set(k, v)
            self.settings.save()
            self.ad_blocker.enabled = values["block_ads"]
            self.profile.setHttpUserAgent(values["user_agent"])
            self.apply_theme()
            self.status_label.setText("تنظیمات ذخیره شد")