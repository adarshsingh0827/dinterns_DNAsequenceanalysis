import html
import json
import math
import re
import sys
from pathlib import Path

import requests
from PySide6.QtCore import Qt, QProcess, QRectF, QTimer
from PySide6.QtGui import (
    QColor, QFont, QIcon, QPainter, QPen, QPixmap, QRadialGradient, QTextCursor,
)
from PySide6.QtWidgets import (
    QApplication, QCheckBox, QFrame, QHBoxLayout, QLabel, QLineEdit, QMenu,
    QMessageBox, QPushButton, QSystemTrayIcon, QTextBrowser, QVBoxLayout, QWidget,
)
from online_search import open_web_search, search_free_reference, web_context


class OrbWidget(QWidget):
    """Animated cyan NOVA core, drawn with Qt so it needs no image assets."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.listening = False
        self.phase = 0
        self.setMinimumSize(420, 420)
        self.setMaximumSize(460, 460)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.animate)
        self.timer.start(45)

    def animate(self):
        self.phase = (self.phase + (4 if self.listening else 1)) % 360
        self.update()

    def set_listening(self, value):
        self.listening = value
        self.update()

    def paintEvent(self, _event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        side = min(self.width(), self.height())
        center = self.rect().center()
        radius = side * (0.37 + (0.014 * (1 + (self.phase % 40) / 40) if self.listening else 0))
        core = QRectF(center.x() - radius, center.y() - radius, radius * 2, radius * 2)

        glow = QRadialGradient(center.x(), center.y(), radius * 1.85)
        glow.setColorAt(0.0, QColor(24, 190, 255, 175 if self.listening else 135))
        glow.setColorAt(0.42, QColor(19, 101, 231, 104))
        glow.setColorAt(1.0, QColor(7, 17, 31, 0))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(glow)
        painter.drawEllipse(QRectF(center.x() - radius * 1.55, center.y() - radius * 1.55,
                                   radius * 3.1, radius * 3.1))

        core_glass = QRadialGradient(center.x() - radius * 0.28, center.y() - radius * 0.4, radius * 1.55)
        core_glass.setColorAt(0.0, QColor(24, 100, 174, 250))
        core_glass.setColorAt(0.52, QColor(8, 48, 112, 248))
        core_glass.setColorAt(1.0, QColor(3, 17, 52, 244))
        painter.setBrush(core_glass)
        painter.setPen(QPen(QColor(84, 218, 255, 245), 2.4))
        painter.drawEllipse(core)

        ring = core.adjusted(-14, -14, 14, 14)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.setPen(QPen(QColor(48, 132, 245, 185), 2.0))
        painter.drawEllipse(ring)
        arc = ring.adjusted(-9, -9, 9, 9)
        painter.setPen(QPen(QColor(87, 222, 255, 250), 3.0))
        painter.drawArc(arc, -self.phase * 16, 220 * 16)
        outer = arc.adjusted(-9, -9, 9, 9)
        painter.setPen(QPen(QColor(45, 123, 223, 155), 1.4, Qt.PenStyle.DashLine))
        painter.drawEllipse(outer)
        painter.setPen(QPen(QColor(99, 229, 255, 220), 3.4))
        painter.drawArc(outer, (self.phase + 160) * 16, 66 * 16)

        satellite_ring = outer.adjusted(-15, -15, 15, 15)
        painter.setPen(QPen(QColor(38, 103, 198, 115), 1.2))
        painter.drawEllipse(satellite_ring)
        for index in range(8):
            angle = math.radians(self.phase * 0.7 + index * 45)
            point_x = center.x() + math.cos(angle) * satellite_ring.width() * 0.5
            point_y = center.y() + math.sin(angle) * satellite_ring.height() * 0.5
            dot_size = 5 if index % 2 == 0 else 3
            dot_color = QColor(106, 229, 255, 225 if index % 2 == 0 else 125)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(dot_color)
            painter.drawEllipse(QRectF(point_x - dot_size / 2, point_y - dot_size / 2,
                                       dot_size, dot_size))

        painter.setPen(QPen(QColor(156, 235, 255, 160), 1.0))
        painter.drawLine(center.x(), int(outer.top()) - 4, center.x(), int(outer.top()) + 7)
        painter.drawLine(center.x(), int(outer.bottom()) - 7, center.x(), int(outer.bottom()) + 4)
        painter.drawLine(int(outer.left()) - 4, center.y(), int(outer.left()) + 7, center.y())
        painter.drawLine(int(outer.right()) - 7, center.y(), int(outer.right()) + 4, center.y())

        painter.setPen(QColor(232, 249, 255))
        logo_font = QFont("Segoe UI", 30, QFont.Weight.DemiBold)
        logo_font.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, 4)
        painter.setFont(logo_font)
        painter.drawText(core, Qt.AlignmentFlag.AlignCenter, "NOVA")
        painter.setPen(QColor(114, 205, 235))
        painter.setFont(QFont("Segoe UI", 8, QFont.Weight.Medium))
        painter.drawText(QRectF(core.left(), core.center().y() + 35, core.width(), 22),
                         Qt.AlignmentFlag.AlignCenter,
                         "LISTENING" if self.listening else "AI CORE READY")


class NOVA(QWidget):
    def __init__(self, start_hidden=False, startup_greeting=False):
        super().__init__()
        self.start_hidden = start_hidden
        self.startup_greeting = startup_greeting
        self.setWindowTitle("NOVA | Personal AI")
        self.setObjectName("novaWindow")
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setWindowOpacity(0.84)
        self.resize(1240, 820)
        self.setMinimumSize(1000, 700)

        self.setStyleSheet("""
            QWidget { color:#e9f3fc; font-family:'Segoe UI'; font-size:14px; }
            QWidget#novaWindow { background:rgba(5,13,28,232); border:1px solid rgba(73,184,231,110);
                                 border-radius:24px; }
            QFrame#sidePanel { background:rgba(8,25,48,165); border:1px solid rgba(45,134,190,125);
                               border-radius:22px; }
            QLabel#brand { color:#eaf9ff; font-size:34px; font-weight:700; letter-spacing:5px; }
            QLabel#tagline { color:#70d9ff; font-size:9px; letter-spacing:2px; }
            QLabel#voiceStatus { color:#9bdff2; background:#0d2637; border:1px solid #164b62;
                                 border-radius:12px; padding:8px 10px; }
            QLabel#chatTitle { color:#eaf4ff; font-size:18px; font-weight:600; }
            QLabel#chatHint { color:#8097ad; font-size:12px; }
            QTextBrowser { background:rgba(7,20,37,130); border:1px solid rgba(30,70,101,145); border-radius:18px;
                           padding:14px; selection-background-color:#145278; }
            QLineEdit { background:rgba(12,31,52,155); border:1px solid rgba(44,103,143,165); border-radius:13px;
                        padding:14px 16px; color:#f3f8fc; }
            QLineEdit:focus { border:1px solid #58d8ff; }
            QPushButton { background:#0c75a8; color:white; border:1px solid #47c8f4;
                          border-radius:12px; padding:11px 16px; font-weight:600; }
            QPushButton:hover { background:#0b96cf; }
            QPushButton#voiceButton { background:rgba(8,58,88,230); border:1px solid #46cafa; }
            QPushButton#voiceButton[active="true"] { background:#123e73; border-color:#64cfff; }
            QPushButton#clearButton { background:rgba(14,34,57,215); border-color:#315470; color:#abc0d2; }
            QPushButton:disabled { background:#223344; color:#8194a5; }
            QCheckBox { color:#afc7d9; spacing:7px; }
            QCheckBox::indicator { width:16px; height:16px; border-radius:4px;
                                   border:1px solid #42627a; background:#0b1725; }
            QCheckBox::indicator:checked { background:#159bc1; border-color:#36c7e8; }
        """)

        self.history_path = Path(__file__).resolve().with_name("nova_chat_history.json")
        self.history = [{
            "role": "system",
            "content": (
                "You are NOVA, a helpful desktop assistant. Reply clearly and briefly "
                "in the user's language. Do not claim to have opened or seen apps/files."
            ),
        }]
        self.load_chat_history()

        root = QHBoxLayout(self)
        root.setContentsMargins(22, 22, 22, 22)
        root.setSpacing(20)

        side = QFrame()
        side.setObjectName("sidePanel")
        side.setFixedWidth(480)
        side_layout = QVBoxLayout(side)
        side_layout.setContentsMargins(20, 22, 20, 20)
        side_layout.setSpacing(9)

        brand = QLabel("NOVA")
        brand.setObjectName("brand")
        tagline = QLabel("PERSONAL AI  /  ALWAYS READY")
        tagline.setObjectName("tagline")
        side_layout.addWidget(brand, alignment=Qt.AlignmentFlag.AlignHCenter)
        side_layout.addWidget(tagline, alignment=Qt.AlignmentFlag.AlignHCenter)
        side_layout.addSpacing(2)
        self.orb = OrbWidget()
        side_layout.addWidget(self.orb, alignment=Qt.AlignmentFlag.AlignHCenter)
        self.voice_status = QLabel("Voice off")
        self.voice_status.setObjectName("voiceStatus")
        self.voice_status.setAlignment(Qt.AlignmentFlag.AlignCenter)
        side_layout.addWidget(self.voice_status)
        self.voice_button = QPushButton("Start voice")
        self.voice_button.setObjectName("voiceButton")
        self.voice_button.setProperty("active", False)
        self.voice_button.clicked.connect(self.toggle_voice)
        side_layout.addWidget(self.voice_button)
        self.web_search_toggle = QCheckBox("Free web references")
        self.web_search_toggle.setToolTip(
            "Use free Wikipedia references with local AI; open browser search if none are found"
        )
        side_layout.addWidget(self.web_search_toggle)
        root.addWidget(side)

        content = QVBoxLayout()
        content.setSpacing(12)
        top = QHBoxLayout()
        heading = QVBoxLayout()
        chat_title = QLabel("Conversation")
        chat_title.setObjectName("chatTitle")
        chat_hint = QLabel("LOCAL AI  /  VOICE  /  FREE WEB REFERENCES")
        chat_hint.setObjectName("chatHint")
        heading.addWidget(chat_title)
        heading.addWidget(chat_hint)
        top.addLayout(heading)
        top.addStretch(1)
        self.clear_button = QPushButton("Clear history")
        self.clear_button.setObjectName("clearButton")
        self.clear_button.clicked.connect(self.clear_chat)
        top.addWidget(self.clear_button)
        content.addLayout(top)

        self.chat = QTextBrowser()
        self.chat.setReadOnly(True)
        self.chat.setOpenExternalLinks(True)
        content.addWidget(self.chat, 1)
        composer = QHBoxLayout()
        self.input = QLineEdit()
        self.input.setPlaceholderText("Message NOVA...")
        self.input.returnPressed.connect(self.send_message)
        self.send_button = QPushButton("Send")
        self.send_button.clicked.connect(self.send_message)
        composer.addWidget(self.input, 1)
        composer.addWidget(self.send_button)
        content.addLayout(composer)
        root.addLayout(content, 1)

        if len(self.history) > 1:
            self.chat.append("<p style='color:#7792a9;'>Previous chat restored</p>")
            for message in self.history[1:]:
                self.append_message(message["role"], message["content"])
        else:
            self.append_message("assistant", "Hi! I'm NOVA. Your local AI core is ready.")

        self.voice_process = QProcess(self)
        self.voice_process.setProcessChannelMode(QProcess.ProcessChannelMode.MergedChannels)
        self.voice_process.readyReadStandardOutput.connect(self.read_voice_output)
        self.voice_process.started.connect(self.voice_started)
        self.voice_process.finished.connect(self.voice_finished)
        self.voice_process.errorOccurred.connect(self.voice_error)
        self.voice_output_buffer = ""
        self.last_voice_answer = None

        self.tray = QSystemTrayIcon(self)
        self.tray.setIcon(self.make_tray_icon())
        self.tray.setToolTip("NOVA is ready")
        menu = QMenu()
        menu.addAction("Open NOVA", self.show_window)
        self.tray_voice_action = menu.addAction("Start voice", self.toggle_voice)
        menu.addSeparator()
        menu.addAction("Exit NOVA", self.quit_app)
        self.tray.setContextMenu(menu)
        self.tray.activated.connect(self.tray_activated)
        self.tray.show()

        if self.start_hidden:
            self.hide()
            QTimer.singleShot(
                900,
                lambda: self.start_voice(startup_greeting=self.startup_greeting),
            )

    def make_tray_icon(self):
        pixmap = QPixmap(64, 64)
        pixmap.fill(Qt.GlobalColor.transparent)
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        gradient = QRadialGradient(32, 32, 30)
        gradient.setColorAt(0, QColor("#154d70"))
        gradient.setColorAt(1, QColor("#07111e"))
        painter.setBrush(gradient)
        painter.setPen(QPen(QColor("#45dfff"), 2))
        painter.drawEllipse(5, 5, 54, 54)
        painter.setPen(QColor("#dcfaff"))
        painter.setFont(QFont("Segoe UI", 13, QFont.Weight.Bold))
        painter.drawText(pixmap.rect(), Qt.AlignmentFlag.AlignCenter, "L")
        painter.end()
        return QIcon(pixmap)

    def load_chat_history(self):
        try:
            saved = json.loads(self.history_path.read_text(encoding="utf-8"))
            messages = [
                item for item in saved
                if isinstance(item, dict)
                and item.get("role") in ("user", "assistant")
                and isinstance(item.get("content"), str)
            ]
            self.history.extend(messages[-1000:])
        except FileNotFoundError:
            pass
        except (OSError, json.JSONDecodeError) as error:
            print(f"Could not load chat history: {error}")

    def save_chat_history(self):
        messages = self.history[1:][-1000:]
        self.history = self.history[:1] + messages
        temp_path = self.history_path.with_suffix(".tmp")
        try:
            temp_path.write_text(
                json.dumps(messages, ensure_ascii=False, indent=2), encoding="utf-8"
            )
            temp_path.replace(self.history_path)
        except OSError as error:
            print(f"Could not save chat history: {error}")

    def append_message(self, role, content):
        is_user = role == "user"
        label = "YOU" if is_user else "NOVA"
        background = "#102a3c" if is_user else "#0c2233"
        border = "#1d6682" if is_user else "#16445f"
        escaped = html.escape(content).replace("\n", "<br>")
        escaped = re.sub(
            r"(https?://[^\s<]+)",
            lambda match: (
                f'<a href="{html.escape(match.group(1), quote=True)}" '
                f'style="color:#67dfff;">{match.group(1)}</a>'
            ),
            escaped,
        )
        alignment = "right" if is_user else "left"
        self.chat.append(
            f'<div align="{alignment}" style="margin:8px 4px;">'
            f'<table style="background-color:{background}; border:1px solid {border}; '
            'border-radius:13px; padding:9px 13px;">'
            f'<tr><td><span style="color:#62cde9; font-size:9pt;">{label}</span>'
            f'<br><span style="color:#e9f3fc;">{escaped}</span></td></tr></table></div>'
        )
        self.chat.ensureCursorVisible()

    def clear_chat(self):
        choice = QMessageBox.question(
            self, "Clear history", "Delete the saved chat from this computer?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if choice != QMessageBox.StandardButton.Yes:
            return
        self.history = self.history[:1]
        try:
            self.history_path.unlink(missing_ok=True)
        except OSError as error:
            print(f"Could not delete chat history: {error}")
        self.chat.clear()
        self.append_message("assistant", "History cleared. What would you like to ask?")

    def send_message(self):
        question = self.input.text().strip()
        if not question:
            return
        self.append_message("user", question)
        self.input.clear()
        self.send_button.setEnabled(False)
        self.send_button.setText("Thinking...")
        self.history.append({"role": "user", "content": question})
        self.save_chat_history()

        try:
            sources = []
            messages = [self.history[0]] + self.history[1:][-20:]
            if self.web_search_toggle.isChecked():
                try:
                    sources = search_free_reference(question)
                except requests.RequestException:
                    sources = []
                if sources:
                    messages.insert(1, {
                        "role": "system",
                        "content": (
                            "Answer from the supplied Wikipedia snippets only. Reply briefly, "
                            "cite sources by number like [1], and do not invent facts."
                        ),
                    })
                    messages[-1] = {
                        "role": "user",
                        "content": question + "\n\nReference results:\n" + web_context(sources),
                    }
                else:
                    self.history.pop()
                    self.save_chat_history()
                    if open_web_search(question):
                        self.append_message("assistant", "No Wikipedia result; I opened a web search in your browser.")
                    else:
                        self.append_message("assistant", "I could not find a reference or open the browser.")
                    return

            response = requests.post(
                "http://localhost:11434/api/chat",
                json={
                    "model": "qwen2.5:3b",
                    "messages": messages,
                    "stream": False,
                    "keep_alive": "60s",
                },
                timeout=180,
            )
            response.raise_for_status()
            answer = response.json()["message"]["content"].strip()
            assistant_text = answer
            if sources:
                assistant_text += "\n\nSources:\n" + "\n".join(
                    f"{source['title']} - {source['link']}" for source in sources
                )
            self.history.append({"role": "assistant", "content": assistant_text})
            self.save_chat_history()
            self.append_message("assistant", assistant_text)
        except (requests.RequestException, KeyError, ValueError) as error:
            self.append_message("assistant", f"Local AI is unavailable: {error}")
            self.history.pop()
            self.save_chat_history()
        finally:
            self.send_button.setEnabled(True)
            self.send_button.setText("Send")

    def toggle_voice(self):
        if self.voice_process.state() == QProcess.ProcessState.NotRunning:
            self.start_voice()
        else:
            self.voice_status.setText("Stopping voice...")
            self.orb.set_listening(False)
            self.voice_button.setEnabled(False)
            self.voice_process.terminate()
            QTimer.singleShot(1800, self.kill_voice_if_running)

    def start_voice(self, startup_greeting=False):
        if self.voice_process.state() != QProcess.ProcessState.NotRunning:
            return
        script = Path(__file__).resolve().with_name("nova_multilingual.py")
        if not script.exists():
            self.append_message("assistant", "Voice assistant script was not found.")
            return
        self.voice_status.setText("Starting voice...")
        self.voice_button.setText("Starting...")
        self.voice_button.setEnabled(False)
        arguments = ["-u", str(script)]
        if startup_greeting:
            arguments.append("--startup-greeting")
        pythonw = Path(sys.executable).with_name("pythonw.exe")
        interpreter = str(pythonw if pythonw.is_file() else sys.executable)
        self.voice_process.start(interpreter, arguments)

    def voice_started(self):
        self.voice_button.setEnabled(True)
        self.voice_button.setText("Stop voice")
        self.voice_button.setProperty("active", True)
        self.voice_button.style().unpolish(self.voice_button)
        self.voice_button.style().polish(self.voice_button)
        self.voice_status.setText("Starting microphone...")
        self.tray_voice_action.setText("Stop voice")

    def read_voice_output(self):
        raw = bytes(self.voice_process.readAllStandardOutput())
        self.voice_output_buffer += raw.decode("utf-8", errors="replace")
        lines = self.voice_output_buffer.splitlines(keepends=True)
        self.voice_output_buffer = ""
        for line in lines:
            if not line.endswith(("\n", "\r")):
                self.voice_output_buffer += line
            else:
                self.handle_voice_line(line.strip())

    def handle_voice_line(self, line):
        if "Microphone ready:" in line:
            device = line.split("Microphone ready:", 1)[1].strip()
            self.voice_status.setText(f"Listening · {device}")
            self.orb.set_listening(True)
            self.tray.setToolTip("NOVA is listening")
        elif line.startswith("You said:"):
            message = line.split(":", 1)[1].strip()
            self.append_message("user", message)
            self.history.append({"role": "user", "content": message})
            self.save_chat_history()
        elif line.startswith("NOVA AI:"):
            message = line.split(":", 1)[1].strip()
            self.last_voice_answer = message
            self.append_message("assistant", message)
            self.history.append({"role": "assistant", "content": message})
            self.save_chat_history()
        elif line.startswith("NOVA:"):
            message = line.split(":", 1)[1].strip()
            if message == self.last_voice_answer:
                self.last_voice_answer = None
                return
            if message.startswith("Hello! I am NOVA."):
                return
            self.append_message("assistant", message)
            self.history.append({"role": "assistant", "content": message})
            self.save_chat_history()
        elif "could not start:" in line:
            self.append_message("assistant", line.split(":", 1)[1].strip())
            self.voice_status.setText("Voice unavailable")
            self.orb.set_listening(False)

    def kill_voice_if_running(self):
        if self.voice_process.state() != QProcess.ProcessState.NotRunning:
            self.voice_process.kill()

    def voice_error(self, _error):
        if self.voice_process.state() == QProcess.ProcessState.NotRunning:
            self.voice_status.setText("Voice unavailable")
            self.voice_button.setText("Start voice")
            self.voice_button.setEnabled(True)
            self.append_message("assistant", "Could not start the voice assistant process.")

    def voice_finished(self, _exit_code, _exit_status):
        if self.voice_output_buffer.strip():
            self.handle_voice_line(self.voice_output_buffer.strip())
            self.voice_output_buffer = ""
        self.voice_status.setText("Voice off")
        self.orb.set_listening(False)
        self.voice_button.setText("Start voice")
        self.voice_button.setProperty("active", False)
        self.voice_button.setEnabled(True)
        self.voice_button.style().unpolish(self.voice_button)
        self.voice_button.style().polish(self.voice_button)
        self.tray_voice_action.setText("Start voice")
        self.tray.setToolTip("NOVA is ready")

    def show_window(self):
        self.showNormal()
        self.raise_()
        self.activateWindow()

    def tray_activated(self, reason):
        if reason == QSystemTrayIcon.ActivationReason.DoubleClick:
            self.show_window()

    def quit_app(self):
        if self.voice_process.state() != QProcess.ProcessState.NotRunning:
            self.voice_process.kill()
            self.voice_process.waitForFinished(1800)
        self.tray.hide()
        QApplication.quit()

    def closeEvent(self, event):
        self.hide()
        event.ignore()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    background_mode = "--background" in sys.argv
    startup_greeting = "--startup-greeting" in sys.argv
    window = NOVA(start_hidden=background_mode, startup_greeting=startup_greeting)
    if not background_mode:
        window.show()
    sys.exit(app.exec())
