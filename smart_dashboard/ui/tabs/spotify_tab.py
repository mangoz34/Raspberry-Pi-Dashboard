import logging

from PyQt6.QtCore import QEvent, Qt, QTimer, QUrl, pyqtSignal
from PyQt6.QtGui import QFont, QPainter, QPainterPath, QPixmap
from PyQt6.QtNetwork import QNetworkAccessManager, QNetworkRequest
from PyQt6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from smart_dashboard.config import ASSETS_DIR


class SpotifyTab(QWidget):
    track_ended = pyqtSignal()
    next_track = pyqtSignal()
    prev_track = pyqtSignal()
    toggle_playback = pyqtSignal()

    def __init__(self):
        super().__init__()
        self.logger = logging.getLogger("SpotifyTab")
        self.current_cover_url = ""
        self.cover_request = None
        self.has_playback = False

        self.current_progress_ms = 0
        self.current_duration_ms = 0
        self.is_playing = False

        self.touch_start_pos = None

        self.network_manager = QNetworkAccessManager(self)
        self.network_manager.finished.connect(self._on_image_downloaded)

        self._setup_ui()

        self.progress_timer = QTimer(self)
        self.progress_timer.timeout.connect(self._increment_progress)

    def _setup_ui(self):
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setStyleSheet(
            "SpotifyTab { background-color: #121212; border-radius: 20px; } QLabel { background: transparent; }"
        )

        main_layout = QHBoxLayout(self)
        main_layout.setContentsMargins(35, 20, 35, 20)
        main_layout.setSpacing(30)

        # --- Left Side: Album Cover (Smart Touch Zone) ---
        self.cover_label = QLabel(self)
        self.cover_label.setFixedSize(365, 365)
        self.cover_label.setStyleSheet(
            "background-color: #282828; border-radius: 20px;"
        )
        self.cover_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.cover_label.setText("No Cover")

        self.cover_label.installEventFilter(self)

        main_layout.addWidget(self.cover_label)

        right_layout = QVBoxLayout()
        right_layout.setAlignment(Qt.AlignmentFlag.AlignVCenter)
        right_layout.setSpacing(10)

        self.track_label = QLabel("Waiting for Spotify...", self)
        self.track_label.setFont(QFont("Arial", 48, QFont.Weight.Bold))
        self.track_label.setStyleSheet("color: white;")
        self.track_label.setWordWrap(True)
        self.track_label.setSizePolicy(
            QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred
        )
        right_layout.addWidget(self.track_label)

        right_layout.addSpacing(20)

        self.artist_label = QLabel("Artist\n\nAlbum", self)
        self.artist_label.setFont(QFont("Arial", 24))
        self.artist_label.setStyleSheet("color: #B3B3B3; line-height: 1.0;")
        self.artist_label.setWordWrap(True)
        self.artist_label.setSizePolicy(
            QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred
        )
        right_layout.addWidget(self.artist_label)

        right_layout.addSpacing(24)

        self.progress_bar = QProgressBar(self)
        self.progress_bar.setFixedHeight(10)
        self.progress_bar.setTextVisible(False)
        self.progress_bar.setStyleSheet("""
            QProgressBar {
                background-color: #535353;
                border-radius: 5px;
            }
            QProgressBar::chunk {
                background-color: #1DB954;
                border-radius: 5px;
            }
        """)
        right_layout.addWidget(self.progress_bar)

        self.time_label = QLabel("0:00 / 0:00", self)
        self.time_label.setFont(QFont("Arial", 16))
        self.time_label.setStyleSheet("color: #B3B3B3;")
        self.time_label.setAlignment(Qt.AlignmentFlag.AlignRight)
        right_layout.addWidget(self.time_label)

        main_layout.addLayout(right_layout, 1)
        self.logo_label = QLabel(self)

        logo_path = str(ASSETS_DIR / "spotify_logo.png")
        logo_pixmap = QPixmap(logo_path)

        if not logo_pixmap.isNull():
            scaled_logo = logo_pixmap.scaled(
                50,
                50,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
            self.logo_label.setPixmap(scaled_logo)
        else:
            self.logger.warning("Spotify logo unavailable: %s", logo_path)
            self.logo_label.setText("Spotify")
            self.logo_label.setStyleSheet(
                "color: #1DB954; font-weight: bold; font-size: 24px;"
            )

        self.logo_label.adjustSize()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        # 🎯 鎖定在右上角：X 座標 = 總寬度 - Logo寬度 - 右邊距(40)
        # Y 座標 = 上邊距(30)
        if hasattr(self, "logo_label"):
            x_pos = self.width() - self.logo_label.width() - 40
            y_pos = 30
            self.logo_label.move(x_pos, y_pos)

    def eventFilter(self, source, event):
        if source == self.cover_label:
            if event.type() == QEvent.Type.MouseButtonPress:
                if self.has_playback:
                    self.touch_start_pos = event.position()
                    return True

            elif (
                event.type() == QEvent.Type.MouseButtonRelease
                and self.touch_start_pos is not None
            ):
                delta = event.position() - self.touch_start_pos
                if abs(delta.x()) > 50 and abs(delta.x()) > abs(delta.y()):
                    if delta.x() > 0:
                        self.prev_track.emit()
                    else:
                        self.next_track.emit()
                elif abs(delta.x()) < 10 and abs(delta.y()) < 10:
                    self.toggle_playback.emit()

                self.touch_start_pos = None
                return True

        return super().eventFilter(source, event)

    def _increment_progress(self):
        if self.is_playing:
            self.current_progress_ms += 1000
            if self.current_progress_ms >= self.current_duration_ms:
                self.current_progress_ms = self.current_duration_ms
                self.progress_timer.stop()
                self.track_ended.emit()
            self._update_progress_bar_ui()

    def _update_progress_bar_ui(self):
        self.progress_bar.setRange(0, max(1, self.current_duration_ms))
        self.progress_bar.setValue(self.current_progress_ms)
        cur_min, cur_sec = divmod(self.current_progress_ms // 1000, 60)
        dur_min, dur_sec = divmod(self.current_duration_ms // 1000, 60)
        self.time_label.setText(f"{cur_min}:{cur_sec:02d} / {dur_min}:{dur_sec:02d}")

    def update_ui(self, data: dict):
        self.setToolTip(data.get("command_error", ""))
        self.has_playback = not (data.get("error") or data.get("idle"))
        if not self.has_playback:
            self.track_label.setText(
                "Spotify unavailable" if data.get("error") else "Nothing playing"
            )
            self.artist_label.setText(
                data.get("command_error")
                or data.get("error")
                or "Start playback in Spotify."
            )
            self.is_playing = False
            self.progress_timer.stop()
            self.current_duration_ms = self.current_progress_ms = 0
            self._update_progress_bar_ui()
            self._set_cover("")
            return

        self.track_label.setText(data.get("track_name", "Unknown Track"))
        artist = data.get("artist_name", "Unknown Artist")
        album = data.get("album_name", "Unknown Album")
        self.artist_label.setText(data.get("command_error") or f"{artist}\n\n{album}")

        self.is_playing = data.get("is_playing", False)
        self.current_progress_ms = data.get("progress_ms", 0)
        self.current_duration_ms = data.get("duration_ms", 1)

        self._update_progress_bar_ui()

        if self.is_playing and self.current_progress_ms < self.current_duration_ms:
            self.progress_timer.start(1000)
        else:
            self.progress_timer.stop()

        self._set_cover(data.get("cover_url", ""))

    def _set_cover(self, url):
        if url == self.current_cover_url:
            return
        previous_reply = self.cover_request
        self.cover_request = None
        self.current_cover_url = url
        if previous_reply is not None:
            previous_reply.abort()
        self.cover_label.setText("No Cover")
        if url:
            request = QNetworkRequest(QUrl(url))
            request.setTransferTimeout(5000)
            self.cover_request = self.network_manager.get(request)

    def _get_rounded_pixmap(self, pixmap: QPixmap, radius: int = 15) -> QPixmap:
        rounded = QPixmap(pixmap.size())
        rounded.fill(Qt.GlobalColor.transparent)
        painter = QPainter(rounded)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        path = QPainterPath()
        path.addRoundedRect(0, 0, pixmap.width(), pixmap.height(), radius, radius)
        painter.setClipPath(path)
        painter.drawPixmap(0, 0, pixmap)
        painter.end()
        return rounded

    def _on_image_downloaded(self, reply):
        if reply is self.cover_request:
            self.cover_request = None
            pixmap = QPixmap()
            if reply.error() == reply.NetworkError.NoError and pixmap.loadFromData(
                reply.readAll()
            ):
                scaled = pixmap.scaled(
                    self.cover_label.size(),
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation,
                )
                self.cover_label.setPixmap(self._get_rounded_pixmap(scaled))
            else:
                self.current_cover_url = ""
        reply.deleteLater()
