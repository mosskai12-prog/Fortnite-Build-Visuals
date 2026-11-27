from __future__ import annotations

import json
import os
import sys
import uuid
from copy import deepcopy
from pathlib import Path

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QAction, QFont
from PyQt6.QtWidgets import (
    QApplication, QDialog, QDialogButtonBox, QFormLayout, QHBoxLayout,
    QLabel, QLineEdit, QListWidget, QListWidgetItem, QMainWindow, QMessageBox,
    QPushButton, QPlainTextEdit, QSplitter, QVBoxLayout, QWidget
)

APP_DIR = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "FortniteBuildVisuals"
DATA_FILE = APP_DIR / "workspace.json"


def starter_data():
    return {
        "profiles": [{
            "id": str(uuid.uuid4()),
            "name": "Default research profile",
            "description": "A safe placeholder. No Fortnite settings are changed.",
            "notes": "A builds-only visual method has not been verified yet."
        }],
        "selected": None
    }


class ProfileDialog(QDialog):
    def __init__(self, parent=None, profile=None):
        super().__init__(parent)
        self.setWindowTitle("Profile details")
        self.setMinimumWidth(420)
        layout = QFormLayout(self)
        self.name = QLineEdit(profile.get("name", "") if profile else "")
        self.description = QLineEdit(profile.get("description", "") if profile else "")
        self.notes = QPlainTextEdit(profile.get("notes", "") if profile else "")
        self.notes.setMinimumHeight(120)
        layout.addRow("Name", self.name)
        layout.addRow("Description", self.description)
        layout.addRow("Notes", self.notes)
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addRow(buttons)

    def values(self):
        return {
            "name": self.name.text().strip(),
            "description": self.description.text().strip(),
            "notes": self.notes.toPlainText().strip()
        }


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Fortnite Build Visuals")
        self.resize(980, 640)
        self.setMinimumSize(780, 520)
        self.data = self.load_data()
        self.history = []
        self.redo_stack = []

        root = QWidget()
        self.setCentralWidget(root)
        outer = QVBoxLayout(root)
        outer.setContentsMargins(22, 18, 22, 18)
        outer.setSpacing(14)

        header = QHBoxLayout()
        title_col = QVBoxLayout()
        title = QLabel("FORTNITE BUILD VISUALS")
        title.setObjectName("title")
        subtitle = QLabel("Local preset workspace • No game files or processes are modified")
        subtitle.setObjectName("muted")
        title_col.addWidget(title)
        title_col.addWidget(subtitle)
        header.addLayout(title_col)
        header.addStretch()
        self.status = QLabel("LOCAL ONLY")
        self.status.setObjectName("pill")
        header.addWidget(self.status, alignment=Qt.AlignmentFlag.AlignTop)
        outer.addLayout(header)

        warning = QLabel(
            "Research status: no verified builds-only graphics method yet. "
            "This version manages notes and presets only; it does not apply Fortnite tweaks."
        )
        warning.setWordWrap(True)
        warning.setObjectName("warning")
        outer.addWidget(warning)

        splitter = QSplitter()
        outer.addWidget(splitter, 1)

        left = QWidget()
        left_layout = QVBoxLayout(left)
        left_layout.setContentsMargins(0, 0, 8, 0)
        left_layout.addWidget(QLabel("YOUR PROFILES"))
        self.list = QListWidget()
        self.list.currentRowChanged.connect(self.show_profile)
        left_layout.addWidget(self.list, 1)

        actions = QHBoxLayout()
        self.add_btn = QPushButton("＋ New")
        self.duplicate_btn = QPushButton("Duplicate")
        self.delete_btn = QPushButton("Delete")
        actions.addWidget(self.add_btn)
        actions.addWidget(self.duplicate_btn)
        actions.addWidget(self.delete_btn)
        left_layout.addLayout(actions)
        splitter.addWidget(left)

        right = QWidget()
        right_layout = QVBoxLayout(right)
        right_layout.setContentsMargins(8, 0, 0, 0)
        self.profile_title = QLabel("Select a profile")
        self.profile_title.setObjectName("profileTitle")
        self.description = QLabel("")
        self.description.setObjectName("muted")
        self.description.setWordWrap(True)
        right_layout.addWidget(self.profile_title)
        right_layout.addWidget(self.description)
        right_layout.addWidget(QLabel("NOTES"))
        self.notes = QPlainTextEdit()
        self.notes.setReadOnly(True)
        right_layout.addWidget(self.notes, 1)
        edit_row = QHBoxLayout()
        self.edit_btn = QPushButton("Edit profile")
        self.export_btn = QPushButton("Export backup")
        edit_row.addWidget(self.edit_btn)
        edit_row.addWidget(self.export_btn)
        right_layout.addLayout(edit_row)
        splitter.addWidget(right)
        splitter.setSizes([300, 640])

        footer = QHBoxLayout()
        self.undo_btn = QPushButton("Undo")
        self.redo_btn = QPushButton("Redo")
        footer.addWidget(self.undo_btn)
        footer.addWidget(self.redo_btn)
        footer.addStretch()
        save_label = QLabel("Changes save automatically on this PC")
        save_label.setObjectName("muted")
        footer.addWidget(save_label)
        outer.addLayout(footer)

        self.add_btn.clicked.connect(self.add_profile)
        self.duplicate_btn.clicked.connect(self.duplicate_profile)
        self.delete_btn.clicked.connect(self.delete_profile)
        self.edit_btn.clicked.connect(self.edit_profile)
        self.export_btn.clicked.connect(self.export_backup)
        self.undo_btn.clicked.connect(self.undo)
        self.redo_btn.clicked.connect(self.redo)

        self.setStyleSheet("""
            QMainWindow, QWidget { background: #10131a; color: #e8edf7; font-family: Segoe UI; font-size: 10pt; }
            QLabel#title { font-size: 19pt; font-weight: 700; letter-spacing: 1px; }
            QLabel#profileTitle { font-size: 17pt; font-weight: 650; }
            QLabel#muted { color: #8d9ab0; }
            QLabel#pill { background: #183b34; color: #7be0bd; padding: 7px 12px; border-radius: 9px; font-weight: 700; }
            QLabel#warning { background: #332a18; color: #f1cb78; border: 1px solid #67532a; border-radius: 9px; padding: 12px; }
            QListWidget, QPlainTextEdit, QLineEdit { background: #171c26; border: 1px solid #293243; border-radius: 8px; padding: 9px; selection-background-color: #315fbd; }
            QListWidget::item { padding: 11px; border-radius: 6px; }
            QListWidget::item:selected { background: #243d68; }
            QPushButton { background: #222b3a; border: 1px solid #344157; border-radius: 8px; padding: 9px 13px; }
            QPushButton:hover { background: #2c3b52; }
            QPushButton:pressed { background: #172338; }
        """)

        self.refresh_list()
        if self.data["profiles"]:
            self.list.setCurrentRow(0)

    def load_data(self):
        APP_DIR.mkdir(parents=True, exist_ok=True)
        if DATA_FILE.exists():
            try:
                loaded = json.loads(DATA_FILE.read_text(encoding="utf-8"))
                if isinstance(loaded.get("profiles"), list):
                    return loaded
            except (OSError, json.JSONDecodeError):
                pass
        return starter_data()

    def save_data(self):
        APP_DIR.mkdir(parents=True, exist_ok=True)
        temp = DATA_FILE.with_suffix(".tmp")
        temp.write_text(json.dumps(self.data, indent=2), encoding="utf-8")
        temp.replace(DATA_FILE)

    def checkpoint(self):
        self.history.append(deepcopy(self.data))
        if len(self.history) > 50:
            self.history.pop(0)
        self.redo_stack.clear()

    def selected_profile(self):
        row = self.list.currentRow()
        if 0 <= row < len(self.data["profiles"]):
            return self.data["profiles"][row]
        return None

    def refresh_list(self, select_id=None):
        self.list.blockSignals(True)
        self.list.clear()
        selected_row = 0
        for i, p in enumerate(self.data["profiles"]):
            self.list.addItem(QListWidgetItem(p["name"]))
            if p["id"] == select_id:
                selected_row = i
        self.list.blockSignals(False)
        if self.data["profiles"]:
            self.list.setCurrentRow(selected_row)
        else:
            self.show_profile(-1)

    def show_profile(self, row):
        if 0 <= row < len(self.data["profiles"]):
            p = self.data["profiles"][row]
            self.profile_title.setText(p["name"])
            self.description.setText(p.get("description", ""))
            self.notes.setPlainText(p.get("notes", ""))
        else:
            self.profile_title.setText("No profile selected")
            self.description.clear()
            self.notes.clear()

    def add_profile(self):
        dialog = ProfileDialog(self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            values = dialog.values()
            if not values["name"]:
                QMessageBox.warning(self, "Name required", "Please enter a profile name.")
                return
            self.checkpoint()
            p = {"id": str(uuid.uuid4()), **values}
            self.data["profiles"].append(p)
            self.save_data()
            self.refresh_list(p["id"])

    def edit_profile(self):
        p = self.selected_profile()
        if not p:
            return
        dialog = ProfileDialog(self, p)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            values = dialog.values()
            if not values["name"]:
                QMessageBox.warning(self, "Name required", "Please enter a profile name.")
                return
            self.checkpoint()
            p.update(values)
            self.save_data()
            self.refresh_list(p["id"])

    def duplicate_profile(self):
        p = self.selected_profile()
        if not p:
            return
        self.checkpoint()
        clone = deepcopy(p)
        clone["id"] = str(uuid.uuid4())
        clone["name"] = p["name"] + " copy"
        self.data["profiles"].append(clone)
        self.save_data()
        self.refresh_list(clone["id"])

    def delete_profile(self):
        p = self.selected_profile()
        if not p:
            return
        answer = QMessageBox.question(self, "Delete profile", f"Delete '{p['name']}'?")
        if answer != QMessageBox.StandardButton.Yes:
            return
        self.checkpoint()
        self.data["profiles"] = [x for x in self.data["profiles"] if x["id"] != p["id"]]
        self.save_data()
        self.refresh_list()

    def export_backup(self):
        from PyQt6.QtWidgets import QFileDialog
        path, _ = QFileDialog.getSaveFileName(self, "Export workspace backup", "fortnite-build-visuals-backup.json", "JSON files (*.json)")
        if path:
            Path(path).write_text(json.dumps(self.data, indent=2), encoding="utf-8")
            QMessageBox.information(self, "Backup exported", "Your local workspace backup was exported.")

    def undo(self):
        if not self.history:
            return
        self.redo_stack.append(deepcopy(self.data))
        self.data = self.history.pop()
        self.save_data()
        self.refresh_list()

    def redo(self):
        if not self.redo_stack:
            return
        self.history.append(deepcopy(self.data))
        self.data = self.redo_stack.pop()
        self.save_data()
        self.refresh_list()


def main():
    app = QApplication(sys.argv)
    app.setFont(QFont("Segoe UI", 10))
    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
