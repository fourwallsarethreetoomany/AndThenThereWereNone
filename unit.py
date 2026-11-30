# unit.py  define units and their behavior, remember to import units to main
import math
import random
import pygame

try:
    from setup import CELL_SIZE
except ImportError:
    CELL_SIZE = 150

from combat import Projectile, MuzzleFlash, Explosion
from equipment import Gun
from grid import TacticalGrid, astar_pathfind

# 0.5 second spotting update interval at 60 FPS
SPOT_UPDATE_DELAY = 30

# black and red placeholder
COLOR_BLUE_SOLDIER   = (55, 125, 220)
COLOR_RED_SOLDIER    = (215, 45, 55)
COLOR_SELECTED_RING  = (240, 205, 90)
COLOR_SUPPRESSED_TINT= (180, 80, 60)
COLOR_DEAD_SOLDIER   = (65, 55, 60) #placeholder, make a red cross symbol later

# 4-state transition matrix when a unit comes under attack:
# States: STAND_AND_FIGHT (OKAY), PINNED (PINNED), RUN_FOR_COVER (RUNNING), BROKEN (FLEEING)
MORALE_STATES = ["STAND_AND_FIGHT", "PINNED", "RUN_FOR_COVER", "BROKEN"]

LOW_SUPP_TRANSITION_MATRIX = {
    "STAND_AND_FIGHT": [0.75, 0.10, 0.13, 0.02],
    "PINNED":          [0.45, 0.35, 0.15, 0.05],
    "RUN_FOR_COVER":   [0.50, 0.15, 0.30, 0.05],
    "BROKEN":          [0.25, 0.25, 0.20, 0.30],
}

HIGH_SUPP_TRANSITION_MATRIX = {
    "STAND_AND_FIGHT": [0.05, 0.40, 0.15, 0.40],
    "PINNED":          [0.02, 0.48, 0.08, 0.42],
    "RUN_FOR_COVER":   [0.04, 0.36, 0.18, 0.42],
    "BROKEN":          [0.01, 0.24, 0.05, 0.70],
}


def get_unit_status_indicator(unit):
    """Returns (label, rgb_color) among OKAY, PINNED, RUNNING, FLEEING."""
    state = getattr(unit, "morale_state", "STAND_AND_FIGHT")
    if getattr(unit, "broken_turns", 0) > 0 or state == "BROKEN":
        return "FLEEING", (255, 145, 50)
    if getattr(unit, "pinned_turns", 0) > 0 or state == "PINNED":
        return "PINNED", (255, 80, 80)
    if state == "RUN_FOR_COVER":
        return "RUNNING", (245, 210, 80)
    return "OKAY", (130, 230, 140)


def evaluate_under_attack_reaction(unit, grid: TacticalGrid, all_units):
    """Evaluate suppression-weighted transition matrix when under attack."""
    if getattr(unit, "broken_turns", 0) > 0:
        return "BROKEN"

    cur_cell = grid.get_cell(unit.gx, unit.gy)
    cur_cover = getattr(cur_cell, "cover_val", 0.0) if cur_cell else 0.0

    best_cover_cell = None
    best_cover_val = cur_cover
    for dx in range(-3, 4):
        for dy in range(-3, 4):
            if dx == 0 and dy == 0:
                continue
            cand = grid.get_cell(unit.gx + dx, unit.gy + dy)
            if not cand or getattr(cand, "move_weight", 1.0) >= 999.0:
                continue
            if cand.occupant is not None and cand.occupant is not unit:
                continue
            cval = getattr(cand, "cover_val", 0.0)
            if cval > best_cover_val:
                best_cover_val = cval
                best_cover_cell = cand

    supp = max(0.0, min(1.0, getattr(unit, "suppression", 0.0) / 100.0))
    motiv_attr = getattr(unit, "motivation", 100.0)
    morale_attr = unit.avg_morale() if hasattr(unit, "avg_morale") else 100.0
    motiv = max(0.05, min(1.0, (0.5 * motiv_attr + 0.5 * morale_attr) / 100.0))
    exp = max(0.25, min(2.0, getattr(unit, "experience", 1.0)))

    cur_state = getattr(unit, "morale_state", "STAND_AND_FIGHT")
    low_row = LOW_SUPP_TRANSITION_MATRIX.get(cur_state, LOW_SUPP_TRANSITION_MATRIX["STAND_AND_FIGHT"])
    high_row = HIGH_SUPP_TRANSITION_MATRIX.get(cur_state, HIGH_SUPP_TRANSITION_MATRIX["STAND_AND_FIGHT"])

    # Interpolate transition matrix row directly by suppression meter (0.0 -> 1.0)
    w_fight = (1.0 - supp) * low_row[0] + supp * high_row[0]
    w_pin   = (1.0 - supp) * low_row[1] + supp * high_row[1]
    w_cover = (1.0 - supp) * low_row[2] + supp * high_row[2]
    w_break = (1.0 - supp) * low_row[3] + supp * high_row[3]

    # Experience & motivation modifiers
    resilience = max(0.2, 0.50 * exp + 0.70 * motiv)
    w_fight *= (0.55 + 0.55 * resilience)
    w_pin   *= (1.15 - 0.15 * min(1.5, resilience))
    w_cover *= (0.75 + 0.35 * exp)
    w_break *= max(0.25, 1.45 - 0.55 * resilience)

    # Nearby cover modifier
    if cur_cover >= 0.45:
        w_fight *= (1.0 + 0.55 * cur_cover)
        w_cover *= 0.35
        w_break *= 0.75
    elif best_cover_cell is not None and best_cover_val > cur_cover + 0.15:
        w_cover *= (1.0 + 1.80 * best_cover_val)
    else:
        w_pin   *= 1.20
        w_break *= 1.15

    # If already pinned this turn, unit cannot un-pin or run to cover; it either stays pinned or breaks & flees
    if getattr(unit, "pinned_turns", 0) > 0:
        w_fight = 0.0
        w_cover = 0.0

    weights = [max(0.0, w_fight), max(0.01, w_pin), max(0.0, w_cover), max(0.01, w_break)]
    new_state = random.choices(MORALE_STATES, weights=weights, k=1)[0]
    unit.morale_state = new_state

    if new_state == "STAND_AND_FIGHT":
        unit.current_action = "OKAY"

    elif new_state == "PINNED":
        unit.pinned_turns = max(getattr(unit, "pinned_turns", 0), 1)
        unit.locked_this_turn = True
        unit.path.clear()
        unit.current_action = "PINNED"

    elif new_state == "RUN_FOR_COVER":
        if best_cover_cell is not None and (best_cover_cell.gx, best_cover_cell.gy) != (unit.gx, unit.gy):
            p = astar_pathfind(grid, unit.gx, unit.gy, best_cover_cell.gx, best_cover_cell.gy, "Sneak", unit)
            if p:
                unit.path = p
            unit.speed = max(unit.speed, getattr(unit, "base_speed", 1.6) * 1.45)
        unit.current_action = "RUNNING"

    elif new_state == "BROKEN":
        unit.pinned_turns = 0
        unit.broken_turns = max(getattr(unit, "broken_turns", 0), 1)
        unit.locked_this_turn = True
        unit.selected = False

        nearest_enemy = None
        nearest_dist = 1e9
        for other in all_units:
            if getattr(other, "team", None) == unit.team:
                continue
            if hasattr(other, "total_health") and other.total_health() <= 0:
                continue
            d = unit.pos.distance_to(other.pos)
            if d < nearest_dist:
                nearest_dist = d
                nearest_enemy = other

        away_vec = (unit.pos - nearest_enemy.pos) if nearest_enemy else pygame.Vector2(random.choice([-1, 1]), random.choice([-1, 1]))
        if away_vec.length_squared() == 0:
            away_vec = pygame.Vector2(1, 0)

        away_candidates = []
        fallback_candidates = []
        for dx in range(-6, 7):
            for dy in range(-6, 7):
                step_d = abs(dx) + abs(dy)
                if step_d < 2 or step_d > 7:
                    continue
                cand = grid.get_cell(unit.gx + dx, unit.gy + dy)
                if not cand or getattr(cand, "move_weight", 1.0) >= 999.0:
                    continue
                if cand.occupant is not None and cand.occupant is not unit:
                    continue
                fallback_candidates.append(cand)
                if dx * away_vec.x + dy * away_vec.y > 0:
                    away_candidates.append(cand)

        pool = away_candidates if away_candidates else fallback_candidates
        if pool:
            random.shuffle(pool)
            for tgt_cell in pool[:6]:
                p = astar_pathfind(grid, unit.gx, unit.gy, tgt_cell.gx, tgt_cell.gy, "Fast", unit)
                if p:
                    unit.path = p
                    break
        unit.speed = max(unit.speed, getattr(unit, "base_speed", 1.6) * 1.65)
        unit.current_action = "FLEEING"

    return new_state


class CasualtyMarker(pygame.sprite.Sprite):
    def __init__(self, pos, team="blue", soldier_name="", soldier_rank=""):
        super().__init__()
        self.pos = pygame.Vector2(pos)
        self.team = team
        self.soldier_name = soldier_name
        self.soldier_rank = soldier_rank
        self.image = pygame.Surface((16, 16), pygame.SRCALPHA)
        self.rect = self.image.get_rect(center=(int(self.pos.x), int(self.pos.y)))

    def draw(self, surface, camera_offset=(0, 0)):
        cx = int(self.pos.x - camera_offset[0])
        cy = int(self.pos.y - camera_offset[1])
        pygame.draw.circle(surface, (34, 22, 26), (cx, cy), 6)
        cross_color = (185, 38, 48) if self.team == "red" else (115, 155, 210)
        pygame.draw.line(surface, cross_color, (cx - 4, cy), (cx + 4, cy), 2)
        pygame.draw.line(surface, cross_color, (cx, cy - 4), (cx, cy + 4), 2)
        pygame.draw.circle(surface, (15, 10, 12), (cx, cy), 6, 1)


class Fortification(pygame.sprite.Sprite):
    def __init__(self, gx, gy, fort_kind="sandbags", team="blue", effects_group=None):
        super().__init__()
        self.gx = gx
        self.gy = gy
        self.fort_kind = fort_kind
        self.team = team
        self.effects_group = effects_group
        self.pos = pygame.Vector2(gx * CELL_SIZE + CELL_SIZE // 2, gy * CELL_SIZE + CELL_SIZE // 2)
        self.triggered = False
        self.trigger_radius = 42
        self.image = pygame.Surface((CELL_SIZE, CELL_SIZE), pygame.SRCALPHA)
        self._build_visual()
        self.rect = self.image.get_rect(center=(int(self.pos.x), int(self.pos.y)))

    def _build_visual(self):
        self.image.fill((0, 0, 0, 0))
        cx, cy = CELL_SIZE // 2, CELL_SIZE // 2
        if self.fort_kind == "sandbags":
            for i in range(-2, 3):
                pygame.draw.rect(self.image, (165, 145, 105), (cx + i * 18 - 8, cy - 12, 16, 9), border_radius=3)
                pygame.draw.rect(self.image, (95, 82, 55), (cx + i * 18 - 8, cy - 12, 16, 9), 1, border_radius=3)
        elif self.fort_kind == "trench":
            pygame.draw.rect(self.image, (58, 44, 30), (cx - 48, cy - 14, 96, 28), border_radius=4)
            pygame.draw.rect(self.image, (110, 88, 60), (cx - 48, cy - 14, 96, 28), 2, border_radius=4)
        elif self.fort_kind == "dragon_teeth":
            for ox, oy in [(-30, -18), (0, -22), (30, -16), (-18, 18), (18, 20)]:
                pts = [(cx + ox, cy + oy - 10), (cx + ox - 9, cy + oy + 8), (cx + ox + 9, cy + oy + 8)]
                pygame.draw.polygon(self.image, (130, 132, 136), pts)
                pygame.draw.polygon(self.image, (50, 52, 55), pts, 1)
        elif self.fort_kind == "mines":
            for ox, oy in [(-24, -14), (16, -20), (-8, 12), (24, 18)]:
                pygame.draw.circle(self.image, (185, 55, 55), (cx + ox, cy + oy), 5)
                pygame.draw.circle(self.image, (30, 20, 20), (cx + ox, cy + oy), 5, 1)

    def apply_to_grid(self, grid: TacticalGrid):
        cell = grid.get_cell(self.gx, self.gy)
        if not cell:
            return
        if self.fort_kind == "sandbags":
            cell.cover_val = max(cell.cover_val, 0.70)
            cell.armor = max(cell.armor, 25)
        elif self.fort_kind == "trench":
            cell.cover_val = max(cell.cover_val, 0.85)
            cell.concealment = max(cell.concealment, 0.45)
            cell.armor = max(cell.armor, 40)
        elif self.fort_kind == "dragon_teeth":
            cell.move_weight = max(cell.move_weight, 6.0)
            cell.cover_val = max(cell.cover_val, 0.35)
            cell.armor = max(cell.armor, 45)

    def update(self, all_units):
        if self.fort_kind != "mines" or self.triggered:
            return
        for unit in all_units:
            if getattr(unit, "team", None) == self.team:
                continue
            if hasattr(unit, "total_health") and unit.total_health() <= 0:
                continue
            if unit.pos.distance_to(self.pos) <= self.trigger_radius:
                self.triggered = True
                if self.effects_group is not None:
                    self.effects_group.add(Explosion(self.pos, max_radius=46, duration=24))
                if hasattr(unit, "apply_damage"):
                    try:
                        unit.apply_damage(120, "HE", penetration=60)
                    except TypeError:
                        unit.apply_damage(120, "HE")
                self.kill()
                break


class Soldier:
    def __init__(self, name, rank, weapon="weapon", gun_obj=None, grenades_obj=None, radio_obj=None, binoculars_obj=None, weapon_icon_key=None):
        self.name = name
        self.rank = rank
        self.weapon = weapon
        self.condition = 200        # 200 = Peak condition, 100 = Incapacitated, 0 = KIA
        self.morale = 100           # 0 to 100
        self.is_pinned = False
        self.assigned_squad = None
        self.assigned_fireteam = None
        self.gun = gun_obj if gun_obj else Gun(weapon)
        self.grenades = grenades_obj
        self.radio = radio_obj
        self.binoculars = binoculars_obj
        self.weapon_icon_key = weapon_icon_key or self.get_weapon_icon_key()
        self.pos = pygame.Vector2(0, 0)
        self.facing_angle = 0.0

    def get_weapon_icon_key(self):
        w = (self.weapon or (self.gun.name if self.gun else "")).lower()
        if "rpg" in w or "atgm" in w or "spg" in w:
            return "rpg7"
        if "pkm" in w or "rpd" in w or "mg" in w or "pkt" in w or "machine" in w:
            return "mg"
        if "ak" in w or "rifle" in w or "svd" in w:
            return "ak"
        return "placeholder"

    def calculate_cost(self):
        base_req = 1
        base_rar = 0
        if self.gun:
            base_req += self.gun.req_points
            base_rar += self.gun.rarity_points
        if self.grenades:
            base_req += self.grenades.req_points
            base_rar += self.grenades.rarity_points
        if self.radio:
            base_req += self.radio.req_points
            base_rar += self.radio.rarity_points
        if self.binoculars:
            base_req += self.binoculars.req_points
            base_rar += self.binoculars.rarity_points
        return base_req, base_rar


class Squad:
    def __init__(self, squad_leader: Soldier):
        self.leader = squad_leader
        self.members = []
        self.formation_spread = 32
        self.communication_link = True
        self.fireteams = []

    def add_member(self, soldier: Soldier):
        soldier.assigned_squad = self
        self.members.append(soldier)

    def update_morale(self):
        if self.leader.morale < 30 or self.leader.condition <= 0:
            for member in self.members:
                member.morale = max(0, member.morale - 4)

    def calculate_points(self):
        total_req = 0
        total_rar = 0
        for m in self.members:
            r, rar = m.calculate_cost()
            total_req += r
            total_rar += rar
        return total_req, total_rar


class InfantryTeam(pygame.sprite.Sprite):
    def __init__(self, name, squad, team_color="blue", gx=0, gy=0, casualties_group=None, effects_group=None, team_role="RIFLE", unit_icon_key="infantry"):
        super().__init__()
        self.name = name
        self.squad = squad
        self.team = team_color
        self.members = []
        self.gx = gx
        self.gy = gy
        self.pos = pygame.Vector2(gx * CELL_SIZE + CELL_SIZE // 2, gy * CELL_SIZE + CELL_SIZE // 2)
        self.path = []
        self.move_order = "Normal"
        self.base_speed = 1.6
        self.speed = self.base_speed
        self.selected = False
        self.collision_radius = 28
        self.under_fire = False
        self.shoot_cooldown = random.randint(5, 20)
        self.suppression = 0.0
        self.motivation = 100.0
        self.current_action = "OKAY"
        self.mounted = False
        self.assigned_vehicle = None
        self.formation_spread = 26

        self.casualties_group = casualties_group
        self.effects_group = effects_group
        self.local_casualties = []
        self.initial_member_count = 0

        # Infantry spot and engage from 15 grids (2250 px) by default; recon/specialist teams 18 grids
        self.spotting_limit = 15.0 * CELL_SIZE
        self.experience = 1.0
        self.range_estimate_interval = SPOT_UPDATE_DELAY
        self.spotted_targets = {}
        self.team_role = team_role
        self.unit_icon_key = unit_icon_key
        self.spot_timer = 0
        if team_role in ("FO", "SCOUT", "SNIPER"):
            self.spotting_limit = 18.0 * CELL_SIZE

        # Terrain armor & morale/transition-matrix state
        self.terrain_armor = 0
        self.morale_state = "STAND_AND_FIGHT"
        self.pinned_turns = 0
        self.broken_turns = 0
        self.locked_this_turn = False
        self.pending_attack_reaction = False
        self.reaction_cooldown = 0

        self.image = pygame.Surface((CELL_SIZE, CELL_SIZE), pygame.SRCALPHA)
        self.rect = self.image.get_rect(center=(int(self.pos.x), int(self.pos.y)))

    def get_status_indicator(self):
        return get_unit_status_indicator(self)

    def is_pinned(self):
        return self.pinned_turns > 0

    def is_uncontrollable(self):
        return self.broken_turns > 0

    def on_turn_end(self):
        # Suppression meter only decreases after a turn
        if self.suppression > 0:
            self.suppression = max(0.0, self.suppression - 30.0)

        if self.locked_this_turn:
            self.locked_this_turn = False
            return
        if self.pinned_turns > 0:
            self.pinned_turns -= 1
            if self.pinned_turns == 0 and self.morale_state == "PINNED":
                self.morale_state = "STAND_AND_FIGHT"
                self.current_action = "OKAY"
        if self.broken_turns > 0:
            self.broken_turns -= 1
            if self.broken_turns == 0 and self.morale_state == "BROKEN":
                self.morale_state = "STAND_AND_FIGHT"
                self.current_action = "OKAY"

    def add_soldier(self, soldier: Soldier):
        soldier.assigned_fireteam = self
        self.members.append(soldier)
        self.initial_member_count += 1
        self.squad.add_member(soldier)
        self.update_soldier_positions()

    def has_binoculars(self):
        return any(getattr(s, "binoculars", None) is not None for s in self.members if s.condition > 0)

    def get_binoculars_spot_bonus(self):
        bonuses = [s.binoculars.spot_bonus for s in self.members if s.condition > 0 and getattr(s, "binoculars", None) is not None]
        return max(bonuses) if bonuses else 1.0

    def can_call_artillery(self):
        if self.team_role == "FO":
            return True
        return any(getattr(s, "radio", None) is not None for s in self.members if s.condition > 0)

    def get_soldier_world_pos(self, index):
        count = len(self.members)
        if count == 0:
            return pygame.Vector2(self.pos)

        row = index // 2
        col = (index % 2) * 2 - 1
        ox = col * (self.formation_spread * 0.65)
        oy = (row - count / 4.0) * self.formation_spread
        return self.pos + pygame.Vector2(ox, oy)

    def update_soldier_positions(self):
        for idx, s in enumerate(self.members):
            s.pos = self.get_soldier_world_pos(idx)

    def total_health(self):
        return sum(m.condition for m in self.members)

    def avg_morale(self):
        if not self.members:
            return 0
        return sum(m.morale for m in self.members) / len(self.members)

    def calculate_points(self):
        r, rar = 0, 0
        for m in self.members:
            cr, crar = m.calculate_cost()
            r += cr
            rar += crar
        if self.assigned_vehicle:
            r += getattr(self.assigned_vehicle, "req_points", 0)
            rar += getattr(self.assigned_vehicle, "rarity_points", 0)
        return r, rar

    def apply_damage(self, caliber, projectile_type, soldier_index=None, penetration=0):
        base_damage = max(20, caliber * 0.45)
        # Terrain armor reduces incoming damage by percentage (e.g. 10 armor = 10% reduction)
        armor_pct = max(0.0, min(95.0, float(getattr(self, "terrain_armor", 0))))
        damage = max(1, int(base_damage * (1.0 - armor_pct / 100.0)))

        self.suppression = min(100.0, self.suppression + 34.0)
        self.motivation = max(5.0, self.motivation - 6.0)
        self.under_fire = True
        self.pending_attack_reaction = True

        target_soldier = None
        if soldier_index is not None and 0 <= soldier_index < len(self.members):
            if self.members[soldier_index].condition > 0:
                target_soldier = self.members[soldier_index]

        if not target_soldier:
            for s in self.members:
                if s.condition > 0:
                    target_soldier = s
                    break

        if target_soldier:
            target_soldier.condition = max(0, target_soldier.condition - int(damage))
            target_soldier.morale = max(0, target_soldier.morale - 18)

            if target_soldier.condition <= 0:
                self.motivation = max(5.0, self.motivation - 10.0)
                death_pos = pygame.Vector2(target_soldier.pos)
                marker = CasualtyMarker(death_pos, self.team, target_soldier.name, target_soldier.rank)
                if self.casualties_group is not None:
                    self.casualties_group.add(marker)
                else:
                    self.local_casualties.append(marker)

                if target_soldier in self.members:
                    self.members.remove(target_soldier)
                if self.squad and target_soldier in self.squad.members:
                    self.squad.members.remove(target_soldier)

                self.update_soldier_positions()

    def compute_range_estimate(self, enemy, target_concealment=0.0):
        real_range = self.pos.distance_to(enemy.pos)
        error_mult = 5.0 if self.has_binoculars() else 50.0
        concealment_mult = 1.0 + max(0.0, target_concealment) * 3.5
        error_pixels = (error_mult / max(0.3, self.experience)) * (1.0 + (real_range / 1000.0)) * concealment_mult
        sign = random.choice([-1, 1])
        estimated_range = max(0.0, real_range + sign * error_pixels)

        direction = enemy.pos - self.pos
        if direction.length_squared() > 0:
            estimated_pos = self.pos + direction.normalize() * estimated_range
        else:
            estimated_pos = pygame.Vector2(self.pos)

        return real_range, estimated_range, estimated_pos

    def update_tacai_spotting(self, grid: TacticalGrid, all_units, force_estimate=False):
        obs_cell = grid.get_cell(self.gx, self.gy)
        if obs_cell:
            self.terrain_armor = getattr(obs_cell, "armor", 0)
        spot_bonus = getattr(obs_cell, "spot_bonus", 1.0) if obs_cell else 1.0
        bino_bonus = self.get_binoculars_spot_bonus()

        active_enemies = set()
        for other in all_units:
            if other.team == self.team or other.total_health() <= 0:
                continue
            active_enemies.add(other)

            real_range = self.pos.distance_to(other.pos)
            tgt_cell = grid.get_cell(other.gx, other.gy)
            concealment = getattr(tgt_cell, "concealment", 0.0) if tgt_cell else 0.0
            effective_limit = self.spotting_limit * spot_bonus * bino_bonus * max(0.2, 1.0 - concealment)

            if real_range <= effective_limit:
                if other not in self.spotted_targets or force_estimate:
                    r_real, r_est, p_est = self.compute_range_estimate(other, concealment)
                    self.spotted_targets[other] = {
                        "real_range": r_real,
                        "estimated_range": r_est,
                        "estimated_pos": p_est,
                        "estimate_timer": self.range_estimate_interval,
                    }
                else:
                    entry = self.spotted_targets[other]
                    entry["real_range"] = real_range
                    entry["estimate_timer"] -= SPOT_UPDATE_DELAY
                    if entry["estimate_timer"] <= 0:
                        r_real, r_est, p_est = self.compute_range_estimate(other, concealment)
                        entry["real_range"] = r_real
                        entry["estimated_range"] = r_est
                        entry["estimated_pos"] = p_est
                        entry["estimate_timer"] = self.range_estimate_interval
            else:
                self.spotted_targets.pop(other, None)

        for stale in [e for e in self.spotted_targets if e not in active_enemies]:
            self.spotted_targets.pop(stale, None)

    def set_order(self, order_name):
        if self.is_uncontrollable():
            return
        if self.is_pinned() and order_name != "Halt":
            return
        self.move_order = order_name
        if order_name == "Normal":
            self.speed = 1.6
        elif order_name == "Quick":
            self.speed = 2.7
        elif order_name == "Fast":
            self.speed = 3.2
        elif order_name == "Sneak":
            self.speed = 0.95
        elif order_name == "Assault":
            self.speed = 2.1
        elif order_name == "Halt":
            self.path.clear()
        elif order_name == "Mount":
            self.mounted = True
            self.current_action = "Mounted"
        elif order_name == "Dismount":
            self.mounted = False
            self.current_action = "Dismounted"

    def _fire_at(self, aim_pos, projectiles_group, fire_prob=0.4):
        for s in self.members:
            if s.condition > 0 and random.random() < fire_prob:
                w_low = s.weapon.lower()
                if "rpg" in w_low or "spg" in w_low:
                    projectiles_group.add(Projectile(s.pos.x, s.pos.y, 1, aim_pos, 0, 85, "HEAT", self.team, penetration=260, blast_radius=24, effects_group=self.effects_group))
                elif "mortar" in w_low:
                    projectiles_group.add(Projectile(s.pos.x, s.pos.y, 1, aim_pos, 0, 82, "HE", self.team, penetration=20, blast_radius=45, effects_group=self.effects_group))
                else:
                    cal = getattr(s.gun, "caliber", 7.62)
                    projectiles_group.add(Projectile(s.pos.x, s.pos.y, 1, aim_pos, 0, cal, "ball", self.team, penetration=8))
                if self.effects_group is not None:
                    self.effects_group.add(MuzzleFlash(s.pos, aim_pos - s.pos, size=7, duration=5))

    def update(self, grid: TacticalGrid, all_units, projectiles_group):
        if self.total_health() <= 0 and not self.assigned_vehicle:
            self.path.clear()
            self.spotted_targets.clear()
            curr_cell = grid.get_cell(self.gx, self.gy)
            if curr_cell and getattr(curr_cell, "occupant", None) == self:
                curr_cell.occupant = None
            self.kill()
            return

        cur_cell = grid.get_cell(self.gx, self.gy)
        if cur_cell:
            self.terrain_armor = getattr(cur_cell, "armor", 0)

        if self.shoot_cooldown > 0:
            self.shoot_cooldown -= 1

        if self.reaction_cooldown > 0:
            self.reaction_cooldown -= 1

        # Evaluate transition matrix when under attack (no per-frame suppression decay)
        if self.pending_attack_reaction and self.reaction_cooldown <= 0:
            self.pending_attack_reaction = False
            self.reaction_cooldown = 15
            evaluate_under_attack_reaction(self, grid, all_units)

        if self.spot_timer <= 0:
            self.update_tacai_spotting(grid, all_units, force_estimate=True)
            self.spot_timer = SPOT_UPDATE_DELAY - 1
        else:
            self.spot_timer -= 1

        if self.is_pinned():
            self.path.clear()
            self.current_action = "PINNED"

        target_enemy = None
        target_data = None
        closest_est_dist = 99999.0

        # Infantry target from 15 grids (18 grids for Sniper/ATGM/Mortar/SPG-9)
        engage_limit = 18.0 * CELL_SIZE if self.team_role in ("SNIPER", "ATGM", "MORTAR", "SPG9") else 15.0 * CELL_SIZE
        for enemy, data in self.spotted_targets.items():
            est_dist = data["estimated_range"]
            if est_dist <= engage_limit and est_dist < closest_est_dist:
                closest_est_dist = est_dist
                target_enemy = enemy
                target_data = data

        if self.is_uncontrollable():
            self.selected = False
            self.current_action = "FLEEING"
        elif target_enemy and target_data:
            aim_pos = target_data["estimated_pos"]
            if self.move_order == "Assault" and closest_est_dist <= 160 and not self.is_pinned():
                self.path.clear()
                self.current_action = "Assault Firing"
                if self.shoot_cooldown <= 0:
                    self._fire_at(aim_pos, projectiles_group, fire_prob=0.65)
                    self.shoot_cooldown = 35
            elif self.shoot_cooldown <= 0:
                if not self.is_pinned() and self.morale_state != "RUN_FOR_COVER":
                    self.current_action = "Engaging"
                self._fire_at(aim_pos, projectiles_group, fire_prob=0.3 if self.is_pinned() else 0.45)
                self.shoot_cooldown = 55 if self.is_pinned() else 45
        elif self.morale_state == "RUN_FOR_COVER" and self.path:
            self.current_action = "RUNNING"
        elif self.spotted_targets and not self.is_pinned():
            self.current_action = "Tracking Target"
        elif self.path and not self.is_pinned():
            self.current_action = f"Advancing ({self.move_order})"
        elif not self.is_pinned():
            self.current_action = "OKAY"

        if self.path and not self.is_pinned():
            nxt_gx, nxt_gy = self.path[0]
            target_pos = grid.grid_to_world_center(nxt_gx, nxt_gy)
            vec = target_pos - self.pos
            dist = vec.length()
            if dist <= self.speed:
                curr_cell = grid.get_cell(self.gx, self.gy)
                if curr_cell and getattr(curr_cell, "occupant", None) == self:
                    curr_cell.occupant = None

                self.pos = target_pos
                self.gx, self.gy = nxt_gx, nxt_gy
                self.path.pop(0)

                new_cell = grid.get_cell(self.gx, self.gy)
                if new_cell:
                    new_cell.occupant = self
                    self.terrain_armor = getattr(new_cell, "armor", 0)

                if not self.path and self.morale_state == "RUN_FOR_COVER":
                    self.morale_state = "STAND_AND_FIGHT"
                    self.current_action = "OKAY"
            else:
                self.pos += vec.normalize() * self.speed

        self.update_soldier_positions()
        self.rect.center = (int(self.pos.x), int(self.pos.y))

    def draw(self, surface, camera_offset=(0, 0), debug_mode=False):
        ox, oy = int(camera_offset[0]), int(camera_offset[1])

        for marker in self.local_casualties:
            marker.draw(surface, camera_offset)

        if self.total_health() <= 0:
            return

        # Always show the unit's planned path even when not selected
        if self.path:
            pts = [pygame.Vector2(self.pos.x - ox, self.pos.y - oy)] + [
                pygame.Vector2(gx * CELL_SIZE + CELL_SIZE // 2 - ox, gy * CELL_SIZE + CELL_SIZE // 2 - oy)
                for gx, gy in self.path
            ]
            if self.selected:
                path_col = (230, 195, 75)
            else:
                path_col = (105, 170, 235) if self.team == "blue" else (215, 95, 100)
            if len(pts) > 1:
                pygame.draw.lines(surface, path_col, False, pts, 2)
                pygame.draw.circle(surface, path_col, (int(pts[-1].x), int(pts[-1].y)), 5, 2)

            if debug_mode:
                if not hasattr(self, "_debug_font"):
                    self._debug_font = pygame.font.SysFont("Consolas", 11, bold=True)
                wp_lookup = {
                    (w[0], w[1]): (w[2], w[3])
                    for w in getattr(self, "astar_debug", {}).get("waypoints", [])
                }
                for step_idx, (gx, gy) in enumerate(self.path, start=1):
                    px = int(gx * CELL_SIZE + CELL_SIZE // 2 - ox)
                    py = int(gy * CELL_SIZE + CELL_SIZE // 2 - oy)
                    pygame.draw.circle(surface, (255, 240, 120), (px, py), 4)
                    t_name, s_cost = wp_lookup.get((gx, gy), ("?", 0.0))
                    lbl = self._debug_font.render(f"#{step_idx} ({gx},{gy}) {t_name[:6]} c={s_cost}", True, (255, 245, 150))
                    surface.blit(lbl, (px + 6, py - 14))

        if debug_mode:
            spot_r = int(self.spotting_limit * self.get_binoculars_spot_bonus())
            pygame.draw.circle(surface, (90, 120, 90), (int(self.pos.x - ox), int(self.pos.y - oy)), spot_r, 1)
        if self.selected or debug_mode:
            for data in self.spotted_targets.values():
                ep = data["estimated_pos"]
                ex, ey = int(ep.x - ox), int(ep.y - oy)
                pygame.draw.circle(surface, (235, 190, 75), (ex, ey), 7, 1)
                pygame.draw.line(surface, (235, 190, 75), (ex - 5, ey), (ex + 5, ey), 1)
                pygame.draw.line(surface, (235, 190, 75), (ex, ey - 5), (ex, ey + 5), 1)

        for idx, s in enumerate(self.members):
            spos = self.get_soldier_world_pos(idx)
            sx, sy = int(spos.x - ox), int(spos.y - oy)

            base_color = COLOR_BLUE_SOLDIER if self.team == "blue" else COLOR_RED_SOLDIER
            if self.is_uncontrollable():
                base_color = (240, 145, 50)
            elif self.is_pinned() or self.suppression > 50:
                base_color = COLOR_SUPPRESSED_TINT

            pygame.draw.circle(surface, base_color, (sx, sy), 5)
            pygame.draw.circle(surface, (20, 18, 20), (sx, sy), 6, 1)

            if self.selected:
                pygame.draw.circle(surface, COLOR_SELECTED_RING, (sx, sy), 9, 1)

        if self.selected:
            pygame.draw.circle(surface, (220, 50, 60), (int(self.pos.x - ox), int(self.pos.y - oy)), self.collision_radius, 1)