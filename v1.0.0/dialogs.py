from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QFormLayout,
    QComboBox, QLabel, QDialogButtonBox, QLineEdit,
    QPushButton, QSpinBox, QCheckBox, QFileDialog
)


class DeviceDialog(QDialog):
    def __init__(self, kind: str, devices: list, parent=None):
        super().__init__(parent)
        self.kind = kind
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


class SettingsDialog(QDialog):
    def __init__(self, settings, parent=None):
        super().__init__(parent)
        self.settings = settings
        self.setWindowTitle("تنظیمات Safarium")
        self.setMinimumWidth(460)

        layout = QFormLayout(self)

        from constants import SEARCH_ENGINES
        from browser import THEMES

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

        self.bg_edit = QLineEdit(settings.get("background_image", ""))
        layout.addRow("پس‌زمینه (تصویر):", self.bg_edit)

        bg_btn = QPushButton("انتخاب از گالری...")
        bg_btn.clicked.connect(self._pick_background)
        layout.addRow("", bg_btn)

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

    def _pick_background(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "انتخاب تصویر پس‌زمینه", "",
            "Images (*.png *.jpg *.jpeg *.bmp *.gif)"
        )
        if path:
            self.bg_edit.setText(path)

    def get_values(self):
        return {
            "theme": self.theme_combo.currentData(),
            "homepage": self.home_edit.text().strip() or "safarium://newtab",
            "search_engine": self.search_combo.currentText(),
            "font_size": self.font_spin.value(),
            "download_dir": self.download_edit.text().strip(),
            "background_image": self.bg_edit.text().strip(),
            "block_ads": self.block_check.isChecked(),
            "save_passwords": self.save_pass_check.isChecked(),
        }