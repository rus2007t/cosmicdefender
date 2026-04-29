import tkinter as tk
from tkinter import messagebox, simpledialog
import random
import math
import time
import json
import os
from enum import Enum
from dataclasses import dataclass
from typing import List, Tuple, Optional
from PIL import Image, ImageDraw, ImageTk, ImageFilter
import io

class GameState(Enum):
    MAIN_MENU = 0
    PLAYING = 1
    GAME_OVER = 2
    PAUSED = 3
    SHOP = 4

class EnemyType(Enum):
    NORMAL = 0
    FAST = 1
    STRONG = 2
    ELITE = 3
    BOSS = 4

class PowerUpType(Enum):
    HEALTH = 0
    SHIELD = 1
    DAMAGE = 2
    FIRERATE = 3
    SPEED = 4
    WEAPON = 5
    COIN = 6

class SkinType(Enum):
    DEFAULT = "default"
    NINJA = "ninja"
    CYBER = "cyber"
    FLAME = "flame"
    ICE = "ice"
    GALAXY = "galaxy"
    GOLDEN = "golden"
    NEON = "neon"
    CRYSTAL = "crystal"
    INFERNO = "inferno"

@dataclass
class Color:
    r: int
    g: int
    b: int
    a: int = 255
    
    def to_hex(self):
        """Возвращает HEX цвет без альфа-канала (для Tkinter)"""
        return f'#{max(0, min(255, self.r)):02x}{max(0, min(255, self.g)):02x}{max(0, min(255, self.b)):02x}'
    
    def to_hex_alpha(self):
        """Возвращает HEX цвет с альфа-каналом (только для Pillow)"""
        return f'#{max(0, min(255, self.r)):02x}{max(0, min(255, self.g)):02x}{max(0, min(255, self.b)):02x}{max(0, min(255, self.a)):02x}'
    
    def to_rgba(self):
        return (self.r, self.g, self.b, self.a)
    
    def blend(self, other, factor: float = 0.5):
        """Смешивание двух цветов"""
        r = int(self.r * (1 - factor) + other.r * factor)
        g = int(self.g * (1 - factor) + other.g * factor)
        b = int(self.b * (1 - factor) + other.b * factor)
        a = int(self.a * (1 - factor) + other.a * factor)
        return Color(r, g, b, a)
    
    def lighten(self, factor: float = 0.3):
        """Осветлить цвет"""
        r = min(255, int(self.r * (1 + factor)))
        g = min(255, int(self.g * (1 + factor)))
        b = min(255, int(self.b * (1 + factor)))
        return Color(r, g, b, self.a)
    
    def darken(self, factor: float = 0.3):
        """Затемнить цвет"""
        r = max(0, int(self.r * (1 - factor)))
        g = max(0, int(self.g * (1 - factor)))
        b = max(0, int(self.b * (1 - factor)))
        return Color(r, g, b, self.a)
    
    def with_alpha(self, alpha: int):
        """Возвращает цвет с указанной прозрачностью"""
        return Color(self.r, self.g, self.b, alpha)

COLORS = {
    'BLACK': Color(0, 0, 0),
    'WHITE': Color(255, 255, 255),
    'RED': Color(255, 0, 0),
    'GREEN': Color(0, 255, 0),
    'BLUE': Color(0, 120, 255),
    'YELLOW': Color(255, 255, 0),
    'PURPLE': Color(180, 0, 255),
    'ORANGE': Color(255, 165, 0),
    'CYAN': Color(0, 255, 255),
    'DARK_BLUE': Color(0, 0, 80),
    'DARK_RED': Color(139, 0, 0),
    'DARK_GREEN': Color(0, 100, 0),
    'GRAY': Color(128, 128, 128),
    'LIGHT_BLUE': Color(100, 150, 255),
    'LIGHT_GREEN': Color(100, 255, 100),
    'LIGHT_RED': Color(255, 100, 100),
    'GOLD': Color(255, 215, 0),
    'PINK': Color(255, 105, 180),
    'TEAL': Color(0, 128, 128),
    'LAVENDER': Color(230, 230, 250),
    'DEEP_PURPLE': Color(75, 0, 130),
    'ELECTRIC_BLUE': Color(0, 191, 255),
    'FIRE_ORANGE': Color(255, 69, 0),
    'ICE_BLUE': Color(173, 216, 230),
    'SPACE_PURPLE': Color(147, 112, 219),
    'GALAXY_BLUE': Color(25, 25, 112),
    'NEON_GREEN': Color(57, 255, 20),
    'NEON_PINK': Color(255, 20, 147),
    'NEON_BLUE': Color(0, 247, 255),
    'CRYSTAL': Color(200, 230, 255, 200),
    'INFERNO_RED': Color(255, 40, 0),
    'INFERNO_ORANGE': Color(255, 140, 0),
    'COSMIC_PURPLE': Color(100, 0, 200),
    'STARLIGHT': Color(220, 220, 255),
    'VOID_BLACK': Color(10, 10, 20),
    'NEBULA_PINK': Color(255, 100, 200),
    'QUANTUM_BLUE': Color(0, 180, 255)
}

SCREEN_WIDTH = 1000
SCREEN_HEIGHT = 750
FPS = 60
PLAYER_SPEED = 8
BULLET_SPEED = 12
ENEMY_SPEED = 3
STAR_COUNT = 150

class Particle:
    def __init__(self, x: float, y: float, color: Color, speed_x: float, speed_y: float, 
                 size: float, lifetime: int, fade: bool = True, grow: bool = False,
                 gravity: float = 0, color_change: Optional[List[Color]] = None):
        self.x = x
        self.y = y
        self.color = color
        self.original_color = color
        self.speed_x = speed_x
        self.speed_y = speed_y
        self.size = size
        self.lifetime = lifetime
        self.max_lifetime = lifetime
        self.fade = fade
        self.grow = grow
        self.gravity = gravity
        self.color_change = color_change if color_change else []
        self.original_size = size
    
    def update(self) -> bool:
        self.x += self.speed_x
        self.y += self.speed_y + self.gravity
        self.lifetime -= 1
        
        if self.color_change and len(self.color_change) > 1:
            progress = 1 - (self.lifetime / self.max_lifetime)
            color_idx = min(int(progress * len(self.color_change)), len(self.color_change) - 1)
            self.color = self.color_change[color_idx]
        
        if self.grow:
            self.size = self.original_size * (1 + (self.max_lifetime - self.lifetime) / self.max_lifetime)
        elif self.fade:
            self.size = max(0, self.size - 0.1)
        
        return self.lifetime > 0

class ParticleSystem:
    def __init__(self, canvas: tk.Canvas):
        self.particles: List[Particle] = []
        self.canvas = canvas
        self.particle_ids = []
    
    def add_explosion(self, x: float, y: float, color: Color, count: int = 25, size_mult: float = 1.0):
        color_change = [
            color,
            color.blend(COLORS['YELLOW'], 0.5),
            color.blend(COLORS['WHITE'], 0.7)
        ]
        
        for _ in range(count):
            angle = random.uniform(0, math.pi * 2)
            speed = random.uniform(2, 6) * size_mult
            speed_x = math.cos(angle) * speed
            speed_y = math.sin(angle) * speed
            size = random.uniform(2, 8) * size_mult
            lifetime = random.randint(20, 50)
            self.particles.append(Particle(x, y, color, speed_x, speed_y, size, lifetime, 
                                          color_change=color_change))
    
    def add_sparkle(self, x: float, y: float, color: Color, count: int = 5):
        for _ in range(count):
            angle = random.uniform(0, math.pi * 2)
            speed = random.uniform(1, 3)
            speed_x = math.cos(angle) * speed
            speed_y = math.sin(angle) * speed
            size = random.uniform(3, 7)
            lifetime = random.randint(30, 60)
            self.particles.append(Particle(x, y, color, speed_x, speed_y, size, lifetime, grow=True))
    
    def add_trail(self, x: float, y: float, color: Color, count: int = 3, size: float = 2.0):
        for _ in range(count):
            speed_x = random.uniform(-0.8, 0.8)
            speed_y = random.uniform(1, 4)
            particle_size = random.uniform(size * 0.5, size * 1.5)
            lifetime = random.randint(15, 30)
            self.particles.append(Particle(x, y, color, speed_x, speed_y, particle_size, lifetime))
    
    def update(self):
        for pid in self.particle_ids:
            self.canvas.delete(pid)
        self.particle_ids.clear()
        
        new_particles = []
        for particle in self.particles:
            if particle.update():
                new_particles.append(particle)
                color = particle.color.to_hex()
                
                if particle.lifetime < particle.max_lifetime * 0.5:
                    pid = self.canvas.create_oval(
                        particle.x - particle.size,
                        particle.y - particle.size,
                        particle.x + particle.size,
                        particle.y + particle.size,
                        fill=color, outline="", width=0,
                        stipple="gray50" if random.random() > 0.5 else ""
                    )
                else:
                    pid = self.canvas.create_oval(
                        particle.x - particle.size,
                        particle.y - particle.size,
                        particle.x + particle.size,
                        particle.y + particle.size,
                        fill=color, outline="", width=0
                    )
                self.particle_ids.append(pid)
        
        self.particles = new_particles

class Star:
    def __init__(self, width: int, height: int):
        self.x = random.randint(0, width)
        self.y = random.randint(0, height)
        self.speed = random.uniform(0.3, 2.0)
        self.size = random.uniform(1, 4)
        self.brightness = random.randint(100, 255)
        self.twinkle_speed = random.uniform(0.02, 0.05)
        self.twinkle_offset = random.uniform(0, math.pi * 2)
        self.color_variation = random.choice([
            COLORS['WHITE'], 
            COLORS['LIGHT_BLUE'],
            COLORS['CYAN'],
            COLORS['YELLOW']
        ])
    
    def update(self, height: int):
        self.y += self.speed
        if self.y > height:
            self.y = 0
            self.x = random.randint(0, SCREEN_WIDTH)
        
        self.brightness = 150 + int(100 * math.sin(time.time() * self.twinkle_speed + self.twinkle_offset))
    
    def draw(self, canvas: tk.Canvas, star_ids: List[int]):
        brightness = min(255, self.brightness)
        color = self.color_variation
        r = min(255, color.r * brightness // 255)
        g = min(255, color.g * brightness // 255)
        b = min(255, color.b * brightness // 255)
        color_hex = f'#{r:02x}{g:02x}{b:02x}'
        
        star_id = canvas.create_oval(
            self.x - self.size, self.y - self.size,
            self.x + self.size, self.y + self.size,
            fill=color_hex, outline=color_hex, width=1
        )
        star_ids.append(star_id)

class Nebula:
    def __init__(self, width: int, height: int):
        self.x = random.randint(-100, width + 100)
        self.y = random.randint(-100, height + 100)
        self.width = random.randint(200, 400)
        self.height = random.randint(150, 300)
        self.color = random.choice([
            COLORS['DEEP_PURPLE'],
            COLORS['DARK_BLUE'],
            COLORS['SPACE_PURPLE'],
            COLORS['GALAXY_BLUE']
        ])
        self.speed_x = random.uniform(-0.1, 0.1)
        self.speed_y = random.uniform(-0.05, 0.05)
    
    def update(self, width: int, height: int):
        self.x += self.speed_x
        self.y += self.speed_y
        
        if self.x < -200 or self.x > width + 200:
            self.speed_x *= -1
        if self.y < -200 or self.y > height + 200:
            self.speed_y *= -1
    
    def draw(self, canvas: tk.Canvas, nebula_ids: List[int]):
        for i in range(3):
            offset_x = random.randint(-20, 20)
            offset_y = random.randint(-20, 20)
            nebula_id = canvas.create_oval(
                self.x + offset_x - self.width//2,
                self.y + offset_y - self.height//2,
                self.x + offset_x + self.width//2,
                self.y + offset_y + self.height//2,
                fill="", outline=self.color.to_hex(), width=2
            )
            nebula_ids.append(nebula_id)

class StarField:
    def __init__(self, canvas: tk.Canvas, star_count: int = 150, nebula_count: int = 3):
        self.stars = [Star(SCREEN_WIDTH, SCREEN_HEIGHT) for _ in range(star_count)]
        self.nebulas = [Nebula(SCREEN_WIDTH, SCREEN_HEIGHT) for _ in range(nebula_count)]
        self.canvas = canvas
        self.star_ids = []
        self.nebula_ids = []
    
    def update(self):
        for star_id in self.star_ids:
            self.canvas.delete(star_id)
        for nebula_id in self.nebula_ids:
            self.canvas.delete(nebula_id)
        
        self.star_ids = []
        self.nebula_ids = []
        
        for nebula in self.nebulas:
            nebula.update(SCREEN_WIDTH, SCREEN_HEIGHT)
            nebula.draw(self.canvas, self.nebula_ids)
        
        for star in self.stars:
            star.update(SCREEN_HEIGHT)
            star.draw(self.canvas, self.star_ids)

class GameObject:
    def __init__(self, canvas: tk.Canvas, x: float, y: float):
        self.canvas = canvas
        self.position = (x, y)
        self.velocity = (0, 0)
        self.active = True
        self.particles = ParticleSystem(canvas)
        self.item_ids = []
        self.rotation = 0
        self.rotation_speed = 0
    
    def update(self):
        x, y = self.position
        dx, dy = self.velocity
        self.position = (x + dx, y + dy)
        self.rotation += self.rotation_speed
        self.particles.update()
    
    def draw(self):
        self.particles.update()
    
    def delete(self):
        for item_id in self.item_ids:
            self.canvas.delete(item_id)
        self.item_ids.clear()

class Bullet(GameObject):
    def __init__(self, canvas: tk.Canvas, x: float, y: float, dx: float, dy: float, 
                 damage: float = 10, color: Color = COLORS['YELLOW'], size: float = 3.0):
        super().__init__(canvas, x, y)
        self.velocity = (dx * BULLET_SPEED, dy * BULLET_SPEED)
        self.damage = damage
        self.lifetime = 120
        self.width = size * 2
        self.height = size * 6
        self.color = color
        self.trail_color = Color(
            min(255, color.r + 50),
            min(255, color.g + 50),
            min(255, color.b + 50)
        )
        self.glow_size = size * 3
    
    def update(self):
        super().update()
        x, y = self.position
        self.particles.add_trail(x, y, self.trail_color, 2, self.width/2)
        self.lifetime -= 1
        if self.lifetime <= 0:
            self.active = False
        if y < -20 or y > SCREEN_HEIGHT + 20 or x < -20 or x > SCREEN_WIDTH + 20:
            self.active = False
    
    def draw(self):
        super().delete()
        x, y = self.position
        
        for i in range(3, 0, -1):
            size = self.glow_size * (i / 3)
            glow_color = self.color.blend(COLORS['BLACK'], 0.3)
            glow_id = self.canvas.create_oval(
                x - size, y - size,
                x + size, y + size,
                fill=glow_color.to_hex(), outline="", 
                stipple="gray50" if i == 1 else ""
            )
            self.item_ids.append(glow_id)
        
        points = [
            x, y - self.height//2,
            x - self.width//2, y - self.height//4,
            x - self.width//2, y + self.height//4,
            x, y + self.height//2,
            x + self.width//2, y + self.height//4,
            x + self.width//2, y - self.height//4
        ]
        
        bullet_id = self.canvas.create_polygon(
            points,
            fill=self.color.to_hex(), 
            outline=self.trail_color.to_hex(), 
            width=2, smooth=True
        )
        self.item_ids.append(bullet_id)
        
        super().draw()

class PlayerSkin:
    @staticmethod
    def create_default_skin():
        return {
            'primary': COLORS['LIGHT_BLUE'],
            'secondary': COLORS['BLUE'],
            'engine': COLORS['CYAN'],
            'glow': COLORS['BLUE'].lighten(0.5)
        }
    
    @staticmethod
    def create_ninja_skin():
        return {
            'primary': COLORS['BLACK'],
            'secondary': COLORS['DARK_GREEN'],
            'engine': COLORS['GREEN'],
            'glow': COLORS['NEON_GREEN']
        }
    
    @staticmethod
    def create_cyber_skin():
        return {
            'primary': COLORS['PURPLE'].darken(0.3),
            'secondary': COLORS['PINK'],
            'engine': COLORS['CYAN'],
            'glow': COLORS['NEON_PINK']
        }
    
    @staticmethod
    def create_flame_skin():
        return {
            'primary': COLORS['RED'].darken(0.2),
            'secondary': COLORS['ORANGE'],
            'engine': COLORS['YELLOW'],
            'glow': COLORS['FIRE_ORANGE']
        }
    
    @staticmethod
    def create_ice_skin():
        return {
            'primary': COLORS['ICE_BLUE'],
            'secondary': COLORS['LIGHT_BLUE'],
            'engine': COLORS['WHITE'],
            'glow': COLORS['CRYSTAL']
        }
    
    @staticmethod
    def create_galaxy_skin():
        return {
            'primary': COLORS['SPACE_PURPLE'],
            'secondary': COLORS['DARK_BLUE'],
            'engine': COLORS['PINK'],
            'glow': COLORS['NEBULA_PINK']
        }
    
    @staticmethod
    def create_golden_skin():
        return {
            'primary': COLORS['GOLD'].darken(0.2),
            'secondary': COLORS['YELLOW'],
            'engine': COLORS['ORANGE'],
            'glow': COLORS['GOLD'].lighten(0.5)
        }

class Player(GameObject):
    def __init__(self, canvas: tk.Canvas, skin: SkinType = SkinType.DEFAULT):
        super().__init__(canvas, SCREEN_WIDTH // 2, SCREEN_HEIGHT - 100)
        self.speed = PLAYER_SPEED
        self.health = 100
        self.max_health = 100
        self.shield = 50
        self.max_shield = 100
        self.level = 1
        self.experience = 0
        self.exp_to_level = 50
        self.skill_points = 0
        self.damage_multiplier = 1.0
        self.fire_rate_multiplier = 1.0
        self.speed_multiplier = 1.0
        self.shield_capacity = 1.0
        self.weapon_level = 1
        self.shoot_delay = 200
        self.last_shot = time.time() * 1000
        self.invulnerable = False
        self.invulnerable_timer = 0
        self.width = 60
        self.height = 70
        self.is_alive = True
        self.coins = 0
        self.skin = skin
        self.skin_data = self.get_skin_data()
        self.engine_particles_timer = 0
        self.rotation_speed = random.uniform(-0.5, 0.5)
        self.thrust_power = 0
    
    def get_skin_data(self):
        skins = {
            SkinType.DEFAULT: PlayerSkin.create_default_skin(),
            SkinType.NINJA: PlayerSkin.create_ninja_skin(),
            SkinType.CYBER: PlayerSkin.create_cyber_skin(),
            SkinType.FLAME: PlayerSkin.create_flame_skin(),
            SkinType.ICE: PlayerSkin.create_ice_skin(),
            SkinType.GALAXY: PlayerSkin.create_galaxy_skin(),
            SkinType.GOLDEN: PlayerSkin.create_golden_skin()
        }
        return skins.get(self.skin, skins[SkinType.DEFAULT])
    
    def update(self):
        x, y = self.position
        dx, dy = self.velocity
        
        self.position = (
            max(self.width // 2, min(x + dx * self.speed_multiplier * self.speed, SCREEN_WIDTH - self.width // 2)),
            max(self.height // 2, min(y + dy * self.speed_multiplier * self.speed, SCREEN_HEIGHT - self.height // 2))
        )
        
        if self.shield < self.max_shield * self.shield_capacity:
            self.shield += 0.3
        
        x, y = self.position
        
        self.engine_particles_timer += 1
        self.thrust_power = max(0, self.thrust_power - 0.1)
        
        if dx != 0 or dy != 0:
            self.thrust_power = min(1.0, self.thrust_power + 0.2)
            
        if self.engine_particles_timer >= 2:
            self.engine_particles_timer = 0
            engine_y = y + self.height // 3
            for i in range(int(2 + self.thrust_power * 3)):
                offset = random.uniform(-10, 10)
                self.particles.add_trail(
                    x + offset, engine_y,
                    self.skin_data['engine'],
                    1, 3.0 * self.thrust_power
                )
        
        if self.invulnerable:
            self.invulnerable_timer -= 1
            if self.invulnerable_timer <= 0:
                self.invulnerable = False
        
        super().update()
    
    def shoot(self) -> List[Bullet]:
        current_time = time.time() * 1000
        if current_time - self.last_shot > self.shoot_delay / self.fire_rate_multiplier:
            self.last_shot = current_time
            bullets = []
            x, y = self.position
            damage = 12 * self.damage_multiplier
            bullet_color = self.skin_data['engine']
        
            if self.weapon_level == 1:
            # Уровень 1: 1 снаряд
                bullets.append(Bullet(self.canvas, x, y - self.height // 2, 0, -1, damage, bullet_color))
        
            elif self.weapon_level == 2:
            # Уровень 2: 2 снаряда
                bullets.extend([
                    Bullet(self.canvas, x - 18, y - self.height // 2, -0.1, -1, damage, bullet_color),
                    Bullet(self.canvas, x + 18, y - self.height // 2, 0.1, -1, damage, bullet_color)
            ])
        
            elif self.weapon_level == 3:
            # Уровень 3: 3 снаряда (центральный + 2 боковых)
                bullets.extend([
                    Bullet(self.canvas, x, y - self.height // 2, 0, -1, damage * 1.2, bullet_color),
                    Bullet(self.canvas, x - 25, y - self.height // 2, -0.15, -1, damage * 0.9, bullet_color),
                    Bullet(self.canvas, x + 25, y - self.height // 2, 0.15, -1, damage * 0.9, bullet_color)
            ])
        
            elif self.weapon_level == 4:
            # Уровень 4: 4 снаряда (симметрично, без центрального)
                bullets.extend([
                    Bullet(self.canvas, x - 15, y - self.height // 2, -0.05, -1, damage * 1.1, bullet_color),
                    Bullet(self.canvas, x + 15, y - self.height // 2, 0.05, -1, damage * 1.1, bullet_color),
                    Bullet(self.canvas, x - 35, y - self.height // 2 + 5, -0.2, -1, damage * 0.85, bullet_color),
                    Bullet(self.canvas, x + 35, y - self.height // 2 + 5, 0.2, -1, damage * 0.85, bullet_color)
            ])
        
            elif self.weapon_level == 5:
            # Уровень 5: 5 снарядов (центральный усиленный + 4 боковых)
                bullets.extend([
                    Bullet(self.canvas, x, y - self.height // 2, 0, -1, damage * 1.3, bullet_color, 4.0),
                    Bullet(self.canvas, x - 20, y - self.height // 2, -0.08, -1, damage * 1.1, bullet_color),
                    Bullet(self.canvas, x + 20, y - self.height // 2, 0.08, -1, damage * 1.1, bullet_color),
                    Bullet(self.canvas, x - 40, y - self.height // 2 + 8, -0.22, -1, damage * 0.9, bullet_color),
                    Bullet(self.canvas, x + 40, y - self.height // 2 + 8, 0.22, -1, damage * 0.9, bullet_color)
            ])
        
            return bullets
        return []
    
    def take_damage(self, damage: float):
        if self.invulnerable or self.health <= 0:
            return
        
        shield_damage = min(damage, self.shield)
        self.shield -= shield_damage
        damage -= shield_damage
        
        if damage > 0:
            self.health -= damage
            self.invulnerable = True
            self.invulnerable_timer = 60
            x, y = self.position
            self.particles.add_explosion(x, y, COLORS['RED'], 20, 1.5)
        
        if self.health <= 0:
            self.is_alive = False
            self.health = 0
    
    def add_experience(self, amount: int):
        self.experience += amount
        while self.experience >= self.exp_to_level:
            self.level_up()
    
    def add_coins(self, amount: int):
        self.coins += amount
    
    def level_up(self):
        self.level += 1
        self.skill_points += 1
        self.experience -= self.exp_to_level
        self.exp_to_level = int(self.exp_to_level * 1.35)
        self.health = min(self.max_health, self.health + 25)
        self.shield = min(self.max_shield * self.shield_capacity, self.shield + 30)
        x, y = self.position
        self.particles.add_explosion(x, y, COLORS['GOLD'], 30, 2.0)
        self.particles.add_sparkle(x, y, COLORS['YELLOW'], 15)
    
    def upgrade_weapon(self) -> bool:
        if self.weapon_level < 5:
            self.weapon_level += 1
            return True
        return False
    
    def draw(self):
        super().delete()
        if not self.is_alive:
            return
            
        x, y = self.position
        colors = self.skin_data
        
        if self.invulnerable:
            if int(time.time() * 10) % 2 == 0:
                colors = {
                    'primary': COLORS['WHITE'],
                    'secondary': COLORS['CYAN'],
                    'engine': COLORS['YELLOW'],
                    'glow': COLORS['CYAN']
                }
        
        points = [
            x, y - self.height // 2,
            x - self.width // 2, y + self.height // 4,
            x - self.width // 3, y + self.height // 2,
            x + self.width // 3, y + self.height // 2,
            x + self.width // 2, y + self.height // 4,
        ]
        
        rotated_points = []
        for i in range(0, len(points), 2):
            px, py = points[i] - x, points[i+1] - y
            cos_a = math.cos(math.radians(self.rotation))
            sin_a = math.sin(math.radians(self.rotation))
            rx = px * cos_a - py * sin_a + x
            ry = px * sin_a + py * cos_a + y
            rotated_points.extend([rx, ry])
        
        ship_id = self.canvas.create_polygon(
            rotated_points,
            fill=colors['primary'].to_hex(),
            outline=colors['secondary'].to_hex(),
            width=3, smooth=True
        )
        self.item_ids.append(ship_id)
        
        cockpit_id = self.canvas.create_oval(
            x - 12, y - self.height // 3,
            x + 12, y,
            fill=colors['secondary'].to_hex(),
            outline=colors['primary'].to_hex(), width=2
        )
        self.item_ids.append(cockpit_id)
        
        for offset in [-self.width//3, self.width//3]:
            detail_id = self.canvas.create_rectangle(
                x + offset - 6, y + self.height//4 - 10,
                x + offset + 6, y + self.height//4 + 10,
                fill=colors['secondary'].to_hex(),
                outline=colors['primary'].to_hex(), width=1
            )
            self.item_ids.append(detail_id)
        
        if self.invulnerable:
            glow_id = self.canvas.create_oval(
                x - self.width, y - self.height,
                x + self.width, y + self.height,
                outline=COLORS['CYAN'].to_hex(), width=2, stipple="gray50"
            )
            self.item_ids.append(glow_id)
        
        super().draw()

class Enemy(GameObject):
    def __init__(self, canvas: tk.Canvas, enemy_type: EnemyType = EnemyType.NORMAL, wave: int = 1):
        x = random.randint(100, SCREEN_WIDTH - 100)
        super().__init__(canvas, x, -80)
        self.enemy_type = enemy_type
        self.wave = wave
        
        # Увеличенный множитель волны для большей сложности
        self.wave_multiplier = 1.0 + (wave - 1) * 0.15  # Было 0.1, стало 0.15 (+50% усиление)
        self.score_multiplier = self.wave_multiplier
        
        if enemy_type == EnemyType.FAST:
            self.speed = ENEMY_SPEED * 1.9 * (1.0 + (wave - 1) * 0.05)  # Скорость растет с волной
            self.health = int((30 + wave * 8) * self.wave_multiplier)  # Увеличен рост здоровья
            self.max_health = self.health
            self.score_value = int(40 * self.score_multiplier)
            self.exp_value = 25
            self.size = 32
            self.color = COLORS['GREEN']
            self.secondary_color = COLORS['LIGHT_GREEN']
            self.rotation_speed = random.uniform(-2, 2)
            self.shield = 0
            self.max_shield = 0
        elif enemy_type == EnemyType.STRONG:
            self.speed = ENEMY_SPEED * 0.8
            self.health = int((100 + wave * 20) * self.wave_multiplier)  # Увеличен рост здоровья
            self.max_health = self.health
            self.score_value = int(80 * self.score_multiplier)
            self.exp_value = 50
            self.size = 50
            self.color = COLORS['RED']
            self.secondary_color = COLORS['DARK_RED']
            self.rotation_speed = random.uniform(-0.5, 0.5)
            self.shield = int(20 * self.wave_multiplier)  # У сильных врагов появляется щит
            self.max_shield = self.shield
        elif enemy_type == EnemyType.ELITE:
            self.speed = ENEMY_SPEED * 1.5 * (1.0 + (wave - 1) * 0.03)
            self.health = int((70 + wave * 15) * self.wave_multiplier)  # Увеличен рост здоровья
            self.max_health = self.health
            self.score_value = int(120 * self.score_multiplier)
            self.exp_value = 75
            self.size = 45
            self.color = COLORS['PURPLE']
            self.secondary_color = COLORS['PINK']
            self.rotation_speed = random.uniform(-1.5, 1.5)
            self.shield = int(30 * self.wave_multiplier)  # У элитных врагов щит
            self.max_shield = self.shield
        elif enemy_type == EnemyType.BOSS:
            self.speed = ENEMY_SPEED * 0.6
            self.health = int((300 + wave * 70) * self.wave_multiplier)  # Увеличен рост здоровья
            self.max_health = self.health
            self.score_value = int(500 * self.score_multiplier)
            self.exp_value = 200
            self.size = 100
            self.color = COLORS['GOLD']
            self.secondary_color = COLORS['ORANGE']
            self.rotation_speed = random.uniform(-0.3, 0.3)
            # У босса теперь есть щит, который восстанавливается
            self.shield = int(150 * self.wave_multiplier)
            self.max_shield = self.shield
            self.shield_regen_timer = 0
            self.shield_regen_delay = 120  # Восстанавливает щит каждые 2 секунды
        else:
            self.speed = ENEMY_SPEED * 1.3 * (1.0 + (wave - 1) * 0.04)
            self.health = int((50 + wave * 12) * self.wave_multiplier)  # Увеличен рост здоровья
            self.max_health = self.health
            self.score_value = int(30 * self.score_multiplier)
            self.exp_value = 20
            self.size = 40
            self.color = COLORS['BLUE']
            self.secondary_color = COLORS['CYAN']
            self.rotation_speed = random.uniform(-1, 1)
            self.shield = 0
            self.max_shield = 0
        
        self.velocity = (0, self.speed)
        self.pulse = 0
        self.pulse_speed = random.uniform(0.05, 0.1)
        self.collision_damage = 25 + self.size * 0.5  # Урон при столкновении зависит от размера
        self.collision_damage *= self.wave_multiplier  # Урон растет с волной
    
    def update(self):
        super().update()
        x, y = self.position
        self.pulse += self.pulse_speed
        
        # Восстановление щита у босса
        if self.enemy_type == EnemyType.BOSS:
            self.shield_regen_timer += 1
            if self.shield_regen_timer >= self.shield_regen_delay and self.shield < self.max_shield:
                self.shield = min(self.max_shield, self.shield + int(10 * self.wave_multiplier))
                self.shield_regen_timer = 0
        
        if y > SCREEN_HEIGHT + 100:
            self.active = False
    
    def take_damage(self, damage: float):
        # Сначала урон идет по щиту, затем по здоровью
        if self.shield > 0:
            shield_damage = min(damage, self.shield)
            self.shield -= shield_damage
            damage -= shield_damage
        
        if damage > 0:
            self.health -= damage
        
        x, y = self.position
        
        if self.enemy_type == EnemyType.BOSS:
            self.particles.add_explosion(x, y, COLORS['RED'], 15, 2.0)
        else:
            self.particles.add_explosion(x, y, COLORS['YELLOW'], 8, 1.2)
    
    def draw(self):
        super().delete()
        x, y = self.position
        
        pulse_size = 1 + 0.1 * math.sin(self.pulse)
        current_size = self.size * pulse_size
        
        if self.enemy_type == EnemyType.BOSS:
            # Эффект щита для босса
            if self.shield > 0:
                shield_alpha = 100 + int(155 * (self.shield / self.max_shield))
                shield_color = Color(0, 191, 255, shield_alpha)
                shield_id = self.canvas.create_oval(
                    x - current_size * 1.5, y - current_size * 1.5,
                    x + current_size * 1.5, y + current_size * 1.5,
                    outline=shield_color.to_hex(), width=3, stipple="gray50"
                )
                self.item_ids.append(shield_id)
            
            glow_id = self.canvas.create_oval(
                x - current_size * 1.3, y - current_size * 1.3,
                x + current_size * 1.3, y + current_size * 1.3,
                outline=self.color.to_hex(), width=3, stipple="gray50"
            )
            self.item_ids.append(glow_id)
        
        points = []
        sides = 6 if self.enemy_type == EnemyType.BOSS else 8
        
        for i in range(sides):
            angle = math.pi * 2 * i / sides + math.radians(self.rotation)
            px = x + math.cos(angle) * current_size * 0.8
            py = y + math.sin(angle) * current_size * 0.8
            points.extend([px, py])
        
        enemy_id = self.canvas.create_polygon(
            points,
            fill=self.color.to_hex(),
            outline=self.secondary_color.to_hex(),
            width=2, smooth=True
        )
        self.item_ids.append(enemy_id)
        
        center_size = current_size * 0.4
        center_id = self.canvas.create_oval(
            x - center_size, y - center_size,
            x + center_size, y + center_size,
            fill=self.secondary_color.to_hex(),
            outline=self.color.to_hex(), width=1
        )
        self.item_ids.append(center_id)
        
        # Отображение полосок здоровья и щита
        bar_width = self.size * 1.5
        bar_height = 6
        bar_x = x - bar_width // 2
        bar_y = y - self.size - 15
        
        # Полоска здоровья
        if self.health < self.max_health or self.shield > 0:
            bg_id = self.canvas.create_rectangle(
                bar_x, bar_y,
                bar_x + bar_width, bar_y + bar_height,
                fill=COLORS['DARK_RED'].to_hex(), outline=COLORS['RED'].to_hex(), width=1
            )
            self.item_ids.append(bg_id)
            
            health_fill = int((self.health / self.max_health) * bar_width)
            if health_fill > 0:
                health_color = COLORS['GREEN'] if self.health > self.max_health * 0.3 else COLORS['YELLOW']
                health_id = self.canvas.create_rectangle(
                    bar_x, bar_y,
                    bar_x + health_fill, bar_y + bar_height,
                    fill=health_color.to_hex(), outline="", width=0
                )
                self.item_ids.append(health_id)
            
            # Полоска щита (если есть)
            if self.shield > 0 and self.max_shield > 0:
                shield_bar_y = bar_y + bar_height + 2
                shield_bg_id = self.canvas.create_rectangle(
                    bar_x, shield_bar_y,
                    bar_x + bar_width, shield_bar_y + 4,
                    fill=COLORS['DARK_BLUE'].to_hex(), outline=COLORS['BLUE'].to_hex(), width=1
                )
                self.item_ids.append(shield_bg_id)
                
                shield_fill = int((self.shield / self.max_shield) * bar_width)
                if shield_fill > 0:
                    shield_id = self.canvas.create_rectangle(
                        bar_x, shield_bar_y,
                        bar_x + shield_fill, shield_bar_y + 4,
                        fill=COLORS['CYAN'].to_hex(), outline="", width=0
                    )
                    self.item_ids.append(shield_id)
        
        super().draw()

class PowerUp(GameObject):
    def __init__(self, canvas: tk.Canvas, x: float, y: float, power_type: PowerUpType):
        super().__init__(canvas, x, y)
        self.power_type = power_type
        self.velocity = (0, 4)
        self.size = 30
        self.rotation_speed = random.uniform(-1, 1)
        self.float_offset = random.uniform(0, math.pi * 2)
        self.float_speed = random.uniform(0.05, 0.1)
        self.pulse = 0
        
        self.colors = {
            PowerUpType.HEALTH: (COLORS['GREEN'], COLORS['LIGHT_GREEN']),
            PowerUpType.SHIELD: (COLORS['BLUE'], COLORS['CYAN']),
            PowerUpType.DAMAGE: (COLORS['RED'], COLORS['ORANGE']),
            PowerUpType.FIRERATE: (COLORS['YELLOW'], COLORS['GOLD']),
            PowerUpType.SPEED: (COLORS['TEAL'], COLORS['LIGHT_BLUE']),
            PowerUpType.WEAPON: (COLORS['PURPLE'], COLORS['PINK']),
            PowerUpType.COIN: (COLORS['GOLD'], COLORS['YELLOW'])
        }
    
    def update(self):
        super().update()
        x, y = self.position
        
        self.float_offset += self.float_speed
        float_y = y + math.sin(self.float_offset) * 3
        
        self.position = (x, float_y)
        
        self.pulse += 0.1
        self.particles.add_trail(x, y, COLORS['WHITE'], 1, 2.0)
        
        if y > SCREEN_HEIGHT + 100:
            self.active = False
    
    def draw(self):
        super().delete()
        x, y = self.position
        
        colors = self.colors.get(self.power_type, (COLORS['WHITE'], COLORS['GRAY']))
        primary_color, secondary_color = colors
        
        pulse_size = 1 + 0.2 * math.sin(self.pulse)
        current_size = self.size * pulse_size
        
        glow_id = self.canvas.create_oval(
            x - current_size * 1.3, y - current_size * 1.3,
            x + current_size * 1.3, y + current_size * 1.3,
            outline=primary_color.to_hex(), 
            width=2, 
            stipple="gray50"
        )
        self.item_ids.append(glow_id)
        
        sides = 6
        points = []
        for i in range(sides):
            angle = math.pi * 2 * i / sides + math.radians(self.rotation)
            px = x + math.cos(angle) * current_size
            py = y + math.sin(angle) * current_size
            points.extend([px, py])
        
        shape_id = self.canvas.create_polygon(
            points,
            fill=primary_color.to_hex(),
            outline=secondary_color.to_hex(),
            width=3, smooth=True
        )
        self.item_ids.append(shape_id)
        
        symbol_size = current_size * 0.5
        if self.power_type == PowerUpType.HEALTH:
            symbol_id = self.canvas.create_text(x, y, text="H", 
                font=("Arial", int(symbol_size), "bold"), fill=secondary_color.to_hex())
        elif self.power_type == PowerUpType.SHIELD:
            symbol_id = self.canvas.create_text(x, y, text="S", 
                font=("Arial", int(symbol_size), "bold"), fill=secondary_color.to_hex())
        elif self.power_type == PowerUpType.COIN:
            symbol_id = self.canvas.create_text(x, y, text="$", 
                font=("Arial", int(symbol_size), "bold"), fill=secondary_color.to_hex())
        elif self.power_type == PowerUpType.DAMAGE:
            symbol_id = self.canvas.create_text(x, y, text="D", 
                font=("Arial", int(symbol_size), "bold"), fill=secondary_color.to_hex())
        elif self.power_type == PowerUpType.FIRERATE:
            symbol_id = self.canvas.create_text(x, y, text="F", 
                font=("Arial", int(symbol_size), "bold"), fill=secondary_color.to_hex())
        elif self.power_type == PowerUpType.SPEED:
            symbol_id = self.canvas.create_text(x, y, text="V", 
                font=("Arial", int(symbol_size), "bold"), fill=secondary_color.to_hex())
        elif self.power_type == PowerUpType.WEAPON:
            symbol_id = self.canvas.create_text(x, y, text="W", 
                font=("Arial", int(symbol_size), "bold"), fill=secondary_color.to_hex())
        else:
            symbol_id = self.canvas.create_oval(
                x - symbol_size//2, y - symbol_size//2,
                x + symbol_size//2, y + symbol_size//2,
                fill=secondary_color.to_hex(), outline=primary_color.to_hex(), width=1
            )
        
        self.item_ids.append(symbol_id)
        super().draw()

class ShopItem:
    def __init__(self, name: str, skin_type: SkinType, price: int, description: str, unlocked: bool = False):
        self.name = name
        self.skin_type = skin_type
        self.price = price
        self.description = description
        self.unlocked = unlocked

class CosmicDefender:
    def load_game_data(self):
        default_data = {
            "coins": 0,
            "high_score": 0,
            "unlocked_skins": ["default"],
            "current_skin": "default"
        }
        
        try:
            if os.path.exists(self.save_file):
                with open(self.save_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    self.total_coins = data.get("coins", 0)
                    self.high_score = data.get("high_score", 0)
                    self.unlocked_skins = [SkinType(s) for s in data.get("unlocked_skins", ["default"])]
                    self.current_skin = SkinType(data.get("current_skin", "default"))
            else:
                self.total_coins = default_data["coins"]
                self.high_score = default_data["high_score"]
                self.unlocked_skins = [SkinType(s) for s in default_data["unlocked_skins"]]
                self.current_skin = SkinType(default_data["current_skin"])
        except Exception as e:
            print(f"Ошибка загрузки сохранения: {e}")
            self.total_coins = default_data["coins"]
            self.high_score = default_data["high_score"]
            self.unlocked_skins = [SkinType(s) for s in default_data["unlocked_skins"]]
            self.current_skin = SkinType(default_data["current_skin"])
    
    def save_game_data(self):
        data = {
            "coins": self.total_coins,
            "high_score": max(self.high_score, self.score),
            "unlocked_skins": [skin.value for skin in self.unlocked_skins],
            "current_skin": self.current_skin.value
        }
        
        try:
            with open(self.save_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"⚠️ Не удалось сохранить игру: {e}")
    
    def setup_shop(self):
        self.shop_items = [
            ShopItem("Стандарт", SkinType.DEFAULT, 0, "Базовый корабль", True),
            ShopItem("Ниндзя", SkinType.NINJA, 500, "Скрытный чёрный корабль", 
                    SkinType.NINJA in self.unlocked_skins),
            ShopItem("Киберпанк", SkinType.CYBER, 1000, "Неоновые цвета", 
                    SkinType.CYBER in self.unlocked_skins),
            ShopItem("Пламя", SkinType.FLAME, 1500, "Огненный корабль", 
                    SkinType.FLAME in self.unlocked_skins),
            ShopItem("Лёд", SkinType.ICE, 2000, "Ледяной корабль", 
                    SkinType.ICE in self.unlocked_skins),
            ShopItem("Галактика", SkinType.GALAXY, 3000, "Космический узор", 
                    SkinType.GALAXY in self.unlocked_skins),
            ShopItem("Золотой", SkinType.GOLDEN, 5000, "Элитный золотой", 
                    SkinType.GOLDEN in self.unlocked_skins),
        ]
    
    def setup_controls(self):
        self.root.bind('<KeyPress>', self.on_key_press)
        self.root.bind('<KeyRelease>', self.on_key_release)
        self.root.bind('<Escape>', self.on_escape)
        self.root.bind('r', self.on_r_key)
        self.root.bind('R', self.on_r_key)
        self.root.bind('s', self.on_s_key)
        self.root.bind('S', self.on_s_key)
        self.root.bind('<space>', self.on_space_press)
        self.root.focus_set()
    
    def on_key_press(self, event):
        key = event.keysym
        self.keys_pressed.add(key)
        
        if key == 'space' and self.state == GameState.PLAYING:
            self.keys_pressed.add('space')
        
        if key == 'space' and self.state == GameState.MAIN_MENU:
            self.start_game()
            return "break"
    
    def on_space_press(self, event=None):
        if self.state == GameState.MAIN_MENU:
            self.start_game()
            return "break"
        elif self.state == GameState.PLAYING:
            self.keys_pressed.add('space')
    
    def on_key_release(self, event):
        key = event.keysym
        if key in self.keys_pressed:
            self.keys_pressed.remove(key)
    
    def on_escape(self, event=None):
        if self.state == GameState.SHOP:
            self.state = GameState.MAIN_MENU
        elif self.state == GameState.PLAYING:
            self.state = GameState.PAUSED
        elif self.state == GameState.PAUSED:
            self.state = GameState.PLAYING
        elif self.state == GameState.GAME_OVER:
            self.state = GameState.MAIN_MENU
        elif self.state == GameState.MAIN_MENU:
            if messagebox.askyesno("Выход", "Вы уверены, что хотите выйти?"):
                self.root.quit()
    
    def on_r_key(self, event=None):
        if self.state == GameState.GAME_OVER:
            self.restart_game()
            return "break"
    
    def on_s_key(self, event=None):
        if self.state == GameState.MAIN_MENU:
            self.state = GameState.SHOP
            return "break"
    
    def on_shop_item_click(self, shop_item: ShopItem):
        if self.buy_skin(shop_item):
            messagebox.showinfo("Успех", f"Скин '{shop_item.name}' успешно приобретен и выбран!")
            self.setup_shop()
            self.draw_ui()
        elif not shop_item.unlocked:
            messagebox.showwarning("Недостаточно средств", 
                                 f"Не хватает монет! Нужно: {shop_item.price}, у вас: {self.total_coins}")
    
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Cosmic Defender - Enhanced Edition")
        self.root.geometry(f"{SCREEN_WIDTH}x{SCREEN_HEIGHT}")
        
        self.root.update_idletasks()
        width = self.root.winfo_width()
        height = self.root.winfo_height()
        x = (self.root.winfo_screenwidth() // 2) - (width // 2)
        y = (self.root.winfo_screenheight() // 2) - (height // 2)
        self.root.geometry(f'{width}x{height}+{x}+{y}')
        
        self.root.resizable(False, False)
        
        self.canvas = tk.Canvas(self.root, width=SCREEN_WIDTH, height=SCREEN_HEIGHT, 
                               bg=COLORS['BLACK'].to_hex(), highlightthickness=0)
        self.canvas.pack()
        
        self.save_file = "cosmic_defender_save.json"
        self.load_game_data()
        
        self.state = GameState.MAIN_MENU
        self.score = 0
        self.wave = 1
        self.enemies_killed = 0
        self.enemies_to_next_wave = 10
        self.boss_spawned = False
        
        self.player = Player(self.canvas, self.current_skin)
        
        self.bullets: List[Bullet] = []
        self.enemy_bullets: List[Bullet] = []
        self.enemies: List[Enemy] = []
        self.powerups: List[PowerUp] = []
        
        self.enemy_spawn_timer = 0
        self.enemy_spawn_delay = 1200
        self.wave_start_time = time.time()
        
        self.keys_pressed = set()
        self.setup_controls()
        
        self.ui_items = []
        self.shop_items = []
        self.setup_shop()
        self.last_update = time.time()
        
        print("🚀 Cosmic Defender - Enhanced Edition запущена!")
        print(f"💰 Монеты: {self.total_coins}")
        print(f"🎭 Текущий скин: {self.current_skin.value}")
        print("\n=== УПРАВЛЕНИЕ ===")
        print("WASD / Стрелки - Движение")
        print("ПРОБЕЛ - Стрельба (удерживайте) и Начать игру")
        print("ESC - Пауза / Возврат в меню")
        print("R - Рестарт (после поражения)")
        print("S в главном меню - Магазин")
        
        self.update_game()
    
    def start_game(self):
        for item in self.ui_items:
            if isinstance(item, tk.Canvas):
                item.destroy()
            else:
                self.canvas.delete(item)
        self.ui_items.clear()
        
        self.state = GameState.PLAYING
        self.score = 0
        self.wave = 1
        self.enemies_killed = 0
        self.enemies_to_next_wave = 10
        self.boss_spawned = False
        self.wave_start_time = time.time()
        
        self.bullets.clear()
        self.enemy_bullets.clear()
        self.enemies.clear()
        self.powerups.clear()
        
        self.player = Player(self.canvas, self.current_skin)
        self.player.coins = 0
        
        self.enemy_spawn_timer = 0
        self.enemy_spawn_delay = 1200
        
        print("🚀 Игра началась!")
        print(f"🎭 Активный скин: {self.current_skin.value}")
        print(f"💰 Начинаем с 0 монет")
    
    def restart_game(self):
        self.start_game()
    
    def spawn_enemy(self):
        if len(self.enemies) < 5 + self.wave * 2:
            if self.wave % 5 == 0 and not self.boss_spawned and len(self.enemies) < 3:
                enemy = Enemy(self.canvas, EnemyType.BOSS, self.wave)
                self.enemies.append(enemy)
                self.boss_spawned = True
                self.player.particles.add_explosion(
                    SCREEN_WIDTH // 2, 100, 
                    COLORS['RED'], 50, 3.0
                )
            else:
                enemy_types = [EnemyType.NORMAL, EnemyType.FAST, EnemyType.STRONG, EnemyType.ELITE]
                weights = [35, 25, 20, 15]
                
                if self.wave > 3:
                    weights = [25, 20, 25, 25]
                if self.wave > 7:
                    weights = [15, 15, 30, 35]
                
                enemy_type = random.choices(enemy_types, weights=weights, k=1)[0]
                enemy = Enemy(self.canvas, enemy_type, self.wave)
                self.enemies.append(enemy)
    
    def spawn_powerup(self, x: float, y: float):
        chance = 0.35
        if self.wave > 5:
            chance = 0.45
        
        if random.random() < chance:
            # Уменьшенные шансы выпадения DAMAGE и FIRERATE
            power_types = [
                PowerUpType.HEALTH, PowerUpType.SHIELD, 
                PowerUpType.DAMAGE, PowerUpType.FIRERATE,
                PowerUpType.SPEED, PowerUpType.WEAPON,
                PowerUpType.COIN
            ]
            weights = [25, 20, 10, 10, 15, 5, 15]  # DAMAGE с 15% до 10%, FIRERATE с 15% до 10%
            
            power_type = random.choices(power_types, weights=weights, k=1)[0]
            powerup = PowerUp(self.canvas, x, y, power_type)
            self.powerups.append(powerup)
    
    def handle_input(self):
        if self.state == GameState.PLAYING:
            dx, dy = 0, 0
            if 'Left' in self.keys_pressed or 'a' in self.keys_pressed:
                dx = -1
            if 'Right' in self.keys_pressed or 'd' in self.keys_pressed:
                dx = 1
            if 'Up' in self.keys_pressed or 'w' in self.keys_pressed:
                dy = -1
            if 'Down' in self.keys_pressed or 's' in self.keys_pressed:
                dy = 1
            
            self.player.velocity = (dx, dy)
            
            if 'space' in self.keys_pressed:
                new_bullets = self.player.shoot()
                self.bullets.extend(new_bullets)
    
    def update(self, delta_time: float):
        if self.state != GameState.PLAYING:
            return
        
        if not self.player.is_alive:
            self.state = GameState.GAME_OVER
            self.total_coins += self.player.coins
            self.high_score = max(self.high_score, self.score)
            self.save_game_data()
            return
        
        self.player.update()
        
        self.enemy_spawn_timer += delta_time * 1000
        if self.enemy_spawn_timer > self.enemy_spawn_delay:
            self.enemy_spawn_timer = 0
            self.spawn_enemy()
        
        for enemy in self.enemies[:]:
            enemy.update()
            if not enemy.active:
                self.enemies.remove(enemy)
        
        for bullet in self.bullets[:]:
            bullet.update()
            if not bullet.active:
                self.bullets.remove(bullet)
        
        for powerup in self.powerups[:]:
            powerup.update()
            if not powerup.active:
                self.powerups.remove(powerup)
        
        for enemy in self.enemies:
            x1, y1 = enemy.position
            x2, y2 = self.player.position
            distance = math.sqrt((x1 - x2)**2 + (y1 - y2)**2)
            
            if distance < (enemy.size + self.player.width // 2):
                # Урон при столкновении теперь больше и зависит от волны
                enemy_damage = enemy.collision_damage
                self.player.take_damage(enemy_damage)
                enemy.take_damage(50)  # Враг тоже получает урон при столкновении
        
        bullets_to_remove = []
        enemies_to_remove = []
        
        for bullet in self.bullets:
            for enemy in self.enemies:
                x1, y1 = bullet.position
                x2, y2 = enemy.position
                distance = math.sqrt((x1 - x2)**2 + (y1 - y2)**2)
                
                if distance < (enemy.size + 15):
                    enemy.take_damage(bullet.damage)
                    bullets_to_remove.append(bullet)
                    
                    if enemy.health <= 0:
                        self.score += enemy.score_value
                        self.player.add_experience(enemy.exp_value)
                        self.enemies_killed += 1
                        
                        coins_gained = enemy.score_value // 10
                        self.player.add_coins(coins_gained)
                        
                        x, y = enemy.position
                        self.spawn_powerup(x, y)
                        enemies_to_remove.append(enemy)
                    
                    break
        
        for bullet in bullets_to_remove:
            if bullet in self.bullets:
                self.bullets.remove(bullet)
        
        for enemy in enemies_to_remove:
            if enemy in self.enemies:
                self.enemies.remove(enemy)
                
                if enemy.enemy_type == EnemyType.BOSS:
                    self.boss_spawned = False
        
        for powerup in self.powerups[:]:
            x1, y1 = powerup.position
            x2, y2 = self.player.position
            distance = math.sqrt((x1 - x2)**2 + (y1 - y2)**2)
            
            if distance < (powerup.size + self.player.width // 2):
                self.apply_powerup(powerup.power_type)
                powerup.active = False
                self.powerups.remove(powerup)
        
        if self.enemies_killed >= self.enemies_to_next_wave:
            self.wave += 1
            self.enemies_killed = 0
            self.enemies_to_next_wave = 10 + self.wave * 7
            self.enemy_spawn_delay = max(400, 1200 - self.wave * 80)
            self.wave_start_time = time.time()
            self.boss_spawned = False
            
            self.player.particles.add_explosion(
                SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2,
                COLORS['PURPLE'], 40, 2.5
            )
    
    def apply_powerup(self, power_type: PowerUpType):
        if power_type == PowerUpType.HEALTH:
            self.player.health = min(self.player.max_health, self.player.health + 40)
            self.player.particles.add_sparkle(
                self.player.position[0], self.player.position[1],
                COLORS['GREEN'], 10
            )
        elif power_type == PowerUpType.SHIELD:
            self.player.shield = min(self.player.max_shield * self.player.shield_capacity,
                                   self.player.shield + 60)
            self.player.particles.add_sparkle(
                self.player.position[0], self.player.position[1],
                COLORS['BLUE'], 10
            )
        elif power_type == PowerUpType.DAMAGE:
            self.player.damage_multiplier += 0.25
            self.player.particles.add_explosion(
                self.player.position[0], self.player.position[1],
                COLORS['RED'], 15, 1.5
            )
        elif power_type == PowerUpType.FIRERATE:
            self.player.fire_rate_multiplier += 0.2
            self.player.particles.add_explosion(
                self.player.position[0], self.player.position[1],
                COLORS['YELLOW'], 15, 1.5
            )
        elif power_type == PowerUpType.SPEED:
            self.player.speed_multiplier += 0.15
            self.player.particles.add_explosion(
                self.player.position[0], self.player.position[1],
                COLORS['TEAL'], 12, 1.2
            )
        elif power_type == PowerUpType.WEAPON:
            if self.player.upgrade_weapon():
                x, y = self.player.position
                self.player.particles.add_explosion(x, y, COLORS['PURPLE'], 25, 2.0)
        elif power_type == PowerUpType.COIN:
            coins = random.randint(25, 75)
            self.player.add_coins(coins)
            self.player.particles.add_explosion(
                self.player.position[0], self.player.position[1],
                COLORS['GOLD'], 20, 1.8
            )
    
    def buy_skin(self, skin_item: ShopItem):
        if skin_item.unlocked:
            self.current_skin = skin_item.skin_type
            self.player.skin = skin_item.skin_type
            self.player.skin_data = self.player.get_skin_data()
            self.save_game_data()
            return True
        elif self.total_coins >= skin_item.price:
            self.total_coins -= skin_item.price
            skin_item.unlocked = True
            self.unlocked_skins.append(skin_item.skin_type)
            self.current_skin = skin_item.skin_type
            self.player.skin = skin_item.skin_type
            self.player.skin_data = self.player.get_skin_data()
            self.save_game_data()
            return True
        return False
    
    def draw_ui(self):
        for item in self.ui_items:
            if isinstance(item, tk.Canvas):
                item.destroy()
            else:
                self.canvas.delete(item)
        self.ui_items.clear()
        
        if self.state == GameState.SHOP:
            self.draw_shop()
            return
        
        stats_bg = self.canvas.create_rectangle(
            SCREEN_WIDTH - 220, 10,
            SCREEN_WIDTH - 10, 160,
            fill='#111111', outline=self.player.skin_data['secondary'].to_hex(), width=2
        )
        self.ui_items.append(stats_bg)
        
        stats = [
            f"Счет: {self.score}",
            f"Волна: {self.wave}",
            f"Монеты: {self.player.coins}",
            f"Уровень: {self.player.level}",
            f"Оружие: {self.player.weapon_level}/5",
            f"Всего монет: {self.total_coins}",
            f"Рекорд: {self.high_score}"
        ]
        
        for i, stat in enumerate(stats):
            text = self.canvas.create_text(
                SCREEN_WIDTH - 115, 30 + i * 20,
                text=stat, anchor="center",
                fill=COLORS['WHITE'].to_hex(), font=("Arial", 11)
            )
            self.ui_items.append(text)
        
        bar_width = 300
        bar_height = 24
        
        bars_bg = self.canvas.create_rectangle(
            20, 20,
            20 + bar_width + 4, 20 + bar_height * 2 + 20,
            fill='#111111', outline=self.player.skin_data['secondary'].to_hex(), width=2
        )
        self.ui_items.append(bars_bg)
        
        health_fill = int((self.player.health / self.player.max_health) * bar_width)
        if health_fill > 0:
            health_bg = self.canvas.create_rectangle(
                22, 22,
                22 + bar_width, 22 + bar_height,
                fill=COLORS['DARK_RED'].to_hex(), outline="", width=0
            )
            self.ui_items.append(health_bg)
            
            health_bar = self.canvas.create_rectangle(
                22, 22,
                22 + health_fill, 22 + bar_height,
                fill=COLORS['GREEN'].to_hex(), outline="", width=0
            )
            self.ui_items.append(health_bar)
            
            health_text = self.canvas.create_text(
                22 + bar_width // 2, 22 + bar_height // 2,
                text=f"HP {int(self.player.health)}/{self.player.max_health}",
                fill=COLORS['WHITE'].to_hex(), font=("Arial", 10, "bold")
            )
            self.ui_items.append(health_text)
        
        shield_y = 22 + bar_height + 5
        max_shield = self.player.max_shield * self.player.shield_capacity
        shield_fill = int((self.player.shield / max_shield) * bar_width) if max_shield > 0 else 0
        if shield_fill > 0:
            shield_bg = self.canvas.create_rectangle(
                22, shield_y,
                22 + bar_width, shield_y + bar_height,
                fill=COLORS['DARK_BLUE'].to_hex(), outline="", width=0
            )
            self.ui_items.append(shield_bg)
            
            shield_bar = self.canvas.create_rectangle(
                22, shield_y,
                22 + shield_fill, shield_y + bar_height,
                fill=COLORS['CYAN'].to_hex(), outline="", width=0
            )
            self.ui_items.append(shield_bar)
            
            shield_text = self.canvas.create_text(
                22 + bar_width // 2, shield_y + bar_height // 2,
                text=f"SH {int(self.player.shield)}/{int(max_shield)}",
                fill=COLORS['WHITE'].to_hex(), font=("Arial", 10, "bold")
            )
            self.ui_items.append(shield_text)
        
        exp_y = shield_y + bar_height + 10
        exp_fill = int((self.player.experience / self.player.exp_to_level) * bar_width)
        exp_bg = self.canvas.create_rectangle(
            22, exp_y,
            22 + bar_width, exp_y + 8,
            fill=COLORS['DARK_GREEN'].to_hex(), outline="", width=0
        )
        self.ui_items.append(exp_bg)
        
        if exp_fill > 0:
            exp_bar = self.canvas.create_rectangle(
                22, exp_y,
                22 + exp_fill, exp_y + 8,
                fill=COLORS['YELLOW'].to_hex(), outline="", width=0
            )
            self.ui_items.append(exp_bar)
        
        exp_text = self.canvas.create_text(
            22 + bar_width // 2, exp_y + 4,
            text=f"XP {self.player.experience}/{self.player.exp_to_level}",
            fill=COLORS['WHITE'].to_hex(), font=("Arial", 8)
        )
        self.ui_items.append(exp_text)
        
        if self.state == GameState.MAIN_MENU:
            self.draw_main_menu()
        elif self.state == GameState.GAME_OVER:
            self.draw_game_over()
        elif self.state == GameState.PAUSED:
            self.draw_paused()
    
    def draw_main_menu(self):
        overlay = tk.Canvas(self.root, width=SCREEN_WIDTH, height=SCREEN_HEIGHT,
                          bg='#000000', highlightthickness=0)
        overlay.place(x=0, y=0)
        
        overlay.create_text(
            SCREEN_WIDTH // 2, SCREEN_HEIGHT // 4,
            text="COSMIC DEFENDER",
            fill=self.player.skin_data['engine'].to_hex(), font=("Arial", 48, "bold")
        )
        
        overlay.create_text(
            SCREEN_WIDTH // 2, SCREEN_HEIGHT // 3 + 80,
            text="ENHANCED EDITION",
            fill=COLORS['GOLD'].to_hex(), font=("Arial", 24, "italic")
        )
        
        skin_info_bg = overlay.create_rectangle(
            SCREEN_WIDTH // 2 - 180, SCREEN_HEIGHT // 2 - 70,
            SCREEN_WIDTH // 2 + 180, SCREEN_HEIGHT // 2 - 20,
            fill='#111111', outline=self.player.skin_data['secondary'].to_hex(), width=2
        )
        
        skin_info = overlay.create_text(
            SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 - 45,
            text=f"Текущий скин: {self.current_skin.value.upper()}",
            fill=self.player.skin_data['primary'].to_hex(), 
            font=("Arial", 20, "bold")
        )
        
        buttons = [
            ("Нажмите ПРОБЕЛ для начала игры", SCREEN_HEIGHT // 2),
            ("Нажмите S для открытия магазина", SCREEN_HEIGHT // 2 + 50),
            (f"Ваш рекорд: {self.high_score}", SCREEN_HEIGHT // 2 + 100),
            (f"Всего монет: {self.total_coins}", SCREEN_HEIGHT // 2 + 130),
        ]
        
        for i, (text, y_pos) in enumerate(buttons):
            color = self.player.skin_data['engine'] if i < 2 else COLORS['YELLOW']
            overlay.create_text(
                SCREEN_WIDTH // 2, y_pos,
                text=text,
                fill=color.to_hex(),
                font=("Arial", 18 if i < 2 else 16)
            )
        
        controls = [
            "Управление:",
            "Стрелки - Движение",
            "ПРОБЕЛ - Стрельба (удерживайте)",
            "ESC - Пауза",
            "R - Рестарт (после поражения)",
            "S - Магазин скинов (в главном меню)"
        ]
        
        for i, control in enumerate(controls):
            color = self.player.skin_data['engine'] if i == 0 else COLORS['LIGHT_BLUE']
            overlay.create_text(
                SCREEN_WIDTH // 2, SCREEN_HEIGHT - 150 + i * 25,
                text=control,
                fill=color.to_hex(),
                font=("Arial", 14 if i == 0 else 12)
            )
        
        self.ui_items.append(overlay)
    
    def draw_shop(self):
        overlay = tk.Canvas(self.root, width=SCREEN_WIDTH, height=SCREEN_HEIGHT,
                          bg='#000011', highlightthickness=0)
        overlay.place(x=0, y=0)
        
        overlay.create_text(
            SCREEN_WIDTH // 2, 50,
            text="МАГАЗИН СКИНОВ",
            fill=COLORS['GOLD'].to_hex(), font=("Arial", 36, "bold")
        )
        
        overlay.create_text(
            SCREEN_WIDTH // 2, 100,
            text=f"Ваши монеты: {self.total_coins}",
            fill=COLORS['YELLOW'].to_hex(), font=("Arial", 24)
        )
        
        start_x = 100
        start_y = 150
        item_width = 200
        item_height = 250
        items_per_row = 4
        
        for i, item in enumerate(self.shop_items):
            row = i // items_per_row
            col = i % items_per_row
            
            x = start_x + col * (item_width + 20)
            y = start_y + row * (item_height + 20)
            
            item_color = COLORS['DEEP_PURPLE'] if item.unlocked else COLORS['DARK_BLUE']
            outline_color = COLORS['GOLD'] if item.unlocked else COLORS['GRAY']
            
            if item.skin_type == self.current_skin:
                outline_color = COLORS['NEON_GREEN']
            
            bg = overlay.create_rectangle(
                x, y, x + item_width, y + item_height,
                fill=item_color.to_hex(), outline=outline_color.to_hex(), width=3
            )
            self.ui_items.append(bg)
            
            overlay.create_text(
                x + item_width // 2, y + 30,
                text=item.name.upper(),
                fill=COLORS['WHITE'].to_hex(), font=("Arial", 18, "bold")
            )
            
            if item.unlocked:
                status_text = "РАЗБЛОКИРОВАН" if item.skin_type != self.current_skin else "ВЫБРАН"
                status_color = COLORS['GREEN'] if item.skin_type != self.current_skin else COLORS['GOLD']
                overlay.create_text(
                    x + item_width // 2, y + 60,
                    text=status_text,
                    fill=status_color.to_hex(), font=("Arial", 14, "bold")
                )
            else:
                overlay.create_text(
                    x + item_width // 2, y + 60,
                    text=f"Цена: {item.price} монет",
                    fill=COLORS['YELLOW'].to_hex(), font=("Arial", 14, "bold")
                )
            
            overlay.create_text(
                x + item_width // 2, y + 100,
                text=item.description,
                fill=COLORS['LIGHT_BLUE'].to_hex(), font=("Arial", 11),
                width=item_width - 20
            )
            
            preview_x = x + item_width // 2
            preview_y = y + item_height // 2 + 30
            
            skin_data = self.player.get_skin_data()
            if item.skin_type == SkinType.NINJA:
                skin_data = PlayerSkin.create_ninja_skin()
            elif item.skin_type == SkinType.CYBER:
                skin_data = PlayerSkin.create_cyber_skin()
            elif item.skin_type == SkinType.FLAME:
                skin_data = PlayerSkin.create_flame_skin()
            elif item.skin_type == SkinType.ICE:
                skin_data = PlayerSkin.create_ice_skin()
            elif item.skin_type == SkinType.GALAXY:
                skin_data = PlayerSkin.create_galaxy_skin()
            elif item.skin_type == SkinType.GOLDEN:
                skin_data = PlayerSkin.create_golden_skin()
            elif item.skin_type == SkinType.DEFAULT:
                skin_data = PlayerSkin.create_default_skin()
            
            preview_size = 40
            preview_points = [
                preview_x, preview_y - preview_size,
                preview_x - preview_size//2, preview_y + preview_size//3,
                preview_x + preview_size//2, preview_y + preview_size//3,
            ]
            
            ship_preview = overlay.create_polygon(
                preview_points,
                fill=skin_data['primary'].to_hex(),
                outline=skin_data['secondary'].to_hex(),
                width=2
            )
            self.ui_items.append(ship_preview)
            
            button_y = y + item_height - 40
            if item.unlocked:
                button_text = "ВЫБРАТЬ" if item.skin_type != self.current_skin else "ВЫБРАН"
                button_color = COLORS['GREEN'] if item.skin_type != self.current_skin else COLORS['GRAY']
            else:
                button_text = "КУПИТЬ"
                button_color = COLORS['GOLD'] if self.total_coins >= item.price else COLORS['DARK_RED']
            
            button = overlay.create_rectangle(
                x + 40, button_y - 20,
                x + item_width - 40, button_y + 20,
                fill=button_color.to_hex(), outline=COLORS['WHITE'].to_hex(), width=2
            )
            
            button_text_id = overlay.create_text(
                x + item_width // 2, button_y,
                text=button_text,
                fill=COLORS['WHITE'].to_hex(), font=("Arial", 12, "bold")
            )
            
            self.ui_items.extend([button, button_text_id])
            
            overlay.tag_bind(button, '<Button-1>', 
                           lambda e, item=item: self.on_shop_item_click(item))
            overlay.tag_bind(button_text_id, '<Button-1>',
                           lambda e, item=item: self.on_shop_item_click(item))
        
        back_button = overlay.create_rectangle(
            SCREEN_WIDTH - 200, SCREEN_HEIGHT - 80,
            SCREEN_WIDTH - 50, SCREEN_HEIGHT - 30,
            fill=COLORS['DARK_RED'].to_hex(), outline=COLORS['WHITE'].to_hex(), width=2
        )
        
        back_text = overlay.create_text(
            SCREEN_WIDTH - 125, SCREEN_HEIGHT - 55,
            text="НАЗАД (ESC)",
            fill=COLORS['WHITE'].to_hex(), font=("Arial", 14, "bold")
        )
        
        overlay.tag_bind(back_button, '<Button-1>', lambda e: self.on_escape())
        overlay.tag_bind(back_text, '<Button-1>', lambda e: self.on_escape())
        
        self.ui_items.extend([overlay, back_button, back_text])
    
    def draw_game_over(self):
        overlay = tk.Canvas(self.root, width=SCREEN_WIDTH, height=SCREEN_HEIGHT,
                          bg='#000000', highlightthickness=0)
        overlay.place(x=0, y=0)
        
        overlay.create_text(
            SCREEN_WIDTH // 2, SCREEN_HEIGHT // 3,
            text="ИГРА ОКОНЧЕНА",
            fill=COLORS['RED'].to_hex(), font=("Arial", 48, "bold")
        )
        
        stats = [
            f"Ваш счет: {self.score}",
            f"Достигнутая волна: {self.wave}",
            f"Монеты собрано: {self.player.coins}",
            f"Уровень игрока: {self.player.level}",
            f"Врагов уничтожено: {self.enemies_killed}",
            f"Ваш рекорд: {self.high_score}",
            f"Всего монет: {self.total_coins}"
        ]
        
        for i, stat in enumerate(stats):
            overlay.create_text(
                SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + i * 30,
                text=stat,
                fill=COLORS['WHITE'].to_hex(), font=("Arial", 16)
            )
        
        overlay.create_text(
            SCREEN_WIDTH // 2, SCREEN_HEIGHT - 150,
            text="Нажмите R для новой игры",
            fill=COLORS['GREEN'].to_hex(), font=("Arial", 18, "bold")
        )
        
        overlay.create_text(
            SCREEN_WIDTH // 2, SCREEN_HEIGHT - 120,
            text="Нажмите ESC для выхода в меню",
            fill=COLORS['YELLOW'].to_hex(), font=("Arial", 16)
        )
        
        self.ui_items.append(overlay)
    
    def draw_paused(self):
        overlay = tk.Canvas(self.root, width=SCREEN_WIDTH, height=SCREEN_HEIGHT,
                          bg='#000000', highlightthickness=0)
        overlay.place(x=0, y=0)
        
        overlay.create_text(
            SCREEN_WIDTH // 2, SCREEN_HEIGHT // 3,
            text="ПАУЗА",
            fill=COLORS['YELLOW'].to_hex(), font=("Arial", 48, "bold")
        )
        
        overlay.create_text(
            SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2,
            text="Нажмите ESC для продолжения",
            fill=COLORS['WHITE'].to_hex(), font=("Arial", 20)
        )
        
        overlay.create_text(
            SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + 40,
            text="Нажмите ESC в меню для выхода",
            fill=COLORS['LIGHT_BLUE'].to_hex(), font=("Arial", 16)
        )
        
        current_stats = [
            f"Счет: {self.score}",
            f"Волна: {self.wave}",
            f"Монеты: {self.player.coins}",
            f"Здоровье: {int(self.player.health)}/{self.player.max_health}",
            f"Щит: {int(self.player.shield)}/{int(self.player.max_shield * self.player.shield_capacity)}"
        ]
        
        for i, stat in enumerate(current_stats):
            overlay.create_text(
                SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + 80 + i * 25,
                text=stat,
                fill=COLORS['LIGHT_GREEN'].to_hex(), font=("Arial", 14)
            )
        
        self.ui_items.append(overlay)
    
    def draw(self):
        self.canvas.delete("all")
        
        if not hasattr(self, 'starfield'):
            self.starfield = StarField(self.canvas, STAR_COUNT, 4)
        
        self.starfield.update()
        
        if self.state == GameState.PLAYING:
            for powerup in self.powerups:
                powerup.draw()
            
            for enemy in self.enemies:
                enemy.draw()
            
            for bullet in self.bullets:
                bullet.draw()
            
            self.player.draw()
        
        self.draw_ui()
        
        if self.state == GameState.PLAYING and time.time() - self.wave_start_time < 3.0:
            time_passed = time.time() - self.wave_start_time
            fade_progress = time_passed / 3.0
            
            if fade_progress < 0.5:
                scale = 0.5 + fade_progress
                brightness = fade_progress * 2
            else:
                scale = 1.5 - fade_progress
                brightness = 2.0 - (fade_progress * 2)
            
            base_color = COLORS['YELLOW']
            faded_color = Color(
                int(base_color.r * brightness),
                int(base_color.g * brightness),
                int(base_color.b * brightness)
            )
            
            font_size = int(64 * scale)
            
            wave_text = self.canvas.create_text(
                SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2,
                text=f"ВОЛНА {self.wave}",
                fill=faded_color.to_hex(), 
                font=("Arial", font_size, "bold")
            )
    
    def update_game(self):
        current_time = time.time()
        delta_time = current_time - self.last_update
        
        self.handle_input()
        self.update(delta_time)
        self.draw()
        
        self.last_update = current_time
        self.root.after(int(1000 / FPS), self.update_game)
    
    def run(self):
        self.root.mainloop()

# Запуск игры
if __name__ == "__main__":
    try:
        game = CosmicDefender()
        game.run()
    except Exception as e:
        print(f"Произошла ошибка при запуске игры: {e}")
        import traceback
        traceback.print_exc()
        messagebox.showerror("Ошибка", f"Не удалось запустить игру:\n{str(e)}")