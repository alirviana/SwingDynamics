import sys
import cv2
import math

from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QImage, QPixmap, QPainter, QColor, QPen
from PyQt6.QtWidgets import (
    QApplication,
    QWidget,
    QPushButton,
    QVBoxLayout,
    QFileDialog,
    QLineEdit,
    QLabel,
    QHBoxLayout,
)


class VideoCanvas(QWidget):
    def __init__(self):
        super().__init__()

        self.pixmap = None

        self.anchor_x = 450
        self.anchor_y = 100

        self.length = 250
        self.theta = 0.5
        self.omega = 0.0

        self.gravity = 2500
        self.damping = 0.02

        self.dragging = False

        self.physics_timer = QTimer()
        self.physics_timer.timeout.connect(self.update_physics)
        self.physics_timer.start(16)

    def set_frame(self, pixmap):
        self.pixmap = pixmap
        self.update()

    def update_physics(self):
        if self.dragging:
            return

        dt = 0.016

        alpha = (
            -(self.gravity / self.length) * math.sin(self.theta)
            - self.damping * self.omega
        )

        self.omega += alpha * dt
        self.theta += self.omega * dt

        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)

        if self.pixmap:
            scaled = self.pixmap.scaled(
                self.size(),
                Qt.AspectRatioMode.KeepAspectRatio
            )

            x = (self.width() - scaled.width()) // 2
            y = (self.height() - scaled.height()) // 2

            painter.drawPixmap(x, y, scaled)

        self.anchor_x = self.width() // 2
        self.anchor_y = 100

        bob_x = self.anchor_x + self.length * math.sin(self.theta)
        bob_y = self.anchor_y + self.length * math.cos(self.theta)

        painter.setOpacity(0.6)

        pen = QPen(QColor(255, 0, 0))
        pen.setWidth(3)
        painter.setPen(pen)

        painter.drawLine(
            int(self.anchor_x),
            int(self.anchor_y),
            int(bob_x),
            int(bob_y)
        )

        painter.setBrush(QColor(255, 0, 0))
        painter.drawEllipse(int(self.anchor_x - 6), int(self.anchor_y - 6), 12, 12)
        painter.drawEllipse(int(bob_x - 15), int(bob_y - 15), 30, 30)

    def mousePressEvent(self, event):
        bob_x = self.anchor_x + self.length * math.sin(self.theta)
        bob_y = self.anchor_y + self.length * math.cos(self.theta)

        dx = event.position().x() - bob_x
        dy = event.position().y() - bob_y

        if math.sqrt(dx * dx + dy * dy) < 25:
            self.dragging = True
            self.omega = 0

    def mouseMoveEvent(self, event):
        if not self.dragging:
            return

        dx = event.position().x() - self.anchor_x
        dy = event.position().y() - self.anchor_y

        self.theta = math.atan2(dx, dy)
        self.omega = 0

        self.update()

    def mouseReleaseEvent(self, event):
        self.dragging = False


class VideoPlayer(QWidget):
    def __init__(self):
        super().__init__()

        self.setWindowTitle("Swing Dynamics")
        self.resize(900, 700)

        self.canvas = VideoCanvas()

        # ---- INPUT BOXES ----

        self.length_input = QLineEdit("250")
        self.length_input.setPlaceholderText("Length (pixels)")
        self.length_input.editingFinished.connect(self.update_length)

        self.damping_input = QLineEdit("0.02")
        self.damping_input.setPlaceholderText("Damping (e.g. 0.02)")
        self.damping_input.editingFinished.connect(self.update_damping)

        # Labels
        length_label = QLabel("Length:")
        damping_label = QLabel("Damping:")

        # Layout rows
        length_row = QHBoxLayout()
        length_row.addWidget(length_label)
        length_row.addWidget(self.length_input)

        damping_row = QHBoxLayout()
        damping_row.addWidget(damping_label)
        damping_row.addWidget(self.damping_input)

        # Button
        self.button = QPushButton("Open Video")
        self.button.clicked.connect(self.load_video)

        # Main layout
        layout = QVBoxLayout()
        layout.addWidget(self.canvas)

        layout.addLayout(length_row)
        layout.addLayout(damping_row)

        layout.addWidget(self.button)

        self.setLayout(layout)

        self.cap = None

        self.timer = QTimer()
        self.timer.timeout.connect(self.update_frame)

    # ---- INPUT HANDLERS ----

    def update_length(self):
        try:
            self.canvas.length = float(self.length_input.text())
        except:
            pass

    def update_damping(self):
        try:
            self.canvas.damping = float(self.damping_input.text())
        except:
            pass

    # ---- VIDEO ----

    def load_video(self):
        filename, _ = QFileDialog.getOpenFileName(
            self,
            "Open Video",
            "",
            "Video Files (*.mp4 *.mov *.avi)"
        )

        if filename:
            self.cap = cv2.VideoCapture(filename)
            self.timer.start(30)

    def update_frame(self):
        if self.cap is None:
            return

        ret, frame = self.cap.read()

        if not ret:
            self.timer.stop()
            self.cap.release()
            return

        frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

        h, w, ch = frame.shape

        image = QImage(
            frame.data,
            w,
            h,
            ch * w,
            QImage.Format.Format_RGB888
        )

        pixmap = QPixmap.fromImage(image)

        self.canvas.set_frame(pixmap)


app = QApplication(sys.argv)

window = VideoPlayer()
window.show()

app.exec()