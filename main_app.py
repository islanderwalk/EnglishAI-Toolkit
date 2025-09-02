# main_app.py
import sys
import os

from PyQt6.QtCore import Qt, QCoreApplication
QCoreApplication.setAttribute(Qt.ApplicationAttribute.AA_ShareOpenGLContexts)

from PyQt6 import QtWebEngineWidgets  # ✅ 這行務必先出現

from PyQt6.QtWidgets import QApplication, QMainWindow, QTabWidget, QDialog
from login_dialog import LoginDialog

# === 登入先執行 ===
app = QApplication(sys.argv)
login = LoginDialog()
if login.exec() != QDialog.DialogCode.Accepted:
    sys.exit()

# 登入成功才載入主視窗
from YouTubeTranslatorOffline import YouTubeTranslatorOffline
from import_sys_1000 import PicSplitterApp
from MyNewTool import LearningTracker   #  這是你新增的學習紀錄頁面
from flashcard_viewer import FlashcardViewer
from interactive_flashcard_viewer import InteractiveFlashcardViewer


class TabContainer(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("English Learning Tool")
        self.setGeometry(100, 100, 1280, 720)

        self.tabs = QTabWidget()
        self.setCentralWidget(self.tabs)
        
        self.status = self.statusBar()

        self.youtube_app = YouTubeTranslatorOffline()
        self.tabs.addTab(self.youtube_app, "🎬 YouTube 翻譯")

        self.pic_app = PicSplitterApp()
        self.tabs.addTab(self.pic_app, "🖼️ 圖片辨識")
        
        self.flashcard_viewer = FlashcardViewer()
        self.tabs.addTab(self.flashcard_viewer, "📇 Flashcards")
        
        self.flashcard_session = InteractiveFlashcardViewer()
        self.tabs.addTab(self.flashcard_session, "🧠 Flashcard 複習")
        self.tabs.currentChanged.connect(self.on_tab_changed)
     
        self.learning_tracker = LearningTracker(self.status)
        self.tabs.addTab(self.learning_tracker, "📅 學習紀錄")
        
        
        # ✅ 最後加這兩行來啟動 tab 切換監聽 + 初次載入提示
        self.tabs.currentChanged.connect(self.on_tab_changed)
       
        
    def on_tab_changed(self):  # ✅ 補上這個方法
        if not self.learning_tracker.is_today_checked():
            self.status.showMessage("⚠️ 今天尚未打卡", 5000)
        else:
            self.status.clearMessage()
            
    def on_tab_changed(self, index):
        widget = self.tabs.widget(index)
        if isinstance(widget, InteractiveFlashcardViewer):
            widget.load_flashcards()




# 啟動主程式
window = TabContainer()
window.show()
sys.exit(app.exec())
