import argparse
import socket
lazy import sys
lazy from pathlib import Path
lazy from typing import Literal, override

lazy from PySide6.QtCore import QMimeData, QProcess, Qt
lazy from PySide6.QtGui import QColor, QDragEnterEvent, QDropEvent
lazy from PySide6.QtWidgets import (
    QApplication,
    QColorDialog,
    QMainWindow,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

lazy from ffmpeg_crop_gui.core import encoders, gui_vars, media_info
lazy from ffmpeg_crop_gui.core.common import printable_command
lazy from ffmpeg_crop_gui.tabs import croptrim, inout, videofilter


def signal_ready(port: int) -> None:
    with socket.create_connection(("127.0.0.1", port)) as sock:
        print("READY!")
        sock.sendall(b"READY")


class GUI(QMainWindow):
    def __init__(self, processing_settings: gui_vars.ProcessingSettings, current_file_settings: gui_vars.CurrentFileSettings) -> None:
        super().__init__()
        self.setWindowTitle("FFmpeg Crop GUI")
        self.setMinimumSize(800, 480)
        self.resize(920, 600)
        self.setAcceptDrops(True)
        self.processing_settings = processing_settings
        self.current_file_settings = current_file_settings
        self.max_volume: float | Literal[False] = 0.0
        self.no_audio: bool = False
        self._progress_duration_seconds = 0.0
        self._progress_output_buffer = ""
        self._ffmpeg_stderr = ""
        self._ffmpeg_command: list[str] | None = None
        self._alpha_composite_retry_attempted = False
        self._build_ui()
        self.ffmpeg_process = QProcess(self)
        self.ffmpeg_process.readyReadStandardOutput.connect(self._read_ffmpeg_progress)
        self.ffmpeg_process.readyReadStandardError.connect(self._read_ffmpeg_stderr)
        self.ffmpeg_process.finished.connect(self._ffmpeg_finished)
        self.ffmpeg_process.errorOccurred.connect(self._ffmpeg_error)

    def _build_ui(self) -> None:
        central = QWidget()
        layout = QVBoxLayout(central)
        layout.setContentsMargins(8, 8, 8, 8)
        self.notebook = QTabWidget()
        self.inout = inout.InOut(self, self.processing_settings, self.current_file_settings)
        self.tab_crop = croptrim.CropTrim(self, self.processing_settings, self.current_file_settings)
        self.tab_videofilter = videofilter.VideofilterTab(self, self.processing_settings, self.current_file_settings)
        self.notebook.addTab(self.inout, "Input / Output")
        self.notebook.addTab(self.tab_crop, "Crop / Trim")
        self.notebook.addTab(self.tab_videofilter, "Video Filters")
        layout.addWidget(self.notebook, 1)

        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setFormat("Processing: %p%")
        self.progress_bar.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.progress_bar.hide()
        layout.addWidget(self.progress_bar)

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

    def grow_window_to_fit_contents(self) -> None:
        central_widget = self.centralWidget()
        if central_widget is None:
            return
        central_layout = central_widget.layout()
        if central_layout is not None:
            central_layout.activate()
        size_hint = self.sizeHint()
        if size_hint.isValid():
            self.resize(self.size().expandedTo(size_hint))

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

    def get_encoder_args_video_gif(self, video_encoder_settings: encoders.Gif) -> list[str]:
        args = ["-c:v", "gif"]
        args.extend(["-gifflags", str(video_encoder_settings.gifflags)])
        args.extend(["-gifimage", str(int(video_encoder_settings.gifimage))])
        args.extend(["-global_palette", str(int(video_encoder_settings.global_palette))])
        return args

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

    def get_encoder_args_video_libwebp(self, video_encoder_settings: encoders.Libwebp) -> list[str]:
        args = ["-c:v", "libwebp"]
        args.extend(["-lossless", str(int(video_encoder_settings.lossless))])
        args.extend(["-compression_level", str(video_encoder_settings.compression_level)])
        args.extend(["-quality", str(video_encoder_settings.quality)])
        args.extend(["-preset", str(video_encoder_settings.preset)])
        return args

    def get_encoder_args_video_libjxl(self, video_encoder_settings: encoders.Libjxl) -> list[str]:
        args = ["-c:v", "libjxl_anim"]
        args.extend(["-distance", str(video_encoder_settings.distance)])
        args.extend(["-effort", str(video_encoder_settings.effort)])
        args.extend(["-modular", str(int(video_encoder_settings.modular))])
        args.extend(["-f", "image2pipe"])  # required for animated libjxl to work at all
        args.extend(["-fps_mode", "passthrough"])  # required for reasonably sized jxl files
        return args

    def get_encoder_args_video(self) -> list[str]:
        selected_encoder = self.processing_settings.video.selected_encoder
        if selected_encoder == encoders.VideoEncoderEnum.GIF:
            return self.get_encoder_args_video_gif(self.processing_settings.video.encoder_settings.gif)
        elif selected_encoder == encoders.VideoEncoderEnum.LIBX264:
            return self.get_encoder_args_video_libx264(self.processing_settings.video.encoder_settings.libx264)
        elif selected_encoder == encoders.VideoEncoderEnum.LIBX265:
            return self.get_encoder_args_video_libx265(self.processing_settings.video.encoder_settings.libx265)
        elif selected_encoder == encoders.VideoEncoderEnum.LIBWEBP:
            return self.get_encoder_args_video_libwebp(self.processing_settings.video.encoder_settings.libwebp)
        elif selected_encoder == encoders.VideoEncoderEnum.LIBJXL:
            return self.get_encoder_args_video_libjxl(self.processing_settings.video.encoder_settings.libjxl)
        raise NotImplementedError(f"Encoder {selected_encoder} is not implemented.")

    def get_video_filter_args(self) -> list[str]:
        entry_strs: list[str] = []
        for filter_instance in self.current_file_settings.additional_filters:
            entry_strs.append(filter_instance.get_filter_args_str())
        return entry_strs

    @staticmethod
    def _timestamp_seconds(timestamp: media_info.Timestamp) -> float | None:
        if timestamp.hh is None or timestamp.mm is None or timestamp.ss is None or timestamp.ms is None:
            return None
        return timestamp.hh * 3600 + timestamp.mm * 60 + timestamp.ss + timestamp.ms / 1000

    def _read_ffmpeg_progress(self) -> None:
        output = memoryview(self.ffmpeg_process.readAllStandardOutput().data()).tobytes()
        self._progress_output_buffer += output.decode("ascii", errors="replace")
        lines = self._progress_output_buffer.splitlines(keepends=True)
        self._progress_output_buffer = ""
        if lines and not lines[-1].endswith(("\n", "\r")):
            self._progress_output_buffer = lines.pop()
        for line in lines:
            self._update_progress_from_line(line.strip())

    def _read_ffmpeg_stderr(self) -> None:
        output = memoryview(self.ffmpeg_process.readAllStandardError().data()).tobytes()
        self._ffmpeg_stderr += output.decode("utf-8", errors="replace")

    def _update_progress_from_line(self, line: str) -> None:
        key, separator, value = line.partition("=")
        if not separator or key != "out_time":
            return
        try:
            hours, minutes, seconds = value.split(":")
            elapsed_seconds = int(hours) * 3600 + int(minutes) * 60 + float(seconds)
        except ValueError:
            return
        if self._progress_duration_seconds <= 0:
            return
        progress = round(elapsed_seconds / self._progress_duration_seconds * 100)
        self.progress_bar.setValue(max(self.progress_bar.value(), min(progress, 100)))

    def _set_progress_result(self, success: bool) -> None:
        text, color = ("Completed", "#2e8b57") if success else ("Failed", "#c0392b")
        self.progress_bar.setFormat(text)
        self.progress_bar.setValue(100)
        self.progress_bar.setStyleSheet(f"QProgressBar {{ color: white; }} QProgressBar::chunk {{ background-color: {color}; }}")

    def _ffmpeg_finished(self, exit_code: int, exit_status: QProcess.ExitStatus) -> None:
        self._read_ffmpeg_progress()
        self._read_ffmpeg_stderr()
        if self._progress_output_buffer:
            self._update_progress_from_line(self._progress_output_buffer.strip())
            self._progress_output_buffer = ""
        if exit_status != QProcess.ExitStatus.NormalExit or exit_code:
            if self._try_alpha_composite_retry():
                return
            self.process_button.setEnabled(True)
            self._set_progress_result(False)
            QMessageBox.critical(self, "FFmpeg failed", f"FFmpeg exited with code {exit_code}.")
            return
        self.process_button.setEnabled(True)
        self._set_progress_result(True)

    def _alpha_composite_filter(self, color: QColor) -> str:
        red, green, blue = color.red(), color.green(), color.blue()
        height_is_even = self.current_file_settings.crop.height % 2 == 0
        width_is_even = self.current_file_settings.crop.width % 2 == 0
        if height_is_even and width_is_even:
            pixel_format = "yuv420p"
        elif width_is_even:
            pixel_format = "yuv422p"
        else:
            pixel_format = "yuv444p"

        return (
            "format=rgba,"
            f"geq=r='r(X,Y)*alpha(X,Y)/255+{red}*(1-alpha(X,Y)/255)':"
            f"g='g(X,Y)*alpha(X,Y)/255+{green}*(1-alpha(X,Y)/255)':"
            f"b='b(X,Y)*alpha(X,Y)/255+{blue}*(1-alpha(X,Y)/255)':"
            "a=255,"
            f"format={pixel_format}"
        )

    def _try_alpha_composite_retry(self) -> bool:
        if (
            self._alpha_composite_retry_attempted
            or self.processing_settings.video.selected_encoder != encoders.VideoEncoderEnum.LIBX265
            or "Loaded libx265 does not support alpha layer encoding." not in self._ffmpeg_stderr
            or self._ffmpeg_command is None
        ):
            return False

        message = QMessageBox(self)
        message.setWindowTitle("Alpha channel not supported")
        message.setText(
            "This x265 encoder cannot encode alpha transparency. Choose a background color to composite transparent areas against, then retry."
        )
        choose_color_button = message.addButton("Choose color...", QMessageBox.ButtonRole.AcceptRole)
        message.addButton(QMessageBox.StandardButton.Cancel)
        message.exec()
        if message.clickedButton() != choose_color_button:
            return False

        color = QColorDialog.getColor(QColor(Qt.GlobalColor.black), self, "Choose compositing background color")
        if not color.isValid():
            return False

        retry_command = self._ffmpeg_command.copy()
        composite_filter = self._alpha_composite_filter(color)
        try:
            filter_index = retry_command.index("-filter:v")
        except ValueError:
            filter_index = retry_command.index("-c:v")
            retry_command[filter_index:filter_index] = ["-filter:v", composite_filter]
        else:
            retry_command[filter_index + 1] = f"{composite_filter},{retry_command[filter_index + 1]}"

        self._alpha_composite_retry_attempted = True
        self._ffmpeg_stderr = ""
        self._progress_output_buffer = ""
        self.progress_bar.setValue(0)
        self.progress_bar.setFormat("Processing: %p%")
        self.progress_bar.setStyleSheet("")
        print(printable_command(retry_command))
        self.ffmpeg_process.start(retry_command[0], retry_command[1:])
        return True

    def _ffmpeg_error(self, error: QProcess.ProcessError) -> None:
        if error == QProcess.ProcessError.FailedToStart:
            self.process_button.setEnabled(True)
            self._set_progress_result(False)
            QMessageBox.critical(self, "FFmpeg could not start", self.ffmpeg_process.errorString())

    def process(self) -> None:
        file = self.processing_settings.file
        if not file:
            QMessageBox.critical(self, "No file selected", "You haven't selected a file to convert.")
            return

        video_copy = not self.processing_settings.video.force_reencoding
        audio_copy = True

        output = self.processing_settings.output
        if output.directory is None or not output.directory.is_dir():
            QMessageBox.critical(self, "Invalid output directory", "Select an existing output directory.")
            return
        if not output.filename or Path(output.filename).name != output.filename or output.filename in {".", ".."}:
            QMessageBox.critical(self, "Invalid output filename", "Enter a filename without a directory.")
            return
        compatible_encoders = encoders.VIDEO_ENCODERS_BY_CONTAINER[output.container]
        if self.processing_settings.video.selected_encoder not in compatible_encoders:
            QMessageBox.critical(self, "Incompatible encoder", f"The selected encoder is not supported by the {output.container} container.")
            return
        output_file = output.directory / f"{output.filename}.{output.container.value}"
        if output_file.resolve() == file.resolve():
            QMessageBox.critical(self, "Invalid output file", "The output file cannot be the same as the input file.")
            return

        timestamps = self.get_timestamps()
        if timestamps is False:
            return
        timestamp_start, timestamp_end = timestamps
        width, height, left_top_x, left_top_y = self.get_crop()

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

        if self.no_audio:
            audio_copy = False
        elif self.processing_settings.audio.normalize:
            target_value = self.processing_settings.audio.normalize_value_dbfs
            cmd.extend(["-filter:a", f"volume={-1 * self.max_volume + target_value}dB"])
            audio_copy = False

        cmd.extend(self.get_encoder_args_video() if not video_copy else ["-c:v", "copy"])
        if audio_copy:
            cmd.extend(["-c:a", "copy"])
        cmd.extend(["-progress", "pipe:1", "-nostats"])
        cmd.append(str(output_file))

        print("=" * 20)
        print(self.processing_settings)
        print(self.current_file_settings)
        print(printable_command(cmd))
        start_seconds = self._timestamp_seconds(timestamp_start)
        end_seconds = self._timestamp_seconds(timestamp_end)
        if start_seconds is None or end_seconds is None:
            QMessageBox.critical(self, "Invalid timestamps", "Timestamp values must be valid numbers.")
            return
        self._progress_duration_seconds = end_seconds - start_seconds
        self._progress_output_buffer = ""
        self._ffmpeg_stderr = ""
        self._ffmpeg_command = cmd
        self._alpha_composite_retry_attempted = False
        self.progress_bar.setValue(0)
        self.progress_bar.setFormat("Processing: %p%")
        self.progress_bar.setStyleSheet("")
        self.progress_bar.show()
        self.process_button.setEnabled(False)
        self.ffmpeg_process.start(cmd[0], cmd[1:])


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--ready-port", type=int)
    args = parser.parse_args()
    ready_port = args.ready_port

    app = QApplication(sys.argv)
    app.setApplicationName("FFmpeg Crop GUI")
    processing_settings = gui_vars.ProcessingSettings()
    current_file_settings = gui_vars.CurrentFileSettings()
    gui = GUI(processing_settings, current_file_settings)
    gui.show()
    if ready_port is not None:
        signal_ready(ready_port)
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
