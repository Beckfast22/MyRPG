import pygame as pg

IMAGE_SCALE = 4
OBJECT_TYPES = {}
DEFAULT_HITBOX_TOP_CUT = 7

#pixels = 320x180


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

    def draw(self, screen, camera_offset=(0, 0)):
        camera_x, camera_y = camera_offset
        screen.blit(
            self.image,
            self.rect.move(-camera_x, -camera_y),
        )

    @classmethod
    def from_data(cls, data, assets):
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
    def from_data(cls, data, assets):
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
    def from_data(cls, data, assets):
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
            pickup_id=data.get("pickup_id"),
            drop_id=data.get("drop_id"),
        )


class ObjectFactory:
    def __init__(self, assets):
        self.assets = assets

    def create(self, data):
        object_type = data["type"]

        if object_type not in OBJECT_TYPES:
            raise ValueError(f"Unknown object type: {object_type}")

        object_class = OBJECT_TYPES[object_type]
        return object_class.from_data(
            data,
            self.assets,
        )


class DebugOptions:
    def __init__(self):
        self.show_hitboxes = False


class World:
    def __init__(
            self,
            background,
            room_id,
            bounds_surface=None,
            overlay_surface=None,
    ):
        self.background = scale_image(background)
        self.objects = []
        self.debug = DebugOptions()
        self.room_id = room_id

        self.bounds_mask = None
        self.bounds_overlay = None
        self.foreground_overlay = (
            scale_image(overlay_surface)
            if overlay_surface is not None
            else None
        )
        self._hitbox_masks = {}

        if bounds_surface is not None:
            source_mask = pg.mask.from_threshold(
                bounds_surface,
                (255, 0, 0, 255),
                threshold=(40, 40, 40, 225)
            )
            self.bounds_mask = source_mask.scale(self.background.get_size())
            self.bounds_overlay = scale_image(bounds_surface)

    def update(self):
        for obj in self.objects:
            obj.update(self)

    def has_collision(self, obj):
        if self.bounds_mask is not None:
            hitbox_size = obj.hitbox.size

            if hitbox_size not in self._hitbox_masks:
                self._hitbox_masks[hitbox_size] = pg.mask.Mask(
                    hitbox_size,
                    fill=True,
                )

            hitbox_mask = self._hitbox_masks[hitbox_size]
            collision = self.bounds_mask.overlap(
                hitbox_mask,
                obj.hitbox.topleft,
            )

            if collision is not None:
                return True

        return any(
            other is not obj
            and other.solid
            and obj.hitbox.colliderect(other.hitbox)
            for other in self.objects
        )

    def draw(self, screen, show_hitboxes=False, camera_offset=(0, 0)):
        camera_x, camera_y = camera_offset

        screen.fill("black")
        screen.blit(self.background, (-camera_x, -camera_y))

        for obj in sorted(self.objects, key=lambda obj: obj.hitbox.bottom):
            obj.draw(screen, camera_offset)

        if self.foreground_overlay is not None:
            screen.blit(
                self.foreground_overlay,
                (-camera_x, -camera_y),
            )

        if show_hitboxes:
            if show_hitboxes and self.bounds_overlay is not None:
                screen.blit(
                    self.bounds_overlay,
                    (-camera_x, -camera_y),
                )

            for obj in self.objects:
                screen_hitbox = obj.hitbox.move(-camera_x, -camera_y)
                pg.draw.rect(screen, "red", screen_hitbox, 1)