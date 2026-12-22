lazy from annotated_types import Ge, Le
lazy from PySide6.QtCore import Qt
lazy from PySide6.QtWidgets import (
    QComboBox,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QSlider,
    QVBoxLayout,
    QWidget,
)

lazy from ffmpeg_crop_gui.core import common, encoders, gui_vars


class EncoderGUI(QWidget):
    def __init__(self, processing_settings: gui_vars.ProcessingSettings) -> None:  # noqa: ARG002
        super().__init__()
        self._layout = QVBoxLayout(self)


class Libx264GUI(EncoderGUI):
    def __init__(self, processing_settings: gui_vars.ProcessingSettings) -> None:
        super().__init__(processing_settings)

        self.processing_settings = processing_settings
        blank_fields = type(encoders.Libx264()).model_fields

        group = QGroupBox("libx264 options")
        form = QFormLayout(group)

        crf_slider = QSlider(Qt.Orientation.Horizontal)
        crf_field = blank_fields["crf"]
        ge = next((int(m.ge) for m in crf_field.metadata if isinstance(m, Ge)), None)  # type: ignore
        le = next((int(m.le) for m in crf_field.metadata if isinstance(m, Le)), None)  # type: ignore
        default = crf_field.default
        if ge is None or le is None:
            raise ValueError(f"No GE and/or LE found: {blank_fields}")
        crf_slider.setRange(ge, le)
        crf_slider.valueChanged.connect(
            lambda value: setattr(self.processing_settings.video.encoder_settings.libx264, "crf", value),
        )
        slider_value = QLabel()
        crf_slider.valueChanged.connect(lambda value, label=slider_value: label.setText(str(value)))
        crf_slider.setValue(self.processing_settings.video.encoder_settings.libx264.crf)
        slider_row = QWidget()
        slider_layout = QHBoxLayout(slider_row)
        slider_layout.setContentsMargins(0, 0, 0, 0)
        slider_layout.addWidget(crf_slider, 1)
        slider_layout.addWidget(slider_value)
        form.addRow("CRF", slider_row)
        common.ToolTip(
            crf_slider,
            (
                f"Constant Rate Factor: lower values mean higher quality and larger files. {ge} is lossless; "
                f"{le} is the lowest quality. Default is {default}."
            ),
        )

        preset = QComboBox()
        preset.addItems(list(encoders.Libx264265Presets))
        preset.currentTextChanged.connect(
            lambda value: setattr(self.processing_settings.video.encoder_settings.libx264, "preset", value),
        )
        preset.setCurrentText(self.processing_settings.video.encoder_settings.libx264.preset)
        form.addRow("Preset", preset)
        common.ToolTip(preset, f"Slower presets trade encoding time for better compression. The default is {blank_fields["preset"].default}.")

        tune = QComboBox()
        tune.addItems(list(encoders.Libx264Tune))
        tune.currentTextChanged.connect(
            lambda value: setattr(self.processing_settings.video.encoder_settings.libx264, "tune", value),
        )
        tune.setCurrentText(self.processing_settings.video.encoder_settings.libx264.tune)
        form.addRow("Tune", tune)
        common.ToolTip(
            tune,
            """film - use for high quality movie content; lowers deblocking
animation - good for cartoons; uses higher deblocking and more reference frames
grain - preserves the grain structure in old, grainy film material
stillimage - good for slideshow-like content
fastdecode - allows faster decoding by disabling certain filters
zerolatency - good for fast encoding and low-latency streaming
psnr - ignore this as it is only used for codec development
ssim - ignore this as it is only used for codec development """,
        )
        self._layout.addWidget(group)
        # TODO(TheTimebreaker): tune tooltip


class Libx265GUI(EncoderGUI):
    def __init__(self, processing_settings: gui_vars.ProcessingSettings) -> None:
        super().__init__(processing_settings)

        self.processing_settings = processing_settings
        blank_fields = type(encoders.Libx265()).model_fields

        group = QGroupBox("libx265 options")
        form = QFormLayout(group)

        crf_slider = QSlider(Qt.Orientation.Horizontal)
        crf_field = blank_fields["crf"]
        ge = next((int(m.ge) for m in crf_field.metadata if isinstance(m, Ge)), None)  # type: ignore
        le = next((int(m.le) for m in crf_field.metadata if isinstance(m, Le)), None)  # type: ignore
        default = crf_field.default
        if ge is None or le is None:
            raise ValueError(f"No GE and/or LE found: {blank_fields}")
        crf_slider.setRange(ge, le)
        crf_slider.valueChanged.connect(
            lambda value: setattr(self.processing_settings.video.encoder_settings.libx265, "crf", value),
        )
        slider_value = QLabel()
        crf_slider.valueChanged.connect(lambda value, label=slider_value: label.setText(str(value)))
        crf_slider.setValue(self.processing_settings.video.encoder_settings.libx265.crf)
        slider_row = QWidget()
        slider_layout = QHBoxLayout(slider_row)
        slider_layout.setContentsMargins(0, 0, 0, 0)
        slider_layout.addWidget(crf_slider, 1)
        slider_layout.addWidget(slider_value)
        form.addRow("CRF", slider_row)
        common.ToolTip(
            crf_slider,
            (
                f"Constant Rate Factor: lower values mean higher quality and larger files. {ge} is lossless; "
                f"{le} is the lowest quality. Default is {default}."
            ),
        )

        preset = QComboBox()
        preset.addItems(list(encoders.Libx264265Presets))
        preset.currentTextChanged.connect(
            lambda value: setattr(self.processing_settings.video.encoder_settings.libx265, "preset", value),
        )
        preset.setCurrentText(self.processing_settings.video.encoder_settings.libx265.preset)
        form.addRow("Preset", preset)
        common.ToolTip(preset, f"Slower presets trade encoding time for better compression. The default is {blank_fields["preset"].default}.")

        tune = QComboBox()
        tune.addItems(list(encoders.Libx265Tune))
        tune.currentTextChanged.connect(
            lambda value: setattr(self.processing_settings.video.encoder_settings.libx265, "tune", value),
        )
        tune.setCurrentText(self.processing_settings.video.encoder_settings.libx265.tune)
        form.addRow("Tune", tune)
        common.ToolTip(
            tune,
            """grain - preserves the grain structure in old, grainy film material
fastdecode - allows faster decoding by disabling certain filters
zerolatency - good for fast encoding and low-latency streaming
psnr - ignore this as it is only used for codec development
ssim - ignore this as it is only used for codec development """,
        )
        self._layout.addWidget(group)
        # TODO(TheTimebreaker): tune tooltip
