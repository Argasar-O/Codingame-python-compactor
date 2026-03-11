from models.game_map import GameMap
from models.position import Position
from utils.helpers import debug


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
