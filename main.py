import pygame
import math
import random
import os
import wave
import struct

pygame.mixer.pre_init(22050, -16, 1, 512)
pygame.init()

info = pygame.display.Info()
W, H = info.current_w, info.current_h
screen = pygame.display.set_mode((W, H), pygame.FULLSCREEN)
clock = pygame.time.Clock()

# Определяем папку, откуда запущено приложение (внутри APK)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

def create_sounds():
    sample_rate = 22050
    duration = 1.6
    n_samples = int(sample_rate * duration)
    screamer_wav = os.path.join(BASE_DIR, 'screamer_sfx.wav')
    with wave.open(screamer_wav, 'w') as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        frames = bytearray()
        for i in range(n_samples):
            t = i / sample_rate
            screech = math.sin(2 * math.pi * (850 + 450 * math.sin(t * 45)) * t)
            bass = math.sin(2 * math.pi * 95 * t)
            noise = random.uniform(-0.8, 0.8)
            raw = screech * 0.6 + bass * 0.4 + noise * 0.5
            val = max(-1.0, min(1.0, raw * 2.5))
            frames += struct.pack('<h', int(val * 32767))
        wf.writeframes(frames)

    eat_samples = int(sample_rate * 0.12)
    eat_wav = os.path.join(BASE_DIR, 'eat_sfx.wav')
    with wave.open(eat_wav, 'w') as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        frames = bytearray()
        for i in range(eat_samples):
            t = i / sample_rate
            freq = 450 + t * 2500
            val = math.sin(2 * math.pi * freq * t) * (1.0 - t / 0.12) * 0.4
            frames += struct.pack('<h', int(val * 32767))
        wf.writeframes(frames)

screamer_sound = None
eat_sound = None
try:
    create_sounds()
    screamer_sound = pygame.mixer.Sound(os.path.join(BASE_DIR, 'screamer_sfx.wav'))
    screamer_sound.set_volume(1.0)
    eat_sound = pygame.mixer.Sound(os.path.join(BASE_DIR, 'eat_sfx.wav'))
    eat_sound.set_volume(0.6)
except Exception:
    pass

# Загружаем картинку pilla.jpg изнутри APK
screamer_img = None
pilla_path = os.path.join(BASE_DIR, 'pilla.jpg')
if os.path.exists(pilla_path):
    try:
        img = pygame.image.load(pilla_path).convert()
        screamer_img = pygame.transform.scale(img, (W, H))
    except Exception:
        pass

CENTER_X = W // 2
CENTER_Y = int(H * 0.42)
ARENA_SIZE = int(min(W, H) * 0.42)
ISO_SQUASH = 0.68

def to_screen(x, y, z):
    sx = CENTER_X + x
    sy = CENTER_Y + z * ISO_SQUASH - y
    return int(sx), int(sy)

head_x = 0.0
head_z = 0.0
angle = 0.0
speed = ARENA_SIZE * 0.55
score = 0
path_history = []
body_count = 6
segment_spacing = 6
game_over = False
screamer_active = False

food_x = ARENA_SIZE * 0.4
food_z = ARENA_SIZE * 0.3

def spawn_food():
    global food_x, food_z
    margin = ARENA_SIZE * 0.8
    food_x = random.uniform(-margin, margin)
    food_z = random.uniform(-margin, margin)

joy_center = (W // 2, int(H * 0.83))
joy_radius = int(min(W, H) * 0.16)
knob_pos = list(joy_center)
touching = False

font_big = pygame.font.SysFont(None, int(W * 0.1))
font_score = pygame.font.SysFont(None, int(W * 0.08))

def reset_game():
    global head_x, head_z, angle, score, path_history, body_count, game_over, screamer_active
    if screamer_sound:
        screamer_sound.stop()
    head_x = 0.0
    head_z = 0.0
    angle = 0.0
    score = 0
    path_history = []
    body_count = 6
    game_over = False
    screamer_active = False
    spawn_food()

running = True
while running:
    dt = clock.tick(60) / 1000.0
    if dt > 0.05:
        dt = 0.05

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        elif event.type == pygame.MOUSEBUTTONDOWN:
            if game_over or screamer_active:
                reset_game()
            else:
                touching = True
        elif event.type == pygame.MOUSEBUTTONUP:
            touching = False
            knob_pos = list(joy_center)

    if touching and not game_over and not screamer_active:
        mx, my = pygame.mouse.get_pos()
        dx = mx - joy_center[0]
        dy = my - joy_center[1]
        dist = math.hypot(dx, dy)
        if dist > 5:
            clamped = min(dist, joy_radius)
            knob_pos[0] = joy_center[0] + (dx / dist) * clamped
            knob_pos[1] = joy_center[1] + (dy / dist) * clamped
            target_angle = math.atan2(dy, dx)
            diff = (target_angle - angle + math.pi) % (2 * math.pi) - math.pi
            angle += diff * min(1.0, dt * 11.0)

    if not game_over and not screamer_active:
        head_x += math.cos(angle) * speed * dt
        head_z += math.sin(angle) * speed * dt

        path_history.insert(0, (head_x, head_z))
        max_len = (body_count + 2) * segment_spacing
        if len(path_history) > max_len:
            path_history.pop()

        eat_dist = ARENA_SIZE * 0.13
        if math.hypot(head_x - food_x, head_z - food_z) < eat_dist:
            score += 10
            body_count += 3
            spawn_food()
            if score >= 70:
                screamer_active = True
                if screamer_sound:
                    screamer_sound.play()
            else:
                if eat_sound:
                    eat_sound.play()

        limit = ARENA_SIZE - 15
        if abs(head_x) > limit or abs(head_z) > limit:
            game_over = True

    screen.fill((22, 26, 36))

    if screamer_active:
        shake_x = random.randint(-22, 22)
        shake_y = random.randint(-22, 22)
        if screamer_img:
            screen.blit(screamer_img, (shake_x, shake_y))
        else:
            screen.fill((210, 0, 0))
            err = font_score.render("Файл pilla.jpg не найден!", True, (255, 255, 255))
            screen.blit(err, (W // 2 - err.get_width() // 2, H // 2))
    else:
        p_tl = to_screen(-ARENA_SIZE, 0, -ARENA_SIZE)
        p_tr = to_screen(ARENA_SIZE, 0, -ARENA_SIZE)
        p_br = to_screen(ARENA_SIZE, 0, ARENA_SIZE)
        p_bl = to_screen(-ARENA_SIZE, 0, ARENA_SIZE)
        pygame.draw.polygon(screen, (38, 44, 58), [p_tl, p_tr, p_br, p_bl])

        grid_steps = 6
        for i in range(-grid_steps, grid_steps + 1):
            pos = (ARENA_SIZE / grid_steps) * i
            pygame.draw.line(screen, (58, 66, 86), to_screen(pos, 0, -ARENA_SIZE), to_screen(pos, 0, ARENA_SIZE), 2)
            pygame.draw.line(screen, (58, 66, 86), to_screen(-ARENA_SIZE, 0, pos), to_screen(ARENA_SIZE, 0, pos), 2)

        wall_h = 28
        t_tl = to_screen(-ARENA_SIZE, wall_h, -ARENA_SIZE)
        t_tr = to_screen(ARENA_SIZE, wall_h, -ARENA_SIZE)
        t_br = to_screen(ARENA_SIZE, wall_h, ARENA_SIZE)
        t_bl = to_screen(-ARENA_SIZE, wall_h, ARENA_SIZE)

        pygame.draw.polygon(screen, (140, 45, 55), [p_tl, p_tr, t_tr, t_tl])
        pygame.draw.polygon(screen, (110, 35, 45), [p_tl, p_bl, t_bl, t_tl])
        pygame.draw.polygon(screen, (110, 35, 45), [p_tr, p_br, t_br, t_tr])

        pygame.draw.lines(screen, (255, 95, 95), True, [t_tl, t_tr, t_br, t_bl], 4)
        pygame.draw.line(screen, (255, 95, 95), p_bl, t_bl, 4)
        pygame.draw.line(screen, (255, 95, 95), p_br, t_br, 4)

        items = [('food', food_x, food_z, 16)]
        base_r = max(14, int(ARENA_SIZE * 0.055))

        for i in range(body_count):
            idx = (i + 1) * segment_spacing
            if idx < len(path_history):
                bx, bz = path_history[idx]
                r = max(8, base_r - int(i * 0.25))
                items.append(('body', bx, bz, r, i))

        items.append(('head', head_x, head_z, base_r + 3))
        items.sort(key=lambda obj: obj[2])

        for obj in items:
            kind, ox, oz, r = obj[:4]
            sh_x, sh_y = to_screen(ox, 0, oz)
            pygame.draw.ellipse(screen, (18, 20, 28), (sh_x - r, sh_y - int(r * 0.5), r * 2, int(r * 1.1)))

            sx, sy = to_screen(ox, r * 0.75, oz)

            if kind == 'food':
                pygame.draw.circle(screen, (235, 40, 45), (sx, sy), r)
                pygame.draw.circle(screen, (255, 150, 150), (sx - r // 3, sy - r // 3), max(3, r // 3))
            elif kind == 'body':
                idx = obj[4]
                col = (40, 215, 75) if idx % 2 == 0 else (28, 175, 55)
                pygame.draw.circle(screen, col, (sx, sy), r)
                pygame.draw.circle(screen, (130, 255, 145), (sx - r // 3, sy - r // 3), max(3, r // 3))
            elif kind == 'head':
                pygame.draw.circle(screen, (65, 245, 95), (sx, sy), r)
                ex1 = sx + math.cos(angle + 0.55) * (r * 0.55)
                ey1 = sy + math.sin(angle + 0.55) * (r * 0.45)
                ex2 = sx + math.cos(angle - 0.55) * (r * 0.55)
                ey2 = sy + math.sin(angle - 0.55) * (r * 0.45)
                pygame.draw.circle(screen, (255, 255, 255), (int(ex1), int(ey1)), max(3, r // 4))
                pygame.draw.circle(screen, (255, 255, 255), (int(ex2), int(ey2)), max(3, r // 4))
                pygame.draw.circle(screen, (0, 0, 0), (int(ex1), int(ey1)), max(2, r // 8))
                pygame.draw.circle(screen, (0, 0, 0), (int(ex2), int(ey2)), max(2, r // 8))

        pygame.draw.line(screen, (255, 95, 95), p_bl, p_br, 4)

        pygame.draw.circle(screen, (95, 105, 130), joy_center, joy_radius, 4)
        pygame.draw.circle(screen, (50, 230, 85), (int(knob_pos[0]), int(knob_pos[1])), int(joy_radius * 0.42))

        score_surf = font_score.render(f"Очки: {score} / 70", True, (255, 255, 255))
        screen.blit(score_surf, (30, 40))

        if game_over:
            over_surf = font_big.render("ИГРА ОКОНЧЕНА", True, (255, 70, 70))
            sub_surf = font_score.render("Нажми на экран для рестарта", True, (230, 230, 230))
            screen.blit(over_surf, (W // 2 - over_surf.get_width() // 2, H // 2 - 40))
            screen.blit(sub_surf, (W // 2 - sub_surf.get_width() // 2, H // 2 + 30))

    pygame.display.flip()

pygame.quit()
