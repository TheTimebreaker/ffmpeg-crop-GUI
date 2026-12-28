from __future__ import annotations

lazy import subprocess
lazy from collections.abc import Callable
lazy from pathlib import Path
lazy from typing import TYPE_CHECKING, override

lazy from PySide6.QtCore import Qt
lazy from PySide6.QtGui import QMouseEvent
lazy from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDoubleSpinBox,
    QFileDialog,
    QFormLayout,
    QFrame,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from ffmpeg_crop_gui.core import common, encoders, encoders_gui, gui_vars
lazy from ffmpeg_crop_gui.core import media_info

if TYPE_CHECKING:
    from ffmpeg_crop_gui.main import GUI


class DoubleClickLabel(QLabel):
    def __init__(self, callback: Callable[[], None]) -> None:
        super().__init__()
        self._callback = callback

    @override
    def mouseDoubleClickEvent(self, event: QMouseEvent) -> None:
        self._callback()
        super().mouseDoubleClickEvent(event)


class InOut(QWidget):
    def __init__(self, parent: GUI, processing_settings: gui_vars.ProcessingSettings, current_file_settings: gui_vars.CurrentFileSettings) -> None:
        super().__init__()
        self.controller = parent
        self.processing_settings = processing_settings
        self.current_file_settings = current_file_settings

        self.video_encoder_widgets: dict[encoders.VideoEncoderEnum, encoders_gui.EncoderGUI | type[encoders_gui.EncoderGUI]] = {
            encoders.VideoEncoderEnum.GIF: encoders_gui.GifGUI,
            encoders.VideoEncoderEnum.LIBX264: encoders_gui.Libx264GUI,
            encoders.VideoEncoderEnum.LIBX265: encoders_gui.Libx265GUI,
            encoders.VideoEncoderEnum.LIBWEBP: encoders_gui.LibwebpGUI,
            encoders.VideoEncoderEnum.LIBJXL: encoders_gui.LibjxlGUI,
        }
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 14, 14, 14)

        source_group = QGroupBox("Source file")
        source_layout = QHBoxLayout(source_group)
        self.file_label = DoubleClickLabel(self.set_file_dialogue)
        self.file_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.file_label.setWordWrap(True)
        self.file_label.setMinimumHeight(44)
        self.file_label.setStyleSheet("QLabel { padding: 8px; border: 1px solid palette(mid); border-radius: 4px; }")
        self.browse_button = self._button("Browse…", self.set_file_dialogue)
        source_layout.addWidget(self.file_label, 1)
        source_layout.addWidget(self.browse_button)
        layout.addWidget(source_group)

        source_separator = QFrame()
        source_separator.setFrameShape(QFrame.Shape.HLine)
        source_separator.setFrameShadow(QFrame.Shadow.Sunken)
        layout.addWidget(source_separator)

        self.audio_encoder_group = QGroupBox("Audio encoder")
        audio_encoder_layout = QFormLayout(self.audio_encoder_group)
        self.normalize_audio = QCheckBox("Automatically normalize audio")
        self.normalize_audio.toggled.connect(self._toggle_normalize_audio_enabled)
        audio_encoder_layout.addRow("", self.normalize_audio)

        normalue_value_wrapper = QHBoxLayout()
        self.normalize_value_label = QLabel("Normalize to this value (n dBFS)")
        normalue_value_wrapper.addWidget(self.normalize_value_label)
        self.normalize_value = QDoubleSpinBox(
            decimals=1,
            maximum=0,
            minimum=-100,
            singleStep=0.1,
            value=self.processing_settings.audio.normalize_value_dbfs,
        )
        self.normalize_value.valueChanged.connect(lambda value: self._update_audio_normalize_value(value))
        normalue_value_wrapper.addWidget(self.normalize_value, 1)
        audio_encoder_layout.addRow("", normalue_value_wrapper)

        layout.addWidget(self.audio_encoder_group)

        separator = QFrame()
        separator.setFrameShape(QFrame.Shape.HLine)
        separator.setFrameShadow(QFrame.Shadow.Sunken)
        layout.addWidget(separator)

        self.video_encoder_group = QGroupBox("Video encoder")
        video_encoder_layout = QVBoxLayout(self.video_encoder_group)
        video_encoder_settings = QWidget()
        video_encoder_form = QFormLayout(video_encoder_settings)
        self.force_reencoding = QCheckBox("Force reencoding")
        self.force_reencoding.toggled.connect(self._toggle_force_reencoding_enabled)
        video_encoder_form.addRow("Re-encode", self.force_reencoding)
        common.ToolTip(
            self.force_reencoding,
            "Video is copied when possible and only re-encoded when required. Cropping and trimming require re-encoding.",
        )

        self.encoder = QComboBox()
        self.encoder.addItems(list(encoders.VideoEncoderEnum))
        self.encoder.currentTextChanged.connect(self._select_encoder)
        video_encoder_form.addRow("Codec", self.encoder)
        video_encoder_layout.addWidget(video_encoder_settings)
        self.video_encoder_stack = QStackedWidget()
        video_encoder_layout.addWidget(self.video_encoder_stack)
        layout.addWidget(self.video_encoder_group)

        layout.addStretch(1)
        self.sync_controls()

    @staticmethod
    def _button(text: str, callback: Callable[..., None]) -> QPushButton:
        button = QPushButton(text)
        button.clicked.connect(callback)
        return button

    def _toggle_force_reencoding_enabled(self, enabled: bool) -> None:
        self.processing_settings.video.force_reencoding = enabled

    def _toggle_normalize_audio_enabled(self, enabled: bool) -> None:
        self.processing_settings.audio.normalize = enabled

    def _update_audio_normalize_value(self, value: float) -> None:
        value_rounded = round(value, 1)
        self.processing_settings.audio.normalize_value_dbfs = value_rounded

    def _select_encoder(self, text: str) -> None:
        encoder = encoders.VideoEncoderEnum(text)
        self.processing_settings.video.selected_encoder = encoder
        self.update_codec_frames()

    def update_codec_frames(self) -> None:
        selected = self.processing_settings.video.selected_encoder
        widget = self.video_encoder_widgets[selected]
        if isinstance(widget, type):
            widget = widget(processing_settings=self.processing_settings)
            self.video_encoder_widgets[selected] = widget
            self.video_encoder_stack.addWidget(widget)
        self.video_encoder_stack.setCurrentWidget(widget)

    def sync_controls(self) -> None:
        path = self.processing_settings.file
        self.file_label.setText(str(path) if path else "Double-click or drop a video file here")
        self.normalize_audio.setChecked(self.processing_settings.audio.normalize)
        self.normalize_audio.setEnabled(not self.controller.no_audio)
        self.normalize_value.setEnabled(not self.controller.no_audio)
        self.normalize_value_label.setEnabled(not self.controller.no_audio)
        if self.controller.no_audio:
            common.ToolTip(self.audio_encoder_group, "This section is disabled, because the input video was found to have no audio.")
        else:
            self.audio_encoder_group.setToolTip("")
        self.force_reencoding.setChecked(self.processing_settings.video.force_reencoding)
        self.encoder.setCurrentText(self.processing_settings.video.selected_encoder)
        self.update_codec_frames()

    def set_file_dialogue(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "Select video file", "", "Video files (*)")
        if path:
            self.set_file(path)

    def set_file(self, path: str | Path) -> None:
        if isinstance(path, str):
            path = Path(path).resolve()
        if not path.is_file():
            QMessageBox.critical(self, "Unable to locate file", "Somehow, the path you provided does not point to a file. Try again.")

        try:
            video = media_info.get_video_info(path)
        except (OSError, subprocess.SubprocessError, ValueError, KeyError, IndexError) as error:
            QMessageBox.critical(self, "Unable to read video", str(error))
            return

        self.controller._reset_to_defaults()
        self.controller.max_volume = video.max_volume
        self.controller.no_audio = not bool(video.max_volume)
        self.processing_settings.file = path
        duration = video.duration
        if duration.hh is None or duration.mm is None or duration.ss is None or duration.ms is None:
            QMessageBox.critical(self, "Unable to read video", "The video duration could not be determined.")
            return
        for key, value in (
            ("width", video.width),
            ("height", video.height),
            ("original_width", video.width),
            ("original_height", video.height),
            ("left_top_x", 0),
            ("left_top_y", 0),
            ("original_left_top_x", 0),
            ("original_left_top_y", 0),
        ):
            setattr(self.current_file_settings.crop, key, value)

        for key, value in (
            ("hh_start", 0),
            ("mm_start", 0),
            ("ss_start", 0),
            ("ms_start", 0),
            ("hh_end", duration.hh),
            ("mm_end", duration.mm),
            ("ss_end", duration.ss),
            ("ms_end", duration.ms),
            ("original_hh_end", duration.hh),
            ("original_mm_end", duration.mm),
            ("original_ss_end", duration.ss),
            ("original_ms_end", duration.ms),
        ):
            setattr(self.current_file_settings.trim, key, value)
        self.controller.sync_controls()
