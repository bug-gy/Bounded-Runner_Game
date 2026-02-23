import pygame
import random
import sys

pygame.init()
pygame.mixer.init()

win_w = 900
win_h = 500
screen = pygame.display.set_mode((win_w, win_h))
clock = pygame.time.Clock()
pygame.display.set_caption("Endless Runner")

FONT = pygame.font.SysFont("consolas", 24)

GROUND_Y = 430

BLACK = (0, 0, 0)
WHITE = (240, 240, 240)

def clamp(v, a, b):
    return max(a, min(b, v))

def load_img(path, size=None):
    img = pygame.image.load(path).convert_alpha()
    if size:
        img = pygame.transform.smoothscale(img, size)
    return img

bg_img = load_img("assets/img/bg.jpg", (win_w, win_h))
hero_img = load_img("assets/img/hero.png", (60, 70))
enemy_img = load_img("assets/img/enemy.png", (50, 60))
plat_img = load_img("assets/img/platform.png", (100, 10))

sfx_jump = pygame.mixer.Sound("assets/sfx/jump.wav")
sfx_stomp = pygame.mixer.Sound("assets/sfx/stomp.wav")
sfx_hit = pygame.mixer.Sound("assets/sfx/hit.wav")
sfx_shoot = pygame.mixer.Sound("assets/sfx/shoot.wav")
sfx_gameover = pygame.mixer.Sound("assets/sfx/gameover.wav")

for s in (sfx_jump, sfx_stomp, sfx_hit, sfx_shoot, sfx_gameover):
    s.set_volume(0.5)

try:
    pygame.mixer.music.load("assets/music/loop.ogg")
    pygame.mixer.music.set_volume(0.35)
    pygame.mixer.music.play(-1)
except:
    pass

class BULLET:
    def __init__(self, x, y, speed):
        self.r = 4
        self.x = x
        self.y = y
        self.speed = speed
        self.rect = pygame.Rect(int(self.x - self.r), int(self.y - self.r), self.r * 2, self.r * 2)

    def update(self):
        self.x -= self.speed
        self.rect.topleft = (int(self.x - self.r), int(self.y - self.r))

    def draw(self):
        pygame.draw.rect(screen, (255, 255, 120), self.rect)

class ENEMY:
    def __init__(self, platform, base_speed):
        self.w = 40
        self.h = 50
        self.platform = platform
        self.x = platform.x + random.randint(20, max(20, platform.w - self.w - 20))
        self.y = platform.y - self.h
        self.alive = True
        self.cooldown = random.randint(35, 90)
        self.bullet_speed = base_speed + 3
        self.rect = pygame.Rect(int(self.x), int(self.y), self.w, self.h)
        self.ammo = 3

    def update(self, base_speed, bullets):
        if not self.alive:
            return

        self.bullet_speed = base_speed + 3

        self.cooldown -= 1
        self.cooldown -= 1
        if self.cooldown <= 0 and self.ammo > 0:
            bx = self.x - 2
            by = self.y + self.h // 2
            bullets.append(BULLET(bx, by, self.bullet_speed))
            self.ammo -= 1
            self.cooldown = random.randint(45, 105)

        self.rect.topleft = (int(self.x), int(self.y))

    def draw(self):
        if self.alive:
            screen.blit(enemy_img, (int(self.x), int(self.y)))

class PLATFORM:
    def __init__(self, x, y, w, h, speed, is_base=False):
        self.x = x
        self.y = y
        self.w = w
        self.h = h
        self.speed = speed
        self.is_base = is_base
        self.rect = pygame.Rect(int(self.x), int(self.y), self.w, self.h)
        self.enemy = None
        if not is_base:
            self.img = pygame.transform.smoothscale(plat_img, (self.w, self.h))

    def update(self):
        self.x -= self.speed
        self.rect.topleft = (int(self.x), int(self.y))
        if self.enemy and self.enemy.alive:
            self.enemy.x -= self.speed
            self.enemy.y = self.y - self.enemy.h
            self.enemy.rect.topleft = (int(self.enemy.x), int(self.enemy.y))

    def draw(self):
        if self.is_base:
            pygame.draw.rect(screen, (139, 90, 43), self.rect)
        else:
            screen.blit(self.img, (int(self.x), int(self.y)))
        if self.enemy:
            self.enemy.draw()

class HERO:
    def __init__(self):
        self.w = 45
        self.h = 55
        self.x = 140
        self.y = GROUND_Y - self.h
        self.velx = 0
        self.vely = 0
        self.speed = 6
        self.jump_v = -20
        self.double_jump_v = -20
        self.gravity = 1
        self.fast_fall = 2
        self.on_ground = False
        self.jumps_left = 2
        self.rect = pygame.Rect(int(self.x), int(self.y), self.w, self.h)
        self.prev_rect = self.rect.copy()
        self.alive = True

    def jump(self):
        if self.jumps_left > 0:
            if self.on_ground:
                self.vely = self.jump_v
            else:
                self.vely = self.double_jump_v
            self.on_ground = False
            self.jumps_left -= 1
            sfx_jump.play()

    def update(self, keys, platforms, bullets):
        self.prev_rect = self.rect.copy()

        self.velx = 0
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            self.velx -= self.speed
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            self.velx += self.speed

        if keys[pygame.K_DOWN] or keys[pygame.K_s]:
            if not self.on_ground:
                self.vely += self.fast_fall

        self.x += self.velx
        self.x = clamp(self.x, 0, win_w - self.w)

        self.vely += self.gravity
        self.y += self.vely
        self.rect.topleft = (int(self.x), int(self.y))

        self.on_ground = False

        for p in platforms:
            if self.rect.colliderect(p.rect):
                if self.vely >= 0:
                    if self.prev_rect.bottom <= p.rect.top + 6:
                        self.y = p.rect.top - self.h
                        self.vely = 0
                        self.on_ground = True
                        self.jumps_left = 2
                        self.rect.topleft = (int(self.x), int(self.y))
                else:
                    if self.prev_rect.top >= p.rect.bottom - 6:
                        self.y = p.rect.bottom
                        self.vely = 0
                        self.rect.topleft = (int(self.x), int(self.y))

        for p in platforms:
            e = p.enemy
            if e and e.alive and self.rect.colliderect(e.rect):
                stomp = (self.vely >= 0) and (self.prev_rect.bottom <= e.rect.top + 6)
                if stomp:
                    e.alive = False
                    self.vely = -12
                    self.on_ground = False
                    self.jumps_left = max(self.jumps_left, 1)
                    sfx_stomp.play()
                    return True, 1
                else:
                    self.alive = False
                    sfx_hit.play()
                    return False, 0

        for b in bullets:
            if self.rect.colliderect(b.rect):
                self.alive = False
                sfx_hit.play()
                return False, 0

        if self.rect.top > win_h + 200:
            self.alive = False
            sfx_hit.play()
            return False, 0

        return True, 0

    def draw(self):
        screen.blit(hero_img, (int(self.x), int(self.y)))

def make_platform(prev_right, base_speed):
    gap = random.randint(90, 180)
    w = random.randint(150, 290)
    h = 17
    y_min = 240
    y_max = GROUND_Y - 30
    y = random.randint(y_min, y_max)
    x = prev_right + gap
    return PLATFORM(x, y, w, h, base_speed)

def reset_game():
    hero = HERO()
    base_speed = 6
    platforms = []
    bullets = []
    platforms.append(PLATFORM(-50, GROUND_Y, win_w + 400, 80, base_speed, is_base=True))
    last_right = platforms[0].rect.right

    for _ in range(6):
        p = make_platform(last_right, base_speed)
        platforms.append(p)
        last_right = p.rect.right

    for p in platforms[1:]:
        if random.random() < 0.45:
            p.enemy = ENEMY(p, base_speed)

    score_run = 0
    score_stomp = 0
    best = 0
    alive = True
    started = False
    return hero, platforms, bullets, base_speed, score_run, score_stomp, best, alive, started

hero, platforms, bullets, base_speed, score_run, score_stomp, best, alive, started = reset_game()

running = True
while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                running = False
            if event.key == pygame.K_r:
                hero, platforms, bullets, base_speed, score_run, score_stomp, best, alive, started = reset_game()
            if event.key == pygame.K_UP or event.key == pygame.K_SPACE or event.key == pygame.K_w:
                started = True
                if alive:
                    hero.jump()

    clock.tick(60)
    keys = pygame.key.get_pressed()

    if started and alive:
        total_score = score_run + score_stomp * 200
        base_speed = 6 + int(total_score / 900)
        base_speed = clamp(base_speed, 6, 14)

        for p in platforms:
            p.speed = base_speed
            p.update()

        for p in platforms:
            if p.enemy:
                p.enemy.update(base_speed, bullets)

        for b in bullets:
            b.update()

        bullets = [b for b in bullets if b.rect.right > -50 and b.rect.left < win_w + 50]

        platforms = [p for p in platforms if p.rect.right > -250]

        if len(platforms) == 0:
            platforms.append(PLATFORM(-50, GROUND_Y, win_w + 400, 80, base_speed, is_base=True))

        last_right = max(p.rect.right for p in platforms)
        while last_right < win_w + 600:
            p = make_platform(last_right, base_speed)
            if random.random() < 0.45:
                p.enemy = ENEMY(p, base_speed)
            platforms.append(p)
            last_right = p.rect.right

        ok, gained = hero.update(keys, platforms, bullets)
        score_stomp += gained

        if not ok:
            alive = False
            sfx_gameover.play()
            best = max(best, score_run + score_stomp * 200)

        score_run += 1

    screen.blit(bg_img, (0, 0))

    for p in platforms:
        p.draw()

    for b in bullets:
        b.draw()

    hero.draw()

    if not started:
        t1 = FONT.render("SPACE/UP/W to start & jump (double jump)", True, WHITE)
        t2 = FONT.render("A/D or LEFT/RIGHT to move, S/DOWN to fast-fall", True, WHITE)
        t3 = FONT.render("Stomp enemies for points, avoid bullets", True, WHITE)
        t4 = FONT.render("R restart, ESC quit", True, WHITE)
        screen.blit(t1, (20, 20))
        screen.blit(t2, (20, 50))
        screen.blit(t3, (20, 80))
        screen.blit(t4, (20, 110))
    else:
        total = score_run + score_stomp * 200
        s1 = FONT.render(f"score: {total}", True, WHITE)
        s2 = FONT.render(f"stomps: {score_stomp}", True, WHITE)
        s3 = FONT.render(f"best: {max(best, total) if alive else best}", True, WHITE)
        screen.blit(s1, (20, 20))
        screen.blit(s2, (20, 50))
        screen.blit(s3, (20, 80))

        if not alive:
            g1 = FONT.render("GAME OVER", True, WHITE)
            g2 = FONT.render("Press R to restart", True, WHITE)
            screen.blit(g1, (win_w // 2 - g1.get_width() // 2, 180))
            screen.blit(g2, (win_w // 2 - g2.get_width() // 2, 220))

    pygame.display.update()

pygame.quit()
sys.exit()
