import unittest
import sys
import os
import numpy as np

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.model import AlienModel


class TestModel(unittest.TestCase):
    def setUp(self):
        self.model = AlienModel()

    def test_preprocess(self):
        # Создаем тестовые данные
        data = np.random.randn(100, 1000) * 10

        processed = self.model.preprocess(data)

        # Проверка нормализации
        self.assertAlmostEqual(np.max(np.abs(processed)), 1.0, places=5)
        self.assertEqual(processed.shape, data.shape)

    def test_predict_shape(self):
        # Создаем тестовые данные
        data = np.random.randn(10, 1000)

        predictions = self.model.predict(data)

        # Проверка формы выходных данных
        self.assertEqual(len(predictions), 10)

    def test_get_training_history(self):
        history = self.model.get_training_history()

        # Проверка наличия необходимых ключей
        self.assertIn('accuracy', history)
        self.assertIn('val_accuracy', history)
        self.assertIn('loss', history)
        self.assertIn('val_loss', history)


if __name__ == '__main__':
    unittest.main()