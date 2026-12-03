import os
import time
import unittest
from types import SimpleNamespace
from unittest.mock import Mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt6.QtCore import Qt
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication

from smart_dashboard.ui.dashboard import DashboardWindow


class DashboardTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication([])
        cls.app.setQuitOnLastWindowClosed(False)

    def wait_until(self, condition):
        deadline = time.monotonic() + 3
        while not condition() and time.monotonic() < deadline:
            QTest.qWait(10)
        self.assertTrue(condition(), "Timed out waiting for a dashboard update")

    def open_window(self, weather=None, spotify=None):
        window = DashboardWindow(weather, spotify, windowed=True)
        window.show()

        def close():
            if not window.closing:
                workers = [worker for worker, _ in window.refresh_tasks]
                window.close()
                for worker in workers:
                    self.assertTrue(worker.wait(3000))
            QApplication.processEvents()

        self.addCleanup(close)
        return window

    def test_keyboard_navigation_in_offline_mode(self):
        window = self.open_window()
        self.assertEqual(window.right_stack.count(), 3)
        self.assertEqual((window.width(), window.height()), (1920, 480))
        self.assertIn("unavailable", window.clock_panel.weather_label.text().lower())
        window.activateWindow()
        self.wait_until(window.isActiveWindow)
        QTest.keyClick(window, Qt.Key.Key_Right)
        self.assertIs(window.right_stack.currentWidget(), window.weather_tab)
        QTest.keyClick(window, Qt.Key.Key_Left)
        self.assertIs(window.right_stack.currentWidget(), window.perf_tab)
        self.wait_until(lambda: window.perf_tab.sys_labels["MODEL"].text() != "—")

    def test_weather_updates_both_views_and_uses_forecast_local_time(self):
        weather = Mock()
        weather.fetch_full_weather.return_value = {
            "city": "Taipei",
            "current": {
                "time": "2030-02-01T10:00",
                "temp": 18,
                "humidity": 80,
                "code": 3,
                "icon": "⛅",
            },
            "condition_desc": "Cloudy",
            "hourly": [
                ("2030-02-01T09:00", 17, 10, 3),
                ("2030-02-01T10:00", 18, 10, 3),
            ],
            "daily": [("2030-02-01", 20, 16, 3)],
        }
        window = self.open_window(weather)
        self.wait_until(lambda: "Taipei" in window.clock_panel.weather_label.text())
        self.assertEqual(window.weather_tab.hourly_columns[0][0].text(), "10:00")
        self.assertEqual(window.weather_tab.daily_columns[0][0].text(), "Today")
        self.assertEqual((window.width(), window.height()), (1920, 480))
        weather.fetch_full_weather.assert_called_once()

    def test_spotify_toggles_from_server_state_and_clears_idle_playback(self):
        playing = True

        def playback():
            return {
                "track_name": "Example track",
                "is_playing": playing,
                "duration_ms": 120000,
                "progress_ms": 1000,
            }

        def pause():
            nonlocal playing
            playing = False

        def start():
            nonlocal playing
            playing = True

        spotify = SimpleNamespace(
            is_configured=True,
            fetch_current_playback=Mock(side_effect=playback),
            pause_playback=Mock(side_effect=pause),
            start_playback=Mock(side_effect=start),
            next_track=Mock(),
            previous_track=Mock(),
        )
        window = self.open_window(spotify=spotify)
        self.wait_until(lambda: window.spotify_tab.is_playing)
        window.spotify_tab.toggle_playback.emit()
        window.spotify_tab.toggle_playback.emit()
        self.wait_until(
            lambda: spotify.start_playback.called and window.spotify_tab.is_playing
        )
        spotify.pause_playback.assert_called_once()
        spotify.start_playback.assert_called_once()
        window.spotify_tab.update_ui({"idle": True})
        self.assertEqual(window.spotify_tab.time_label.text(), "0:00 / 0:00")
        self.assertFalse(window.spotify_tab.progress_timer.isActive())

    def test_close_waits_for_active_refresh(self):
        def fetch():
            time.sleep(0.25)
            return {"error": "Weather unavailable"}

        window = DashboardWindow(SimpleNamespace(fetch_full_weather=fetch), None)
        window.show()
        window.refresh_tasks[1][0].wait(1)
        closed = Mock()
        window.destroyed.connect(closed)
        self.assertFalse(window.close())
        self.wait_until(lambda: closed.called)
