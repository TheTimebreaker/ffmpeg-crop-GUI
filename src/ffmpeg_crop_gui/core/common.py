lazy import atexit
lazy import shlex
lazy import subprocess
lazy import sys
lazy import tempfile
lazy from pathlib import Path
lazy from typing import Any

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


NODEFAULT = object()


def generate_description(model_fields: dict[str, FieldInfo], field_name: str, default: str | object | None = None) -> str | None:
    field = model_fields.get(field_name, None)
    if not field:
        return None

    description = field.description
    if not description:
        return None
    if not default:
        default = field.default

    if default is not None and default is not NODEFAULT:
        return f"{description} Default is '{default}'."
    return description
