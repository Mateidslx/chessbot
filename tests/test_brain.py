import unittest
import chess
from src.brain import VBotBrain

class TestVBotBrain(unittest.TestCase):
    def setUp(self):
        self.brain = VBotBrain(target_elo=2000)
        self.board = chess.Board()

    def test_thinking_time_basic(self):
        # Test that thinking time is within reasonable bounds
        t = self.brain.get_thinking_time(self.board, 1)
        self.assertGreaterEqual(t, 0.2)
        self.assertLessEqual(t, 38.0)

    def test_thinking_time_bullet(self):
        # Test bullet mode speed
        self.brain.game_mode = "Bullet 1 min"
        t = self.brain.get_thinking_time(self.board, 5)
        self.assertLessEqual(t, 2.0) # Should be fast in bullet opening

    def test_complexity_calculation(self):
        # Test complexity increases with more pieces/activity
        c1 = self.brain.calculate_complexity(self.board)
        
        # Add some pieces or move them to increase mobility (though starting pos is already complex)
        # Just check it returns a float
        self.assertIsInstance(c1, float)

    def test_move_selection(self):
        # Mock analysis results
        results = [
            {'move': chess.Move.from_uci('e2e4'), 'score': 50},
            {'move': chess.Move.from_uci('d2d4'), 'score': 40},
            {'move': chess.Move.from_uci('g1f3'), 'score': 30}
        ]
        move = self.brain.select_move(results, self.board)
        self.assertIn(move, [r['move'] for r in results])

if __name__ == '__main__':
    unittest.main()
