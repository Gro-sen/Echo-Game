import math
import pygame
from src.core import config


class Player:
    def __init__(self):
        self.x = config.WIDTH * 0.5
        # 初始点放在 HUD 下方，避免出生即压线
        self.y = max(config.HUD_HEIGHT + 40, config.HEIGHT * 0.7)
        self.hp = config.PLAYER_MAX_HP
        self.shoot_timer = 0.0

    def update(self, dt, frame_input, bullet_pool):
        mx, my, shoot, aimx, aimy = frame_input

        self.x += mx * config.PLAYER_SPEED * dt
        self.y += my * config.PLAYER_SPEED * dt

        self.x = max(config.PLAYER_RADIUS, min(config.WIDTH - config.PLAYER_RADIUS, self.x))

        # 玩家不允许进入 HUD 区域
        min_y = config.HUD_HEIGHT + config.PLAYER_RADIUS
        self.y = max(min_y, min(config.HEIGHT - config.PLAYER_RADIUS, self.y))

        self.shoot_timer -= dt
        if shoot and self.shoot_timer <= 0:
            dx, dy = aimx - self.x, aimy - self.y
            length = math.hypot(dx, dy)
            if length > 0.001:
                vx = dx / length * config.BULLET_SPEED
                vy = dy / length * config.BULLET_SPEED
                bullet_pool.spawn(self.x, self.y, vx, vy, "player")
                self.shoot_timer = config.BULLET_COOLDOWN

    def draw(self, surface):
        pygame.draw.circle(surface, config.PLAYER_COLOR, (int(self.x), int(self.y)), config.PLAYER_RADIUS)