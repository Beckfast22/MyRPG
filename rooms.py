ROOMS = {
    "lunch_area": {
        "background": "rooms/test_school_background.png",
        "player_spawn": (100, 100),
        "objects": [
            {
                "template": "rock",
                "x": 400,
                "y": 240
             },
            {
                "template": "vertical_door",
                "x": 950,
                "y": 420,
                "destination": "crossroad",
                "spawn": (0, 220),
            },
            {
                "template": "health_potion",
                "id": "lunch_health_potion",
                "x": 200,
                "y": 200,
            }
        ],
    },
    "crossroad": {
        "background": "rooms/crossroad.png",
        "player_spawn": (720, 350),
        "objects": [
            {
                "template": "vertical_door",
                "x": -19,
                "y": 240,
                "destination": "lunch_area",
                "spawn": (900, 380),
            },
            {
                "template": "old_note",
                "id": "alvaro_note",
                "x": 500,
                "y": 200,
            },
        ],
    },
}
