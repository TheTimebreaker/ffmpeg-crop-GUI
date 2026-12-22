lazy from enum import StrEnum
lazy from typing import Literal

lazy from pydantic import BaseModel, ConfigDict

lazy from ffmpeg_crop_gui.core.common import create_temp_file, ffmpeg_drawtext_escape


class Filter(StrEnum):  # The values HAVE to follow the official ffmpeg filter names; so that these can be used in the CLI directly!
    DRAWTEXT = "drawtext"
    PAD = "pad"
    FPS = "fps"


def map_filterenum_to_class(filter: Filter) -> type[FilterSettings]:
    match filter:
        case Filter.DRAWTEXT:
            return Drawtext
        case Filter.PAD:
            return Pad
        case Filter.FPS:
            return Fps
    raise NotImplementedError


def map_filterclass_to_enum(filtercls: FilterSettings) -> Filter:
    if isinstance(filtercls, Drawtext):
        return Filter.DRAWTEXT
    elif isinstance(filtercls, Pad):
        return Filter.PAD
    elif isinstance(filtercls, Fps):
        return Filter.FPS
    raise NotImplementedError


class FilterSettings(BaseModel):
    model_config = ConfigDict(extra="forbid")

    def get_self_name(self) -> str:
        return map_filterclass_to_enum(self)

    def get_filter_args_str(self) -> str:
        entry_args: list[str] = []
        for arg_name, arg_val in self.dict().items():
            if arg_val is not None:
                entry_args.append(f"{arg_name}='{arg_val}'")

        return f"{self.get_self_name()}={':'.join(entry_args)}"


# TODO: explanation of these args, better sortin
class Drawtext(FilterSettings):
    fontfile: str
    text: str
    x: int | None = None
    y: int | None = None
    fontsize: int | None = None
    fontcolor: str | None = None
    box: bool | None = None
    boxborderw: str | None = None
    boxw: int | None = None
    boxh: int | None = None
    boxcolor: str | None = None
    line_spacing: int | None = None
    text_align: Literal["T", "M", "B", "L", "C", "R"] | None = None
    y_align: Literal["text", "baseline", "font"] | None = None
    borderw: int | None = None
    bordercolor: str | None = None
    shadowcolor: str | None = None
    shadowx: int | None = None
    shadowy: int | None = None

    def get_filter_args_str(self) -> str:
        entry_args: list[str] = []
        for arg_name, arg_val in self.model_dump().items():
            if arg_val is not None:
                if arg_name == "fontfile":
                    entry_args.append(f"{arg_name}='{ffmpeg_drawtext_escape(arg_val)}'")
                elif arg_name == "text":
                    path = create_temp_file()
                    path.write_text(arg_val.replace("\\n", "\n"), encoding="utf-8", newline="\n")
                    entry_args.append(f"textfile='{ffmpeg_drawtext_escape(str(path))}'")
                else:
                    entry_args.append(f"{arg_name}='{arg_val}'")

        return f"{self.get_self_name()}={':'.join(entry_args)}"


class Pad(FilterSettings):
    width: int | None = None
    height: int | None = None
    color: str | None = None
    x: int | None = None
    y: int | None = None


class Fps(FilterSettings):
    fps: int | None = None


def filter_arguments(filter: Filter) -> tuple[list[str], list[str]]:
    schema = map_filterenum_to_class(filter)
    required = [name for name, field in schema.model_fields.items() if field.is_required()]
    optional = [name for name, field in schema.model_fields.items() if not field.is_required()]
    return list(required), list(optional)
