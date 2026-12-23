from random import choice
lazy from pathlib import Path

lazy import fontsearch  # type: ignore[import-untyped]
lazy from PySide6.QtCore import Qt
lazy from PySide6.QtGui import QFont, QFontDatabase
lazy from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QFrame,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QVBoxLayout,
    QWidget,
)

__sample_sentences = ["The quick brown fox jumps over the lazy dog.", "Sphinx of black quartz, judge my vow."]
__sample_sentence = choice(__sample_sentences)


def select_font_path(parent: QWidget) -> Path | None:
    fonts = sorted(fontsearch.find_fonts(), key=lambda font: font.name.casefold())

    dialog = QDialog(parent)
    dialog.setWindowTitle("Select font")
    dialog.setMinimumSize(420, 400)

    layout = QVBoxLayout(dialog)
    search_bar = QLineEdit()
    search_bar.setPlaceholderText("Search fonts...")
    layout.addWidget(search_bar)

    font_list = QListWidget()
    font_list.setSelectionMode(QListWidget.SelectionMode.SingleSelection)
    layout.addWidget(font_list)
    for font in fonts:
        item = QListWidgetItem(font.name)
        item.setData(Qt.ItemDataRole.UserRole, font.path)
        item.setToolTip(str(font.path))
        font_list.addItem(item)

    layout.addWidget(QLabel("Preview"))
    preview = QLabel(__sample_sentence)
    preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
    preview.setFrameShape(QFrame.Shape.StyledPanel)
    preview.setMinimumHeight(64)
    layout.addWidget(preview)

    buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
    ok_button = buttons.button(QDialogButtonBox.StandardButton.Ok)
    assert ok_button is not None
    ok_button.setEnabled(False)
    buttons.accepted.connect(dialog.accept)
    buttons.rejected.connect(dialog.reject)
    layout.addWidget(buttons)
    preview_font_id = -1

    def filter_fonts(search_term: str) -> None:
        term = search_term.casefold()
        for index in range(font_list.count()):
            item = font_list.item(index)
            item.setHidden(term not in item.text().casefold())
        if font_list.currentItem() is not None and font_list.currentItem().isHidden():
            font_list.setCurrentRow(-1)

    def update_preview(current: QListWidgetItem | None, _previous: QListWidgetItem | None) -> None:
        nonlocal preview_font_id
        if preview_font_id >= 0:
            QFontDatabase.removeApplicationFont(preview_font_id)
            preview_font_id = -1
        preview.setFont(QFont())
        if current is None:
            return

        font_path = current.data(Qt.ItemDataRole.UserRole)
        if isinstance(font_path, Path):
            preview_font_id = QFontDatabase.addApplicationFont(str(font_path))
            if preview_font_id >= 0:
                families = QFontDatabase.applicationFontFamilies(preview_font_id)
                if families:
                    preview.setFont(QFont(families[0]))

    search_bar.textChanged.connect(filter_fonts)
    font_list.currentItemChanged.connect(update_preview)
    font_list.currentItemChanged.connect(lambda current, _previous: ok_button.setEnabled(current is not None))
    font_list.itemDoubleClicked.connect(lambda _item: dialog.accept())

    result = dialog.exec()
    if preview_font_id >= 0:
        QFontDatabase.removeApplicationFont(preview_font_id)
    if result != QDialog.DialogCode.Accepted:
        return None

    selected_items = font_list.selectedItems()
    if not selected_items:
        return None
    selected_path = selected_items[0].data(Qt.ItemDataRole.UserRole)
    return selected_path if isinstance(selected_path, Path) else None
