lazy from annotated_types import Ge, Le
lazy from PySide6.QtCore import Qt
lazy from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDoubleSpinBox,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QSlider,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

lazy from ffmpeg_crop_gui.core import common, encoders, gui_vars


class EncoderGUI(QWidget):
    def __init__(self, processing_settings: gui_vars.ProcessingSettings) -> None:  # noqa: ARG002
        super().__init__()
        self._layout = QVBoxLayout(self)


class GifGUI(EncoderGUI):
    def __init__(self, processing_settings: gui_vars.ProcessingSettings) -> None:
        super().__init__(processing_settings)

        self.processing_settings = processing_settings
        blank_fields = type(encoders.Gif()).model_fields

        group = QGroupBox("gif options")
        form = QFormLayout(group)

        gifflags_label = QLabel(text="Flags")
        gifflags_default = blank_fields["gifflags"].default
        gifflags = QSpinBox(minimum=0, maximum=3, value=gifflags_default)
        gifflags.valueChanged.connect(
            lambda value: setattr(self.processing_settings.video.encoder_settings.gif, "gifflags", value),
        )
        gifflags_description = common.generate_description(blank_fields, "gifflags", common.NODEFAULT)
        if gifflags_description:
            common.ToolTip(gifflags_label, gifflags_description)
            common.ToolTip(gifflags, gifflags_description)
        form.addRow(gifflags_label, gifflags)

        gifimage_label = QLabel(text="Gifimage flag")
        gifimage = QCheckBox()
        gifimage_default = blank_fields["gifimage"].default
        gifimage.setChecked(gifimage_default)
        gifimage.toggled.connect(
            lambda value: setattr(self.processing_settings.video.encoder_settings.gif, "gifimage", value),
        )
        gifimage_description = common.generate_description(blank_fields, "gifimage", gifimage_default)
        if gifimage_description:
            common.ToolTip(gifimage_label, gifimage_description)
            common.ToolTip(gifimage, gifimage_description)
        form.addRow(gifimage_label, gifimage)

        global_palette_label = QLabel(text="Use global palette")
        global_palette = QCheckBox()
        global_palette_default = blank_fields["global_palette"].default
        global_palette.setChecked(global_palette_default)
        global_palette.toggled.connect(
            lambda value: setattr(self.processing_settings.video.encoder_settings.gif, "global_palette", value),
        )
        global_palette_description = common.generate_description(blank_fields, "global_palette", global_palette_default)
        if global_palette_description:
            common.ToolTip(global_palette_label, global_palette_description)
            common.ToolTip(global_palette, global_palette_description)
        form.addRow(global_palette_label, global_palette)

        self._layout.addWidget(group)


class Libx264GUI(EncoderGUI):
    def __init__(self, processing_settings: gui_vars.ProcessingSettings) -> None:
        super().__init__(processing_settings)

        self.processing_settings = processing_settings
        blank_fields = type(encoders.Libx264()).model_fields

        group = QGroupBox("libx264 options")
        form = QFormLayout(group)

        crf_label = QLabel(text="CRF")
        crf_slider = QSlider(Qt.Orientation.Horizontal)
        crf_field = blank_fields["crf"]
        crf_default = crf_field.default
        ge = next((int(m.ge) for m in crf_field.metadata if isinstance(m, Ge)), None)  # type: ignore
        le = next((int(m.le) for m in crf_field.metadata if isinstance(m, Le)), None)  # type: ignore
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
        crf_description = common.generate_description(blank_fields, "crf", crf_default)
        if crf_description:
            common.ToolTip(slider_row, crf_description)
            common.ToolTip(crf_slider, crf_description)
        form.addRow(crf_label, slider_row)

        preset_label = QLabel("Preset")
        preset = QComboBox()
        preset_default = blank_fields["preset"].default
        preset.addItems(list(encoders.Libx264265Presets))
        preset.currentTextChanged.connect(
            lambda value: setattr(self.processing_settings.video.encoder_settings.libx264, "preset", value),
        )
        preset.setCurrentText(preset_default)
        preset_description = common.generate_description(blank_fields, "preset", preset_default)
        if preset_description:
            common.ToolTip(preset_label, preset_description)
            common.ToolTip(preset, preset_description)
        form.addRow(preset_label, preset)

        tune_label = QLabel("Tune")
        tune = QComboBox()
        tune_default = blank_fields["tune"].default
        tune.addItems(list(encoders.Libx264Tune))
        tune.currentTextChanged.connect(
            lambda value: setattr(self.processing_settings.video.encoder_settings.libx264, "tune", value),
        )
        tune.setCurrentText(tune_default)
        tune_description = common.generate_description(blank_fields, "tune", common.NODEFAULT)
        if tune_description:
            common.ToolTip(tune_label, tune_description)
            common.ToolTip(tune, tune_description)
        form.addRow(tune_label, tune)

        self._layout.addWidget(group)


class Libx265GUI(EncoderGUI):
    def __init__(self, processing_settings: gui_vars.ProcessingSettings) -> None:
        super().__init__(processing_settings)

        self.processing_settings = processing_settings
        blank_fields = type(encoders.Libx265()).model_fields

        group = QGroupBox("libx265 options")
        form = QFormLayout(group)

        crf_label = QLabel(text="CRF")
        crf_slider = QSlider(Qt.Orientation.Horizontal)
        crf_field = blank_fields["crf"]
        crf_default = crf_field.default
        ge = next((int(m.ge) for m in crf_field.metadata if isinstance(m, Ge)), None)  # type: ignore
        le = next((int(m.le) for m in crf_field.metadata if isinstance(m, Le)), None)  # type: ignore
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
        crf_description = common.generate_description(blank_fields, "crf", crf_default)
        if crf_description:
            common.ToolTip(slider_row, crf_description)
            common.ToolTip(crf_slider, crf_description)
        form.addRow(crf_label, slider_row)

        preset_label = QLabel("Preset")
        preset = QComboBox()
        preset_default = blank_fields["preset"].default
        preset.addItems(list(encoders.Libx264265Presets))
        preset.currentTextChanged.connect(
            lambda value: setattr(self.processing_settings.video.encoder_settings.libx265, "preset", value),
        )
        preset.setCurrentText(preset_default)
        preset_description = common.generate_description(blank_fields, "preset", preset_default)
        if preset_description:
            common.ToolTip(preset_label, preset_description)
            common.ToolTip(preset, preset_description)
        form.addRow(preset_label, preset)

        tune_label = QLabel("Tune")
        tune = QComboBox()
        tune_default = blank_fields["tune"].default
        tune.addItems(list(encoders.Libx265Tune))
        tune.currentTextChanged.connect(
            lambda value: setattr(self.processing_settings.video.encoder_settings.libx265, "tune", value),
        )
        tune.setCurrentText(tune_default)
        tune_description = common.generate_description(blank_fields, "tune", common.NODEFAULT)
        if tune_description:
            common.ToolTip(tune_label, tune_description)
            common.ToolTip(tune, tune_description)
        form.addRow(tune_label, tune)

        self._layout.addWidget(group)


class LibwebpGUI(EncoderGUI):
    def __init__(self, processing_settings: gui_vars.ProcessingSettings) -> None:
        super().__init__(processing_settings)

        self.processing_settings = processing_settings
        blank_fields = type(encoders.Libwebp()).model_fields

        group = QGroupBox("libwebp options")
        form = QFormLayout(group)

        lossless_label = QLabel(text="Lossless")
        lossless_default = blank_fields["lossless"].default
        lossless = QCheckBox()
        lossless.setChecked(lossless_default)
        lossless.toggled.connect(
            lambda value: setattr(self.processing_settings.video.encoder_settings.libwebp, "lossless", value),
        )
        lossless_description = common.generate_description(blank_fields, "lossless", lossless_default)
        if lossless_description:
            common.ToolTip(lossless_label, lossless_description)
            common.ToolTip(lossless, lossless_description)
        form.addRow(lossless_label, lossless)

        compression_level_label = QLabel("Compression level")
        compression_level_field = blank_fields["compression_level"]
        compression_level_default = compression_level_field.default
        ge = next((int(m.ge) for m in compression_level_field.metadata if isinstance(m, Ge)), None)  # type: ignore
        le = next((int(m.le) for m in compression_level_field.metadata if isinstance(m, Le)), None)  # type: ignore
        if ge is None or le is None:
            raise ValueError(f"No GE and/or LE found: {blank_fields}")
        compression_level = QSlider(Qt.Orientation.Horizontal)
        compression_level.setRange(ge, le)
        compression_level.valueChanged.connect(
            lambda value: setattr(self.processing_settings.video.encoder_settings.libwebp, "compression_level", value),
        )
        compression_value = QLabel()
        compression_level.valueChanged.connect(lambda value, label=compression_value: label.setText(str(value)))
        compression_level.setValue(compression_level_default)
        compression_row = QWidget()
        compression_layout = QHBoxLayout(compression_row)
        compression_layout.setContentsMargins(0, 0, 0, 0)
        compression_layout.addWidget(compression_level, 1)
        compression_layout.addWidget(compression_value)
        compression_level_description = common.generate_description(blank_fields, "compression_level", compression_level_default)
        if compression_level_description:
            common.ToolTip(compression_level_label, compression_level_description)
            common.ToolTip(compression_row, compression_level_description)
        form.addRow(compression_level_label, compression_row)

        quality_label = QLabel("Quality")
        quality_field = blank_fields["quality"]
        quality_default = quality_field.default
        ge = next((m.ge for m in quality_field.metadata if isinstance(m, Ge)), None)
        le = next((m.le for m in quality_field.metadata if isinstance(m, Le)), None)
        if ge is None or le is None:
            raise ValueError(f"No GE and/or LE found: {blank_fields}")
        quality = QDoubleSpinBox(minimum=float(ge), maximum=float(le), decimals=1)  # type: ignore
        quality.setSingleStep(1.0)
        quality.setValue(quality_default)
        quality.valueChanged.connect(
            lambda value: setattr(self.processing_settings.video.encoder_settings.libwebp, "quality", value),
        )
        quality_description = common.generate_description(blank_fields, "quality", quality_default)
        if quality_description:
            common.ToolTip(quality_label, quality_description)
            common.ToolTip(quality, quality_description)
        form.addRow(quality_label, quality)

        preset_label = QLabel("Preset")
        preset = QComboBox()
        preset_default = blank_fields["preset"].default
        preset.addItems(list(encoders.LibwebpPreset))
        preset.currentTextChanged.connect(
            lambda value: setattr(
                self.processing_settings.video.encoder_settings.libwebp,
                "preset",
                encoders.LibwebpPreset(value),
            ),
        )
        preset.setCurrentText(preset_default)
        preset_description = common.generate_description(blank_fields, "preset", preset_default)
        if preset_description:
            common.ToolTip(preset_label, preset_description)
            common.ToolTip(preset, preset_description)
        form.addRow(preset_label, preset)

        self._layout.addWidget(group)


class LibjxlGUI(EncoderGUI):
    def __init__(self, processing_settings: gui_vars.ProcessingSettings) -> None:
        super().__init__(processing_settings)

        self.processing_settings = processing_settings
        blank_fields = type(encoders.Libjxl()).model_fields

        group = QGroupBox("libjxl options")
        form = QFormLayout(group)

        distance_label = QLabel("Distance")
        distance_field = blank_fields["distance"]
        distance_default = distance_field.default
        ge = next((m.ge for m in distance_field.metadata if isinstance(m, Ge)), None)
        le = next((m.le for m in distance_field.metadata if isinstance(m, Le)), None)
        if ge is None or le is None:
            raise ValueError(f"No GE and/or LE found: {blank_fields}")
        distance = QDoubleSpinBox(minimum=float(ge), maximum=float(le), decimals=2)  # type: ignore
        distance.setSingleStep(0.1)
        distance.setValue(distance_default)
        distance.valueChanged.connect(
            lambda value: setattr(self.processing_settings.video.encoder_settings.libjxl, "distance", value),
        )
        distance_description = common.generate_description(blank_fields, "distance", distance_default)
        if distance_description:
            common.ToolTip(distance_label, distance_description)
            common.ToolTip(distance, distance_description)
        form.addRow(distance_label, distance)

        effort_label = QLabel("Effort")
        effort_field = blank_fields["effort"]
        effort_default = effort_field.default
        ge = next((int(m.ge) for m in effort_field.metadata if isinstance(m, Ge)), None)  # type: ignore
        le = next((int(m.le) for m in effort_field.metadata if isinstance(m, Le)), None)  # type: ignore
        if ge is None or le is None:
            raise ValueError(f"No GE and/or LE found: {blank_fields}")
        effort = QSlider(Qt.Orientation.Horizontal)
        effort.setRange(ge, le)
        effort.valueChanged.connect(
            lambda value: setattr(self.processing_settings.video.encoder_settings.libjxl, "effort", value),
        )
        effort_value = QLabel()
        effort.valueChanged.connect(lambda value, label=effort_value: label.setText(str(value)))
        effort.setValue(effort_default)
        effort_row = QWidget()
        effort_layout = QHBoxLayout(effort_row)
        effort_layout.setContentsMargins(0, 0, 0, 0)
        effort_layout.addWidget(effort, 1)
        effort_layout.addWidget(effort_value)
        effort_description = common.generate_description(blank_fields, "effort", effort_default)
        if effort_description:
            common.ToolTip(effort_label, effort_description)
            common.ToolTip(effort_row, effort_description)
        form.addRow(effort_label, effort_row)

        modular_label = QLabel(text="Modular")
        modular = QCheckBox()
        modular_default = blank_fields["modular"].default
        modular.setChecked(modular_default)
        modular.toggled.connect(
            lambda value: setattr(self.processing_settings.video.encoder_settings.libjxl, "modular", value),
        )
        modular_description = common.generate_description(blank_fields, "modular", modular_default)
        if modular_description:
            common.ToolTip(modular_label, modular_description)
            common.ToolTip(modular, modular_description)
        form.addRow(modular_label, modular)

        self._layout.addWidget(group)
