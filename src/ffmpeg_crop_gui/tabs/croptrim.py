from __future__ import annotations

from typing import TYPE_CHECKING

lazy from PySide6.QtWidgets import QFormLayout, QGroupBox, QHBoxLayout, QLabel, QSpinBox, QVBoxLayout, QWidget

from ffmpeg_crop_gui.core import common
lazy from ffmpeg_crop_gui.core import gui_vars

if TYPE_CHECKING:
    from ffmpeg_crop_gui.main import GUI


class CropTrim(QWidget):
    def __init__(self, parent: GUI, processing_settings: gui_vars.ProcessingSettings, current_file_settings: gui_vars.CurrentFileSettings) -> None:
        super().__init__()
        self.processing_settings = processing_settings
        self.current_file_settings = current_file_settings
        self.controller = parent
        self._spinboxes: dict[tuple[str, str], QSpinBox] = {}
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 14, 14, 14)

        self.crop_group = QGroupBox("Crop")
        self.crop_group.setCheckable(True)
        self.crop_group.toggled.connect(self._toggle_crop_enabled)
        crop_layout = QFormLayout(self.crop_group)
        crop_layout.addRow("Top-left corner (X / Y)", self._spin_pair("crop", "left_top_x", "left_top_y"))
        crop_layout.addRow("Box dimensions (width / height)", self._spin_pair("crop", "width", "height"))
        common.ToolTip(
            self.crop_group,
            "Crop the video using the values below. The crop is only applied if the values differ from the original video.",
        )
        layout.addWidget(self.crop_group)

        self.trim_group = QGroupBox("Trim")
        self.trim_group.setCheckable(True)
        self.trim_group.toggled.connect(self._toggle_trim_enabled)
        trim_layout = QFormLayout(self.trim_group)
        trim_layout.addRow("Start (HH : MM : SS . MS)", self._time_fields("start"))
        trim_layout.addRow("End (HH : MM : SS . MS)", self._time_fields("end"))
        common.ToolTip(
            self.trim_group,
            "Trim the video using the timestamps below. Trimming is only applied if the timestamps differ from the original.",
        )
        layout.addWidget(self.trim_group)
        layout.addStretch(1)
        self.sync_controls()

    def _toggle_crop_enabled(self, enabled: bool) -> None:
        self.current_file_settings.crop.enabled = enabled

    def _toggle_trim_enabled(self, enabled: bool) -> None:
        self.current_file_settings.trim.enabled = enabled

    def _spin_pair(self, section: str, first: str, second: str) -> QWidget:
        row = QWidget()
        row_layout = QHBoxLayout(row)
        row_layout.setContentsMargins(0, 0, 0, 0)
        row_layout.addWidget(self._spinbox(section, first, 0, 50000))
        row_layout.addWidget(self._spinbox(section, second, 0, 50000))
        return row

    def _time_fields(self, which: str) -> QWidget:
        row = QWidget()
        row_layout = QHBoxLayout(row)
        row_layout.setContentsMargins(0, 0, 0, 0)
        for index, (suffix, maximum) in enumerate((("hh", 99), ("mm", 59), ("ss", 59), ("ms", 999))):
            if index:
                row_layout.addWidget(self._separator("." if index == 3 else ":"))
            key = f"{suffix}_{which}"
            row_layout.addWidget(self._spinbox("trim", key, 0, maximum))
        row_layout.addStretch(1)
        return row

    @staticmethod
    def _separator(text: str) -> QWidget:
        return QLabel(text)

    def _spinbox(self, section: str, key: str, minimum: int, maximum: int) -> QSpinBox:
        box = QSpinBox()
        box.setRange(minimum, maximum)
        box.setKeyboardTracking(False)
        box.valueChanged.connect(lambda value: setattr(getattr(self.current_file_settings, section), key, value))
        self._spinboxes[(section, key)] = box
        return box

    def sync_controls(self) -> None:
        self.crop_group.setChecked(self.current_file_settings.crop.enabled)
        self.trim_group.setChecked(self.current_file_settings.trim.enabled)
        for (section, key), box in self._spinboxes.items():
            settings = getattr(self.current_file_settings, section)
            box.setValue(getattr(settings, key))
