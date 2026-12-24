import sys

import PyQt6.QtWebEngineWidgets  # noqa: F401

from PyQt6.QtWidgets import QApplication
from PyQt6.QtGui import QIcon

from crash_handler import install_crash_handler
from splash import SplashScreen
from updater import check_for_updates_blocking

APP_VERSION = "0.0.1"


def main():
    install_crash_handler()

    app = QApplication(sys.argv)
    app.setApplicationName("Safarium")
    app.setApplicationVersion(APP_VERSION)
    app.setOrganizationName("Safarium")
    app.setWindowIcon(QIcon("icon.ico"))

    # ⚡ بررسی آپدیت قبل از ساخت پنجره اصلی
    # اگر آپدیت نصب شد، برنامه بسته می‌شود
    if check_for_updates_blocking(APP_VERSION, silent=True):
        sys.exit(0)

    splash = SplashScreen()
    splash.show()
    app.processEvents()

    splash.set_progress(20, "Safarium در حال بارگذاری...")
    app.processEvents()

    from PyQt6.QtWidgets import QMenu
    _m = QMenu()
    _m.show()
    _m.hide()
    app.processEvents()

    splash.set_progress(50, "راه‌اندازی موتور رندر...")
    app.processEvents()

    from PyQt6.QtWebEngineCore import QWebEngineProfile
    _profile = QWebEngineProfile.defaultProfile()
    app.processEvents()

    splash.set_progress(80, "ساخت پنجره مرورگر...")
    app.processEvents()

    if "--incognito" in sys.argv:
        from incognito import IncognitoBrowserWindow
        window = IncognitoBrowserWindow()
    else:
        from browser import BrowserWindow
        window = BrowserWindow()

    splash.set_progress(100, "آماده!")
    app.processEvents()

    window.show()
    splash.finish(window)
    sys.exit(app.exec())


if __name__ == "__main__":
    main()