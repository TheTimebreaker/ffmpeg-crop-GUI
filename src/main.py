lazy import atexit
lazy import shlex
lazy import subprocess
lazy import sys
lazy from pathlib import Path
lazy from typing import Literal, override

lazy from PySide6.QtCore import QMimeData
lazy from PySide6.QtGui import QDragEnterEvent, QDropEvent
lazy from PySide6.QtWidgets import (
    QApplication,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)
lazy from send2trash import send2trash

lazy from core import encoders, gui_vars, media_info
lazy from tabs import croptrim, inout, videofilter

# TODO: dont reset encoder settings
# TODO: add reset encoder settings button
# TODO: audio encoder
# TODO: progress bar


def printable_command(cmd: list[str]) -> str:
    if sys.platform == "win32":
        return subprocess.list2cmdline(cmd)
    return shlex.join(cmd)


def ffmpeg_drawtext_escape(text: str) -> str:
    return text.replace("\\", "\\\\").replace(":", "\\:").replace("%", "%%").replace("'", "\\'")


class GUI(QMainWindow):
    def __init__(self, processing_settings: gui_vars.ProcessingSettings, current_file_settings: gui_vars.CurrentFileSettings) -> None:
        super().__init__()
        self.setWindowTitle("FFmpeg Crop GUI")
        self.setMinimumSize(800, 480)
        self.resize(920, 600)
        self.setAcceptDrops(True)
        self.cleanup_files: list[Path] = []
        self.processing_settings = processing_settings
        self.current_file_settings = current_file_settings
        self.max_volume = 0.0
        self._build_ui()

    def _build_ui(self) -> None:
        central = QWidget()
        layout = QVBoxLayout(central)
        layout.setContentsMargins(8, 8, 8, 8)
        self.notebook = QTabWidget()
        self.inout = inout.InOut(self, self.processing_settings, self.current_file_settings)
        self.tab_crop = croptrim.CropTrim(self, self.processing_settings, self.current_file_settings)
        self.tab_videofilter = videofilter.Videofilter(self, self.processing_settings, self.current_file_settings)
        self.notebook.addTab(self.inout, "Input / Output")
        self.notebook.addTab(self.tab_crop, "Crop / Trim")
        self.notebook.addTab(self.tab_videofilter, "Video Filters")
        layout.addWidget(self.notebook, 1)

        self.process_button = QPushButton("Process")
        self.process_button.clicked.connect(self.process)
        layout.addWidget(self.process_button)
        self.setCentralWidget(central)

    def _reset_to_defaults(self) -> None:
        self.current_file_settings.reset_to_defaults()
        self.sync_controls()

    def sync_controls(self) -> None:
        self.inout.sync_controls()
        self.tab_crop.sync_controls()
        self.tab_videofilter.update_videofilter_preview()

    @override
    def dragEnterEvent(self, event: QDragEnterEvent) -> None:
        if self._dropped_file(event.mimeData()):
            event.acceptProposedAction()
        else:
            event.ignore()

    @override
    def dropEvent(self, event: QDropEvent) -> None:
        path = self._dropped_file(event.mimeData())
        if path:
            self.inout.set_file(path)
            event.acceptProposedAction()
        else:
            event.ignore()

    @staticmethod
    def _dropped_file(mime_data: QMimeData) -> str | None:
        if not mime_data.hasUrls():
            return None
        for url in mime_data.urls():
            if url.isLocalFile():
                return url.toLocalFile()
        return None

    def get_timestamps(self) -> tuple[media_info.Timestamp, media_info.Timestamp] | Literal[False]:
        try:
            values = self.current_file_settings.trim
            start = media_info.Timestamp(values.hh_start, values.mm_start, values.ss_start, values.ms_start)
            end = media_info.Timestamp(values.hh_end, values.mm_end, values.ss_end, values.ms_end)
        except TypeError, ValueError:
            QMessageBox.critical(self, "Invalid timestamps", "Timestamp values must be valid numbers.")
            return False
        return start, end

    def get_crop(self) -> tuple[int, int, int, int]:
        values = self.current_file_settings.crop
        return (
            values.width,
            values.height,
            values.left_top_x,
            values.left_top_y,
        )

    def get_encoder_args_video_libx264(self, video_encoder_settings: encoders.Libx264) -> list[str]:
        args = ["-c:v", "libx264"]
        crf = video_encoder_settings.crf
        args.extend(["-crf", str(crf)])
        preset = video_encoder_settings.preset
        args.extend(["-preset", str(preset)])
        tune = video_encoder_settings.tune
        if not tune == encoders.Libx264Tune.DEFAULT:
            args.extend(["-tune", str(tune)])
        return args

    def get_encoder_args_video_libx265(self, video_encoder_settings: encoders.Libx265) -> list[str]:
        args = ["-c:v", "libx265"]
        crf = video_encoder_settings.crf
        args.extend(["-crf", str(crf)])
        preset = video_encoder_settings.preset
        args.extend(["-preset", str(preset)])
        tune = video_encoder_settings.tune
        if not tune == encoders.Libx265Tune.DEFAULT:
            args.extend(["-tune", str(tune)])
        return args

    def get_encoder_args_video(self) -> list[str]:
        selected_encoder = self.processing_settings.video.selected_encoder
        if selected_encoder == encoders.VideoEncoderEnum.LIBX264:
            return self.get_encoder_args_video_libx264(self.processing_settings.video.encoder_settings.libx264)
        elif selected_encoder == encoders.VideoEncoderEnum.LIBX265:
            return self.get_encoder_args_video_libx265(self.processing_settings.video.encoder_settings.libx265)
        raise NotImplementedError(f"Encoder {selected_encoder} is not implemented.")

    def get_video_filter_args(self) -> list[str]:
        # entry_strs: list[str] = []  # ruff: noqa: ERA001 #TODO
        # for filter_name, individual_call in self.gui_vars.video_filter_args:
        #     entry_args: list[str] = []
        #     for arg_name, arg_val in individual_call.items():
        #         if filter_name == "drawtext" and arg_name == "text":
        #             path = Path(f"text_{uuid.uuid4()}.tmp.txt").resolve()
        #             self.cleanup_files.append(path)
        #             path.write_text(arg_val.replace("\\n", "\n"), encoding="utf-8", newline="\n")
        #             entry_args.append(f"textfile='{ffmpeg_drawtext_escape(str(path))}'")
        #         else:
        #             entry_args.append(f"{arg_name}='{ffmpeg_drawtext_escape(arg_val)}'")
        #     entry_strs.append(f"{filter_name}={':'.join(entry_args)}")
        # return entry_strs
        return []

    def process(self) -> None:
        file = self.processing_settings.file
        if not file:
            QMessageBox.critical(self, "No file selected", "You haven't selected a file to convert.")
            return

        timestamps = self.get_timestamps()
        if timestamps is False:
            return
        timestamp_start, timestamp_end = timestamps
        width, height, left_top_x, left_top_y = self.get_crop()

        video_copy = not self.processing_settings.video.force_reencoding
        audio_copy = True
        cmd = ["ffmpeg", "-i", str(file), "-y"]

        trim_settings = self.current_file_settings.trim
        if trim_settings.enabled:
            if timestamp_start != media_info.Timestamp(0, 0, 0, 0):
                cmd.extend(["-ss", str(timestamp_start)])
                video_copy = False
            original_end = media_info.Timestamp(
                trim_settings.original_hh_end,
                trim_settings.original_mm_end,
                trim_settings.original_ss_end,
                trim_settings.original_ms_end,
            )
            if timestamp_end != original_end:
                cmd.extend(["-to", str(timestamp_end)])
                video_copy = False

        video_filters: list[str] = []
        crop_settings = self.current_file_settings.crop
        if crop_settings.enabled and (
            width != crop_settings.original_width
            or height != crop_settings.original_height
            or left_top_x != crop_settings.original_left_top_x
            or left_top_y != crop_settings.original_left_top_y
        ):
            video_filters.append(f"crop={width}:{height}:{left_top_x}:{left_top_y}")
            video_copy = False
        if self.current_file_settings.additional_filters:
            video_filters.extend(self.get_video_filter_args())
            video_copy = False
        if video_filters:
            cmd.extend(["-filter:v", ",".join(video_filters)])

        if self.processing_settings.audio.normalize:
            cmd.extend(["-filter:a", f"volume={-1 * self.max_volume - 1}dB"])
            audio_copy = False

        cmd.extend(self.get_encoder_args_video() if not video_copy else ["-c:v", "copy"])
        if audio_copy:
            cmd.extend(["-c:a", "copy"])
        output_file = file.with_stem(file.stem + "-cropped")
        cmd.append(str(output_file))

        print("=" * 20)
        print(self.processing_settings)
        print(self.current_file_settings)
        print(printable_command(cmd))
        try:
            if sys.platform == "win32":
                result = subprocess.run(cmd, creationflags=subprocess.CREATE_NO_WINDOW, check=False)
            else:
                result = subprocess.run(cmd, check=False)
        except OSError as error:
            QMessageBox.critical(self, "FFmpeg could not start", str(error))
            return
        if result.returncode:
            QMessageBox.critical(self, "FFmpeg failed", f"FFmpeg exited with code {result.returncode}.")
        else:
            QMessageBox.information(self, "Processing complete", f"Output saved to:\n{output_file}")


def cleanup(gui: GUI) -> None:
    for path in gui.cleanup_files:
        try:
            send2trash(path)
        except OSError as error:
            print(f"Could not remove temporary file {path}: {error}")


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("FFmpeg Crop GUI")
    processing_settings = gui_vars.ProcessingSettings()
    current_file_settings = gui_vars.CurrentFileSettings()
    gui = GUI(processing_settings, current_file_settings)
    atexit.register(cleanup, gui)
    gui.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
