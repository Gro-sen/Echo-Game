import pygame
from src.core import config


class Bullet:
    __slots__ = ("x", "y", "vx", "vy", "alive", "owner")

    def __init__(self):
        self.x = 0.0
        self.y = 0.0
        self.vx = 0.0
        self.vy = 0.0
        self.alive = False
        self.owner = "player"

    def spawn(self, x, y, vx, vy, owner):
        self.x, self.y = x, y
        self.vx, self.vy = vx, vy
        self.owner = owner
        self.alive = True

    def update(self, dt):
        if not self.alive:
            return

        self.x += self.vx * dt
        self.y += self.vy * dt

        # 子弹不进入 HUD 顶部信息区；越界后销毁
        if (
            self.x < -20
            or self.x > config.WIDTH + 20
            or self.y < config.HUD_HEIGHT - 20
            or self.y > config.HEIGHT + 20
        ):
            self.alive = False

    def draw(self, surface):
        if self.alive:
            pygame.draw.circle(surface, config.BULLET_COLOR, (int(self.x), int(self.y)), config.BULLET_RADIUS)


class BulletPool:
    def __init__(self, size=200):
        self.pool = [Bullet() for _ in range(size)]

    def spawn(self, x, y, vx, vy, owner):
        for bullet in self.pool:
            if not bullet.alive:
                bullet.spawn(x, y, vx, vy, owner)
                return

    def update(self, dt):
        for bullet in self.pool:
            bullet.update(dt)

    def draw(self, surface):
        for bullet in self.pool:
            bullet.draw(surface)