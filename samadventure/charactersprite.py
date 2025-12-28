import pygame
import pygame.sprite
import pygame.joystick
from pygame import Rect
from config import *


class CharacterSprite(pygame.sprite.Sprite):
    def __init__(self,
                 character_type,
                 actions,
                 frames,
                 joystick: pygame.joystick.JoystickType = None,
                 orientation="left_to_right",
                 ):

        super().__init__()

        self.sprites = {}
        self.type = character_type
        self.size = CHARACTER_SIZE_SCALE  # scaling

        # default action
        self.action = actions[0]
        self.current_animation_frame = {}

        # create each of the images for the actions in action
        for f_index in range(len(actions)):
            action_name = actions[f_index]
            self.__create_sprites(action_name, frames[f_index])
            self.current_animation_frame[action_name] = 1

        self.time_after_death = 0
        self.lives = CHARACTER_LIVES
        self.gravity = 0
        self.speed = CHARACTER_SPEED
        self.move_x = 0
        self.steps = 0
        self.advancing = ""
        self.reached_ground = True
        self.image_orientation = orientation
        self.image = self.get_image(actions[0], 1)
        self.rect: Rect = self.image.get_rect()

        # initial position on the screen
        self.rect.left = CHARACTER_INITIAL_POSITION

        # aux: keep it here while the game class is created and then this
        # character class can inherit from the game class and use these objects
        self.ground_rect = None
        self.screen_width = SCREEN_SIZE[0]

        # sounds
        self.jump_sound = pygame.mixer.Sound("sounds/jump.mp3")
        self.jump_sound.set_volume(0.3)
        self.joystick = joystick

    # Main functions

    def update(self):
        if self.action == "Rip":
            self.check_destroy()
            return

        if self.action == "Dead":
            self.check_destroy()
            self.play_dead_animation()
            self.check_revival()
            return

        # move the character, the character can also move sideways in the air
        self.rect.left += self.move_x

        if self.reached_ground:
            if self.move_x == 0 and self.advancing == "":
                self.action = "Idle"
            else:
                self.action = "Walk"
        else:
            self.gravity += 1
            self.rect.bottom += self.gravity

        # place the character on the ground
        if self.rect.bottom > self.ground_rect.top:
            self.rect.bottom = self.ground_rect.top
            self.reached_ground = True

        self.check_input()
        self.play_walk_animation()
        self.play_jump_animation()
        self.play_idle_animation()

    def check_input(self):
        keys = pygame.key.get_pressed()
        self.move_x = 0
        self.advancing = ""

        # **** Joysticks
        horizontal_joy = None
        if self.joystick:
            horizontal_joy = self.joystick.get_axis(0)

        # if horizontal_joy and abs(horizontal_joy) > 0.005:
        #     print("Axis = 0 -> right and left", horizontal_joy)

        # move the image left or right
        # if keys[pygame.K_RIGHT] and self.rect.right < self.screen_width and self.action not in ('Dead', 'Rip'):
        if (keys[pygame.K_RIGHT] or (horizontal_joy and horizontal_joy > 0.005)) and\
                self.rect.right < self.screen_width and self.action not in ('Dead', 'Rip'):
            self.advancing = "Right"
            self.steps += self.speed

            # the character is moving sideways in the air so it's jumping not walking
            if self.reached_ground:
                self.action = "Walk"

            if self.rect.right >= self.screen_width/2:
                self.move_x = 0
            else:
                self.move_x = self.speed

            self.image_orientation = "left_to_right"

        # move the image left or right
        # if keys[pygame.K_LEFT] and self.rect.left > 0:
        if (keys[pygame.K_LEFT] or (horizontal_joy and horizontal_joy < -0.005)) and self.rect.left > 0:
            self.advancing = "Left"
            if self.reached_ground:
                self.action = "Walk"

            self.move_x = -self.speed
            self.image_orientation = "right_to_left"

        # (Jump) only allow the character to reach the middle of the screen on the vertical
        controller_jump = None
        if self.joystick:
            controller_jump = self.joystick.get_button(0) or\
                              self.joystick.get_button(1) or\
                              self.joystick.get_button(2) or\
                              self.joystick.get_button(3)
        if (keys[pygame.K_SPACE] or controller_jump) and self.reached_ground and self.action != "Dead":
            self.jump()

    def jump(self):
        self.gravity = -25
        self.reached_ground = False
        self.action = "Jump"
        self.jump_sound.play()

    # Animations
    # use self.get_image so that orientation can be resolved automatically
    def play_walk_animation(self):
        if self.action == "Walk" and self.reached_ground:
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

    # use self.get_image so that orientation can be resolved automatically
    def play_jump_animation(self):
        if self.action == "Jump":
            # animation
            if not "Jump" in self.current_animation_frame:
                self.image = self.get_image("Idle", 1)
            else:
                jump_index = self.current_animation_frame["Jump"]
                self.image = self.get_image("Jump", int(jump_index))
                jump_index += 0.28
                if jump_index > len(self.sprites["Jump"][self.image_orientation]):
                    jump_index = 1
                self.current_animation_frame["Jump"] = jump_index

    # use self.get_image so that orientation can be resolved automatically
    def play_idle_animation(self):
        # the user is on the floor, play idle animation and is not walking
        if self.action == "Idle" and self.reached_ground:
            idle_index = self.current_animation_frame["Idle"]
            self.image = self.get_image("Idle", int(idle_index))

            # slowly reaches the next index until len(self.sprites)
            idle_index += 0.15
            if idle_index > len(self.sprites["Idle"][self.image_orientation]):
                idle_index = 1

            self.current_animation_frame["Idle"] = idle_index

    def play_dead_animation(self):
        # Renders the dead animation once only while the character
        # revives
        if self.time_after_death == 0:
            self.image = self.get_image("Dead", 1)
            dead_rect = self.image.get_rect()
            dead_rect.bottom = self.ground_rect.top + 1
            dead_rect.left = self.rect.left
            self.rect = dead_rect  # .bottom = self.ground_rect.top

        self.time_after_death += 1

    def play_gravestone_animation(self):
        if "Gravestone" in self.current_animation_frame:
            self.image_orientation = "left_to_right"
            self.image = self.get_image("Gravestone", 1)
            rip_rect = self.image.get_rect()
            rip_rect.bottom = self.ground_rect.top + 1
            rip_rect.left = self.rect.left
            self.rect = rip_rect
        self.action = "Rip"

    # aux

    def check_destroy(self):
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
            path = f"{self.type}/{action}/{action} ({sprite_id}).png"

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

    def check_revival(self):
        # Dead actions and lives
        if self.time_after_death >= CHARACTER_REVIVAL_TIME:
            if self.lives == 0:
                self.play_gravestone_animation()
            else:
                self.time_after_death = 0
                self.action = "Idle"
                self.image = self.get_image("Idle", 1)
                self.rect = self.image.get_rect()
                self.rect.bottom = self.ground_rect.top
                self.reached_ground = True
