from enum import StrEnum
from typing import Literal, NotRequired, TypedDict, cast


class Filter(StrEnum):
    DRAWTEXT = "drawtext"
    PAD = "pad"
    FPS = "fps"


class FilterSettings(TypedDict):
    enable: NotRequired[str]


# TODO: explanation of these args, better sortin
class Drawtext(FilterSettings):
    fontfile: str
    text: str
    x: NotRequired[int]
    y: NotRequired[int]
    fontsize: NotRequired[int]
    fontcolor: NotRequired[str]
    box: NotRequired[bool]
    boxborderw: NotRequired[str]
    boxw: NotRequired[int]
    boxh: NotRequired[int]
    boxcolor: NotRequired[str]
    line_spacing: NotRequired[int]
    text_align: NotRequired[Literal["T", "M", "B", "L", "C", "R"]]
    y_align: NotRequired[Literal["text", "baseline", "font"]]
    borderw: NotRequired[int]
    bordercolor: NotRequired[str]
    shadowcolor: NotRequired[str]
    shadowx: NotRequired[int]
    shadowy: NotRequired[int]


class Pad(FilterSettings):
    width: NotRequired[str]
    height: NotRequired[str]
    color: NotRequired[str]
    x: NotRequired[int]
    y: NotRequired[int]


class Fps(FilterSettings):
    fps: NotRequired[int]


class Filters(TypedDict):
    drawtext: Drawtext
    pad: Pad


def filtermap(filter: Filter) -> type[FilterSettings]:
    match filter:
        case Filter.DRAWTEXT:
            return Drawtext
        case Filter.PAD:
            return Pad
        case Filter.FPS:
            return Fps


def filter_arguments(filter: Filter) -> tuple[list[str], list[str]]:
    schema = filtermap(filter)
    required = cast(frozenset[str], schema.__required_keys__)  # type: ignore[attr-defined]
    optional = cast(frozenset[str], schema.__optional_keys__)  # type: ignore[attr-defined]
    return list(required), list(optional)
