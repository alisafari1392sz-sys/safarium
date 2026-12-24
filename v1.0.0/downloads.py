from PyQt6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QProgressBar
from PyQt6.QtWebEngineCore import QWebEngineDownloadRequest


class DownloadBar(QWidget):
    """نوار دانلود با استایل Safarium — الهام‌گرفته از DiFri (MIT)"""

    def __init__(self, info: dict, download=None, parent=None):
        super().__init__(parent)
        self.info = info
        self.download = download
        self.setMaximumHeight(56)
        self.setMinimumWidth(260)

        self.name_label = QLabel(info.get("file", "نامشخص"))
        self.name_label.setStyleSheet("font-size: 12px; font-weight: 600;")
        self.size_label = QLabel("در حال دانلود...")
        self.size_label.setStyleSheet("font-size: 10px; color: #8b8fa8;")

        self.progress = QProgressBar()
        self.progress.setTextVisible(False)
        self.progress.setValue(0)

        self.pause_btn = QPushButton("❙❙")
        self.pause_btn.setFixedSize(22, 22)
        self.pause_btn.setToolTip("توقف")
        self.pause_btn.clicked.connect(self._toggle_pause)

        self.cancel_btn = QPushButton("✕")
        self.cancel_btn.setFixedSize(22, 22)
        self.cancel_btn.setToolTip("لغو")
        self.cancel_btn.clicked.connect(self._cancel)

        top = QHBoxLayout()
        top.setSpacing(6)
        top.addWidget(self.name_label)
        top.addStretch()
        top.addWidget(self.pause_btn)
        top.addWidget(self.cancel_btn)

        mid = QHBoxLayout()
        mid.setSpacing(6)
        mid.addWidget(self.size_label)
        mid.addWidget(self.progress, 1)

        vbox = QVBoxLayout(self)
        vbox.setContentsMargins(8, 6, 8, 6)
        vbox.setSpacing(4)
        vbox.addLayout(top)
        vbox.addLayout(mid)

        if download:
            download.receivedBytesChanged.connect(self._on_progress)
            download.stateChanged.connect(self._on_state)

    def _on_progress(self):
        if not self.download:
            return
        total = self.download.totalBytes()
        received = self.download.receivedBytes()
        self.info["total"] = total
        self.info["received"] = received
        if total > 0:
            pct = int(received * 100 / total)
            self.progress.setValue(pct)
            self.size_label.setText(
                f"{received / 1024**2:.1f} MB / {total / 1024**2:.1f} MB ({pct}%)"
            )
        else:
            self.size_label.setText(f"{received / 1024**2:.1f} MB")

    def _on_state(self):
        if not self.download:
            return
        state = self.download.state()
        if state == QWebEngineDownloadRequest.DownloadState.DownloadCompleted:
            self.info["state"] = "Completed"
            self.size_label.setText("تکمیل شد")
            self.pause_btn.hide()
            self.cancel_btn.hide()
            self.progress.setValue(100)
        elif state == QWebEngineDownloadRequest.DownloadState.DownloadCancelled:
            self.info["state"] = "Cancelled"
            self.size_label.setText("لغو شد")
            self.pause_btn.hide()
            self.cancel_btn.hide()
        elif state == QWebEngineDownloadRequest.DownloadState.DownloadInterrupted:
            self.info["state"] = "Interrupted"
            self.size_label.setText("خطا")
            self.pause_btn.hide()
            self.cancel_btn.hide()

    def _toggle_pause(self):
        if not self.download:
            return
        if self.pause_btn.text() == "❙❙":
            self.download.pause()
            self.pause_btn.setText("▶")
        else:
            self.download.resume()
            self.pause_btn.setText("❙❙")

    def _cancel(self):
        if self.download:
            self.download.cancel()