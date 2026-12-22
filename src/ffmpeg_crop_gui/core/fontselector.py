lazy from pathlib import Path

lazy import fontsearch
lazy from PySide6.QtWidgets import QFileDialog, QWidget


def select_font_path(parent: QWidget) -> Path | None:
    path, _ = QFileDialog.getOpenFileName(
        parent,
        "Select font file",
        "",
        "Font files (*.ttf *.otf *.ttc *.otc);;All files (*)",
    )
    return Path(path) if path else None


# all_fonts = fontsearch.find_fonts()
# font_names = [font.name for font in all_fonts]

# # print(font_names)
# print(all_fonts[2])
