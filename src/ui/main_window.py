from PyQt6.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
                             QPushButton, QComboBox, QLabel, QFileDialog,
                             QMenuBar, QMessageBox)
from PyQt6.QtCore import Qt, QTimer, pyqtSignal, QObject
from PyQt6.QtGui import QAction, QPainter, QColor
from src.midi.manager import MidiManager
from src.recorder.recorder import MidiRecorder
import time

class MidiSignal(QObject):
    note_event = pyqtSignal(object)

class TimelineWidget(QWidget):
    def __init__(self):
        super().__init__()
        self.setMinimumHeight(200)
        self.setStyleSheet("background-color: #1e1e1e; border-radius: 8px;")
        self.notes = []  # (note, start, duration, velocity)
        self.start_time = None

    def add_note(self, note, start, duration, velocity):
        self.notes.append((note, start, duration, velocity))
        self.update()

    def clear(self):
        self.notes = []
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor("#1e1e1e"))
        if not self.notes:
            painter.setPen(QColor("#666666"))
            painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, "Joue sur ton PSR-540 pour voir les notes ici")
            return
        max_time = max([s + d for _, s, d, _ in self.notes] + [5])
        for note, start, duration, velocity in self.notes:
            x = int((start / max_time) * self.width())
            w = max(4, int((duration / max_time) * self.width()))
            # Do = en bas, notes aigues = en haut
            y = self.height() - int(((note - 21) / 87) * self.height()) - 10
            color = QColor(0, 180, 255)
            color.setAlpha(80 + int(velocity / 127 * 175))
            painter.fillRect(x, y, w, 10, color)

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Mon Logiciel MIDI - Enregistreur PSR-540")
        self.setGeometry(100, 100, 900, 550)

        self.midi = MidiManager()
        self.recorder = MidiRecorder()
        self.signals = MidiSignal()
        self.signals.note_event.connect(self.on_note_event)
        self.midi.set_callback(self.on_midi_message)

        self.rec_start_display = 0
        self.timer = QTimer()
        self.timer.timeout.connect(self.update_timer)

        self.init_ui()

    def init_ui(self):
        # --- Menu Fichiers ---
        menubar = self.menuBar()
        file_menu = menubar.addMenu("Fichiers")
        save_action = QAction("Enregistrer / Exporter .mid...", self)
        save_action.triggered.connect(self.save_file)
        file_menu.addAction(save_action)
        file_menu.addSeparator()
        quit_action = QAction("Quitter", self)
        quit_action.triggered.connect(self.close)
        file_menu.addAction(quit_action)

        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)

        # --- Ligne Source ---
        source_layout = QHBoxLayout()
        source_layout.addWidget(QLabel("Source MIDI :"))
        self.source_combo = QComboBox()
        self.source_combo.setMinimumWidth(300)
        self.refresh_sources()
        source_layout.addWidget(self.source_combo)
        refresh_btn = QPushButton("↻ Actualiser")
        refresh_btn.clicked.connect(self.refresh_sources)
        source_layout.addWidget(refresh_btn)
        connect_btn = QPushButton("Connecter")
        connect_btn.clicked.connect(self.connect_source)
        source_layout.addWidget(connect_btn)
        self.status_label = QLabel("Non connecté")
        source_layout.addWidget(self.status_label)
        source_layout.addStretch()
        layout.addLayout(source_layout)

        # --- Timeline ---
        layout.addWidget(QLabel("Enregistrement :"))
        self.timeline = TimelineWidget()
        layout.addWidget(self.timeline)

        # --- Temps ---
        self.time_label = QLabel("00:00.0")
        self.time_label.setStyleSheet("font-size: 24px; font-weight: bold;")
        self.time_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.time_label)

        # --- Boutons ---
        btn_layout = QHBoxLayout()
        self.rec_btn = QPushButton("● REC")
        self.rec_btn.setStyleSheet("background-color: #e53935; color: white; font-size: 18px; padding: 15px; border-radius: 8px;")
        self.rec_btn.clicked.connect(self.toggle_rec)
        btn_layout.addWidget(self.rec_btn)

        self.stop_btn = QPushButton("■ STOP")
        self.stop_btn.setStyleSheet("font-size: 18px; padding: 15px; border-radius: 8px;")
        self.stop_btn.clicked.connect(self.stop_rec)
        self.stop_btn.setEnabled(False)
        btn_layout.addWidget(self.stop_btn)

        # Gros bouton Sauvegarder
        self.save_btn = QPushButton("💾 ENREGISTRER / EXPORTER .MID")
        self.save_btn.setStyleSheet("background-color: #1e88e5; color: white; font-size: 18px; padding: 15px; border-radius: 8px;")
        self.save_btn.clicked.connect(self.save_file)
        btn_layout.addWidget(self.save_btn)
        layout.addLayout(btn_layout)

        self.info_label = QLabel("Branche ton PSR-540 en MIDI-USB, clique sur Actualiser, puis Connecter.")
        self.info_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.info_label)

    def refresh_sources(self):
        self.source_combo.clear()
        sources = self.midi.list_inputs()
        if not sources:
            self.source_combo.addItem("Aucun périphérique trouvé - branche ton câble MIDI-USB")
        else:
            self.source_combo.addItems(sources)

    def connect_source(self):
        name = self.source_combo.currentText()
        if "Aucun" in name:
            return
        try:
            self.midi.open(name)
            self.status_label.setText(f"Connecté : {name}")
            self.status_label.setStyleSheet("color: green;")
            self.info_label.setText(f"Connecté au {name} - Tu peux jouer !")
        except Exception as e:
            QMessageBox.warning(self, "Erreur", f"Impossible de se connecter : {e}")

    def on_midi_message(self, msg):
        # Appelé depuis le thread MIDI, on passe par un signal Qt
        result = self.recorder.add_message(msg)
        if result:
            self.signals.note_event.emit(result)

    def on_note_event(self, result):
        if result[0] == 'off':
            _, note, vel, start, duration = result
            self.timeline.add_note(note, start, duration, vel)

    def toggle_rec(self):
        if not self.recorder.is_recording:
            self.recorder.start()
            self.timeline.clear()
            self.rec_start_display = time.time()
            self.timer.start(100)
            self.rec_btn.setText("● ENREGISTREMENT...")
            self.rec_btn.setEnabled(False)
            self.stop_btn.setEnabled(True)
            self.info_label.setText("Enregistrement en cours... Joue sur ton PSR-540")
        else:
            self.stop_rec()

    def stop_rec(self):
        if self.recorder.is_recording:
            self.recorder.stop()
            self.timer.stop()
            self.rec_btn.setText("● REC")
            self.rec_btn.setEnabled(True)
            self.stop_btn.setEnabled(False)
            self.info_label.setText(f"Enregistrement terminé : {len(self.recorder.messages)} évènements MIDI. Clique sur ENREGISTRER pour sauvegarder.")

    def update_timer(self):
        elapsed = time.time() - self.rec_start_display
        mins = int(elapsed // 60)
        secs = elapsed % 60
        self.time_label.setText(f"{mins:02d}:{secs:04.1f}")

    def save_file(self):
        if not self.recorder.messages:
            QMessageBox.warning(self, "Rien à sauvegarder", "Enregistre d'abord quelque chose avec REC.")
            return
        path, _ = QFileDialog.getSaveFileName(self, "Exporter en .mid", "enregistrement.mid", "Fichiers MIDI (*.mid)")
        if path:
            if not path.endswith(".mid"):
                path += ".mid"
            self.recorder.save_mid(path)
            QMessageBox.information(self, "Sauvegardé", f"Fichier sauvegardé :\n{path}")