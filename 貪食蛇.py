import pygame
import random
import sys
import math

# =========================================
#   🐍  貪食蛇  ─  Pygame 版
#   吃掉 10 顆食物即贏得勝利！
# =========================================

# ---------- 視窗與格子設定 ----------
CELL      = 28          # 每格像素
COLS      = 22
ROWS      = 20
W         = COLS * CELL                  # 616
H         = ROWS * CELL + 90             # 遊戲區 + HUD
FPS       = 10
WIN_SCORE = 10

# ---------- 色盤（霓虹暗黑風）----------
BG         = (10,  12,  20)
GRID_COL   = (20,  25,  40)
SNAKE_HEAD = (0,   255, 180)
SNAKE_BODY = (0,   200, 130)
SNAKE_OUT  = (0,   80,  60)
FOOD_COL   = (255, 80,  100)
FOOD_GLOW  = (255, 30,  60)
HUD_BG     = (15,  18,  30)
TEXT_COL   = (200, 230, 255)
ACCENT     = (0,   255, 180)
GOLD       = (255, 210, 60)
DIM        = (80,  90,  120)

# ---------- 方向 ----------
UP    = ( 0, -1)
DOWN  = ( 0,  1)
LEFT  = (-1,  0)
RIGHT = ( 1,  0)

def opposite(d1, d2):
    return (d1[0] + d2[0] == 0) and (d1[1] + d2[1] == 0)


# ---------- 畫輔助函式 ----------

def draw_rounded_rect(surf, color, rect, r=8):
    pygame.draw.rect(surf, color, rect, border_radius=r)

def draw_glow(surf, color, center, radius, alpha=60):
    """畫光暈（用多個半透明圓模擬）"""
    glow_surf = pygame.Surface((radius*4, radius*4), pygame.SRCALPHA)
    for i in range(4, 0, -1):
        a = alpha // i
        c = (*color, a)
        pygame.draw.circle(glow_surf, c, (radius*2, radius*2), radius * i // 2)
    surf.blit(glow_surf, (center[0] - radius*2, center[1] - radius*2))

def draw_grid(surf):
    for x in range(0, COLS * CELL + 1, CELL):
        pygame.draw.line(surf, GRID_COL, (x, 0), (x, ROWS * CELL))
    for y in range(0, ROWS * CELL + 1, CELL):
        pygame.draw.line(surf, GRID_COL, (0, y), (COLS * CELL, y))


# ---------- 蛇 ----------

class Snake:
    def __init__(self):
        cx, cy = COLS // 2, ROWS // 2
        self.body = [(cx, cy), (cx-1, cy), (cx-2, cy)]
        self.direction = RIGHT
        self.next_dir  = RIGHT
        self.grew      = False

    def head(self):
        return self.body[0]

    def turn(self, new_dir):
        if not opposite(self.direction, new_dir):
            self.next_dir = new_dir

    def move(self):
        self.direction = self.next_dir
        hx, hy = self.head()
        dx, dy = self.direction
        new_head = (hx + dx, hy + dy)
        self.body.insert(0, new_head)
        if not self.grew:
            self.body.pop()
        else:
            self.grew = False

    def eat(self):
        self.grew = True

    def check_wall(self):
        hx, hy = self.head()
        return not (0 <= hx < COLS and 0 <= hy < ROWS)

    def check_self(self):
        return self.head() in self.body[1:]

    def draw(self, surf, tick):
        n = len(self.body)
        for i, (bx, by) in enumerate(reversed(self.body)):
            idx = n - 1 - i
            rect = pygame.Rect(bx * CELL + 2, by * CELL + 2, CELL - 4, CELL - 4)
            if idx == 0:
                # 頭：亮色 + 微脈衝
                pulse = int(math.sin(tick * 0.2) * 4)
                r = pygame.Rect(bx*CELL+1, by*CELL+1, CELL-2+pulse, CELL-2+pulse)
                r.center = (bx*CELL + CELL//2, by*CELL + CELL//2)
                draw_rounded_rect(surf, SNAKE_OUT, r.inflate(4, 4), 6)
                draw_rounded_rect(surf, SNAKE_HEAD, r, 6)
                # 眼睛
                dx, dy = self.direction
                ex = bx*CELL + CELL//2 + dx*6
                ey = by*CELL + CELL//2 + dy*6
                perp = (-dy, dx)
                for sign in (1, -1):
                    ex2 = ex + perp[0]*4*sign
                    ey2 = ey + perp[1]*4*sign
                    pygame.draw.circle(surf, (10,12,20), (ex2, ey2), 3)
                    pygame.draw.circle(surf, (255,255,255), (ex2-1, ey2-1), 1)
            else:
                # 身體：漸層暗
                t = idx / max(n - 1, 1)
                g = int(200 - t * 100)
                body_col = (0, g, int(g * 0.65))
                out_col  = (0, int(g*0.4), int(g*0.3))
                draw_rounded_rect(surf, out_col, rect.inflate(4,4), 5)
                draw_rounded_rect(surf, body_col, rect, 5)


# ---------- 食物 ----------

class Food:
    def __init__(self, snake_body):
        self.pos  = self.spawn(snake_body)
        self.tick = 0

    def spawn(self, snake_body):
        occupied = set(snake_body)
        while True:
            pos = (random.randint(0, COLS-1), random.randint(0, ROWS-1))
            if pos not in occupied:
                return pos

    def update(self):
        self.tick += 1

    def draw(self, surf):
        fx, fy = self.pos
        cx = fx * CELL + CELL // 2
        cy = fy * CELL + CELL // 2
        pulse = abs(math.sin(self.tick * 0.12)) * 4
        r = int(CELL // 2 - 4 + pulse)
        draw_glow(surf, FOOD_GLOW, (cx, cy), r + 10, alpha=50)
        pygame.draw.circle(surf, FOOD_GLOW, (cx, cy), r + 3)
        pygame.draw.circle(surf, FOOD_COL,  (cx, cy), r)
        pygame.draw.circle(surf, (255,160,170), (cx-3, cy-3), r//3)


# ---------- HUD ----------

def draw_hud(surf, score, font_big, font_sm, high_score):
    hud_rect = pygame.Rect(0, ROWS * CELL, W, 90)
    pygame.draw.rect(surf, HUD_BG, hud_rect)
    pygame.draw.line(surf, ACCENT, (0, ROWS*CELL), (W, ROWS*CELL), 2)

    # 進度條
    bar_x, bar_y = 20, ROWS*CELL + 20
    bar_w, bar_h  = W - 40, 14
    pygame.draw.rect(surf, GRID_COL, (bar_x, bar_y, bar_w, bar_h), border_radius=7)
    fill_w = int(bar_w * min(score, WIN_SCORE) / WIN_SCORE)
    if fill_w > 0:
        pygame.draw.rect(surf, ACCENT, (bar_x, bar_y, fill_w, bar_h), border_radius=7)
    # 分隔線
    seg_w = bar_w // WIN_SCORE
    for i in range(1, WIN_SCORE):
        sx = bar_x + i * seg_w
        pygame.draw.line(surf, BG, (sx, bar_y), (sx, bar_y + bar_h), 2)

    # 分數文字
    score_txt = font_big.render(f"{score}  /  {WIN_SCORE}", True, TEXT_COL)
    surf.blit(score_txt, (bar_x, ROWS*CELL + 42))

    # 最高分
    hs_txt = font_sm.render(f"最高分  {high_score}", True, DIM)
    surf.blit(hs_txt, (W - hs_txt.get_width() - 20, ROWS*CELL + 48))

    # 操作提示
    tip = font_sm.render("方向鍵移動　P 暫停　R 重來", True, DIM)
    surf.blit(tip, (W//2 - tip.get_width()//2, ROWS*CELL + 70))


# ---------- 覆蓋畫面 ----------

def draw_overlay(surf, font_title, font_sub, title, lines, color=TEXT_COL):
    overlay = pygame.Surface((W, ROWS*CELL), pygame.SRCALPHA)
    overlay.fill((5, 8, 15, 200))
    surf.blit(overlay, (0, 0))

    t = font_title.render(title, True, color)
    surf.blit(t, (W//2 - t.get_width()//2, ROWS*CELL//2 - 80))

    for i, line in enumerate(lines):
        s = font_sub.render(line, True, TEXT_COL)
        surf.blit(s, (W//2 - s.get_width()//2, ROWS*CELL//2 - 20 + i*36))


# ---------- 主程式 ----------

def main():
    pygame.init()
    screen = pygame.display.set_mode((W, H))
    pygame.display.set_caption("🐍 貪食蛇  ─  吃到 10 分就贏！")
    clock = pygame.time.Clock()

    # 字型
    font_title = pygame.font.SysFont("microsoftyahei", 52, bold=True)
    font_big   = pygame.font.SysFont("microsoftyahei", 26, bold=True)
    font_sub   = pygame.font.SysFont("microsoftyahei", 22)
    font_sm    = pygame.font.SysFont("microsoftyahei", 17)

    high_score = 0

    def reset():
        s = Snake()
        f = Food(s.body)
        return s, f, 0, False, False  # snake, food, score, paused, dead

    snake, food, score, paused, dead = reset()
    won   = False
    tick  = 0
    state = "start"   # start / play / pause / dead / win

    while True:
        clock.tick(FPS)
        tick += 1

        # ---------- 事件 ----------
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit(); sys.exit()

            if event.type == pygame.KEYDOWN:
                if state == "start":
                    state = "play"

                elif state == "play":
                    if event.key == pygame.K_UP:    snake.turn(UP)
                    if event.key == pygame.K_DOWN:  snake.turn(DOWN)
                    if event.key == pygame.K_LEFT:  snake.turn(LEFT)
                    if event.key == pygame.K_RIGHT: snake.turn(RIGHT)
                    if event.key == pygame.K_p:     state = "pause"
                    if event.key == pygame.K_r:
                        snake, food, score, _, _ = reset()
                        won = False; state = "play"

                elif state == "pause":
                    if event.key == pygame.K_p:     state = "play"
                    if event.key == pygame.K_r:
                        snake, food, score, _, _ = reset()
                        won = False; state = "play"

                elif state in ("dead", "win"):
                    if event.key == pygame.K_r:
                        snake, food, score, _, _ = reset()
                        won = False; state = "play"

        # ---------- 更新 ----------
        if state == "play":
            snake.move()
            food.update()

            if snake.head() == food.pos:
                snake.eat()
                score += 1
                if score > high_score:
                    high_score = score
                if score >= WIN_SCORE:
                    state = "win"
                else:
                    food = Food(snake.body)

            if snake.check_wall() or snake.check_self():
                state = "dead"

        # ---------- 繪製 ----------
        screen.fill(BG)
        draw_grid(screen)
        food.draw(screen)
        snake.draw(screen, tick)
        draw_hud(screen, score, font_big, font_sm, high_score)

        if state == "start":
            draw_overlay(screen, font_title, font_sub,
                "🐍  貪食蛇",
                ["吃掉 10 顆食物即獲勝！",
                 "按任意鍵開始"])

        elif state == "pause":
            draw_overlay(screen, font_title, font_sub,
                "⏸  暫停",
                ["按 P 繼續", "按 R 重新開始"])

        elif state == "dead":
            draw_overlay(screen, font_title, font_sub,
                "💀  撞到了！",
                [f"得分：{score} / {WIN_SCORE}",
                 "按 R 重新開始"],
                color=(255, 80, 100))

        elif state == "win":
            draw_overlay(screen, font_title, font_sub,
                "🎊  你贏了！",
                [f"吃了 {score} 顆食物！",
                 "按 R 再玩一次"],
                color=GOLD)

        pygame.display.flip()


if __name__ == "__main__":
    main()

    import asyncio
    import pygame


    async def main():
        pygame.init()
        screen = pygame.display.set_mode((800, 600))
        clock = pygame.time.Clock()

        running = True
        while running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False

            screen.fill((0, 0, 0))
            pygame.display.flip()
            await asyncio.sleep(0)  # ← 這行很重要，不能少！
            clock.tick(60)


    asyncio.run(main())