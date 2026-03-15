import os
import json
import numpy as np
import tempfile
import matplotlib

matplotlib.use('Agg')
import matplotlib.pyplot as plt
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import parse_qs, urlparse
import cgi
import io
from database import Database
from model import AlienModel
import sqlite3
from datetime import datetime

# Инициализация
db = Database()
model = AlienModel()


class AlienServer(BaseHTTPRequestHandler):

    def _set_headers(self, status_code=200, content_type='application/json'):
        self.send_response(status_code)
        self.send_header('Content-Type', content_type)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type, Authorization')
        self.end_headers()

    def do_OPTIONS(self):
        self._set_headers()

    def do_POST(self):
        if self.path == '/api/login':
            self.handle_login()
        elif self.path == '/api/admin/users':
            self.handle_create_user()
        elif self.path == '/api/user/upload':
            self.handle_upload()
        else:
            self._set_headers(404)
            self.wfile.write(b'{"error": "Not found"}')

    def do_GET(self):
        if self.path == '/api/user/profile':
            self.handle_get_profile()
        elif self.path == '/api/admin/users':
            self.handle_get_users()
        elif self.path == '/api/analytics/training-history':
            self.handle_training_history()
        elif self.path == '/api/analytics/class-distribution':
            self.handle_class_distribution()
        elif self.path == '/api/analytics/top-5-classes':
            self.handle_top_5_classes()
        elif self.path.startswith('/api/analytics/test-accuracy/'):
            analysis_id = self.path.split('/')[-1]
            self.handle_test_accuracy(analysis_id)
        elif self.path == '/api/user/analyses':
            self.handle_user_analyses()
        else:
            self._set_headers(404)
            self.wfile.write(b'{"error": "Not found"}')

    def get_user_from_headers(self):
        """Получение пользователя из заголовков авторизации"""
        auth_header = self.headers.get('Authorization')
        if not auth_header:
            return None

        # Простая авторизация через username в заголовке
        username = auth_header.replace('Bearer ', '')

        try:
            with db.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    SELECT id, username, first_name, last_name, role 
                    FROM users WHERE username = ?
                ''', (username,))
                user = cursor.fetchone()
                if user:
                    return {
                        'id': user[0],
                        'username': user[1],
                        'first_name': user[2],
                        'last_name': user[3],
                        'role': user[4]
                    }
        except Exception as e:
            print(f"Ошибка получения пользователя: {e}")

        return None

    def handle_login(self):
        """Обработка входа в систему"""
        content_length = int(self.headers['Content-Length'])
        post_data = self.rfile.read(content_length)

        try:
            data = json.loads(post_data)
            username = data.get('username')
            password = data.get('password')

            user = db.check_user(username, password)

            if user:
                self._set_headers()
                response = {
                    'token': user['username'],  # Упрощенно: используем username как токен
                    'user': user
                }
                self.wfile.write(json.dumps(response).encode())
            else:
                self._set_headers(401)
                self.wfile.write(b'{"error": "Invalid credentials"}')
        except Exception as e:
            self._set_headers(400)
            self.wfile.write(json.dumps({'error': str(e)}).encode())

    def handle_create_user(self):
        """Создание нового пользователя (только для админа)"""
        user = self.get_user_from_headers()
        if not user or user['role'] != 'admin':
            self._set_headers(403)
            self.wfile.write(b'{"error": "Admin access required"}')
            return

        content_length = int(self.headers['Content-Length'])
        post_data = self.rfile.read(content_length)

        try:
            data = json.loads(post_data)

            required = ['username', 'password', 'first_name', 'last_name']
            if not all(field in data for field in required):
                self._set_headers(400)
                self.wfile.write(b'{"error": "Missing required fields"}')
                return

            user_id = db.create_user(
                data['username'],
                data['password'],
                data['first_name'],
                data['last_name'],
                data.get('role', 'user'),
                user['id']
            )

            if user_id:
                self._set_headers(201)
                response = {
                    'id': user_id,
                    'username': data['username'],
                    'first_name': data['first_name'],
                    'last_name': data['last_name'],
                    'role': data.get('role', 'user')
                }
                self.wfile.write(json.dumps(response).encode())
            else:
                self._set_headers(400)
                self.wfile.write(b'{"error": "Username already exists"}')

        except Exception as e:
            self._set_headers(400)
            self.wfile.write(json.dumps({'error': str(e)}).encode())

    def handle_get_users(self):
        """Получение списка всех пользователей (только для админа)"""
        user = self.get_user_from_headers()
        if not user or user['role'] != 'admin':
            self._set_headers(403)
            self.wfile.write(b'{"error": "Admin access required"}')
            return

        try:
            users = db.get_all_users()
            self._set_headers()
            self.wfile.write(json.dumps(users).encode())
        except Exception as e:
            self._set_headers(400)
            self.wfile.write(json.dumps({'error': str(e)}).encode())

    def handle_get_profile(self):
        """Получение профиля текущего пользователя"""
        user = self.get_user_from_headers()
        if not user:
            self._set_headers(401)
            self.wfile.write(b'{"error": "Unauthorized"}')
            return

        self._set_headers()
        self.wfile.write(json.dumps(user).encode())

    def handle_upload(self):
        """Загрузка и анализ тестового файла"""
        user = self.get_user_from_headers()
        if not user:
            self._set_headers(401)
            self.wfile.write(b'{"error": "Unauthorized"}')
            return

        # Парсинг multipart/form-data
        form = cgi.FieldStorage(
            fp=self.rfile,
            headers=self.headers,
            environ={'REQUEST_METHOD': 'POST', 'CONTENT_TYPE': self.headers['Content-Type']}
        )

        if 'file' not in form:
            self._set_headers(400)
            self.wfile.write(b'{"error": "No file provided"}')
            return

        file_item = form['file']
        if not file_item.filename:
            self._set_headers(400)
            self.wfile.write(b'{"error": "No file selected"}')
            return

        if not file_item.filename.endswith('.npz'):
            self._set_headers(400)
            self.wfile.write(b'{"error": "File must be .npz format"}')
            return

        # Сохраняем во временный файл
        with tempfile.NamedTemporaryFile(delete=False, suffix='.npz') as tmp:
            tmp.write(file_item.file.read())
            tmp_path = tmp.name

        try:
            # Загружаем данные
            data = np.load(tmp_path)

            # Проверяем наличие необходимых массивов
            if 'test_x' not in data or 'test_y' not in data:
                self._set_headers(400)
                self.wfile.write(b'{"error": "File must contain test_x and test_y arrays"}')
                os.unlink(tmp_path)
                return

            test_x = data['test_x']
            test_y = data['test_y']

            print(f"Загружен файл: {file_item.filename}")
            print(f"Размер тестовых данных: {test_x.shape}")
            print(f"Количество меток: {len(test_y)}")

            # Получаем предсказания
            predictions = model.predict(test_x)
            pred_classes = np.argmax(predictions, axis=1)

            # Оцениваем точность
            loss, accuracy = model.evaluate(test_x, test_y)

            print(f"Точность: {accuracy:.2%}, Потери: {loss:.4f}")

            # Подготавливаем результаты для сохранения
            results = {
                'predictions': pred_classes.tolist(),
                'true_labels': test_y.tolist(),
                'probabilities': predictions.tolist() if len(predictions.shape) > 1 else []
            }

            # Сохраняем анализ в БД
            analysis_id = db.save_analysis(
                user['id'],
                file_item.filename,
                float(accuracy),
                float(loss),
                results
            )

            # Удаляем временный файл
            os.unlink(tmp_path)

            # Отправляем ответ
            self._set_headers()
            response = {
                'accuracy': float(accuracy),
                'loss': float(loss),
                'analysis_id': analysis_id
            }
            self.wfile.write(json.dumps(response).encode())

        except Exception as e:
            # Удаляем временный файл в случае ошибки
            if os.path.exists(tmp_path):
                os.unlink(tmp_path)

            self._set_headers(400)
            self.wfile.write(json.dumps({'error': str(e)}).encode())
            print(f"Ошибка обработки файла: {e}")

    def handle_training_history(self):
        """График истории обучения"""
        user = self.get_user_from_headers()
        if not user:
            self._set_headers(401)
            self.wfile.write(b'{"error": "Unauthorized"}')
            return

        try:
            history = model.get_training_history()

            # Создаем график
            plt.figure(figsize=(12, 6))

            epochs = range(1, len(history['accuracy']) + 1)

            plt.plot(epochs, history['accuracy'], 'b-', label='Точность на обучении', linewidth=2)
            plt.plot(epochs, history['val_accuracy'], 'r-', label='Точность на валидации', linewidth=2)

            plt.xlabel('Эпохи', fontsize=12)
            plt.ylabel('Точность', fontsize=12)
            plt.title('Точность на валидационных данных от эпох обучения', fontsize=14)
            plt.legend(fontsize=11)
            plt.grid(True, alpha=0.3)
            plt.ylim(0, 1.05)

            # Сохраняем в буфер
            buf = io.BytesIO()
            plt.savefig(buf, format='png', dpi=100, bbox_inches='tight')
            buf.seek(0)
            plt.close()

            self._set_headers(200, 'image/png')
            self.wfile.write(buf.read())

        except Exception as e:
            print(f"Ошибка создания графика истории обучения: {e}")
            self._set_headers(500)
            self.wfile.write(json.dumps({'error': str(e)}).encode())

    def handle_class_distribution(self):
        """График распределения классов в обучающем наборе"""
        user = self.get_user_from_headers()
        if not user:
            self._set_headers(401)
            self.wfile.write(b'{"error": "Unauthorized"}')
            return

        try:
            # Демо-данные для распределения классов
            # В реальном проекте здесь должны загружаться данные из обучающего набора
            classes = list(range(1, 11))
            counts = [150, 120, 180, 90, 200, 110, 130, 140, 160, 170]

            plt.figure(figsize=(12, 6))
            bars = plt.bar(classes, counts, color='skyblue', edgecolor='navy', alpha=0.7)

            plt.xlabel('Класс цивилизации', fontsize=12)
            plt.ylabel('Количество записей', fontsize=12)
            plt.title('Распределение записей в обучающем наборе по классам', fontsize=14)
            plt.xticks(classes)
            plt.grid(True, alpha=0.3, axis='y')

            # Добавляем значения на столбцы
            for bar, count in zip(bars, counts):
                height = bar.get_height()
                plt.text(bar.get_x() + bar.get_width() / 2., height + 2,
                         str(count), ha='center', va='bottom', fontsize=10)

            buf = io.BytesIO()
            plt.savefig(buf, format='png', dpi=100, bbox_inches='tight')
            buf.seek(0)
            plt.close()

            self._set_headers(200, 'image/png')
            self.wfile.write(buf.read())

        except Exception as e:
            print(f"Ошибка создания графика распределения классов: {e}")
            self._set_headers(500)
            self.wfile.write(json.dumps({'error': str(e)}).encode())

    def handle_top_5_classes(self):
        """График топ-5 классов в валидационном наборе"""
        user = self.get_user_from_headers()
        if not user:
            self._set_headers(401)
            self.wfile.write(b'{"error": "Unauthorized"}')
            return

        try:
            # Демо-данные для топ-5 классов
            classes = [5, 3, 8, 1, 9]
            counts = [45, 42, 38, 35, 32]
            colors = ['#FF6B6B', '#4ECDC4', '#45B7D1', '#96CEB4', '#FFEAA7']

            plt.figure(figsize=(10, 6))
            bars = plt.bar(range(len(classes)), counts, color=colors, alpha=0.8)

            plt.xlabel('Класс цивилизации', fontsize=12)
            plt.ylabel('Количество записей', fontsize=12)
            plt.title('Топ-5 наиболее часто встречающихся классов в валидационном наборе', fontsize=14)
            plt.xticks(range(len(classes)), [f'Класс {c}' for c in classes])
            plt.grid(True, alpha=0.3, axis='y')

            # Добавляем значения
            for bar, count in zip(bars, counts):
                height = bar.get_height()
                plt.text(bar.get_x() + bar.get_width() / 2., height + 0.5,
                         str(count), ha='center', va='bottom', fontsize=11)

            buf = io.BytesIO()
            plt.savefig(buf, format='png', dpi=100, bbox_inches='tight')
            buf.seek(0)
            plt.close()

            self._set_headers(200, 'image/png')
            self.wfile.write(buf.read())

        except Exception as e:
            print(f"Ошибка создания графика топ-5 классов: {e}")
            self._set_headers(500)
            self.wfile.write(json.dumps({'error': str(e)}).encode())

    def handle_test_accuracy(self, analysis_id):
        """Диаграмма точности на тестовых данных"""
        user = self.get_user_from_headers()
        if not user:
            self._set_headers(401)
            self.wfile.write(b'{"error": "Unauthorized"}')
            return

        try:
            # Получаем данные анализа из БД
            with db.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    SELECT results, accuracy FROM analyses 
                    WHERE id = ? AND user_id = ?
                ''', (analysis_id, user['id']))

                row = cursor.fetchone()

                if not row:
                    # Проверяем, может это админ смотрит чужой анализ
                    if user['role'] == 'admin':
                        cursor.execute('''
                            SELECT results, accuracy FROM analyses 
                            WHERE id = ?
                        ''', (analysis_id,))
                        row = cursor.fetchone()

                if not row:
                    self._set_headers(404)
                    self.wfile.write(b'{"error": "Analysis not found"}')
                    return

                # Преобразуем строку результатов обратно в dict
                results_str = row[0]
                accuracy = row[1]

                try:
                    results = eval(results_str) if isinstance(results_str, str) else results_str
                except:
                    results = {'true_labels': [], 'predictions': []}

                true_labels = results.get('true_labels', [])
                predictions = results.get('predictions', [])

                if not true_labels or not predictions:
                    self._set_headers(400)
                    self.wfile.write(b'{"error": "No prediction data available"}')
                    return

                # Создаем диаграмму точности для каждой записи
                correct = [1 if t == p else 0 for t, p in zip(true_labels, predictions)]

                plt.figure(figsize=(14, 6))

                # Цвета: зеленый для верных, красный для неверных
                colors = ['#4CAF50' if c else '#F44336' for c in correct]
                bars = plt.bar(range(len(correct)), correct, color=colors, alpha=0.7)

                plt.xlabel('Индекс записи', fontsize=12)
                plt.ylabel('Правильность определения', fontsize=12)
                plt.title('Точность определения каждой записи из тестового набора', fontsize=14)
                plt.ylim(0, 1.2)
                plt.yticks([0, 1], ['Неверно', 'Верно'])
                plt.grid(True, alpha=0.3, axis='y')

                # Линия средней точности
                plt.axhline(y=accuracy, color='blue', linestyle='--', linewidth=2,
                            label=f'Средняя точность: {accuracy:.2%}')
                plt.legend(fontsize=11)

                # Добавляем процент правильных ответов
                n_correct = sum(correct)
                n_total = len(correct)
                plt.text(len(correct) - 5, 1.1,
                         f'Верно: {n_correct}/{n_total} ({n_correct / n_total:.1%})',
                         fontsize=12, bbox=dict(facecolor='white', alpha=0.8))

                buf = io.BytesIO()
                plt.savefig(buf, format='png', dpi=100, bbox_inches='tight')
                buf.seek(0)
                plt.close()

                self._set_headers(200, 'image/png')
                self.wfile.write(buf.read())

        except Exception as e:
            print(f"Ошибка создания диаграммы точности: {e}")
            self._set_headers(500)
            self.wfile.write(json.dumps({'error': str(e)}).encode())

    def handle_user_analyses(self):
        """Получение списка анализов пользователя"""
        user = self.get_user_from_headers()
        if not user:
            self._set_headers(401)
            self.wfile.write(b'{"error": "Unauthorized"}')
            return

        try:
            analyses = db.get_user_analyses(user['id'])
            self._set_headers()
            self.wfile.write(json.dumps(analyses).encode())
        except Exception as e:
            self._set_headers(400)
            self.wfile.write(json.dumps({'error': str(e)}).encode())

    def log_message(self, format, *args):
        """Переопределение логирования для тишины"""
        pass


def run_server(port=8000):
    """Запуск сервера"""
    server_address = ('', port)
    httpd = HTTPServer(server_address, AlienServer)
    print("=" * 50)
    print("ЗАПУСК СЕРВЕРА")
    print("=" * 50)
    print(f"Сервер запущен на http://localhost:{port}")
    print(f"API доступно по адресу http://localhost:{port}/api")
    print("\nДоступные эндпоинты:")
    print("  POST /api/login - вход в систему")
    print("  POST /api/admin/users - создание пользователя (админ)")
    print("  GET  /api/admin/users - список пользователей (админ)")
    print("  POST /api/user/upload - загрузка тестовых данных")
    print("  GET  /api/user/profile - профиль пользователя")
    print("  GET  /api/user/analyses - история анализов")
    print("  GET  /api/analytics/training-history - график обучения")
    print("  GET  /api/analytics/class-distribution - распределение классов")
    print("  GET  /api/analytics/top-5-classes - топ-5 классов")
    print("  GET  /api/analytics/test-accuracy/[id] - точность на тесте")
    print("=" * 50)
    print("\nУчетные данные по умолчанию:")
    print("  Админ: admin / admin123")
    print("=" * 50)

    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n\nСервер остановлен")
        httpd.server_close()


if __name__ == '__main__':
    run_server()