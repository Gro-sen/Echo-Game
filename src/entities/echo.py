import math
import pygame
from src.core import config


class Echo:
    def __init__(self, x, y, replay_frames):
        self.x = x
        self.y = y
        self.replay_frames = replay_frames
        self.frame_index = 0
        self.life = config.ECHO_DURATION_SECONDS
        self.shoot_timer = 0.0
        self.alive = True

    def update(self, dt, bullet_pool):
        if not self.alive:
            return

        self.life -= dt
        if self.life <= 0 or self.frame_index >= len(self.replay_frames):
            self.alive = False
            return

        mx, my, shoot, aimx, aimy = self.replay_frames[self.frame_index]
        self.frame_index += 1

        self.x += mx * config.PLAYER_SPEED * dt
        self.y += my * config.PLAYER_SPEED * dt
        self.x = max(config.PLAYER_RADIUS, min(config.WIDTH - config.PLAYER_RADIUS, self.x))
        self.y = max(config.PLAYER_RADIUS, min(config.HEIGHT - config.PLAYER_RADIUS, self.y))

        self.shoot_timer -= dt
        if shoot and self.shoot_timer <= 0:
            dx, dy = aimx - self.x, aimy - self.y
            length = math.hypot(dx, dy)
            if length > 0.001:
                vx = dx / length * config.BULLET_SPEED
                vy = dy / length * config.BULLET_SPEED
                bullet_pool.spawn(self.x, self.y, vx, vy, "echo")
                self.shoot_timer = config.BULLET_COOLDOWN

    def draw(self, surface):
        if self.alive:
            pygame.draw.circle(surface, config.ECHO_COLOR, (int(self.x), int(self.y)), config.PLAYER_RADIUS, width=2)