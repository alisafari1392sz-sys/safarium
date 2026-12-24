import json
import os
import re
from pathlib import Path

from PyQt6.QtWidgets import QFileDialog
from PyQt6.QtWebEngineCore import (
    QWebEnginePage, QWebEngineUrlRequestInterceptor
)
from PyQt6.QtWebChannel import QWebChannel
from PyQt6.QtCore import QObject, pyqtSlot, QStandardPaths

CONFIG_DIR = Path(QStandardPaths.writableLocation(
    QStandardPaths.StandardLocation.AppConfigLocation
)) / "Safarium"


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
        except Exception as e:
            print("permissionRequested connect FAILED:", e)

    def _on_permission_requested(self, permission):
        self._browser._handle_permission(permission)

    def createWindow(self, window_type):
        homepage = self._browser.settings.get("homepage", "safarium://newtab")
        return self._browser.add_tab(homepage, switch=True).page()

    def javaScriptConsoleMessage(self, level, message, line, source):
        print(f"JS: {message}")

    def chooseFiles(self, mode, old_files, accepted_mime_types):
        try:
            if mode == QWebEnginePage.FileSelectionMode.OpenMultipleFiles:
                paths, _ = QFileDialog.getOpenFileNames(
                    self._browser, "انتخاب فایل‌ها برای آپلود", ""
                )
            else:
                path, _ = QFileDialog.getOpenFileName(
                    self._browser, "انتخاب فایل برای آپلود", ""
                )
                paths = [path] if path else []
            return paths
        except Exception as e:
            print(f"chooseFiles error: {e}")
            return []