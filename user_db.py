# user_db_class.py
import json
import os
from threading import Lock

class UserDB:
    def __init__(self, filename="userdatabase.json", data_folder="data", backup=True):
        """
        filename: 数据库文件名
        data_folder: 数据库文件夹
        """
        folder_path = os.path.join(os.getcwd(), data_folder)
        if not os.path.exists(folder_path):
            os.makedirs(folder_path)

        self.db_path=os.path.join(folder_path,filename)
        self.backup=backup
        self.lock=Lock()
        self._last_mtime = 0
        self._load_db()

    def _load_db(self):
        if not os.path.exists(self.db_path):
            self._db={}
            self._last_mtime = 0
            return
        mtime = os.path.getmtime(self.db_path)
        if mtime == self._last_mtime:
            return

        with open(self.db_path, "r", encoding="utf-8") as f:
            self._db = json.load(f)

    def _save_db(self):
        """安全写入，自动备份"""
        with self.lock:
            if self.backup and os.path.exists(self.db_path):
                backup_path = self.db_path + ".bak"
                with open(backup_path, "w", encoding="utf-8") as f:
                    json.dump(self._db, f, ensure_ascii=False, indent=2)

            temp_path = self.db_path + ".tmp"
            with open(temp_path, "w", encoding="utf-8") as f:
                json.dump(self._db, f, ensure_ascii=False, indent=2)
            os.replace(temp_path, self.db_path)

    # ======== 公共方法 ========
    def get_user(self, user_id: str) -> dict | None:
        self._load_db()
        return self._db.get(user_id)

    def set_user(self, user_id: str, data: dict):
        #覆盖性无检查。不建议使用
        self._load_db()
        self._db[user_id] = data
        self._save_db()
    def bind_user(self, user_id: str, data: dict):
        self._load_db()
        if user_id in self._db:
            raise ValueError("User already exist")

        self._db[user_id] = data
        self._save_db()

    def update_user(self, user_id: str, key: str, value)->str:
        self._load_db()
        if user_id not in self._db:
            raise ValueError("User not exist")
        self._db[user_id][key] = value
        self._save_db()

    def delete_user(self, user_id: str) -> bool:
        self._load_db()
        if user_id in self._db:
            del self._db[user_id]
            self._save_db()
            return True
        return False

    def all_users(self) -> dict:
        self._load_db()
        return self._db.copy()