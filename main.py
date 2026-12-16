import pygame as pg
from game import Game


def main():
    pg.init()

    try:
        game = Game()
        game.run()

    finally:
        pg.quit()


if __name__ == "__main__":
    main()