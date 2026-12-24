import sys
import traceback
import datetime
from pathlib import Path
from PyQt6.QtWidgets import QMessageBox
from PyQt6.QtCore import QStandardPaths

SUPPORT_EMAIL = "alisafari1392sz@gmail.com"
CRASH_DIR = Path(QStandardPaths.writableLocation(
    QStandardPaths.StandardLocation.AppDataLocation
)) / "Safarium" / "crashes"
CRASH_DIR.mkdir(parents=True, exist_ok=True)


def install_crash_handler():
    def _handler(exc_type, exc_value, exc_tb):
        crash_id = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
        tb_text = "".join(traceback.format_exception(exc_type, exc_value, exc_tb))

        crash_file = CRASH_DIR / f"crash_{crash_id}.log"
        try:
            crash_file.write_text(
                f"Safarium Crash Report\n"
                f"ID: {crash_id}\n"
                f"Time: {datetime.datetime.now().isoformat()}\n"
                f"Python: {sys.version}\n"
                f"Platform: {sys.platform}\n"
                f"\n--- Traceback ---\n{tb_text}\n",
                encoding="utf-8"
            )
        except Exception:
            pass

        msg = (
            f"متأسفانه Safarium با خطا مواجه شد.\n\n"
            f"کد خطا: {crash_id}\n"
            f"فایل گزارش: {crash_file}\n\n"
            f"لطفاً این کد را به پشتیبانی ارسال کنید:\n"
            f"{SUPPORT_EMAIL}\n\n"
            f"جزئیات خطا:\n{exc_type.__name__}: {exc_value}"
        )
        try:
            QMessageBox.critical(None, "خطای Safarium", msg)
        except Exception:
            print(msg, file=sys.stderr)

        sys.exit(1)

    sys.excepthook = _handler