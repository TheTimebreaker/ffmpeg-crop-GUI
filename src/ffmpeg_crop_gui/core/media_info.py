lazy import datetime  # noqa: ICN001
lazy import json
lazy import logging
lazy import re
lazy import subprocess
lazy import sys
lazy from dataclasses import dataclass
lazy from pathlib import Path
lazy from typing import Any, Literal, overload

lazy from ffmpeg_crop_gui.core.common import printable_command


class Timestamp:
    @overload
    def __init__(self, duration_seconds: float) -> None: ...

    @overload
    def __init__(self, hh: int | None, mm: int | None, ss: int | None, ms: int | None) -> None: ...
    def __init__(self, *args: Any, **_: Any) -> None:
        if len(args) == 1:
            duration_seconds: float = args[0]
            delta = datetime.timedelta(seconds=duration_seconds)
            logging.info("Duration %s - delta %s", duration_seconds, delta)
            hh = int(str(delta).split(":")[0])
            mm = int(str(delta).split(":")[1])
            ss = int(str(delta).split(":")[2].split(".")[0])
            try:
                ms = int(str(delta).split(":")[2].split(".")[1][0:3])
            except IndexError as error:
                if "." not in str(delta).split(":")[2]:
                    ms = 0
                else:
                    raise IndexError from error
            self.hh: int | None = hh
            self.mm: int | None = mm
            self.ss: int | None = ss
            self.ms: int | None = ms

        elif len(args) == 4:
            hh, mm, ss, ms = args
            self.hh = hh
            self.mm = mm
            self.ss = ss
            self.ms = ms

    def __bool__(self) -> bool:
        return all(value is not None for value in [self.hh, self.mm, self.ss, self.ms])

    def __str__(self) -> str:
        if not self.__bool__():
            raise TypeError("Could not convert Timestamp to string due to some values being None.")
        return f"{str(self.hh).zfill(2)}:{str(self.mm).zfill(2)}:{str(self.ss).zfill(2)}.{str(self.ms).zfill(3)}"

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Timestamp):
            raise NotImplementedError
        return self.hh == other.hh and self.mm == other.mm and self.ss == other.ss and self.ms == other.ms


@dataclass
class VideoInfo:
    width: int
    height: int
    duration: Timestamp
    max_volume: float | Literal[False]


def get_video_info(path: Path) -> VideoInfo:
    def get_whd(path: Path) -> tuple[int, int, Timestamp]:
        def get_timestamp() -> Timestamp:
            duration_firstchoice = stream.get("duration", None)
            if duration_firstchoice:
                return Timestamp(float(duration_firstchoice))
            duration_secondchoice = data.get("format", {}).get("duration", None)
            if duration_secondchoice:
                return Timestamp(float(duration_secondchoice))
            duration_thirdchoice = sum(int(frame["duration"]) for frame in data.get("frames", []))  # counts frames, for aWebP/aJXL
            if duration_thirdchoice:
                return Timestamp(duration_thirdchoice / 1000)
            raise ValueError

        #fmt:off
        cmd_normal: list[str] = [  
            "ffprobe", "-v", "error",
            "-select_streams", "v:0",
            "-show_entries", "stream=width,height,duration",
            "-show_entries", "format=duration",
            "-of", "json",
            str(path),
        ]
        cmd_countframes: list[str] = [  
            "ffprobe", "-v", "error",
            "-select_streams", "v:0",
            "-show_frames",
            "-show_entries", "frame=duration",
            "-of", "json",
            str(path),
        ]
        #fmt:on

        logging.info(printable_command(cmd_normal))
        result = subprocess.run(cmd_normal, **subprocess_kwargs)  # type: ignore # necessary because mypy is stupid with overloads
        data = json.loads(result.stdout)

        stream = data["streams"][0]
        width = int(stream["width"])
        height = int(stream["height"])

        try:
            timestamp = get_timestamp()

        # this goofy double-trouble is needed because the second command is MUCH slower to run and we don't want that for every video
        # only for the videos that need this (e.g. animated-JXL, animated-WebP)
        except ValueError:
            logging.info(printable_command(cmd_countframes))
            result = subprocess.run(cmd_countframes, **subprocess_kwargs)  # type: ignore # necessary because mypy is stupid with overloads
            data = json.loads(result.stdout)
            timestamp = get_timestamp()

        logging.info("timestamp: %s", timestamp)

        return width, height, timestamp

    def get_max_volume(path: Path) -> float | Literal[False]:
        cmd: list[str] = [
            "ffmpeg",
            "-hide_banner",
            "-nostats",
            "-loglevel",
            "info",
            "-i",
            str(path),
            "-map",
            "0:a:0",
            "-vn",
            "-sn",
            "-dn",
            "-filter:a",
            "volumedetect",
            "-f",
            "null",
            "NUL",
        ]

        logging.info(printable_command(cmd))

        try:
            result = subprocess.run(cmd, **subprocess_kwargs)  # type: ignore # necessary because mypy is stupid with overloads
            string = result.stderr
        except subprocess.CalledProcessError as error:
            string = error.stderr
            if "Failed to set value '0:a:0' for option 'map': Invalid argument" in string:
                logging.info("The file %s had no audio detected, so audio will be ignored.", path)
                return False
            logging.error("The command %s failed to get max_volume with the following error message:\n%s", printable_command(cmd), string)
            raise error

        logging.debug(string)
        for line in string.split("\n"):
            if all(s in line for s in ("Parsed_volumedetect", "max_volume")):
                regex = re.search(r"max_volume: (\-?[\d]{1,5}\.[\d]{1}) dB", line)
                if not regex:
                    raise ValueError("Cannot determine max_volume for this file...")
                max_volume = float(regex.group(1))
                return max_volume
        raise ValueError("Cannot determine max_volume for this file...")

    subprocess_kwargs: dict[str, int | bool] = dict(
        capture_output=True,
        text=True,
        check=True,
    )
    if sys.platform == "win32":
        subprocess_kwargs["creationflags"] = subprocess.CREATE_NO_WINDOW  # supresses new window creation

    width, height, duration = get_whd(path)
    max_volume = get_max_volume(path)

    return VideoInfo(
        width=width,
        height=height,
        duration=duration,
        max_volume=max_volume,
    )
