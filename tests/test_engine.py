import unittest
from game_of_life.engine import GameOfLife
from game_of_life.presets import PRESETS

class TestGameOfLife(unittest.TestCase):
    def test_initialization(self):
        game = GameOfLife(10, 15)
        self.assertEqual(game.rows, 10)
        self.assertEqual(game.cols, 15)
        self.assertEqual(game.generation, 0)
        self.assertEqual(sum(sum(row) for row in game.grid), 0)

    def test_set_and_get_cell(self):
        game = GameOfLife(5, 5)
        game.set_cell(2, 3, 1)
        self.assertEqual(game.get_cell(2, 3), 1)
        self.assertEqual(game.get_cell(2, 2), 0)
        # Out of bounds should handle gracefully
        game.set_cell(10, 10, 1)
        self.assertEqual(game.get_cell(10, 10), 0)

    def test_clear(self):
        game = GameOfLife(5, 5)
        game.set_cell(2, 3, 1)
        game.step()
        game.clear()
        self.assertEqual(game.generation, 0)
        self.assertEqual(sum(sum(row) for row in game.grid), 0)

    def test_load_pattern(self):
        game = GameOfLife(10, 10)
        game.load_pattern(PRESETS["Glider"], 0, 0)
        self.assertEqual(game.get_cell(0, 1), 1)
        self.assertEqual(game.get_cell(1, 2), 1)
        self.assertEqual(game.get_cell(2, 0), 1)
        self.assertEqual(game.get_cell(2, 1), 1)
        self.assertEqual(game.get_cell(2, 2), 1)

    def test_underpopulation_and_survival(self):
        # A lone cell should die
        game = GameOfLife(3, 3)
        game.set_cell(1, 1, 1)
        game.step()
        self.assertEqual(game.get_cell(1, 1), 0)

        # Cells with 2 or 3 neighbors should survive
        game = GameOfLife(3, 3)
        game.set_cell(1, 1, 1)
        game.set_cell(0, 1, 1)
        game.set_cell(2, 1, 1)
        game.step()
        self.assertEqual(game.get_cell(1, 1), 1)

    def test_overpopulation(self):
        # Cell with > 3 neighbors should die
        game = GameOfLife(3, 3)
        game.set_cell(1, 1, 1)
        game.set_cell(0, 0, 1)
        game.set_cell(0, 1, 1)
        game.set_cell(0, 2, 1)
        game.set_cell(1, 0, 1)
        game.step()
        self.assertEqual(game.get_cell(1, 1), 0)

    def test_reproduction(self):
        # Dead cell with exactly 3 neighbors should become alive
        game = GameOfLife(3, 3)
        game.set_cell(0, 0, 1)
        game.set_cell(0, 1, 1)
        game.set_cell(0, 2, 1)
        self.assertEqual(game.get_cell(1, 1), 0)
        game.step()
        self.assertEqual(game.get_cell(1, 1), 1)

if __name__ == "__main__":
    unittest.main()
