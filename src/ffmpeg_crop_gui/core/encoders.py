lazy from enum import StrEnum

lazy from pydantic import BaseModel, Field


class VideoEncoderEnum(StrEnum):
    GIF = "gif"
    LIBX264 = "libx264"
    LIBX265 = "libx265"
    LIBWEBP = "libwebp"
    LIBJXL = "libjxl"


class OutputContainerEnum(StrEnum):
    GIF = "gif"
    JXL = "jxl"
    MKV = "mkv"
    MP4 = "mp4"
    WEBP = "webp"


VIDEO_ENCODERS_BY_CONTAINER: dict[OutputContainerEnum, tuple[VideoEncoderEnum, ...]] = {
    OutputContainerEnum.GIF: (VideoEncoderEnum.GIF,),
    OutputContainerEnum.JXL: (VideoEncoderEnum.LIBJXL,),
    OutputContainerEnum.MKV: (VideoEncoderEnum.LIBX264, VideoEncoderEnum.LIBX265),
    OutputContainerEnum.MP4: (VideoEncoderEnum.LIBX264, VideoEncoderEnum.LIBX265),
    OutputContainerEnum.WEBP: (VideoEncoderEnum.LIBWEBP,),
}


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
        description=("Enables encoding each frame into a full GIF image (gives one file per frame) instead of into one animated GIF file."),
    )
    global_palette: bool = Field(
        default=True,
        description=("Enables a global palette for the entire GIF where applicable. If disabled, every frame will have it's own palette."),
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
    crf: int = Field(default=23, ge=0, le=51, description="Lower values mean higher quality and larger files. Values range from 0 (lossless) to 51.")
    preset: Libx264265Presets = Field(default=Libx264265Presets.MEDIUM, description="Slower presets trade encoding time for better compression.")
    tune: Libx264Tune = Field(
        default=Libx264Tune.DEFAULT,
        description=("""default - default tune
film - use for high quality movie content; lowers deblocking
animation - good for cartoons; uses higher deblocking and more reference frames
grain - preserves the grain structure in old, grainy film material
stillimage - good for slideshow-like content
fastdecode - allows faster decoding by disabling certain filters
zerolatency - good for fast encoding and low-latency streaming
psnr - ignore this as it is only used for codec development
ssim - ignore this as it is only used for codec development"""),
    )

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
    crf: int = Field(default=28, ge=0, le=51, description="Lower values mean higher quality and larger files. Values range from 0 (lossless) to 51.")
    preset: Libx264265Presets = Field(default=Libx264265Presets.MEDIUM, description="Slower presets trade encoding time for better compression.")
    tune: Libx265Tune = Field(
        default=Libx265Tune.DEFAULT,
        description=("""default - default tune
grain - preserves the grain structure in old, grainy film material
fastdecode - allows faster decoding by disabling certain filters
zerolatency - good for fast encoding and low-latency streaming
psnr - ignore this as it is only used for codec development
ssim - ignore this as it is only used for codec development"""),
    )

    @property
    def title(self) -> str:
        return VideoEncoderEnum.LIBX265


class LibwebpPreset(StrEnum):
    NONE = "none"
    DEFAULT = "default"
    PICTURE = "picture"
    PHOTO = "photo"
    DRAWING = "drawing"
    ICON = "icon"
    TEXT = "text"

    @property
    def title(self) -> str:  # type: ignore
        return self

    @property
    def sort_key(self) -> int:
        return {
            self.NONE: 0,
            self.DEFAULT: 1,
            self.PICTURE: 2,
            self.PHOTO: 3,
            self.DRAWING: 4,
            self.ICON: 5,
            self.TEXT: 6,
        }[self]


class Libwebp(VideoEncoder):
    lossless: bool = Field(default=False, description="Enable lossless encoding.")
    compression_level: int = Field(
        default=4,
        ge=0,
        le=6,
        description=(
            "For lossy encoding, high values trade quality for encoding speed. \n"
            "For lossless encoding, high values trade size for encoding speed. \n"
            "Values range from 0 to 6."
        ),
    )
    quality: float = Field(
        default=75.0,
        ge=0,
        le=100,
        description=(
            "For lossy encoding, controls image quality (higher value = higher quality). \n"
            "For lossless encoding, controls compression effort and time (higher value = more effort, but takes longer). \n"
            "Values range from 0 to 100."
        ),
    )
    preset: LibwebpPreset = Field(
        default=LibwebpPreset.DEFAULT, description="Automatically sets encoding settings that work best for the specific image type."
    )

    @property
    def title(self) -> str:
        return VideoEncoderEnum.LIBWEBP


class Libjxl(VideoEncoder):
    distance: float = Field(
        default=1.0,
        ge=0.0,
        le=15.0,
        description="Target Butteraugli distance. Lower values mean higher quality; 0.0 is true lossless.",
    )
    effort: int = Field(
        default=7,
        ge=1,
        le=9,
        description="Encoding effort. Higher values can improve quality at the cost of more CPU time.",
    )
    modular: bool = Field(
        default=False,
        description="Force Modular mode instead of allowing the encoder to choose automatically.",
    )

    @property
    def title(self) -> str:
        return VideoEncoderEnum.LIBJXL
