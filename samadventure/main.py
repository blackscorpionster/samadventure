import pygame.font
from enemysprite import EnemySprite
import sys
from datetime import datetime
from background import *
from config import *
from math import ceil
from random import choice

def draw_score(new_count):
    game_score = alg_font.render(f"Score {new_count}", False, (64,64,64))
    screen.blit(game_score, game_score.get_rect(topright=(SCREEN_SIZE[0]-50, 10)))


def game_start(con: pygame.joystick.JoystickType = None):
    # game title and screens
    game_title = alg_font.render(GAME_TITLE, False, (64, 64, 64))
    game_title_rect = game_title.get_rect(center=(400, 200))

    game_text = alg_font.render("Hit return to start", False, (64, 64, 64))
    game_text_rect = game_text.get_rect(center=(400, 400))

    game_init_screen = pygame.surface.Surface(size)
    game_init_screen_rect = game_init_screen.get_rect(topleft=(0, 0))
    background_sprite.draw(game_init_screen)

    game_init_screen.blit(game_title, game_title_rect)
    game_init_screen.blit(game_text, game_text_rect)

    # Joystick info
    if con:
        joystick_info = alg_font.render(f"Joystick type {con.get_name()}", False, (64, 64, 64))
        joystick_info_rect = game_text.get_rect(center=(400, 600))
        game_init_screen.blit(joystick_info, joystick_info_rect)

    screen.blit(game_init_screen, game_init_screen_rect)


def game_over(total_zombies_killed: int):
    game_title = alg_font.render("Thou art dead", False, (64, 64, 64))
    game_title_rect = game_title.get_rect(center=(400, 200))

    game_zombie_count = alg_font.render(f"Thou dispatched {total_zombies_killed} spawn of the devil", False, (64, 64, 64))
    game_zombie_count_rect = game_title.get_rect(center=(400, 300))

    game_text = alg_font.render("Hit return to start a new game", False, (64, 64, 64))
    game_text_rect = game_text.get_rect(center=(400, 400))

    game_over_screen = pygame.surface.Surface(size)
    game_init_screen_rect = game_over_screen.get_rect(topleft=(0, 0))
    background_sprite.draw(game_over_screen)
    game_over_screen.blit(game_title, game_title_rect)
    game_over_screen.blit(game_zombie_count, game_zombie_count_rect)
    game_over_screen.blit(game_text, game_text_rect)

    screen.blit(game_over_screen, game_init_screen_rect)


def init_hero(hero_container: pygame.sprite.GroupSingle, joystick: pygame.joystick.JoystickType = None) -> pygame.sprite.GroupSingle:
    hero_container.empty()
    hero_container = pygame.sprite.GroupSingle()
    hero = CharacterSprite("hero", ["Idle", "Walk", "Jump", "Dead", "Gravestone"], [10, 8, 12, 1, 1], joystick)
    hero.ground_rect = ground_rect
    hero.rect.bottom = ground_rect.top
    hero_container.add(hero)
    return hero_container


pygame.init()
pygame.joystick.init()

frame_count = 0
dead_count = 0
game = False
size = screen_width, screen_height = SCREEN_SIZE
no_platform_choices = [1, 2, 3]

pygame.display.set_caption(GAME_TITLE)
screen = pygame.display.set_mode(size)
clock = pygame.time.Clock()

# game init and over tiles
alg_font = pygame.font.Font("alagard.ttf", 40)

# Inert objects, to be dragged out of the screen as the character moves forward
inert_sprites = pygame.sprite.Group()

# background
background_sprite = pygame.sprite.Group()
background = Background(0)
background_sprite.add(background)
bg_tiles = ceil(screen_width / background.rect.width) + 1
for bgi in range(1, bg_tiles):
    background = Background(bgi)
    background_sprite.add(background)

# ground / floor
ground_sprites = pygame.sprite.Group()
ground_tile = Ground(0)
ground_rect = ground_tile.rect
ground_sprites.add(ground_tile)
ground_tiles = ceil(screen_width / ground_rect.width) + 1
for gri in range(1, ground_tiles):
    ground_tile = Ground(gri)
    ground_sprites.add(ground_tile)

# hero
hero_sprite = pygame.sprite.GroupSingle()

# enemy
enemies_sprites = pygame.sprite.Group()
enemy_timer = pygame.USEREVENT + 1

# starting platform
starting_platform_sprite = pygame.sprite.GroupSingle()
starting_platform_sprite.add(StartPlatform())

# midair platforms
midair_platforms = pygame.sprite.Group()

joysticks = []

# timers
pygame.time.set_timer(enemy_timer, 3000)

def spawn_enemy():
    enemy = EnemySprite("enemy", ["Walk", "Dead", "Gravestone"], [10, 1, 1], "right_to_left")
    enemy.rect.bottom = ground_rect.top
    return enemy


def check_collision_with_enemies(character: CharacterSprite, enemy_sprite_group) -> int:
    collisions: list[EnemySprite] = pygame.sprite.spritecollide(character, enemy_sprite_group, False)
    new_killed = 0
    for enemy_sprite in collisions:
        if (enemy_sprite.action == "Dead" or enemy_sprite.action == "Rip") or \
                (character.action == "Dead" or character.action == "Rip"):
            return 0

        e_width = enemy_sprite.rect.width / 1.2
        e_mid_bottom = enemy_sprite.rect.midbottom

        c_width = character.rect.width / 1.2
        c_mid_bottom = character.rect.midbottom

        # character is jumping and the bottom is above the top of th enemy
        # and the character's center is at the center of the enemy
        if character.rect.bottom >= enemy_sprite.rect.top \
                and not character.reached_ground \
                and (c_mid_bottom[0] - e_width) < e_mid_bottom[0] < (c_mid_bottom[0] + e_width):
            enemy_sprite.lives -= 1
            enemy_sprite.action = "Dead"
            enemy_sprite.play_dead_animation()
            new_killed += 1
        else:
            if (e_mid_bottom[0] - c_width) < c_mid_bottom[0] < (e_mid_bottom[0] + c_width):
                character.lives -= 1
                character.action = "Dead"
                character.advancing = ""

    return new_killed


def move_inert_objects(enemies: pygame.sprite.Group):
    for inert_enemy in enemies.sprites():
        if inert_enemy.action == "Dead" or inert_enemy.action == "Rip":
            inert_sprites.add(inert_enemy)
            enemies.remove(inert_enemy)


def check_platform_collision(character_sprite: CharacterSprite, platform_group):
    platforms: list[StartPlatform] = platform_group.sprites()
    for platform_to_check in platforms:
        if character_sprite.rect.colliderect(platform_to_check.rect):
            if not character_sprite.reached_ground:
                # gravity > 0 means the character is falling, do not detect collision when user going up
                if character_sprite.gravity > 0 and character_sprite.rect.bottom >= platform_to_check.rect.top:
                    character_sprite.rect.bottom = platform_to_check.rect.top
                    character_sprite.action = "Idle"
                    character_sprite.reached_ground = True


# forest bg sound
forest_sound = pygame.mixer.Sound("sounds/forest_bg.mp3")
forest_sound.set_volume(0.1)
forest_sound.play(-1)


while True:
    # count frames
    frame_count += 1

    # 60 loops per sec (FPS)
    clock.tick(FPS)

    keys = pygame.key.get_pressed()

    for event in pygame.event.get():
        if event.type == pygame.QUIT or keys[pygame.K_ESCAPE]:
            print("End time: ", datetime.now(), "Loops/s (FPS): ", frame_count)
            sys.exit(0)

        # custom events only check when game has started
        if event.type == enemy_timer and game:
            new_enemy = spawn_enemy()
            enemies_sprites.add(new_enemy)

        if event.type == pygame.JOYDEVICEADDED:
            print("Joystick found", event)
            joy = pygame.joystick.Joystick(event.device_index)
            joysticks.append(joy)

    # check the number of screens advanced and check if platforms should be drawn on the next screen
    if hero_sprite.sprite:
        screens_advanced = int(hero_sprite.sprite.steps / screen_width)
        # print("Steps advanced", hero_sprite.sprite.steps, screens_advanced, screens_advanced%2)
        if screens_advanced%2 == 0 and len(midair_platforms.sprites()) == 0:
            # add x platforms, from 1 to 3
            platforms = choice(no_platform_choices)
            print("Generate x platforms", platforms)
            for pidx in range(platforms):
                mid_air_platform = Platform(pidx)
                platform_xpos = screen_width + (mid_air_platform.rect.width * pidx)
                print(f"Platform ${pidx}, located at ${platform_xpos}")
                mid_air_platform.rect.left = platform_xpos
                #mid_air_platform.rect.bottom
                midair_platforms.add(mid_air_platform)


    # Joystick buttons
    controller: pygame.joystick.JoystickType = joysticks[0] if joysticks else None

    # game end or game start
    if (keys[pygame.K_RETURN] or (controller and controller.get_button(9))) and not game:
        game = True
        # start a new hero with starting lives and position
        hero_sprite = init_hero(hero_sprite, controller)
        enemies_sprites.empty()
        dead_count = 0

    if not game:
        if not hero_sprite.sprites():
            game_start(controller)
        else:
            # The hero dies, display game over screen
            if hero_sprite.sprite.action == "Rip":
                game_over(dead_count)
    else:
        # Draw a clean background
        background_sprite.draw(screen)
        ground_sprites.draw(screen)
        starting_platform_sprite.draw(screen)
        midair_platforms.draw(screen)

        # Draw character / enemies and dead enemies
        inert_sprites.draw(screen)
        enemies_sprites.draw(screen)
        hero_sprite.draw(screen)
        hero_sprite.update()

        # ground and background control. We need the last element in the object to check the far right position
        background_sprite.update(hero_sprite)
        ground_sprites.update(hero_sprite)
        midair_platforms.update(hero_sprite.sprite)

        enemies_sprites.update(hero_sprite.sprite)
        inert_sprites.update(hero_sprite.sprite)
        starting_platform_sprite.update(hero_sprite.sprite)

        # if an enemy is dead, move it out of the enemies and add it to the inert group to avoid collitions
        move_inert_objects(enemies_sprites)
        dead_count += check_collision_with_enemies(hero_sprite.sprite, enemies_sprites)
        check_platform_collision(hero_sprite.sprite, starting_platform_sprite)
        check_platform_collision(hero_sprite.sprite, midair_platforms)

        # score and state
        draw_score(dead_count)

        # is the hero dead for real?
        if hero_sprite.sprite.action == "Rip":
            game = False

    # update screen
    pygame.display.update()
