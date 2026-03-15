import sqlite3
import hashlib
import os
from datetime import datetime


class Database:
    def __init__(self, db_path='alien_db.sqlite'):
        self.db_path = db_path
        self.init_db()

    def get_connection(self):
        return sqlite3.connect(self.db_path)

    def init_db(self):
        with self.get_connection() as conn:
            cursor = conn.cursor()

            # Таблица пользователей
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT UNIQUE NOT NULL,
                    password_hash TEXT NOT NULL,
                    first_name TEXT NOT NULL,
                    last_name TEXT NOT NULL,
                    role TEXT NOT NULL DEFAULT 'user',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    created_by INTEGER,
                    FOREIGN KEY (created_by) REFERENCES users (id)
                )
            ''')

            # Таблица анализов
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS analyses (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    filename TEXT NOT NULL,
                    accuracy REAL,
                    loss REAL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    results TEXT,
                    FOREIGN KEY (user_id) REFERENCES users (id)
                )
            ''')

            # Создание администратора по умолчанию
            cursor.execute("SELECT * FROM users WHERE username = 'admin'")
            if not cursor.fetchone():
                password_hash = hashlib.sha256('admin123'.encode()).hexdigest()
                cursor.execute('''
                    INSERT INTO users (username, password_hash, first_name, last_name, role)
                    VALUES (?, ?, ?, ?, ?)
                ''', ('admin', password_hash, 'Admin', 'System', 'admin'))

    def hash_password(self, password):
        return hashlib.sha256(password.encode()).hexdigest()

    def create_user(self, username, password, first_name, last_name, role='user', created_by=None):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            password_hash = self.hash_password(password)
            try:
                cursor.execute('''
                    INSERT INTO users (username, password_hash, first_name, last_name, role, created_by)
                    VALUES (?, ?, ?, ?, ?, ?)
                ''', (username, password_hash, first_name, last_name, role, created_by))
                return cursor.lastrowid
            except sqlite3.IntegrityError:
                return None

    def check_user(self, username, password):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            password_hash = self.hash_password(password)
            cursor.execute('''
                SELECT id, username, first_name, last_name, role 
                FROM users WHERE username = ? AND password_hash = ?
            ''', (username, password_hash))
            user = cursor.fetchone()
            if user:
                return {
                    'id': user[0],
                    'username': user[1],
                    'first_name': user[2],
                    'last_name': user[3],
                    'role': user[4]
                }
            return None

    def get_user(self, user_id):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT id, username, first_name, last_name, role, created_at
                FROM users WHERE id = ?
            ''', (user_id,))
            user = cursor.fetchone()
            if user:
                return {
                    'id': user[0],
                    'username': user[1],
                    'first_name': user[2],
                    'last_name': user[3],
                    'role': user[4],
                    'created_at': user[5]
                }
            return None

    def get_all_users(self):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT id, username, first_name, last_name, role, created_at
                FROM users ORDER BY created_at DESC
            ''')
            users = cursor.fetchall()
            return [{
                'id': u[0],
                'username': u[1],
                'first_name': u[2],
                'last_name': u[3],
                'role': u[4],
                'created_at': u[5]
            } for u in users]

    def save_analysis(self, user_id, filename, accuracy, loss, results):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO analyses (user_id, filename, accuracy, loss, results)
                VALUES (?, ?, ?, ?, ?)
            ''', (user_id, filename, accuracy, loss, str(results)))
            return cursor.lastrowid

    def get_user_analyses(self, user_id):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT id, filename, accuracy, loss, created_at
                FROM analyses WHERE user_id = ? ORDER BY created_at DESC
            ''', (user_id,))
            analyses = cursor.fetchall()
            return [{
                'id': a[0],
                'filename': a[1],
                'accuracy': a[2],
                'loss': a[3],
                'created_at': a[4]
            } for a in analyses]