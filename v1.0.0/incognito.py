import base64
import io
from pathlib import Path

from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLineEdit, QPushButton, QTabBar, QStackedWidget,
    QProgressBar, QStatusBar, QLabel, QToolButton
)
from PyQt6.QtWebEngineWidgets import QWebEngineView
from PyQt6.QtWebEngineCore import (
    QWebEnginePage, QWebEngineProfile,
    QWebEngineSettings
)
from PyQt6.QtCore import QUrl, Qt
from PyQt6.QtGui import QAction, QKeySequence, QIcon

from PIL import Image

from constants import SEARCH_ENGINES, THEME_COLORS, NEWTAB_TEMPLATE


class IncognitoBrowserWindow(QMainWindow):
    """پنجره ناشناس — بدون ذخیره رمز، بوکمارک، تاریخچه و دانلود"""

    def __init__(self):
        super().__init__()
        self.setWindowTitle("Safarium — ناشناس 🕶")
        self.resize(1280, 820)
        self.setWindowIcon(QIcon("icon.ico"))

        # پروفایل off-the-record (بدون نام → in-memory)
        self.profile = QWebEngineProfile(self)
        self.profile.setPersistentStoragePath("")
        self.profile.setCachePath("")
        self.profile.setHttpCacheType(QWebEngineProfile.HttpCacheType.MemoryHttpCache)
        self.profile.setPersistentCookiesPolicy(
            QWebEngineProfile.PersistentCookiesPolicy.NoPersistentCookies
        )

        ws = self.profile.settings()
        ws.setAttribute(QWebEngineSettings.WebAttribute.JavascriptCanAccessClipboard, True)
        ws.setAttribute(QWebEngineSettings.WebAttribute.LocalStorageEnabled, True)
        ws.setAttribute(QWebEngineSettings.WebAttribute.FullScreenSupportEnabled, True)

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
        self.new_tab_btn.setFixedSize(28, 28)
        self.new_tab_btn.clicked.connect(lambda: self.add_tab("safarium://newtab"))

        tab_bar_row = QHBoxLayout()
        tab_bar_row.setContentsMargins(8, 4, 8, 0)
        tab_bar_row.setSpacing(0)
        tab_bar_row.addWidget(self.tab_bar)
        tab_bar_row.addWidget(self.new_tab_btn)
        tab_bar_row.addStretch()

        # --- نوار آدرس ---
        self.back_btn = QPushButton("◀")
        self.forward_btn = QPushButton("▶")
        self.reload_btn = QPushButton("⟳")

        self.address = QLineEdit()
        self.address.setPlaceholderText("جستجو در حالت ناشناس...")
        self.address.returnPressed.connect(self.navigate_current)

        address_bar = QHBoxLayout()
        address_bar.setContentsMargins(8, 4, 8, 4)
        address_bar.setSpacing(4)
        address_bar.addWidget(self.back_btn)
        address_bar.addWidget(self.forward_btn)
        address_bar.addWidget(self.reload_btn)
        address_bar.addWidget(self.address, 1)

        # --- نوار پیشرفت ---
        self.progress = QProgressBar()
        self.progress.setRange(0, 100)
        self.progress.setTextVisible(False)
        self.progress.hide()

        # --- محتوای تب‌ها ---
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
        self.status_label = QLabel("حالت ناشناس — هیچ داده‌ای ذخیره نمی‌شود")
        self.status.addWidget(self.status_label)

        self.back_btn.clicked.connect(self._back)
        self.forward_btn.clicked.connect(self._forward)
        self.reload_btn.clicked.connect(self._reload)

        self._apply_incognito_theme()
        self._setup_shortcuts()

        self.add_tab("safarium://newtab")

    def _apply_incognito_theme(self):
        qss = """
        QMainWindow, QWidget {
            background-color: #171317;
            color: #fff1f7;
            font-family: 'Segoe UI', 'Tahoma', sans-serif;
        }
        QLineEdit {
            background-color: #261d25;
            color: #fff1f7;
            border: 1px solid #573449;
            border-radius: 16px;
            padding: 6px 14px;
            selection-background-color: #ff3d91;
        }
        QLineEdit:focus { border: 1px solid #ff3d91; }
        QPushButton {
            background-color: #261d25;
            color: #fff1f7;
            border: 1px solid #573449;
            border-radius: 14px;
            padding: 6px 12px;
            min-width: 32px;
        }
        QPushButton:hover { background-color: #3a2634; border-color: #ff3d91; }
        QPushButton:pressed { background-color: #ff3d91; color: #171317; }
        QTabBar::tab {
            background-color: #211921;
            color: #c69bad;
            padding: 8px 18px;
            margin-right: 2px;
            border-top-left-radius: 8px;
            border-top-right-radius: 8px;
            min-width: 80px;
        }
        QTabBar::tab:selected {
            background-color: #432638;
            color: #ffffff;
            border-bottom: 2px solid #ff3d91;
        }
        QTabBar::tab:hover:!selected { background-color: #30212c; }
        QProgressBar { background-color: #261d25; border: none; border-radius: 2px; max-height: 4px; }
        QProgressBar::chunk { background-color: #ff3d91; border-radius: 2px; }
        QStatusBar { background-color: #211921; color: #f2a9c9; border-top: 1px solid #573449; }
        """
        self.setStyleSheet(qss)

    def _build_newtab_html(self) -> str:
        colors = dict(THEME_COLORS["midnight"])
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
        return NEWTAB_TEMPLATE.format(engine="google", **colors)

    def _setup_shortcuts(self):
        actions = [
            ("Ctrl+T", lambda: self.add_tab("safarium://newtab")),
            ("Ctrl+W", lambda: self.close_tab(self.tab_bar.currentIndex())),
            ("Ctrl+L", lambda: (self.address.setFocus(), self.address.selectAll())),
            ("Ctrl+R", self._reload),
            ("F5", self._reload),
            ("Alt+Left", self._back),
            ("Alt+Right", self._forward),
            ("F11", self._toggle_fullscreen),
        ]
        for seq, slot in actions:
            act = QAction(self)
            act.setShortcut(QKeySequence(seq))
            act.triggered.connect(slot)
            self.addAction(act)

    # ---------- تب‌ها ----------
    def current_view(self):
        return self.tabs.currentWidget()

    def add_tab(self, url="safarium://newtab", switch=True):
        view = QWebEngineView()
        page = QWebEnginePage(self.profile, view)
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

        return view

    def close_tab(self, index):
        view = self.tabs.widget(index)
        if self.tabs.count() <= 1:
            if view:
                view.setHtml(self._build_newtab_html())
            return
        self.tabs.removeWidget(view)
        self.tab_bar.removeTab(index)
        if view:
            view.deleteLater()

    def on_tab_changed(self, index):
        if index < 0:
            return
        self.tabs.setCurrentIndex(index)
        view = self.tabs.currentWidget()
        if view:
            if view.url().toString().startswith("data:text/html"):
                self.address.setText("")
            else:
                self.address.setText(view.url().toString())

    # ---------- UI ----------
    def on_title_changed(self, view, title):
        idx = self.tabs.indexOf(view)
        if idx >= 0:
            self.tab_bar.setTabText(idx, title[:30] if title else "بدون عنوان")

    def on_url_changed(self, view, url):
        if view is self.current_view():
            if url.toString().startswith("data:text/html"):
                self.address.setText("")
            else:
                self.address.setText(url.toString())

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
            self.status_label.setText("حالت ناشناس — بارگذاری کامل شد" if ok else "بارگذاری ناموفق")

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

    def _toggle_fullscreen(self):
        if self.isFullScreen():
            self.showNormal()
        else:
            self.showFullScreen()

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
                template = SEARCH_ENGINES.get("google")
                text = template.format(text)
        view.setUrl(QUrl(text))

    def closeEvent(self, event):
        super().closeEvent(event)