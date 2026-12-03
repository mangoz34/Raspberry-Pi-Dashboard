from datetime import datetime

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from smart_dashboard.backend.weather_client import weather_condition


class WeatherTab(QWidget):
    swipe_horizontal = pyqtSignal(int)

    def __init__(self):
        super().__init__()
        self.swipe_start_pos = None
        self._setup_ui()

    def _get_gradient_by_code(self, code):

        if code == 0:
            return "qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #4A90E2, stop:1 #1C5898)"

        elif code in [1, 2, 3, 45, 48]:
            return "qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #586E8C, stop:1 #3B4D66)"

        elif code in [71, 73, 75, 77, 85, 86]:
            return "qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #7597B0, stop:1 #4E6E8A)"

        elif code in [51, 53, 55, 56, 57, 61, 63, 65, 66, 67, 80, 81, 82, 95, 96, 99]:
            return "qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #2C3E50, stop:1 #1A252F)"

        else:
            return "qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #586E8C, stop:1 #3B4D66)"

    def _setup_ui(self):
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setStyleSheet(
            "WeatherTab { background-color: #121212; border-radius: 20px; } QLabel { background: transparent; }"
        )
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(30, 20, 30, 20)

        self.card_frame = QFrame()
        self.card_frame.setStyleSheet("""
            QFrame {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #586E8C, stop:1 #3B4D66);
                border-radius: 25px;
            }
        """)
        card_layout = QVBoxLayout(self.card_frame)
        card_layout.setContentsMargins(40, 26, 40, 26)

        # TOP SECTION: Current Weather Info
        top_layout = QHBoxLayout()

        left_info_layout = QVBoxLayout()
        self.condition_label = QLabel("Loading...")
        self.condition_label.setFont(QFont("Arial", 48, QFont.Weight.Bold))
        self.condition_label.setStyleSheet("color: white; background: transparent;")

        self.details_label = QLabel("--   💧 --%")
        self.details_label.setFont(QFont("Arial", 22, QFont.Weight.Medium))
        self.details_label.setStyleSheet(
            "color: rgba(255, 255, 255, 0.8); background: transparent;"
        )

        left_info_layout.addWidget(self.condition_label)
        left_info_layout.addWidget(self.details_label)
        left_info_layout.addStretch()

        right_info_layout = QVBoxLayout()
        right_info_layout.setAlignment(
            Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignTop
        )
        right_info_layout.setSpacing(0)

        self.current_temp_label = QLabel("--°")
        self.current_temp_label.setFont(QFont("Arial", 60, QFont.Weight.Bold))
        self.current_temp_label.setStyleSheet("color: white; background: transparent;")
        self.current_temp_label.setAlignment(
            Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignBottom
        )

        self.high_low_label = QLabel("↑ --°   ↓ --°")
        self.high_low_label.setFont(QFont("Arial", 20, QFont.Weight.Bold))
        self.high_low_label.setStyleSheet(
            "color: rgba(255, 255, 255, 0.8); background: transparent; padding-right: 12px;"
        )
        self.high_low_label.setAlignment(
            Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignTop
        )

        right_info_layout.addWidget(self.current_temp_label)
        right_info_layout.addWidget(self.high_low_label)
        right_info_layout.addStretch()

        top_layout.addLayout(left_info_layout)
        top_layout.addLayout(right_info_layout)

        card_layout.addLayout(top_layout)

        line = QFrame()
        line.setFrameShape(QFrame.Shape.HLine)
        line.setStyleSheet(
            "background-color: rgba(255, 255, 255, 0.2); margin-top: 20px; margin-bottom: 20px;"
        )
        line.setFixedHeight(1)
        card_layout.addWidget(line)

        # BOTTOM SECTION: Stacked Widget for Hourly/Daily
        self.stacked_widget = QStackedWidget()
        self.stacked_widget.setStyleSheet("background: transparent;")

        # Page 0: Hourly Forecast
        self.page_hourly = QWidget()
        self.layout_hourly = QHBoxLayout(self.page_hourly)
        self.layout_hourly.setContentsMargins(0, 0, 0, 0)
        self.hourly_columns = []
        for _ in range(7):
            col_layout, lbls = self._create_forecast_column("--", "☁️", "--°", "--%")
            self.layout_hourly.addLayout(col_layout)
            self.hourly_columns.append(lbls)
        self.stacked_widget.addWidget(self.page_hourly)

        # Page 1: Daily Forecast
        self.page_daily = QWidget()
        self.layout_daily = QHBoxLayout(self.page_daily)
        self.layout_daily.setContentsMargins(0, 0, 0, 0)
        self.daily_columns = []
        for _ in range(7):
            col_layout, lbls = self._create_forecast_column("--", "☁️", "--°", "--°")
            self.layout_daily.addLayout(col_layout)
            self.daily_columns.append(lbls)
        self.stacked_widget.addWidget(self.page_daily)

        card_layout.addWidget(self.stacked_widget)
        main_layout.addWidget(self.card_frame)

    def _create_forecast_column(self, title, icon, temp, subtext):
        col = QVBoxLayout()
        col.setAlignment(Qt.AlignmentFlag.AlignCenter)
        col.setSpacing(8)

        lbl_title = QLabel(title)
        lbl_title.setFont(QFont("Arial", 20, QFont.Weight.Bold))
        lbl_title.setStyleSheet("color: white;")
        lbl_title.setAlignment(Qt.AlignmentFlag.AlignCenter)

        lbl_icon = QLabel(icon)
        lbl_icon.setFont(QFont("Arial", 36))
        lbl_icon.setAlignment(Qt.AlignmentFlag.AlignCenter)

        lbl_temp = QLabel(temp)
        lbl_temp.setFont(QFont("Arial", 24, QFont.Weight.Bold))
        lbl_temp.setStyleSheet("color: white;")
        lbl_temp.setAlignment(Qt.AlignmentFlag.AlignCenter)

        lbl_sub = QLabel(subtext)
        lbl_sub.setFont(QFont("Arial", 18, QFont.Weight.Bold))
        lbl_sub.setStyleSheet("color: rgba(255, 255, 255, 0.7);")
        lbl_sub.setAlignment(Qt.AlignmentFlag.AlignCenter)

        col.addWidget(lbl_title)
        col.addWidget(lbl_icon)
        col.addWidget(lbl_temp)
        col.addWidget(lbl_sub)

        return col, (lbl_title, lbl_icon, lbl_temp, lbl_sub)

    # DATA UPDATE LOGIC
    @staticmethod
    def _format_value(value, suffix):
        return f"{value:.0f}{suffix}" if value is not None else f"—{suffix}"

    def _update_forecast(self, columns, rows, hourly):
        for index, (title, icon, temp, subtext) in enumerate(columns):
            if index >= len(rows):
                for label in (title, icon, temp, subtext):
                    label.setText("—")
                continue

            date, high, low_or_pop, code = rows[index]
            stamp = datetime.fromisoformat(date)
            if hourly:
                title.setText(stamp.strftime("%H:%M"))
            else:
                title.setText("Today" if index == 0 else stamp.strftime("%a"))
            icon.setText(weather_condition(code)[1])
            temp.setText(self._format_value(high, "°"))
            subtext.setText(self._format_value(low_or_pop, "%" if hourly else "°"))

    def update_ui(self, weather_data):
        if weather_data.get("error"):
            self.condition_label.setText("Weather unavailable")
            self.details_label.setText(
                "Offline"
                if weather_data["error"] == "Offline mode"
                else "Check connection or location"
            )
            self.details_label.setToolTip(weather_data["error"])
            self.current_temp_label.setText("—°")
            self.high_low_label.setText("")
            self._update_forecast(self.hourly_columns, [], hourly=True)
            self._update_forecast(self.daily_columns, [], hourly=False)
            return

        self.details_label.setToolTip("")
        current = weather_data["current"]
        gradient = self._get_gradient_by_code(current["code"])
        self.card_frame.setStyleSheet(
            f"QFrame {{ background: {gradient}; border-radius: 25px; }}"
        )
        self.condition_label.setText(weather_data["condition_desc"])
        humidity = self._format_value(current["humidity"], "%")
        self.details_label.setText(f"{weather_data['city']}   💧 {humidity}")
        self.current_temp_label.setText(self._format_value(current["temp"], "°"))

        daily = weather_data["daily"]
        if daily:
            high = self._format_value(daily[0][1], "°")
            low = self._format_value(daily[0][2], "°")
            self.high_low_label.setText(f"↑ {high}   ↓ {low}")
        else:
            self.high_low_label.setText("")

        # The API reports both timestamps in the forecast location's time zone.
        hourly = [row for row in weather_data["hourly"] if row[0] >= current["time"]]
        self._update_forecast(self.hourly_columns, hourly[::3], hourly=True)
        self._update_forecast(self.daily_columns, daily, hourly=False)

    # GESTURE CONTROLS
    def wheelEvent(self, event):
        delta = event.angleDelta().y()
        if delta > 0:
            self.stacked_widget.setCurrentIndex(0)
        elif delta < 0:
            self.stacked_widget.setCurrentIndex(1)

    def mousePressEvent(self, event):
        self.swipe_start_pos = event.position()

    def mouseReleaseEvent(self, event):
        if self.swipe_start_pos is None:
            return
        end_pos = event.position()
        diff_y = end_pos.y() - self.swipe_start_pos.y()
        diff_x = end_pos.x() - self.swipe_start_pos.x()
        self.swipe_start_pos = None

        if abs(diff_y) > abs(diff_x):
            if diff_y > 50:
                self.stacked_widget.setCurrentIndex(0)
            elif diff_y < -50:
                self.stacked_widget.setCurrentIndex(1)
        else:
            if diff_x < -100:
                self.swipe_horizontal.emit(-1)  # 往左滑
            elif diff_x > 100:
                self.swipe_horizontal.emit(1)  # 往右滑


# --- Unit Test Block ---
