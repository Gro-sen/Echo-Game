import random
from src.core import config

ROOM_TEMPLATES = [
    {
        "name": "ring",
        "points": [
            (150, 140), (320, 130), (480, 130), (640, 130), (810, 140),
            (120, 280), (840, 280),
            (150, 430), (320, 450), (480, 460), (640, 450), (810, 430),
        ],
    },
    {
        "name": "lanes",
        "points": [
            (120, 150), (120, 230), (120, 310), (120, 390), (120, 470),
            (840, 150), (840, 230), (840, 310), (840, 390), (840, 470),
        ],
    },
    {
        "name": "cross",
        "points": [
            (480, 150), (480, 220), (480, 380), (480, 460),
            (180, 300), (280, 300), (680, 300), (780, 300),
        ],
    },
    {
        "name": "corners",
        "points": [
            (110, 150), (190, 180), (130, 250),
            (850, 150), (770, 180), (830, 250),
            (110, 470), (190, 440), (130, 370),
            (850, 470), (770, 440), (830, 370),
        ],
    },
    {
        "name": "pincer",
        "points": [
            (220, 160), (360, 160), (500, 160), (640, 160), (780, 160),
            (220, 440), (360, 440), (500, 440), (640, 440), (780, 440),
        ],
    },
]


def _clamp_spawn(x, y):
    x = max(40, min(config.WIDTH - 40, x))
    # 强制刷怪点在 HUD 下方
    y = max(config.HUD_HEIGHT + 40, min(config.HEIGHT - 40, y))
    return x, y


def random_enemy_spawns():
    template = random.choice(ROOM_TEMPLATES)
    points = template["points"]

    min_count = 6
    max_count = min(10, len(points))
    count = random.randint(min_count, max_count)

    chosen = random.sample(points, k=count)
    return [_clamp_spawn(x, y) for x, y in chosen]