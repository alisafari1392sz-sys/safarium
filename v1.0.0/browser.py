import base64
import io
import json
import os
import subprocess
from pathlib import Path

from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLineEdit, QPushButton, QTabBar, QStackedWidget,
    QProgressBar, QStatusBar, QLabel, QFileDialog, QDialog,
    QListWidget, QListWidgetItem, QMenu, QInputDialog,
    QMessageBox, QToolButton, QWidgetAction
)
from PyQt6.QtWebEngineWidgets import QWebEngineView
from PyQt6.QtWebEngineCore import (
    QWebEngineProfile, QWebEngineDownloadRequest, QWebEngineSettings
)
from PyQt6.QtCore import QUrl, Qt, QFileInfo, QDir
from PyQt6.QtGui import QAction, QKeySequence, QIcon
from PIL import Image

try:
    from PyQt6.QtWebEngineCore import QWebEnginePermission
    HAS_PERMISSION_API = True
except ImportError:
    HAS_PERMISSION_API = False

from constants import SEARCH_ENGINES, THEME_COLORS, NEWTAB_TEMPLATE
from crypto import Crypto, PasswordManager
from storage import Settings, BookmarkStore, HistoryStore, SESSION_FILE
from downloads import DownloadBar
from web import CustomWebPage, AdBlocker
from dialogs import DeviceDialog, SettingsDialog

# ---------- تم‌ها ----------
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
    "legacy": {"name": "طرح ۲", "qss": """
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
}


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
        self._incognito_windows = []

        self.setWindowTitle("Safarium" + (" — ناشناس" if incognito else ""))
        self.resize(1280, 820)
        self.setWindowIcon(QIcon("icon.ico"))

        self.profile = QWebEngineProfile.defaultProfile()
        self.profile.setHttpUserAgent(self.settings.get("user_agent"))

        ws = self.profile.settings()
        ws.setAttribute(QWebEngineSettings.WebAttribute.JavascriptCanAccessClipboard, True)
        ws.setAttribute(QWebEngineSettings.WebAttribute.LocalStorageEnabled, True)
        ws.setAttribute(QWebEngineSettings.WebAttribute.FullScreenSupportEnabled, True)
        ws.setAttribute(QWebEngineSettings.WebAttribute.LocalContentCanAccessFileUrls, True)
        ws.setAttribute(QWebEngineSettings.WebAttribute.LocalContentCanAccessRemoteUrls, True)

        self.ad_blocker = AdBlocker(self.settings.get("block_ads"))
        self.profile.setUrlRequestInterceptor(self.ad_blocker)
        self.profile.downloadRequested.connect(self.on_download_requested)

        # --- منوی دانلود ---
        self.download_menu = QMenu(self)
        self.download_menu.setStyleSheet("""
            QMenu { background-color: #1e2237; color: #e8eaf0; border: 1px solid #2d3148;
                padding: 8px; border-radius: 10px; }
            QMenu::separator { height: 1px; background: #2d3148; margin: 4px 8px; }
        """)
        self.download_menu.addAction("دانلودها")
        self.download_menu.addSeparator()

        # --- منوی بوکمارک ---
        self.bookmark_menu = QMenu(self)
        self.bookmark_menu.setStyleSheet("""
            QMenu { background-color: #1e2237; color: #e8eaf0; border: 1px solid #2d3148;
                padding: 8px; border-radius: 10px; }
            QMenu::separator { height: 1px; background: #2d3148; margin: 4px 8px; }
            QMenu::item:selected { background-color: #5865f2; }
        """)

        # --- نوار تب‌ها ---
        self.tab_bar = QTabBar()
        self.tab_bar.setTabsClosable(True)
        self.tab_bar.setMovable(True)
        self.tab_bar.setExpanding(False)
        self.tab_bar.setDrawBase(False)
        self.tab_bar.tabCloseRequested.connect(self.close_tab)
        self.tab_bar.currentChanged.connect(self.on_tab_changed)

        self.new_tab_btn = QToolButton()
        self.new_tab_btn.setText("+")
        self.new_tab_btn.setToolTip("تب جدید (Ctrl+T)")
        self.new_tab_btn.setFixedSize(28, 28)
        self.new_tab_btn.clicked.connect(lambda: self.add_tab(self.settings.get("homepage")))

        tab_bar_row = QHBoxLayout()
        tab_bar_row.setContentsMargins(8, 4, 8, 0)
        tab_bar_row.setSpacing(0)
        tab_bar_row.addWidget(self.tab_bar)
        tab_bar_row.addWidget(self.new_tab_btn)
        tab_bar_row.addStretch()

        # --- نوار آدرس ---
        self.back_btn = QPushButton("◀"); self.back_btn.setToolTip("عقب")
        self.forward_btn = QPushButton("▶"); self.forward_btn.setToolTip("جلو")
        self.reload_btn = QPushButton("⟳"); self.reload_btn.setToolTip("بارگذاری مجدد")
        self.bookmark_btn = QPushButton("☆"); self.bookmark_btn.setToolTip("بوکمارک‌ها (Ctrl+Shift+B)")
        self.downloads_btn = QPushButton("⬇"); self.downloads_btn.setToolTip("دانلودها (Ctrl+J)")
        self.history_btn = QPushButton("◷"); self.history_btn.setToolTip("تاریخچه (Ctrl+H)")
        self.settings_btn = QPushButton("⚙"); self.settings_btn.setToolTip("تنظیمات")
        self.incognito_btn = QPushButton("🕶")
        self.incognito_btn.setToolTip("حالت ناشناس (Ctrl+Shift+N)")
        self.incognito_btn.clicked.connect(self.open_incognito)

        self.address = QLineEdit()
        self.address.setPlaceholderText("جستجو یا وارد کردن آدرس...")
        self.address.returnPressed.connect(self.navigate_current)

        address_bar = QHBoxLayout()
        address_bar.setContentsMargins(8, 4, 8, 4)
        address_bar.setSpacing(4)
        address_bar.addWidget(self.back_btn)
        address_bar.addWidget(self.forward_btn)
        address_bar.addWidget(self.reload_btn)
        address_bar.addWidget(self.address, 1)
        address_bar.addWidget(self.bookmark_btn)
        address_bar.addWidget(self.downloads_btn)
        address_bar.addWidget(self.history_btn)
        address_bar.addWidget(self.settings_btn)
        address_bar.addWidget(self.incognito_btn)

        self.progress = QProgressBar()
        self.progress.setRange(0, 100)
        self.progress.setTextVisible(False)
        self.progress.hide()

        self.tabs = QStackedWidget()

        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addLayout(tab_bar_row)
        layout.addLayout(address_bar)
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
        self.bookmark_btn.setMenu(self.bookmark_menu)
        self.bookmark_btn.setStyleSheet("QPushButton::menu-indicator { image: none; }")
        self.downloads_btn.setMenu(self.download_menu)
        self.downloads_btn.setStyleSheet("QPushButton::menu-indicator { image: none; }")
        self.history_btn.clicked.connect(self.show_history)
        self.settings_btn.clicked.connect(self.open_settings)

        self._setup_shortcuts()
        self.apply_theme()

        if not self._restore_session():
            self.add_tab(self.settings.get("homepage"))

        self._refresh_bookmark_menu()

    # ---------- ساخت HTML صفحه شروع ----------
    def _build_newtab_html(self) -> str:
        theme_key = self.settings.get("theme", "dark")
        colors = THEME_COLORS.get(theme_key, THEME_COLORS["dark"])
        engine = self.settings.get("search_engine", "google")
        bg_image = self.settings.get("background_image", "")

        if bg_image and os.path.isfile(bg_image):
            try:
                img = Image.open(bg_image)
                img = img.convert("RGB")
                if img.width > 1920:
                    ratio = 1920 / img.width
                    img = img.resize((1920, int(img.height * ratio)))
                buf = io.BytesIO()
                img.save(buf, format="JPEG", quality=85)
                b64 = base64.b64encode(buf.getvalue()).decode("utf-8")
                colors["bg_image"] = f"url('data:image/jpeg;base64,{b64}')"
            except Exception:
                colors["bg_image"] = "none"
        else:
            colors["bg_image"] = "none"

        logo_b64 = ""
        icon_path = Path(__file__).parent / "icon.ico"
        if icon_path.exists():
            try:
                img = Image.open(icon_path)
                img = img.convert("RGBA")
                if img.width > 128:
                    ratio = 128 / img.width
                    img = img.resize((128, int(img.height * ratio)))
                buf = io.BytesIO()
                img.save(buf, format="PNG")
                logo_b64 = base64.b64encode(buf.getvalue()).decode("utf-8")
            except Exception:
                logo_b64 = ""

        colors["logo_b64"] = logo_b64
        return NEWTAB_TEMPLATE.format(engine=engine, **colors)

    # ---------- مجوزها ----------
    def _handle_permission(self, permission):
        if not HAS_PERMISSION_API:
            return

        ptype = permission.permissionType()
        origin = permission.origin().toString()

        if ptype in (
            QWebEnginePermission.PermissionType.MediaAudioCapture,
            QWebEnginePermission.PermissionType.MediaVideoCapture,
        ):
            kind = (
                "audioinput"
                if ptype == QWebEnginePermission.PermissionType.MediaAudioCapture
                else "videoinput"
            )
            view = self.current_view()
            if view:
                self._get_devices(
                    view, kind,
                    lambda result: self._on_devices_for_permission(
                        permission, origin, kind, result
                    )
                )
            return

        labels = {
            QWebEnginePermission.PermissionType.Geolocation: "دسترسی به موقعیت مکانی",
            QWebEnginePermission.PermissionType.Notifications: "نمایش اعلان‌ها",
            QWebEnginePermission.PermissionType.ClipboardReadWrite: "دسترسی به کلیپ‌بورد",
        }
        label = labels.get(ptype, "دسترسی نامشخص")
        if permission.state() == QWebEnginePermission.State.Granted:
            return
        reply = QMessageBox.question(
            self, "درخواست مجوز",
            f"وب‌سایت «{origin}» درخواست {label} را دارد.\n\nآیا اجازه می‌دهید؟",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.Yes:
            permission.grant()
        else:
            permission.deny()

    def _get_devices(self, view, kind, callback):
        script = f"""
        (async function() {{
            try {{
                const devices = await navigator.mediaDevices.enumerateDevices();
                return JSON.stringify(devices
                    .filter(d => d.kind === "{kind}")
                    .map(d => ({{
                        kind: d.kind,
                        label: d.label,
                        deviceId: d.deviceId
                    }})));
            }} catch (e) {{
                return "ERROR:" + e.message;
            }}
        }})();
        """
        view.page().runJavaScript(script, callback)

    def _on_devices_for_permission(self, permission, origin, kind, result):
        if permission.state() == QWebEnginePermission.State.Granted:
            return

        devices = []
        if isinstance(result, str) and not result.startswith("ERROR:"):
            try:
                devices = json.loads(result)
            except Exception:
                devices = []

        if devices:
            dlg = DeviceDialog(kind, devices, self)
            if dlg.exec() == QDialog.DialogCode.Accepted:
                permission.grant()
                self.status_label.setText(
                    f"مجوز داده شد — دستگاه: {dlg.get_device_id()}"
                )
            else:
                permission.deny()
                self.status_label.setText("مجوز رد شد")
        else:
            reply = QMessageBox.question(
                self, "دستگاه پیدا نشد",
                f"وب‌سایت «{origin}» درخواست دسترسی به "
                f"{'میکروفون' if kind == 'audioinput' else 'دوربین'} دارد، "
                "اما هیچ دستگاهی شناسایی نشد.\n\nآیا باز هم اجازه می‌دهید؟",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            )
            if reply == QMessageBox.StandardButton.Yes:
                permission.grant()
            else:
                permission.deny()

    # ---------- جلسه ----------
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

    # ---------- میانبرها ----------
    def _setup_shortcuts(self):
        actions = [
            ("Ctrl+T", lambda: self.add_tab(self.settings.get("homepage"))),
            ("Ctrl+W", lambda: self.close_tab(self.tab_bar.currentIndex())),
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
            ("Ctrl+Shift+N", self.open_incognito),
            ("Ctrl+Shift+B", lambda: self.bookmark_menu.popup(
                self.bookmark_btn.mapToGlobal(self.bookmark_btn.rect().bottomLeft())
            )),
        ]
        for seq, slot in actions:
            act = QAction(self)
            act.setShortcut(QKeySequence(seq))
            act.triggered.connect(slot)
            self.addAction(act)

    # ---------- تم ----------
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

    # ---------- مدیریت تب‌ها ----------
    def current_view(self):
        return self.tabs.currentWidget()

    def add_tab(self, url="safarium://newtab", switch=True):
        view = QWebEngineView()
        page = CustomWebPage(self, self.profile, view)
        view.setPage(page)

        idx = self.tabs.addWidget(view)
        tab_idx = self.tab_bar.addTab("در حال بارگذاری...")

        if switch:
            self.tab_bar.setCurrentIndex(tab_idx)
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
        self.tabs.removeWidget(view)
        self.tab_bar.removeTab(index)
        if view:
            view.deleteLater()

    def reopen_closed_tab(self):
        if not self.closed_tabs:
            return
        url = self.closed_tabs.pop()
        self.add_tab(url)

    def on_tab_changed(self, index):
        if index < 0:
            return
        self.tabs.setCurrentIndex(index)
        view = self.tabs.currentWidget()
        if view:
            if self._is_newtab(view):
                self.address.setText("")
            else:
                self.address.setText(view.url().toString())
            self.address.setCursorPosition(0)

    # ---------- منوی راست‌کلیک ----------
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
        menu.addSeparator()

        current_url = view.url().toString()
        if self._is_downloadable_url(current_url):
            menu.addAction("دانلود با IDM",
                           lambda: self._download_with_idm(current_url))

        menu.exec(view.mapToGlobal(pos))

    def _is_downloadable_url(self, url: str) -> bool:
        if not url:
            return False
        lowered = url.lower()
        exts = (
            ".zip", ".rar", ".7z", ".tar", ".gz", ".bz2", ".xz",
            ".exe", ".msi", ".dmg", ".pkg", ".apk", ".ipa",
            ".pdf", ".doc", ".docx", ".xls", ".xlsx", ".ppt", ".pptx",
            ".mp3", ".mp4", ".mkv", ".avi", ".mov", ".wav", ".flac",
            ".jpg", ".jpeg", ".png", ".gif", ".webp", ".svg",
            ".iso", ".img", ".bin", ".deb", ".rpm",
        )
        path_part = lowered.split("?", 1)[0]
        if any(path_part.endswith(ext) for ext in exts):
            return True
        if "/download/" in lowered or "download?" in lowered or "dl=" in lowered:
            return True
        return False

    def _download_with_idm(self, url):
        try:
            idman = r"C:\Program Files (x86)\Internet Download Manager\IDMan.exe"
            if not os.path.isfile(idman):
                idman = r"C:\Program Files\Internet Download Manager\IDMan.exe"
            if not os.path.isfile(idman):
                raise FileNotFoundError("IDMan.exe پیدا نشد")
            subprocess.Popen([idman, "/d", url])
            self.status_label.setText("دانلود با IDM شروع شد")
        except Exception as e:
            self.status_label.setText(f"خطا در IDM: {e}")

    def _copy(self, text):
        from PyQt6.QtWidgets import QApplication
        QApplication.clipboard().setText(text)

    # ---------- به‌روزرسانی UI ----------
    def on_title_changed(self, view, title):
        idx = self.tabs.indexOf(view)
        if idx >= 0:
            self.tab_bar.setTabText(idx, title[:30] if title else "بدون عنوان")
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

    # ---------- تزریق JS ----------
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

    # ---------- ناوبری ----------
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

    # ---------- بوکمارک ----------
    def add_bookmark(self):
        v = self.current_view()
        if not v or self._is_newtab(v):
            return
        title = v.title() or v.url().toString()
        self.bookmarks.add(title, v.url().toString())
        self.status_label.setText(f"بوکمارک اضافه شد: {title}")
        self._refresh_bookmark_menu()

    def _refresh_bookmark_menu(self):
        self.bookmark_menu.clear()
        act_add = self.bookmark_menu.addAction("افزودن بوکمارک (Ctrl+D)")
        act_add.triggered.connect(self.add_bookmark)
        self.bookmark_menu.addSeparator()

        if not self.bookmarks.items:
            action = self.bookmark_menu.addAction("هیچ بوکمارکی وجود ندارد")
            action.setEnabled(False)
            return

        for item in self.bookmarks.items:
            title = item.get("title", item["url"])
            url = item["url"]
            sub = self.bookmark_menu.addMenu(title[:50])
            sub.addAction("باز کردن", lambda checked=False, u=url: self.add_tab(u))
            sub.addAction("حذف", lambda checked=False, u=url: self._remove_bookmark(u))

    def _remove_bookmark(self, url):
        self.bookmarks.remove(url)
        self._refresh_bookmark_menu()
        self.status_label.setText("بوکمارک حذف شد")

    # ---------- دانلود ----------
    def on_download_requested(self, download: QWebEngineDownloadRequest):
        try:
            if download.state() != QWebEngineDownloadRequest.DownloadState.DownloadRequested:
                return

            download_dir = self.settings.get("download_dir")
            if not download_dir or not os.path.isdir(download_dir):
                download_dir = str(Path.home() / "Downloads")
            os.makedirs(download_dir, exist_ok=True)

            suggested = QDir(download_dir).filePath(download.downloadFileName())
            path, _ = QFileDialog.getSaveFileName(self, "ذخیره فایل", suggested)
            if not path:
                download.cancel()
                return

            final_path = path
            if os.path.exists(final_path):
                base, ext = os.path.splitext(path)
                counter = 1
                while os.path.exists(f"{base}({counter}){ext}"):
                    counter += 1
                final_path = f"{base}({counter}){ext}"

            download.setDownloadDirectory(QFileInfo(final_path).path())
            download.setDownloadFileName(QFileInfo(final_path).fileName())
            download.accept()

            info = {
                "file": QFileInfo(final_path).fileName(),
                "path": final_path,
                "total": download.totalBytes(),
                "received": 0,
                "state": "Downloading",
            }
            self.downloads.append(info)

            bar = DownloadBar(info, download)
            action = QWidgetAction(self.download_menu)
            action.setDefaultWidget(bar)
            self.download_menu.addAction(action)
            self.download_menu.addSeparator()

            self.status_label.setText(f"دانلود شروع شد: {info['file']}")
        except Exception as e:
            import traceback
            traceback.print_exc()
            self.status_label.setText(f"خطا در دانلود: {e}")
            try:
                download.cancel()
            except Exception:
                pass

    def show_downloads(self):
        self.download_menu.popup(
            self.downloads_btn.mapToGlobal(
                self.downloads_btn.rect().bottomLeft()
            )
        )

    # ---------- تاریخچه ----------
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

    # ---------- تنظیمات ----------
    def open_settings(self):
        dialog = SettingsDialog(self.settings, self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            values = dialog.get_values()
            for k, v in values.items():
                self.settings.set(k, v)
            self.settings.save()
            self.ad_blocker.enabled = values["block_ads"]
            self.apply_theme()
            self.status_label.setText("تنظیمات ذخیره شد")

    # ---------- حالت ناشناس ----------
    def open_incognito(self):
        try:
            from incognito import IncognitoBrowserWindow
            if not hasattr(self, "_incognito_windows"):
                self._incognito_windows = []
            window = IncognitoBrowserWindow()
            self._incognito_windows.append(window)
            window.show()
        except Exception as e:
            print(f"open_incognito error: {e}")
            QMessageBox.critical(
                self,
                "خطای حالت ناشناس",
                f"باز کردن پنجره ناشناس ناموفق بود:\n{e}"
            )