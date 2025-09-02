import sqlite3
import sys
import os
import argostranslate.package

from dotenv import load_dotenv
import openai
from openai import OpenAI
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLineEdit, QPushButton, QTextEdit, QLabel, QSplitter, QCheckBox,
    QToolTip, QMessageBox, QSizePolicy
)
from PyQt6.QtWebEngineWidgets import QWebEngineView
from PyQt6.QtCore import QUrl, QTimer, Qt, QSize, pyqtSignal
from PyQt6.QtGui import QAction, QMovie

import opencc
import argostranslate.translate

from gpt4all import GPT4All
import spacy
import benepar

# ✅ 載入 .env 並設定金鑰
load_dotenv()
api_key = os.getenv("OPENAI_API_KEY")
client = OpenAI(api_key=api_key)

nlp = spacy.load("en_core_web_md")
try:
    nlp.add_pipe("benepar", config={"model": "benepar_en3"})
except LookupError:
    benepar.download("benepar_en3")
    nlp.add_pipe("benepar", config={"model": "benepar_en3"})

converter = opencc.OpenCC('s2t')

model_path = r"C:\\Users\\islan\\AppData\\Local\\nomic.ai\\GPT4All\\orca-mini-3b.q4_0.gguf"
model = None

def install_argos_models_from_folder():
    package_dir = os.path.join(os.getcwd(), "argos_packages")
    if not os.path.exists(package_dir):
        print("❌ 找不到 argos_packages 資料夾")
        return

    for file in os.listdir(package_dir):
        if file.endswith(".argosmodel"):
            model_path = os.path.join(package_dir, file)
            try:
                argostranslate.package.install_from_path(model_path)
                print(f"✅ 已安裝語言包：{file}")
            except Exception as e:
                print(f"❌ 語言包安裝失敗：{e}")


class ZoomableTextEdit(QTextEdit):
    addFlashcardRequested = pyqtSignal(str)

    def __init__(self, readonly=False, parent=None):
        super().__init__(parent)
        self.setReadOnly(readonly)
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.customContextMenuRequested.connect(self.open_context_menu)

    def open_context_menu(self, pos):  # <--- 把這行往右縮排，放到 class 裡
        cursor = self.textCursor()
        selected_text = cursor.selectedText().strip()
        menu = self.createStandardContextMenu()

        if selected_text:
            menu.addSeparator()
            add_action = QAction("➕ 加入 Flashcard", self)
            add_action.triggered.connect(lambda: self.addFlashcardRequested.emit(selected_text))
            menu.addAction(add_action)

        menu.exec(self.mapToGlobal(pos))



class YouTubeTranslatorOffline(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("YouTube 字幕翻譯播放器（AI造句＋文法分析）")
        self.setGeometry(100, 100, 1200, 700)
        
        #安裝 argos_models
        install_argos_models_from_folder()
        installed_languages = argostranslate.translate.get_installed_languages()
        from_lang = next((l for l in installed_languages if l.code == "en"), None)
        to_lang = next((l for l in installed_languages if l.code == "zh"), None)
        self.translation_pipeline = from_lang.get_translation(to_lang)

        self.polling_interval_ms = 2000
        self.total_tokens = 0
        self.total_cost = 0.0

        self.init_ui()
        self.start_polling_captions()

    def init_ui(self):
        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        self.url_input = QLineEdit()
        self.load_btn = QPushButton("載入影片")
        self.load_btn.clicked.connect(self.load_video)
        top_bar = QHBoxLayout()
        top_bar.addWidget(QLabel("YouTube："))
        top_bar.addWidget(self.url_input)
        top_bar.addWidget(self.load_btn)

        self.english_checkbox = QCheckBox("顯示英文字幕")
        self.english_checkbox.setChecked(True)
        self.chinese_checkbox = QCheckBox("顯示中文字幕")
        self.chinese_checkbox.setChecked(True)
        self.use_openai_checkbox = QCheckBox("使用 OpenAI 翻譯")
        self.use_openai_checkbox.setChecked(False)
        self.use_openai_checkbox.clicked.connect(self.confirm_openai_usage)

        self.fee_label = QLabel("目前預估花費：$0.0000")
        self.fee_label.setVisible(False)

        subtitle_control_bar = QHBoxLayout()
        subtitle_control_bar.addWidget(self.english_checkbox)
        subtitle_control_bar.addWidget(self.chinese_checkbox)
        subtitle_control_bar.addWidget(self.use_openai_checkbox)
        subtitle_control_bar.addStretch()
        subtitle_control_bar.addWidget(self.fee_label)

        self.spinner_label = QLabel()
        self.spinner_movie = QMovie("spinner.gif")

        if not self.spinner_movie.isValid():
            self.spinner_label.setText("🔄 正在翻譯中...")
            self.spinner_label.setStyleSheet("color: white; font-size: 14px; padding: 8px")
        else:
            self.spinner_movie.setScaledSize(QSize(64, 64))
            self.spinner_label.setMovie(self.spinner_movie)

        self.spinner_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.spinner_label.hide()

        self.webview = QWebEngineView()
        self.webview.load(QUrl("https://www.youtube.com/embed/dQw4w9WgXcQ?cc_load_policy=1"))
        self.subtitle_display = ZoomableTextEdit(readonly=True)
        self.subtitle_display.addFlashcardRequested.connect(self.add_to_flashcard)  # 加這行
        self.notes_panel = ZoomableTextEdit(readonly=False)


        inner_splitter = QSplitter(Qt.Orientation.Horizontal)
        inner_splitter.addWidget(self.webview)
        inner_splitter.addWidget(self.subtitle_display)
        inner_splitter.addWidget(self.notes_panel)
        inner_splitter.setSizes([800, 250, 150])

        layout = QVBoxLayout()
        layout.addLayout(top_bar)
        layout.addLayout(subtitle_control_bar)
        layout.addWidget(self.spinner_label)
        layout.addWidget(inner_splitter)
        central_widget.setLayout(layout)

    def confirm_openai_usage(self):
        if self.use_openai_checkbox.isChecked():
            reply = QMessageBox.question(
                self, "⚠️ 開啟 OpenAI 翻譯",
                "您即將啟用 OpenAI API，翻譯字幕將開始計費。確定啟用嗎？",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
            if reply == QMessageBox.StandardButton.Yes:
                self.fee_label.setVisible(True)
            else:
                self.use_openai_checkbox.setChecked(False)
        else:
            self.fee_label.setVisible(False)
            
    
    def add_to_flashcard(self, text):
        try:
            # 離線英文 ➜ 中文（簡體）
            zh_simplified = self.translation_pipeline.translate(text)
            # 簡體 ➜ 繁體
            zh_traditional = converter.convert(zh_simplified)

            # 寫入 flashcard
            conn = sqlite3.connect("learning.db")
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO flashcards (front_text, back_text, source, created_at)
                VALUES (?, ?, ?, datetime('now', 'localtime'))
            """, (text.strip(), zh_traditional, "YouTube"))
            conn.commit()

            cursor.execute("SELECT COUNT(*) FROM flashcards WHERE front_text = ?", (text.strip(),))
            count = cursor.fetchone()[0]
            conn.close()

            if count > 0:
                print(f"✅ Flashcard 寫入成功：{text} ➜ {zh_traditional}")
                QMessageBox.information(self, "成功", f"已加入 Flashcard！\n\n{text}\n翻譯：{zh_traditional}")
            else:
                QMessageBox.warning(self, "失敗", "加入失敗，請檢查資料庫。")

        except Exception as e:
            QMessageBox.warning(self, "錯誤", f"寫入資料庫時出錯：{e}")
            print(f"❌ 錯誤寫入 Flashcard：{e}")


    
    

    def load_video(self):
        url = self.url_input.text().strip()
        if "youtube.com/watch" in url:
            video_id = url.split("v=")[-1].split("&")[0]
            embed_url = f"https://www.youtube.com/embed/{video_id}?cc_load_policy=1"
            self.webview.load(QUrl(embed_url))
        elif "youtube.com/embed/" in url:
            self.webview.load(QUrl(url))
        else:
            self.subtitle_display.setPlainText("⚠️ 請輸入正確的 YouTube 網址")

    def start_polling_captions(self):
        self.timer = QTimer()
        self.timer.timeout.connect(self.get_captions_text)
        self.timer.start(self.polling_interval_ms)

    def get_captions_text(self):
        js_code = '''
        (function() {
            let captions = document.querySelector('.caption-window .captions-text');
            return captions ? captions.innerText : "";
        })();
        '''
        self.webview.page().runJavaScript(js_code, self.process_captions_text)

    def process_captions_text(self, text):
        if not text or (hasattr(self, 'last_caption') and self.last_caption == text):
            return
        self.last_caption = text

        show_en = self.english_checkbox.isChecked()
        show_zh = self.chinese_checkbox.isChecked()

        if self.use_openai_checkbox.isChecked():
            self.spinner_label.show()
            self.spinner_movie.start()
            QTimer.singleShot(100, lambda: self.do_openai_translation(text, show_en, show_zh))
        else:
            zh = self.translation_pipeline.translate(text)
            zh_trad = converter.convert(zh)
            self.append_translated(text, zh_trad, show_en, show_zh)

    def do_openai_translation(self, text, show_en, show_zh):
        zh_trad = self.translate_with_openai(text)
        self.append_translated(text, zh_trad, show_en, show_zh)
        self.spinner_movie.stop()
        self.spinner_label.hide()

    def append_translated(self, text, zh_trad, show_en, show_zh):
        parts = []
        if show_en:
            parts.append(f"【英文】\n{text}")
        if show_zh:
            parts.append(f"【中文】\n{zh_trad}")
        result = "\n\n".join(parts) + "\n" + "-" * 40
        self.subtitle_display.append(result)

    def translate_with_openai(self, text):
        try:
            response = client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[
                    {"role": "system", "content": "你是一個翻譯助手，只需回傳中文翻譯，不要任何解釋。"},
                    {"role": "user", "content": f"請翻譯：{text}"}
                ],
                temperature=0.3,
                max_tokens=100
            )
            prompt_tokens = response.usage.prompt_tokens
            completion_tokens = response.usage.completion_tokens
            total = prompt_tokens + completion_tokens
            self.total_tokens += total
            self.total_cost += total / 1000 * 0.0005
            self.fee_label.setText(f"目前預估花費：${self.total_cost:.4f}")
            return response.choices[0].message.content.strip()
        except Exception as e:
            return f"❌ OpenAI 翻譯錯誤：{e}"

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = YouTubeTranslatorOffline()
    window.show()
    sys.exit(app.exec())
