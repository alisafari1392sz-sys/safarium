import sys

# ⚠️ حیاتی: QtWebEngineWidgets باید قبل از QApplication import شود
import PyQt6.QtWebEngineWidgets  # noqa: F401

from PyQt6.QtWidgets import QApplication
from PyQt6.QtGui import QIcon

from splash import SplashScreen


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("Safarium")
    app.setOrganizationName("Safarium")
    app.setWindowIcon(QIcon("icon.ico"))

    # صفحه راه‌انداز
    splash = SplashScreen()
    splash.show()
    app.processEvents()

    splash.set_progress(20, "Safarium در حال بارگذاری...")
    app.processEvents()

    # پیش‌گرم کردن Qt (منابع تم/فونت)
    from PyQt6.QtWidgets import QMenu
    _m = QMenu()
    _m.show()
    _m.hide()
    app.processEvents()

    splash.set_progress(50, "راه‌اندازی موتور رندر...")
    app.processEvents()

    # مقداردهی اولیه WebEngine (فرآیند Chromium در پس‌زمینه)
    from PyQt6.QtWebEngineCore import QWebEngineProfile
    _profile = QWebEngineProfile.defaultProfile()
    app.processEvents()

    splash.set_progress(80, "ساخت پنجره مرورگر...")
    app.processEvents()

    # ساخت پنجره اصلی
    from browser import BrowserWindow
    window = BrowserWindow()

    splash.set_progress(100, "آماده!")
    app.processEvents()

    # نمایش پنجره و بستن splash
    window.show()
    splash.finish(window)

    sys.exit(app.exec())


if __name__ == "__main__":
    main()