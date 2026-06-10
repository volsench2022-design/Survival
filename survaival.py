import sys
import random
import math
import time

try:
    import pygame
except ImportError:
    try:
        import pygame_ce as pygame
    except ImportError:
        print("Pygame is required. Install with: python -m pip install pygame")
        sys.exit(1)

pygame.init()

# Game Constants
SCREEN_WIDTH = 1280
SCREEN_HEIGHT = 768
TILE_SIZE = 32
WORLD_WIDTH = 220
WORLD_HEIGHT = 80
GRAVITY = 0.8
MAX_FALL_SPEED = 20

# Tile Types
TILE_EMPTY, TILE_GRASS, TILE_DIRT, TILE_STONE, TILE_SAND = 0, 1, 2, 3, 4
TILE_SNOW, TILE_WATER, TILE_LAVA, TILE_WOOD, TILE_COAL = 5, 6, 7, 8, 9
TILE_IRON, TILE_GOLD, TILE_DIAMOND, TILE_CRYSTAL, TILE_MUD = 10, 11, 12, 13, 14
TILE_VINE, TILE_ICE, TILE_CACTUS, TILE_BEDROCK = 15, 16, 17, 18

TILE_COLORS = {
    TILE_EMPTY: (40, 42, 54), TILE_GRASS: (75, 160, 75), TILE_DIRT: (126, 98, 62),
    TILE_STONE: (110, 110, 120), TILE_SAND: (215, 190, 130), TILE_SNOW: (235, 240, 250),
    TILE_WATER: (60, 110, 200), TILE_LAVA: (255, 140, 50), TILE_WOOD: (120, 80, 45),
    TILE_COAL: (40, 40, 45), TILE_IRON: (172, 146, 120), TILE_GOLD: (225, 190, 85),
    TILE_DIAMOND: (120, 210, 220), TILE_CRYSTAL: (180, 110, 220), TILE_MUD: (100, 72, 40),
    TILE_VINE: (50, 180, 80), TILE_ICE: (160, 210, 235), TILE_CACTUS: (70, 130, 40),
    TILE_BEDROCK: (45, 45, 45),
}

SOLID_TILES = {TILE_GRASS, TILE_DIRT, TILE_STONE, TILE_SAND, TILE_SNOW, TILE_WOOD, TILE_COAL, 
               TILE_IRON, TILE_GOLD, TILE_DIAMOND, TILE_CRYSTAL, TILE_MUD, TILE_ICE, TILE_CACTUS, TILE_BEDROCK}

BIOME_DEFS = {
    "forest": {"surface": TILE_GRASS, "ore": TILE_COAL, "enemies": ["boar", "wolf"]},
    "desert": {"surface": TILE_SAND, "ore": TILE_GOLD, "enemies": ["scorpion", "sand_wraith"]},
    "snow": {"surface": TILE_SNOW, "ore": TILE_IRON, "enemies": ["ice_wolf", "frost_spider"]},
    "jungle": {"surface": TILE_MUD, "ore": TILE_COAL, "enemies": ["jungle_spider", "snake"]},
    "swamp": {"surface": TILE_MUD, "ore": TILE_CRYSTAL, "enemies": ["swamp_zombie", "green_slime"]},
    "mountains": {"surface": TILE_STONE, "ore": TILE_DIAMOND, "enemies": ["mountain_goat", "rock_troll"]},
    "ocean": {"surface": TILE_WATER, "ore": TILE_GOLD, "enemies": ["sea_serpent", "pirate"]},
    "volcanic": {"surface": TILE_LAVA, "ore": TILE_GOLD, "enemies": ["lava_elemental", "fire_drake"]},
}

CRAFTING = {
    ("wood", 4): ("workbench", 1),
    ("stone", 6): ("furnace", 1),
    ("wood", 2, "stone", 2): ("axe", 1),
    ("wood", 2, "stone", 2, "iron", 1): ("pickaxe", 1),
    ("wood", 1, "coal", 1): ("torch", 4),
    ("wood", 4, "plant", 4): ("bed", 1),
    ("wood", 2, "iron", 1): ("sword", 1),
    ("wood", 2, "iron", 2): ("bow", 1),
    ("plant", 3): ("food", 2),
    ("water", 1): ("drink", 1),
    ("wood", 1, "stone", 1): ("chest", 1),
}

ITEMS = {
    "wood": {"stack": 99, "durability": 80}, "stone": {"stack": 99}, "coal": {"stack": 99},
    "iron": {"stack": 99}, "gold": {"stack": 99}, "diamond": {"stack": 99},
    "crystal": {"stack": 20}, "plant": {"stack": 99}, "water": {"stack": 50},
    "food": {"stack": 20, "health": 20, "hunger": 30}, "drink": {"stack": 20, "thirst": 40},
    "torch": {"stack": 99}, "axe": {"stack": 1, "speed": 1.2, "durability": 80},
    "pickaxe": {"stack": 1, "speed": 1.1, "durability": 80}, "sword": {"stack": 1, "damage": 5, "durability": 90},
    "bow": {"stack": 1, "damage": 4, "durability": 70}, "workbench": {"stack": 5},
    "furnace": {"stack": 5}, "bed": {"stack": 1}, "chest": {"stack": 5},
}

BOSSES = ["Forest Guardian", "Giant Worm", "Ice Titan", "Desert Colossus", "Volcano Dragon",
          "Ancient Golem", "Sea Serpent", "Shadow King", "Crystal Queen", "World Destroyer"]

class Inventory:
    def __init__(self, size=30):
        self.slots = [None] * size
        self.hotbar = 0

    def add_item(self, item_id, amount=1):
        if item_id not in ITEMS:
            return False
        limit = ITEMS[item_id]["stack"]
        for i, slot in enumerate(self.slots):
            if slot and slot[0] == item_id and slot[1] < limit:
                take = min(limit - slot[1], amount)
                self.slots[i] = (item_id, slot[1] + take)
                amount -= take
                if amount <= 0:
                    return True
        for i, slot in enumerate(self.slots):
            if not slot:
                put = min(amount, limit)
                self.slots[i] = (item_id, put)
                amount -= put
                if amount <= 0:
                    return True
        return False

    def remove_item(self, item_id, amount=1):
        for i, slot in enumerate(self.slots):
            if slot and slot[0] == item_id:
                if slot[1] > amount:
                    self.slots[i] = (item_id, slot[1] - amount)
                    return True
                amount -= slot[1]
                self.slots[i] = None
        return amount <= 0

    def count(self, item_id):
        return sum(slot[1] for slot in self.slots if slot and slot[0] == item_id)

class Camera:
    def __init__(self, w, h):
        self.x = self.y = 0
        self.w, self.h = w, h

    def apply(self, rect):
        return pygame.Rect(rect.x - self.x, rect.y - self.y, rect.w, rect.h)

    def update(self, target):
        self.x = target.centerx - self.w // 2
        self.y = target.centery - self.h // 2
        self.x = max(0, min(self.x, WORLD_WIDTH * TILE_SIZE - self.w))
        self.y = max(0, min(self.y, WORLD_HEIGHT * TILE_SIZE - self.h))

class World:
    def __init__(self):
        self.seed = random.randint(0, 999999)
        self.rng = random.Random(self.seed)
        self.tiles = [[TILE_EMPTY] * WORLD_HEIGHT for _ in range(WORLD_WIDTH)]
        self.biomes = ["forest"] * WORLD_WIDTH
        self.generate()

    def generate_noise(self, scale, offset=0):
        vals = [self.rng.random() for _ in range(WORLD_WIDTH)]
        smooth = [(vals[i-1] if i > 0 else vals[i] + vals[i] + (vals[i+1] if i < WORLD_WIDTH-1 else vals[i])) / 3 
                  for i in range(WORLD_WIDTH)]
        return [min(1.0, max(0.0, v * scale + offset)) for v in smooth]

    def biome_at(self, heat, moisture):
        if heat < 0.25:
            return "snow"
        if heat > 0.75 and moisture < 0.35:
            return "desert"
        if moisture > 0.7 and heat > 0.5:
            return "jungle"
        if moisture > 0.5 and heat < 0.5:
            return "swamp"
        if heat > 0.8:
            return "volcanic"
        if heat < 0.4 and moisture < 0.5:
            return "mountains"
        if moisture > 0.65:
            return "ocean"
        return "forest"

    def generate(self):
        heat = self.generate_noise(1.0)
        moisture = self.generate_noise(1.0)
        terrain = self.generate_noise(0.9, -0.15)

        for x in range(WORLD_WIDTH):
            self.biomes[x] = self.biome_at(heat[x], moisture[x])
            surface = BIOME_DEFS[self.biomes[x]]["surface"]
            elev = int(WORLD_HEIGHT * (0.35 + terrain[x] * 0.25))
            elev = min(WORLD_HEIGHT - 10, max(10, elev))

            for y in range(WORLD_HEIGHT):
                if y < elev:
                    self.tiles[x][y] = TILE_EMPTY
                elif y == elev:
                    self.tiles[x][y] = surface
                elif y < elev + 4:
                    self.tiles[x][y] = TILE_SNOW if self.biomes[x] == "snow" else TILE_DIRT
                elif y < elev + 12:
                    self.tiles[x][y] = TILE_STONE
                elif y < elev + 18:
                    self.tiles[x][y] = self.rng.choice([TILE_STONE, TILE_COAL, TILE_COAL, TILE_DIRT])
                else:
                    self.tiles[x][y] = self.rng.choice([TILE_STONE, TILE_IRON, TILE_GOLD, TILE_DIAMOND, TILE_CRYSTAL])

            if self.biomes[x] == "desert" and self.rng.random() < 0.06:
                self.tiles[x][elev - 1] = TILE_CACTUS
            elif self.biomes[x] == "ocean":
                for y in range(elev, min(WORLD_HEIGHT, elev + 8)):
                    self.tiles[x][y] = TILE_WATER
            elif self.biomes[x] == "volcanic" and self.rng.random() < 0.04:
                for y in range(max(0, elev - 2), min(WORLD_HEIGHT, elev + 2)):
                    self.tiles[x][y] = TILE_LAVA

    def tile_at(self, x, y):
        if x < 0 or x >= WORLD_WIDTH or y < 0 or y >= WORLD_HEIGHT:
            return TILE_BEDROCK
        return self.tiles[x][y]

    def destroy_tile(self, x, y):
        if 0 <= x < WORLD_WIDTH and 0 <= y < WORLD_HEIGHT:
            tile = self.tiles[x][y]
            if tile == TILE_WATER:
                return TILE_WATER
            if tile not in (TILE_EMPTY, TILE_LAVA, TILE_BEDROCK):
                self.tiles[x][y] = TILE_EMPTY
                return tile
        return None

    def place_tile(self, x, y, tile):
        if 0 <= x < WORLD_WIDTH and 0 <= y < WORLD_HEIGHT and self.tiles[x][y] == TILE_EMPTY:
            self.tiles[x][y] = tile
            return True
        return False

    def surface_at(self, x):
        for y in range(WORLD_HEIGHT):
            if self.tiles[x][y] != TILE_EMPTY:
                return y
        return WORLD_HEIGHT - 1

class Actor:
    def __init__(self, x, y, w, h, color):
        self.rect = pygame.Rect(x, y, w, h)
        self.vel = pygame.math.Vector2(0, 0)
        self.on_ground = False
        self.health = 100
        self.color = color

    def apply_gravity(self, dt):
        if not self.on_ground:
            self.vel.y = min(MAX_FALL_SPEED, self.vel.y + GRAVITY)
            self.rect.y += self.vel.y

    def move(self, dx, dy, world):
        self.rect.x += dx
        self.collide(dx, 0, world)
        self.rect.y += dy
        self.collide(0, dy, world)

    def collide(self, dx, dy, world):
        self.on_ground = False
        for x in range(int(self.rect.left // TILE_SIZE), int(math.ceil(self.rect.right / TILE_SIZE))):
            for y in range(int(self.rect.top // TILE_SIZE), int(math.ceil(self.rect.bottom / TILE_SIZE))):
                if 0 <= x < WORLD_WIDTH and 0 <= y < WORLD_HEIGHT and world.tiles[x][y] in SOLID_TILES:
                    tr = pygame.Rect(x * TILE_SIZE, y * TILE_SIZE, TILE_SIZE, TILE_SIZE)
                    if self.rect.colliderect(tr):
                        if dx > 0:
                            self.rect.right = tr.left
                            self.vel.x = 0
                        if dx < 0:
                            self.rect.left = tr.right
                            self.vel.x = 0
                        if dy > 0:
                            if isinstance(self, Player) and self.vel.y > 14:
                                if not getattr(self, '_fall_dmg', False):
                                    self.health = max(0, self.health - int((self.vel.y - 12) * 2))
                                    self._fall_dmg = True
                            self.rect.bottom = tr.top
                            self.on_ground = True
                            self.vel.y = 0
                        if dy < 0:
                            self.rect.top = tr.bottom
                            self.vel.y = 0

class Player(Actor):
    def __init__(self, world):
        x = (WORLD_WIDTH // 4) * TILE_SIZE
        y = world.surface_at(WORLD_WIDTH // 4) * TILE_SIZE - TILE_SIZE * 2
        super().__init__(x, y, TILE_SIZE - 6, TILE_SIZE * 2 - 6, (200, 200, 60))
        self.world = world
        self.inv = Inventory()
        self.max_health = 100
        self.hunger = 100
        self.thirst = 100
        self.stamina = 100
        self.temp = 50
        self.level = 1
        self.xp = 0
        self.weapon = None
        self.last_attack = 0
        self.damage = 8
        self.cooldown = 0.4
        self.facing = 1
        self.build_tile = TILE_WOOD

    def update(self, dt, keys):
        spd = 180 * dt
        if keys[pygame.K_LSHIFT] and self.stamina > 10:
            spd *= 1.5
            self.stamina -= 25 * dt
        else:
            self.stamina = min(100, self.stamina + 15 * dt)

        dx = 0
        if keys[pygame.K_a]:
            dx -= spd
            self.facing = -1
        if keys[pygame.K_d]:
            dx += spd
            self.facing = 1
        if keys[pygame.K_SPACE] and self.on_ground:
            self.vel.y = -14
            self.on_ground = False

        self.move(dx, 0, self.world)
        self.move(0, self.vel.y, self.world)
        self.apply_gravity(dt)
        self._fall_dmg = False
        self.env_update(dt)

    def env_update(self, dt):
        self.hunger = max(0, self.hunger - 4 * dt)
        self.thirst = max(0, self.thirst - 5 * dt)
        if self.hunger == 0:
            self.health = max(0, self.health - 8 * dt)
        if self.thirst == 0:
            self.health = max(0, self.health - 12 * dt)

        bx = min(max(int(self.rect.centerx / TILE_SIZE), 0), WORLD_WIDTH - 1)
        biome = self.world.biomes[bx]
        temp_delta = 0.02 if biome == "desert" else 0.01 if biome == "volcanic" else -0.03
        self.temp = max(0, min(100, self.temp + temp_delta))

        tile_below = self.world.tile_at(int(self.rect.centerx / TILE_SIZE), int((self.rect.bottom - 1) / TILE_SIZE))
        if tile_below == TILE_LAVA:
            self.health = max(0, self.health - 18 * dt)
            self.temp = min(100, self.temp + 15 * dt)
        elif tile_below == TILE_WATER:
            self.thirst = min(100, self.thirst + 10 * dt)

        if self.temp <= 5:
            self.health = max(0, self.health - 5 * dt)
        elif self.temp >= 95:
            self.health = max(0, self.health - 5 * dt)

    def attack(self, enemies, current_time):
        if current_time - self.last_attack < self.cooldown:
            return
        self.last_attack = current_time
        hit_box = pygame.Rect(self.rect.x + self.facing * TILE_SIZE, self.rect.y, TILE_SIZE, self.rect.height)
        dmg = self.damage
        if self.weapon == "sword":
            dmg += 6
        elif self.weapon == "bow":
            dmg += 4
        elif self.weapon == "axe":
            dmg += 3
        for e in enemies:
            if hit_box.colliderect(e.rect):
                e.health = max(0, e.health - dmg)
                if e.health <= 0:
                    self.xp += 20
                    self.level_check()

    def gather(self, mouse_pos):
        tx = (mouse_pos[0] + self.rect.centerx - SCREEN_WIDTH // 2) // TILE_SIZE
        ty = (mouse_pos[1] + self.rect.centery - SCREEN_HEIGHT // 2) // TILE_SIZE
        if 0 <= tx < WORLD_WIDTH and 0 <= ty < WORLD_HEIGHT and self.stamina > 5:
            tile = self.world.tile_at(tx, ty)
            if tile in SOLID_TILES:
                dropped = self.world.destroy_tile(tx, ty)
                if dropped:
                    item_map = {TILE_GRASS: "plant", TILE_DIRT: "stone", TILE_STONE: "stone",
                               TILE_SAND: "stone", TILE_SNOW: "plant", TILE_WOOD: "wood",
                               TILE_COAL: "coal", TILE_IRON: "iron", TILE_GOLD: "gold",
                               TILE_DIAMOND: "diamond", TILE_CRYSTAL: "crystal",
                               TILE_MUD: "plant", TILE_ICE: "water", TILE_CACTUS: "plant", TILE_WATER: "water"}
                    item = item_map.get(dropped)
                    if item:
                        tool_spd = 1.0
                        if self.weapon == "axe" and item == "wood":
                            tool_spd = 1.2
                        elif self.weapon == "pickaxe" and item in ("stone", "coal", "iron", "gold", "diamond"):
                            tool_spd = 1.1
                        self.inv.add_item(item, 1)
                        self.stamina -= 12 / tool_spd
                        self.xp += 2

    def place_block(self, mouse_pos):
        tx = (mouse_pos[0] + self.rect.centerx - SCREEN_WIDTH // 2) // TILE_SIZE
        ty = (mouse_pos[1] + self.rect.centery - SCREEN_HEIGHT // 2) // TILE_SIZE
        if 0 <= tx < WORLD_WIDTH and 0 <= ty < WORLD_HEIGHT:
            if self.inv.remove_item("wood", 1):
                self.world.place_tile(tx, ty, TILE_WOOD)

    def craft(self, recipe_key):
        recipe = CRAFTING.get(recipe_key)
        if not recipe:
            return False
        items = list(recipe_key)
        for i in range(0, len(items), 2):
            if self.inv.count(items[i]) < items[i + 1]:
                return False
        for i in range(0, len(items), 2):
            self.inv.remove_item(items[i], items[i + 1])
        out_item, out_count = recipe
        self.inv.add_item(out_item, out_count)
        if out_item in ("sword", "bow", "axe", "pickaxe"):
            self.weapon = out_item
        self.xp += 10
        self.level_check()
        return True

    def consume(self, item_id):
        if self.inv.remove_item(item_id, 1):
            info = ITEMS.get(item_id, {})
            self.health = min(self.max_health, self.health + info.get("health", 0))
            self.hunger = min(100, self.hunger + info.get("hunger", 0))
            self.thirst = min(100, self.thirst + info.get("thirst", 0))

    def level_check(self):
        while self.xp >= self.level * 50:
            self.xp -= self.level * 50
            self.level += 1
            self.max_health += 5
            self.health = self.max_health

    def draw(self, surf, cam):
        pygame.draw.rect(surf, self.color, cam.apply(self.rect))

    def offset_x(self):
        return max(0, min(self.rect.centerx - SCREEN_WIDTH // 2, WORLD_WIDTH * TILE_SIZE - SCREEN_WIDTH))

    def offset_y(self):
        return max(0, min(self.rect.centery - SCREEN_HEIGHT // 2, WORLD_HEIGHT * TILE_SIZE - SCREEN_HEIGHT))

class Enemy(Actor):
    def __init__(self, x, y, etype, color, world):
        super().__init__(x, y, TILE_SIZE - 8, TILE_SIZE - 8, color)
        self.world = world
        self.etype = etype
        self.health = 35
        self.speed = 70
        self.damage = 7
        self.dir = random.choice([-1, 1])
        self.spawned = time.time()

    def update(self, dt, player):
        if self.health <= 0:
            return
        if abs(self.rect.centerx - player.rect.centerx) < TILE_SIZE * 8:
            self.dir = 1 if player.rect.centerx > self.rect.centerx else -1
            self.vel.x = self.dir * self.speed * dt
        else:
            self.vel.x = self.dir * self.speed * dt * 0.3
        self.move(self.vel.x, 0, self.world)
        self.apply_gravity(dt)
        if self.rect.colliderect(player.rect) and time.time() - self.spawned > 0.5:
            player.health = max(0, player.health - self.damage * dt)

    def draw(self, surf, cam):
        pygame.draw.rect(surf, self.color, cam.apply(self.rect))

class Boss(Enemy):
    def __init__(self, x, y, name, world):
        super().__init__(x, y, name, (220, 80, 80), world)
        self.name = name
        self.health = 200
        self.speed = 90
        self.damage = 14
        self.phase = 1
        self.timer = 0

    def update(self, dt, player):
        if self.health < 150:
            self.phase = 2
        if self.health < 80:
            self.phase = 3
        self.timer += dt
        if self.timer > 2.0 / self.phase:
            self.timer = 0
            self.dir *= -1
        super().update(dt, player)

class Game:
    def __init__(self):
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption("2D Survival - FIXED")
        self.clock = pygame.time.Clock()
        self.world = World()
        self.player = Player(self.world)
        self.camera = Camera(SCREEN_WIDTH, SCREEN_HEIGHT)
        self.enemies = self.spawn_enemies()
        self.bosses = []
        self.day_time = 0
        self.day_length = 90
        self.running = True
        self.game_over = False
        self.font = pygame.font.SysFont("Arial", 16)

    def spawn_enemies(self):
        enemies = []
        for _ in range(12):
            x = random.randint(20, WORLD_WIDTH - 20) * TILE_SIZE
            bx = x // TILE_SIZE
            y = self.world.surface_at(bx) * TILE_SIZE - TILE_SIZE
            biome = self.world.biomes[bx]
            etype = random.choice(BIOME_DEFS[biome]["enemies"])
            colors = {
                "boar": (130, 80, 40), "wolf": (180, 180, 180), "scorpion": (120, 90, 25),
                "sand_wraith": (210, 200, 160), "ice_wolf": (200, 230, 250), "frost_spider": (140, 180, 210),
                "jungle_spider": (80, 40, 40), "snake": (90, 140, 60), "swamp_zombie": (40, 90, 40),
                "green_slime": (50, 160, 70), "mountain_goat": (200, 200, 200), "rock_troll": (110, 90, 80),
                "sea_serpent": (30, 90, 140), "pirate": (120, 80, 60), "lava_elemental": (220, 100, 30),
                "fire_drake": (180, 40, 20),
            }
            enemies.append(Enemy(x, y, etype, colors.get(etype, (190, 50, 50)), self.world))
        return enemies

    def spawn_boss(self):
        x = min(max(self.player.rect.centerx + 15 * TILE_SIZE, TILE_SIZE), WORLD_WIDTH * TILE_SIZE - TILE_SIZE)
        bx = x // TILE_SIZE
        y = self.world.surface_at(bx) * TILE_SIZE - TILE_SIZE
        boss_name = random.choice(BOSSES)
        self.bosses.append(Boss(x, y, boss_name, self.world))

    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            elif event.type == pygame.MOUSEBUTTONDOWN and not self.game_over:
                pos = pygame.mouse.get_pos()
                if event.button == 1:
                    self.player.attack(self.enemies + self.bosses, time.time())
                elif event.button == 3:
                    self.player.gather(pos)
            elif event.type == pygame.KEYDOWN:
                if self.game_over:
                    if event.key == pygame.K_r:
                        self.__init__()
                    elif event.key == pygame.K_ESCAPE:
                        self.running = False
                    continue
                if event.key == pygame.K_c:
                    self.player.craft(("wood", 4))
                elif event.key == pygame.K_v:
                    self.player.craft(("wood", 2, "stone", 2))
                elif event.key == pygame.K_b:
                    self.player.consume("food")
                elif event.key == pygame.K_n:
                    self.player.consume("drink")

    def update(self, dt):
        keys = pygame.key.get_pressed()
        self.player.update(dt, keys)

        bx = min(max(int(self.player.rect.centerx / TILE_SIZE), 0), WORLD_WIDTH - 1)
        self.day_time = (self.day_time + dt) % self.day_length

        for e in list(self.enemies):
            e.update(dt, self.player)
            if e.health <= 0:
                self.enemies.remove(e)

        for boss in list(self.bosses):
            boss.update(dt, self.player)
            if boss.health <= 0:
                self.bosses.remove(boss)
                self.player.xp += 100
                self.player.level_check()

        if len(self.enemies) < 8 and random.random() < 0.02:
            x = random.randint(10, WORLD_WIDTH - 10) * TILE_SIZE
            bx = x // TILE_SIZE
            y = self.world.surface_at(bx) * TILE_SIZE - TILE_SIZE
            biome = self.world.biomes[bx]
            etype = random.choice(BIOME_DEFS[biome]["enemies"])
            colors = {"boar": (130, 80, 40), "wolf": (180, 180, 180), "scorpion": (120, 90, 25)}
            self.enemies.append(Enemy(x, y, etype, colors.get(etype, (190, 50, 50)), self.world))

        if self.player.level >= 10 and not self.bosses and random.random() < 0.01:
            self.spawn_boss()

        if self.player.health <= 0 or self.player.rect.top > WORLD_HEIGHT * TILE_SIZE:
            self.game_over = True

        self.camera.update(self.player.rect)

    def draw(self):
        self.screen.fill((40, 60, 120) if self.day_time < 45 else (20, 30, 60))

        left = int(self.camera.x // TILE_SIZE)
        right = min(WORLD_WIDTH, left + SCREEN_WIDTH // TILE_SIZE + 2)
        top = int(self.camera.y // TILE_SIZE)
        bottom = min(WORLD_HEIGHT, top + SCREEN_HEIGHT // TILE_SIZE + 2)

        for x in range(left, right):
            for y in range(top, bottom):
                tile = self.world.tiles[x][y]
                color = TILE_COLORS.get(tile, TILE_COLORS[TILE_EMPTY])
                rect = pygame.Rect(x * TILE_SIZE, y * TILE_SIZE, TILE_SIZE, TILE_SIZE)
                pygame.draw.rect(self.screen, color, self.camera.apply(rect))

        self.player.draw(self.screen, self.camera)
        for e in self.enemies + self.bosses:
            e.draw(self.screen, self.camera)

        self.draw_ui()

        if self.game_over:
            overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 200))
            self.screen.blit(overlay, (0, 0))
            txt1 = self.font.render("GAME OVER - Press R to restart or ESC to quit", True, (255, 100, 100))
            txt2 = self.font.render(f"Level: {self.player.level} XP: {self.player.xp}", True, (200, 200, 200))
            self.screen.blit(txt1, ((SCREEN_WIDTH - txt1.get_width()) // 2, SCREEN_HEIGHT // 2 - 20))
            self.screen.blit(txt2, ((SCREEN_WIDTH - txt2.get_width()) // 2, SCREEN_HEIGHT // 2 + 10))

        pygame.display.flip()

    def draw_ui(self):
        ui_y = SCREEN_HEIGHT - 100
        pygame.draw.rect(self.screen, (20, 20, 20), (0, ui_y, SCREEN_WIDTH, 100))

        h_pct = self.player.health / self.player.max_health
        pygame.draw.rect(self.screen, (100, 100, 100), (10, ui_y + 10, 200, 15))
        pygame.draw.rect(self.screen, (200, 50, 50), (10, ui_y + 10, int(200 * h_pct), 15))
        
        h_pct = self.player.hunger / 100
        pygame.draw.rect(self.screen, (100, 100, 100), (10, ui_y + 30, 200, 15))
        pygame.draw.rect(self.screen, (220, 140, 30), (10, ui_y + 30, int(200 * h_pct), 15))

        t_pct = self.player.thirst / 100
        pygame.draw.rect(self.screen, (100, 100, 100), (10, ui_y + 50, 200, 15))
        pygame.draw.rect(self.screen, (50, 150, 220), (10, ui_y + 50, int(200 * t_pct), 15))

        s_pct = self.player.stamina / 100
        pygame.draw.rect(self.screen, (100, 100, 100), (10, ui_y + 70, 200, 15))
        pygame.draw.rect(self.screen, (100, 200, 100), (10, ui_y + 70, int(200 * s_pct), 15))

        txt = self.font.render(f"L:{self.player.level} HP:{int(self.player.health)} Hunger:{int(self.player.hunger)} Thirst:{int(self.player.thirst)} Weapon:{self.player.weapon or 'None'}", True, (200, 200, 200))
        self.screen.blit(txt, (220, ui_y + 10))

    def run(self):
        while self.running:
            dt = self.clock.tick(60) / 1000.0
            self.handle_events()
            if not self.game_over:
                self.update(dt)
            self.draw()
        pygame.quit()

if __name__ == "__main__":
    Game().run()
