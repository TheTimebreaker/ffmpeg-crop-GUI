lazy import atexit
lazy import shlex
lazy import subprocess
lazy import sys
lazy import tempfile
lazy from pathlib import Path
lazy from typing import Any

lazy from annotated_types import Ge, Le
lazy from pydantic.fields import FieldInfo
lazy from PySide6.QtWidgets import QWidget


class ToolTip:
    def __init__(self, widget: QWidget, text: str) -> None:
        widget.setToolTip(text)


def swap_list_indices(original_list: list[Any], index_a: int, index_b: int) -> list[Any]:
    original_list[index_a], original_list[index_b] = original_list[index_b], original_list[index_a]
    return original_list


def printable_command(cmd: list[str]) -> str:
    if sys.platform == "win32":
        return subprocess.list2cmdline(cmd)
    return shlex.join(cmd)


def create_temp_file() -> Path:
    f = tempfile.NamedTemporaryFile(delete=False)
    path = Path(f.name)
    f.close()

    atexit.register(path.unlink, True)
    return path


def ffmpeg_drawtext_escape(text: str) -> str:
    return text.replace("\\", "\\\\").replace(":", "\\:").replace("%", "%%").replace("'", "\\'")


def generate_description(model_fields: dict[str, FieldInfo], field_name: str, allow_modification: bool = True) -> str | None:
    field = model_fields.get(field_name, None)
    if not field:
        return None

    description = field.description
    if not description:
        return None
    return_description = description
    if not allow_modification:
        return return_description

    ge = next((m.ge for m in field.metadata if isinstance(m, Ge)), None)
    le = next((m.le for m in field.metadata if isinstance(m, Le)), None)
    if ge is not None and le is not None:
        return_description = f"{return_description} Values range from {ge} – {le}."  # noqa: RUF001

    default = field.default
    return_description = f"{return_description} Default is '{default}'."

    return return_description
