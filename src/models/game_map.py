from models.position import Position
from utils.helpers import debug


class Cell:
    def __init__(self, x: int, y: int, is_wall: bool):
        self.position = Position(x, y)
        self.is_wall = is_wall


class GameMap:
    def __init__(self, width: int, height: int):
        self.width = width
        self.height = height
        self.grid: list[list[Cell]] = []

    def add_row(self, row_str: str, y: int) -> None:
        row = [Cell(x, y, ch == "#") for x, ch in enumerate(row_str)]
        self.grid.append(row)
        debug(f"Added row {y}: {row_str}")

    def get_cell(self, x: int, y: int) -> Cell | None:
        if 0 <= x < self.width and 0 <= y < self.height:
            return self.grid[y][x]
        return None

    def is_free(self, x: int, y: int) -> bool:
        cell = self.get_cell(x, y)
        return cell is not None and not cell.is_wall
