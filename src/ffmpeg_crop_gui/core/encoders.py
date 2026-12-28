lazy from enum import StrEnum

lazy from pydantic import BaseModel, Field


class VideoEncoderEnum(StrEnum):
    GIF = "gif"
    LIBX264 = "libx264"
    LIBX265 = "libx265"


VideoEncoderMap: dict[VideoEncoderEnum, VideoEncoder] = {}


class VideoEncoder(BaseModel):
    @property
    def title(self) -> str:
        raise NotImplementedError


class Gif(VideoEncoder):
    gifflags: int = Field(
        default=3,
        description=(
            "Sets flags for the encoder.\n"
            "0: all flags disabled\n"
            "1: Enable picture offsetting\n"
            "2: Enable transparency detection between frames\n"
            "3: (Default) Enable both flags"
        ),
    )
    gifimage: bool = Field(
        default=False,
        description=(
            "Enables encoding each frame into a full GIF image (gives one file per frame) instead of into one animated GIF file. Default is 'False'."
        ),
    )
    global_palette: bool = Field(
        default=True,
        description=(
            "Enables a global palette for the entire GIF where applicable. If disabled, every frame will have it's own palette. Default is 'True"
        ),
    )

    @property
    def title(self) -> str:
        return VideoEncoderEnum.GIF


class Libx264265Presets(StrEnum):
    ULTRAFAST = "ultrafast"
    SUPERFAST = "superfast"
    VERYFAST = "veryfast"
    FASTER = "faster"
    FAST = "fast"
    MEDIUM = "medium"
    SLOW = "slow"
    SLOWER = "slower"
    VERYSLOW = "veryslow"
    PLACEBO = "placebo"

    @property
    def title(self) -> str:  # type: ignore
        return self

    @property
    def sort_key(self) -> int:
        return {
            self.ULTRAFAST: 0,
            self.SUPERFAST: 1,
            self.VERYFAST: 2,
            self.FASTER: 3,
            self.FAST: 4,
            self.MEDIUM: 5,
            self.SLOW: 6,
            self.SLOWER: 7,
            self.VERYSLOW: 8,
            self.PLACEBO: 9,
        }[self]


class Libx264Tune(StrEnum):
    DEFAULT = "default"
    "default tune"
    FILM = "film"
    "use for high quality movie content; lowers deblocking"
    ANIMATION = "animation"
    "good for cartoons; uses higher deblocking and more reference frames"
    GRAIN = "grain"
    "preserves the grain structure in old, grainy film material"
    STILLIMAGE = "stillimage"
    "good for slideshow-like content"
    FASTDECODE = "fastdecode"
    "allows faster decoding by disabling certain filters"
    ZEROLATENCY = "zerolatency"
    "good for fast encoding and low-latency streaming"
    PSNR = "psnr"
    "ignore this as it is only used for codec development"
    SSIM = "ssim"
    "ignore this as it is only used for codec development"

    @property
    def title(self) -> str:  # type: ignore
        return self

    @property
    def sort_key(self) -> int:
        return {
            self.DEFAULT: 0,
            self.FILM: 1,
            self.ANIMATION: 2,
            self.GRAIN: 3,
            self.STILLIMAGE: 4,
            self.FASTDECODE: 5,
            self.ZEROLATENCY: 6,
            self.PSNR: 7,
            self.SSIM: 8,
        }[self]


class Libx264(VideoEncoder):
    crf: int = Field(default=23, ge=0, le=51)
    preset: Libx264265Presets = Libx264265Presets.MEDIUM
    tune: Libx264Tune = Libx264Tune.DEFAULT

    @property
    def title(self) -> str:
        return VideoEncoderEnum.LIBX264


class Libx265Tune(StrEnum):
    DEFAULT = "default"
    "default tune"
    GRAIN = "grain"
    "preserves the grain structure in old, grainy film material"
    FASTDECODE = "fastdecode"
    "allows faster decoding by disabling certain filters"
    ZEROLATENCY = "zerolatency"
    "good for fast encoding and low-latency streaming"
    PSNR = "psnr"
    "ignore this as it is only used for codec development"
    SSIM = "ssim"
    "ignore this as it is only used for codec development"

    @property
    def title(self) -> str:  # type: ignore
        return self

    @property
    def sort_key(self) -> int:
        return {
            self.DEFAULT: 0,
            self.GRAIN: 3,
            self.FASTDECODE: 5,
            self.ZEROLATENCY: 6,
            self.PSNR: 7,
            self.SSIM: 8,
        }[self]


class Libx265(VideoEncoder):
    crf: int = Field(default=28, ge=0, le=51)
    preset: Libx264265Presets = Libx264265Presets.MEDIUM
    tune: Libx265Tune = Libx265Tune.DEFAULT

    @property
    def title(self) -> str:
        return VideoEncoderEnum.LIBX265
