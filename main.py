import os
import shlex
import subprocess
import sys

from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtGui import QTextCursor
from PySide6.QtWidgets import (
    QApplication,
    QButtonGroup,
    QComboBox,
    QFileDialog,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QPushButton,
    QScrollArea,
    QStackedWidget,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from core.modules.aircrack import AircrackModule
from core.modules.crypto import CryptoModule
from core.modules.netinfo import NetInfoModule
from core.modules.nmap import NmapModule
from core.modules.webscan import WebScanModule

APP_DIR = os.path.dirname(os.path.abspath(__file__))


class CommandWorker(QThread):
    """Runs a command list without a shell and streams stdout/stderr lines."""

    output_signal = Signal(str)
    finished_signal = Signal(int, str)

    def __init__(self, command: list[str]):
        super().__init__()
        self.command = command
        self._process: subprocess.Popen[str] | None = None
        self._cancelled = False

    def cancel(self) -> None:
        self._cancelled = True
        proc = self._process
        if proc is not None and proc.poll() is None:
            proc.terminate()

    def run(self) -> None:
        try:
            self._process = subprocess.Popen(
                self.command,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                shell=False,
                text=True,
                bufsize=1,
            )
            full_output: list[str] = []
            assert self._process.stdout is not None
            for line in self._process.stdout:
                self.output_signal.emit(line)
                full_output.append(line)
            self._process.wait()
            code = -15 if self._cancelled else self._process.returncode
            self.finished_signal.emit(code, "".join(full_output))
        except FileNotFoundError:
            self.finished_signal.emit(127, f"Command not found: {self.command[0]}")
        except Exception as exc:
            self.finished_signal.emit(1, str(exc))
        finally:
            self._process = None


def make_card(title: str, description: str) -> tuple[QFrame, QVBoxLayout]:
    card = QFrame()
    card.setObjectName("card")
    layout = QVBoxLayout(card)
    layout.setContentsMargins(18, 16, 18, 16)
    layout.setSpacing(10)

    title_lbl = QLabel(title)
    title_lbl.setObjectName("sectionTitle")
    desc_lbl = QLabel(description)
    desc_lbl.setObjectName("mutedLabel")
    desc_lbl.setWordWrap(True)

    layout.addWidget(title_lbl)
    layout.addWidget(desc_lbl)
    return card, layout


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Kali Command Center")
        self.resize(1100, 760)

        self.nmap_module = NmapModule()
        self.aircrack_module = AircrackModule()
        self.webscan_module = WebScanModule()
        self.netinfo_module = NetInfoModule()
        self.crypto_module = CryptoModule()
        self.worker: CommandWorker | None = None

        root = QWidget()
        root.setObjectName("rootWidget")
        self.setCentralWidget(root)
        outer = QHBoxLayout(root)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        # Sidebar
        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(230)
        side_layout = QVBoxLayout(sidebar)
        side_layout.setContentsMargins(14, 18, 14, 14)
        side_layout.setSpacing(6)

        title = QLabel("Kali Center")
        title.setObjectName("appTitle")
        subtitle = QLabel("Unified Security Toolkit")
        subtitle.setObjectName("appSubtitle")
        side_layout.addWidget(title)
        side_layout.addWidget(subtitle)
        side_layout.addSpacing(14)

        self.pages = QStackedWidget()
        self.nav_group = QButtonGroup(self)
        self.nav_group.setExclusive(True)

        page_defs = [
            ("Network Scanner (Nmap)", self._build_nmap_page()),
            ("Wireless (Aircrack-ng)", self._build_wireless_page()),
            ("Web Recon", self._build_web_page()),
            ("Network Info", self._build_netinfo_page()),
            ("Hash & Password", self._build_crypto_page()),
        ]

        for idx, (label, widget) in enumerate(page_defs):
            btn = QPushButton(label)
            btn.setObjectName("navBtn")
            btn.setCheckable(True)
            btn.clicked.connect(lambda checked, i=idx: self.pages.setCurrentIndex(i))
            self.nav_group.addButton(btn, idx)
            side_layout.addWidget(btn)
            self.pages.addWidget(widget)
            if idx == 0:
                btn.setChecked(True)

        side_layout.addStretch()
        self.status_badge = QLabel("Idle")
        self.status_badge.setObjectName("statusBadge")
        side_layout.addWidget(self.status_badge)

        outer.addWidget(sidebar)

        # Main workspace (tool page + shared console)
        content = QWidget()
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(20, 18, 20, 18)
        content_layout.setSpacing(12)

        content_layout.addWidget(self.pages, stretch=1)

        self.console = QTextEdit()
        self.console.setObjectName("console")
        self.console.setReadOnly(True)
        self.console.setMinimumHeight(220)

        console_header = QHBoxLayout()
        console_title = QLabel("System Console")
        console_title.setObjectName("sectionTitle")
        console_header.addWidget(console_title)
        console_header.addStretch()

        self.stop_btn = QPushButton("Stop")
        self.stop_btn.setObjectName("dangerBtn")
        self.stop_btn.setEnabled(False)
        self.stop_btn.clicked.connect(self.stop_command)

        copy_btn = QPushButton("Copy")
        copy_btn.setObjectName("secondaryBtn")
        copy_btn.clicked.connect(lambda: QApplication.clipboard().setText(self.console.toPlainText()))

        save_btn = QPushButton("Save Log")
        save_btn.setObjectName("secondaryBtn")
        save_btn.clicked.connect(self.save_console_log)

        clear_btn = QPushButton("Clear")
        clear_btn.setObjectName("secondaryBtn")
        clear_btn.clicked.connect(self.console.clear)

        for b in (self.stop_btn, copy_btn, save_btn, clear_btn):
            console_header.addWidget(b)

        content_layout.addLayout(console_header)
        content_layout.addWidget(self.console, stretch=1)

        outer.addWidget(content, stretch=1)

    def _wrap_scroll(self, inner: QWidget) -> QScrollArea:
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(inner)
        return scroll

    def _build_nmap_page(self) -> QScrollArea:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)

        card, card_layout = make_card(
            "Network Scanner (Nmap)",
            "Discover hosts, open ports, service versions, and operating systems on authorized networks.",
        )

        form = QFormLayout()
        form.setSpacing(10)

        self.nmap_target = QLineEdit()
        self.nmap_target.setPlaceholderText("e.g. 192.168.1.1 or 10.0.0.0/24")

        self.nmap_profile = QComboBox()
        self.nmap_profile.addItems(list(NmapModule.PROFILES.keys()))
        self.nmap_profile.setCurrentText("Service Version (-sV -T4)")

        self.nmap_ports = QLineEdit()
        self.nmap_ports.setPlaceholderText("Optional: e.g. 22,80,443 or 1-1000")

        form.addRow("Target:", self.nmap_target)
        form.addRow("Profile:", self.nmap_profile)
        form.addRow("Ports:", self.nmap_ports)
        card_layout.addLayout(form)

        btn_row = QHBoxLayout()
        run_btn = QPushButton("Run Nmap Scan")
        run_btn.clicked.connect(self.run_nmap)
        btn_row.addWidget(run_btn)
        btn_row.addStretch()
        card_layout.addLayout(btn_row)

        layout.addWidget(card)
        layout.addStretch()
        return self._wrap_scroll(page)

    def _build_wireless_page(self) -> QScrollArea:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)

        iface_card, iface_layout = make_card(
            "Wireless Interfaces & Monitor Mode",
            "Inspect wireless adapters, scan nearby networks, or toggle monitor mode via airmon-ng (prompts for privilege via pkexec when needed).",
        )
        form = QFormLayout()
        self.wifi_iface = QLineEdit()
        self.wifi_iface.setPlaceholderText("e.g. wlan0 or wlan0mon")
        form.addRow("Interface:", self.wifi_iface)
        iface_layout.addLayout(form)

        row = QHBoxLayout()
        list_btn = QPushButton("List Interfaces")
        list_btn.setObjectName("secondaryBtn")
        list_btn.clicked.connect(lambda: self.start_command(self.aircrack_module.list_interfaces_command()))

        scan_btn = QPushButton("Scan Wi-Fi (nmcli)")
        scan_btn.setObjectName("secondaryBtn")
        scan_btn.clicked.connect(lambda: self.start_command(self.aircrack_module.scan_wifi_command()))

        mon_start_btn = QPushButton("Start Monitor")
        mon_start_btn.clicked.connect(self.run_mon_start)

        mon_stop_btn = QPushButton("Stop Monitor")
        mon_stop_btn.setObjectName("secondaryBtn")
        mon_stop_btn.clicked.connect(self.run_mon_stop)

        for b in (list_btn, scan_btn, mon_start_btn, mon_stop_btn):
            row.addWidget(b)
        row.addStretch()
        iface_layout.addLayout(row)
        layout.addWidget(iface_card)

        crack_card, crack_layout = make_card(
            "Handshake Analyzer (aircrack-ng)",
            "Test a captured WPA/WPA2 handshake against a wordlist for authorized security auditing.",
        )
        cform = QFormLayout()

        self.cap_input = QLineEdit()
        self.cap_input.setPlaceholderText("/path/to/capture.cap")
        cap_browse = QPushButton("Browse")
        cap_browse.setObjectName("secondaryBtn")
        cap_browse.clicked.connect(lambda: self._browse_file(self.cap_input, "Capture Files (*.cap *.pcap *.pcapng);;All Files (*)"))
        cap_row = QHBoxLayout()
        cap_row.addWidget(self.cap_input)
        cap_row.addWidget(cap_browse)

        self.wl_input = QLineEdit()
        self.wl_input.setPlaceholderText("Leave empty for bundled wordlist.txt")
        wl_browse = QPushButton("Browse")
        wl_browse.setObjectName("secondaryBtn")
        wl_browse.clicked.connect(lambda: self._browse_file(self.wl_input, "Wordlists (*.txt *.lst);;All Files (*)"))
        wl_row = QHBoxLayout()
        wl_row.addWidget(self.wl_input)
        wl_row.addWidget(wl_browse)

        self.bssid_input = QLineEdit()
        self.bssid_input.setPlaceholderText("Optional: AA:BB:CC:DD:EE:FF")

        cform.addRow("Capture File:", cap_row)
        cform.addRow("Wordlist:", wl_row)
        cform.addRow("BSSID:", self.bssid_input)
        crack_layout.addLayout(cform)

        crack_btn_row = QHBoxLayout()
        crack_btn = QPushButton("Run aircrack-ng")
        crack_btn.clicked.connect(self.run_aircrack)
        crack_btn_row.addWidget(crack_btn)
        crack_btn_row.addStretch()
        crack_layout.addLayout(crack_btn_row)

        layout.addWidget(crack_card)
        layout.addStretch()
        return self._wrap_scroll(page)

    def _build_web_page(self) -> QScrollArea:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)

        card, card_layout = make_card(
            "Web Reconnaissance",
            "Fingerprint technologies (WhatWeb), check server configuration (Nikto), or enumerate paths (Gobuster) on authorized URLs.",
        )

        form = QFormLayout()
        self.web_url = QLineEdit()
        self.web_url.setPlaceholderText("https://example.com")

        self.web_wordlist = QLineEdit()
        self.web_wordlist.setPlaceholderText("Leave empty for bundled wordlist.txt")
        wl_browse = QPushButton("Browse")
        wl_browse.setObjectName("secondaryBtn")
        wl_browse.clicked.connect(lambda: self._browse_file(self.web_wordlist, "Wordlists (*.txt);;All Files (*)"))
        wl_row = QHBoxLayout()
        wl_row.addWidget(self.web_wordlist)
        wl_row.addWidget(wl_browse)

        form.addRow("Target URL:", self.web_url)
        form.addRow("Wordlist (Gobuster):", wl_row)
        card_layout.addLayout(form)

        btn_row = QHBoxLayout()
        ww_btn = QPushButton("Run WhatWeb")
        ww_btn.clicked.connect(self.run_whatweb)
        nk_btn = QPushButton("Run Nikto")
        nk_btn.setObjectName("secondaryBtn")
        nk_btn.clicked.connect(self.run_nikto)
        gb_btn = QPushButton("Run Gobuster")
        gb_btn.setObjectName("secondaryBtn")
        gb_btn.clicked.connect(self.run_gobuster)
        for b in (ww_btn, nk_btn, gb_btn):
            btn_row.addWidget(b)
        btn_row.addStretch()
        card_layout.addLayout(btn_row)

        layout.addWidget(card)
        layout.addStretch()
        return self._wrap_scroll(page)

    def _build_netinfo_page(self) -> QScrollArea:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)

        card, card_layout = make_card(
            "Local Network Information",
            "View your hostname, DNS servers, interfaces, routing table, and listening ports.",
        )

        btn_row = QHBoxLayout()
        refresh_btn = QPushButton("Refresh Network Summary")
        refresh_btn.clicked.connect(self.run_netinfo)
        btn_row.addWidget(refresh_btn)
        btn_row.addStretch()
        card_layout.addLayout(btn_row)

        layout.addWidget(card)
        layout.addStretch()
        return self._wrap_scroll(page)

    def _build_crypto_page(self) -> QScrollArea:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)

        hash_card, hash_layout = make_card(
            "Hash Generator",
            "Compute MD5, SHA-1, SHA-256, and SHA-512 digests offline.",
        )
        hform = QFormLayout()
        self.hash_input = QLineEdit()
        self.hash_input.setPlaceholderText("Enter text to hash")
        hform.addRow("Input Text:", self.hash_input)
        hash_layout.addLayout(hform)

        hbtn_row = QHBoxLayout()
        hash_btn = QPushButton("Generate Hashes")
        hash_btn.clicked.connect(self.run_hashes)
        hbtn_row.addWidget(hash_btn)
        hbtn_row.addStretch()
        hash_layout.addLayout(hbtn_row)
        layout.addWidget(hash_card)

        pw_card, pw_layout = make_card(
            "Password Strength Analyzer",
            "Estimate character-pool entropy and strength locally without sending anything over the network.",
        )
        pform = QFormLayout()
        self.pw_input = QLineEdit()
        self.pw_input.setPlaceholderText("Enter a password to evaluate")
        self.pw_input.setEchoMode(QLineEdit.EchoMode.Password)
        pform.addRow("Password:", self.pw_input)
        pw_layout.addLayout(pform)

        pbtn_row = QHBoxLayout()
        pw_btn = QPushButton("Analyze Strength")
        pw_btn.clicked.connect(self.run_password_analysis)
        pbtn_row.addWidget(pw_btn)
        pbtn_row.addStretch()
        pw_layout.addLayout(pbtn_row)
        layout.addWidget(pw_card)

        layout.addStretch()
        return self._wrap_scroll(page)

    def _browse_file(self, target_edit: QLineEdit, file_filter: str) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "Select File", "", file_filter)
        if path:
            target_edit.setText(path)

    def start_command(self, cmd: list[str]) -> None:
        if self.worker is not None and self.worker.isRunning():
            self.append_console("[!] A command is already running. Click Stop first.\n")
            return

        self.console.clear()
        self.append_console(f"$ {shlex.join(cmd)}\n\n")
        self.status_badge.setText(f"Running: {cmd[0]}")
        self.stop_btn.setEnabled(True)

        self.worker = CommandWorker(cmd)
        self.worker.output_signal.connect(self.append_console)
        self.worker.finished_signal.connect(self.command_finished)
        self.worker.start()

    def stop_command(self) -> None:
        if self.worker is not None and self.worker.isRunning():
            self.append_console("\n[*] Stopping process...\n")
            self.worker.cancel()

    def append_console(self, text: str) -> None:
        self.console.moveCursor(QTextCursor.MoveOperation.End)
        self.console.insertPlainText(text)
        self.console.ensureCursorVisible()

    def command_finished(self, code: int, final_output: str) -> None:
        self.stop_btn.setEnabled(False)
        if code == 127:
            self.append_console(f"\n[!] {final_output}\n")
            self.status_badge.setText("Tool missing")
        elif code == -15:
            self.append_console("\n[*] Process cancelled.\n")
            self.status_badge.setText("Cancelled")
        elif code == 0:
            self.append_console(f"\n[+] Finished (exit code {code}).\n")
            self.status_badge.setText("Done")
        else:
            self.append_console(f"\n[!] Finished with exit code {code}.\n")
            self.status_badge.setText(f"Exit {code}")

    def save_console_log(self) -> None:
        path, _ = QFileDialog.getSaveFileName(
            self, "Save Console Log", "kali-center-log.txt", "Text Files (*.txt);;All Files (*)"
        )
        if path:
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(self.console.toPlainText())
            self.status_badge.setText("Log saved")

    def _safe_build_and_run(self, fn) -> None:
        try:
            cmd = fn()
        except ValueError as exc:
            self.append_console(f"[!] {exc}\n")
            return
        self.start_command(cmd)

    def run_nmap(self) -> None:
        self._safe_build_and_run(
            lambda: self.nmap_module.get_command(
                self.nmap_target.text(),
                self.nmap_profile.currentText(),
                self.nmap_ports.text(),
            )
        )

    def run_mon_start(self) -> None:
        self._safe_build_and_run(lambda: self.aircrack_module.start_monitor_command(self.wifi_iface.text()))

    def run_mon_stop(self) -> None:
        self._safe_build_and_run(lambda: self.aircrack_module.stop_monitor_command(self.wifi_iface.text()))

    def run_aircrack(self) -> None:
        self._safe_build_and_run(
            lambda: self.aircrack_module.crack_handshake_command(
                self.cap_input.text(),
                self.wl_input.text(),
                self.bssid_input.text(),
            )
        )

    def run_whatweb(self) -> None:
        self._safe_build_and_run(lambda: self.webscan_module.whatweb_command(self.web_url.text()))

    def run_nikto(self) -> None:
        self._safe_build_and_run(lambda: self.webscan_module.nikto_command(self.web_url.text()))

    def run_gobuster(self) -> None:
        self._safe_build_and_run(
            lambda: self.webscan_module.gobuster_command(self.web_url.text(), self.web_wordlist.text())
        )

    def run_netinfo(self) -> None:
        self.console.clear()
        self.append_console(self.netinfo_module.get_summary() + "\n")
        self.status_badge.setText("NetInfo ready")

    def run_hashes(self) -> None:
        text = self.hash_input.text()
        hashes = self.crypto_module.generate_hashes(text)
        self.console.clear()
        self.append_console("=== Hash Output ===\n")
        for alg, digest in hashes.items():
            self.append_console(f"{alg:>6}: {digest}\n")
        self.status_badge.setText("Hashes generated")

    def run_password_analysis(self) -> None:
        result = self.crypto_module.analyze_password(self.pw_input.text())
        self.console.clear()
        self.append_console("=== Password Strength Analysis ===\n")
        for key, value in result.items():
            self.append_console(f"{key.replace('_', ' ').title()}: {value}\n")
        self.status_badge.setText(f"Strength: {result['strength']}")


def load_stylesheet(app: QApplication) -> None:
    qss_path = os.path.join(APP_DIR, "ui", "styles.qss")
    if os.path.isfile(qss_path):
        with open(qss_path, "r", encoding="utf-8") as fh:
            app.setStyleSheet(fh.read())


if __name__ == "__main__":
    app = QApplication(sys.argv)
    load_stylesheet(app)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())
