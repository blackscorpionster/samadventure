import pygame
from charactersprite import CharacterSprite
from config import *


class Ground(pygame.sprite.Sprite):
    def __init__(self, tile_id: int):
        super().__init__()

        self.image = pygame.image.load("field/Tiles/2.png").convert()
        self.rect = self.image.get_rect()
        self.screen_width = SCREEN_SIZE[0]
        self.id = tile_id
        self.action = None

        # position the ground on the screen
        self.rect.left = (self.id * self.rect.width) # - self.offset
        self.rect.top = SCREEN_SIZE[1] - self.rect.height
        self.current_scroll = 0

    def update(self, character: pygame.sprite.GroupSingle):
        # detect movement from the character and moves the background
        sprite: CharacterSprite = character.sprite
        if sprite.advancing == "Right" and sprite.move_x == 0:
            self.current_scroll -= GROUND_SCROLL_SPEED
            self.rect.left = self.rect.width * self.id + self.current_scroll
            # helps with the dead zombies
            self.action = "Moving"

        # the right of the image has reached the left edge, move the image
        # to the right
        if abs(self.current_scroll) > self.rect.width:
            self.current_scroll = 0

        else:
            self.action = None


class Background(pygame.sprite.Sprite):
    def __init__(self, tile_id: int):
        super().__init__()

        # background
        self.image: pygame.image = pygame.image.load("field/BG/BG.png").convert()
        self.rect = self.image.get_rect()
        self.id = tile_id

        # position the background on the screen
        self.rect.left = self.id * self.rect.width
        self.current_scroll = 0

    def update(self, character: pygame.sprite.GroupSingle):
        # detect movement from the character and moves the background
        sprite: CharacterSprite = character.sprite
        if sprite.advancing == "Right" and sprite.move_x == 0:
            self.current_scroll -= BACKGROUND_SCROLL_SPEED
            self.rect.left = self.rect.width * self.id + self.current_scroll

        # the right of the image has reached the left edge, move the image
        # to the right
        if abs(self.current_scroll) > self.rect.width:
            self.current_scroll = 0


class StartPlatform(pygame.sprite.Sprite):
    def __init__(self):
        super().__init__()

        surface = pygame.image.load("field/Tiles/15.png").convert_alpha()

        self.image = surface
        self.rect = surface.get_rect()

        self.rect.left = 0
        self.rect.top = 400

    def update(self, character: CharacterSprite) -> None:
        if character.advancing == "Right" and ((character.rect.left+50) > self.rect.right):
            self.rect.right = -10
            character.reached_ground = False

        if character.action == "Dead":
            self.rect.left = 0


class Platform(pygame.sprite.Sprite):
    def __init__(self, idx):
        super().__init__()

        self.idx = idx
        self.image = pygame.image.load("field/Tiles/14.png")
        self.rect = self.image.get_rect()
        self.rect.left = 800
        self.rect.top = 400

    def update(self, character: CharacterSprite) -> None:
        if character.advancing == "Right" and character.move_x == 0:
            self.rect.left -= CHARACTER_SPEED

        if self.rect.right < 0:
            print("Platform killed")
            self.kill()
