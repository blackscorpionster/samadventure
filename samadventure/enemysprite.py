import pygame
import pygame.sprite
from pygame import Rect
from config import *
from charactersprite import *

class EnemySprite(pygame.sprite.Sprite):
    def __init__(self, character_type, actions, frames, orientation="left_to_right"):
        super().__init__()

        self.sprites = {}
        self.type = character_type
        self.size = ENEMY_SIZE_SCALE  # scaling

        # default action "Walk"
        self.action = actions[0]
        self.current_animation_frame = {}

        # create each of the images for the actions in action
        for f_index in range(len(actions)):
            action_name = actions[f_index]
            self.__create_sprites(action_name, frames[f_index])
            self.current_animation_frame[action_name] = 1

        self.time_after_death = 0
        self.lives = ENEMY_LIVES
        self.gravity = 0
        self.speed = ENEMY_SPEED
        self.move_x = 0
        self.image_orientation = orientation
        self.image = self.get_image(actions[0], 1)
        self.rect: Rect = self.image.get_rect()

        # Locates the zombie on the screen
        self.rect.left = SCREEN_SIZE[0]
        self.screen_width = SCREEN_SIZE[0]

    def check_destroy(self, hero):
        if hero.advancing == "Right" and hero.move_x == 0:
            self.rect.left -= CHARACTER_SPEED

        if self.rect.right <= 0:
            self.kill()

    def __create_sprites(self, action, frames):
        self.sprites[action] = {}
        self.sprites[action]["left_to_right"] = {}
        self.sprites[action]["right_to_left"] = {}

        # frames start with 1 to make it simpler to name the files, e.g
        # Walk (1).png, Walk (2).png, etc...
        for frame in range(0, frames):
            sprite_id = frame + 1
            path = f"{self.type}/{action} ({sprite_id}).png"

            image = pygame.image.load(path)
            if self.size is not None:
                w_size = image.get_width()*self.size
                h_size = image.get_height()*self.size
                image = pygame.transform.scale(image, (w_size, h_size))

            image = image.convert_alpha()
            self.sprites[action]["left_to_right"][sprite_id] = {}
            self.sprites[action]["right_to_left"][sprite_id] = {}
            self.sprites[action]["left_to_right"][sprite_id] = image
            self.sprites[action]["right_to_left"][sprite_id] = pygame.transform.flip(image, True, False)

    def get_image(self, action, image_id):
        return self.sprites[action][self.image_orientation][image_id]

    # use self.get_image so that orientation can be resolved automatically
    def play_walk_animation(self):
        if self.action == "Walk":

            # move the character
            self.rect.left += self.move_x

            # there are no Walk animations
            if not ("Walk" in self.current_animation_frame):
                self.image = self.get_image("Idle", 1)
            else:
                # play the walking animation
                walk_index = self.current_animation_frame["Walk"]
                self.image = self.get_image("Walk", int(walk_index))

                walk_index += 0.20
                if walk_index > len(self.sprites["Walk"][self.image_orientation]):
                    walk_index = 1

                self.current_animation_frame["Walk"] = walk_index

    def play_dead_animation(self):
        if self.time_after_death <= 0:
            print("Killed and set to the bottom")
            self.image = self.get_image("Dead", 1)
            dead_rect = self.image.get_rect()

            # Add contact with the ground so that collision can be detected
            dead_rect.bottom = self.rect.bottom+1
            dead_rect.left = self.rect.left
            self.rect = dead_rect
        else:
            print("Already Dead")

    def play_gravestone_animation(self):
        if "Gravestone" in self.current_animation_frame:
            self.image_orientation = "left_to_right"
            self.image = self.get_image("Gravestone", 1)
            rip_rect = self.image.get_rect()
            rip_rect.bottom = self.rect.bottom
            rip_rect.left = self.rect.left
            self.rect = rip_rect
        self.action = "Rip"

    def update(self, character: CharacterSprite):
        if self.action == "Rip":
            self.check_destroy(character)
            return

        if self.action == "Dead":
            self.check_destroy(character)
            if self.time_after_death >= ENEMY_TURN_TO_GRAVE_AFTER_DEAD_TIME:
                if self.lives == 0:
                    self.play_gravestone_animation()
                else:
                    # there is no more to do with the dead zombie?
                    pass
            else:
                self.time_after_death += 1
            return

        self.auto_update(character)

    def auto_update(self, character):
        self.move_x = 0
        self.action = "Walk"

        if character.advancing == "Right" and character.move_x == 0:
            self.move_x -= self.speed / 2 + CHARACTER_SPEED
        else:
            self.move_x -= self.speed / 2

        self.play_walk_animation()
        if self.rect.right <= -10:
            self.kill()

