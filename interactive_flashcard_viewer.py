import sqlite3
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QLabel, QPushButton, QMessageBox, QHBoxLayout
)
from PyQt6.QtCore import Qt

class InteractiveFlashcardViewer(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Flashcard 練習模式")
        self.all_cards = []
        self.queue = []
        self.current_card = None
        self.showing_front = True

        self.layout = QVBoxLayout()

        self.card_label = QLabel("尚未載入卡片")
        self.card_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.card_label.setStyleSheet("font-size: 24px; padding: 20px")

        self.reload_btn = QPushButton("🔄 重新載入卡片")
        self.reload_btn.clicked.connect(self.load_flashcards)

        self.flip_btn = QPushButton("👁️ 顯示翻譯")
        self.flip_btn.clicked.connect(self.flip_card)

        self.known_btn = QPushButton("✅ 我記得了")
        self.known_btn.clicked.connect(self.mark_known)

        self.next_btn = QPushButton("▶ 下一張")
        self.next_btn.clicked.connect(self.next_card)

        self.progress_label = QLabel("進度：0 / 0")
        self.progress_label.setAlignment(Qt.AlignmentFlag.AlignRight)

        btn_layout = QHBoxLayout()
        btn_layout.addWidget(self.reload_btn)  # ✅ 加這行
        btn_layout.addWidget(self.flip_btn)
        btn_layout.addWidget(self.known_btn)
        btn_layout.addWidget(self.next_btn)

        self.layout.addWidget(self.card_label)
        self.layout.addLayout(btn_layout)
        self.layout.addWidget(self.progress_label)

        self.setLayout(self.layout)
        self.load_flashcards()

    def load_flashcards(self):
        self.card_label.setText("載入中...")
        self.current_card = None
        self.queue = []

        try:
            conn = sqlite3.connect("learning.db")
            cursor = conn.cursor()

            # ✅ 保險機制：自動將誤標為 known 的卡片重設為 NULL
            cursor.execute("UPDATE flashcards SET status = NULL WHERE status = 'known'")

            # 正常查詢未學會卡片
            cursor.execute("""
                SELECT id, front_text, back_text 
                FROM flashcards 
                WHERE IFNULL(status, '') != 'known'
            """)
            rows = cursor.fetchall()
            conn.close()

            self.all_cards = [{"id": r[0], "front": r[1], "back": r[2], "priority": 0} for r in rows]
            self.queue = self.all_cards.copy()
            self.update_card()  # ✅ 確保畫面刷新
        except Exception as e:
            QMessageBox.warning(self, "錯誤", f"載入 Flashcards 失敗：{e}")


    def update_card(self):
        active_cards = [c for c in self.queue if c["priority"] >= 0]
        if not active_cards:
            self.card_label.setText("🎉 所有卡片都學會了！")
            self.flip_btn.setEnabled(False)
            self.known_btn.setEnabled(False)
            self.next_btn.setEnabled(False)
            return

        self.current_card = sorted(active_cards, key=lambda x: x["priority"])[0]
        self.card_label.setText(self.current_card["front"])
        self.showing_front = True
        self.update_progress()
        
        # ✅ 補這段來啟用按鈕
        self.flip_btn.setEnabled(True)
        self.known_btn.setEnabled(True)
        self.next_btn.setEnabled(True)

    def update_progress(self):
        known = len([c for c in self.queue if c["priority"] == -1])
        total = len(self.queue)
        self.progress_label.setText(f"進度：{total - known} / {total}  |  已記得：{known} 張")

    def flip_card(self):
        if not self.current_card:
            return
        if self.showing_front:
            self.card_label.setText(self.current_card["back"])
            self.current_card["priority"] += 2
        else:
            self.card_label.setText(self.current_card["front"])
        self.showing_front = not self.showing_front
        self.update_progress()

    def mark_known(self):
        if not self.current_card:
            return
        self.current_card["priority"] = -1
        try:
            conn = sqlite3.connect("learning.db")
            cursor = conn.cursor()
            cursor.execute("UPDATE flashcards SET status = 'known' WHERE id = ?", (self.current_card["id"],))
            conn.commit()
            conn.close()
        except Exception as e:
            QMessageBox.warning(self, "錯誤", f"更新狀態失敗：{e}")
        self.update_card()

    def next_card(self):
        if not self.current_card:
            return
        self.current_card["priority"] += 1
        self.update_card()
