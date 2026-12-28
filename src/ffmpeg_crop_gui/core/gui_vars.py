lazy from pathlib import Path

lazy from pydantic import BaseModel, Field

lazy from ffmpeg_crop_gui.core import filters

lazy from .encoders import Gif, Libjxl, Libwebp, Libx264, Libx265, OutputContainerEnum, VideoEncoderEnum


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


class TrimSettings(BaseModel):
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

    additional_filters: list[filters.FilterSettings] = Field(default_factory=list)

    def reset_to_defaults(self) -> None:
        defaults = type(self)()
        for field in type(self).model_fields:
            setattr(self, field, getattr(defaults, field))


class AudioProcessingSettings(BaseModel):
    normalize: bool = True
    normalize_value_dbfs: float = -1.0
    """Target dBFS value for normalization. Is Always a negative float or Zero."""


class EncoderSettings(BaseModel):
    gif: Gif = Field(default_factory=Gif)
    libx264: Libx264 = Field(default_factory=Libx264)
    libx265: Libx265 = Field(default_factory=Libx265)
    libwebp: Libwebp = Field(default_factory=Libwebp)
    libjxl: Libjxl = Field(default_factory=Libjxl)


class VideoProcessingSettings(BaseModel):
    force_reencoding: bool = False
    selected_encoder: VideoEncoderEnum = VideoEncoderEnum.LIBX265
    encoder_settings: EncoderSettings = Field(default_factory=EncoderSettings)


class OutputFileSettings(BaseModel):
    directory: Path | None = None
    filename: str = ""
    container: OutputContainerEnum = OutputContainerEnum.MP4


class ProcessingSettings(BaseModel):
    file: Path | None = None
    audio: AudioProcessingSettings = Field(default_factory=AudioProcessingSettings)
    video: VideoProcessingSettings = Field(default_factory=VideoProcessingSettings)
    output: OutputFileSettings = Field(default_factory=OutputFileSettings)
