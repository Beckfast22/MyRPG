from pathlib import Path
import pygame as pg
from save_system import load_player_state, save_game, read_save_data
from ui import UIManager, InventoryScreen
from rooms import ROOMS
from game_objects import ObjectFactory, World, Doorway, ItemPickup
from object_catalog import OBJECT_CATALOG
from uuid import uuid4
from character_catalog import CHARACTERS
from settings import PLAYER_CHARACTER
from characters import Player, make_foot_hitbox

WINDOW_WIDTH = 1280
WINDOW_HEIGHT = 720
GAME_NAME = "Lincoln's RPG"
ASSETS = Path(__file__).resolve().parent / "assets"
STARTING_ROOM = "lunch_area"
# Lunch area = 890x880

# pixels = 320x180
# scale factor = 4
# main character height = 26 pixels


class Game:
    def __init__(self):
        self.screen = pg.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
        pg.display.set_caption(GAME_NAME)
        self.clock = pg.time.Clock()

        self.object_factory = ObjectFactory(ASSETS)

        saved_data = read_save_data()
        room_id = saved_data.get("room_id", STARTING_ROOM) if saved_data else STARTING_ROOM

        if room_id not in ROOMS:
            room_id = STARTING_ROOM
            saved_data = None

        self.collected_pickups = set(
            saved_data.get("collected_pickups", [])
        ) if saved_data else set()

        self.dropped_items = (
            saved_data.get("dropped_items", {})
            if saved_data else {}
        )

        self.world = self._create_world(room_id)
        load_player_state(self.world, saved_data)

        self.ui = UIManager()
        self.running = True

    def _create_world(self, room_id, player_position=None):
        if room_id not in ROOMS:
            raise ValueError(f"Unknown room ID: {room_id}")

        room_data = ROOMS[room_id]

        background = pg.image.load(
            str(ASSETS / room_data["background"])
        ).convert()

        bounds_surface = None
        bounds_path = room_data.get("bounds")

        if bounds_path is not None:
            bounds_surface = pg.image.load(
                str(ASSETS / bounds_path)
            ).convert_alpha()

            if bounds_surface.get_size() != background.get_size():
                raise ValueError(
                    f"Bounds image for {room_id} must match the background size."
                )

        overlay_surface = None
        overlay_path = room_data.get("overlay")

        if overlay_path is not None:
            overlay_surface = pg.image.load(
                str(ASSETS / overlay_path)
            ).convert_alpha()

            if overlay_surface.get_size() != background.get_size():
                raise ValueError(
                    f"Overlay image for {room_id} must match the background size."
                )

        world = World(
            background,
            room_id,
            bounds_surface,
            overlay_surface
        )
        world_size = world.background.get_size()

        for placement in room_data["objects"]:
            template_name = placement["template"]
            object_data = OBJECT_CATALOG[template_name].copy()

            object_data.update({
                key: value
                for key, value in placement.items()
                if key != "template"
            })

            object_data["item_id"] = template_name
            pickup_id = object_data.get("pickup_id")

            if object_data.get("type") == "pickup" and pickup_id in self.collected_pickups:
                continue

            world.objects.append(self.object_factory.create(object_data))

        for dropped in self.dropped_items.get(room_id, []):
            item_id = dropped["item_id"]
            object_data = OBJECT_CATALOG[item_id].copy()

            object_data.update({
                "item_id": item_id,
                "x": dropped["x"],
                "y": dropped["y"],
                "drop_id": dropped["drop_id"]
            })

            world.objects.append(self.object_factory.create(object_data))

        spawn = player_position or room_data["player_spawn"]
        world.objects.append(self.create_player(*spawn, world_size))
        return world

    def create_player(self, x, y, world_size):
        character_data = CHARACTERS[PLAYER_CHARACTER]

        sprites = {
            direction: pg.image.load(
                str(ASSETS / image_path)
            ).convert_alpha()
            for direction, image_path in character_data["sprites"].items()
        }

        walking_sprites = {
            direction: [
                pg.image.load(
                    str(ASSETS / image_path)
                ).convert_alpha()
                for image_path in image_paths
            ]
            for direction, image_paths
            in character_data.get("walk_sprites", {}).items()
        }

        image = sprites["down"]

        return Player(
            image,
            x,
            y,
            world_size,
            hitbox=make_foot_hitbox(image),
            orientation_sprites=sprites,
            walking_sprites=walking_sprites,
        )

    def run(self):
        while self.running:
            self.clock.tick(60)
            self._handle_events()
            self._update()
            self._draw()

    def _handle_events(self):
        for event in pg.event.get():
            if event.type == pg.QUIT:
                self.running = False

            elif event.type == pg.KEYDOWN and event.key == pg.K_h:
                self.world.debug.show_hitboxes = not self.world.debug.show_hitboxes

            elif (
                event.type == pg.KEYDOWN
                and event.key == pg. K_e
                and self.ui.active_screen is None
            ):
                player = next(
                    obj for obj in self.world.objects
                    if isinstance(obj, Player)
                )
                self.ui.active_screen = InventoryScreen(player)

            else:
                action = self.ui.handle_events(event)

                if isinstance(action, tuple):
                    action_name, item_index = action

                    if action_name == "Use":
                        message = self._use_item(item_index)

                        if message is not None:
                            self.ui.active_screen.message = message

                    elif action_name == "Drop":
                        self._drop_inventory_item(item_index)

                elif action == "Save Game":
                    save_game(
                        self.world,
                        self.collected_pickups,
                        self.dropped_items,
                              )

                elif action == "Quit":
                    self.running = False

    def _use_item(self, item_index):
        player = next(
            obj for obj in self.world.objects
            if isinstance(obj, Player)
        )

        if not 0 <= item_index < len(player.inventory):
            return

        item = player.inventory[item_index]
        item_id = item.get("item_id")

        if item_id not in OBJECT_CATALOG:
            return

        effect = OBJECT_CATALOG[item_id].get("use_effect")
        if effect is None:
            return

        if effect["type"] == "heal":
            player.health = min(
                player.max_health,
                player.health + effect["amount"],
            )
            player.inventory.pop(item_index)

    def _drop_inventory_item(self, item_index):
        player = next(
            obj for obj in self.world.objects
            if isinstance(obj, Player)
        )

        if not 0 <= item_index < len(player.inventory):
            return

        item = player.inventory[item_index]
        item_id = item.get("item_id")

        if item_id not in OBJECT_CATALOG:
            return

        drop_id = str(uuid4())
        x = player.hitbox.centerx - 24
        y = player.hitbox.bottom

        drop_data = OBJECT_CATALOG[item_id].copy()
        drop_data.update({
            "item_id": item_id,
            "drop_id": drop_id,
            "x": x,
            "y": y,
        })

        dropped_pickup = self.object_factory.create(drop_data)
        self.world.objects.append(dropped_pickup)

        self.dropped_items.setdefault(self.world.room_id, []).append({
            "drop_id": drop_id,
            "item_id": item_id,
            "x": x,
            "y": y,
        })

        player.inventory.pop(item_index)

    def _update(self):
        if self.ui.blocks_gameplay:
            return

        self.world.update()

        player = next(
            (obj for obj in self.world.objects if isinstance(obj, Player)),
            None
        )
        if player is None:
            return

        for obj in self.world.objects[:]:
            if (
                isinstance(obj, Doorway)
                and not obj.locked
                and player.hitbox.colliderect(obj.hitbox)
            ):
                self._change_room(obj.destination_room, obj.spawn_position)
                break
            if (
                isinstance(obj, ItemPickup)
                and player.hitbox.colliderect(obj.hitbox)
            ):
                player.inventory.append(obj.item.copy())

                if obj.pickup_id is not None:
                    self.collected_pickups.add(obj.pickup_id)

                if obj.drop_id is not None:
                    room_drops = self.dropped_items.get(self.world.room_id, [])
                    remaining_drops = [
                        drop for drop in room_drops
                        if drop["drop_id"] != obj.drop_id
                    ]

                    if remaining_drops:
                        self.dropped_items[self.world.room_id] = remaining_drops
                    else:
                        self.dropped_items.pop(self.world.room_id, None)

                self.world.objects.remove(obj)

    def _change_room(self, room_id, spawn_position):
        show_hitboxes = self.world.debug.show_hitboxes

        old_player = next(
            obj for obj in self.world.objects
            if isinstance(obj, Player)
        )
        self.world = self._create_world(room_id)

        new_player = next(
            obj for obj in self.world.objects
            if isinstance(obj, Player)
        )

        new_player.inventory = old_player.inventory
        self.world.debug.show_hitboxes = show_hitboxes

        player = next(obj for obj in self.world.objects if isinstance(obj, Player))
        player.move(
            spawn_position[0] - player.rect.x,
            spawn_position[1] - player.rect.y
        )

    def _get_camera_offset(self, player):
        room_width, room_height = self.world.background.get_size()

        camera_x = player.rect.centerx - WINDOW_WIDTH // 2
        camera_y = player.rect.centery - WINDOW_HEIGHT // 2

        camera_x = max(0, min(camera_x, room_width - WINDOW_WIDTH))
        camera_y = max(0, min(camera_y, room_height - WINDOW_HEIGHT))

        return camera_x, camera_y

    def _draw(self):
        player = next(
            obj for obj in self.world.objects
            if isinstance(obj, Player)
        )

        camera_offset = self._get_camera_offset(player)

        self.world.draw(
            self.screen,
            self.world.debug.show_hitboxes,
            camera_offset,
        )
        self.ui.draw(self.screen)
        pg.display.flip()
