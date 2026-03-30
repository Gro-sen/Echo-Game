from pathlib import Path
import pygame
from src.core import config


def load_cjk_font(size):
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


class HUD:
    def __init__(self):
        self.font_md = load_cjk_font(18)

    def _draw_panel(self, surface, rect, color=(18, 24, 34), border=(70, 90, 120), radius=8):
        pygame.draw.rect(surface, color, rect, border_radius=radius)
        pygame.draw.rect(surface, border, rect, width=2, border_radius=radius)

    def _draw_bar(self, surface, x, y, w, h, ratio, bg_color, fg_color):
        ratio = max(0.0, min(1.0, ratio))
        bg = pygame.Rect(x, y, w, h)
        fg = pygame.Rect(x + 1, y + 1, int((w - 2) * ratio), h - 2)
        pygame.draw.rect(surface, bg_color, bg, border_radius=5)
        pygame.draw.rect(surface, fg_color, fg, border_radius=4)
        pygame.draw.rect(surface, (120, 140, 168), bg, width=1, border_radius=5)

    def _draw_segmented_hp_bar(self, surface, x, y, w, h, hp, max_hp):
        # 每段代表 1 点生命
        segments = max(1, int(max_hp))
        filled = max(0, min(int(hp), segments))

        gap = 2
        total_gap = (segments - 1) * gap
        seg_w = max(3, (w - total_gap) // segments)

        for i in range(segments):
            seg_x = x + i * (seg_w + gap)
            rect = pygame.Rect(seg_x, y, seg_w, h)

            if i < filled:
                color = (236, 72, 76)
                bg = (74, 30, 34)
            else:
                color = (72, 42, 46)
                bg = (42, 24, 26)

            pygame.draw.rect(surface, bg, rect, border_radius=3)
            inner = pygame.Rect(seg_x + 1, y + 1, max(1, seg_w - 2), max(1, h - 2))
            pygame.draw.rect(surface, color, inner, border_radius=2)
            pygame.draw.rect(surface, (140, 110, 116), rect, width=1, border_radius=3)

    def draw(self, surface, hp, echo_cd, game_over, wave=1, kills=0):
        # 左上信息栏：分段生命条 + 冷却条
        left_panel = pygame.Rect(10, 8, 360, 74)
        self._draw_panel(surface, left_panel)

        label_x = 18
        bar_x = 64
        bar_w = 290

        hp_label = self.font_md.render("生命", True, (230, 230, 230))
        cd_label = self.font_md.render("冷却", True, (200, 215, 235))
        surface.blit(hp_label, (label_x, 13))
        surface.blit(cd_label, (label_x, 37))

        # 分段血条（按最大生命自动分段）
        self._draw_segmented_hp_bar(
            surface,
            x=bar_x,
            y=18,
            w=bar_w,
            h=14,
            hp=hp,
            max_hp=config.PLAYER_MAX_HP,
        )

        # 回声冷却条（连续）
        cd_ratio = 1.0 - min(1.0, max(0.0, echo_cd / config.ECHO_COOLDOWN_SECONDS))
        self._draw_bar(
            surface,
            x=bar_x,
            y=42,
            w=bar_w,
            h=12,
            ratio=cd_ratio,
            bg_color=(34, 44, 62),
            fg_color=(96, 216, 255),
        )

        # 右上：波次 + 击杀
        right_panel = pygame.Rect(config.WIDTH - 180, 8, 170, 74)
        self._draw_panel(surface, right_panel)

        wave_text = self.font_md.render(f"波次 {wave}", True, (255, 210, 120))
        kills_text = self.font_md.render(f"击杀 {kills}", True, (255, 165, 120))
        surface.blit(wave_text, (config.WIDTH - 166, 16))
        surface.blit(kills_text, (config.WIDTH - 166, 43))
