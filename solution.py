import sys
from typing import Tuple

class Position:
    def __init__(self, x: int, y: int):
        self.x = x
        self.y = y

    def distance_to(self, other: "Position") -> int:
        return abs(self.x - other.x) + abs(self.y - other.y)

    def __repr__(self) -> str:
        return f"({self.x},{self.y})"

def debug(msg: str) -> None:
    print(msg, file=sys.stderr)

def parse_pair(s: str) -> Tuple[int, int]:
    x, y = s.split(",")
    return int(x), int(y)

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

class Game:
    def __init__(self):
        self.width = int(input())
        self.height = int(input())
        self.game_map = GameMap(self.width, self.height)

        for y in range(self.height):
            row = input()
            self.game_map.add_row(row, y)

        debug(f"Map initialized: {self.width}x{self.height}")

    def loop(self):
        while True:
            n = int(input())
            targets: list[Position] = []
            for _ in range(n):
                x, y = map(int, input().split())
                targets.append(Position(x, y))

            if targets:
                closest = min(targets, key=lambda t: t.distance_to(Position(0, 0)))
                debug(f"Closest target: {closest}")
                print(f"{closest.x} {closest.y}")
            else:
                print("0 0")

game = Game()
game.loop()