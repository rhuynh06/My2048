import unittest

import numpy as np
from fastapi.testclient import TestClient

from backend.main import app


class HintTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)
        self.addCleanup(self.client.close)

    def hint(self, board):
        response = self.client.post("/hint", json={"grid": board.tolist()})
        self.assertEqual(response.status_code, 200)
        return response.json()

    def test_browser_keys_on_all_sizes(self):
        for size in (3, 4, 5):
            board = np.fromfunction(lambda r, c: 2 ** (r + c + 1), (size, size), dtype=int)
            board[:, 0] = 0
            for turns, key in enumerate("asdw"):
                with self.subTest(size=size, key=key):
                    self.assertEqual(self.hint(np.rot90(board, turns)), {"move": key})

    def test_spawn_locations_beyond_first_six_change_best_move(self):
        # At depth one the first six locations favor right, all locations favor left.
        board = np.array([[2, 0, 8, 8], [0, 0, 0, 0], [2, 0, 0, 0], [8, 2, 2, 0]])
        self.assertEqual(self.hint(board), {"move": "a"})

    def test_no_legal_move(self):
        self.assertEqual(self.hint(np.array([[2, 4, 2], [4, 2, 4], [2, 4, 2]])), {"move": None})

    def test_invalid_grids(self):
        for grid in ([], [[2]], [[0, 0], [0], [0]], [[0] * 6] * 6,
                     *([[0, 0, value]] * 3 for value in (-2, 1, 3, True, 2**63))):
            with self.subTest(grid=grid):
                self.assertEqual(self.client.post("/hint", json={"grid": grid}).status_code, 422)
