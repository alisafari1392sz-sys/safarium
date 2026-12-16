from PyQt6.QtWidgets import QSplashScreen
from PyQt6.QtGui import QPixmap, QPainter, QColor, QFont
from PyQt6.QtCore import Qt, QRect


class SplashScreen(QSplashScreen):
    def __init__(self, width=480, height=280):
        pixmap = QPixmap(width, height)
        pixmap.fill(QColor(24, 24, 28))
        super().__init__(pixmap)

        self._width = width
        self._height = height
        self._progress = 0
        self._message = "در حال راه‌اندازی..."

    def set_progress(self, value: int, message: str = None):
        self._progress = max(0, min(100, value))
        if message:
            self._message = message
        self.repaint()

    def drawContents(self, painter: QPainter):
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        # عنوان
        painter.setPen(QColor(230, 230, 235))
        painter.setFont(QFont("Segoe UI", 20, QFont.Weight.Bold))
        painter.drawText(
            QRect(0, 30, self._width, 50),
            Qt.AlignmentFlag.AlignCenter,
            "Safarium"
        )

        # پیام وضعیت
        painter.setPen(QColor(160, 160, 170))
        painter.setFont(QFont("Segoe UI", 11))
        painter.drawText(
            QRect(0, self._height - 95, self._width, 30),
            Qt.AlignmentFlag.AlignCenter,
            self._message
        )

        # نوار پیشرفت پس‌زمینه
        bar_x, bar_y = 40, self._height - 55
        bar_w, bar_h = self._width - 80, 10

        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(60, 60, 70))
        painter.drawRoundedRect(bar_x, bar_y, bar_w, bar_h, 5, 5)

        # نوار پیشرفت پر شده
        filled_w = int(bar_w * self._progress / 100)
        if filled_w > 0:
            painter.setBrush(QColor(90, 160, 255))
            painter.drawRoundedRect(bar_x, bar_y, filled_w, bar_h, 5, 5)

        # درصد
        painter.setPen(QColor(200, 200, 210))
        painter.setFont(QFont("Segoe UI", 9))
        painter.drawText(
            QRect(0, self._height - 35, self._width, 25),
            Qt.AlignmentFlag.AlignCenter,
            f"{self._progress}%"
        )