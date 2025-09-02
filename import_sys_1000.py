import sys
import os
import json
import sqlite3
base_dir = os.path.dirname(os.path.abspath(__file__))
db_path = os.path.join(base_dir, "learning.db")
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QFileDialog, QWidget, QPushButton,
    QVBoxLayout, QHBoxLayout, QSplitter, QLineEdit, QListWidget, QTextEdit,
    QMessageBox, QMenuBar, QDialog, QDockWidget, QFontDialog, QLabel, QSlider,
    QGraphicsView, QGraphicsScene, QGraphicsPixmapItem, QSizePolicy, QProgressBar
)
from PyQt6.QtGui import QPixmap, QKeySequence, QFont
from PyQt6.QtGui import QAction
from PyQt6.QtCore import Qt, QDate
import pytesseract
from PIL import Image, ImageEnhance
import cv2
import numpy as np

pytesseract.pytesseract.tesseract_cmd = r"C:\\Program Files\\Tesseract-OCR\\tesseract.exe"

class ZoomableImageView(QGraphicsView):
    def __init__(self):
        super().__init__()
        self.setScene(QGraphicsScene())
        self.pixmap_item = QGraphicsPixmapItem()
        self.scene().addItem(self.pixmap_item)
        self.setDragMode(QGraphicsView.DragMode.ScrollHandDrag)
        self.setTransformationAnchor(QGraphicsView.ViewportAnchor.AnchorUnderMouse)

    def set_image(self, image_path):
        pixmap = QPixmap(image_path)
        self.pixmap_item.setPixmap(pixmap)
        self.fitInView(self.pixmap_item, Qt.AspectRatioMode.KeepAspectRatio)

    def wheelEvent(self, event):
        zoom_in = 1.25
        zoom_out = 0.8
        factor = zoom_in if event.angleDelta().y() > 0 else zoom_out
        self.scale(factor, factor)

class PicSplitterApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.image_index = self.load_index()
        self.setWindowTitle("PicSplitter - 圖像預覽器")
        self.setGeometry(100, 100, 1100, 600)
        self.image_paths = []
        self.current_image_path = None
        self.init_ui()

    def load_index(self):
        try:
            with open("image_index.json", "r", encoding="utf-8") as f:
                return json.load(f)
        except FileNotFoundError:
            return {}

    def init_ui(self):
        container = QWidget()
        main_layout = QVBoxLayout()
        main_layout.setSpacing(3)  # 控制垂直區塊間距（原本預設 10）
        main_layout.setContentsMargins(5, 5, 5, 5)  # 控制整個 layout 的邊距（上下左右）

        self.slider_label = QLabel("目前比例：50%")
        self.ratio_slider = QSlider(Qt.Orientation.Horizontal)
        self.ratio_slider.setMinimum(10)
        self.ratio_slider.setMaximum(90)
        self.ratio_slider.setValue(25)
        self.ratio_slider.valueChanged.connect(self.on_slider_changed)
        self.ratio_slider.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.ratio_slider.setMaximumHeight(20)
        self.slider_label.setMaximumHeight(20)

        slider_title = QLabel("調整中間圖片區寬度比例：")
        slider_title.setStyleSheet("font-size: 11px;")
        slider_title.setMaximumHeight(14)

        self.slider_label.setStyleSheet("font-size: 11px;")
        self.slider_label.setMaximumHeight(14)
        self.ratio_slider.setMaximumHeight(14)

        slider_layout = QHBoxLayout()
        slider_layout.setSpacing(5)
        slider_layout.addWidget(slider_title)
        slider_layout.addWidget(self.ratio_slider)
        slider_layout.addWidget(self.slider_label)

        main_layout.addLayout(slider_layout)

        menubar = QMenuBar(self)
        self.setMenuBar(menubar)
        file_menu = menubar.addMenu("檔案")
        settings_menu = menubar.addMenu("設定")
        tools_menu = menubar.addMenu("清除資料庫資料")
        clear_db_action = QAction("清除搜尋紀錄", self)
        clear_db_action.triggered.connect(self.clear_search_history)
        tools_menu.addAction(clear_db_action)

        open_action = QAction("開啟圖片 (Ctrl+O)", self)
        open_action.setShortcut(QKeySequence("Ctrl+O"))
        open_action.triggered.connect(self.load_images)
        file_menu.addAction(open_action)

        clear_all_action = QAction("清空所有圖片", self)
        clear_all_action.triggered.connect(self.clear_list)
        file_menu.addAction(clear_all_action)

        font_action = QAction("設定字型", self)
        font_action.triggered.connect(self.choose_font)
        settings_menu.addAction(font_action)

        top_layout = QHBoxLayout()
        self.search_bar = QLineEdit()
        self.search_bar.setPlaceholderText("搜尋圖片...")
        search_btn = QPushButton("搜尋")
        search_btn.clicked.connect(self.search_images)

        self.date_filter = QLineEdit()
        self.date_filter.setPlaceholderText("YYYY-MM-DD")
        date_btn = QPushButton("日期篩選")
        date_btn.clicked.connect(self.filter_by_date)

        delete_selected_btn = QPushButton("刪除選擇")
        delete_selected_btn.clicked.connect(self.delete_selected)

        batch_ocr_btn = QPushButton("批次辨識")
        batch_ocr_btn.clicked.connect(self.batch_recognize_text)

        for widget in [self.search_bar, search_btn, self.date_filter, date_btn, delete_selected_btn, batch_ocr_btn]:
            top_layout.addWidget(widget)

        # ➕ 進度條區塊
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        self.progress_bar.setMinimum(0)
        self.progress_bar.setMaximum(100)
        main_layout.addWidget(self.progress_bar)

        # 左側 widget
        self.left_widget = QWidget()
        self.left_widget.setLayout(QVBoxLayout())

        # 中間 widget
        self.middle_widget = QWidget()
        middle_layout = QVBoxLayout()
        self.list_widget = QListWidget()
        self.list_widget.itemClicked.connect(self.handle_item_clicked)
        self.zoomable_view = ZoomableImageView()
        middle_layout.addWidget(self.list_widget)
        middle_layout.addWidget(self.zoomable_view)
        self.middle_widget.setLayout(middle_layout)

        # 右側 widget
        self.right_widget = QWidget()
        self.right_widget.setLayout(QVBoxLayout())

        # QSplitter
        self.splitter = QSplitter(Qt.Orientation.Horizontal)
        self.splitter.addWidget(self.left_widget)
        self.splitter.addWidget(self.middle_widget)
        self.splitter.addWidget(self.right_widget)
        self.splitter.setSizes([200, 80, 200])

        self.index_display = QTextEdit()
        self.index_display.setReadOnly(True)
        self.index_display.setPlaceholderText("索引內容將顯示在此處...")
        self.dock = QDockWidget("OCR結果紀錄清單", self)
        self.dock.setWidget(self.index_display)
        self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, self.dock)

        main_layout.addLayout(top_layout)
        main_layout.addWidget(self.splitter)
        container.setLayout(main_layout)
        self.setCentralWidget(container)

    def on_slider_changed(self, value):
        self.slider_label.setText(f"目前比例：{value}%")
        self.adjust_splitter_sizes()
        if value > 90:
            print("⚠️ 已超過 90！")

    def adjust_splitter_sizes(self):
        ratio = self.ratio_slider.value() / 100.0
        total = self.width()
        left = int(total * 0.2)
        middle = int(total * ratio)
        right = total - left - middle
        self.splitter.setSizes([left, middle, right])

    def load_images(self):
        # ✅ 先清空之前的圖片與畫面
        self.image_paths.clear()
        self.list_widget.clear()
        self.index_display.clear()

        files, _ = QFileDialog.getOpenFileNames(self, "選取圖片", "", "Images (*.png *.jpg *.jpeg *.bmp)")
        for path in files:
            self.image_paths.append(path)
            self.list_widget.addItem(os.path.basename(path))
        
        if files:
            self.current_image_path = files[0]


    def clear_list(self):
        self.image_paths = []
        self.list_widget.clear()
        self.index_display.clear()
        self.current_image_path = None
        QMessageBox.information(self, "提示", "圖片列表已清空")

    def handle_item_clicked(self, item):
        selected_path = item.text().strip()
        if os.path.exists(selected_path):
            self.current_image_path = selected_path
            self.load_image_to_label(selected_path)

    def load_image_to_label(self, path):
        if not os.path.exists(path):
            return
        self.zoomable_view.set_image(path)

# --- 新增：將辨識結果寫入資料庫 ---
    def batch_recognize_text(self):
        if not self.image_paths:
            QMessageBox.warning(self, "錯誤", "沒有圖片可供辨識！")
            return

        import sqlite3
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS ocr_results (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                image_path TEXT NOT NULL,
                recognized_text TEXT,
                tags TEXT,
                created_at TEXT DEFAULT (datetime('now', 'localtime'))
            )
        """)

        self.progress_bar.setMaximum(len(self.image_paths))
        self.progress_bar.setValue(0)
        self.progress_bar.setVisible(True)

        for idx, path in enumerate(self.image_paths, start=1):
            try:
                text = self.enhanced_ocr(path)
                tags = self.generate_tags(text)

                cursor.execute("""
                    INSERT INTO ocr_results (image_path, recognized_text, tags)
                    VALUES (?, ?, ?)
                """, (path, text, ",".join(tags)))

            except Exception as e:
                print(f"❌ 辨識失敗: {path}, 錯誤: {e}")

            self.progress_bar.setValue(idx)
            self.progress_bar.setFormat(f"處理中：第 {idx} 張 / 共 {len(self.image_paths)} 張")

        conn.commit()
        conn.close()

        self.progress_bar.setVisible(False)
        self.progress_bar.setValue(0)
        self.update_index_display()  # ⬅️ 加這一行，馬上刷新 OCR 結果顯示區
        QMessageBox.information(self, "完成", "批次辨識完成，結果已寫入資料庫！")

    def enhanced_ocr(self, image_path):
        if not os.path.exists(image_path):
            raise FileNotFoundError(f"圖片不存在: {image_path}")
        image = Image.open(image_path).convert("RGB")
        enhancer = ImageEnhance.Color(image).enhance(0)
        enhancer = ImageEnhance.Brightness(enhancer).enhance(2)
        enhancer = ImageEnhance.Contrast(enhancer).enhance(8)
        img = ImageEnhance.Sharpness(enhancer).enhance(20)

        cv_img = cv2.imread(image_path, cv2.IMREAD_GRAYSCALE)
        if cv_img is None:
            raise ValueError(f"無法讀取圖片: {image_path}")
        _, thresholded = cv2.threshold(cv_img, 180, 255, cv2.THRESH_BINARY)
        dilated = cv2.dilate(thresholded, np.ones((1, 1), np.uint8), iterations=1)

        temp_path = "_temp_enhanced.png"
        cv2.imwrite(temp_path, dilated)
        text = pytesseract.image_to_string(Image.open(temp_path), lang='chi_tra+chi_sim+eng')
        os.remove(temp_path)
        return text

# ✅ 顯示 OCR 結果從資料庫讀取 + 補上字型設定功能
    def update_index_display(self):
        self.index_display.clear()
        import sqlite3

        
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()

        visible_names = [self.list_widget.item(i).text() for i in range(self.list_widget.count())]

        print("[DEBUG] 顯示 OCR 結果：")
        print("目前 list_widget 項目：", visible_names)
        
        cursor.execute("SELECT image_path, recognized_text, tags FROM ocr_results ORDER BY created_at DESC")
        for path, text, tags in cursor.fetchall():
            self.index_display.append(
                f"圖片: {os.path.basename(path)}\n文字: {text}\n標籤: {tags}\n"
            )

        conn.close()
        
    def choose_font(self):
        font, ok = QFontDialog.getFont()
        if ok:
            self.list_widget.setFont(font)
            self.index_display.setFont(font)
            QMessageBox.information(self, "完成", "字型已更新")


    def filter_by_date(self):
        keyword = self.date_filter.text().strip()
        self.list_widget.clear()
        for path in self.image_paths:
            try:
                timestamp = os.path.getmtime(path)
                from PyQt6.QtCore import QDate
                file_date = QDate.fromSecsSinceEpoch(int(timestamp)).toString("yyyy-MM-dd")
                if keyword in file_date:
                    self.list_widget.addItem(os.path.basename(path))
            except Exception as e:
                print(f"❌ 日期過濾失敗: {e}")

    
    def choose_font(self):
        font, ok = QFontDialog.getFont()
        if ok:
            self.list_widget.setFont(font)
            self.index_display.setFont(font)
            QMessageBox.information(self, "完成", "字型已更新")

    
    
    
# --- 高階搜尋改寫 ---

# 搜尋圖片：支援多關鍵字模糊查詢，支援 AND（+）與 OR（空格）模式
    def search_images(self):
        print("📁 實際連線資料庫位置：", os.path.abspath("learning.db"))
        
        import sqlite3
        keyword_input = self.search_bar.text().strip().lower()
        if not keyword_input:
            return

        # 判斷是 AND 模式還是 OR 模式（使用 + 表示 AND）
        if '+' in keyword_input:
            terms = [k.strip() for k in keyword_input.split('+') if k.strip()]
            mode = 'AND'
        else:
            terms = [k.strip() for k in keyword_input.split() if k.strip()]
            mode = 'OR'

        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()

        # 建立 WHERE 條件
        conditions = []
        params = []
        for term in terms:
            conditions.append("(LOWER(recognized_text) LIKE ? OR LOWER(tags) LIKE ?)")
            params.extend([f"%{term}%", f"%{term}%"])

        joiner = " AND " if mode == 'AND' else " OR "
        where_clause = joiner.join(conditions)

        query = f"""
            SELECT image_path FROM ocr_results
            WHERE {where_clause}
        """

        cursor.execute(query, params)
        matched_paths = [row[0] for row in cursor.fetchall()]
        conn.close()

        self.list_widget.clear()
        for path in matched_paths:
            if os.path.exists(path):
                self.list_widget.addItem(path)
        
        self.update_index_display()
        
        # ✅ 自動選中第一張圖片並顯示
        if self.list_widget.count() > 0:
            self.list_widget.setCurrentRow(0)
            self.handle_item_clicked(self.list_widget.item(0))
        
                
        print("[DEBUG] 關鍵字：", keyword_input)
        print("[DEBUG] 模式：", mode)
        print("[DEBUG] 查詢條件：", where_clause)
        print("[DEBUG] 查詢參數：", params)



    def generate_tags(self, text):
        return text.split()

    def choose_font(self):
        font, ok = QFontDialog.getFont()
        if ok:
            self.list_widget.setFont(font)
            self.index_display.setFont(font)
            QMessageBox.information(self, "完成", "字型已更新")

    def delete_selected(self):
        selected_items = self.list_widget.selectedItems()
        if not selected_items:
            QMessageBox.information(self, "提示", "請先選擇要刪除的圖片。")
            return
        for item in selected_items:
            row = self.list_widget.row(item)
            filename = item.text()
            for path in self.image_paths:
                if os.path.basename(path) == filename:
                    self.image_paths.remove(path)
                    break
            self.list_widget.takeItem(row)
        QMessageBox.information(self, "完成", "已刪除選中的圖片。")
        
    def clear_search_history(self):
        reply = QMessageBox.question(self, "確認清除", "確定要清除所有 OCR 搜尋紀錄與圖片預覽嗎？", QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if reply != QMessageBox.StandardButton.Yes:
            return

        try:
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            cursor.execute("DELETE FROM ocr_results")
            conn.commit()
            
            # ✅ DEGUG測試用，加在這裡（確認資料庫是否真的清空）
            cursor.execute("SELECT COUNT(*) FROM ocr_results")
            count = cursor.fetchone()[0]
            print(f"刪除後還剩下 {count} 筆資料")
            # ✅ 加在這裡（確認資料庫是否真的清空）        
            conn.close()
            self.image_paths.clear()  # ✅ 加這一行，否則 search 還會查到
            self.index_display.clear()
            self.list_widget.clear()
            self.zoomable_view.setScene(QGraphicsScene())
            self.current_image_path = None

            QMessageBox.information(self, "完成", "OCR 搜尋紀錄已清除")
        except Exception as e:
            QMessageBox.warning(self, "錯誤", f"清除失敗：{e}")

