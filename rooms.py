ROOMS = {
    "lunch_area": {
        "background": "rooms/lunch_area.png",
        "bounds": "rooms/lunch_area_bounds.png",
        "overlay": "rooms/lunch_area_overlay.png",
        "player_spawn": (100, 100),
        "objects": [
            # {
            #     "template": "rock",
            #     "x": 400,
            #     "y": 240,
            #  },
            # {
            #     "template": "vertical_door",
            #     "x": 950,
            #     "y": 420,
            #     "destination": "crossroad",
            #     "spawn": (0, 220),
            # },
            {
                "template": "health_potion",
                "pickup_id": "lunch_health_potion1",
                "x": 200,
                "y": 200,
            },
        ],
    },
    "crossroad": {
        "background": "rooms/crossroad.png",
        "player_spawn": (720, 350),
        "objects": [
            # {
            #     "template": "vertical_door",
            #     "x": -19,
            #     "y": 240,
            #     "destination": "lunch_area",
            #     "spawn": (900, 380),
            # },
            # {
            #     "template": "old_note",
            #     "pickup_id": "alvaro_note1",
            #     "x": 500,
            #     "y": 200,
            # },
        ],
    },
}
