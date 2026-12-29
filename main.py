import sys
import os
import random
from collections import deque
from datetime import datetime, timedelta

from PyQt5 import QtWidgets, uic, QtCore
from PyQt5.QtGui import (
    QPixmap,
    QTransform,
    QColor,
    QPainter,
    QPen,
    QLinearGradient,
    QPainterPath,
    QFont,
)
from PyQt5.QtWidgets import (
    QGraphicsDropShadowEffect,
    QHBoxLayout,
    QVBoxLayout,
    QFrame,
    QLabel,
    QPushButton,
    QComboBox,
    QWidget,
    QDockWidget,
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ANH_DIR = os.path.join(BASE_DIR, "ANH")

AMBIENT_TEMP = 29.0  # Nhiệt độ phòng khi tắt máy lạnh (°C)

LIGHT_COLORS = {
    "Vàng": "#FFD700",
    "Trắng": "#FFFFFF",
    "Xanh dương": "#00BFFF",
    "Đỏ": "#FF4500",
    "Tím": "#DA70D6",
    "Xanh lá": "#32CD32",
}

TV_CHANNELS = ["VTV1", "VTV3", "HBO", "YouTube", "Netflix", "Cartoon"]

GLASS_CARD_STYLE = """
QFrame#GlassCard {
    background-color: rgba(15, 23, 42, 195);
    border: 1px solid rgba(255, 255, 255, 70);
    border-radius: 12px;
}
QLabel {
    color: #F8FAFC;
    font-family: "Segoe UI";
    font-size: 11px;
    font-weight: bold;
    background: transparent;
    border: none;
}
QPushButton {
    background-color: rgba(255, 255, 255, 32);
    color: #FFFFFF;
    border: 1px solid rgba(255, 255, 255, 48);
    border-radius: 6px;
    padding: 3px 8px;
    font-family: "Segoe UI";
    font-size: 11px;
    font-weight: bold;
}
QPushButton:hover {
    background-color: rgba(56, 189, 248, 180);
}
QComboBox {
    background-color: rgba(30, 41, 59, 230);
    color: white;
    border: 1px solid rgba(255, 255, 255, 65);
    border-radius: 6px;
    padding: 2px 6px;
    font-size: 11px;
    font-weight: bold;
}
QComboBox QAbstractItemView {
    background-color: #1E293B;
    color: white;
    selection-background-color: #0284C7;
}
"""


def device_btn_style(is_on):
    if is_on:
        c1, c2, hover, border = "#16A34A", "#22C55E", "#15803D", 95
    else:
        c1, c2, hover, border = "#DC2626", "#EF4444", "#B91C1C", 75
    return f"""
        QPushButton {{
            background-color: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 {c1}, stop:1 {c2});
            color: white;
            border: 1px solid rgba(255,255,255,{border});
            border-radius: 10px;
            font-family: "Segoe UI";
            font-size: 11px;
            font-weight: bold;
            padding: 2px 6px;
        }}
        QPushButton:hover {{ background-color: {hover}; }}
    """


def ac_glow_color(temp):
    if temp <= 20:
        return "#00E5FF"
    if temp <= 25:
        return "#38BDF8"
    return "#7DD3FC"


# ==========================================================
# WIDGET BIỂU ĐỒ NHIỆT ĐỘ (VẼ TRỰC TIẾP BẰNG QPAINTER)
# ==========================================================
class TempChartWidget(QWidget):
    def __init__(self, target_temp=24, ac_on=False, initial_temp=28.0, parent=None):
        super().__init__(parent)
        self.setFixedHeight(135)
        self.max_points = 25
        self.y_min = 15.0
        self.y_max = 32.0
        self.target_temp = target_temp
        self.ac_on = ac_on

        self.temps = deque(maxlen=self.max_points)
        self.times = deque(maxlen=self.max_points)

        now = datetime.now()
        for i in range(self.max_points):
            t_label = (now - timedelta(seconds=self.max_points - 1 - i)).strftime(
                "%H:%M:%S"
            )
            self.times.append(t_label)
            self.temps.append(round(initial_temp + random.uniform(-0.15, 0.15), 1))

    def add_point(self, temp, time_label):
        self.temps.append(round(temp, 1))
        self.times.append(time_label)
        self.update()

    def set_state(self, target_temp, ac_on):
        self.target_temp = target_temp
        self.ac_on = ac_on
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        w, h = self.width(), self.height()
        left, right, top, bottom = 42, 16, 12, 24
        plot_w = w - left - right
        plot_h = h - top - bottom

        # Khung nền biểu đồ
        painter.setBrush(QColor(30, 41, 59, 190))
        painter.setPen(QPen(QColor(255, 255, 255, 35), 1))
        painter.drawRoundedRect(QtCore.QRectF(1, 1, w - 2, h - 2), 10, 10)

        if plot_w <= 10 or plot_h <= 10:
            painter.end()
            return

        def to_y(val):
            ratio = (val - self.y_min) / (self.y_max - self.y_min)
            return top + plot_h * (1.0 - ratio)

        # Lưới ngang và nhãn trục nhiệt độ
        painter.setFont(QFont("Segoe UI", 8))
        for t in (16, 20, 24, 28, 32):
            y = to_y(t)
            painter.setPen(QPen(QColor(255, 255, 255, 28), 1, QtCore.Qt.DashLine))
            painter.drawLine(QtCore.QPointF(left, y), QtCore.QPointF(left + plot_w, y))
            painter.setPen(QColor("#94A3B8"))
            painter.drawText(
                QtCore.QRectF(0, y - 8, left - 7, 16),
                QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter,
                f"{t}°",
            )

        # Đường nét đứt nhiệt độ cài đặt (Target)
        ty = to_y(self.target_temp)
        painter.setPen(QPen(QColor("#FBBF24"), 1.5, QtCore.Qt.DashLine))
        painter.drawLine(QtCore.QPointF(left, ty), QtCore.QPointF(left + plot_w, ty))
        label_y = ty - 16 if (ty - top) > 18 else ty + 3
        painter.setPen(QColor("#FDE68A"))
        painter.drawText(
            QtCore.QRectF(left, label_y, plot_w - 4, 15),
            QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter,
            f"Đặt {self.target_temp}°C",
        )

        # Đường cong nhiệt độ phòng thực tế
        n = len(self.temps)
        if n >= 2:
            line_color = QColor(
                ac_glow_color(self.target_temp) if self.ac_on else "#FB923C"
            )
            step_x = plot_w / (self.max_points - 1)
            pts = [
                QtCore.QPointF(left + i * step_x, to_y(val))
                for i, val in enumerate(self.temps)
            ]

            line_path = QPainterPath()
            line_path.moveTo(pts[0])
            for i in range(1, n):
                p0, p1 = pts[i - 1], pts[i]
                mid_x = (p0.x() + p1.x()) / 2.0
                line_path.cubicTo(mid_x, p0.y(), mid_x, p1.y(), p1.x(), p1.y())

            fill_path = QPainterPath(line_path)
            fill_path.lineTo(pts[-1].x(), top + plot_h)
            fill_path.lineTo(pts[0].x(), top + plot_h)
            fill_path.closeSubpath()

            grad = QLinearGradient(0.0, float(top), 0.0, float(top + plot_h))
            c_top = QColor(line_color)
            c_top.setAlpha(110)
            c_bot = QColor(line_color)
            c_bot.setAlpha(8)
            grad.setColorAt(0.0, c_top)
            grad.setColorAt(1.0, c_bot)

            painter.setPen(QtCore.Qt.NoPen)
            painter.setBrush(grad)
            painter.drawPath(fill_path)

            painter.setBrush(QtCore.Qt.NoBrush)
            painter.setPen(QPen(line_color, 2.5))
            painter.drawPath(line_path)

            # Điểm đo hiện tại (có vòng sáng)
            last = pts[-1]
            halo = QColor(line_color)
            halo.setAlpha(85)
            painter.setPen(QtCore.Qt.NoPen)
            painter.setBrush(halo)
            painter.drawEllipse(last, 7.0, 7.0)
            painter.setBrush(QColor("#FFFFFF"))
            painter.drawEllipse(last, 3.2, 3.2)

            # Nhãn thời gian trục X
            painter.setPen(QColor("#94A3B8"))
            axis_y = top + plot_h + 4
            painter.drawText(
                QtCore.QRectF(left, axis_y, 70, 16),
                QtCore.Qt.AlignLeft | QtCore.Qt.AlignVCenter,
                self.times[0],
            )
            painter.drawText(
                QtCore.QRectF(left + plot_w / 2.0 - 35, axis_y, 70, 16),
                QtCore.Qt.AlignCenter,
                self.times[n // 2],
            )
            painter.drawText(
                QtCore.QRectF(left + plot_w - 70, axis_y, 70, 16),
                QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter,
                self.times[-1],
            )

        painter.end()


# ==========================================================
# CỬA SỔ CHÍNH SMART HOME
# ==========================================================
class SmartHomeApp(QtWidgets.QMainWindow):
    def __init__(self):
        super().__init__()
        uic.loadUi(os.path.join(BASE_DIR, "smart_home.ui"), self)
        orig_w, orig_h = self.width(), self.height()

        self.room_temp = 28.0
        self.data = {
            "den": {"status": False, "color": "Vàng"},
            "quat": {"status": False, "speed": 1},
            "tv": {"status": False, "channel_idx": 0},
            "maylanh": {"status": False, "temp": 24},
        }

        self.devices = {
            "den": {"label": self.lbl_den, "button": self.btn_den, "on_img": "den_on.png", "off_img": "den_off.png", "name": "ĐÈN"},
            "quat": {"label": self.lbl_quat, "button": self.btn_quat, "on_img": "quat_on.png", "off_img": "quat_off.png", "name": "QUẠT"},
            "tv": {"label": self.lbl_tv, "button": self.btn_tv, "on_img": "tv_on.png", "off_img": "tv_off.png", "name": "TV"},
            "maylanh": {"label": self.lbl_maylanh, "button": self.btn_maylanh, "on_img": "maylanh_on.png", "off_img": "maylanh_off.png", "name": "MÁY LẠNH"},
        }

        self.pixmaps = {
            k: {
                "on": QPixmap(os.path.join(ANH_DIR, info["on_img"])),
                "off": QPixmap(os.path.join(ANH_DIR, info["off_img"])),
            }
            for k, info in self.devices.items()
        }

        self.glow_effects = {}
        self.fan_angle = 0
        self.pulse_step = 0

        # Tạo thẻ nổi, thanh tổng và biểu đồ nhiệt độ ở đáy
        self.floating_cards = []
        self.create_floating_device_cards()
        self.create_master_bar()
        self.create_chart_dock()
        self.resize(max(orig_w, 780), orig_h + 185)
        self.position_floating_widgets()

        # Gắn sự kiện 4 nút bật/tắt chính
        for key, info in self.devices.items():
            info["button"].setCursor(QtCore.Qt.PointingHandCursor)
            info["button"].clicked.connect(lambda checked, k=key: self.toggle_device(k))
            self.update_ui(key)

        self.update_master_status()
        self.sync_chart_state()

        # Timer xoay quạt, hiệu ứng hào quang & cập nhật biểu đồ nhiệt độ
        self.fan_timer = QtCore.QTimer(self)
        self.fan_timer.timeout.connect(self.rotate_fan)
        self.fan_timer.start(30)

        self.pulse_timer = QtCore.QTimer(self)
        self.pulse_timer.timeout.connect(self.update_pulse_effects)
        self.pulse_timer.start(160)

        self.temp_timer = QtCore.QTimer(self)
        self.temp_timer.timeout.connect(self.update_temp_chart)
        self.temp_timer.start(1000)

    # --- HÀM TẠO GIAO DIỆN PHỤ ---
    def make_glass_card(self):
        card = QFrame()
        card.setObjectName("GlassCard")
        card.setStyleSheet(GLASS_CARD_STYLE)
        shadow = QGraphicsDropShadowEffect(card)
        shadow.setBlurRadius(18)
        shadow.setColor(QColor(0, 0, 0, 125))
        shadow.setOffset(0, 4)
        card.setGraphicsEffect(shadow)
        return card

    def make_small_btn(self, text, slot, width=26):
        btn = QPushButton(text)
        btn.setFixedWidth(width)
        btn.setCursor(QtCore.Qt.PointingHandCursor)
        btn.clicked.connect(slot)
        return btn

    def create_floating_device_cards(self):
        # Đèn - chọn màu
        card_den = self.make_glass_card()
        card_den.setParent(self.btn_den.parent())
        lay_den = QHBoxLayout(card_den)
        lay_den.setContentsMargins(8, 5, 8, 5)
        lay_den.setSpacing(6)
        lay_den.addWidget(QLabel("💡 Màu:"))
        self.combo_color = QComboBox()
        self.combo_color.addItems(list(LIGHT_COLORS.keys()))
        self.combo_color.currentTextChanged.connect(self.change_light_color)
        lay_den.addWidget(self.combo_color)
        self.floating_cards.append((card_den, self.btn_den))

        # Quạt - tốc độ 1, 2, 3
        card_quat = self.make_glass_card()
        card_quat.setParent(self.btn_quat.parent())
        lay_quat = QHBoxLayout(card_quat)
        lay_quat.setContentsMargins(8, 5, 8, 5)
        lay_quat.setSpacing(4)
        lay_quat.addWidget(QLabel("🌀 Số:"))
        self.fan_speed_btns = {}
        for spd in (1, 2, 3):
            b = self.make_small_btn(
                str(spd), lambda checked, s=spd: self.change_fan_speed(s)
            )
            self.fan_speed_btns[spd] = b
            lay_quat.addWidget(b)
        self.floating_cards.append((card_quat, self.btn_quat))

        # TV - chuyển kênh
        card_tv = self.make_glass_card()
        card_tv.setParent(self.btn_tv.parent())
        lay_tv = QHBoxLayout(card_tv)
        lay_tv.setContentsMargins(8, 5, 8, 5)
        lay_tv.setSpacing(5)
        self.lbl_tv_ch = QLabel(TV_CHANNELS[0])
        self.lbl_tv_ch.setAlignment(QtCore.Qt.AlignCenter)
        self.lbl_tv_ch.setMinimumWidth(62)
        lay_tv.addWidget(self.make_small_btn("◀", lambda: self.change_tv_channel(-1)))
        lay_tv.addWidget(self.lbl_tv_ch)
        lay_tv.addWidget(self.make_small_btn("▶", lambda: self.change_tv_channel(1)))
        self.floating_cards.append((card_tv, self.btn_tv))

        # Máy lạnh - tăng/giảm nhiệt độ
        card_ac = self.make_glass_card()
        card_ac.setParent(self.btn_maylanh.parent())
        lay_ac = QHBoxLayout(card_ac)
        lay_ac.setContentsMargins(8, 5, 8, 5)
        lay_ac.setSpacing(5)
        self.lbl_ac_temp = QLabel("24°C")
        self.lbl_ac_temp.setAlignment(QtCore.Qt.AlignCenter)
        self.lbl_ac_temp.setMinimumWidth(38)
        lay_ac.addWidget(self.make_small_btn("-", lambda: self.change_ac_temp(-1)))
        lay_ac.addWidget(self.lbl_ac_temp)
        lay_ac.addWidget(self.make_small_btn("+", lambda: self.change_ac_temp(1)))
        self.floating_cards.append((card_ac, self.btn_maylanh))

        self.highlight_fan_speed_btn()

    def create_master_bar(self):
        self.master_bar = self.make_glass_card()
        self.master_bar.setParent(self.centralwidget)
        lay = QHBoxLayout(self.master_bar)
        lay.setContentsMargins(14, 6, 14, 6)
        lay.setSpacing(10)

        self.lbl_master_status = QLabel("⚡ Đang bật: 0/4")
        btn_all_on = QPushButton("BẬT TẤT CẢ")
        btn_all_off = QPushButton("TẮT TẤT CẢ")
        btn_all_on.setStyleSheet(
            "background-color: #16A34A; border: none; padding: 4px 10px;"
        )
        btn_all_off.setStyleSheet(
            "background-color: #DC2626; border: none; padding: 4px 10px;"
        )
        btn_all_on.setCursor(QtCore.Qt.PointingHandCursor)
        btn_all_off.setCursor(QtCore.Qt.PointingHandCursor)
        btn_all_on.clicked.connect(lambda: self.set_all_devices(True))
        btn_all_off.clicked.connect(lambda: self.set_all_devices(False))

        lay.addWidget(self.lbl_master_status)
        lay.addWidget(btn_all_on)
        lay.addWidget(btn_all_off)

    def create_chart_dock(self):
        panel = QWidget()
        panel.setObjectName("ChartPanel")
        panel.setStyleSheet("""
            QWidget#ChartPanel {
                background-color: #0F172A;
                border-top: 2px solid rgba(56, 189, 248, 160);
            }
            QLabel {
                color: #F8FAFC;
                font-family: "Segoe UI";
                font-size: 11px;
                font-weight: bold;
                background: transparent;
                border: none;
            }
        """)

        layout = QVBoxLayout(panel)
        layout.setContentsMargins(14, 8, 14, 10)
        layout.setSpacing(6)

        header = QHBoxLayout()
        lbl_title = QLabel("📈 BIỂU ĐỒ NHIỆT ĐỘ MÁY LẠNH")
        lbl_title.setStyleSheet("color: #38BDF8; font-size: 12px;")
        self.lbl_chart_info = QLabel()
        self.lbl_chart_info.setAlignment(QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter)
        header.addWidget(lbl_title)
        header.addWidget(self.lbl_chart_info)
        layout.addLayout(header)

        self.temp_chart = TempChartWidget(
            target_temp=self.data["maylanh"]["temp"],
            ac_on=self.data["maylanh"]["status"],
            initial_temp=self.room_temp,
        )
        layout.addWidget(self.temp_chart)

        dock = QDockWidget(self)
        dock.setTitleBarWidget(QWidget())
        dock.setFeatures(QDockWidget.NoDockWidgetFeatures)
        dock.setWidget(panel)
        self.addDockWidget(QtCore.Qt.BottomDockWidgetArea, dock)

    def position_floating_widgets(self):
        for card, btn in self.floating_cards:
            parent = btn.parent()
            card.adjustSize()
            cw, ch = card.width(), card.height()
            pw, ph = parent.width(), parent.height()

            x = max(10, min(btn.x() + (btn.width() - cw) // 2, pw - cw - 10))
            if btn.y() + btn.height() + 8 + ch <= ph - 8:
                y = btn.y() + btn.height() + 8
            else:
                y = max(10, btn.y() - ch - 8)

            card.move(x, y)
            card.show()
            card.raise_()

        if hasattr(self, "master_bar"):
            self.master_bar.adjustSize()
            x = (self.centralwidget.width() - self.master_bar.width()) // 2
            self.master_bar.move(max(10, x), 10)
            self.master_bar.show()
            self.master_bar.raise_()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if hasattr(self, "floating_cards"):
            self.position_floating_widgets()

    # --- HIỆU ỨNG & CẬP NHẬT BIỂU ĐỒ ---
    def apply_glow(self, key, color_hex, blur_radius=35):
        widget = self.devices[key]["label"]
        effect = self.glow_effects.get(key)
        if effect is None:
            effect = QGraphicsDropShadowEffect(widget)
            effect.setOffset(0, 0)
            self.glow_effects[key] = effect
            widget.setGraphicsEffect(effect)
        effect.setColor(QColor(color_hex))
        effect.setBlurRadius(blur_radius)
        effect.setEnabled(True)

    def remove_glow(self, key):
        effect = self.glow_effects.get(key)
        if effect is not None:
            effect.setEnabled(False)

    def rotate_fan(self):
        if not self.data["quat"]["status"]:
            return
        pix = self.pixmaps["quat"]["on"]
        if pix.isNull():
            return

        self.fan_angle = (self.fan_angle + self.data["quat"]["speed"] * 8) % 360
        rotated = pix.transformed(
            QTransform().rotate(self.fan_angle), QtCore.Qt.SmoothTransformation
        )
        w, h = pix.width(), pix.height()
        cropped = rotated.copy(
            (rotated.width() - w) // 2, (rotated.height() - h) // 2, w, h
        )
        lbl = self.devices["quat"]["label"]
        lbl.setPixmap(cropped)
        lbl.setScaledContents(True)

    def update_pulse_effects(self):
        self.pulse_step = (self.pulse_step + 1) % 6
        blur = 24 + self.pulse_step * 4
        if self.data["maylanh"]["status"]:
            self.apply_glow("maylanh", ac_glow_color(self.data["maylanh"]["temp"]), blur)
        if self.data["tv"]["status"]:
            self.apply_glow("tv", "#A855F7", blur)

    def update_temp_chart(self):
        ac_on = self.data["maylanh"]["status"]
        target = self.data["maylanh"]["temp"]

        if ac_on:
            diff = target - self.room_temp
            step = max(-0.6, min(0.6, diff * 0.25)) + random.uniform(-0.08, 0.08)
        else:
            diff = AMBIENT_TEMP - self.room_temp
            step = max(-0.25, min(0.25, diff * 0.12)) + random.uniform(-0.06, 0.06)

        self.room_temp = max(15.5, min(31.5, self.room_temp + step))
        self.temp_chart.add_point(self.room_temp, datetime.now().strftime("%H:%M:%S"))
        self.update_chart_header()

    def sync_chart_state(self):
        ac = self.data["maylanh"]
        self.temp_chart.set_state(ac["temp"], ac["status"])
        self.update_chart_header()

    def update_chart_header(self):
        ac = self.data["maylanh"]
        state_txt = "❄️ Đang làm lạnh" if ac["status"] else "⏸ Máy lạnh đang tắt"
        self.lbl_chart_info.setText(
            f"Phòng: {self.room_temp:.1f}°C   |   Đặt: {ac['temp']}°C   |   {state_txt}"
        )

    # --- XỬ LÝ SỰ KIỆN ---
    def toggle_device(self, key):
        self.data[key]["status"] = not self.data[key]["status"]
        self.update_ui(key)
        self.update_master_status()
        if key == "maylanh":
            self.sync_chart_state()

    def set_all_devices(self, state):
        for key in self.data:
            self.data[key]["status"] = state
            self.update_ui(key)
        self.update_master_status()
        self.sync_chart_state()

    def change_light_color(self, color_name):
        if color_name not in LIGHT_COLORS:
            return
        self.data["den"]["color"] = color_name
        if self.data["den"]["status"]:
            self.apply_glow("den", LIGHT_COLORS[color_name], 45)

    def change_fan_speed(self, speed):
        self.data["quat"]["speed"] = speed
        self.highlight_fan_speed_btn()

    def highlight_fan_speed_btn(self):
        cur = self.data["quat"]["speed"]
        for spd, btn in self.fan_speed_btns.items():
            btn.setStyleSheet(
                "background-color: #0EA5E9; border: 1px solid #E0F2FE;"
                if spd == cur
                else ""
            )

    def change_tv_channel(self, step):
        idx = (self.data["tv"]["channel_idx"] + step) % len(TV_CHANNELS)
        self.data["tv"]["channel_idx"] = idx
        self.lbl_tv_ch.setText(TV_CHANNELS[idx])

    def change_ac_temp(self, step):
        temp = max(16, min(30, self.data["maylanh"]["temp"] + step))
        self.data["maylanh"]["temp"] = temp
        self.lbl_ac_temp.setText(f"{temp}°C")
        self.sync_chart_state()

    def update_master_status(self):
        on_count = sum(1 for v in self.data.values() if v["status"])
        self.lbl_master_status.setText(f"⚡ Đang bật: {on_count}/4")

    def update_ui(self, key):
        info = self.devices[key]
        is_on = self.data[key]["status"]
        lbl, btn = info["label"], info["button"]

        pix = self.pixmaps[key]["on" if is_on else "off"]
        if not pix.isNull():
            lbl.setPixmap(pix)
            lbl.setScaledContents(True)

        btn.setText(f"{'TẮT' if is_on else 'BẬT'} {info['name']}")
        btn.setStyleSheet(device_btn_style(is_on))

        if is_on:
            if key == "den":
                self.apply_glow(
                    "den", LIGHT_COLORS.get(self.data["den"]["color"], "#FFD700"), 45
                )
            elif key == "maylanh":
                self.apply_glow("maylanh", ac_glow_color(self.data["maylanh"]["temp"]), 28)
            elif key == "tv":
                self.apply_glow("tv", "#A855F7", 28)
        else:
            self.remove_glow(key)


if __name__ == "__main__":
    app = QtWidgets.QApplication(sys.argv)
    window = SmartHomeApp()
    window.show()
    sys.exit(app.exec_())