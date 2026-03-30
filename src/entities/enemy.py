import math
import pygame
from src.core import config


class Enemy:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.hp = config.ENEMY_HP
        self.alive = True

        # 受击闪白
        self.flash_timer = 0.0
        self._last_hp = self.hp

    def update(self, dt, player):
        if not self.alive:
            return

        if self.hp < self._last_hp:
            self.flash_timer = 0.08
        self._last_hp = self.hp

        if self.flash_timer > 0:
            self.flash_timer = max(0.0, self.flash_timer - dt)

        dx, dy = player.x - self.x, player.y - self.y
        length = math.hypot(dx, dy)
        if length > 0.001:
            self.x += dx / length * config.ENEMY_SPEED * dt
            self.y += dy / length * config.ENEMY_SPEED * dt

        # 敌人不允许进入 HUD 区域
        min_y = config.HUD_HEIGHT + config.ENEMY_RADIUS
        self.y = max(min_y, min(config.HEIGHT - config.ENEMY_RADIUS, self.y))
        self.x = max(config.ENEMY_RADIUS, min(config.WIDTH - config.ENEMY_RADIUS, self.x))

    def draw(self, surface):
        if not self.alive:
            return

        color = config.ENEMY_COLOR
        if self.flash_timer > 0:
            color = (255, 245, 245)

        pygame.draw.circle(surface, color, (int(self.x), int(self.y)), config.ENEMY_RADIUS)