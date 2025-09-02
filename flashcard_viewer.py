import sqlite3
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QListWidget, QLabel, QPushButton,
    QMessageBox, QHBoxLayout, QInputDialog
)

class FlashcardViewer(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Flashcards 瀏覽器")
        layout = QVBoxLayout()

        self.list_widget = QListWidget()
        self.refresh_btn = QPushButton("🔄 重新載入")
        self.refresh_btn.clicked.connect(self.load_flashcards)

        self.delete_btn = QPushButton("🗑️ 刪除選中卡片")
        self.delete_btn.clicked.connect(self.delete_selected_card)

        self.clear_btn = QPushButton("⚠️ 清除全部卡片")
        self.clear_btn.clicked.connect(self.clear_all_flashcards)

        self.edit_btn = QPushButton("✏️ 編輯翻譯")
        self.edit_btn.clicked.connect(self.edit_selected_card)

        btn_layout = QHBoxLayout()
        btn_layout.addWidget(self.refresh_btn)
        btn_layout.addWidget(self.delete_btn)
        btn_layout.addWidget(self.clear_btn)
        btn_layout.addWidget(self.edit_btn)

        layout.addWidget(QLabel("📇 所有 Flashcards："))
        layout.addWidget(self.list_widget)
        layout.addLayout(btn_layout)

        self.setLayout(layout)
        self.load_flashcards()

    def load_flashcards(self):
        self.list_widget.clear()
        try:
            conn = sqlite3.connect("learning.db")
            cursor = conn.cursor()
            cursor.execute("SELECT id, front_text, back_text, source, created_at FROM flashcards ORDER BY created_at DESC")
            for row in cursor.fetchall():
                card_id, front, back, source, time = row
                item_text = f"📝 {front} ➜ {back} | 來源: {source} | 時間: {time}"
                item = f"{card_id}|||{item_text}"
                self.list_widget.addItem(item)
            conn.close()
        except Exception as e:
            QMessageBox.warning(self, "錯誤", f"載入 flashcards 失敗：{e}")

    def get_selected_card_id(self):
        selected_item = self.list_widget.currentItem()
        if selected_item:
            raw = selected_item.text()
            card_id = raw.split("|||")[0]
            return int(card_id)
        return None

    def delete_selected_card(self):
        card_id = self.get_selected_card_id()
        if card_id is None:
            QMessageBox.information(self, "提示", "請先選擇一筆卡片。")
            return
        confirm = QMessageBox.question(self, "確認刪除", "確定要刪除此卡片？", QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if confirm == QMessageBox.StandardButton.Yes:
            try:
                conn = sqlite3.connect("learning.db")
                cursor = conn.cursor()
                cursor.execute("DELETE FROM flashcards WHERE id = ?", (card_id,))
                conn.commit()
                conn.close()
                self.load_flashcards()
            except Exception as e:
                QMessageBox.warning(self, "錯誤", f"刪除失敗：{e}")

    def clear_all_flashcards(self):
        confirm = QMessageBox.question(self, "⚠️ 清除全部", "你確定要刪除所有 Flashcards 嗎？此動作無法復原。", QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if confirm == QMessageBox.StandardButton.Yes:
            try:
                conn = sqlite3.connect("learning.db")
                cursor = conn.cursor()
                cursor.execute("DELETE FROM flashcards")
                conn.commit()
                conn.close()
                self.load_flashcards()
            except Exception as e:
                QMessageBox.warning(self, "錯誤", f"清除全部失敗：{e}")

    def edit_selected_card(self):
        card_id = self.get_selected_card_id()
        if card_id is None:
            QMessageBox.information(self, "提示", "請先選擇一筆卡片。")
            return
        new_text, ok = QInputDialog.getText(self, "編輯翻譯", "輸入新的翻譯：")
        if ok and new_text.strip():
            try:
                conn = sqlite3.connect("learning.db")
                cursor = conn.cursor()
                cursor.execute("UPDATE flashcards SET back_text = ? WHERE id = ?", (new_text.strip(), card_id))
                conn.commit()
                conn.close()
                self.load_flashcards()
            except Exception as e:
                QMessageBox.warning(self, "錯誤", f"更新翻譯失敗：{e}")
