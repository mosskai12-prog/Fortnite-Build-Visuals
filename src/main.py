from __future__ import annotations

import json
import os
import sys
import uuid
from copy import deepcopy
from datetime import datetime
from pathlib import Path

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import (
    QApplication, QDialog, QDialogButtonBox, QFileDialog, QFormLayout,
    QHBoxLayout, QLabel, QListWidget, QListWidgetItem, QMainWindow,
    QMessageBox, QPushButton, QPlainTextEdit, QSplitter, QVBoxLayout, QWidget
)

APP_DIR = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "FortniteBuildVisuals"
DATA_FILE = APP_DIR / "workspace.json"
BACKUP_DIR = APP_DIR / "backups"


def starter_data():
    return {
        "schema_version": 1,
        "profiles": [{
            "id": str(uuid.uuid4()),
            "name": "Default research profile",
            "description": "A safe placeholder. No Fortnite settings are changed.",
            "notes": "A builds-only visual method has not been verified yet."
        }],
        "selected": None
    }


def validate_workspace(value):
    if not isinstance(value, dict) or not isinstance(value.get("profiles"), list):
        raise ValueError("This file is not a Fortnite Build Visuals workspace backup.")
    if len(value["profiles"]) > 200:
        raise ValueError("The backup contains too many profiles (maximum 200).")
    cleaned = []
    for item in value["profiles"]:
        if not isinstance(item, dict):
            raise ValueError("A profile entry is invalid.")
        name = item.get("name")
        description = item.get("description", "")
        notes = item.get("notes", "")
        if not isinstance(name, str) or not name.strip():
            raise ValueError("Every profile must have a name.")
        if not all(isinstance(x, str) for x in (description, notes)):
            raise ValueError("Profile descriptions and notes must be text.")
        cleaned.append({
            "id": str(uuid.uuid4()),
            "name": name.strip()[:100],
            "description": description[:500],
            "notes": notes[:20000],
        })
    if not cleaned:
        raise ValueError("The backup has no profiles.")
    return {"schema_version": 1, "profiles": cleaned, "selected": None}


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
        self.resize(1020, 680)
        self.setMinimumSize(820, 560)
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
            "Builds-only method not verified. This app does not currently change Fortnite graphics. "
            "It can safely manage and restore your local profiles."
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
        self.import_btn = QPushButton("Import / restore backup")
        edit_row.addWidget(self.edit_btn)
        edit_row.addWidget(self.export_btn)
        edit_row.addWidget(self.import_btn)
        right_layout.addLayout(edit_row)
        splitter.addWidget(right)
        splitter.setSizes([300, 680])

        footer = QHBoxLayout()
        self.undo_btn = QPushButton("Undo")
        self.redo_btn = QPushButton("Redo")
        footer.addWidget(self.undo_btn)
        footer.addWidget(self.redo_btn)
        footer.addStretch()
        save_label = QLabel(f"Auto-saved locally • Backups: {BACKUP_DIR}")
        save_label.setObjectName("muted")
        footer.addWidget(save_label)
        outer.addLayout(footer)

        self.add_btn.clicked.connect(self.add_profile)
        self.duplicate_btn.clicked.connect(self.duplicate_profile)
        self.delete_btn.clicked.connect(self.delete_profile)
        self.edit_btn.clicked.connect(self.edit_profile)
        self.export_btn.clicked.connect(self.export_backup)
        self.import_btn.clicked.connect(self.import_backup)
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
                return validate_workspace(loaded)
            except (OSError, json.JSONDecodeError, ValueError):
                QMessageBox.warning(
                    self, "Workspace could not be loaded",
                    "The saved workspace is invalid. A fresh workspace will be created. "
                    "Your old file has not been deleted."
                )
        return starter_data()

    def save_data(self):
        APP_DIR.mkdir(parents=True, exist_ok=True)
        temp = DATA_FILE.with_suffix(".tmp")
        temp.write_text(json.dumps(self.data, indent=2), encoding="utf-8")
        temp.replace(DATA_FILE)

    def create_safety_backup(self):
        if not DATA_FILE.exists():
            return None
        BACKUP_DIR.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        destination = BACKUP_DIR / f"before-restore-{stamp}.json"
        counter = 1
        while destination.exists():
            destination = BACKUP_DIR / f"before-restore-{stamp}-{counter}.json"
            counter += 1
        destination.write_text(DATA_FILE.read_text(encoding="utf-8"), encoding="utf-8")
        return destination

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
        path, _ = QFileDialog.getSaveFileName(
            self, "Export workspace backup", "fortnite-build-visuals-backup.json",
            "JSON files (*.json)"
        )
        if path:
            try:
                Path(path).write_text(json.dumps(self.data, indent=2), encoding="utf-8")
                QMessageBox.information(self, "Backup exported", f"Backup saved to:\n{path}")
            except OSError as exc:
                QMessageBox.critical(self, "Export failed", str(exc))

    def import_backup(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Select a workspace backup", str(Path.home()), "JSON files (*.json)"
        )
        if not path:
            return
        try:
            if Path(path).stat().st_size > 2_000_000:
                raise ValueError("The selected file is too large.")
            imported = validate_workspace(json.loads(Path(path).read_text(encoding="utf-8")))
        except (OSError, json.JSONDecodeError, UnicodeDecodeError, ValueError) as exc:
            QMessageBox.critical(self, "Backup not imported", f"This backup could not be used:\n{exc}")
            return

        answer = QMessageBox.question(
            self, "Restore backup?",
            "This replaces the profiles currently in the app. "
            "A safety copy of your current workspace will be created first. Continue?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel,
            QMessageBox.StandardButton.Cancel
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        try:
            safety_copy = self.create_safety_backup()
            self.checkpoint()
            self.data = imported
            self.save_data()
            self.refresh_list()
            if safety_copy:
                QMessageBox.information(
                    self, "Backup restored",
                    f"Your profiles have been restored.\n\nPrevious workspace safety copy:\n{safety_copy}"
                )
            else:
                QMessageBox.information(self, "Backup restored", "Your profiles have been restored.")
        except OSError as exc:
            QMessageBox.critical(self, "Restore failed", f"Could not save the restored workspace:\n{exc}")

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
