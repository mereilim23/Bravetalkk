import sqlite3
from typing import List, Dict, Optional


class Database:
    def __init__(self, db_file: str):
        self.conn = sqlite3.connect(db_file, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self.cur = self.conn.cursor()

    def insert_user(self, name: str, surname: str, email: str, password: str) -> bool:
        try:
            self.cur.execute(
                "INSERT INTO register (Name, Surname, Email, Password) VALUES (?, ?, ?, ?)",
                (name, surname, email, password)
            )
            self.conn.commit()
            return True
        except sqlite3.IntegrityError:
            return False
        except sqlite3.OperationalError as e:
            print(f"Database error: {e}")
            return False

    def get_user_by_email(self, email: str) -> Optional[Dict]:
        try:
            self.cur.execute("SELECT * FROM register WHERE Email = ?", (email,))
            row = self.cur.fetchone()
            return dict(row) if row else None
        except sqlite3.OperationalError as e:
            print(f"Database error: {e}")
            return None

    def get_all_users(self) -> List[Dict]:
        try:
            self.cur.execute("SELECT * FROM register")
            rows = self.cur.fetchall()
            return [dict(row) for row in rows]
        except sqlite3.OperationalError as e:
            print(f"Database error: {e}")
            return []

    # Методы для корзины
    def create_cart_table(self):
        """Создание таблицы корзины, если её нет"""
        try:
            self.cur.execute('''
                             CREATE TABLE IF NOT EXISTS cart
                             (
                                 user_id
                                 TEXT
                                 NOT
                                 NULL,
                                 item_id
                                 INTEGER
                                 NOT
                                 NULL,
                                 item_type
                                 TEXT
                                 NOT
                                 NULL, -- 'exercise' или 'motivation'
                                 added_at
                                 TIMESTAMP
                                 DEFAULT
                                 CURRENT_TIMESTAMP,
                                 PRIMARY
                                 KEY
                             (
                                 user_id,
                                 item_id,
                                 item_type
                             )
                                 )
                             ''')
            self.conn.commit()
        except sqlite3.OperationalError as e:
            print(f"Database error creating cart table: {e}")

    def add_to_cart(self, user_id: str, item_id: int, item_type: str) -> bool:
        """Добавление элемента в корзину"""
        try:
            self.cur.execute(
                "INSERT OR IGNORE INTO cart (user_id, item_id, item_type) VALUES (?, ?, ?)",
                (user_id, item_id, item_type)
            )
            self.conn.commit()
            return self.cur.rowcount > 0
        except sqlite3.OperationalError as e:
            print(f"Database error adding to cart: {e}")
            return False

    def remove_from_cart(self, user_id: str, item_id: int, item_type: str) -> bool:
        """Удаление элемента из корзины"""
        try:
            self.cur.execute(
                "DELETE FROM cart WHERE user_id = ? AND item_id = ? AND item_type = ?",
                (user_id, item_id, item_type)
            )
            self.conn.commit()
            return self.cur.rowcount > 0
        except sqlite3.OperationalError as e:
            print(f"Database error removing from cart: {e}")
            return False

    def get_cart_items(self, user_id: str) -> List[Dict]:
        """Получение всех элементов корзины пользователя"""
        try:
            # Получаем упражнения из корзины
            self.cur.execute('''
                             SELECT c.user_id,
                                    c.item_id,
                                    c.item_type,
                                    c.added_at,
                                    e.name as exercise_name
                             FROM cart c
                                      LEFT JOIN exercises e ON c.item_id = e.Id AND c.item_type = 'exercise'
                             WHERE c.user_id = ?
                               AND c.item_type = 'exercise'
                             ''', (user_id,))
            exercise_rows = self.cur.fetchall()

            # Получаем мотивации из корзины
            self.cur.execute('''
                             SELECT c.user_id,
                                    c.item_id,
                                    c.item_type,
                                    c.added_at,
                                    m.name as motivation_name
                             FROM cart c
                                      LEFT JOIN motivation m ON c.item_id = m.id AND c.item_type = 'motivation'
                             WHERE c.user_id = ?
                               AND c.item_type = 'motivation'
                             ''', (user_id,))
            motivation_rows = self.cur.fetchall()

            # Объединяем результаты
            all_rows = list(exercise_rows) + list(motivation_rows)
            return [dict(row) for row in all_rows]

        except sqlite3.OperationalError as e:
            print(f"Database error getting cart items: {e}")
            # В случае ошибки возвращаем просто данные из cart
            try:
                self.cur.execute(
                    "SELECT * FROM cart WHERE user_id = ? ORDER BY added_at DESC",
                    (user_id,)
                )
                rows = self.cur.fetchall()
                return [dict(row) for row in rows]
            except:
                return []

    def is_in_cart(self, user_id: str, item_id: int, item_type: str) -> bool:
        """Проверка, есть ли элемент в корзине"""
        try:
            self.cur.execute(
                "SELECT 1 FROM cart WHERE user_id = ? AND item_id = ? AND item_type = ?",
                (user_id, item_id, item_type)
            )
            return self.cur.fetchone() is not None
        except sqlite3.OperationalError as e:
            print(f"Database error checking cart: {e}")
            return False

    def get_exercise_by_id(self, exercise_id: int) -> Optional[Dict]:
        try:
            self.cur.execute("SELECT * FROM exercises WHERE Id = ?", (exercise_id,))
            row = self.cur.fetchone()
            return dict(row) if row else None
        except sqlite3.OperationalError as e:
            print(f"Database error: {e}")
            return None

    def get_all_exercises(self) -> List[Dict]:
        try:
            self.cur.execute("SELECT * FROM exercises ORDER BY Id")
            rows = self.cur.fetchall()
            return [dict(row) for row in rows]
        except sqlite3.OperationalError as e:
            print(f"Database error: {e}")
            return []

    def get_motivation_by_id(self, motivation_id: int) -> Optional[Dict]:
        try:
            self.cur.execute("SELECT * FROM motivation WHERE id = ?", (motivation_id,))
            row = self.cur.fetchone()
            return dict(row) if row else None
        except sqlite3.OperationalError as e:
            print(f"Database error: {e}")
            return None

    def get_all_motivations(self) -> List[Dict]:
        try:
            self.cur.execute("SELECT * FROM motivation ORDER BY id")
            rows = self.cur.fetchall()
            return [dict(row) for row in rows]
        except sqlite3.OperationalError as e:
            print(f"Database error: {e}")
            return []

    def close(self):
        self.cur.close()
        self.conn.close()


db = Database("data/сайт.db")