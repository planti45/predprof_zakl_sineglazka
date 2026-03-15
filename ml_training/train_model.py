import numpy as np
import pickle
import matplotlib

matplotlib.use('Agg')
import matplotlib.pyplot as plt
import os
import struct
from datetime import datetime


class SimpleNN:
    """Простая нейросеть с нуля"""

    def __init__(self, layers):
        """
        layers: список с количеством нейронов в каждом слое
        например: [1000, 512, 256, 128, 10]
        """
        self.layers = layers
        self.weights = []
        self.biases = []
        self.loss_history = []
        self.accuracy_history = []
        self.val_loss_history = []
        self.val_accuracy_history = []

        # Инициализация весов
        for i in range(len(layers) - 1):
            # Xavier инициализация
            w = np.random.randn(layers[i], layers[i + 1]) * np.sqrt(2.0 / layers[i])
            b = np.zeros((1, layers[i + 1]))
            self.weights.append(w)
            self.biases.append(b)

    def relu(self, x):
        return np.maximum(0, x)

    def relu_derivative(self, x):
        return (x > 0).astype(float)

    def softmax(self, x):
        exp_x = np.exp(x - np.max(x, axis=1, keepdims=True))
        return exp_x / np.sum(exp_x, axis=1, keepdims=True)

    def forward(self, X):
        """Прямой проход"""
        self.activations = [X]
        self.z_values = []

        current = X
        for i in range(len(self.weights) - 1):
            z = np.dot(current, self.weights[i]) + self.biases[i]
            self.z_values.append(z)
            current = self.relu(z)
            self.activations.append(current)

        # Выходной слой (без ReLU)
        z = np.dot(current, self.weights[-1]) + self.biases[-1]
        self.z_values.append(z)
        output = self.softmax(z)
        self.activations.append(output)

        return output

    def cross_entropy_loss(self, y_pred, y_true):
        """Потеря кросс-энтропии"""
        m = y_true.shape[0]
        log_likelihood = -np.log(y_pred[range(m), y_true] + 1e-15)
        return np.mean(log_likelihood)

    def accuracy(self, y_pred, y_true):
        """Точность предсказания"""
        pred_classes = np.argmax(y_pred, axis=1)
        return np.mean(pred_classes == y_true)

    def backward(self, X, y_true, learning_rate=0.01):
        """Обратный проход (Backpropagation)"""
        m = X.shape[0]
        y_one_hot = np.eye(self.layers[-1])[y_true]

        # Градиенты для выходного слоя
        dz = self.activations[-1] - y_one_hot

        for i in range(len(self.weights) - 1, -1, -1):
            # Градиенты для весов и смещений
            dw = np.dot(self.activations[i].T, dz) / m
            db = np.sum(dz, axis=0, keepdims=True) / m

            # Обновление весов
            self.weights[i] -= learning_rate * dw
            self.biases[i] -= learning_rate * db

            if i > 0:
                # Градиент для предыдущего слоя
                da = np.dot(dz, self.weights[i].T)
                dz = da * self.relu_derivative(self.z_values[i - 1])

    def train(self, X_train, y_train, X_val, y_val, epochs=50, batch_size=32, learning_rate=0.01):
        """Обучение модели"""
        n_samples = X_train.shape[0]

        for epoch in range(epochs):
            # Перемешивание данных
            indices = np.random.permutation(n_samples)
            X_shuffled = X_train[indices]
            y_shuffled = y_train[indices]

            epoch_loss = 0
            n_batches = 0

            # Мини-батчи
            for i in range(0, n_samples, batch_size):
                end = min(i + batch_size, n_samples)
                X_batch = X_shuffled[i:end]
                y_batch = y_shuffled[i:end]

                # Прямой проход
                y_pred = self.forward(X_batch)

                # Вычисление потери
                loss = self.cross_entropy_loss(y_pred, y_batch)
                epoch_loss += loss
                n_batches += 1

                # Обратный проход
                self.backward(X_batch, y_batch, learning_rate)

            # Средняя потеря за эпоху
            avg_loss = epoch_loss / n_batches

            # Оценка на обучающей выборке
            train_pred = self.forward(X_train)
            train_acc = self.accuracy(train_pred, y_train)

            # Оценка на валидационной выборке
            val_pred = self.forward(X_val)
            val_loss = self.cross_entropy_loss(val_pred, y_val)
            val_acc = self.accuracy(val_pred, y_val)

            # Сохранение истории
            self.loss_history.append(avg_loss)
            self.accuracy_history.append(train_acc)
            self.val_loss_history.append(val_loss)
            self.val_accuracy_history.append(val_acc)

            print(f"Эпоха {epoch + 1}/{epochs} - "
                  f"loss: {avg_loss:.4f} - accuracy: {train_acc:.4f} - "
                  f"val_loss: {val_loss:.4f} - val_accuracy: {val_acc:.4f}")

            # Ранняя остановка
            if epoch > 10 and val_acc > 0.95:
                print("Достигнута высокая точность, остановка обучения")
                break

    def predict(self, X):
        """Предсказание классов"""
        y_pred = self.forward(X)
        return np.argmax(y_pred, axis=1)

    def predict_proba(self, X):
        """Предсказание вероятностей"""
        return self.forward(X)

    def save(self, filepath):
        """Сохранение модели"""
        model_data = {
            'weights': self.weights,
            'biases': self.biases,
            'layers': self.layers,
            'loss_history': self.loss_history,
            'accuracy_history': self.accuracy_history,
            'val_loss_history': self.val_loss_history,
            'val_accuracy_history': self.val_accuracy_history
        }
        with open(filepath, 'wb') as f:
            pickle.dump(model_data, f)
        print(f"Модель сохранена в {filepath}")

    def load(self, filepath):
        """Загрузка модели"""
        with open(filepath, 'rb') as f:
            model_data = pickle.load(f)
        self.weights = model_data['weights']
        self.biases = model_data['biases']
        self.layers = model_data['layers']
        self.loss_history = model_data['loss_history']
        self.accuracy_history = model_data['accuracy_history']
        self.val_loss_history = model_data['val_loss_history']
        self.val_accuracy_history = model_data['val_accuracy_history']
        print(f"Модель загружена из {filepath}")


def normalize_data(X):
    """Нормализация данных"""
    mean = np.mean(X, axis=0)
    std = np.std(X, axis=0)
    std[std == 0] = 1  # Избегаем деления на ноль
    return (X - mean) / std, mean, std


def load_npz_data(filepath):
    """Загрузка данных из npz файла"""
    try:
        data = np.load(filepath)
        train_x = data['train_x']
        train_y = data['train_y']
        valid_x = data['valid_x']
        valid_y = data['valid_y']
        return train_x, train_y, valid_x, valid_y
    except Exception as e:
        print(f"Ошибка загрузки {filepath}: {e}")
        return None


def create_synthetic_data():
    """Создание синтетических данных для тестирования"""
    np.random.seed(42)
    n_train = 1200
    n_valid = 400
    n_features = 1000
    n_classes = 10

    # Создание данных с некоторой структурой
    train_x = []
    train_y = []

    for class_id in range(n_classes):
        n_samples_class = n_train // n_classes
        # Центр класса
        center = np.random.randn(n_features) * 0.5
        # Данные класса
        class_data = np.random.randn(n_samples_class, n_features) * 0.3 + center
        train_x.append(class_data)
        train_y.extend([class_id] * n_samples_class)

    train_x = np.vstack(train_x)
    train_y = np.array(train_y)

    # Перемешивание
    indices = np.random.permutation(len(train_y))
    train_x = train_x[indices]
    train_y = train_y[indices]

    # Валидационные данные
    valid_x = []
    valid_y = []

    for class_id in range(n_classes):
        n_samples_class = n_valid // n_classes
        center = np.random.randn(n_features) * 0.5
        class_data = np.random.randn(n_samples_class, n_features) * 0.3 + center
        valid_x.append(class_data)
        valid_y.extend([class_id] * n_samples_class)

    valid_x = np.vstack(valid_x)
    valid_y = np.array(valid_y)

    return train_x, train_y, valid_x, valid_y


def main():
    print("=" * 50)
    print("ОБУЧЕНИЕ МОДЕЛИ ДЛЯ КЛАССИФИКАЦИИ СИГНАЛОВ")
    print("=" * 50)

    # Загрузка данных
    data_file = 'alien_signals.npz'
    if os.path.exists(data_file):
        print(f"Загрузка данных из {data_file}...")
        data = load_npz_data(data_file)
        if data:
            train_x, train_y, valid_x, valid_y = data
        else:
            print("Ошибка загрузки, создаем синтетические данные...")
            train_x, train_y, valid_x, valid_y = create_synthetic_data()
    else:
        print(f"Файл {data_file} не найден, создаем синтетические данные...")
        train_x, train_y, valid_x, valid_y = create_synthetic_data()

    print(f"\nРазмер обучающей выборки: {train_x.shape}")
    print(f"Размер валидационной выборки: {valid_x.shape}")
    print(f"Количество классов: {len(np.unique(train_y))}")

    # Нормализация данных
    print("\nНормализация данных...")
    train_x_norm, mean, std = normalize_data(train_x)
    valid_x_norm = (valid_x - mean) / std

    # Создание модели
    input_dim = train_x.shape[1]
    n_classes = len(np.unique(train_y))

    # Архитектура сети
    layers = [input_dim, 512, 256, 128, n_classes]
    model = SimpleNN(layers)

    print(f"\nАрхитектура модели: {layers}")
    print(f"Всего параметров: {sum(l[0] * l[1] + l[1] for l in zip(layers[:-1], layers[1:]))}")

    # Обучение
    print("\n" + "=" * 50)
    print("НАЧАЛО ОБУЧЕНИЯ")
    print("=" * 50)

    model.train(
        X_train=train_x_norm,
        y_train=train_y,
        X_val=valid_x_norm,
        y_val=valid_y,
        epochs=30,
        batch_size=32,
        learning_rate=0.01
    )

    # Сохранение модели
    print("\n" + "=" * 50)
    print("СОХРАНЕНИЕ МОДЕЛИ")
    print("=" * 50)

    model.save('alien_model.pkl')

    # Сохранение параметров нормализации
    norm_params = {'mean': mean, 'std': std}
    with open('norm_params.pkl', 'wb') as f:
        pickle.dump(norm_params, f)

    # Создание графиков
    print("\nСоздание графиков...")

    # График 1: Точность
    plt.figure(figsize=(15, 10))

    plt.subplot(2, 2, 1)
    plt.plot(model.accuracy_history, label='Обучающая выборка', linewidth=2)
    plt.plot(model.val_accuracy_history, label='Валидационная выборка', linewidth=2)
    plt.xlabel('Эпоха')
    plt.ylabel('Точность')
    plt.title('Точность модели от эпох обучения')
    plt.legend()
    plt.grid(True, alpha=0.3)

    # График 2: Потери
    plt.subplot(2, 2, 2)
    plt.plot(model.loss_history, label='Обучающая выборка', linewidth=2)
    plt.plot(model.val_loss_history, label='Валидационная выборка', linewidth=2)
    plt.xlabel('Эпоха')
    plt.ylabel('Потери')
    plt.title('Потери модели от эпох обучения')
    plt.legend()
    plt.grid(True, alpha=0.3)

    # График 3: Распределение классов в обучающей выборке
    plt.subplot(2, 2, 3)
    unique, counts = np.unique(train_y, return_counts=True)
    bars = plt.bar(unique, counts, color='skyblue', edgecolor='navy')
    plt.xlabel('Класс цивилизации')
    plt.ylabel('Количество записей')
    plt.title('Распределение записей в обучающем наборе')
    plt.xticks(unique)
    plt.grid(True, alpha=0.3)

    # Добавление значений
    for bar, count in zip(bars, counts):
        height = bar.get_height()
        plt.text(bar.get_x() + bar.get_width() / 2., height,
                 str(int(count)), ha='center', va='bottom')

    # График 4: Топ-5 классов в валидационной выборке
    plt.subplot(2, 2, 4)
    unique_val, counts_val = np.unique(valid_y, return_counts=True)
    top_5_indices = np.argsort(counts_val)[-5:]
    top_5_classes = unique_val[top_5_indices]
    top_5_counts = counts_val[top_5_indices]

    colors = ['#FF6B6B', '#4ECDC4', '#45B7D1', '#96CEB4', '#FFEAA7']
    bars = plt.bar(range(len(top_5_classes)), top_5_counts, color=colors)
    plt.xlabel('Класс цивилизации')
    plt.ylabel('Количество записей')
    plt.title('Топ-5 классов в валидационном наборе')
    plt.xticks(range(len(top_5_classes)), [f'Класс {c}' for c in top_5_classes])

    for bar, count in zip(bars, top_5_counts):
        height = bar.get_height()
        plt.text(bar.get_x() + bar.get_width() / 2., height,
                 str(int(count)), ha='center', va='bottom')

    plt.tight_layout()
    plt.savefig('training_plots.png', dpi=150)
    print("Графики сохранены в training_plots.png")

    # Итоговая оценка
    print("\n" + "=" * 50)
    print("ИТОГОВАЯ ОЦЕНКА")
    print("=" * 50)

    val_pred = model.predict(valid_x_norm)
    final_accuracy = np.mean(val_pred == valid_y)
    final_loss = model.val_loss_history[-1] if model.val_loss_history else 0

    print(f"Итоговая точность на валидации: {final_accuracy:.2%}")
    print(f"Итоговые потери на валидации: {final_loss:.4f}")

    # Сохранение результатов
    results = {
        'final_accuracy': final_accuracy,
        'final_loss': final_loss,
        'n_classes': n_classes,
        'train_size': len(train_y),
        'valid_size': len(valid_y),
        'history': {
            'accuracy': model.accuracy_history,
            'val_accuracy': model.val_accuracy_history,
            'loss': model.loss_history,
            'val_loss': model.val_loss_history
        }
    }

    with open('training_results.pkl', 'wb') as f:
        pickle.dump(results, f)

    print("\nОбучение завершено успешно!")


if __name__ == "__main__":
    main()