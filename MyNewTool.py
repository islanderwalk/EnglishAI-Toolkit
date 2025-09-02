import sqlite3
import os
base_dir = os.path.dirname(os.path.abspath(__file__))
db_path = os.path.join(base_dir, "learning.db")
from datetime import datetime
from PyQt6.QtWidgets import (
    QWidget, QLabel, QPushButton, QVBoxLayout,
    QCalendarWidget, QCheckBox, QProgressBar, QMessageBox
)
from PyQt6.QtGui import QTextCharFormat, QFont, QColor
from PyQt6.QtCore import QDate


class LearningTracker(QWidget):
    def __init__(self, status_bar):
        super().__init__()
        self.status_bar = status_bar
        self.today = datetime.now().strftime("%Y-%m-%d")

        self.checked_dates = []
        self.task_status = {}
        self.day_count = 0
        self.is_checked_today = False

        self.day_label = QLabel()
        self.status_label = QLabel()
        self.progress_bar = QProgressBar()
        self.checkin_btn = QPushButton("✅ 今天打卡")
        self.clear_btn = QPushButton("🗑️ 清除所有紀錄")
        self.calendar = QCalendarWidget()
        self.checkboxes = []

        self.daily_tasks = [
            "學 5 個單字",
            "看 1 支影片",
            "寫筆記 50 字"
        ]

        layout = QVBoxLayout()
        layout.addWidget(self.day_label)
        layout.addWidget(self.status_label)
        layout.addWidget(self.progress_bar)
        for task in self.daily_tasks:
            cb = QCheckBox(task)
            cb.stateChanged.connect(self.update_task_status)
            self.checkboxes.append(cb)
            layout.addWidget(cb)
        layout.addWidget(self.checkin_btn)
        layout.addWidget(self.clear_btn)
        layout.addWidget(self.calendar)
        self.setLayout(layout)

        self.checkin_btn.clicked.connect(self.check_in_today)
        self.clear_btn.clicked.connect(self.clear_data)
        self.calendar.clicked.connect(self.on_date_clicked)

        self.load_data()

    def get_db_conn(self):
        base_dir = os.path.dirname(os.path.abspath(__file__))
        db_path = os.path.join(base_dir, "learning.db")
        print("📁 目前資料庫位置：", db_path)
        return sqlite3.connect(db_path)

    def load_data(self):
        conn = self.get_db_conn()
        cursor = conn.cursor()

        cursor.execute("CREATE TABLE IF NOT EXISTS checkins (id INTEGER PRIMARY KEY AUTOINCREMENT, date TEXT UNIQUE, streak INTEGER)")
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT,
                task_name TEXT,
                completed INTEGER,
                UNIQUE(date, task_name)
            )
        """)

        cursor.execute("SELECT date FROM checkins")
        self.checked_dates = [row[0] for row in cursor.fetchall()]
        self.is_checked_today = self.today in self.checked_dates
        self.day_count = len(self.checked_dates)

        cursor.execute("SELECT task_name, completed FROM tasks WHERE date = ?", (self.today,))
        rows = cursor.fetchall()
        if rows:
            self.task_status = {task: bool(done) for task, done in rows}
        else:
            self.task_status = {task: False for task in self.daily_tasks}

        print("📅 今日日期：", self.today)
        print("📋 今日任務狀態：", self.task_status)
        print("✅ 已打卡日期：", self.checked_dates)
        print("🟢 今天是否已打卡：", self.is_checked_today)

        print("\n🧾 [DEBUG] 現在資料庫內容如下：")
        cursor.execute("SELECT * FROM checkins")
        for row in cursor.fetchall():
            print(f"  👉 checkin: id={row[0]} | date={row[1]}")
        cursor.execute("SELECT * FROM tasks WHERE date = ?", (self.today,))
        for row in cursor.fetchall():
            print(f"  👉 task: id={row[0]} | task={row[2]} | done={row[3]}")

        conn.close()
        self.update_ui()
        self.mark_calendar_days()

    def update_ui(self):
        self.day_label.setText(f"📅 目前累積打卡第 {self.day_count} 天")
        self.status_label.setText("✅ 今天已打卡" if self.is_checked_today else "❌ 今天尚未打卡")
        self.checkin_btn.setEnabled(not self.is_checked_today and self.all_tasks_completed())

        for cb in self.checkboxes:
            cb.blockSignals(True)
            cb.setChecked(self.task_status.get(cb.text(), False))
            cb.setEnabled(not self.is_checked_today)
            cb.blockSignals(False)

        completed = sum(self.task_status.values())
        total = len(self.task_status)
        self.progress_bar.setValue(int((completed / total) * 100))

    def update_task_status(self):
        for cb in self.checkboxes:
            self.task_status[cb.text()] = cb.isChecked()

        conn = self.get_db_conn()
        cursor = conn.cursor()

        for task, done in self.task_status.items():
            cursor.execute("""
                INSERT INTO tasks (date, task_name, completed)
                VALUES (?, ?, ?)
                ON CONFLICT(date, task_name) DO UPDATE SET completed=excluded.completed
            """, (self.today, task, int(done)))

        conn.commit()
        conn.close()

        self.update_ui()
        self.status_bar.showMessage("📌 任務進度已更新", 2000)

    def all_tasks_completed(self):
        return all(self.task_status.values())

    def check_in_today(self):
        if not self.all_tasks_completed():
            self.status_bar.showMessage("⚠️ 尚未完成所有任務，無法打卡", 3000)
            return

        conn = self.get_db_conn()
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM checkins WHERE date = ?", (self.today,))
        exists = cursor.fetchone()[0] > 0
        if not exists:
            cursor.execute("INSERT INTO checkins (date, streak) VALUES (?, ?)", (self.today, 1))
            print("✅ 成功寫入 checkins")
        else:
            print("ℹ️ 今天已存在，不重複寫入")

        conn.commit()
        conn.close()

        self.is_checked_today = True
        self.checked_dates.append(self.today)
        self.day_count = len(self.checked_dates)

        self.update_ui()
        self.mark_calendar_days()
        self.status_bar.showMessage(f"🎉 打卡成功！Day {self.day_count}", 3000)

    def clear_data(self):
        reply = QMessageBox.question(self, "確認清除", "是否確認要清除所有學習紀錄？此動作無法復原。",
                                     QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if reply == QMessageBox.StandardButton.Yes:
            conn = self.get_db_conn()
            cursor = conn.cursor()
            cursor.execute("DELETE FROM checkins")
            cursor.execute("DELETE FROM tasks")
            conn.commit()
            conn.close()
            self.status_bar.showMessage("🗑️ 所有資料已清除", 3000)
            self.load_data()

    def mark_calendar_days(self):
        self.calendar.setDateTextFormat(QDate(), QTextCharFormat())
        fmt = QTextCharFormat()
        fmt.setForeground(QColor("green"))
        fmt.setFontWeight(QFont.Weight.Bold)
        for day in self.checked_dates:
            qdate = QDate.fromString(day, "yyyy-MM-dd")
            self.calendar.setDateTextFormat(qdate, fmt)

    def on_date_clicked(self, qdate: QDate):
        clicked_day = qdate.toString("yyyy-MM-dd")
        if clicked_day in self.checked_dates:
            self.status_bar.showMessage(f"{clicked_day}：✅ 已打卡", 3000)
        else:
            self.status_bar.showMessage(f"{clicked_day}：❌ 未打卡", 3000)

    def is_today_checked(self):
        return self.today in self.checked_dates
