class GameOfLife:
    def __init__(self, rows: int = 20, cols: int = 40):
        self.rows = rows
        self.cols = cols
        self.grid = [[0 for _ in range(cols)] for _ in range(rows)]
        self.generation = 0

    def set_cell(self, row: int, col: int, state: int):
        if 0 <= row < self.rows and 0 <= col < self.cols:
            self.grid[row][col] = 1 if state else 0

    def get_cell(self, row: int, col: int) -> int:
        if 0 <= row < self.rows and 0 <= col < self.cols:
            return self.grid[row][col]
        return 0

    def step(self):
        new_grid = [[0 for _ in range(self.cols)] for _ in range(self.rows)]
        for r in range(self.rows):
            for c in range(self.cols):
                neighbors = self._count_neighbors(r, c)
                current = self.grid[r][c]
                if current == 1:
                    if neighbors < 2 or neighbors > 3:
                        new_grid[r][c] = 0
                    else:
                        new_grid[r][c] = 1
                else:
                    if neighbors == 3:
                        new_grid[r][c] = 1
                    else:
                        new_grid[r][c] = 0
        self.grid = new_grid
        self.generation += 1

    def _count_neighbors(self, r: int, c: int) -> int:
        count = 0
        for dr in [-1, 0, 1]:
            for dc in [-1, 0, 1]:
                if dr == 0 and dc == 0:
                    continue
                nr, nc = r + dr, c + dc
                if 0 <= nr < self.rows and 0 <= nc < self.cols:
                    count += self.grid[nr][nc]
        return count

    def clear(self):
        self.grid = [[0 for _ in range(self.cols)] for _ in range(self.rows)]
        self.generation = 0

    def load_pattern(self, pattern: list, start_row: int, start_col: int):
        for r_idx, row_data in enumerate(pattern):
            for c_idx, val in enumerate(row_data):
                self.set_cell(start_row + r_idx, start_col + c_idx, val)
