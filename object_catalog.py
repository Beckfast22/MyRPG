OBJECT_CATALOG = {
    "rock": {
        "type": "sprite",
        "image": "objects/rock.png"
    },
    "health_potion": {
        "type": "pickup",
        "image": "items/healthpotion.png",
        "kind": "potion",
        "name": "Health Potion",
        "description": "You should save this for later.",
        "use_effect": {"type": "heal", "amount": 25},
    },
    "old_note": {
        "type": "pickup",
        "image": "items/oldnote.png",
        "kind": "note",
        "name": "Old Note",
        "description": "It seems dirty and water-damaged.",
        "use_effect": {
            "type": "message",
            "text": "Alvaro, is that you?"
                       },
    },
    "vertical_door": {
        "type": "door",
        "image": "doors/verticaldoor.png",
    },
    "horizontal_door": {
        "type": "door",
        "image": "doors/horizontaldoor.png"
    }
}