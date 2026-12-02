lazy from PySide6.QtCore import Qt
lazy from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFileDialog,
    QFormLayout,
    QFrame,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QSlider,
    QVBoxLayout,
    QWidget,
)

lazy from core import encoders, gui_vars


class Libx264GUI(QWidget):
    def __init__(self, processing_settings: gui_vars.ProcessingSettings, encoder: encoders.Libx264) -> None:
        self.processing_settings = processing_settings

        group = QGroupBox(f"{encoder.title} options")
        form = QFormLayout(group)
        slider = QSlider(Qt.Orientation.Horizontal)
        slider.setRange(0, 51)
        slider.valueChanged.connect(self._value(codec, "crf").set)
        slider_value = QLabel()
        slider.valueChanged.connect(lambda value, label=slider_value: label.setText(str(value)))
        slider_row = QWidget()
        slider_layout = QHBoxLayout(slider_row)
        slider_layout.setContentsMargins(0, 0, 0, 0)
        slider_layout.addWidget(slider, 1)
        slider_layout.addWidget(slider_value)
        form.addRow("CRF", slider_row)
        common.ToolTip(
            slider,
            "Constant Rate Factor: lower values mean higher quality and larger files. 0 is lossless; 51 is the lowest quality.",
        )

        preset = QComboBox()
        preset.addItems(self.PRESETS)
        preset.currentTextChanged.connect(self._value(codec, "preset").set)
        form.addRow("Preset", preset)
        common.ToolTip(preset, "Slower presets trade encoding time for better compression. The default is medium.")

        tune = QComboBox()
        tune.addItems(self.TUNES[codec])
        tune.currentTextChanged.connect(self._value(codec, "tune").set)
        form.addRow("Tune", tune)


x = encoders.Libx264()
field = type(x).model_fields["crf"]

ge = next((m.ge for m in field.metadata if isinstance(m, Ge)), None)
le = next((m.le for m in field.metadata if isinstance(m, Le)), None)

print(ge)  # 0
print(le)  # 51
