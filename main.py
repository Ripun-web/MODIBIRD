"""Flappy Bird - a complete pygame version.

Controls: SPACE / UP arrow / left mouse click = flap
          R = restart after game over, M = mute/unmute music, ESC = quit
"""
import os
import random
import sys

import pygame

BASE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(BASE, "assets")
try:  # writable location on Android, falls back to the game folder on desktop
    from android.storage import app_storage_path
    SAVE_FILE = os.path.join(app_storage_path(), "highscore.txt")
except ImportError:
    SAVE_FILE = os.path.join(BASE, "highscore.txt")


def asset(name):
    return os.path.join(ASSETS, name)


# ---------------------------------------------------------------- setup
pygame.mixer.pre_init(44100, -16, 2, 512)
pygame.init()

WIDTH, HEIGHT = 350, 622
FPS = 60
FLOOR_Y = 520            # top of the floor strip
GRAVITY = 0.35
FLAP_SPEED = -6.5
PIPE_SPEED = 3
PIPE_GAP = 165
PIPE_SPAWN_MS = 1500
BIRD_X = 80

screen = pygame.display.set_mode((WIDTH, HEIGHT), pygame.SCALED)
pygame.display.set_caption("Flappy Bird")
clock = pygame.time.Clock()

# ---------------------------------------------------------------- assets
back_img = pygame.image.load(asset("img_46.png")).convert()
floor_img = pygame.image.load(asset("img_50.png")).convert()
ready_img = pygame.image.load(asset("img_45.png")).convert_alpha()
pipe_img = pygame.image.load(asset("greenpipe.png")).convert_alpha()
pipe_img_flipped = pygame.transform.flip(pipe_img, False, True)
bird_frames = [pygame.image.load(asset(f"img_{n}.png")).convert_alpha() for n in (47, 49, 48, 49)]
floor_w = floor_img.get_width()

font_big = pygame.font.Font(None, 64)
font_med = pygame.font.Font(None, 40)
font_small = pygame.font.Font(None, 28)

try:
    snd_flap = pygame.mixer.Sound(asset("flap.wav"))
    snd_point = pygame.mixer.Sound(asset("point.wav"))
    snd_hit = pygame.mixer.Sound(asset("hit.wav"))
    pygame.mixer.music.load(asset("song.wav"))
    pygame.mixer.music.set_volume(0.35)
    audio_ok = True
except pygame.error:
    audio_ok = False
muted = False


def play(sound):
    if audio_ok and not muted:
        sound.play()


def start_music():
    if audio_ok and not muted:
        pygame.mixer.music.play(-1)


def toggle_mute():
    global muted
    muted = not muted
    if audio_ok:
        if muted:
            pygame.mixer.music.pause()
        elif pygame.mixer.music.get_busy():
            pygame.mixer.music.unpause()
        else:
            pygame.mixer.music.play(-1)


# ---------------------------------------------------------------- helpers
def load_high_score():
    try:
        with open(SAVE_FILE) as f:
            return int(f.read().strip())
    except (OSError, ValueError):
        return 0


def save_high_score(value):
    try:
        with open(SAVE_FILE, "w") as f:
            f.write(str(value))
    except OSError:
        pass


def text_outline(font, text, center, color=(255, 255, 255)):
    outline = font.render(text, True, (60, 40, 40))
    main = font.render(text, True, color)
    rect = main.get_rect(center=center)
    for dx, dy in ((-2, 0), (2, 0), (0, -2), (0, 2), (-2, -2), (2, 2), (-2, 2), (2, -2)):
        screen.blit(outline, rect.move(dx, dy))
    screen.blit(main, rect)


class Pipe:
    def __init__(self):
        gap_top = random.randint(110, FLOOR_Y - PIPE_GAP - 90)
        self.x = float(WIDTH + 10)
        self.top_rect = pipe_img.get_rect(midbottom=(self.x, gap_top))
        self.bottom_rect = pipe_img.get_rect(midtop=(self.x, gap_top + PIPE_GAP))
        self.scored = False

    def update(self):
        self.x -= PIPE_SPEED
        self.top_rect.centerx = round(self.x)
        self.bottom_rect.centerx = round(self.x)

    def draw(self):
        screen.blit(pipe_img_flipped, self.top_rect)
        screen.blit(pipe_img, self.bottom_rect)

    def hits(self, rect):
        # slightly forgiving hitbox on the bird
        return rect.colliderect(self.top_rect) or rect.colliderect(self.bottom_rect)

    @property
    def off_screen(self):
        return self.top_rect.right < 0


# ---------------------------------------------------------------- game state
READY, PLAYING, OVER = "ready", "playing", "over"
state = READY
pipes = []
bird_y = HEIGHT // 2 - 20
bird_vel = 0.0
bird_frame = 0.0
score = 0
high_score = load_high_score()
floor_x = 0.0
bob = 0
new_best = False
SPAWN = pygame.USEREVENT + 1


def reset():
    global state, pipes, bird_y, bird_vel, score, new_best
    state = READY
    pipes = []
    bird_y = HEIGHT // 2 - 20
    bird_vel = 0.0
    score = 0
    new_best = False
    pygame.time.set_timer(SPAWN, 0)


def flap():
    global state, bird_vel
    if state == READY:
        state = PLAYING
        pygame.time.set_timer(SPAWN, PIPE_SPAWN_MS)
        pipes.append(Pipe())
        start_music()
    if state == PLAYING:
        bird_vel = FLAP_SPEED
        play(snd_flap)


def game_over():
    global state, high_score, new_best
    state = OVER
    pygame.time.set_timer(SPAWN, 0)
    play(snd_hit)
    if audio_ok:
        pygame.mixer.music.fadeout(600)
    if score > high_score:
        high_score = score
        new_best = True
        save_high_score(high_score)


def bird_rect():
    img = bird_frames[0]
    r = img.get_rect(center=(BIRD_X, round(bird_y)))
    return r.inflate(-8, -8)


# ---------------------------------------------------------------- main loop
def main():
    global bird_y, bird_vel, bird_frame, floor_x, score, bob, pipes
    while True:
        clock.tick(FPS)
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    pygame.quit()
                    sys.exit()
                if event.key == pygame.K_m:
                    toggle_mute()
                if event.key in (pygame.K_SPACE, pygame.K_UP):
                    if state == OVER:
                        reset()
                    else:
                        flap()
                if event.key == pygame.K_r and state == OVER:
                    reset()
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if state == OVER:
                    reset()
                else:
                    flap()
            if event.type == SPAWN and state == PLAYING:
                pipes.append(Pipe())

        # ----- update
        if state != OVER:
            floor_x -= PIPE_SPEED
            if floor_x <= -floor_w:
                floor_x += floor_w
            bird_frame = (bird_frame + 0.2) % len(bird_frames)

        if state == READY:
            bob += 1
            bird_y = HEIGHT // 2 - 20 + 6 * (1 if (bob // 15) % 2 else -1)

        elif state == PLAYING:
            bird_vel += GRAVITY
            bird_y += bird_vel
            rect = bird_rect()
            for pipe in pipes:
                pipe.update()
                if pipe.hits(rect):
                    game_over()
                if not pipe.scored and pipe.top_rect.centerx < BIRD_X:
                    pipe.scored = True
                    score += 1
                    play(snd_point)
            pipes = [p for p in pipes if not p.off_screen]
            if bird_y < -10:           # ceiling: stop at top rather than die
                bird_y = -10
                bird_vel = 0
            if rect.bottom >= FLOOR_Y and state == PLAYING:
                bird_y = FLOOR_Y - bird_frames[0].get_height() // 2
                game_over()

        elif state == OVER:
            # let the bird fall to the floor
            if bird_y + bird_frames[0].get_height() // 2 < FLOOR_Y:
                bird_vel += GRAVITY
                bird_y += bird_vel

        # ----- draw
        screen.blit(back_img, (0, 0))
        for pipe in pipes:
            pipe.draw()
        screen.blit(floor_img, (floor_x, FLOOR_Y))
        screen.blit(floor_img, (floor_x + floor_w, FLOOR_Y))
        screen.fill(floor_img.get_at((5, floor_img.get_height() - 5)), (0, FLOOR_Y + floor_img.get_height(), WIDTH, HEIGHT))

        img = bird_frames[int(bird_frame)]
        angle = max(-90, min(30, -bird_vel * 4)) if state != READY else 0
        rotated = pygame.transform.rotate(img, angle)
        screen.blit(rotated, rotated.get_rect(center=(BIRD_X, round(bird_y))))

        if state == READY:
            screen.blit(ready_img, ready_img.get_rect(center=(WIDTH // 2, 250)))
            text_outline(font_small, "SPACE / click to flap", (WIDTH // 2, 470))
            if high_score:
                text_outline(font_small, f"Best: {high_score}", (WIDTH // 2, 570))
        elif state == PLAYING:
            text_outline(font_big, str(score), (WIDTH // 2, 60))
        else:
            text_outline(font_big, "GAME OVER", (WIDTH // 2, 140), (255, 120, 60))
            panel = pygame.Rect(0, 0, 220, 130)
            panel.center = (WIDTH // 2, 270)
            pygame.draw.rect(screen, (222, 216, 150), panel, border_radius=10)
            pygame.draw.rect(screen, (84, 56, 71), panel, 4, border_radius=10)
            text_outline(font_small, "SCORE", (WIDTH // 2 - 55, 295))
            text_outline(font_small, "BEST", (WIDTH // 2 + 55, 295))
            text_outline(font_med, str(score), (WIDTH // 2 - 55, 325))
            text_outline(font_med, str(high_score), (WIDTH // 2 + 55, 325))
            if new_best:
                text_outline(font_small, "NEW BEST!", (WIDTH // 2, 245), (255, 200, 0))
            text_outline(font_small, "SPACE / R / click to restart", (WIDTH // 2, 400))

        pygame.display.update()


if __name__ == "__main__":
    main()
