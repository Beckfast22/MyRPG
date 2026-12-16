IMAGE_SCALE = 4
OBJECT_TYPES = {}
DEFAULT_HITBOX_TOP_CUT = 7

#pixels = 240x135

from pathlib import Path
import pygame as pg
from ui import UIManager
from rooms import ROOMS

WINDOW_WIDTH = 960
WINDOW_HEIGHT = 540
GAME_NAME = "Lincoln's RPG"
ASSETS = Path(__file__).resolve().parent / "assets"
STARTING_ROOM = "lunch_area"
#pixels = 240x135


def scale_image(image):
    width, height = image.get_size()
    new_size = (width * IMAGE_SCALE, height * IMAGE_SCALE)
    return pg.transform.scale(image, new_size)


def register_object(cls):
    OBJECT_TYPES[cls.type_name] = cls
    return cls


@register_object
class GameObject:
    type_name = "sprite"

    def __init__(self, image, x, y, hitbox=None, solid=True):
        self.image = scale_image(image)
        self.rect = self.image.get_rect(topleft=(x, y))

        # hitbox is (left, top, width, height) in the sprite's original pixels
        if hitbox is None:
            source_width, source_height = image.get_size()
            inset_x = 1
            inset_y = 1

            top_cut = min(
                DEFAULT_HITBOX_TOP_CUT,
                source_height - 2 * inset_y - 1,
            )

            self.hitbox = pg.Rect(
                x + inset_x * IMAGE_SCALE,
                y + (inset_y + top_cut) * IMAGE_SCALE,
                (source_width - 2 * inset_x) * IMAGE_SCALE,
                (source_height - 2 * inset_y - top_cut) *
                IMAGE_SCALE,
            )

        else:
            left, top, width, height = hitbox
            self.hitbox = pg.Rect(
                x + left * IMAGE_SCALE,
                y + top * IMAGE_SCALE,
                width * IMAGE_SCALE,
                height * IMAGE_SCALE
            )

        self.solid = solid

    def move(self, dx, dy):
        self.rect.move_ip(dx, dy)
        self.hitbox.move_ip(dx, dy)

    def update(self, world):
        pass

    def draw(self, screen):
        screen.blit(self.image, self.rect)

    @classmethod
    def from_data(cls, data, assets, screen_size):
        image = pg.image.load(
            str(assets / data["image"])
        ).convert_alpha()

        return cls(
            image,
            data["x"],
            data["y"],
            hitbox=data.get("hitbox"),
            solid=data.get("solid", True),
        )


@register_object
class Doorway(GameObject):
    type_name = "door"
    def __init__(self, image, x, y, destination_room, spawn_position, locked=False):
        width, height = image.get_size()
        super().__init__(
            image,
            x,
            y,
            hitbox=(0, 0, width, height),
            solid=False,
        )
        self.destination_room = destination_room
        self.spawn_position = spawn_position
        self.locked = locked

    @classmethod
    def from_data(cls, data, assets, screen_size):
        image = pg.image.load(
            str(assets / data["image"])
        ).convert_alpha()

        return cls(
            image,
            data["x"],
            data["y"],
            data["destination"],
            tuple(data["spawn"]),
            locked=data.get("locked", False),
        )


@register_object
class ItemPickup(GameObject):
    type_name = "pickup"

    def __init__(self, image, x, y, item, pickup_id=None, drop_id=None):
        super().__init__(
            image,
            x,
            y,
            hitbox=(0, 0, 12, 12),
            solid=False,
        )
        self.item = item
        self.pickup_id = pickup_id
        self.drop_id = drop_id

    @classmethod
    def from_data(cls, data, assets, screen_size):
        image = pg.image.load(
            str(assets / data["image"])
        ).convert_alpha()

        item = {
            "item_id": data["item_id"],
            "name": data["name"],
            "description": data["description"],
            "kind": data["kind"],
            "use_effect": data.get("use_effect", {})
        }

        return cls(
            image,
            data["x"],
            data["y"],
            item,
            pickup_id=data.get("id"),
            drop_id=data.get("drop_id"),
        )


class ObjectFactory:
    def __init__(self, assets, screen_size):
        self.assets = assets
        self.screen_size = screen_size

    def create(self, data):
        object_type = data["type"]

        if object_type not in OBJECT_TYPES:
            raise ValueError(f"Unknown object type: {object_type}")

        object_class = OBJECT_TYPES[object_type]
        return object_class.from_data(
            data,
            self.assets,
            self.screen_size
        )


class DebugOptions:
    def __init__(self):
        self.show_hitboxes = False


class World:
    def __init__(self, background, room_id):
        self.background = scale_image(background)
        self.objects = []
        self.debug = DebugOptions()
        self.room_id = room_id

    def update(self):
        for obj in self.objects:
            obj.update(self)

    def has_collision(self, obj):
        return any(other is not obj
            and other.solid
            and obj.hitbox.colliderect(other.hitbox)
            for other in self.objects
        )

    def draw(self, screen, show_hitboxes=False):
        screen.blit(self.background, (0, 0))

        for obj in sorted(self.objects, key=lambda obj:
        obj.hitbox.bottom):
            obj.draw(screen)
            if show_hitboxes:
                pg.draw.rect(screen, "red", obj.hitbox, 1)


class Player(GameObject):
    def __init__(self, image, x, y, screen_size, hitbox=None):
        super().__init__(image, x, y, hitbox=hitbox)
        self.speed = 4
        self.bounds = pg.Rect((0, 0), screen_size)
        self.move_remainder_x = 0.0
        self.move_remainder_y = 0.0

        self.max_health = 100
        self.health = self.max_health
        self.inventory = []

    def update(self, world):
        keys = pg.key.get_pressed()
        dx = 0
        dy = 0

        if keys[pg.K_a]:
            dx -= self.speed
        if keys[pg.K_d]:
            dx += self.speed
        if keys[pg.K_w]:
            dy -= self.speed
        if keys[pg.K_s]:
            dy += self.speed

        if dx != 0 and dy != 0:
            dx *= 0.9
            dy *= 0.9

        self.move_remainder_x += dx
        self.move_remainder_y += dy

        move_dx = round(self.move_remainder_x)
        move_dy = round(self.move_remainder_y)

        self.move_remainder_x -= move_dx
        self.move_remainder_y -= move_dy

        # move one axis at a time to allow sliding with collisions
        self.move(move_dx, 0)
        if world.has_collision(self):
            self.move(-move_dx, 0)
            self.move_remainder_x = 0.0

        self.move(0, move_dy)
        if world.has_collision(self):
            self.move(0, -move_dy)
            self.move_remainder_y = 0.0

        # keep the hitbox inside the window and move image with it
        old_hitbox_pos = self.hitbox.topleft
        self.hitbox.clamp_ip(self.bounds)
        self.rect.move_ip(
            self.hitbox.x - old_hitbox_pos[0],
            self.hitbox.y - old_hitbox_pos[1],
        )
