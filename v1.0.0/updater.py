import json
import os
import subprocess
import tempfile
import urllib.request
from pathlib import Path

from PyQt6.QtCore import QThread, pyqtSignal
from PyQt6.QtWidgets import QMessageBox, QProgressDialog, QApplication

GITHUB_REPO = "alisafari1392sz-sys/safarium"
LATEST_RELEASE_API = f"https://api.github.com/repos/{GITHUB_REPO}/releases/latest"


class Version:
    """مقایسه نسخه: 1.0.0 → (1, 0, 0)"""
    def __init__(self, version_str: str):
        self.raw = version_str.strip().lstrip("v")
        try:
            self.parts = tuple(int(x) for x in self.raw.split("."))
        except Exception:
            self.parts = (0, 0, 0)

    def __lt__(self, other):
        return self.parts < other.parts

    def __gt__(self, other):
        return self.parts > other.parts

    def __eq__(self, other):
        return self.parts == other.parts

    def __str__(self):
        return self.raw


class UpdateChecker(QThread):
    finished = pyqtSignal(dict)
    failed = pyqtSignal(str)

    def run(self):
        try:
            req = urllib.request.Request(
                LATEST_RELEASE_API,
                headers={"User-Agent": "Safarium-Updater/1.0"}
            )
            with urllib.request.urlopen(req, timeout=10) as resp:
                data = json.loads(resp.read().decode("utf-8"))

            tag = data.get("tag_name", "")
            assets = data.get("assets", [])
            download_url = None
            for asset in assets:
                if asset.get("name", "").lower().endswith(".exe"):
                    download_url = asset.get("browser_download_url")
                    break

            self.finished.emit({
                "tag": tag,
                "url": download_url,
                "notes": data.get("body", "")[:500],
                "html_url": data.get("html_url", ""),
            })
        except Exception as e:
            self.failed.emit(str(e))


class DownloadThread(QThread):
    progress = pyqtSignal(int, int)
    finished = pyqtSignal(str)
    failed = pyqtSignal(str)

    def __init__(self, url: str, dest: str):
        super().__init__()
        self.url = url
        self.dest = dest

    def run(self):
        try:
            req = urllib.request.Request(
                self.url,
                headers={"User-Agent": "Safarium-Updater/1.0"}
            )
            with urllib.request.urlopen(req, timeout=30) as resp:
                total = int(resp.headers.get("Content-Length", 0))
                received = 0
                with open(self.dest, "wb") as f:
                    while True:
                        chunk = resp.read(65536)
                        if not chunk:
                            break
                        f.write(chunk)
                        received += len(chunk)
                        self.progress.emit(received, total)
            self.finished.emit(self.dest)
        except Exception as e:
            self.failed.emit(str(e))


def check_for_updates_blocking(current_version: str, silent: bool = True) -> bool:
    """
    بررسی آپدیت به صورت blocking (بدون نیاز به BrowserWindow).
    - current_version: نسخه فعلی (مثلاً "1.0.0")
    - silent: اگر True بود، در صورت نبود آپدیت پیامی نشان نده
    - خروجی: True اگر آپدیت شروع شد (برنامه باید بسته شود)، False در غیر این صورت
    """
    app = QApplication.instance()

    checker = UpdateChecker()
    result = {"data": None, "error": None}

    def on_finished(data):
        result["data"] = data
        checker.quit()

    def on_failed(err):
        result["error"] = err
        checker.quit()

    checker.finished.connect(on_finished)
    checker.failed.connect(on_failed)
    checker.start()
    checker.wait(15000)  # حداکثر 15 ثانیه

    if result["error"]:
        if not silent:
            QMessageBox.warning(
                None, "خطا در بررسی آپدیت",
                f"بررسی آپدیت ناموفق بود:\n{result['error']}"
            )
        return False

    data = result["data"]
    if not data:
        return False

    tag = data.get("tag", "")
    if not tag:
        if not silent:
            QMessageBox.information(None, "آپدیت", "نسخه جدیدی یافت نشد.")
        return False

    remote = Version(tag)
    local = Version(current_version)

    if remote <= local:
        if not silent:
            QMessageBox.information(
                None, "آپدیت",
                f"شما از آخرین نسخه ({current_version}) استفاده می‌کنید."
            )
        return False

    # آپدیت موجود است
    url = data.get("url")
    notes = data.get("notes", "")
    html_url = data.get("html_url", "")

    msg = (
        f"نسخه جدید {tag} موجود است!\n"
        f"نسخه فعلی شما: {current_version}\n\n"
    )
    if notes:
        msg += f"تغییرات:\n{notes}\n\n"
    msg += "آیا می‌خواهید آپدیت را دانلود و نصب کنید؟"

    reply = QMessageBox.question(
        None, "آپدیت موجود است", msg,
        QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        QMessageBox.StandardButton.Yes,
    )

    if reply != QMessageBox.StandardButton.Yes:
        return False

    if not url:
        QMessageBox.warning(
            None, "خطا",
            "لینک دانلود نصب‌کننده در Release پیدا نشد.\n"
            f"لطفاً دستی از {html_url} دانلود کنید."
        )
        return False

    return _download_and_install_blocking(url)


def _download_and_install_blocking(url: str) -> bool:
    temp_dir = tempfile.mkdtemp(prefix="safarium_update_")
    dest = os.path.join(temp_dir, "Safarium-Setup.exe")

    progress = QProgressDialog("در حال دانلود آپدیت...", "لغو", 0, 100)
    progress.setWindowTitle("آپدیت Safarium")
    progress.setMinimumDuration(0)
    progress.setValue(0)

    downloader = DownloadThread(url, dest)
    result = {"path": None, "error": None}

    def on_progress(received, total):
        if total > 0:
            pct = int(received * 100 / total)
            progress.setValue(pct)
            progress.setLabelText(
                f"در حال دانلود... {received / 1024**2:.1f} / {total / 1024**2:.1f} MB"
            )
        else:
            progress.setLabelText(f"در حال دانلود... {received / 1024**2:.1f} MB")

    def on_finished(path):
        result["path"] = path
        downloader.quit()

    def on_failed(err):
        result["error"] = err
        downloader.quit()

    downloader.progress.connect(on_progress)
    downloader.finished.connect(on_finished)
    downloader.failed.connect(on_failed)
    downloader.start()

    # منتظر اتمام دانلود
    while downloader.isRunning():
        QApplication.processEvents()

    progress.close()

    if result["error"]:
        QMessageBox.critical(None, "خطا در دانلود", f"دانلود آپدیت ناموفق بود:\n{result['error']}")
        return False

    if not result["path"]:
        return False

    reply = QMessageBox.question(
        None, "دانلود کامل شد",
        "آپدیت دانلود شد. آیا می‌خواهید نصب را شروع کنید؟\n"
        "برنامه بسته می‌شود و نصب‌کننده اجرا می‌شود.",
        QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
    )

    if reply != QMessageBox.StandardButton.Yes:
        QMessageBox.information(
            None, "لغو",
            f"نصب‌کننده در این مسیر ذخیره شد:\n{result['path']}"
        )
        return False

    try:
        subprocess.Popen([result["path"]])
        return True
    except Exception as e:
        QMessageBox.critical(None, "خطا", f"اجرای نصب‌کننده ناموفق بود:\n{e}")
        return False