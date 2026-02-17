import sys
import speedtest
from PyQt6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                             QHBoxLayout, QLabel, QPushButton, QProgressBar, 
                             QFrame, QSystemTrayIcon, QMenu, QStyle)
from PyQt6.QtCore import Qt, QThread, pyqtSignal, QRect
from PyQt6.QtGui import QFont, QIcon, QAction, QPixmap, QPainter, QColor

class SpeedTestWorker(QThread):
    update_progress = pyqtSignal(str)
    update_download = pyqtSignal(str) # Should be str to format in thread or float
    update_upload = pyqtSignal(str)
    update_ping = pyqtSignal(str)
    finished = pyqtSignal()
    error = pyqtSignal(str)

    def run(self):
        try:
            self.update_progress.emit("Finding best server...")
            st = speedtest.Speedtest()
            st.get_best_server()

            self.update_progress.emit("Testing Download Speed...")
            download_speed = st.download() / 1_000_000  # Convert to Mbps
            self.update_download.emit(f"{download_speed:.2f}")

            self.update_progress.emit("Testing Upload Speed...")
            upload_speed = st.upload() / 1_000_000  # Convert to Mbps
            self.update_upload.emit(f"{upload_speed:.2f}")

            ping = st.results.ping
            self.update_ping.emit(f"{ping:.0f}")

            self.update_progress.emit("Test Completed")
            self.finished.emit()

        except Exception as e:
            self.error.emit(str(e))
            self.finished.emit()

class SpeedTrackerApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("SpeedTrac - Network Speed Tester")
        self.setGeometry(100, 100, 400, 500)
        self.setStyleSheet("""
            QMainWindow {
                background-color: #1e1e2e;
            }
            QLabel {
                color: #cdd6f4;
                font-family: 'Segoe UI', sans-serif;
            }
            QPushButton {
                background-color: #89b4fa;
                color: #1e1e2e;
                border-radius: 8px;
                padding: 10px;
                font-weight: bold;
                font-size: 14px;
            }
            QPushButton:hover {
                background-color: #b4befe;
            }
            QPushButton:disabled {
                background-color: #45475a;
                color: #7f849c;
            }
            QProgressBar {
                border: 2px solid #45475a;
                border-radius: 5px;
                text-align: center;
                background-color: #1e1e2e;
                color: #cdd6f4;
            }
            QProgressBar::chunk {
                background-color: #a6e3a1;
                border-radius: 3px;
            }
            QMenu {
                background-color: #313244;
                color: #cdd6f4;
                border: 1px solid #45475a;
            }
            QMenu::item:selected {
                background-color: #585b70;
            }
        """)

        self.init_ui()
        self.init_tray()

    def init_ui(self):
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        layout = QVBoxLayout(central_widget)
        layout.setSpacing(20)
        layout.setContentsMargins(30, 30, 30, 30)

        # Title
        title_label = QLabel("SpeedTrac")
        title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title_label.setFont(QFont("Segoe UI", 24, QFont.Weight.Bold))
        layout.addWidget(title_label)

        # Results Container
        results_frame = QFrame()
        results_frame.setStyleSheet("""
            QFrame {
                background-color: #313244;
                border-radius: 12px;
                padding: 15px;
            }
        """)
        results_layout = QVBoxLayout(results_frame)
        layout.addWidget(results_frame)

        # Helper/nested function for result rows
        def create_result_row(label_text, value_id):
            row = QWidget()
            row_layout = QHBoxLayout(row)
            row_layout.setContentsMargins(0, 0, 0, 0)
            
            lbl = QLabel(label_text)
            lbl.setFont(QFont("Segoe UI", 12))
            
            val = QLabel("--")
            val.setFont(QFont("Segoe UI", 16, QFont.Weight.Bold))
            val.setAlignment(Qt.AlignmentFlag.AlignRight)
            val.setObjectName(value_id)
            
            row_layout.addWidget(lbl)
            row_layout.addStretch()
            row_layout.addWidget(val)
            return row, val

        # Ping
        ping_row, self.ping_val = create_result_row("Ping (ms)", "ping_val")
        results_layout.addWidget(ping_row)
        
        # Download
        dl_row, self.dl_val = create_result_row("Download (Mbps)", "dl_val")
        results_layout.addWidget(dl_row)
        
        # Upload
        ul_row, self.ul_val = create_result_row("Upload (Mbps)", "ul_val")
        results_layout.addWidget(ul_row)

        # Spacer
        layout.addStretch()

        # Status Label
        self.status_label = QLabel("Ready to test")
        self.status_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.status_label.setStyleSheet("color: #a6adc8; font-size: 12px;")
        layout.addWidget(self.status_label)

        # Start Button
        self.start_btn = QPushButton("Start Speed Test")
        self.start_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.start_btn.clicked.connect(self.start_test)
        layout.addWidget(self.start_btn)

    def init_tray(self):
        self.tray_icon = QSystemTrayIcon(self)
        self.tray_icon.setIcon(self.style().standardIcon(QStyle.StandardPixmap.SP_ComputerIcon))
        
        # Tray Menu
        tray_menu = QMenu()
        
        show_action = QAction("Show", self)
        show_action.triggered.connect(self.show)
        tray_menu.addAction(show_action)
        
        quit_action = QAction("Exit", self)
        quit_action.triggered.connect(QApplication.instance().quit)
        tray_menu.addAction(quit_action)
        
        self.tray_icon.setContextMenu(tray_menu)
        self.tray_icon.show()
        
        # Handle interaction
        self.tray_icon.activated.connect(self.on_tray_icon_activated)

    def on_tray_icon_activated(self, reason):
        if reason == QSystemTrayIcon.ActivationReason.DoubleClick:
            if self.isVisible():
                self.hide()
            else:
                self.show()
                self.activateWindow()

    def closeEvent(self, event):
        # Instead of closing, hide the window and show a notification
        if self.isVisible():
            event.ignore()
            self.hide()
            self.tray_icon.showMessage(
                "SpeedTrac",
                "Application minimized to tray. Double-click icon to restore.",
                QSystemTrayIcon.MessageIcon.Information,
                2000
            )

    def start_test(self):
        self.start_btn.setEnabled(False)
        self.start_btn.setText("Testing...")
        self.reset_values()
        
        self.worker = SpeedTestWorker()
        self.worker.update_progress.connect(self.update_status)
        self.worker.update_download.connect(self.on_download_update)
        self.worker.update_upload.connect(self.on_upload_update)
        self.worker.update_ping.connect(lambda v: self.ping_val.setText(v))
        self.worker.finished.connect(self.test_finished)
        self.worker.error.connect(self.test_error)
        
        self.worker.start()

    def on_download_update(self, val):
        self.dl_val.setText(val)
        self.update_tray_icon(val)

    def on_upload_update(self, val):
        self.ul_val.setText(val)
        # Update tooltip to include upload speed
        self.tray_icon.setToolTip(f"DL: {self.dl_val.text()} Mbps | UL: {val} Mbps")

    def update_tray_icon(self, speed_text):
        # Update Tooltip
        self.tray_icon.setToolTip(f"DL: {speed_text} Mbps")
        
        # Create a pixmap for the icon (64x64 for high DPI)
        size = 64
        pixmap = QPixmap(size, size)
        pixmap.fill(Qt.GlobalColor.transparent)
        
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        # Draw background container
        painter.setBrush(QColor("#89b4fa")) # Blue accent
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawRoundedRect(0, 0, size, size, 12, 12)
        
        # Draw Text
        font = QFont("Segoe UI", 24, QFont.Weight.Bold)
        painter.setFont(font)
        painter.setPen(QColor("#1e1e2e")) # Dark text
        
        # Parse speed just to be safe (remove .00 if needed for space)
        try:
            val = float(speed_text)
            disp_text = f"{val:.0f}"
        except:
            disp_text = "?"
            
        painter.drawText(QRect(0, 0, size, size), Qt.AlignmentFlag.AlignCenter, disp_text)
        painter.end()
        
        self.tray_icon.setIcon(QIcon(pixmap))

    def reset_values(self):
        self.dl_val.setText("--")
        self.ul_val.setText("--")
        self.ping_val.setText("--")
        # Reset tray icon to default
        self.tray_icon.setIcon(self.style().standardIcon(QStyle.StandardPixmap.SP_ComputerIcon))
        self.tray_icon.setToolTip("SpeedTrac")

    def update_status(self, message):
        self.status_label.setText(message)

    def test_finished(self):
        self.start_btn.setEnabled(True)
        self.start_btn.setText("Start Speed Test")

    def test_error(self, error_msg):
        self.status_label.setText("Error occurred")
        self.start_btn.setEnabled(True)
        self.start_btn.setText("Start Speed Test")
        print(f"Error: {error_msg}")

if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)  # Important for system tray app
    window = SpeedTrackerApp()
    window.show()
    sys.exit(app.exec())