lazy from enum import StrEnum
lazy from typing import Literal

lazy from pydantic import BaseModel, ConfigDict, Field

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


class Drawtext(FilterSettings):
    fontfile: str = Field(description="Path to the font file used for the text.")
    text: str = Field(description="Text that will be drawn onto the video. Use ' \n' for line breaks.")
    x: int | None = Field(default=None, description="Sets x offset at which text will be drawn into the video. Defaults to '0'.")
    y: int | None = Field(default=None, description="Sets y offset at which text will be drawn into the video. Defaults to '0'.")
    fontsize: int | None = Field(default=None)
    fontcolor: str | None = Field(default=None)
    box: bool | None = Field(
        default=None, description="Choose whether or not to draw a box around the text using the 'boxcolor'. Defaults to 'disabled'."
    )
    boxborderw: str | None = Field(default=None)
    boxw: int | None = Field(default=None)
    boxh: int | None = Field(default=None)
    boxcolor: str | None = Field(default=None)
    line_spacing: int | None = Field(default=None)
    text_align: Literal["T", "M", "B", "L", "C", "R"] | None = Field(default=None)
    y_align: Literal["text", "baseline", "font"] | None = Field(default=None)
    borderw: int | None = Field(default=None)
    bordercolor: str | None = Field(default=None)
    shadowcolor: str | None = Field(default=None)
    shadowx: int | None = Field(default=None)
    shadowy: int | None = Field(default=None)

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
    width: str | None = Field(
        default=None, description="Width of the padded output frame, in pixels. Use 'iw' as shortcut for the unpadded frame width."
    )
    height: str | None = Field(
        default=None, description="Height of the padded output frame, in pixels. Use 'ih' as shortcut for the unpadded frame height."
    )
    color: str | None = Field(default=None, description="Color of the padding area. FFmpeg uses black by default.")
    x: int | None = Field(default=None, description="Horizontal position of the input video within the output frame. Defaults to centered.")
    y: int | None = Field(default=None, description="Vertical position of the input video within the output frame. Defaults to centered.")


class Fps(FilterSettings):
    fps: str | None = Field(default=None, description="Desired output framerate. Default is '25.0'.")


def filter_arguments(filter: Filter) -> tuple[list[str], list[str]]:
    schema = map_filterenum_to_class(filter)
    required = [name for name, field in schema.model_fields.items() if field.is_required()]
    optional = [name for name, field in schema.model_fields.items() if not field.is_required()]
    return list(required), list(optional)
