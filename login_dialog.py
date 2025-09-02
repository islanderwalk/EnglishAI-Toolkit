from PyQt6.QtWidgets import (
    QDialog, QLabel, QLineEdit, QPushButton, QVBoxLayout, QComboBox,
    QMessageBox
)
import sqlite3
import os
import smtplib
from email.mime.text import MIMEText

class LoginDialog(QDialog):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("🔐 登入系統")
        self.setFixedSize(300, 230)

        self.ensure_user_table()
        self.ensure_history_table()

        layout = QVBoxLayout()

        self.user_label = QLabel("帳號：")
        self.user_input = QComboBox()
        self.user_input.setEditable(True)
        self.load_login_history()

        self.pass_label = QLabel("密碼：")
        self.pass_input = QLineEdit()
        self.pass_input.setEchoMode(QLineEdit.EchoMode.Password)

        self.login_btn = QPushButton("登入")
        self.login_btn.clicked.connect(self.check_credentials)

        self.register_btn = QPushButton("註冊新帳號")
        self.register_btn.clicked.connect(self.open_register)

        self.clear_btn = QPushButton("🗑 清除帳號記錄")
        self.clear_btn.clicked.connect(self.clear_login_history)

        layout.addWidget(self.user_label)
        layout.addWidget(self.user_input)
        layout.addWidget(self.pass_label)
        layout.addWidget(self.pass_input)
        layout.addWidget(self.login_btn)
        layout.addWidget(self.register_btn)
        layout.addWidget(self.clear_btn)

        self.setLayout(layout)

    def ensure_user_table(self):
        db_path = os.path.join(os.path.dirname(__file__), "learning.db")
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL,
                email TEXT,
                birthday TEXT,
                purpose TEXT,
                custom_purpose TEXT
            )
        """)
        cursor.execute("""
            INSERT OR IGNORE INTO users (username, password, email, birthday, purpose, custom_purpose)
            VALUES ('admin', '1234', 'admin@example.com', '2000-01-01', '商業用途', '')
        """)
        conn.commit()
        conn.close()

    def ensure_history_table(self):
        db_path = os.path.join(os.path.dirname(__file__), "learning.db")
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        cursor.execute("CREATE TABLE IF NOT EXISTS login_history (username TEXT UNIQUE)")
        conn.commit()
        conn.close()

    def load_login_history(self):
        db_path = os.path.join(os.path.dirname(__file__), "learning.db")
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT username FROM login_history ORDER BY username")
        rows = cursor.fetchall()
        for row in rows:
            self.user_input.addItem(row[0])
        conn.close()

    def save_login_history(self, username):
        db_path = os.path.join(os.path.dirname(__file__), "learning.db")
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        cursor.execute("INSERT OR IGNORE INTO login_history (username) VALUES (?)", (username,))
        conn.commit()
        conn.close()

    def clear_login_history(self):
        db_path = os.path.join(os.path.dirname(__file__), "learning.db")
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        cursor.execute("DELETE FROM login_history")
        conn.commit()
        conn.close()
        self.user_input.clear()
        QMessageBox.information(self, "完成", "帳號記錄已清除")

    def check_credentials(self):
        username = self.user_input.currentText().strip()
        password = self.pass_input.text().strip()

        db_path = os.path.join(os.path.dirname(__file__), "learning.db")
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users WHERE username = ? AND password = ?", (username, password))
        result = cursor.fetchone()
        conn.close()

        if result:
            self.save_login_history(username)
            self.accept()
        else:
            QMessageBox.warning(self, "登入失敗", "帳號或密碼錯誤。")

    def open_register(self):
        dialog = RegisterDialog()
        dialog.exec()


class RegisterDialog(QDialog):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("📝 註冊帳號")
        self.setFixedSize(320, 340)

        layout = QVBoxLayout()

        self.username = QLineEdit()
        self.password = QLineEdit()
        self.password.setEchoMode(QLineEdit.EchoMode.Password)
        self.email = QLineEdit()
        self.birthday = QLineEdit()
        self.purpose = QComboBox()
        self.purpose.addItems(["商業用途", "教學用途", "個人使用", "其他"])
        self.custom_purpose = QLineEdit()
        self.custom_purpose.setPlaceholderText("若選其他，請填寫")

        register_btn = QPushButton("註冊")
        register_btn.clicked.connect(self.register)

        layout.addWidget(QLabel("帳號："))
        layout.addWidget(self.username)
        layout.addWidget(QLabel("密碼："))
        layout.addWidget(self.password)
        layout.addWidget(QLabel("Email："))
        layout.addWidget(self.email)
        layout.addWidget(QLabel("生日（yyyy-mm-dd）："))
        layout.addWidget(self.birthday)
        layout.addWidget(QLabel("用途："))
        layout.addWidget(self.purpose)
        layout.addWidget(self.custom_purpose)
        layout.addWidget(register_btn)

        self.setLayout(layout)
        
    def register(self):
        user = self.username.text().strip()
        pw = self.password.text().strip()
        email = self.email.text().strip()
        birth = self.birthday.text().strip()
        purpose = self.purpose.currentText()
        custom = self.custom_purpose.text().strip()

        if not user or not pw:
            QMessageBox.warning(self, "錯誤", "帳號與密碼為必填欄位")
            return

        db_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "learning.db")
        try:
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO users (username, password, email, birthday, purpose, custom_purpose)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (user, pw, email, birth, purpose, custom))
            conn.commit()
            conn.close()
            send_welcome_email(email)  # 註冊成功後寄信
            QMessageBox.information(self, "成功", "註冊成功！請重新登入")
            self.accept()
        except sqlite3.IntegrityError:
            QMessageBox.warning(self, "錯誤", "此帳號已存在")
        except Exception as e:
            QMessageBox.critical(self, "錯誤", str(e))

def send_welcome_email(to_email):
    from_addr = "1122261010@gm.cute.edu.tw"
    password = "dypr cdgk mohy wxda"
    smtp_server = "smtp.gmail.com"
    smtp_port = 587

    subject = "歡迎加入 EnglishAI！你的註冊已成功完成 🎉"
    body = """\
    親愛的用戶您好，

    感謝您註冊 EnglishAI 語言學習平台！

    您的帳號已成功建立，現在就可以開始體驗我們獨家的 AI 智慧語言學習工具，包括：

    AI 智能對話練習：隨時隨地與 AI 練習英文口說，擺脫尷尬開口的壓力。

    SmartFlash 單字卡：根據您的學習狀況自動推薦單字，複習更有效率。

    影片字幕同步翻譯：搭配 YouTube 影片同步中英字幕，讓學習融入日常娛樂。

    即時文法/句型分析：AI 針對您的輸入給出文法建議與句型解析，讓寫作、會話更有自信。
    """
    msg = MIMEText(body, "plain", "utf-8")
    msg["Subject"] = subject
    msg["From"] = from_addr
    msg["To"] = to_email

    try:
        smtp = smtplib.SMTP(smtp_server, smtp_port)
        smtp.ehlo()
        smtp.starttls()
        smtp.login(from_addr, password)
        smtp.sendmail(from_addr, [to_email], msg.as_string())
        smtp.quit()
    except Exception as e:
        print(f"發送歡迎信失敗: {e}")


