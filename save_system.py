import json
from pathlib import Path
from game_objects import Player

SAVE_FILE = Path(__file__).resolve().parent / "savegame.json"


def save_game(world, collected_pickups=None, dropped_items=None):
    player = next((obj for obj in world.objects if isinstance(obj, Player)), None)

    if player is None:
        print("Could not save: no player found.")
        return

    save_data = {
        "player_x": player.rect.x,
        "player_y": player.rect.y,
        "show_hitboxes": world.debug.show_hitboxes,
        "room_id": world.room_id,
        "inventory": player.inventory,
        "collected_pickups": sorted(collected_pickups or []),
        "dropped_items": dropped_items or {}
    }

    SAVE_FILE.write_text(json.dumps(save_data, indent=2), encoding="utf-8")
    print("Game saved")


def read_save_data():
    if not SAVE_FILE.exists():
        return None

    try:
        data = json.loads(SAVE_FILE.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        print(f"could not load save: {error}")
        return None

    if not isinstance(data, dict):
        print("Could not load save: expected an object.")
        return None

    return data


def load_game(world, data=None):
    if data is None:
        data = read_save_data()

    if data is None:
        return False

    player = next((obj for obj in world.objects if isinstance(obj, Player)), None)

    if player is None:
        print("Could not load: no player found.")
        return False

    x = data.get("player_x", player.rect.x)
    y = data.get("player_y", player.rect.y)

    if type(x) is not int or type(y) is not int:
        print("Could not load save: player coordinates must be integers.")
        return False

    player.move(x - player.rect.x, y - player.rect.y)

    inventory = data.get("inventory", [])
    if isinstance(inventory, list):
        player.inventory = inventory

    world.debug.show_hitboxes = data.get("show_hitboxes", world.debug.show_hitboxes)

    return True
