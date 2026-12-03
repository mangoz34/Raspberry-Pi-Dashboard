"""Dashboard layout, navigation, and background refresh scheduling."""

import logging
from collections import deque

from PyQt6.QtCore import Qt, QThread, QTimer, pyqtSignal
from PyQt6.QtGui import QKeySequence, QShortcut
from PyQt6.QtWidgets import QHBoxLayout, QStackedWidget, QWidget

from smart_dashboard.backend.hardware_collector import HardwareCollector
from smart_dashboard.ui.panels.clock_panel import ClockPanel
from smart_dashboard.ui.tabs.performance_tab import PerformanceTab
from smart_dashboard.ui.tabs.spotify_tab import SpotifyTab
from smart_dashboard.ui.tabs.weather_tab import WeatherTab

logger = logging.getLogger(__name__)


class RefreshWorker(QThread):
    data_updated = pyqtSignal(dict)

    def __init__(self, parent):
        super().__init__(parent)
        self.operation = None

    def run(self):
        try:
            data = self.operation()
        except Exception:
            logger.exception("Dashboard refresh failed")
            data = {"error": "Refresh failed."}
        self.data_updated.emit(data)


class DashboardWindow(QWidget):
    def __init__(self, weather, spotify, *, windowed=False):
        super().__init__()
        self.swipe_start_pos = None
        self.closing = False
        self.refresh_tasks = []
        self.spotify_commands = deque()

        self.setWindowTitle("Smart Dashboard")
        self.resize(1920, 480)
        self.setObjectName("Dashboard")
        self.setStyleSheet("#Dashboard { background-color: #202020; }")
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        if not windowed:
            self.setWindowFlags(Qt.WindowType.FramelessWindowHint)

        self.clock_panel = ClockPanel()
        self.perf_tab = PerformanceTab()
        self.weather_tab = WeatherTab()
        self.spotify_tab = SpotifyTab()
        self.right_stack = QStackedWidget()
        for tab in (self.perf_tab, self.weather_tab, self.spotify_tab):
            self.right_stack.addWidget(tab)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(20)
        layout.addWidget(self.clock_panel)
        layout.addWidget(self.right_stack)
        self.weather_tab.swipe_horizontal.connect(self._handle_tab_swipe)
        QShortcut(
            QKeySequence("Left"), self, activated=lambda: self._handle_tab_swipe(1)
        )
        QShortcut(
            QKeySequence("Right"), self, activated=lambda: self._handle_tab_swipe(-1)
        )
        QShortcut(QKeySequence("Escape"), self, activated=self.close)

        self._add_refresh(
            2000, HardwareCollector().fetch_system_stats, self._update_hardware
        )
        if weather is None:
            self._update_weather({"error": "Offline mode"})
        else:
            self._add_refresh(900000, weather.fetch_full_weather, self._update_weather)
        self.spotify = spotify
        if spotify is None:
            self.spotify_tab.update_ui({"error": "Offline mode"})
        elif not spotify.is_configured:
            self.spotify_tab.update_ui(spotify.fetch_current_playback())
        else:
            self.spotify_worker, self.spotify_timer = self._add_refresh(
                5000,
                spotify.fetch_current_playback,
                self.spotify_tab.update_ui,
            )
            self.spotify_worker.finished.connect(self._run_spotify_command)
            self.spotify_tab.track_ended.connect(self._refresh_spotify)
            self.spotify_tab.next_track.connect(
                lambda: self._queue_spotify_command("next_track")
            )
            self.spotify_tab.prev_track.connect(
                lambda: self._queue_spotify_command("previous_track")
            )
            self.spotify_tab.toggle_playback.connect(
                lambda: self._queue_spotify_command("toggle")
            )

    def _add_refresh(self, interval, operation, on_data):
        worker = RefreshWorker(self)
        worker.data_updated.connect(on_data)
        worker.finished.connect(self._finish_close)
        timer = QTimer(self)
        timer.timeout.connect(lambda: self._start_refresh(worker, operation))
        self.refresh_tasks.append((worker, timer))
        timer.start(interval)
        self._start_refresh(worker, operation)
        return worker, timer

    def _start_refresh(self, worker, operation):
        if not self.closing and not worker.isRunning():
            worker.operation = operation
            worker.start()

    def _update_hardware(self, data):
        if not data.get("error"):
            self.perf_tab.update_ui(data)

    def _update_weather(self, data):
        self.clock_panel.update_weather(data)
        self.weather_tab.update_ui(data)

    def _refresh_spotify(self):
        self._start_refresh(self.spotify_worker, self.spotify.fetch_current_playback)
        self.spotify_timer.start()

    def _queue_spotify_command(self, command):
        if not self.closing and len(self.spotify_commands) < 5:
            self.spotify_commands.append(command)
            self._run_spotify_command()

    def _run_spotify_command(self):
        if self.closing or self.spotify_worker.isRunning() or not self.spotify_commands:
            return

        name = self.spotify_commands.popleft()
        if name == "toggle":
            name = "pause_playback" if self.spotify_tab.is_playing else "start_playback"
        command = getattr(self.spotify, name)

        def apply_command():
            error = command()
            data = self.spotify.fetch_current_playback()
            if error:
                data["command_error"] = error
            return data

        self._start_refresh(self.spotify_worker, apply_command)
        self.spotify_timer.start()

    def _handle_tab_swipe(self, direction):
        index = self.right_stack.currentIndex() - direction
        if 0 <= index < self.right_stack.count():
            self.right_stack.setCurrentIndex(index)

    def mousePressEvent(self, event):
        self.swipe_start_pos = event.position()
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event):
        if self.swipe_start_pos is not None:
            delta = event.position() - self.swipe_start_pos
            if abs(delta.x()) > 100 and abs(delta.x()) > abs(delta.y()):
                self._handle_tab_swipe(-1 if delta.x() < 0 else 1)
        self.swipe_start_pos = None
        super().mouseReleaseEvent(event)

    def closeEvent(self, event):
        self.closing = True
        for _, timer in self.refresh_tasks:
            timer.stop()
        if any(worker.isRunning() for worker, _ in self.refresh_tasks):
            event.ignore()
            self.setEnabled(False)
        else:
            event.accept()

    def _finish_close(self):
        if self.closing:
            self.close()
