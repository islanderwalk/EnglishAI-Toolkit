# 📘 English Learning Tool

一個結合 **影片字幕翻譯**、**Flashcard 記憶卡學習**、**圖像辨識** 與 **學習記錄追蹤** 的綜合英語學習工具。

---

## 🖼️ 執行畫面

以下畫面來自專案原始執行截圖，可作為功能真實性的佐證。

<p align="center">
  <img src="0.photo_test/%7B2B247D0F-BE3E-40D9-A4C7-87E733277A0F%7D.png" width="46%" />
  <img src="0.photo_test/%7B2DDF42C6-54E2-42C7-91FC-C0583DBAE9BC%7D.png" width="46%" />
</p>

<p align="center">
  <img src="0.photo_test/%7B9A6A162C-6517-42BB-9700-5C2C09379119%7D.png" width="46%" />
  <img src="0.photo_test/%7BF61D2C48-025B-45D7-BE1C-02AF638E6C65%7D.png" width="46%" />
</p>

這些畫面對應的是本專案的桌面 UI 與核心模組流程，適合在 GitHub 與履歷外部連結中快速證明它不是只有概念說明，而是有實際完成的可操作工具。

---

## 🔍 專案簡介

此專案提供以下功能：
- 📺 YouTube 字幕即時翻譯
- 📇 Flashcard 學習系統
- 🖼️ 圖像文字辨識（OCR）
- 📅 學習進度追蹤
- 🔐 使用者登入與註冊

---

## 🛠️ 系統需求

- **Python** 3.10 或以上版本  
- 已安裝必要套件（見 `requirements.txt`）  
- 支援作業系統：Windows（建議 Windows 10 或以上）  

---

## 📂 專案結構

```plaintext
English_AI_Project/
├── argos_packages/              # Argos Translate 語言模型
├── tesseract/                   # Tesseract OCR 相關檔案
├── flashcard_viewer.py          # Flashcard 管理介面
├── import_sys_1000.py           # 圖像辨識工具（OCR）
├── init_db.py                   # 資料庫初始化腳本
├── interactive_flashcard_viewer.py # 互動式 Flashcard 工具
├── learning.db                  # SQLite 資料庫（不建議上傳）
├── login_dialog.py              # 登入與註冊
├── main_app.py                  # 主程式入口
├── MyNewTool.py                 # 學習進度追蹤系統
├── YouTubeTranslatorOffline.py  # YouTube 字幕翻譯播放器
├── spinner.gif                  # 讀取動畫
├── .env                         # OpenAI API 金鑰（請勿上傳）
├── requirements.txt             # 所需套件
├── README.md                    # 說明文件
└── run.bat                      # 一鍵啟動腳本
```

---

## 🚀 安裝與啟動

### 方式一（推薦：自動安裝）
1. **雙擊執行** `run.bat`（首次使用會自動安裝所有必要套件）  
2. 等待程式啟動 → 開啟主畫面即可使用  

### 方式二（手動安裝）
```bash
# 建立虛擬環境
python -m venv venv
venv\Scripts\activate   # Windows
# source venv/bin/activate  # macOS/Linux

# 安裝依賴
pip install --upgrade pip
pip install -r requirements.txt

# 啟動主程式
python main_app.py
```

---

## 📚 主要功能

- **YouTube 字幕翻譯播放器**  
  即時翻譯英文字幕為繁體中文，並可一鍵儲存重要句子到 Flashcard。  

- **Flashcard 學習系統**  
  新增、瀏覽、編輯與刪除卡片，內建互動複習模式。  

- **圖像辨識工具（OCR）**  
  批次處理圖片文字，並支援調整與標籤管理。  

- **學習記錄追蹤**  
  每日任務打卡、日曆式學習進度檢視。  

- **使用者登入與註冊**  
  多使用者帳號系統，提供安全登入與紀錄保存。  

---

## 🗃️ 資料庫

- 使用 SQLite (`learning.db`)  
- 儲存 **使用者資料、學習紀錄、Flashcards、OCR 結果**  

⚠️ 建議在 `.gitignore` 忽略 `learning.db`，避免推送到 GitHub。

---

## 🔑 OpenAI API 金鑰

請在專案根目錄建立 `.env` 檔案，內容範例：

```bash
OPENAI_API_KEY=你的_API_金鑰
```

> ✅ 請勿將 `.env` 上傳至 GitHub，可提供 `.env.example` 供他人參考。

---

## ⚠️ 注意事項

- `argos_packages/` 需包含 Argos Translate 模型  
- 使用 OCR 功能需先安裝 Tesseract  
- `.env`、`learning.db`、`venv/` 應列入 `.gitignore`  

---

## 💻 使用方式

- 啟動後，依需求選擇功能模組（翻譯播放器 / Flashcard / OCR / 學習追蹤）。  
- Flashcard 與學習紀錄會自動寫入 SQLite 資料庫。  

---

## 📜 License

本專案採用 [MIT License](https://opensource.org/licenses/MIT)。  
你可以自由使用、修改與散佈，但需保留原始授權聲明。  

---

## 📞 聯絡資訊

作者：**HAN WEN LIANG**  
Email: [islanderwalk@gmail.com](mailto:islanderwalk@gmail.com)  

---

✨ 感謝您的使用！祝您學習愉快 🚀
