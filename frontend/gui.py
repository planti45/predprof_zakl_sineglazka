import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import requests
import json
import io
from PIL import Image, ImageTk
import threading
import os

API_URL = "http://localhost:8000/api"


class AlienClassifierGUI:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Классификатор инопланетных сигналов")
        self.root.geometry("1200x700")

        self.token = None
        self.user = None
        self.current_analysis_id = None

        # Настройка стилей
        self.setup_styles()

        # Показываем страницу входа
        self.show_login()

        self.root.mainloop()

    def setup_styles(self):
        style = ttk.Style()
        style.theme_use('clam')

        # Настройка цветов
        self.bg_color = '#f0f0f0'
        self.primary_color = '#2196F3'
        self.success_color = '#4CAF50'
        self.error_color = '#f44336'

        self.root.configure(bg=self.bg_color)

    def clear_window(self):
        for widget in self.root.winfo_children():
            widget.destroy()

    def show_login(self):
        self.clear_window()

        # Заголовок
        title = tk.Label(self.root, text="Классификатор инопланетных сигналов",
                         font=('Arial', 24, 'bold'), bg=self.bg_color)
        title.pack(pady=50)

        # Форма входа
        login_frame = ttk.Frame(self.root)
        login_frame.pack()

        ttk.Label(login_frame, text="Имя пользователя:", font=('Arial', 12)).grid(row=0, column=0, pady=10, padx=5)
        self.username_entry = ttk.Entry(login_frame, font=('Arial', 12), width=20)
        self.username_entry.grid(row=0, column=1, pady=10, padx=5)

        ttk.Label(login_frame, text="Пароль:", font=('Arial', 12)).grid(row=1, column=0, pady=10, padx=5)
        self.password_entry = ttk.Entry(login_frame, font=('Arial', 12), width=20, show="*")
        self.password_entry.grid(row=1, column=1, pady=10, padx=5)

        login_btn = ttk.Button(login_frame, text="Войти", command=self.login)
        login_btn.grid(row=2, column=0, columnspan=2, pady=20)

        # Привязка Enter
        self.password_entry.bind('<Return>', lambda e: self.login())

    def login(self):
        username = self.username_entry.get()
        password = self.password_entry.get()

        try:
            response = requests.post(f"{API_URL}/login", json={
                'username': username,
                'password': password
            })

            if response.status_code == 200:
                data = response.json()
                self.token = data['token']
                self.user = data['user']

                if self.user['role'] == 'admin':
                    self.show_admin_panel()
                else:
                    self.show_user_panel()
            else:
                messagebox.showerror("Ошибка", "Неверные имя пользователя или пароль")
        except Exception as e:
            messagebox.showerror("Ошибка", f"Ошибка подключения: {str(e)}")

    def logout(self):
        self.token = None
        self.user = None
        self.show_login()

    def show_admin_panel(self):
        self.clear_window()

        # Верхняя панель
        top_frame = ttk.Frame(self.root)
        top_frame.pack(fill='x', padx=10, pady=5)

        # Информация о пользователе
        user_info = f"{self.user['first_name']} {self.user['last_name']} (Администратор)"
        ttk.Label(top_frame, text=user_info, font=('Arial', 12)).pack(side='left')

        logout_btn = ttk.Button(top_frame, text="Выйти", command=self.logout)
        logout_btn.pack(side='right')

        # Основной контент
        main_frame = ttk.Frame(self.root)
        main_frame.pack(fill='both', expand=True, padx=20, pady=10)

        # Заголовок
        ttk.Label(main_frame, text="Панель администратора",
                  font=('Arial', 18, 'bold')).pack(pady=10)

        # Форма создания пользователя
        create_frame = ttk.LabelFrame(main_frame, text="Создание нового пользователя")
        create_frame.pack(fill='x', pady=10)

        fields_frame = ttk.Frame(create_frame)
        fields_frame.pack(padx=20, pady=10)

        # Поля ввода
        ttk.Label(fields_frame, text="Имя пользователя:").grid(row=0, column=0, pady=5, sticky='w')
        self.new_username = ttk.Entry(fields_frame, width=20)
        self.new_username.grid(row=0, column=1, pady=5, padx=10)

        ttk.Label(fields_frame, text="Пароль:").grid(row=0, column=2, pady=5, sticky='w')
        self.new_password = ttk.Entry(fields_frame, width=20, show="*")
        self.new_password.grid(row=0, column=3, pady=5, padx=10)

        ttk.Label(fields_frame, text="Имя:").grid(row=1, column=0, pady=5, sticky='w')
        self.new_first_name = ttk.Entry(fields_frame, width=20)
        self.new_first_name.grid(row=1, column=1, pady=5, padx=10)

        ttk.Label(fields_frame, text="Фамилия:").grid(row=1, column=2, pady=5, sticky='w')
        self.new_last_name = ttk.Entry(fields_frame, width=20)
        self.new_last_name.grid(row=1, column=3, pady=5, padx=10)

        ttk.Label(fields_frame, text="Роль:").grid(row=2, column=0, pady=5, sticky='w')
        self.new_role = ttk.Combobox(fields_frame, values=['user', 'admin'], width=18)
        self.new_role.set('user')
        self.new_role.grid(row=2, column=1, pady=5, padx=10)

        create_btn = ttk.Button(fields_frame, text="Создать пользователя",
                                command=self.create_user)
        create_btn.grid(row=2, column=2, columnspan=2, pady=10)

        # Список пользователей
        list_frame = ttk.LabelFrame(main_frame, text="Список пользователей")
        list_frame.pack(fill='both', expand=True, pady=10)

        # Таблица пользователей
        columns = ('ID', 'Username', 'Имя', 'Фамилия', 'Роль', 'Дата создания')
        self.user_tree = ttk.Treeview(list_frame, columns=columns, show='headings', height=10)

        for col in columns:
            self.user_tree.heading(col, text=col)
            self.user_tree.column(col, width=100)

        scrollbar = ttk.Scrollbar(list_frame, orient='vertical', command=self.user_tree.yview)
        self.user_tree.configure(yscrollcommand=scrollbar.set)

        self.user_tree.pack(side='left', fill='both', expand=True)
        scrollbar.pack(side='right', fill='y')

        self.load_users()

    def create_user(self):
        data = {
            'username': self.new_username.get(),
            'password': self.new_password.get(),
            'first_name': self.new_first_name.get(),
            'last_name': self.new_last_name.get(),
            'role': self.new_role.get()
        }

        try:
            response = requests.post(
                f"{API_URL}/admin/users",
                json=data,
                headers={'Authorization': f'Bearer {self.token}'}
            )

            if response.status_code == 201:
                messagebox.showinfo("Успех", "Пользователь успешно создан")
                self.load_users()
                # Очистка полей
                self.new_username.delete(0, 'end')
                self.new_password.delete(0, 'end')
                self.new_first_name.delete(0, 'end')
                self.new_last_name.delete(0, 'end')
            else:
                messagebox.showerror("Ошибка", response.json().get('error', 'Ошибка создания'))
        except Exception as e:
            messagebox.showerror("Ошибка", str(e))

    def load_users(self):
        try:
            response = requests.get(
                f"{API_URL}/admin/users",
                headers={'Authorization': f'Bearer {self.token}'}
            )

            if response.status_code == 200:
                users = response.json()

                # Очистка таблицы
                for item in self.user_tree.get_children():
                    self.user_tree.delete(item)

                # Заполнение
                for user in users:
                    self.user_tree.insert('', 'end', values=(
                        user['id'],
                        user['username'],
                        user['first_name'],
                        user['last_name'],
                        user['role'],
                        user['created_at'][:10] if user['created_at'] else ''
                    ))
        except Exception as e:
            messagebox.showerror("Ошибка", str(e))

    def show_user_panel(self):
        self.clear_window()

        # Верхняя панель
        top_frame = ttk.Frame(self.root)
        top_frame.pack(fill='x', padx=10, pady=5)

        user_info = f"{self.user['first_name']} {self.user['last_name']} (Пользователь)"
        ttk.Label(top_frame, text=user_info, font=('Arial', 12)).pack(side='left')

        logout_btn = ttk.Button(top_frame, text="Выйти", command=self.logout)
        logout_btn.pack(side='right')

        # Основной контент с вкладками
        notebook = ttk.Notebook(self.root)
        notebook.pack(fill='both', expand=True, padx=10, pady=5)

        # Вкладка загрузки
        upload_frame = ttk.Frame(notebook)
        notebook.add(upload_frame, text="Загрузка данных")
        self.setup_upload_tab(upload_frame)

        # Вкладка аналитики
        analytics_frame = ttk.Frame(notebook)
        notebook.add(analytics_frame, text="Аналитика")
        self.setup_analytics_tab(analytics_frame)

    def setup_upload_tab(self, parent):
        # Информация
        info_frame = ttk.LabelFrame(parent, text="Информация")
        info_frame.pack(fill='x', padx=10, pady=10)

        ttk.Label(info_frame,
                  text="Загрузите файл .npz с тестовыми данными для анализа",
                  font=('Arial', 10)).pack(pady=10)

        # Загрузка файла
        upload_frame = ttk.LabelFrame(parent, text="Загрузка файла")
        upload_frame.pack(fill='x', padx=10, pady=10)

        self.file_label = ttk.Label(upload_frame, text="Файл не выбран")
        self.file_label.pack(pady=5)

        select_btn = ttk.Button(upload_frame, text="Выбрать файл",
                                command=self.select_file)
        select_btn.pack(pady=5)

        self.upload_btn = ttk.Button(upload_frame, text="Загрузить и анализировать",
                                     command=self.upload_file, state='disabled')
        self.upload_btn.pack(pady=5)

        # Результаты
        self.results_frame = ttk.LabelFrame(parent, text="Результаты анализа")
        self.results_frame.pack(fill='x', padx=10, pady=10)

        self.accuracy_label = ttk.Label(self.results_frame, text="", font=('Arial', 12))
        self.accuracy_label.pack(pady=5)

        self.loss_label = ttk.Label(self.results_frame, text="", font=('Arial', 12))
        self.loss_label.pack(pady=5)

    def setup_analytics_tab(self, parent):
        # Создаем холст с прокруткой
        canvas = tk.Canvas(parent)
        scrollbar = ttk.Scrollbar(parent, orient="vertical", command=canvas.yview)
        scrollable_frame = ttk.Frame(canvas)

        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )

        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)

        # График обучения
        frame1 = ttk.LabelFrame(scrollable_frame, text="Точность на валидационных данных")
        frame1.pack(fill='x', padx=10, pady=10)

        self.train_img_label1 = ttk.Label(frame1)
        self.train_img_label1.pack(pady=10)

        load_btn1 = ttk.Button(frame1, text="Загрузить график",
                               command=lambda: self.load_analytics_image('training-history', self.train_img_label1))
        load_btn1.pack(pady=5)

        # Распределение классов
        frame2 = ttk.LabelFrame(scrollable_frame, text="Распределение классов в обучающем наборе")
        frame2.pack(fill='x', padx=10, pady=10)

        self.train_img_label2 = ttk.Label(frame2)
        self.train_img_label2.pack(pady=10)

        load_btn2 = ttk.Button(frame2, text="Загрузить график",
                               command=lambda: self.load_analytics_image('class-distribution', self.train_img_label2))
        load_btn2.pack(pady=5)

        # Топ-5 классов
        frame3 = ttk.LabelFrame(scrollable_frame, text="Топ-5 классов в валидационном наборе")
        frame3.pack(fill='x', padx=10, pady=10)

        self.train_img_label3 = ttk.Label(frame3)
        self.train_img_label3.pack(pady=10)

        load_btn3 = ttk.Button(frame3, text="Загрузить график",
                               command=lambda: self.load_analytics_image('top-5-classes', self.train_img_label3))
        load_btn3.pack(pady=5)

        # Точность на тестовых данных (если есть анализ)
        frame4 = ttk.LabelFrame(scrollable_frame, text="Точность на тестовых данных")
        frame4.pack(fill='x', padx=10, pady=10)

        self.test_img_label = ttk.Label(frame4)
        self.test_img_label.pack(pady=10)

        if self.current_analysis_id:
            load_test_btn = ttk.Button(frame4, text="Загрузить диаграмму",
                                       command=self.load_test_accuracy)
            load_test_btn.pack(pady=5)

        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

    def select_file(self):
        filename = filedialog.askopenfilename(
            title="Выберите файл .npz",
            filetypes=[("NPZ files", "*.npz")]
        )

        if filename:
            self.file_label.config(text=f"Выбран: {os.path.basename(filename)}")
            self.selected_file = filename
            self.upload_btn.config(state='normal')

    def upload_file(self):
        if not hasattr(self, 'selected_file'):
            return

        def upload():
            try:
                with open(self.selected_file, 'rb') as f:
                    files = {'file': f}
                    response = requests.post(
                        f"{API_URL}/user/upload",
                        files=files,
                        headers={'Authorization': f'Bearer {self.token}'}
                    )

                    if response.status_code == 200:
                        data = response.json()
                        self.current_analysis_id = data['analysis_id']

                        self.root.after(0, lambda: self.accuracy_label.config(
                            text=f"Точность: {data['accuracy']:.2%}"))
                        self.root.after(0, lambda: self.loss_label.config(
                            text=f"Потери: {data['loss']:.4f}"))

                        messagebox.showinfo("Успех", "Анализ завершен!")
                    else:
                        error_msg = response.json().get('error', 'Ошибка загрузки')
                        self.root.after(0, lambda: messagebox.showerror("Ошибка", error_msg))
            except Exception as e:
                self.root.after(0, lambda: messagebox.showerror("Ошибка", str(e)))

        thread = threading.Thread(target=upload)
        thread.start()

    def load_analytics_image(self, endpoint, label):
        def load():
            try:
                response = requests.get(
                    f"{API_URL}/analytics/{endpoint}",
                    headers={'Authorization': f'Bearer {self.token}'}
                )

                if response.status_code == 200:
                    img_data = response.content
                    img = Image.open(io.BytesIO(img_data))

                    # Масштабирование для отображения
                    img.thumbnail((800, 400))

                    photo = ImageTk.PhotoImage(img)

                    self.root.after(0, lambda: label.config(image=photo))
                    self.root.after(0, lambda: setattr(label, 'image', photo))
            except Exception as e:
                self.root.after(0, lambda: messagebox.showerror("Ошибка", str(e)))

        thread = threading.Thread(target=load)
        thread.start()

    def load_test_accuracy(self):
        def load():
            try:
                response = requests.get(
                    f"{API_URL}/analytics/test-accuracy/{self.current_analysis_id}",
                    headers={'Authorization': f'Bearer {self.token}'}
                )

                if response.status_code == 200:
                    img_data = response.content
                    img = Image.open(io.BytesIO(img_data))
                    img.thumbnail((800, 400))
                    photo = ImageTk.PhotoImage(img)

                    self.root.after(0, lambda: self.test_img_label.config(image=photo))
                    self.root.after(0, lambda: setattr(self.test_img_label, 'image', photo))
            except Exception as e:
                self.root.after(0, lambda: messagebox.showerror("Ошибка", str(e)))

        thread = threading.Thread(target=load)
        thread.start()


if __name__ == "__main__":
    app = AlienClassifierGUI()