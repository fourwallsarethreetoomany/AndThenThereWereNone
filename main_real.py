# head to the read me for more info!!!
# The map looks horrible because im not an artist, also I want the pathfinding to actually be demonstrated.
# theres no restart button, just control r or something to restart
import random
import pygame
import asyncio
try: #try to not fail ts
    from setup import WIDTH, HEIGHT, CELL_SIZE, GRID_COLS, GRID_ROWS
except ImportError:
    WIDTH, HEIGHT = 1280, 800
    CELL_SIZE = 150
    GRID_COLS = 20
    GRID_ROWS = 20

if GRID_COLS < 20:
    GRID_COLS = 20
if GRID_ROWS < 20:
    GRID_ROWS = 20

from combat import DamageManager, CollisionManager, ArtilleryBattery, ArtilleryManager, BigShell, Explosion
from equipment import Gun, Grenade, Radio, Binoculars
from vehicles import Vehicle, T55, BRDM2
from unit import Soldier, Squad, InfantryTeam, Fortification
from grid import TacticalGrid, astar_pathfind
from ui_button import Button
from ui_forceselector import ForceSelector

pygame.init()
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("AndThereWereNone")
clock              = pygame.time.Clock()
# color
CLR_BG_OBSIDIAN    = (12, 10, 12)
CLR_PANEL_CRIMSON  = (28, 11, 15)
CLR_PANEL_BORDER   = (84, 22, 31)
CLR_CRIMSON_BRIGHT = (185, 34, 48)
CLR_CRIMSON_MUTED  = (125, 26, 36)
CLR_TEXT_LIGHT     = (238, 230, 230)
CLR_TEXT_MUTED     = (170, 148, 152)
CLR_TEXT_GOLD      = (232, 190, 100)
CLR_ACCENT_RED     = (220, 48, 60)
CLR_TEXT_BLUE      = (66, 164, 245)
# time
ACTION_PHASE_TICKS = 10 * 60
SPOT_UPDATE_DELAY  = 0.5 * 60

def _build_fallback_placeholder(size=(40, 24), color=(190, 230, 175)):
    surf = pygame.Surface(size, pygame.SRCALPHA)
    surf.fill(color)
    pygame.draw.rect(surf, (45, 70, 45), surf.get_rect(), 1)
    return surf

def _load_first_image(candidates, size=None, fallback=None):
    for path in candidates:
        try:
            img = pygame.image.load(path).convert_alpha()
            if size:
                img = pygame.transform.smoothscale(img, size)
            return img
        except (pygame.error, FileNotFoundError, OSError):
            continue
    if fallback is not None:
        return pygame.transform.smoothscale(fallback, size) if size else fallback
    return _build_fallback_placeholder(size if size else (40, 24))

#imag
try:
    crew_image         = pygame.image.load("Crewed_Healthy.png").convert_alpha()
except (pygame.error, FileNotFoundError, OSError):
    crew_image         = _build_fallback_placeholder((20, 20), (45, 165, 235))
try:
    crew_light_injury  = pygame.image.load("Crewed_Light_Injury-png").convert_alpha()
except (pygame.error, FileNotFoundError, OSError):
    crew_light_injury  = _load_first_image(["Crewed_Light_Injury.png", "Crewed_Light_Injury-png"], (20, 20), _build_fallback_placeholder((20, 20), (235, 215, 45)))


class IconLibrary:
    def __init__(self):
        self.placeholder_raw = _load_first_image(["placeholder.png", "Placeholder.png", "assets/placeholder.png"], None, _build_fallback_placeholder((48, 28)))
        self.placeholder_unit = pygame.transform.smoothscale(self.placeholder_raw, (72, 42))
        self.placeholder_weapon = pygame.transform.smoothscale(self.placeholder_raw, (38, 16))

        unit_candidates = {
            "t55": ["T55.png", "t55.png", "T-55.png"], # they load the placeholder if these aren't found
            "t62": ["T62.png", "t62.png", "T-62.png"],
            "t64": ["T64.png", "t64.png", "T-64.png"],
            "t72": ["T72.png", "t72.png", "T-72.png"],
            "t80": ["T80.png", "t80.png", "T-80.png"],
            "brdm2": ["BRDM2.png", "brdm2.png", "BRDM.png"],
            "zil131": ["ZIL131.png", "zil131.png", "ZIL.png"],
            "zachlam": ["Zachlam.png", "zachlam.png", "APC.png"],
            "infantry": ["Infantry.png", "infantry.png"],
            "fo": ["FO.png", "fo.png"],
            "atgm": ["ATGM.png", "atgm.png"],
            "sniper": ["Sniper.png", "sniper.png"],
            "mg": ["MG_Team.png", "mg_team.png"],
            "sapper": ["Sapper.png", "sapper.png"],
            "mortar": ["Mortar.png", "mortar.png"],
            "spg9": ["SPG9.png", "spg9.png"],
            "airborne": ["Airborne.png", "airborne.png"],
            "scout": ["Scout.png", "scout.png"],
        }
        self.unit_icons = {}
        for k, files in unit_candidates.items():
            self.unit_icons[k] = _load_first_image(files, (72, 42), self.placeholder_unit)

        weapon_candidates = {
            "ak": ["AK47.png", "ak47.png", "AK74.png", "ak74.png", "AK.png"],
            "mg": ["PKM.png", "pkm.png", "RPD.png", "rpd.png", "MG.png"],
            "rpg7": ["RPG7.png", "rpg7.png", "RPG.png"],
        }
        self.weapon_icons = {}
        for k, files in weapon_candidates.items():
            self.weapon_icons[k] = _load_first_image(files, (38, 16), self.placeholder_weapon)

        self.crew_icons = {
            "HEALTHY": pygame.transform.smoothscale(crew_image, (18, 18)),
            "LIGHT": pygame.transform.smoothscale(crew_light_injury, (18, 18)),
            "SERIOUS": _load_first_image(["Crewed_Serious_Injury.png", "Crewed_Heavy_Injury.png"], (18, 18), _build_fallback_placeholder((18, 18), (235, 115, 35))),
            "KIA": _load_first_image(["Crewed_KIA.png", "Crewed_Dead.png"], (18, 18), _build_fallback_placeholder((18, 18), (165, 25, 35))),
        }

    def get_unit_icon(self, key):
        return self.unit_icons.get(key, self.placeholder_unit)

    def get_weapon_icon(self, key):
        return self.weapon_icons.get(key, self.placeholder_weapon)

    def get_crew_icon(self, status):
        return self.crew_icons.get(status, self.crew_icons["HEALTHY"])


async def main():
    damage_mangr = DamageManager()
    collision_mangr = CollisionManager()
    artillery_mangr = ArtilleryManager()
    icons = IconLibrary()

    units_group = pygame.sprite.Group()
    projectiles_group = pygame.sprite.Group()
    buildings_group = pygame.sprite.Group()
    casualties_group = pygame.sprite.Group()
    effects_group = pygame.sprite.Group()
    fortifications_group = pygame.sprite.Group()

    game_state = "START"
    tactical_grid = TacticalGrid(GRID_COLS, GRID_ROWS)

    camera_x = 0.0
    camera_y = 0.0
    camera_speed = 18.0
# map but small
    MINIMAP_SIZE = 160
    minimap_rect = pygame.Rect(WIDTH - MINIMAP_SIZE - 14, 10, MINIMAP_SIZE, MINIMAP_SIZE)
    minimap_dragging = False
    minimap_terrain_surf = None

    def rebuild_minimap_terrain():
        nonlocal minimap_terrain_surf
        raw = pygame.Surface((tactical_grid.cols, tactical_grid.rows))
        for gx in range(tactical_grid.cols):
            for gy in range(tactical_grid.rows):
                raw.set_at((gx, gy), tactical_grid.cells[gx][gy].color)
        minimap_terrain_surf = pygame.transform.scale(raw, (minimap_rect.width, minimap_rect.height))

    def move_camera_to_minimap_pos(m_pos):
        nonlocal camera_x, camera_y
        rel_x = max(0.0, min(1.0, (m_pos[0] - minimap_rect.x) / float(minimap_rect.width)))
        rel_y = max(0.0, min(1.0, (m_pos[1] - minimap_rect.y) / float(minimap_rect.height)))
        world_w = tactical_grid.cols * CELL_SIZE
        world_h = tactical_grid.rows * CELL_SIZE
        target_wx = rel_x * world_w
        target_wy = rel_y * world_h
        max_cam_x = max(0.0, float(world_w - WIDTH))
        max_cam_y = max(0.0, float(world_h - 640))
        camera_x = max(0.0, min(max_cam_x, target_wx - WIDTH / 2.0))
        camera_y = max(0.0, min(max_cam_y, target_wy - 640 / 2.0))

    rebuild_minimap_terrain()

    turn_number = 1
    turn_phase = "ORDER"
    action_ticks_remaining = 0

    all_teams = []
    selected_squad = None
    force_selector = ForceSelector()
    current_ui_tab = "MOVEMENT"
    debug_mode = False

    arty_modal_open = False
    arty_targeting_mode = False
    arty_selected_battery_idx = 0
    arty_intensity = 4
    arty_duration = 2
    arty_wait_turns = 0
    available_aircraft = []
    pending_airstrikes = []
    airstrike_targeting_mode = False

    selected_mission = {
        "title": "Placeholder",
        "theater": "Placeholder",
        "objective": "Placeholder",
        "intel": "Placeholder",
        "difficulty": "1"
    }

    def run_order_phase_tacai():
        for unit in all_teams:
            if unit.total_health() > 0 and hasattr(unit, "update_tacai_spotting"):
                unit.update_tacai_spotting(tactical_grid, all_teams, force_estimate=True)

    def update_spotting_action():
        for unit in all_teams:
            if unit.total_health() > 0 and hasattr(unit, "update_tacai_spotting"):
                unit.update_tacai_spotting(tactical_grid, all_teams, force_estimate=True)

    def spawn_team_by_role(team_side, gx, gy, role="RIFLE", label=None, squad_override=None):
        gx = max(0, min(GRID_COLS - 1, gx))
        gy = max(0, min(GRID_ROWS - 1, gy))
        ak_gun = Gun("AK-74", 5.45, "Rifle", 8, 0)
        rpd_gun = Gun("PKM MG", 7.62, "MachineGun", 16, 4)
        svd_gun = Gun("SVD Marksman", 7.62, "Sniper", 20, 6)
        rpg_gun = Gun("RPG-7", 85, "Rifle", 24, 5)
        f1_grenades = Grenade("F-1 Grenade", 2, 4, 0)
        squad_radio = Radio("R-105M Radio", 100, 15, 5)
        field_binos = Binoculars("B-8x30 Binoculars")

        role_up = role.upper()
        icon_map = {
            "RIFLE": "infantry", "SCOUT": "scout", "AIRBORNE": "airborne",
            "FO": "fo", "ATGM": "atgm", "SNIPER": "sniper",
            "MG": "mg", "SAPPER": "sapper", "MORTAR": "mortar", "SPG9": "spg9"
        }
        u_icon = icon_map.get(role_up, "infantry")

        if role_up == "FO":
            leader = Soldier("FO Spotter", "Lieutenant", "AK-74", ak_gun, None, squad_radio, binoculars_obj=field_binos)
            soldiers = [leader, Soldier("FO Radioman", "Corporal", "AK-74", ak_gun, None, squad_radio)]
        elif role_up == "ATGM":
            leader = Soldier("AT Gunner", "Sergeant", "RPG-7", rpg_gun, None)
            soldiers = [leader, Soldier("AT Loader", "Private", "AK-74", ak_gun, f1_grenades)]
        elif role_up == "SNIPER":
            leader = Soldier("Marksman", "Sergeant", "SVD", svd_gun, None, binoculars_obj=field_binos)
            soldiers = [leader, Soldier("Spotter", "Corporal", "AK-74", ak_gun, None, binoculars_obj=field_binos)]
        elif role_up == "MG":
            leader = Soldier("MG Gunner", "Sergeant", "PKM MG", rpd_gun, None)
            soldiers = [leader, Soldier("Ammo Bearer", "Private", "AK-74", ak_gun, f1_grenades)]
        elif role_up == "MORTAR":
            mortar_gun = Gun("82mm Mortar", 82, "Rifle", 50, 10)
            leader = Soldier("Mortar Cmdr", "Sergeant", "82mm Mortar", mortar_gun, None, squad_radio)
            soldiers = [leader, Soldier("Mortar Loader", "Private", "AK-74", ak_gun, None)]
        elif role_up == "SPG9":
            spg_gun = Gun("SPG-9 73mm", 73, "Rifle", 55, 10)
            leader = Soldier("SPG-9 Gunner", "Sergeant", "SPG-9", spg_gun, None)
            soldiers = [leader, Soldier("SPG-9 Loader", "Private", "AK-74", ak_gun, None)]
        else:
            leader = Soldier("Team Leader", "Sergeant", "AK-74", ak_gun, f1_grenades, squad_radio, binoculars_obj=field_binos)
            soldiers = [
                leader,
                Soldier("Gunner", "Corporal", "PKM MG", rpd_gun, f1_grenades),
                Soldier("Rifleman", "Private", "AK-74", ak_gun, f1_grenades),
            ]

        sq = squad_override if squad_override else Squad(leader)
        t_name = label if label else f"{team_side.upper()} {role_up}"
        team = InfantryTeam(t_name, sq, team_side, gx, gy, casualties_group=casualties_group, effects_group=effects_group, team_role=role_up, unit_icon_key=u_icon)
        for s in soldiers:
            team.add_soldier(s)
        team.formation_spread = 24
        sq.fireteams.append(team)

        c = tactical_grid.get_cell(team.gx, team.gy)
        if c:
            c.occupant = team
            team.terrain_armor = getattr(c, "armor", 0)
        units_group.add(team)
        all_teams.append(team)
        return team, sq

    def spawn_squad(team_side, gx, gy):
        ak_gun = Gun("Placeholder", 7.62, "Rifle", 8, 0)
        rpd_gun = Gun("Placeholder MG", 7.62, "MachineGun", 16, 4)
        f1_grenades = Grenade("Placeholder grenade", 2, 4, 0)
        squad_radio = Radio("Placeholder radio", 100, 15, 5)
        field_binos = Binoculars("B-8x30 Binoculars")

        leader = Soldier("Placeholder", "Placeholder rank", "Placeholder", ak_gun, f1_grenades, squad_radio, binoculars_obj=field_binos)
        squad = Squad(leader)
        team_a = InfantryTeam(f"{team_side.upper()} Team A", squad, team_side, gx, gy, casualties_group=casualties_group, effects_group=effects_group)
        team_a.add_soldier(leader)
        team_a.add_soldier(Soldier("Placeholder Placeholder", "Placeholder rank", "Placeholder MG", rpd_gun, f1_grenades))
        team_a.add_soldier(Soldier("PlaceholderPlaceholder", "Placeholder rank", "Placeholder", ak_gun, f1_grenades))

        team_b = InfantryTeam(f"{team_side.upper()} Team B", squad, team_side, min(GRID_COLS - 1, gx + 1), gy, casualties_group=casualties_group, effects_group=effects_group)
        team_b.add_soldier(Soldier("Placeholder", "Placeholder rank", "Placeholder", ak_gun, f1_grenades))
        team_b.add_soldier(Soldier("Placeholder", "Placeholder rank", "Placeholder", ak_gun, f1_grenades))

        squad.fireteams.extend([team_a, team_b])

        team_a.formation_spread = 24
        team_b.formation_spread = 24

        for t in [team_a, team_b]:
            c = tactical_grid.get_cell(t.gx, t.gy)
            if c:
                c.occupant = t
                t.terrain_armor = getattr(c, "armor", 0)
            units_group.add(t)
            all_teams.append(t)

        if turn_phase == "ORDER":
            run_order_phase_tacai()

        return squad

    def spawn_vehicle(veh_cls, team_side, gx, gy):
        gx = max(0, min(GRID_COLS - 1, gx))
        gy = max(0, min(GRID_ROWS - 1, gy))
        w_pos = tactical_grid.grid_to_world_center(gx, gy)
        veh = veh_cls(w_pos.x, w_pos.y, team=team_side, effects_group=effects_group)
        veh.gx = gx
        veh.gy = gy
        if team_side == "red":
            veh.angle = 180
            veh.turret_angle = 180
            veh.image = pygame.transform.rotate(veh.original_image, -veh.angle)
            veh.rect = veh.image.get_rect(center=(int(veh.pos.x), int(veh.pos.y)))
        c = tactical_grid.get_cell(gx, gy)
        if c:
            c.occupant = veh
            veh.terrain_armor = getattr(c, "armor", 0)
        units_group.add(veh)
        all_teams.append(veh)
        if turn_phase == "ORDER":
            run_order_phase_tacai()
        return veh

    def deploy_selected_forces():
        nonlocal game_state, selected_squad, camera_x, camera_y, turn_number, turn_phase, action_ticks_remaining
        nonlocal arty_modal_open, arty_targeting_mode, arty_selected_battery_idx, airstrike_targeting_mode
        all_teams.clear()
        units_group.empty()
        projectiles_group.empty()
        casualties_group.empty()
        effects_group.empty()
        fortifications_group.empty()
        artillery_mangr.clear()
        available_aircraft.clear()
        pending_airstrikes.clear()
        tactical_grid.__init__(GRID_COLS, GRID_ROWS)
        rebuild_minimap_terrain()

        selected_squad = None
        camera_x, camera_y = 0.0, 0.0
        arty_modal_open = False
        arty_targeting_mode = False
        airstrike_targeting_mode = False
        arty_selected_battery_idx = 0

        turn_number = 1
        turn_phase = "ORDER"
        action_ticks_remaining = 0

        # On a 20x20 map, Blue at (2, 2) and Red at (17, 17) are 30 grids apart (|17-2| + |17-2| = 30)
        red_base_x = max(2, GRID_COLS - 3)
        red_base_y = max(2, GRID_ROWS - 3)

        if not force_selector.purchased_units:
            spawn_squad("blue", 2, 2)
            spawn_vehicle(T55, "blue", 2, 3)
            spawn_vehicle(BRDM2, "blue", 3, 4)
            artillery_mangr.add_battery(ArtilleryBattery("D-30 122mm Battery (Default)", 122, 40, 85, False, "blue"))

            spawn_squad("red", red_base_x, red_base_y)
            spawn_vehicle(T55, "red", red_base_x, red_base_y + 1)
            spawn_vehicle(BRDM2, "red", red_base_x + 1, red_base_y + 1)

            run_order_phase_tacai()
            game_state = "GAME"
            return

        spawn_x = 1
        spawn_y = 1

        def next_spawn_slot():
            nonlocal spawn_x, spawn_y
            cur = (min(4, spawn_x), min(4, spawn_y))
            spawn_y += 1
            if spawn_y >= 5:
                spawn_y = 1
                spawn_x += 1
            return cur

        fort_x = 4
        fort_y = 2

        for item in force_selector.purchased_units:
            u_type = item.get("type")

            if u_type == "formation":
                shared_sq = None
                for t_spec in item.get("deploy_teams", []):
                    gx, gy = next_spawn_slot()
                    _, shared_sq = spawn_team_by_role("blue", gx, gy, role=t_spec.get("role", "RIFLE"), label=t_spec.get("name"), squad_override=shared_sq)
                for v_spec in item.get("deploy_vehicles", []):
                    for _ in range(v_spec.get("count", 1)):
                        gx, gy = next_spawn_slot()
                        spawn_vehicle(v_spec["cls"], "blue", gx, gy)

            elif u_type == "vehicle":
                cls = item.get("cls", Vehicle)
                count = 3 if item.get("is_full", False) else 1
                for _ in range(count):
                    gx, gy = next_spawn_slot()
                    spawn_vehicle(cls, "blue", gx, gy)

            elif u_type == "specialist":
                gx, gy = next_spawn_slot()
                spawn_team_by_role("blue", gx, gy, role=item.get("team_role", "RIFLE"), label=item.get("name"))

            elif u_type == "artillery":
                bat = ArtilleryBattery(
                    item["name"],
                    caliber=item.get("caliber", 122),
                    rounds_allotted=item.get("rounds_allotted", 40),
                    blast_radius=item.get("blast_radius", 80),
                    on_map=item.get("on_map", False),
                    team="blue",
                )
                artillery_mangr.add_battery(bat)
                if item.get("on_map", False):
                    gx, gy = next_spawn_slot()
                    role = "MORTAR" if item.get("caliber", 82) == 82 else "SPG9"
                    spawn_team_by_role("blue", gx, gy, role=role, label=item["name"])

            elif u_type == "aircraft":
                available_aircraft.append({
                    "name": item["name"],
                    "sorties": item.get("sorties", 2),
                    "caliber": item.get("caliber", 250),
                    "blast_radius": item.get("blast_radius", 95),
                })

            elif u_type == "fortification":
                f_kind = item.get("fort_kind", "sandbags")
                for _ in range(item.get("count", 3)):
                    fx = min(6, fort_x)
                    fy = min(6, fort_y)
                    fort = Fortification(fx, fy, fort_kind=f_kind, team="blue", effects_group=effects_group)
                    fort.apply_to_grid(tactical_grid)
                    fortifications_group.add(fort)
                    fort_y += 1
                    if fort_y >= 6:
                        fort_y = 2
                        fort_x += 1

        spawn_squad("red", red_base_x, red_base_y)
        spawn_vehicle(T55, "red", red_base_x, red_base_y + 1)
        spawn_vehicle(BRDM2, "red", red_base_x + 1, red_base_y + 1)

        run_order_phase_tacai()
        game_state = "GAME"

    def start_action_phase():
        nonlocal turn_phase, action_ticks_remaining, arty_modal_open, arty_targeting_mode, airstrike_targeting_mode
        if game_state == "GAME" and turn_phase == "ORDER":
            arty_modal_open = False
            arty_targeting_mode = False
            airstrike_targeting_mode = False
            artillery_mangr.prepare_action_turn(turn_number, ACTION_PHASE_TICKS)
            turn_phase = "ACTION"
            action_ticks_remaining = ACTION_PHASE_TICKS

    def select_team_and_squad(team):
        nonlocal selected_squad
        for t in all_teams:
            t.selected = False
        if team and not (hasattr(team, "is_uncontrollable") and team.is_uncontrollable()):
            selected_squad = team.squad
            for t in selected_squad.fireteams:
                if not (hasattr(t, "is_uncontrollable") and t.is_uncontrollable()):
                    t.selected = True
        else:
            selected_squad = None

    def set_current_order(order_name):
        if turn_phase != "ORDER":
            return
        if selected_squad:
            for ft in selected_squad.fireteams:
                if hasattr(ft, "is_uncontrollable") and ft.is_uncontrollable():
                    continue
                if hasattr(ft, "is_pinned") and ft.is_pinned() and order_name != "Halt":
                    continue
                ft.set_order(order_name)

    def open_artillery_modal():
        nonlocal arty_modal_open, arty_targeting_mode, airstrike_targeting_mode
        if game_state == "GAME" and turn_phase == "ORDER":
            airstrike_targeting_mode = False
            arty_targeting_mode = False
            arty_modal_open = not arty_modal_open

    def start_airstrike_targeting():
        nonlocal airstrike_targeting_mode, arty_modal_open, arty_targeting_mode
        if game_state == "GAME" and turn_phase == "ORDER":
            if any(a["sorties"] > 0 for a in available_aircraft):
                arty_modal_open = False
                arty_targeting_mode = False
                airstrike_targeting_mode = not airstrike_targeting_mode

    def open_mission_select():
        nonlocal game_state
        game_state = "MISSION_SELECT"

    def open_force_selector():
        nonlocal game_state
        game_state = "FORCE_SELECTOR"

    def open_help():
        nonlocal game_state
        game_state = "HELP"

    def back_to_menu():
        nonlocal game_state
        game_state = "START"

    start_btn = Button((WIDTH // 2 - 130, HEIGHT // 2 - 70, 260, 48), "Level Select", "ENTER", open_mission_select)
    forces_btn = Button((WIDTH // 2 - 130, HEIGHT // 2 - 10, 260, 48), "Force Selector", "F2", open_force_selector)
    help_btn  = Button((WIDTH // 2 - 130, HEIGHT // 2 + 50, 260, 48), "Tutorial for Dummies", "F1", open_help)
    back_btn  = Button((WIDTH // 2 - 100, HEIGHT - 90, 200, 45), "Go Bacc", "ESC", back_to_menu)

    clip_launch_btn = Button((WIDTH // 2 + 40, HEIGHT - 130, 240, 46), "Edit Units", "", open_force_selector)
    clip_quick_btn  = Button((WIDTH // 2 - 280, HEIGHT - 130, 240, 46), "Use what I used", "", deploy_selected_forces)
    clip_back_btn   = Button((WIDTH // 2 - 80, HEIGHT - 75, 160, 36), "<< To Menu", "ESC", back_to_menu)

    end_orders_btn = Button((WIDTH // 2 + 120, 8, 195, 36), "START ACTION", "SPACE", start_action_phase)
    movement_order_buttons = [
        Button((WIDTH - 365, 672, 110, 36), "MOVE", "N", lambda: set_current_order("Normal")),
        Button((WIDTH - 245, 672, 110, 36), "QUICK", "Q", lambda: set_current_order("Quick")),
        Button((WIDTH - 125, 672, 110, 36), "FAST", "F", lambda: set_current_order("Fast")),
        Button((WIDTH - 365, 715, 110, 36), "SNEAK", "S", lambda: set_current_order("Sneak")),
        Button((WIDTH - 245, 715, 110, 36), "ASSAULT", "A", lambda: set_current_order("Assault")),
        Button((WIDTH - 125, 715, 110, 36), "HALT", "H", lambda: set_current_order("Halt")),
    ]
    combat_order_buttons = [ # None of these work lmao
        Button((WIDTH - 365, 672, 110, 36), "FIRE", "Z", lambda: set_current_order("Fire")),
        Button((WIDTH - 245, 672, 110, 36), "AREA FIRE", "X", lambda: set_current_order("AreaFire")),
        Button((WIDTH - 125, 672, 110, 36), "SMOKE", "G", lambda: set_current_order("Smoke")),
        Button((WIDTH - 365, 715, 110, 36), "CEASE FIRE", "C", lambda: set_current_order("Halt")),
        Button((WIDTH - 245, 715, 110, 36), "FLARE", "H", lambda: set_current_order("Flare")),
        Button((WIDTH - 125, 715, 110, 36), "HIDE", "K", lambda: set_current_order("Sneak")),
    ]

    special_order_buttons = [ # half of these don;t work
        Button((WIDTH - 365, 672, 110, 36), "MOUNT", "M", lambda: set_current_order("Mount")),
        Button((WIDTH - 245, 672, 110, 36), "DISMOUNT", "U", lambda: set_current_order("Dismount")),
        Button((WIDTH - 125, 672, 110, 36), "DIG IN", "B", lambda: set_current_order("Trench")),
        Button((WIDTH - 365, 715, 110, 36), "CALL ARTY", "T", open_artillery_modal),
        Button((WIDTH - 245, 715, 110, 36), "AIR STRIKE", "Y", start_airstrike_targeting),
        Button((WIDTH - 125, 715, 110, 36), "MEDIC AID", "P", lambda: None),
    ]
# 
    spawn_blue_btn = Button((375, 646, 175, 24), "+ BLUE FIRETEAM", "B", lambda: spawn_squad("blue", random.randint(1, 3), random.randint(1, 3)))
    spawn_red_btn  = Button((560, 646, 175, 24), "+ RED OPFOR", "R", lambda: spawn_squad("red", random.randint(max(2, GRID_COLS - 4), GRID_COLS - 2), random.randint(max(2, GRID_ROWS - 4), GRID_ROWS - 2)))

    font_title = pygame.font.SysFont("Impact", 42)
    font_header = pygame.font.SysFont("Verdana", 18, bold=True)
    font_big = pygame.font.SysFont("Verdana", 14, bold=True)
    font_normal = pygame.font.SysFont("Verdana", 13, bold=False)
    font_subscript = pygame.font.SysFont("Verdana", 11)
    font_mono = pygame.font.SysFont("Courier New", 14, bold=True)
    font_debug = pygame.font.SysFont("Consolas", 32, bold=True)
    font_wingdings = pygame.font.SysFont("Wingdings", 18, bold=True) # pretend this doesn't exist
    font_bullshit = pygame.font.SysFont("Wingdings", 12, bold=True) # same
 
    CAT_VISIBLE_COUNT = 10
    ROSTER_VISIBLE_COUNT = 14
    WAIT_DELAY_OPTIONS = [0, 5, 10, 15, 20]

    running = True
    while running:
        mpos = pygame.mouse.get_pos()
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

            if event.type == pygame.MOUSEBUTTONUP and event.button == 1:
                minimap_dragging = False

            if event.type == pygame.MOUSEMOTION and game_state == "GAME" and minimap_dragging:
                move_camera_to_minimap_pos(mpos)

            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_BACKSLASH:
                    debug_mode = not debug_mode

                if game_state == "GAME" and event.key == pygame.K_SPACE and turn_phase == "ORDER":
                    start_action_phase()

                if game_state == "GAME" and turn_phase == "ORDER":
                    if event.key == pygame.K_t:
                        open_artillery_modal()
                    elif event.key == pygame.K_y:
                        start_airstrike_targeting()
                    elif event.key == pygame.K_ESCAPE:
                        arty_modal_open = False
                        arty_targeting_mode = False
                        airstrike_targeting_mode = False

                if game_state == "GAME" and selected_squad and turn_phase == "ORDER":
                    if event.key == pygame.K_n: set_current_order("Normal")
                    elif event.key == pygame.K_q: set_current_order("Quick")
                    elif event.key == pygame.K_f: set_current_order("Fast")
                    elif event.key == pygame.K_s: set_current_order("Sneak")
                    elif event.key == pygame.K_a: set_current_order("Assault")
                    elif event.key == pygame.K_h: set_current_order("Halt")
                    elif event.key == pygame.K_m: set_current_order("Mount")
                    elif event.key == pygame.K_u: set_current_order("Dismount")

            if event.type == pygame.MOUSEWHEEL and game_state == "FORCE_SELECTOR":
                if pygame.Rect(375, 120, 540, 605).collidepoint(mpos):
                    force_selector.scroll_catalog(-event.y, CAT_VISIBLE_COUNT)
                elif pygame.Rect(925, 120, 340, 605).collidepoint(mpos):
                    force_selector.scroll_roster(-event.y, ROSTER_VISIBLE_COUNT)

            if event.type == pygame.MOUSEBUTTONDOWN:
                if game_state == "START":
                    start_btn.handle_click(mpos)
                    forces_btn.handle_click(mpos)
                    help_btn.handle_click(mpos)

                elif game_state == "MISSION_SELECT":
                    clip_launch_btn.handle_click(mpos)
                    clip_quick_btn.handle_click(mpos)
                    clip_back_btn.handle_click(mpos)

                elif game_state == "HELP":
                    back_btn.handle_click(mpos)

                elif game_state == "FORCE_SELECTOR":
                    if event.button == 4:
                        if pygame.Rect(375, 120, 540, 605).collidepoint(mpos):
                            force_selector.scroll_catalog(-1, CAT_VISIBLE_COUNT)
                        elif pygame.Rect(925, 120, 340, 605).collidepoint(mpos):
                            force_selector.scroll_roster(-1, ROSTER_VISIBLE_COUNT)
                    elif event.button == 5:
                        if pygame.Rect(375, 120, 540, 605).collidepoint(mpos):
                            force_selector.scroll_catalog(1, CAT_VISIBLE_COUNT)
                        elif pygame.Rect(925, 120, 340, 605).collidepoint(mpos):
                            force_selector.scroll_roster(1, ROSTER_VISIBLE_COUNT)
                    elif event.button == 1:
                        for i, nat in enumerate(force_selector.nations):
                            bx = 25 + (i % 2) * 165
                            by = 110 + (i // 2) * 40
                            if pygame.Rect(bx, by, 155, 32).collidepoint(mpos):
                                force_selector.selected_nation = nat

                        for j, cat in enumerate(force_selector.categories):
                            cbx = 385 + j * 145
                            if pygame.Rect(cbx, 72, 138, 32).collidepoint(mpos):
                                force_selector.set_category(cat)

                        if pygame.Rect(875, 126, 30, 22).collidepoint(mpos):
                            force_selector.scroll_catalog(-1, CAT_VISIBLE_COUNT)
                        elif pygame.Rect(875, 694, 30, 22).collidepoint(mpos):
                            force_selector.scroll_catalog(1, CAT_VISIBLE_COUNT)

                        if pygame.Rect(1225, 126, 30, 22).collidepoint(mpos):
                            force_selector.scroll_roster(-1, ROSTER_VISIBLE_COUNT)
                        elif pygame.Rect(1225, 694, 30, 22).collidepoint(mpos):
                            force_selector.scroll_roster(1, ROSTER_VISIBLE_COUNT)

                        cat_items = force_selector.catalog.get(force_selector.selected_category, [])
                        visible_cat = cat_items[force_selector.catalog_scroll:force_selector.catalog_scroll + CAT_VISIBLE_COUNT]
                        for k, itm in enumerate(visible_cat):
                            ir = pygame.Rect(385, 160 + k * 52, 500, 44)
                            if ir.collidepoint(mpos):
                                force_selector.add_item(itm)

                        visible_roster = force_selector.purchased_units[force_selector.roster_scroll:force_selector.roster_scroll + ROSTER_VISIBLE_COUNT]
                        for k in range(len(visible_roster)):
                            real_idx = force_selector.roster_scroll + k
                            del_r = pygame.Rect(1220, 162 + k * 36, 30, 26)
                            if del_r.collidepoint(mpos):
                                force_selector.remove_item(real_idx)
                                break

                        if pygame.Rect(WIDTH - 240, HEIGHT - 55, 220, 42).collidepoint(mpos):
                            deploy_selected_forces()

                        if pygame.Rect(20, HEIGHT - 55, 140, 42).collidepoint(mpos):
                            game_state = "MISSION_SELECT"

                elif game_state == "GAME":
                    if event.button == 1:
                        clicked_ui = False

                        if arty_modal_open and turn_phase == "ORDER":
                            modal_rect = pygame.Rect(WIDTH // 2 - 270, 90, 540, 440)
                            if modal_rect.collidepoint(mpos):
                                clicked_ui = True
                                for b_idx, bat in enumerate(artillery_mangr.batteries[:4]):
                                    b_rect = pygame.Rect(modal_rect.x + 20, modal_rect.y + 52 + b_idx * 34, 500, 28)
                                    if b_rect.collidepoint(mpos):
                                        arty_selected_battery_idx = b_idx

                                if pygame.Rect(modal_rect.x + 290, modal_rect.y + 206, 32, 26).collidepoint(mpos):
                                    arty_intensity = max(1, arty_intensity - 1)
                                elif pygame.Rect(modal_rect.x + 390, modal_rect.y + 206, 32, 26).collidepoint(mpos):
                                    arty_intensity = min(12, arty_intensity + 1)

                                elif pygame.Rect(modal_rect.x + 290, modal_rect.y + 242, 32, 26).collidepoint(mpos):
                                    arty_duration = max(1, arty_duration - 1)
                                elif pygame.Rect(modal_rect.x + 390, modal_rect.y + 242, 32, 26).collidepoint(mpos):
                                    arty_duration = min(5, arty_duration + 1)

                                elif pygame.Rect(modal_rect.x + 290, modal_rect.y + 278, 32, 26).collidepoint(mpos):
                                    arty_wait_turns = max(0, arty_wait_turns - 5)
                                elif pygame.Rect(modal_rect.x + 390, modal_rect.y + 278, 32, 26).collidepoint(mpos):
                                    arty_wait_turns = min(20, arty_wait_turns + 5)

                                elif pygame.Rect(modal_rect.x + 40, modal_rect.y + 382, 250, 38).collidepoint(mpos):
                                    if artillery_mangr.batteries and artillery_mangr.batteries[arty_selected_battery_idx].rounds_remaining > 0:
                                        arty_modal_open = False
                                        arty_targeting_mode = True
                                elif pygame.Rect(modal_rect.x + 330, modal_rect.y + 382, 160, 38).collidepoint(mpos):
                                    arty_modal_open = False
                            else:
                                arty_modal_open = False
                                clicked_ui = True

                        # Clicking on minimap moves camera
                        if not clicked_ui and minimap_rect.collidepoint(mpos):
                            minimap_dragging = True
                            move_camera_to_minimap_pos(mpos)
                            clicked_ui = True

                        if not clicked_ui and turn_phase == "ORDER" and end_orders_btn.handle_click(mpos):
                            clicked_ui = True

                        if not clicked_ui and pygame.Rect(910, 648, 110, 20).collidepoint(mpos):
                            current_ui_tab = "MOVEMENT"
                            clicked_ui = True
                        elif not clicked_ui and pygame.Rect(1025, 648, 110, 20).collidepoint(mpos):
                            current_ui_tab = "COMBAT"
                            clicked_ui = True
                        elif not clicked_ui and pygame.Rect(1140, 648, 110, 20).collidepoint(mpos):
                            current_ui_tab = "SPECIAL"
                            clicked_ui = True

                        if not clicked_ui:
                            active_order_btns = movement_order_buttons if current_ui_tab == "MOVEMENT" else (combat_order_buttons if current_ui_tab == "COMBAT" else special_order_buttons)
                            for btn in active_order_btns + [spawn_blue_btn, spawn_red_btn]:
                                if btn.handle_click(mpos):
                                    clicked_ui = True
                                    break

                        if not clicked_ui and mpos[1] < 640:
                            world_mpos = pygame.Vector2(mpos[0] + camera_x, mpos[1] + camera_y)

                            if arty_targeting_mode and turn_phase == "ORDER":
                                if artillery_mangr.batteries:
                                    bat = artillery_mangr.batteries[arty_selected_battery_idx]
                                    artillery_mangr.call_fire_mission(
                                        bat, world_mpos, turn_number,
                                        intensity=arty_intensity, duration=arty_duration, wait_turns=arty_wait_turns
                                    )
                                arty_targeting_mode = False
                                clicked_ui = True

                            elif airstrike_targeting_mode and turn_phase == "ORDER":
                                for ac in available_aircraft:
                                    if ac["sorties"] > 0:
                                        ac["sorties"] -= 1
                                        pending_airstrikes.append((world_mpos, ac["caliber"], ac["blast_radius"]))
                                        break
                                airstrike_targeting_mode = False
                                clicked_ui = True

                            if not clicked_ui:
                                clicked_unit = None
                                for t in all_teams:
                                    if t.total_health() <= 0:
                                        continue
                                    if t.pos.distance_to(world_mpos) <= t.collision_radius + 15:
                                        clicked_unit = t
                                        break
                                    if hasattr(t, "get_soldier_world_pos"):
                                        for idx, sm in enumerate(t.members):
                                            m_pos = t.get_soldier_world_pos(idx)
                                            if m_pos.distance_to(world_mpos) <= 14:
                                                clicked_unit = t
                                                break
                                    if clicked_unit:
                                        break

                                if clicked_unit:
                                    select_team_and_squad(clicked_unit)
                                elif selected_squad and turn_phase == "ORDER":
                                    gx, gy = tactical_grid.world_to_grid(world_mpos.x, world_mpos.y)
                                    for offset_idx, ft in enumerate(selected_squad.fireteams):
                                        if hasattr(ft, "is_uncontrollable") and ft.is_uncontrollable():
                                            continue
                                        if hasattr(ft, "is_pinned") and ft.is_pinned():
                                            continue
                                        tgt_gx = min(GRID_COLS - 1, max(0, gx + (offset_idx % 2)))
                                        tgt_gy = min(GRID_ROWS - 1, max(0, gy + (offset_idx // 2)))
                                        p = astar_pathfind(tactical_grid, ft.gx, ft.gy, tgt_gx, tgt_gy, ft.move_order, ft)
                                        if p:
                                            ft.path = p

                    elif event.button == 3:
                        if arty_targeting_mode or airstrike_targeting_mode or arty_modal_open:
                            arty_targeting_mode = False
                            airstrike_targeting_mode = False
                            arty_modal_open = False
                        else:
                            select_team_and_squad(None)

        if game_state == "GAME":
            keys = pygame.key.get_pressed()
            if keys[pygame.K_LEFT]:
                camera_x -= camera_speed
            if keys[pygame.K_RIGHT]:
                camera_x += camera_speed
            if keys[pygame.K_UP]:
                camera_y -= camera_speed
            if keys[pygame.K_DOWN]:
                camera_y += camera_speed
            max_cam_x = max(0, tactical_grid.cols * CELL_SIZE - WIDTH)
            max_cam_y = max(0, tactical_grid.rows * CELL_SIZE - 640)
            camera_x = max(0.0, min(camera_x, float(max_cam_x)))
            camera_y = max(0.0, min(camera_y, float(max_cam_y)))

            if turn_phase == "ACTION":
                elapsed_ticks = ACTION_PHASE_TICKS - action_ticks_remaining

                artillery_mangr.update(elapsed_ticks, projectiles_group, effects_group)
                if elapsed_ticks == 90 and pending_airstrikes:
                    for tgt_pos, ac_cal, ac_blast in pending_airstrikes:
                        projectiles_group.add(BigShell(tgt_pos.x - 240, tgt_pos.y - 240, tgt_pos, owner_is_player=True, caliber=ac_cal, blast_radius=ac_blast, effects_group=effects_group))
                    pending_airstrikes.clear()

                collision_mangr.update(units_group, buildings_group)
                projectiles_group.update(all_teams)
                effects_group.update()
                for fort in list(fortifications_group):
                    fort.update(all_teams)
                for t in all_teams:
                    t.update(tactical_grid, all_teams, projectiles_group)
                damage_mangr.update(projectiles_group, units_group, effects_group)

                if selected_squad and all(hasattr(ft, "is_uncontrollable") and ft.is_uncontrollable() for ft in selected_squad.fireteams):
                    selected_squad = None

                action_ticks_remaining -= 1
                if action_ticks_remaining <= 0:
                    turn_phase = "ORDER"
                    turn_number += 1
                    for t in all_teams:
                        if hasattr(t, "on_turn_end"):
                            t.on_turn_end()
                    artillery_mangr.cleanup_finished_missions()
                    run_order_phase_tacai()
                    update_spotting_action()

        screen.fill(CLR_BG_OBSIDIAN)
# mainmenu
        if game_state == "START":
            banner_rect = pygame.Rect(0, HEIGHT // 4 - 60, WIDTH, 130)
            pygame.draw.rect(screen, (22, 9, 12), banner_rect)
            pygame.draw.line(screen, CLR_PANEL_BORDER, banner_rect.topleft, banner_rect.topright, 2)
            pygame.draw.line(screen, CLR_PANEL_BORDER, banner_rect.bottomleft, banner_rect.bottomright, 2)

            title = font_title.render("[And Then There Were None]", True, (245, 230, 230))
            sub = font_normal.render("PLACEHOLDER", True, CLR_TEXT_GOLD)
            screen.blit(title, title.get_rect(center=(WIDTH // 2, HEIGHT // 4 - 15)))
            screen.blit(sub, sub.get_rect(center=(WIDTH // 2, HEIGHT // 4 + 32)))

            start_btn.draw(screen, font_big, font_subscript)
            forces_btn.draw(screen, font_big, font_subscript)
            help_btn.draw(screen, font_big, font_subscript)

            footer_txt = font_subscript.render(r"Press [ \ ] anywhere to toggle coordinate testing mode", True, CLR_TEXT_MUTED)
            screen.blit(footer_txt, footer_txt.get_rect(center=(WIDTH // 2, HEIGHT - 30)))

        elif game_state == "MISSION_SELECT":
            board_w, board_h = 760, 680
            board_rect = pygame.Rect((WIDTH - board_w) // 2, 40, board_w, board_h)
            pygame.draw.rect(screen, (35, 20, 22), board_rect, border_radius=12)
            pygame.draw.rect(screen, (60, 22, 28), board_rect, 3, border_radius=12)

            paper_rect = pygame.Rect(board_rect.x + 30, board_rect.y + 45, board_w - 60, board_h - 90)
            pygame.draw.rect(screen, (222, 212, 195), paper_rect)
            pygame.draw.rect(screen, (170, 155, 140), paper_rect, 1)

            clip_w, clip_h = 170, 48
            clip_rect = pygame.Rect(board_rect.centerx - clip_w // 2, board_rect.y + 12, clip_w, clip_h)
            pygame.draw.rect(screen, (50, 52, 58), clip_rect, border_radius=6)
            pygame.draw.rect(screen, (160, 165, 175), clip_rect, 2, border_radius=6)
            pygame.draw.circle(screen, (200, 205, 215), (clip_rect.left + 18, clip_rect.centery), 4)
            pygame.draw.circle(screen, (200, 205, 215), (clip_rect.right - 18, clip_rect.centery), 4)

            stamp_rect = pygame.Rect(paper_rect.right - 185, paper_rect.top + 25, 160, 42)
            pygame.draw.rect(screen, (180, 40, 50), stamp_rect, 2)
            stamp_txt = font_header.render("SENSITIVE", True, (180, 40, 50))
            screen.blit(stamp_txt, stamp_txt.get_rect(center=stamp_rect.center))

            px = paper_rect.x + 35
            py = paper_rect.y + 35

            screen.blit(font_header.render("Guide", True, (24, 20, 20)), (px, py))
            py += 35
            screen.blit(font_big.render(selected_mission["title"], True, (140, 20, 30)), (px, py))
            py += 26
            screen.blit(font_mono.render(f"THEATER: {selected_mission['theater']}", True, (50, 45, 45)), (px, py))
            py += 20
            screen.blit(font_mono.render(f"RISK EVL: {selected_mission['difficulty']}", True, (160, 40, 40)), (px, py))
            py += 32

            pygame.draw.line(screen, (180, 165, 150), (px, py), (paper_rect.right - 35, py), 2)
            py += 18

            screen.blit(font_big.render("Objectives:", True, (24, 20, 20)), (px, py))
            py += 24
            obj_lines = [
                "1. ELorem ipsum dolor sit amet, consectetur adipiscing elit. Sed do eiusmod tempor incididunt ut labore et dolore magna aliqua.",
                "2. Ut enim ad minim veniam, quis nostrud exercitation ullamco laboris nisi ut aliquip ex ea commodo consequat.",
                "3. iltam zumra rasubti ilatim litta''id belet issi rabit igigi istar zumra rasubti ilatim litta''id belet ili nisi rabit igigi"
            ]
            for l in obj_lines:
                screen.blit(font_normal.render(l, True, (40, 35, 35)), (px + 10, py))
                py += 22

            py += 15
            screen.blit(font_big.render("Intelligence Report:", True, (24, 20, 20)), (px, py))
            py += 24
            intel_lines = [
                "- redlohecalp",
                "- placeholder",
                "- Lorem Ipsum"
            ]
            for l in intel_lines:
                screen.blit(font_normal.render(l, True, (60, 50, 50)), (px + 10, py))
                py += 22

            clip_quick_btn.draw(screen, font_big, font_subscript)
            clip_launch_btn.draw(screen, font_big, font_subscript)
            clip_back_btn.draw(screen, font_normal, font_subscript)

        elif game_state == "FORCE_SELECTOR":
            hdr_rect = pygame.Rect(0, 0, WIDTH, 50)
            pygame.draw.rect(screen, CLR_PANEL_CRIMSON, hdr_rect)
            pygame.draw.line(screen, CLR_PANEL_BORDER, (0, 50), (WIDTH, 50), 2)

            team_a_rect = pygame.Rect(20, 10, 100, 32)
            pygame.draw.rect(screen, CLR_CRIMSON_MUTED if force_selector.active_team == "Team A" else (22, 10, 14), team_a_rect)
            screen.blit(font_big.render("Team A", True, (255, 255, 230)), (35, 16))

            team_b_rect = pygame.Rect(130, 10, 100, 32)
            pygame.draw.rect(screen, CLR_CRIMSON_MUTED if force_selector.active_team == "Team B" else (22, 10, 14), team_b_rect)
            screen.blit(font_big.render("Team B", True, (200, 200, 200)), (145, 16))

            b_str = f"BUDGET: {force_selector.budget_req} RP / {force_selector.budget_rar} RarP    |    SPENT: {force_selector.spent_req} RP / {force_selector.spent_rar} RarP    |    REMAIN: {force_selector.remain_req} RP / {force_selector.remain_rar} RarP"
            screen.blit(font_normal.render(b_str, True, CLR_TEXT_GOLD), (280, 16))

            nat_panel = pygame.Rect(15, 65, 350, 660)
            pygame.draw.rect(screen, (22, 12, 16), nat_panel)
            pygame.draw.rect(screen, CLR_PANEL_BORDER, nat_panel, 1)
            screen.blit(font_big.render("Nation", True, (230, 200, 205)), (25, 78))

            for i, nat in enumerate(force_selector.nations):
                bx = 25 + (i % 2) * 165
                by = 110 + (i // 2) * 40
                n_rect = pygame.Rect(bx, by, 155, 32)
                is_sel = (force_selector.selected_nation == nat)
                pygame.draw.rect(screen, CLR_CRIMSON_MUTED if is_sel else (32, 14, 18), n_rect)
                pygame.draw.rect(screen, CLR_CRIMSON_BRIGHT if is_sel else CLR_PANEL_BORDER, n_rect, 1)
                screen.blit(font_subscript.render(nat, True, (255, 255, 255) if is_sel else CLR_TEXT_MUTED), (bx + 8, by + 8))

            cat_panel = pygame.Rect(375, 65, 890, 45)
            pygame.draw.rect(screen, (22, 12, 16), cat_panel)
            pygame.draw.rect(screen, CLR_PANEL_BORDER, cat_panel, 1)
            for j, cat in enumerate(force_selector.categories):
                cbx = 385 + j * 145
                c_rect = pygame.Rect(cbx, 72, 138, 32)
                is_c_sel = (force_selector.selected_category == cat)
                pygame.draw.rect(screen, CLR_CRIMSON_MUTED if is_c_sel else (32, 14, 18), c_rect)
                pygame.draw.rect(screen, CLR_CRIMSON_BRIGHT if is_c_sel else CLR_PANEL_BORDER, c_rect, 1)
                screen.blit(font_subscript.render(cat, True, (255, 255, 255) if is_c_sel else CLR_TEXT_MUTED), (cbx + 8, 81))

            items_panel = pygame.Rect(375, 120, 540, 605)
            pygame.draw.rect(screen, (18, 10, 14), items_panel)
            pygame.draw.rect(screen, CLR_PANEL_BORDER, items_panel, 1)
            screen.blit(font_big.render(f"CATALOG: {force_selector.selected_category.upper()} (Scroll)", True, (240, 210, 215)), (385, 130))

            cat_items = force_selector.catalog.get(force_selector.selected_category, [])
            pygame.draw.rect(screen, (40, 18, 24), (875, 126, 30, 22))
            pygame.draw.rect(screen, CLR_PANEL_BORDER, (875, 126, 30, 22), 1)
            screen.blit(font_subscript.render("^", True, CLR_TEXT_GOLD), (886, 130))
            pygame.draw.rect(screen, (40, 18, 24), (875, 694, 30, 22))
            pygame.draw.rect(screen, CLR_PANEL_BORDER, (875, 694, 30, 22), 1)
            screen.blit(font_subscript.render("v", True, CLR_TEXT_GOLD), (886, 697))

            if len(cat_items) > CAT_VISIBLE_COUNT:
                track_h = 520
                thumb_h = max(24, int(track_h * (CAT_VISIBLE_COUNT / len(cat_items))))
                max_s = max(1, len(cat_items) - CAT_VISIBLE_COUNT)
                thumb_y = 160 + int((track_h - thumb_h) * (force_selector.catalog_scroll / max_s))
                pygame.draw.rect(screen, (28, 14, 18), (894, 160, 8, track_h))
                pygame.draw.rect(screen, CLR_CRIMSON_BRIGHT, (894, thumb_y, 8, thumb_h))

            visible_cat = cat_items[force_selector.catalog_scroll:force_selector.catalog_scroll + CAT_VISIBLE_COUNT]
            for k, itm in enumerate(visible_cat):
                ir = pygame.Rect(385, 160 + k * 52, 500, 44)
                pygame.draw.rect(screen, (28, 13, 18), ir)
                pygame.draw.rect(screen, CLR_PANEL_BORDER, ir, 1)
                screen.blit(font_big.render(itm["name"], True, CLR_TEXT_LIGHT), (395, 165 + k * 52))
                extra_info = ""
                if itm.get("type") == "artillery":
                    extra_info = f"  |  {itm.get('rounds_allotted', 0)} rds"
                elif itm.get("type") == "aircraft":
                    extra_info = f"  |  {itm.get('sorties', 1)} sorties"
                pts_txt = f"Req: {itm['req']} RP  |  Rar: {itm['rar']} RarP{extra_info}"
                screen.blit(font_subscript.render(pts_txt, True, CLR_TEXT_GOLD), (395, 184 + k * 52))

                add_lbl = font_subscript.render("[+ Add]", True, CLR_ACCENT_RED)
                screen.blit(add_lbl, (825, 175 + k * 52))

            roster_panel = pygame.Rect(925, 120, 340, 605)
            pygame.draw.rect(screen, (18, 10, 14), roster_panel)
            pygame.draw.rect(screen, CLR_PANEL_BORDER, roster_panel, 1)
            screen.blit(font_big.render("Active Units", True, (240, 210, 215)), (935, 130))

            pygame.draw.rect(screen, (40, 18, 24), (1225, 126, 30, 22))
            pygame.draw.rect(screen, CLR_PANEL_BORDER, (1225, 126, 30, 22), 1)
            screen.blit(font_subscript.render("^", True, CLR_TEXT_GOLD), (1236, 130))
            pygame.draw.rect(screen, (40, 18, 24), (1225, 694, 30, 22))
            pygame.draw.rect(screen, CLR_PANEL_BORDER, (1225, 694, 30, 22), 1)
            screen.blit(font_subscript.render("v", True, CLR_TEXT_GOLD), (1236, 697))

            if not force_selector.purchased_units:
                screen.blit(font_normal.render("No reinforcements acquired.", True, CLR_TEXT_MUTED), (940, 170))
            else:
                visible_roster = force_selector.purchased_units[force_selector.roster_scroll:force_selector.roster_scroll + ROSTER_VISIBLE_COUNT]
                for idx, p_item in enumerate(visible_roster):
                    pr_box = pygame.Rect(935, 160 + idx * 36, 315, 30)
                    pygame.draw.rect(screen, (30, 14, 19), pr_box)
                    screen.blit(font_subscript.render(f"{p_item['name'][:26]}", True, CLR_TEXT_LIGHT), (942, 168 + idx * 36))
                    screen.blit(font_subscript.render(f"{p_item['req']} RP", True, CLR_TEXT_GOLD), (1150, 168 + idx * 36))
                    del_lbl = font_subscript.render("[X]", True, CLR_CRIMSON_BRIGHT)
                    screen.blit(del_lbl, (1225, 168 + idx * 36))

            b_btn = pygame.Rect(20, HEIGHT - 55, 140, 42)
            pygame.draw.rect(screen, (35, 15, 20), b_btn)
            screen.blit(font_big.render("<< Back to Briefing", True, CLR_TEXT_LIGHT), (35, HEIGHT - 42))

            deploy_btn = pygame.Rect(WIDTH - 240, HEIGHT - 55, 220, 42)
            pygame.draw.rect(screen, (90, 18, 28), deploy_btn)
            pygame.draw.rect(screen, CLR_CRIMSON_BRIGHT, deploy_btn, 2)
            screen.blit(font_big.render("Start Level >>", True, (255, 240, 240)), (WIDTH - 225, HEIGHT - 42))

        elif game_state == "HELP":
            panel = pygame.Rect(180, 50, WIDTH - 360, HEIGHT - 120)
            pygame.draw.rect(screen, CLR_PANEL_CRIMSON, panel)
            pygame.draw.rect(screen, CLR_PANEL_BORDER, panel, 2)

            help_lines = [
                ("I hope you're not illiterate", True),
                ("1. Selecting Units: Left-click any soldier or vehicle, squad selects at once.", False),
                ("2. Units under attack can behave erratically.", False),
                ("3. Right click to deselect", False),
                ("4. Move types: [N] Normal, [Q] Quick, [F] Fast, [S] Sneak, [A] Assault, [H] Halt.", False),
                ("5. Turns: Give orders in ORDER phase, press [SPACE] or START ACTION for 10s ACTION phase.", False),
                ("6. Artillery: Open SPECIAL tab -> CALL ARTY [T], configure rounds/duration/wait, click target.", False),
                (r"7. Press \ to debug", False),
                ("8. Camera Pan: Use Arrow Keys or click somewhere on the minimap.", False),
            ]
            y_offset = 80
            for line, is_header in help_lines:
                fnt = font_big if is_header else font_normal
                clr = CLR_TEXT_GOLD if is_header else CLR_TEXT_LIGHT
                txt_surf = fnt.render(line, True, clr)
                screen.blit(txt_surf, (215, y_offset))
                y_offset += 34

            back_btn.draw(screen, font_big, font_subscript)

        elif game_state == "GAME": # gameloop
            cam_offset = (int(camera_x), int(camera_y))
            tactical_grid.draw(screen, cam_offset)

            for fort in fortifications_group:
                screen.blit(fort.image, fort.rect.move(-cam_offset[0], -cam_offset[1]))

            for c_marker in casualties_group:
                c_marker.draw(screen, cam_offset)

            for t in all_teams:
                t.draw(screen, cam_offset, debug_mode=debug_mode)
                if t.total_health() > 0:
                    status_lbl, status_clr = t.get_status_indicator() if hasattr(t, "get_status_indicator") else ("OKAY", (130, 230, 140))
                    tag = font_subscript.render(status_lbl, True, status_clr)
                    tx = int(t.pos.x - cam_offset[0] - tag.get_width() // 2)
                    ty = int(t.pos.y - cam_offset[1] - 36)
                    badge_rect = pygame.Rect(tx - 4, ty - 1, tag.get_width() + 8, tag.get_height() + 2)
                    pygame.draw.rect(screen, (14, 10, 12), badge_rect, border_radius=3)
                    pygame.draw.rect(screen, status_clr, badge_rect, 1, border_radius=3)
                    screen.blit(tag, (tx, ty))

            for m in artillery_mangr.missions:
                if not m.completed:
                    mx = int(m.target_pos.x - cam_offset[0])
                    my = int(m.target_pos.y - cam_offset[1])
                    pygame.draw.circle(screen, (255, 165, 65), (mx, my), 14, 2)
                    pygame.draw.line(screen, (255, 165, 65), (mx - 18, my), (mx + 18, my), 1)
                    pygame.draw.line(screen, (255, 165, 65), (mx, my - 18), (mx, my + 18), 1)
                    lbl = font_subscript.render(m.status_label(turn_number), True, (255, 200, 110))
                    screen.blit(lbl, (mx + 14, my - 10))

            for p in projectiles_group:
                screen.blit(p.image, p.rect.move(-cam_offset[0], -cam_offset[1]))
            for b in buildings_group:
                screen.blit(b.image, b.rect.move(-cam_offset[0], -cam_offset[1]))

            for fx in effects_group:
                screen.blit(fx.image, fx.rect.move(-cam_offset[0], -cam_offset[1]))

            if arty_targeting_mode or airstrike_targeting_mode:
                prompt_str = "CLICK MAP TO CALL ARTILLERY FIRE MISSION (Right-Click to Cancel)" if arty_targeting_mode else "CLICK MAP TO CALL AIR STRIKE (Right-Click to Cancel)"
                prompt_box = pygame.Rect(WIDTH // 2 - 270, 56, 540, 28)
                pygame.draw.rect(screen, (45, 14, 18), prompt_box, border_radius=4)
                pygame.draw.rect(screen, CLR_ACCENT_RED, prompt_box, 1, border_radius=4)
                p_txt = font_normal.render(prompt_str, True, CLR_TEXT_GOLD)
                screen.blit(p_txt, p_txt.get_rect(center=prompt_box.center))
                pygame.draw.circle(screen, CLR_ACCENT_RED, mpos, 14, 1)

            if artillery_mangr.missions:
                hud_y = 10
                for m in artillery_mangr.missions[:3]:
                    if m.completed:
                        continue
                    tag = f"ARTY {m.battery.name[:14]}: {m.status_label(turn_number)} [{m.battery.rounds_remaining}/{m.battery.rounds_allotted} rds]"
                    pygame.draw.rect(screen, (28, 11, 15), (10, hud_y, 380, 22))
                    pygame.draw.rect(screen, CLR_PANEL_BORDER, (10, hud_y, 380, 22), 1)
                    screen.blit(font_subscript.render(tag, True, CLR_TEXT_GOLD), (16, hud_y + 4))
                    hud_y += 25

            mm_frame = minimap_rect.inflate(6, 6)
            pygame.draw.rect(screen, CLR_PANEL_CRIMSON, mm_frame)
            pygame.draw.rect(screen, CLR_PANEL_BORDER, mm_frame, 2)
            if minimap_terrain_surf is not None:
                screen.blit(minimap_terrain_surf, minimap_rect.topleft)

            world_w = float(tactical_grid.cols * CELL_SIZE)
            world_h = float(tactical_grid.rows * CELL_SIZE)
            mm_scale_x = minimap_rect.width / world_w
            mm_scale_y = minimap_rect.height / world_h

            for t in all_teams:
                if t.total_health() <= 0:
                    continue
                ux = minimap_rect.x + int(t.pos.x * mm_scale_x)
                uy = minimap_rect.y + int(t.pos.y * mm_scale_y)
                ux = max(minimap_rect.left + 2, min(minimap_rect.right - 2, ux))
                uy = max(minimap_rect.top + 2, min(minimap_rect.bottom - 2, uy))
                u_col = CLR_TEXT_BLUE if t.team == "blue" else CLR_ACCENT_RED
                rad = 3 if isinstance(t, Vehicle) else 2
                pygame.draw.circle(screen, u_col, (ux, uy), rad)
                if getattr(t, "selected", False):
                    pygame.draw.circle(screen, CLR_TEXT_GOLD, (ux, uy), rad + 2, 1)

            cam_rx = minimap_rect.x + int(camera_x * mm_scale_x)
            cam_ry = minimap_rect.y + int(camera_y * mm_scale_y)
            cam_rw = max(6, int(WIDTH * mm_scale_x))
            cam_rh = max(6, int(640 * mm_scale_y))
            cam_box = pygame.Rect(cam_rx, cam_ry, cam_rw, cam_rh).clip(minimap_rect)
            pygame.draw.rect(screen, CLR_TEXT_GOLD, cam_box, 2)

            turn_bar = pygame.Rect(WIDTH // 2 - 220, 4, 550, 44)
            pygame.draw.rect(screen, CLR_PANEL_CRIMSON, turn_bar, border_radius=4)
            pygame.draw.rect(screen, CLR_PANEL_BORDER, turn_bar, 2, border_radius=4)
            if turn_phase == "ORDER":
                phase_txt = font_header.render(f"TURN {turn_number}  |  ORDER PHASE", True, CLR_TEXT_GOLD)
                screen.blit(phase_txt, (turn_bar.x + 16, turn_bar.y + 10))
                end_orders_btn.draw(screen, font_normal, font_subscript)
            else:
                secs_left = action_ticks_remaining / 60.0
                phase_txt = font_header.render(f"TURN {turn_number}  |  ACTION PHASE: {secs_left:04.1f}s", True, CLR_ACCENT_RED)
                screen.blit(phase_txt, phase_txt.get_rect(center=turn_bar.center))

            console_rect = pygame.Rect(0, 640, WIDTH, 160)
            pygame.draw.rect(screen, CLR_PANEL_CRIMSON, console_rect)
            pygame.draw.line(screen, CLR_PANEL_BORDER, (0, 640), (WIDTH, 640), 2)

            panel_left = pygame.Rect(8, 646, 350, 146)
            pygame.draw.rect(screen, (20, 10, 14), panel_left)
            pygame.draw.rect(screen, CLR_PANEL_BORDER, panel_left, 1)

            if selected_squad:
                lead = selected_squad.leader
                lead_ft = selected_squad.fireteams[0] if selected_squad.fireteams else None
                squad_side = lead_ft.team if lead_ft else "blue"
                team_clr = (130, 180, 255) if squad_side == "blue" else (255, 90, 90)

                if isinstance(lead_ft, Vehicle):
                    name_lbl = font_big.render(f"Vehicle: {lead_ft.unit_name} [{lead_ft.current_ammo}]", True, team_clr)
                    c2_lbl = font_subscript.render(f"Rangefinder + Scopes | {lead_ft.weapon_name}", True, CLR_TEXT_GOLD)
                    eff_txt = font_normal.render(f"Hull Integrity: {lead_ft.hp} / {lead_ft.max_hp} HP", True, CLR_TEXT_LIGHT)

                    v_icon = icons.get_unit_icon(getattr(lead_ft, "icon_key", "placeholder"))
                    icon_box = pygame.Rect(274, 682, 76, 46)
                    pygame.draw.rect(screen, (30, 18, 22), icon_box)
                    pygame.draw.rect(screen, CLR_PANEL_BORDER, icon_box, 1)
                    screen.blit(v_icon, (276, 684))

                    crew_statuses = lead_ft.get_crew_status_list() if hasattr(lead_ft, "get_crew_status_list") else ["HEALTHY"] * getattr(lead_ft, "crew_size", 1)
                    for c_idx, c_stat in enumerate(crew_statuses[:6]):
                        c_img = icons.get_crew_icon(c_stat)
                        screen.blit(c_img, (214 + (c_idx % 6) * 22, 736))
                else:
                    has_bino = any(hasattr(ft, "has_binoculars") and ft.has_binoculars() for ft in selected_squad.fireteams)
                    bino_str = " | [BINOCULARS]" if has_bino else ""
                    name_lbl = font_big.render(f"Squad: {lead.name} [HQ]", True, team_clr)
                    c2_lbl = font_subscript.render(f"Voice, visual radio{bino_str}", True, CLR_TEXT_GOLD)
                    tot_members = sum(getattr(ft, "initial_member_count", len(ft.members)) for ft in selected_squad.fireteams)
                    alive_members = sum(len(ft.members) for ft in selected_squad.fireteams)
                    eff_txt = font_normal.render(f"Effectiveness: {alive_members} / {tot_members} Squadmembers", True, CLR_TEXT_LIGHT)

                    u_key = getattr(lead_ft, "unit_icon_key", "infantry") if lead_ft else "infantry"
                    u_icon = icons.get_unit_icon(u_key)
                    icon_box = pygame.Rect(274, 682, 76, 46)
                    pygame.draw.rect(screen, (30, 18, 22), icon_box)
                    pygame.draw.rect(screen, CLR_PANEL_BORDER, icon_box, 1)
                    screen.blit(u_icon, (276, 684))

                screen.blit(name_lbl, (20, 656))
                screen.blit(c2_lbl, (20, 676))
                screen.blit(eff_txt, (20, 698))

                avg_supp = sum(ft.suppression for ft in selected_squad.fireteams) / max(1, len(selected_squad.fireteams))
                supp_pct = min(1.0, avg_supp / 100.0)

                supp_bar = pygame.Rect(20, 726, 180, 16)
                pygame.draw.rect(screen, (15, 8, 10), supp_bar)
                fill_w = int(180 * supp_pct)
                if fill_w > 0:
                    pygame.draw.rect(screen, (220, 40, 50), (20, 726, fill_w, 16))
                pygame.draw.rect(screen, CLR_PANEL_BORDER, supp_bar, 1)

                supp_lbl = font_subscript.render(f"Suppression: {int(avg_supp)}%", True, CLR_TEXT_MUTED)
                screen.blit(supp_lbl, (20, 746))

                if lead_ft:
                    st_lbl, st_clr = lead_ft.get_status_indicator() if hasattr(lead_ft, "get_status_indicator") else ("OKAY", (130, 230, 140))
                    act_lbl = font_subscript.render(f"Status: {st_lbl} ({lead_ft.current_action})", True, st_clr)
                    screen.blit(act_lbl, (20, 764))
            else:
                lbl_none = font_normal.render("None selected", True, CLR_TEXT_MUTED)
                screen.blit(lbl_none, (20, 665))
                sub_none = font_subscript.render("Left-click any soldier or vehicle to select", True, CLR_TEXT_MUTED)
                screen.blit(sub_none, (20, 695))

            panel_center = pygame.Rect(366, 646, 530, 146)
            pygame.draw.rect(screen, (20, 10, 14), panel_center)
            pygame.draw.rect(screen, CLR_PANEL_BORDER, panel_center, 1)

            spawn_blue_btn.draw(screen, font_normal, font_subscript)
            spawn_red_btn.draw(screen, font_normal, font_subscript)

            if selected_squad:
                y_sol = 678
                for ft in selected_squad.fireteams:
                    for s in ft.members:
                        if y_sol > 770:
                            break
                        cond_clr = (140, 230, 140) if s.condition > 150 else ((240, 180, 50) if s.condition > 50 else (230, 60, 60))
                        cond_str = "Fine" if s.condition > 150 else ("Wounded" if s.condition > 50 else "KIA")
                        bino_tag = " [BINO]" if getattr(s, "binoculars", None) else ""
                        w_key = s.get_weapon_icon_key() if hasattr(s, "get_weapon_icon_key") else "placeholder"
                        w_img = icons.get_weapon_icon(w_key)
                        screen.blit(w_img, (376, y_sol))
                        s_line = f"{s.rank} {s.name} - {s.weapon}{bino_tag}"
                        screen.blit(font_subscript.render(s_line, True, CLR_TEXT_LIGHT), (422, y_sol + 1))
                        screen.blit(font_subscript.render(f"[{cond_str}]", True, cond_clr), (750, y_sol + 1))
                        y_sol += 20

            panel_right = pygame.Rect(904, 646, 368, 146)
            pygame.draw.rect(screen, (20, 10, 14), panel_right)
            pygame.draw.rect(screen, CLR_PANEL_BORDER, panel_right, 1)

            tab_mov = pygame.Rect(910, 648, 110, 20)
            pygame.draw.rect(screen, CLR_CRIMSON_MUTED if current_ui_tab == "MOVEMENT" else (28, 12, 16), tab_mov)
            pygame.draw.rect(screen, CLR_PANEL_BORDER, tab_mov, 1)
            screen.blit(font_big.render("MOVEMENT", True, CLR_TEXT_LIGHT if current_ui_tab == "MOVEMENT" else CLR_TEXT_MUTED), (922, 650))

            tab_com = pygame.Rect(1025, 648, 110, 20)
            pygame.draw.rect(screen, CLR_CRIMSON_MUTED if current_ui_tab == "COMBAT" else (28, 12, 16), tab_com)
            pygame.draw.rect(screen, CLR_PANEL_BORDER, tab_com, 1)
            screen.blit(font_big.render("COMBAT", True, CLR_TEXT_LIGHT if current_ui_tab == "COMBAT" else CLR_TEXT_MUTED), (1045, 650))

            tab_spc = pygame.Rect(1140, 648, 110, 20)
            pygame.draw.rect(screen, CLR_CRIMSON_MUTED if current_ui_tab == "SPECIAL" else (28, 12, 16), tab_spc)
            pygame.draw.rect(screen, CLR_PANEL_BORDER, tab_spc, 1)
            screen.blit(font_big.render("SPECIAL", True, CLR_TEXT_LIGHT if current_ui_tab == "SPECIAL" else CLR_TEXT_MUTED), (1155, 650))

            active_buttons = movement_order_buttons if current_ui_tab == "MOVEMENT" else (combat_order_buttons if current_ui_tab == "COMBAT" else special_order_buttons)
            lead_ft = selected_squad.fireteams[0] if (selected_squad and selected_squad.fireteams) else None
            for btn in active_buttons:
                btn_order_map = {
                    "MOVE": "Normal", "QUICK": "Quick", "FAST": "Fast",
                    "SNEAK": "Sneak", "ASSAULT": "Assault", "HALT": "Halt",
                    "MOUNT": "Mount", "DISMOUNT": "Dismount"
                }
                btn.active = bool(lead_ft and lead_ft.move_order == btn_order_map.get(btn.title))
                btn.draw(screen, font_normal, font_subscript)

            if arty_modal_open and turn_phase == "ORDER":
                modal_rect = pygame.Rect(WIDTH // 2 - 270, 90, 540, 440)
                pygame.draw.rect(screen, (26, 11, 16), modal_rect, border_radius=6)
                pygame.draw.rect(screen, CLR_CRIMSON_BRIGHT, modal_rect, 2, border_radius=6)
                screen.blit(font_header.render("FIRE SUPPORT: CALL ARTILLERY", True, CLR_TEXT_GOLD), (modal_rect.x + 20, modal_rect.y + 14))

                if not artillery_mangr.batteries:
                    screen.blit(font_normal.render("No artillery batteries allotted in Force Selector.", True, CLR_ACCENT_RED), (modal_rect.x + 25, modal_rect.y + 70))
                else:
                    if arty_selected_battery_idx >= len(artillery_mangr.batteries):
                        arty_selected_battery_idx = 0
                    for b_idx, bat in enumerate(artillery_mangr.batteries[:4]):
                        b_rect = pygame.Rect(modal_rect.x + 20, modal_rect.y + 52 + b_idx * 34, 500, 28)
                        is_bsel = (b_idx == arty_selected_battery_idx)
                        pygame.draw.rect(screen, CLR_CRIMSON_MUTED if is_bsel else (36, 16, 22), b_rect)
                        pygame.draw.rect(screen, CLR_TEXT_GOLD if is_bsel else CLR_PANEL_BORDER, b_rect, 1)
                        b_txt = f"{bat.name}  |  Allotted Rounds: {bat.rounds_remaining}/{bat.rounds_allotted}"
                        screen.blit(font_subscript.render(b_txt, True, CLR_TEXT_LIGHT), (b_rect.x + 10, b_rect.y + 7))

                    params = [
                        ("Intensity (Rounds / Turn):", arty_intensity, modal_rect.y + 206),
                        ("Duration (Barrage Turns):", arty_duration, modal_rect.y + 242),
                        ("Wait Delay (Turns):", arty_wait_turns, modal_rect.y + 278),
                    ]
                    for label_str, val, row_y in params:
                        screen.blit(font_normal.render(label_str, True, CLR_TEXT_LIGHT), (modal_rect.x + 24, row_y + 4))
                        pygame.draw.rect(screen, (45, 18, 24), (modal_rect.x + 290, row_y, 32, 26))
                        pygame.draw.rect(screen, CLR_PANEL_BORDER, (modal_rect.x + 290, row_y, 32, 26), 1)
                        screen.blit(font_big.render("-", True, CLR_TEXT_GOLD), (modal_rect.x + 302, row_y + 3))
                        screen.blit(font_big.render(str(val), True, CLR_TEXT_GOLD), (modal_rect.x + 350, row_y + 4))
                        pygame.draw.rect(screen, (45, 18, 24), (modal_rect.x + 390, row_y, 32, 26))
                        pygame.draw.rect(screen, CLR_PANEL_BORDER, (modal_rect.x + 390, row_y, 32, 26), 1)
                        screen.blit(font_big.render("+", True, CLR_TEXT_GOLD), (modal_rect.x + 400, row_y + 3))

                    spot_t = turn_number + arty_wait_turns + 5
                    corr_t = spot_t + 1
                    bar_s = corr_t + 2
                    bar_e = bar_s + arty_duration - 1
                    tot_rds = 2 + arty_intensity * arty_duration
                    sched_lines = [
                        f"Schedule: Spotting (<=7 tiles) Turn {spot_t} -> Correcting (<=3 tiles) Turn {corr_t}",
                        f"Full Barrage: Turn {bar_s} to Turn {bar_e}  |  Est. Rounds Used: {tot_rds}",
                    ]
                    screen.blit(font_subscript.render(sched_lines[0], True, CLR_TEXT_GOLD), (modal_rect.x + 24, modal_rect.y + 322))
                    screen.blit(font_subscript.render(sched_lines[1], True, CLR_TEXT_LIGHT), (modal_rect.x + 24, modal_rect.y + 344))

                    tgt_btn = pygame.Rect(modal_rect.x + 40, modal_rect.y + 382, 250, 38)
                    pygame.draw.rect(screen, (95, 22, 32), tgt_btn)
                    pygame.draw.rect(screen, CLR_CRIMSON_BRIGHT, tgt_btn, 2)
                    screen.blit(font_big.render("SELECT TARGET ON MAP >>", True, (255, 240, 240)), (tgt_btn.x + 22, tgt_btn.y + 10))

                cancel_btn = pygame.Rect(modal_rect.x + 330, modal_rect.y + 382, 160, 38)
                pygame.draw.rect(screen, (36, 16, 22), cancel_btn)
                pygame.draw.rect(screen, CLR_PANEL_BORDER, cancel_btn, 1)
                screen.blit(font_big.render("CANCEL", True, CLR_TEXT_LIGHT), (cancel_btn.x + 48, cancel_btn.y + 10))

        if debug_mode:
            overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 75))
            screen.blit(overlay, (0, 0))

            wx = int(mpos[0] + camera_x)
            wy = int(mpos[1] + camera_y)
            cgx, cgy = tactical_grid.world_to_grid(wx, wy)
            hover_cell = tactical_grid.get_cell(cgx, cgy)
            h_terr = hover_cell.terrain_type if hover_cell else "OOB"
            h_wt = hover_cell.move_weight if hover_cell else 0.0

            dbg_panel = pygame.Rect(14, 92, 520, 235)
            pygame.draw.rect(screen, (16, 10, 14), dbg_panel)
            pygame.draw.rect(screen, CLR_ACCENT_RED, dbg_panel, 2)

            screen.blit(font_header.render("DEBUG + A* PATHFINDING INFO (Press \\ to exit)", True, CLR_ACCENT_RED), (24, 100))
            screen.blit(font_subscript.render(f"WORLD: ({wx}, {wy}) | CAM: ({int(camera_x)}, {int(camera_y)}) | CELL: ({cgx}, {cgy}) [{h_terr}, w={h_wt}]", True, CLR_TEXT_GOLD), (24, 126))

            # Show A* details for selected squad (or all units with active A* paths)
            dbg_units = []
            if selected_squad:
                dbg_units = [ft for ft in selected_squad.fireteams if ft.total_health() > 0]
            else:
                dbg_units = [u for u in all_teams if u.total_health() > 0 and (u.path or hasattr(u, "astar_debug"))]

            dy = 152
            if not dbg_units:
                screen.blit(font_subscript.render("Select or move a unit to inspect A* pathfinding metrics.", True, CLR_TEXT_LIGHT), (24, dy))
            else:
                for u in dbg_units[:5]:
                    u_name = getattr(u, "unit_name", getattr(u, "name", "Unit"))
                    ad = getattr(u, "astar_debug", None)
                    if ad:
                        line1 = f"{u_name[:14]}  {ad.get('status','OK')}  {ad['start']}->{ad['goal']}  Mode:{ad['order_mode']}"
                        line2 = f"   Explored:{ad['nodes_explored']}  StepsLeft:{len(u.path)}/{ad['path_len']}  TotalCost:{ad['total_cost']}  Next:{u.path[0] if u.path else 'Done'}"
                    else:
                        line1 = f"{u_name[:14]}  Pos:({u.gx},{u.gy})  Mode:{u.move_order}"
                        line2 = f"   Remaining steps: {len(u.path)}"
                    screen.blit(font_subscript.render(line1, True, (255, 255, 255)), (24, dy))
                    screen.blit(font_subscript.render(line2, True, CLR_TEXT_GOLD), (24, dy + 14))
                    dy += 34

        pygame.display.flip()
        clock.tick(60)
        await asyncio.sleep(0)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    finally:
        pygame.quit()