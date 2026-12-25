import re
import sys
from PySide6.QtWidgets import QApplication, QMainWindow, QVBoxLayout, QPushButton, QLabel, QWidget, QLineEdit, QHBoxLayout, QScrollArea, QFrame, QTextEdit
from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtGui import QTextCursor
from core.modules.nmap import NmapModule

class CommandWorker(QThread):
    """Thread to run shell commands and emit output to the UI."""
    output_signal = Signal(str)
    finished_signal = Signal(int, str)

    def __init__(self, command):
        super().__init__()
        self.command = command

    def run(self):
        import subprocess
        try:
            process = subprocess.Popen(
                self.command,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                shell=True,
                text=True,
                bufsize=1
            )
            full_output = []
            for line in process.stdout:
                self.output_signal.emit(line)
                full_output.append(line)
            process.wait()
            self.finished_signal.emit(process.returncode, "".join(full_output))
        except Exception as e:
            self.finished_signal.emit(1, str(e))

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Kali Command Center")
        self.resize(1000, 800)
        
        self.nmap_module = NmapModule()
        
        # Main Layout
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        self.main_layout = QVBoxLayout(central_widget)
        
        # Header
        header = QLabel("Kali Command Center")
        header.setStyleSheet("font-size: 28px; font-weight: bold; margin: 20px; color: #bb86fc;")
        self.main_layout.addWidget(header)
        
        # Tool Selection Area
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setStyleSheet("border: none; background-color: #1e1e1e;")
        
        container = QWidget()
        self.tools_layout = QVBoxLayout(container)
        
        # Tool Card: Nmap
        self.nmap_card = QFrame()
        self.nmap_card.setStyleSheet("""
            QFrame {
                background-color: #2d2d2d;
                border: 1px solid #3d3d3d;
                border-radius: 10px;
                padding: 15px;
            }
            QLabel { color: white; }
            QPushButton {
                background-color: #6200ee;
                color: white;
                padding: 10px;
                border-radius: 5px;
            }
        """)
        
        nmap_layout = QVBoxLayout(self.nmap_card)
        nmap_title = QLabel("Network Scanner (Nmap)")
        nmap_title.setStyleSheet("font-size: 18px; font-weight: bold;")
        nmap_desc = QLabel("Perform rapid network scanning, port discovery, and service identification.")
        nmap_desc.setWordWrap(True)
        nmap_desc.setStyleSheet("color: #aaaaaa;")
        
        # Input field for IP/Range
        nmap_input = QLineEdit()
        nmap_input.setPlaceholderText("Enter Target (e.g., 192.168.1.1)")
        nmap_input.setStyleSheet("background-color: #3d3d3d; color: white; padding: 8px; border: 1px solid #555;")
        
        self.nmap_btn = nmap_btn = QPushButton("Run Nmap Scan")
        nmap_btn.clicked.connect(lambda: self.run_nmap(nmap_input.text()))
        
        nmap_layout.addWidget(nmap_title)
        nmap_layout.addWidget(nmap_desc)
        nmap_layout.addWidget(nmap_input)
        nmap_layout.addWidget(nmap_btn)
        
        self.tools_layout.addWidget(self.nmap_card)
        self.scroll.setWidget(container)
        self.main_layout.addWidget(self.scroll)
        
        # Console Output
        self.console = QTextEdit()
        self.console.setReadOnly(True)
        self.console.setStyleSheet("""
            QTextEdit {
                background-color: #000000;
                color: #00ff00;
                font-family: 'Courier New';
                font-size: 12px;
                border: 2px solid #3d3d3d;
                border-radius: 5px;
            }
        """)
        self.main_layout.addWidget(QLabel("System Console:"))
        self.main_layout.addWidget(self.console)

    def run_nmap(self, target):
        if not target:
            self.console.append("[!] Please enter a target.")
            return

        # The command runs through a shell, so allow only characters used in
        # hosts and ranges, and no leading "-" (it would become an Nmap option).
        parts = target.split()
        if not parts or any(
            p.startswith("-") or not re.fullmatch(r"[A-Za-z0-9._:/,%-]+", p)
            for p in parts
        ):
            self.console.append("[!] Invalid target.")
            return

        self.nmap_btn.setEnabled(False)  # one scan at a time
        self.console.clear()
        self.console.append(f"[*] Starting Nmap scan on: {target}\n")
        
        cmd = self.nmap_module.get_command(target, [])
        self.worker = CommandWorker(cmd)
        self.worker.output_signal.connect(self.update_console)
        self.worker.finished_signal.connect(self.scan_finished)
        self.worker.start()

    def update_console(self, text):
        # Insert at the end, then keep the view scrolled to the bottom
        self.console.moveCursor(QTextCursor.MoveOperation.End)
        self.console.insertPlainText(text)
        self.console.ensureCursorVisible()

    def scan_finished(self, code, final_output):
        self.nmap_btn.setEnabled(True)
        self.console.append(f"\n--- Scan Complete (Exit Code: {code}) ---")
        if code != 0:
            self.console.append(f"[!] Error occurred during execution.")

if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setStyleSheet("QMainWindow { background-color: #121212; }")
    window = MainWindow()
    window.show()
    sys.exit(app.exec())
