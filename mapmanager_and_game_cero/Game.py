from pathlib import Path

from direct.showbase.ShowBase import ShowBase

import mapmanager
import Hero


class Game(ShowBase):
    def __init__(self):
        ShowBase.__init__(self)

        self.land = mapmanager.Mapmanager()
        land_path = Path(__file__).resolve().parent / 'land.txt'
        self.land.loadLand(str(land_path))

        self.camLens.setFov(90)

        start_position = self.land.findHighestEmpty((0, 0, 1))
        self.hero = Hero.Hero(start_position, self.land)


if __name__ == '__main__':
    game = Game()
    game.run()