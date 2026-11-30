from typing import Any, TypedDict

lazy from pydantic import BaseModel, Field

lazy from core import filters


class CropSettings(BaseModel):
    enabled: bool = True
    width: int = 0
    height: int = 0
    original_width: int = 0
    original_height: int = 0
    left_top_x: int = 0
    left_top_y: int = 0
    original_left_top_x: int = 0
    original_left_top_y: int = 0


class TrimSettings(BaseModel):  # TODO(TheTimebreaker): swap over to a proper timecode object
    enabled: bool = True
    hh_start: int = 0
    mm_start: int = 0
    ss_start: int = 0
    ms_start: int = 0
    hh_end: int = 0
    mm_end: int = 0
    ss_end: int = 0
    ms_end: int = 0
    original_hh_end: int = 0
    original_mm_end: int = 0
    original_ss_end: int = 0
    original_ms_end: int = 0


class CurrentFileSettings(BaseModel):
    crop: CropSettings = Field(default_factory=CropSettings)
    trim: TrimSettings = Field(default_factory=TrimSettings)

    def reset_to_defaults(self) -> None:
        defaults = type(self)()
        for field in type(self).model_fields:
            setattr(self, field, getattr(defaults, field))


class Value:
    def __init__(self, value: str | int | bool) -> None:
        self._value: Any = value

    def get(self) -> Any:
        return self._value

    def set(self, value: Any) -> None:
        self._value = value


class DefaultVarDict(TypedDict):
    default: str | int | bool
    var: Value


class GuiVars:
    settings: dict[str, dict[str, DefaultVarDict]]

    def __init__(self) -> None:
        self.settings = {
            "general": {
                "file": {"default": "Double click here or Drag & drop file ...", "var": Value("")},
                "normalize_audio": {"default": True, "var": Value(True)},
                "force_reencoding_video": {"default": False, "var": Value(False)},
                "selected_encoder_video": {"default": "libx265", "var": Value("libx265")},
            },
            "videofilters": {"selected": {"default": "", "var": Value("")}},
            "libx264": {
                "crf": {"default": 23, "var": Value(23)},
                "preset": {"default": "medium", "var": Value("medium")},
                "tune": {"default": "DEFAULT", "var": Value("DEFAULT")},
            },
            "libx265": {
                "crf": {"default": 28, "var": Value(28)},
                "preset": {"default": "medium", "var": Value("medium")},
                "tune": {"default": "DEFAULT", "var": Value("DEFAULT")},
            },
        }
        self.video_filter_args: list[tuple[filters.FiltersLiteral, dict[str, str]]] = []

    def reset_settings_to_default(self) -> None:
        for section in self.settings.values():
            for option in section.values():
                option["var"].set(option["default"])
        self.video_filter_args = []
