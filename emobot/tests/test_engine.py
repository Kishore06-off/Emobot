import unittest
from emobot.core.engine import EmotionEngine

class TestEngine(unittest.TestCase):
    def test_initial_state(self):
        engine = EmotionEngine()
        state = engine.state.to_dict()
        self.assertEqual(state['luminos'], 0.5)

    def test_deltas(self):
        engine = EmotionEngine()
        engine.process_deltas({'luminos': 0.1}, "good")
        self.assertGreater(engine.state.luminos, 0.5)

if __name__ == '__main__':
    unittest.main()