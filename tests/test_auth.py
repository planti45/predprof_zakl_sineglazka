import unittest
import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.database import Database
import tempfile
import sqlite3


class TestAuth(unittest.TestCase):
    def setUp(self):
        # Создаем временную БД для тестов
        self.temp_db = tempfile.NamedTemporaryFile(delete=False)
        self.db = Database(self.temp_db.name)

    def tearDown(self):
        os.unlink(self.temp_db.name)

    def test_create_user(self):
        user_id = self.db.create_user('testuser', 'password123', 'Test', 'User')
        self.assertIsNotNone(user_id)

        # Проверка создания пользователя
        user = self.db.get_user(user_id)
        self.assertEqual(user['username'], 'testuser')
        self.assertEqual(user['first_name'], 'Test')
        self.assertEqual(user['last_name'], 'User')

    def test_create_duplicate_user(self):
        self.db.create_user('testuser', 'password123', 'Test', 'User')
        user_id = self.db.create_user('testuser', 'password123', 'Test', 'User')
        self.assertIsNone(user_id)

    def test_check_user(self):
        self.db.create_user('testuser', 'password123', 'Test', 'User')

        # Правильные данные
        user = self.db.check_user('testuser', 'password123')
        self.assertIsNotNone(user)
        self.assertEqual(user['username'], 'testuser')

        # Неправильный пароль
        user = self.db.check_user('testuser', 'wrongpassword')
        self.assertIsNone(user)

        # Неправильное имя
        user = self.db.check_user('wronguser', 'password123')
        self.assertIsNone(user)


if __name__ == '__main__':
    unittest.main()