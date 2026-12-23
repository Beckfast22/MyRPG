import pygame as pg
from game_objects import GameObject, scale_image


def make_foot_hitbox(image, width_ratio=0.6, height_ratio=0.25, lift=1):
    image_width, image_height = image.get_size()

    hitbox_width = max(1, round(image_width * width_ratio))
    hitbox_height = max(1, round(image_height * height_ratio))
    left = (image_width - hitbox_width) // 2
    top = max(0, image_height - hitbox_height - lift)

    return left, top, hitbox_width, hitbox_height


class Character(GameObject):
    def __init__(
            self,
            image,
            x,
            y,
            hitbox=None,
            solid=True,
            orientation="down",
            orientation_sprites=None,
            walking_sprites=None,
    ):
        orientation_sprites = orientation_sprites or {}
        image = orientation_sprites.get(orientation, image)

        super().__init__(
            image,
            x,
            y,
            hitbox=hitbox,
            solid=solid,
        )

        self.orientation = orientation
        self.orientation_sprites = {
            direction: scale_image(sprite)
            for direction, sprite in orientation_sprites.items()
        }

        self.walking_sprites = {
            direction: [scale_image(frame) for frame in frames]
            for direction, frames, in (walking_sprites or {}).items()
        }
        self.animation_frame = 0
        self.animation_interval = 260 # milliseconds per frame
        self.last_animation_update = pg.time.get_ticks()
        self.was_moving = False

        self.bounds = None
        self.move_remainder_x = 0.0
        self.move_remainder_y = 0.0

    def walk(self, dx, dy, world):
        if dx < 0:
            self.orientation = "left"
        elif dx > 0:
            self.orientation = "right"
        elif dy < 0:
            self.orientation = "up"
        elif dy > 0:
            self.orientation = "down"

        if dx != 0 and dy != 0:
            dx *= 0.9
            dy *= 0.9

        self.move_remainder_x += dx
        self.move_remainder_y += dy

        move_dx = round(self.move_remainder_x)
        move_dy = round(self.move_remainder_y)

        self.move_remainder_x -= move_dx
        self.move_remainder_y -= move_dy

        old_position = self.rect.topleft

        self.move(move_dx, 0)
        if world.has_collision(self):
            self.move(-move_dx, 0)
            self.move_remainder_x = 0.0

        self.move(0, move_dy)
        if world.has_collision(self):
            self.move(0, -move_dy)
            self.move_remainder_y = 0.0

        if self.bounds is not None:
            old_hitbox_pos = self.hitbox.topleft
            self.hitbox.clamp_ip(self.bounds)
            self.rect.move_ip(
                self.hitbox.x - old_hitbox_pos[0],
                self.hitbox.y - old_hitbox_pos[1],
            )

            moving = self.rect.topleft != old_position
            self.update_animation(moving)

    def update_animation(self, moving):
        idle_image = self.orientation_sprites.get(
            self.orientation,
            self.image,
        )
        frames = self.walking_sprites.get(self.orientation, [])

        if not moving or not frames:
            self.animation_frame = 0
            self.was_moving = False
            self.last_animation_update = pg.time.get_ticks()
            self.image = idle_image
            return

        now = pg.time.get_ticks()

        if not self.was_moving:
            self.animation_frame = 0
            self.last_animation_update = now
        elif now - self.last_animation_update >= self.animation_interval:
            self.animation_frame = (
                self.animation_frame + 1
            ) % len(frames)
            self.last_animation_update = now

        self.was_moving = True
        self.image = frames[self.animation_frame]

class Player(Character):
    def __init__(
            self,
            image,
            x,
            y,
            world_size,
            hitbox=None,
            orientation_sprites=None,
            walking_sprites=None,
    ):
        super().__init__(
            image,
            x,
            y,
            hitbox=hitbox,
            orientation_sprites=orientation_sprites,
            walking_sprites=walking_sprites,
        )

        self.speed = 4
        self.bounds = pg.Rect((0, 0), world_size)

        self.max_health = 100
        self.health = self.max_health
        self.inventory = []

    def read_movement_keys(self):
        keys = pg.key.get_pressed()
        dx = 0
        dy = 0

        if keys[pg.K_a] or keys[pg.K_LEFT]:
            dx -= self.speed
        if keys[pg.K_d] or keys[pg.K_RIGHT]:
            dx += self.speed
        if keys[pg.K_w] or keys[pg.K_UP]:
            dy -= self.speed
        if keys[pg.K_s] or keys[pg.K_DOWN]:
            dy += self.speed

        return dx, dy

    def update(self, world):
        dx, dy = self.read_movement_keys()
        self.walk(dx, dy, world)