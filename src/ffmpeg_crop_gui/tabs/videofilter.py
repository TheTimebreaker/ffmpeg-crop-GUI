from __future__ import annotations

from typing import TYPE_CHECKING

lazy from pydantic import ValidationError
lazy from pydantic_core import ErrorDetails
lazy from PySide6.QtCore import Qt
lazy from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from ffmpeg_crop_gui.core import common, filters
lazy from ffmpeg_crop_gui.core import gui_vars
lazy from ffmpeg_crop_gui.core.fontselector import select_font_path

if TYPE_CHECKING:
    from ffmpeg_crop_gui.main import GUI


class VideofilterArgsDialog(QDialog):
    def __init__(
        self,
        parent: QWidget,
        filter_settings: type[filters.FilterSettings] | filters.FilterSettings,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle("Add FFmpeg Filter Arguments")
        self.setMinimumWidth(560)

        self.args: dict[str, str | int | None]
        if isinstance(filter_settings, filters.FilterSettings):
            self.filter_settings = type(filter_settings)
            self.args = filter_settings.dict().copy()
        else:
            self.filter_settings = filter_settings
            self.args = {key: None for key in self.filter_settings.model_fields.keys()}

        layout = QVBoxLayout(self)
        self.rows_layout = QGridLayout()
        self.rows_layout.addWidget(QLabel("Argument"), 0, 0)
        self.rows_layout.addWidget(QLabel("Value"), 0, 1)
        layout.addLayout(self.rows_layout)

        self.valid_label = QLabel()
        layout.addWidget(self.valid_label)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.on_ok)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        self.refresh_table()
        self.update_valid_label()

    def refresh_table(self) -> None:
        while self.rows_layout.count() > 3:
            item = self.rows_layout.takeAt(3)
            widget = item.widget() if item is not None else None
            if widget is not None:
                widget.deleteLater()

        value_box: QWidget
        for index, (arg, value) in enumerate(self.args.items(), start=1):
            arg_box = QLabel(text=arg)
            if isinstance(value, int):
                value = str(value)

            if arg == "fontfile":
                value_box = QPushButton("Choose font...")
                value_box.clicked.connect(lambda _checked, arg=arg, value_box=value_box: self._browse_font(arg, value_box))
            else:
                value_box = QLineEdit(text=value)
                value_box.textChanged.connect(lambda text, arg=arg: self._value_changed(arg, text))

            arg_documentation = self.filter_settings.model_fields[arg].description
            if arg_documentation:
                common.ToolTip(arg_box, arg_documentation)
                common.ToolTip(value_box, arg_documentation)
            self.rows_layout.addWidget(arg_box, index, 0)
            self.rows_layout.addWidget(value_box, index, 1)

    def _value_changed(self, arg: str, text: str) -> None:
        if text.strip():
            self.args[arg] = text
        else:
            self.args[arg] = None
        self.update_valid_label()

    def _browse_font(self, arg: str, button: QPushButton) -> None:
        path = select_font_path(self)
        if path:
            button.setText(str(path))
            self._value_changed(arg, str(path))

    def get_incorrect_fields(self) -> list[ErrorDetails]:
        try:
            self.filter_settings(**self.args)
            return []
        except ValidationError as error:
            return error.errors()

    def get_missing_required_fields(self) -> list[str]:
        required_args = []
        for arg, field in self.filter_settings.model_fields.items():
            if field.is_required():
                required_args.append(arg)

        miss = [arg for arg in required_args if not self.args[arg]]
        return miss

    def update_valid_label(self) -> None:
        incorrect_fields = self.get_incorrect_fields()
        missing_fields = self.get_missing_required_fields()
        is_valid = incorrect_fields == [] and missing_fields == []
        if is_valid:
            self.valid_label.setText("The current values are valid for this filter.")
        else:
            msgs = self._valid_label_error_text(incorrect_fields, missing_fields)
            self.valid_label.setText(f"The current values are <b>NOT</b> valid for this filter: <br>{"<br>".join(msgs)} ")

    def _valid_label_error_text(self, incorrect_fields: list[ErrorDetails], missing_fields: list[str]) -> list[str]:
        msgs = []
        for missing_field in missing_fields:
            msgs.append(f"Field '{missing_field}' is required.")
        for incorrect_field in incorrect_fields:
            location = incorrect_field.get("loc", [])[0]
            if location in missing_fields:
                continue
            msg = incorrect_field.get("msg", "Unable to retrieve error message.")
            msgs.append(f"{location} - {msg}")
        return msgs

    def on_ok(self) -> None:
        incorrect_fields = self.get_incorrect_fields()
        missing_fields = self.get_missing_required_fields()
        is_valid = incorrect_fields == [] and missing_fields == []
        if is_valid:
            self.accept()
            return
        msgs = self._valid_label_error_text(incorrect_fields, missing_fields)
        QMessageBox.critical(self, "Argument issues", f"The current values are <b>NOT</b> valid for this filter: <br>{"<br>".join(msgs)} ")
        return


class VideofilterTab(QWidget):
    def __init__(self, parent: GUI, processing_settings: gui_vars.ProcessingSettings, current_file_settings: gui_vars.CurrentFileSettings) -> None:
        super().__init__()
        self.processing_settings = processing_settings
        self.current_file_settings = current_file_settings
        self.controller = parent
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 14, 14, 14)
        controls = QHBoxLayout()
        controls.addWidget(QLabel("Video filter"))
        self.filter_box = QComboBox()
        self.filter_box.setEditable(False)
        self.filter_box.addItems(list(filters.Filter))
        controls.addWidget(self.filter_box, 1)
        self.add_button = QPushButton("Add selected filter")
        self.add_button.clicked.connect(self.addvideofilter_dialog)
        controls.addWidget(self.add_button)
        layout.addLayout(controls)

        help_label = QLabel("FFmpeg video filters are powerful; check the official documentation before use.")
        help_label.setWordWrap(True)
        common.ToolTip(
            help_label,
            "This section performs limited validation. Incorrect filter arguments can cause FFmpeg to fail.",
        )
        layout.addWidget(help_label)

        self.filter_scroll = QScrollArea()
        self.filter_scroll.setWidgetResizable(True)
        self.filter_content = QWidget()
        self.filter_layout = QVBoxLayout(self.filter_content)
        self.filter_layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.filter_scroll.setWidget(self.filter_content)
        layout.addWidget(self.filter_scroll, 1)
        self.update_videofilter_preview()

    def swap_videofilter_args(self, index_a: int, index_b: int) -> None:  # LATER
        common.swap_list_indices(self.current_file_settings.additional_filters, index_a, index_b)
        self.update_videofilter_preview()

    def update_videofilter_preview(self) -> None:  # LATER
        while self.filter_layout.count():
            item = self.filter_layout.takeAt(0)
            widget = item.widget() if item is not None else None
            if widget is not None:
                widget.deleteLater()

        for index, filter_instance in enumerate(self.current_file_settings.additional_filters):
            filter_name = filters.map_filterclass_to_enum(filter_instance)
            filter_args = str({key: value for key, value in filter_instance.dict().items() if value})

            row = QWidget()
            row_layout = QHBoxLayout(row)
            row_layout.setContentsMargins(0, 2, 0, 2)
            up = QPushButton("↑")
            up.setEnabled(index > 0)
            up.clicked.connect(lambda _checked=False, i=index: self.swap_videofilter_args(i, i - 1))
            down = QPushButton("↓")
            down.setEnabled(index < len(self.current_file_settings.additional_filters) - 1)
            down.clicked.connect(lambda _checked=False, i=index: self.swap_videofilter_args(i, i + 1))
            row_layout.addWidget(up)
            row_layout.addWidget(down)
            row_layout.addWidget(QLabel(filter_name))
            args_label = QLabel(filter_args)
            args_label.setWordWrap(True)
            row_layout.addWidget(args_label, 1)
            edit = QPushButton("Edit")
            edit.clicked.connect(lambda _checked=False, f=filter_instance: self.editvideofilter_dialog(f))
            remove = QPushButton("Remove")
            remove.clicked.connect(lambda _checked=False, f=filter_instance: self.removevideofilter(f))
            row_layout.addWidget(edit)
            row_layout.addWidget(remove)
            self.filter_layout.addWidget(row)

    def addvideofilter_dialog(
        self,
        *,
        replace_index: int | None = None,
        filter_instance: filters.FilterSettings | None = None,
    ) -> None:
        if filter_instance:
            selected_filter_object = type(filter_instance)
        else:
            selected: filters.Filter = filters.Filter(self.filter_box.currentText())
            if selected not in filters.Filter:
                QMessageBox.critical(self, "Unknown filter", "Select one of the supported filters first.")
                return
            selected_filter_object = filters.map_filterenum_to_class(selected)

        dialog = VideofilterArgsDialog(self, filter_instance or selected_filter_object)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        selected_filter_instance = selected_filter_object(**dialog.args)
        if replace_index is None:
            self.current_file_settings.additional_filters.append(selected_filter_instance)
        else:
            self.current_file_settings.additional_filters[replace_index] = selected_filter_instance
        self.update_videofilter_preview()

    def removevideofilter(self, filter_to_remove: filters.FilterSettings) -> None:
        try:
            self.current_file_settings.additional_filters.remove(filter_to_remove)
        except ValueError:
            return
        self.update_videofilter_preview()

    def editvideofilter_dialog(self, filter_to_edit: filters.FilterSettings) -> None:
        for index, filter_at_index in enumerate(self.current_file_settings.additional_filters):
            if filter_at_index == filter_to_edit:
                self.addvideofilter_dialog(replace_index=index, filter_instance=filter_to_edit)
                return
