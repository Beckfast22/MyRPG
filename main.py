import pygame as pg
from game import Game

#drawing resolution: 320x180
#scale factor: 4x
#window size: 1280x720


def main():
    pg.init()

    try:
        game = Game()
        game.run()

    finally:
        pg.quit()


if __name__ == "__main__":
    main()