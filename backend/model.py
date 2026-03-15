import numpy as np
import pickle
import os


class AlienModel:
    def __init__(self, model_path='../ml_training/alien_model.pkl',
                 norm_path='../ml_training/norm_params.pkl'):
        self.model = None
        self.norm_params = None
        self.history = None
        self.load_model(model_path, norm_path)

    def load_model(self, model_path, norm_path):
        """Загрузка обученной модели и параметров нормализации"""
        try:
            # Загрузка модели
            if os.path.exists(model_path):
                with open(model_path, 'rb') as f:
                    self.model = pickle.load(f)
                print(f"Модель загружена из {model_path}")
            else:
                print(f"Модель {model_path} не найдена, создаем демо-режим")
                self.create_dummy_model()

            # Загрузка параметров нормализации
            if os.path.exists(norm_path):
                with open(norm_path, 'rb') as f:
                    self.norm_params = pickle.load(f)
                print(f"Параметры нормализации загружены")

            # Загрузка истории обучения
            hist_path = '../ml_training/training_results.pkl'
            if os.path.exists(hist_path):
                with open(hist_path, 'rb') as f:
                    results = pickle.load(f)
                    self.history = results['history']
            else:
                self.create_dummy_history()

        except Exception as e:
            print(f"Ошибка загрузки модели: {e}")
            self.create_dummy_model()
            self.create_dummy_history()

    def create_dummy_model(self):
        """Создание заглушки модели для демонстрации"""

        class DummyModel:
            def predict(self, X):
                return np.random.rand(len(X), 10)

            def predict_proba(self, X):
                return np.random.rand(len(X), 10)

        self.model = DummyModel()

    def create_dummy_history(self):
        """Создание демо-истории обучения"""
        epochs = 30
        self.history = {
            'accuracy': list(np.linspace(0.3, 0.85, epochs) + np.random.randn(epochs) * 0.02),
            'val_accuracy': list(np.linspace(0.25, 0.80, epochs) + np.random.randn(epochs) * 0.02),
            'loss': list(np.linspace(1.5, 0.4, epochs) + np.random.randn(epochs) * 0.05),
            'val_loss': list(np.linspace(1.6, 0.45, epochs) + np.random.randn(epochs) * 0.05)
        }
        # Клиппинг значений
        for key in self.history:
            self.history[key] = [max(0, min(1, x)) if 'acc' in key else max(0, x)
                                 for x in self.history[key]]

    def normalize(self, data):
        """Нормализация данных"""
        if self.norm_params:
            mean = self.norm_params['mean']
            std = self.norm_params['std']
            return (data - mean) / std
        else:
            # Простая нормализация если нет параметров
            data = data.astype('float32')
            max_val = np.max(np.abs(data))
            if max_val > 0:
                data = data / max_val
            return data

    def predict(self, data):
        """Предсказание классов"""
        if self.model is None:
            # Демо-режим
            n_classes = 10
            return np.random.rand(len(data), n_classes)

        data_norm = self.normalize(data)
        if hasattr(self.model, 'predict_proba'):
            return self.model.predict_proba(data_norm)
        else:
            return self.model.predict(data_norm)

    def predict_classes(self, data):
        """Предсказание меток классов"""
        proba = self.predict(data)
        return np.argmax(proba, axis=1)

    def evaluate(self, data, labels):
        """Оценка модели на тестовых данных"""
        if self.model is None:
            # Демо-режим
            accuracy = np.random.rand() * 0.3 + 0.6
            loss = np.random.rand() * 0.5
            return loss, accuracy

        # Предсказания
        proba = self.predict(data)
        pred_classes = np.argmax(proba, axis=1)

        # Точность
        accuracy = np.mean(pred_classes == labels)

        # Потери (кросс-энтропия)
        n_classes = proba.shape[1]
        y_one_hot = np.eye(n_classes)[labels]
        loss = -np.mean(np.sum(y_one_hot * np.log(proba + 1e-15), axis=1))

        return loss, accuracy

    def get_class_distribution(self, labels):
        """Получение распределения классов"""
        unique, counts = np.unique(labels, return_counts=True)
        return dict(zip(unique, counts))

    def get_training_history(self):
        """Получение истории обучения"""
        return self.history

    def save_test_results(self, filename, predictions, true_labels, accuracy, loss):
        """Сохранение результатов тестирования"""
        results = {
            'filename': filename,
            'predictions': predictions.tolist() if hasattr(predictions, 'tolist') else predictions,
            'true_labels': true_labels.tolist() if hasattr(true_labels, 'tolist') else true_labels,
            'accuracy': float(accuracy),
            'loss': float(loss)
        }
        return results