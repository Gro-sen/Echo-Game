import ctypes
import math
import random
import sys
from pathlib import Path

import pygame

from src.core import config
from src.data.rooms import random_enemy_spawns
from src.entities.bullet import BulletPool
from src.entities.echo import Echo
from src.entities.enemy import Enemy
from src.entities.player import Player
from src.systems.input_recorder import InputRecorder
from src.ui.hud import HUD


def circles_collide(x1, y1, r1, x2, y2, r2):
    dx = x1 - x2
    dy = y1 - y2
    return dx * dx + dy * dy <= (r1 + r2) * (r1 + r2)


class Game:
    STATE_MENU = "menu"
    STATE_RULES = "rules"
    STATE_SETTINGS = "settings"
    STATE_PLAYING = "playing"
    STATE_UPGRADE = "upgrade"

    def __init__(self):
        self.fullscreen = False
        self.window_size = (config.WIDTH, config.HEIGHT)
        self.screen = None
        self._apply_display_mode()
        pygame.display.set_caption("回声原型")
        self.clock = pygame.time.Clock()
        self.hud = HUD()

        self.title_font = self._load_cjk_font(72)
        self.subtitle_font = self._load_cjk_font(36)
        self.small_font = self._load_cjk_font(24)

        self.player = None
        self.bullets = None
        self.enemies = []
        self.echoes = []
        self.recorder = None
        self.echo_cd = 0.0
        self.game_over = False
        self.paused = False

        self.hit_stop_timer = 0.0
        self.shake_timer = 0.0
        self.shake_power = 0.0
        self.particles = []

        self.wave = 1
        self.kills = 0
        self.base_enemy_speed = config.ENEMY_SPEED

        # 升级系统基础值，用于重开重置
        self.base_bullet_cooldown = config.BULLET_COOLDOWN
        self.base_echo_cooldown = config.ECHO_COOLDOWN_SECONDS
        self.base_player_max_hp = config.PLAYER_MAX_HP

        # 三选一强化状态
        self.upgrade_options = []
        self.upgrade_index = 0
        self.pending_next_wave = False

        self.upgrade_confirm_stage = 0      # 0=未预选, 1=已预选待确认
        self.upgrade_confirm_index = -1
        self.upgrade_confirm_timeout_ms = 1800
        self.upgrade_confirm_deadline = 0

        self.state = self.STATE_MENU
        self.menu_items = ["开始游戏", "游戏规则", "设置", "退出游戏"]
        self.menu_index = 0

        self.pause_items = ["继续游戏", "重新开始", "回到主菜单"]
        self.pause_index = 0

        self.gameover_items = ["重新开始", "回到主菜单"]
        self.gameover_index = 0

        self.auto_switch_input = True
        self.settings_items = []
        self.settings_index = 0
        self._refresh_settings_items()

        if self.auto_switch_input:
            self.try_switch_to_english_layout()
        self.reset()

    def _load_cjk_font(self, size):
        candidates = [
            Path("assets/fonts/NotoSansSC-Regular.otf"),
            Path("C:/Windows/Fonts/msyh.ttc"),
            Path("C:/Windows/Fonts/msyhbd.ttc"),
            Path("C:/Windows/Fonts/simhei.ttf"),
            Path("C:/Windows/Fonts/simsun.ttc"),
            Path("C:/Windows/Fonts/Deng.ttf"),
        ]
        for p in candidates:
            if p.exists():
                return pygame.font.Font(str(p), size)
        return pygame.font.Font(None, size)

    def _apply_display_mode(self):
        if self.fullscreen:
            # 逻辑分辨率保持 960x540，交给 SDL 自动拉伸到全屏
            flags = pygame.FULLSCREEN | pygame.SCALED
            self.screen = pygame.display.set_mode(self.window_size, flags)
        else:
            self.screen = pygame.display.set_mode(self.window_size)

    def toggle_fullscreen(self):
        self.fullscreen = not self.fullscreen
        self._apply_display_mode()

    def _refresh_settings_items(self):
        status = "开" if self.auto_switch_input else "关"
        self.settings_items = [f"自动切换英文输入: {status}", "返回"]

    def try_switch_to_english_layout(self):
        if sys.platform != "win32":
            return
        try:
            hkl = ctypes.windll.user32.LoadKeyboardLayoutW("00000409", 1)
            ctypes.windll.user32.ActivateKeyboardLayout(hkl, 0)
        except Exception:
            pass

    def reset(self):
        # 还原基础数值，避免上一局强化残留
        config.BULLET_COOLDOWN = self.base_bullet_cooldown
        config.ECHO_COOLDOWN_SECONDS = self.base_echo_cooldown
        config.PLAYER_MAX_HP = self.base_player_max_hp

        self.player = Player()
        self.bullets = BulletPool()
        self.echoes = []
        self.recorder = InputRecorder(max_frames=int(config.ECHO_RECORD_SECONDS * config.FPS))
        self.echo_cd = 0.0
        self.paused = False
        self.game_over = False
        self.pause_index = 0
        self.gameover_index = 0
        self.hit_stop_timer = 0.0
        self.shake_timer = 0.0
        self.shake_power = 0.0
        self.particles = []
        self.wave = 1
        self.kills = 0

        self.upgrade_options = []
        self.upgrade_index = 0
        self.pending_next_wave = False
        self.upgrade_confirm_stage = 0
        self.upgrade_confirm_index = -1
        self.upgrade_confirm_deadline = 0

        self.spawn_wave(self.wave)

    def roll_upgrade_options(self):
        # 每次固定三选一，便于玩家建立预期
        self.upgrade_options = [
            {"id": "fire_rate", "name": "射速强化", "desc": "射击间隔 -12%"},
            {"id": "hp_up", "name": "生命强化", "desc": "最大生命 +1，并回复1点"},
            {"id": "echo_cd", "name": "回声强化", "desc": "回声冷却 -15%"},
        ]
        self.upgrade_index = 0

    def apply_upgrade(self, upgrade_id):
        if upgrade_id == "fire_rate":
            config.BULLET_COOLDOWN = max(0.06, config.BULLET_COOLDOWN * 0.88)

        elif upgrade_id == "hp_up":
            config.PLAYER_MAX_HP += 1
            self.player.hp = min(config.PLAYER_MAX_HP, self.player.hp + 1)

        elif upgrade_id == "echo_cd":
            config.ECHO_COOLDOWN_SECONDS = max(2.0, config.ECHO_COOLDOWN_SECONDS * 0.85)

    def spawn_wave(self, wave_index):
        speed_scale = 1.0 + min(0.8, (wave_index - 1) * 0.06)
        config.ENEMY_SPEED = self.base_enemy_speed * speed_scale

        target_count = min(12, 5 + (wave_index - 1) // 2)
        points = random_enemy_spawns()

        # 避免开局或新波次敌人与玩家重合
        safe_radius = 150
        px, py = self.player.x, self.player.y

        def far_from_player(pos):
            dx = pos[0] - px
            dy = pos[1] - py
            return dx * dx + dy * dy >= safe_radius * safe_radius

        points = [p for p in points if far_from_player(p)]

        while len(points) < target_count:
            nx = random.randint(40, config.WIDTH - 40)
            ny = random.randint(config.HUD_HEIGHT + 40, config.HEIGHT - 40)
            if far_from_player((nx, ny)):
                points.append((nx, ny))

        selected = points[:target_count]
        self.enemies = [Enemy(x, y) for x, y in selected]

        hp_bonus = (wave_index - 1) // 3
        for enemy in self.enemies:
            enemy.hp += hp_bonus
            enemy._last_hp = enemy.hp

    def add_shake(self, power, duration):
        self.shake_power = max(self.shake_power, power)
        self.shake_timer = max(self.shake_timer, duration)

    def get_shake_offset(self):
        if self.shake_timer <= 0:
            return 0, 0
        ratio = max(0.0, min(1.0, self.shake_timer / max(0.001, config.SHAKE_DECAY_BASE)))
        amp = self.shake_power * ratio
        ox = random.uniform(-amp, amp)
        oy = random.uniform(-amp, amp)
        return int(ox), int(oy)

    def draw_background(self, surface):
        top = config.BG_TOP_COLOR
        bottom = config.BG_BOTTOM_COLOR
        h = config.HEIGHT
        for y in range(h):
            t = y / max(1, h - 1)
            r = int(top[0] * (1 - t) + bottom[0] * t)
            g = int(top[1] * (1 - t) + bottom[1] * t)
            b = int(top[2] * (1 - t) + bottom[2] * t)
            pygame.draw.line(surface, (r, g, b), (0, y), (config.WIDTH, y))

    def draw_menu(self):
        self.draw_background(self.screen)

        title = self.title_font.render("回声原型", True, (140, 220, 255))
        self.screen.blit(title, (config.WIDTH // 2 - title.get_width() // 2, 100))

        for i, item in enumerate(self.menu_items):
            selected = i == self.menu_index
            color = (255, 230, 160) if selected else (220, 220, 220)
            text = self.subtitle_font.render(item, True, color)
            y = 220 + i * 56
            self.screen.blit(text, (config.WIDTH // 2 - text.get_width() // 2, y))

        tip = self.small_font.render("方向键选择", True, (180, 190, 210))
        self.screen.blit(tip, (config.WIDTH // 2 - tip.get_width() // 2, 480))
        pygame.display.flip()

    def draw_rules(self):
        self.draw_background(self.screen)

        title = self.subtitle_font.render("游戏规则", True, (230, 230, 230))
        self.screen.blit(title, (config.WIDTH // 2 - title.get_width() // 2, 80))

        lines = [
            "1. 消灭每波敌人，波次会逐步提升。",
            "2. 鼠标左键射击，空格释放回声分身。",
            "3. 回声会重放你最近3秒的操作。",
            "4. 敌人碰到你会扣血，生命归零则失败。",
            "5. ESC 可暂停，R 在失败后重开。",
            "6. 每3波可进行一次三选一强化。",
        ]
        for i, line in enumerate(lines):
            text = self.small_font.render(line, True, (210, 220, 235))
            self.screen.blit(text, (120, 160 + i * 42))

        tip = self.small_font.render("按 ESC 返回菜单", True, (180, 190, 210))
        self.screen.blit(tip, (config.WIDTH // 2 - tip.get_width() // 2, 500))
        pygame.display.flip()

    def draw_settings(self):
        self.draw_background(self.screen)

        title = self.subtitle_font.render("设置", True, (230, 230, 230))
        self.screen.blit(title, (config.WIDTH // 2 - title.get_width() // 2, 90))

        for i, item in enumerate(self.settings_items):
            selected = i == self.settings_index
            color = (255, 230, 160) if selected else (220, 220, 220)
            text = self.small_font.render(item, True, color)
            y = 220 + i * 56
            self.screen.blit(text, (config.WIDTH // 2 - text.get_width() // 2, y))

        tip = self.small_font.render("方向键选择  回车确认  ESC返回", True, (180, 190, 210))
        self.screen.blit(tip, (config.WIDTH // 2 - tip.get_width() // 2, 500))
        pygame.display.flip()

    def draw_upgrade_select(self):
        self.draw_background(self.screen)

        title = self.subtitle_font.render("强化选择：三选一", True, (240, 240, 240))
        tip = self.small_font.render("左右切换，空格预选后再按空格确认", True, (190, 200, 220))
        self.screen.blit(title, (config.WIDTH // 2 - title.get_width() // 2, 70))
        self.screen.blit(tip, (config.WIDTH // 2 - tip.get_width() // 2, 112))

        card_w, card_h = 240, 180
        gap = 24
        start_x = (config.WIDTH - (card_w * 3 + gap * 2)) // 2
        y = 180

        for i, opt in enumerate(self.upgrade_options):
            x = start_x + i * (card_w + gap)
            rect = pygame.Rect(x, y, card_w, card_h)
            selected = i == self.upgrade_index

            bg = (28, 36, 52) if selected else (20, 26, 38)
            bd = (255, 210, 120) if selected else (90, 110, 145)

            pygame.draw.rect(self.screen, bg, rect, border_radius=12)
            pygame.draw.rect(self.screen, bd, rect, width=3 if selected else 2, border_radius=12)

            name = self.subtitle_font.render(opt["name"], True, (235, 235, 235))
            desc = self.small_font.render(opt["desc"], True, (185, 200, 220))
            self.screen.blit(name, (x + 16, y + 30))
            self.screen.blit(desc, (x + 16, y + 92))
        
        if self.upgrade_confirm_stage == 0:
            hint = self.small_font.render("空格预选，第二次空格确认", True, (190, 200, 220))
        else:
            remain = max(0.0, (self.upgrade_confirm_deadline - pygame.time.get_ticks()) / 1000.0)
            hint = self.small_font.render(f"再次按空格确认（{remain:.1f}s）", True, (255, 210, 120))

        self.screen.blit(hint, (config.WIDTH // 2 - hint.get_width() // 2, 145))
        pygame.display.flip()

    def spawn_particles(self, x, y, count, speed_min, speed_max, life_min, life_max, color, size_min=2, size_max=4):
        for _ in range(count):
            angle = random.uniform(0.0, math.tau)
            speed = random.uniform(speed_min, speed_max)
            vx = math.cos(angle) * speed
            vy = math.sin(angle) * speed
            life = random.uniform(life_min, life_max)
            size = random.uniform(size_min, size_max)
            self.particles.append(
                {
                    "x": x,
                    "y": y,
                    "vx": vx,
                    "vy": vy,
                    "life": life,
                    "max_life": life,
                    "size": size,
                    "color": color,
                }
            )

    def update_particles(self, dt):
        alive = []
        for p in self.particles:
            p["life"] -= dt
            if p["life"] <= 0:
                continue
            p["x"] += p["vx"] * dt
            p["y"] += p["vy"] * dt
            p["vx"] *= 0.96
            p["vy"] *= 0.96
            alive.append(p)
        self.particles = alive

    def draw_particles(self, surface):
        for p in self.particles:
            ratio = p["life"] / p["max_life"]
            radius = max(1, int(p["size"] * ratio))
            pygame.draw.circle(surface, p["color"], (int(p["x"]), int(p["y"])), radius)

    def collect_input(self):
        keys = pygame.key.get_pressed()
        mx = float(keys[pygame.K_d] or keys[pygame.K_RIGHT]) - float(keys[pygame.K_a] or keys[pygame.K_LEFT])
        my = float(keys[pygame.K_s] or keys[pygame.K_DOWN]) - float(keys[pygame.K_w] or keys[pygame.K_UP])

        length = math.hypot(mx, my)
        if length > 1:
            mx /= length
            my /= length

        shoot = pygame.mouse.get_pressed()[0]
        aimx, aimy = pygame.mouse.get_pos()
        return (mx, my, shoot, aimx, aimy)

    def spawn_echo(self):
        if self.echo_cd > 0:
            return
        snap = self.recorder.snapshot()
        if len(snap) > 5:
            self.echoes.append(Echo(self.player.x, self.player.y, snap))
            self.echo_cd = config.ECHO_COOLDOWN_SECONDS

    def update(self, dt):
        if self.state != self.STATE_PLAYING or self.game_over or self.paused:
            return

        if self.hit_stop_timer > 0:
            self.hit_stop_timer -= dt
            return

        frame_input = self.collect_input()
        self.recorder.push(frame_input)
        self.player.update(dt, frame_input, self.bullets)

        for enemy in self.enemies:
            enemy.update(dt, self.player)

        for echo in self.echoes:
            echo.update(dt, self.bullets)
        self.echoes = [e for e in self.echoes if e.alive]

        self.bullets.update(dt)
        self.echo_cd = max(0.0, self.echo_cd - dt)

        if self.shake_timer > 0:
            self.shake_timer -= dt
            if self.shake_timer <= 0:
                self.shake_timer = 0
                self.shake_power = 0

        for bullet in self.bullets.pool:
            if not bullet.alive:
                continue

            for enemy in self.enemies:
                if enemy.alive and circles_collide(
                    bullet.x,
                    bullet.y,
                    config.BULLET_RADIUS,
                    enemy.x,
                    enemy.y,
                    config.ENEMY_RADIUS,
                ):
                    enemy.hp -= 1
                    bullet.alive = False

                    self.hit_stop_timer = config.HIT_STOP_ON_HIT
                    self.add_shake(config.SHAKE_HIT_POWER, config.SHAKE_HIT_DURATION)

                    self.spawn_particles(
                        x=enemy.x,
                        y=enemy.y,
                        count=config.HIT_SPARK_COUNT,
                        speed_min=config.HIT_SPARK_SPEED_MIN,
                        speed_max=config.HIT_SPARK_SPEED_MAX,
                        life_min=config.HIT_SPARK_LIFE_MIN,
                        life_max=config.HIT_SPARK_LIFE_MAX,
                        color=config.HIT_SPARK_COLOR,
                        size_min=2,
                        size_max=4,
                    )

                    if enemy.hp <= 0:
                        enemy.alive = False
                        self.kills += 1
                        self.hit_stop_timer = config.HIT_STOP_ON_KILL
                        self.add_shake(config.SHAKE_KILL_POWER, config.SHAKE_KILL_DURATION)

                        self.spawn_particles(
                            x=enemy.x,
                            y=enemy.y,
                            count=config.KILL_PARTICLE_COUNT,
                            speed_min=config.KILL_PARTICLE_SPEED_MIN,
                            speed_max=config.KILL_PARTICLE_SPEED_MAX,
                            life_min=config.KILL_PARTICLE_LIFE_MIN,
                            life_max=config.KILL_PARTICLE_LIFE_MAX,
                            color=config.KILL_PARTICLE_COLOR,
                            size_min=2,
                            size_max=5,
                        )
                    break

        for enemy in self.enemies:
            if enemy.alive and circles_collide(
                enemy.x,
                enemy.y,
                config.ENEMY_RADIUS,
                self.player.x,
                self.player.y,
                config.PLAYER_RADIUS,
            ):
                enemy.alive = False
                self.player.hp -= 1

                self.hit_stop_timer = config.HIT_STOP_ON_PLAYER_HIT
                self.add_shake(config.SHAKE_PLAYER_HIT_POWER, config.SHAKE_PLAYER_HIT_DURATION)

                self.spawn_particles(
                    x=self.player.x,
                    y=self.player.y,
                    count=config.PLAYER_HIT_PARTICLE_COUNT,
                    speed_min=config.PLAYER_HIT_PARTICLE_SPEED_MIN,
                    speed_max=config.PLAYER_HIT_PARTICLE_SPEED_MAX,
                    life_min=config.PLAYER_HIT_PARTICLE_LIFE_MIN,
                    life_max=config.PLAYER_HIT_PARTICLE_LIFE_MAX,
                    color=config.PLAYER_HIT_PARTICLE_COLOR,
                    size_min=2,
                    size_max=5,
                )

                if self.player.hp <= 0:
                    self.game_over = True
                    self.gameover_index = 0
                return

        self.update_particles(dt)

        if self.game_over:
            return

        if sum(1 for e in self.enemies if e.alive) == 0:
            self.wave += 1
            if self.wave % 3 == 0:
                self.roll_upgrade_options()
                self.state = self.STATE_UPGRADE
                self.pending_next_wave = True
                self.upgrade_confirm_stage = 0
                self.upgrade_confirm_index = -1
                self.upgrade_confirm_deadline = 0
                pygame.event.clear(pygame.KEYDOWN)
            else:
                self.spawn_wave(self.wave)

    def draw_playing(self):
        world = pygame.Surface((config.WIDTH, config.HEIGHT))
        self.draw_background(world)

        for enemy in self.enemies:
            enemy.draw(world)
        self.bullets.draw(world)
        for echo in self.echoes:
            echo.draw(world)
        self.player.draw(world)

        self.draw_particles(world)
        self.hud.draw(world, self.player.hp, self.echo_cd, self.game_over, self.wave, self.kills)

        if self.paused and not self.game_over:
            overlay = pygame.Surface((config.WIDTH, config.HEIGHT), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 120))
            world.blit(overlay, (0, 0))

            pause_title = self.subtitle_font.render("已暂停", True, (230, 230, 230))
            world.blit(
                pause_title,
                (config.WIDTH // 2 - pause_title.get_width() // 2, config.HEIGHT // 2 - 90),
            )

            for i, item in enumerate(self.pause_items):
                selected = i == self.pause_index
                color = (255, 220, 140) if selected else (220, 220, 220)
                text = self.small_font.render(item, True, color)
                world.blit(
                    text,
                    (config.WIDTH // 2 - text.get_width() // 2, config.HEIGHT // 2 - 20 + i * 34),
                )
        if self.game_over:
            overlay = pygame.Surface((config.WIDTH, config.HEIGHT), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 130))
            world.blit(overlay, (0, 0))

            title = self.subtitle_font.render("游戏结束", True, (255, 145, 145))
            world.blit(
                title,
                (config.WIDTH // 2 - title.get_width() // 2, config.HEIGHT // 2 - 90),
            )

            for i, item in enumerate(self.gameover_items):
                selected = i == self.gameover_index
                color = (255, 220, 140) if selected else (220, 220, 220)
                text = self.small_font.render(item, True, color)
                world.blit(
                    text,
                    (config.WIDTH // 2 - text.get_width() // 2, config.HEIGHT // 2 - 20 + i * 34),
                )

        ox, oy = self.get_shake_offset()
        self.screen.fill((0, 0, 0))
        self.screen.blit(world, (ox, oy))
        pygame.display.flip()

    def draw(self):
        if self.state == self.STATE_MENU:
            self.draw_menu()
        elif self.state == self.STATE_RULES:
            self.draw_rules()
        elif self.state == self.STATE_SETTINGS:
            self.draw_settings()
        elif self.state == self.STATE_UPGRADE:
            self.draw_upgrade_select()
        else:
            self.draw_playing()

    def _handle_menu_key(self, event):
        if event.key in (pygame.K_UP, pygame.K_w):
            self.menu_index = (self.menu_index - 1) % len(self.menu_items)
        elif event.key in (pygame.K_DOWN, pygame.K_s):
            self.menu_index = (self.menu_index + 1) % len(self.menu_items)
        elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
            item = self.menu_items[self.menu_index]
            if item == "开始游戏":
                if self.auto_switch_input:
                    self.try_switch_to_english_layout()
                self.reset()
                self.state = self.STATE_PLAYING
            elif item == "游戏规则":
                self.state = self.STATE_RULES
            elif item == "设置":
                self.settings_index = 0
                self.state = self.STATE_SETTINGS
            elif item == "退出游戏":
                return False
        return True

    def _handle_rules_key(self, event):
        if event.key in (pygame.K_ESCAPE, pygame.K_BACKSPACE):
            self.state = self.STATE_MENU

    def _handle_settings_key(self, event):
        if event.key in (pygame.K_UP, pygame.K_w):
            self.settings_index = (self.settings_index - 1) % len(self.settings_items)
        elif event.key in (pygame.K_DOWN, pygame.K_s):
            self.settings_index = (self.settings_index + 1) % len(self.settings_items)
        elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
            if self.settings_index == 0:
                self.auto_switch_input = not self.auto_switch_input
                self._refresh_settings_items()
            else:
                self.state = self.STATE_MENU
        elif event.key in (pygame.K_ESCAPE, pygame.K_BACKSPACE):
            self.state = self.STATE_MENU

    def _handle_upgrade_key(self, event):
        now = pygame.time.get_ticks()

        # 超时后取消预选
        if self.upgrade_confirm_stage == 1 and now > self.upgrade_confirm_deadline:
            self.upgrade_confirm_stage = 0
            self.upgrade_confirm_index = -1

        if event.key in (pygame.K_LEFT, pygame.K_a):
            self.upgrade_index = (self.upgrade_index - 1) % len(self.upgrade_options)
            self.upgrade_confirm_stage = 0
            self.upgrade_confirm_index = -1
            return

        if event.key in (pygame.K_RIGHT, pygame.K_d):
            self.upgrade_index = (self.upgrade_index + 1) % len(self.upgrade_options)
            self.upgrade_confirm_stage = 0
            self.upgrade_confirm_index = -1
            return

        # 只用空格确认：第一次预选，第二次确认
        if event.key == pygame.K_SPACE:
            if self.upgrade_confirm_stage == 0 or self.upgrade_confirm_index != self.upgrade_index:
                self.upgrade_confirm_stage = 1
                self.upgrade_confirm_index = self.upgrade_index
                self.upgrade_confirm_deadline = now + self.upgrade_confirm_timeout_ms
                return

            chosen = self.upgrade_options[self.upgrade_index]
            self.apply_upgrade(chosen["id"])

            self.upgrade_confirm_stage = 0
            self.upgrade_confirm_index = -1
            self.upgrade_confirm_deadline = 0

            self.state = self.STATE_PLAYING
            if self.pending_next_wave:
                self.pending_next_wave = False
                self.spawn_wave(self.wave)


    def _handle_playing_key(self, event):
        # 死亡菜单优先
        if self.game_over:
            if event.key in (pygame.K_UP, pygame.K_w):
                self.gameover_index = (self.gameover_index - 1) % len(self.gameover_items)
            elif event.key in (pygame.K_DOWN, pygame.K_s):
                self.gameover_index = (self.gameover_index + 1) % len(self.gameover_items)
            elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                self._activate_gameover_option()
            return

        # 暂停菜单
        if self.paused:
            if event.key in (pygame.K_ESCAPE,):
                self.paused = False
                return
            if event.key in (pygame.K_UP, pygame.K_w):
                self.pause_index = (self.pause_index - 1) % len(self.pause_items)
            elif event.key in (pygame.K_DOWN, pygame.K_s):
                self.pause_index = (self.pause_index + 1) % len(self.pause_items)
            elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                self._activate_pause_option()
            return

        # 正常游戏状态
        if event.key == pygame.K_ESCAPE:
            self.paused = True
            self.pause_index = 0
            return

        if event.key == pygame.K_SPACE:
            self.spawn_echo()

    def _activate_pause_option(self):
        choice = self.pause_items[self.pause_index]
        if choice == "继续游戏":
            self.paused = False
        elif choice == "重新开始":
            self.reset()
            self.state = self.STATE_PLAYING
            self.paused = False
        elif choice == "回到主菜单":
            self.paused = False
            self.game_over = False
            self.state = self.STATE_MENU

    def _activate_gameover_option(self):
        choice = self.gameover_items[self.gameover_index]
        if choice == "重新开始":
            self.reset()
            self.state = self.STATE_PLAYING
        elif choice == "回到主菜单":
            self.game_over = False
            self.paused = False
            self.state = self.STATE_MENU

    def run(self):
        running = True
        while running:
            dt = self.clock.tick(config.FPS) / 1000.0

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False

                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_F11:
                        self.toggle_fullscreen()
                        continue
                    if self.state == self.STATE_MENU:
                        running = self._handle_menu_key(event)
                    elif self.state == self.STATE_RULES:
                        self._handle_rules_key(event)
                    elif self.state == self.STATE_SETTINGS:
                        self._handle_settings_key(event)
                    elif self.state == self.STATE_UPGRADE:
                        self._handle_upgrade_key(event)
                    elif self.state == self.STATE_PLAYING:
                        self._handle_playing_key(event)

            self.update(dt)
            self.draw()