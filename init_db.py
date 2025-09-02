import sqlite3
import os

# 找到 learning.db 的完整路徑
base_dir = os.path.dirname(os.path.abspath(__file__))
db_path = os.path.join(base_dir, "learning.db")

# 建立連線
conn = sqlite3.connect(db_path)
cursor = conn.cursor()

# 建立 login_history 表
cursor.execute("""
CREATE TABLE IF NOT EXISTS login_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT UNIQUE,
    last_login DATETIME DEFAULT CURRENT_TIMESTAMP
);
""")

conn.commit()
conn.close()
print("✅ login_history 表已建立（如果尚未存在）")
