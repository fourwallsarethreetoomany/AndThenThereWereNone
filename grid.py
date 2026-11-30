# grid.py, the map of the game
import heapq
import random
import pygame
from setup import CELL_SIZE

class Cell:
    def __init__(self, gx, gy, terrain_type="open"):
        self.gx = gx
        self.gy = gy
        self.terrain_type = terrain_type
        self.move_weight = 1.0
        self.cover_val = 0.05
        self.color = (55, 68, 50)
        self.occupant = None
        self.concealment = 0.05
        self.spot_bonus = 1.0
        self.track_degrade = 0.0
        self.armor = 0
        self.setup_terrain(terrain_type)

    # armor decreases incoming damage by % (e.g. 10 armor = 10% damage reduction)
    # concealment increases ranging inaccuracy and reduces spotting range
    def setup_terrain(self, t_type):
        self.terrain_type = t_type
        if t_type in ("open", "grass"):
            self.move_weight = 1.0
            self.cover_val = 0.05
            self.concealment = 0.05
            self.spot_bonus = 1.0
            self.track_degrade = 0.0
            self.armor = 0
            self.color = (54, 92, 58)
        elif t_type in ("tall grass", "wheatfield"):
            self.move_weight = 1.15
            self.cover_val = 0.12
            self.concealment = 0.40
            self.spot_bonus = 0.95
            self.track_degrade = 0.0
            self.armor = 0
            self.color = (126, 120, 58)
        elif t_type == "light forest":
            self.move_weight = 1.8
            self.cover_val = 0.55
            self.concealment = 0.50
            self.spot_bonus = 0.90
            self.track_degrade = 0.2
            self.armor = 10
            self.color = (44, 102, 58)
        elif t_type == "forest":
            self.move_weight = 2.6
            self.cover_val = 0.80
            self.concealment = 0.70
            self.spot_bonus = 0.80
            self.track_degrade = 0.5
            self.armor = 20
            self.color = (28, 74, 42)
        elif t_type == "hedgerow":
            self.move_weight = 2.4
            self.cover_val = 0.75
            self.concealment = 0.65
            self.spot_bonus = 0.85
            self.track_degrade = 0.35
            self.armor = 25
            self.color = (46, 88, 38)
        elif t_type == "road":
            self.move_weight = 0.4
            self.cover_val = 0.0
            self.concealment = 0.0
            self.spot_bonus = 1.15
            self.track_degrade = 0.0
            self.armor = 0
            self.color = (96, 96, 100)
        elif t_type in ("mud", "swamp"):
            self.move_weight = 3.4
            self.cover_val = 0.15
            self.concealment = 0.25
            self.spot_bonus = 1.0
            self.track_degrade = 0.35
            self.armor = 5
            self.color = (72, 66, 46)
        elif t_type == "sand":
            self.move_weight = 1.4
            self.cover_val = 0.05
            self.concealment = 0.05
            self.spot_bonus = 1.10
            self.track_degrade = 0.05
            self.armor = 0
            self.color = (162, 148, 104)
        elif t_type == "hill":
            self.move_weight = 1.6
            self.cover_val = 0.35
            self.concealment = 0.10
            self.spot_bonus = 1.35
            self.track_degrade = 0.05
            self.armor = 15
            self.color = (98, 114, 72)
        elif t_type == "crater":
            self.move_weight = 1.9
            self.cover_val = 0.65
            self.concealment = 0.30
            self.spot_bonus = 0.95
            self.track_degrade = 0.15
            self.armor = 30
            self.color = (82, 74, 62)
        elif t_type == "dry river":
            self.move_weight = 1.5
            self.cover_val = 0.35
            self.concealment = 0.15
            self.spot_bonus = 0.95
            self.track_degrade = 0.05
            self.armor = 15
            self.color = (114, 110, 102)
        elif t_type == "wall":
            self.move_weight = 1.5
            self.cover_val = 0.90
            self.concealment = 0.25
            self.spot_bonus = 1.0
            self.track_degrade = 1.5
            self.armor = 55
            self.color = (124, 120, 118)
        elif t_type == "fence river":
            self.move_weight = 1.5
            self.cover_val = 0.05
            self.concealment = 0.10
            self.spot_bonus = 1.0
            self.track_degrade = 0.0
            self.armor = 0
            self.color = (111, 117, 126)
        elif t_type == "grass but there like a rock on there":
            self.move_weight = 1.0
            self.cover_val = 0.25
            self.concealment = 0.15
            self.spot_bonus = 0.95
            self.track_degrade = 0.25
            self.armor = 20
            self.color = (64, 108, 66)
        elif t_type == "rough":
            self.move_weight = 2.0
            self.cover_val = 0.45
            self.concealment = 0.20
            self.spot_bonus = 1.05
            self.track_degrade = 0.15
            self.armor = 25
            self.color = (105, 107, 102)
        elif t_type == "cobblestone wall":
            self.move_weight = 2.6
            self.cover_val = 0.90
            self.concealment = 0.30
            self.spot_bonus = 0.90
            self.track_degrade = 1.5
            self.armor = 50
            self.color = (128, 120, 112)
        elif t_type == "rubble":
            self.move_weight = 2.5
            self.cover_val = 0.80
            self.concealment = 0.55
            self.spot_bonus = 0.90
            self.track_degrade = 0.4
            self.armor = 45
            self.color = (116, 106, 98)
        elif t_type == "trench":
            self.move_weight = 1.3
            self.cover_val = 0.85
            self.concealment = 0.45
            self.spot_bonus = 1.0
            self.track_degrade = 0.1
            self.armor = 50
            self.color = (76, 62, 46)
        elif t_type == "building":
            self.move_weight = 999.0
            self.cover_val = 0.95
            self.concealment = 0.80
            self.spot_bonus = 0.85
            self.armor = 70
            self.color = (105, 100, 95)


class TacticalGrid:
    def __init__(self, cols, rows):
        self.cols = cols
        self.rows = rows
        self.cells = [[Cell(x, y) for y in range(rows)] for x in range(cols)]
        self.generate_procedural_map()

    def set_cell_terrain(self, gx, gy, t_type):
        cell = self.get_cell(gx, gy)
        if cell:
            cell.setup_terrain(t_type)

    def _in_spawn_zone(self, gx, gy):
        blue_spawn = (gx <= 4 and gy <= 4)
        red_spawn = (gx >= self.cols - 5 and gy >= self.rows - 5)
        return blue_spawn or red_spawn

    def generate_procedural_map(self):
        rng = random.Random(42)

        # Base texture variation across the 20x20 map
        for x in range(self.cols):
            for y in range(self.rows):
                roll = rng.random()
                if roll < 0.09:
                    self.set_cell_terrain(x, y, "tall grass")
                elif roll < 0.14:
                    self.set_cell_terrain(x, y, "grass but there like a rock on there")

        # Main crossroads network
        mid_y = self.rows // 2
        mid_x = self.cols // 2
        for x in range(self.cols):
            self.set_cell_terrain(x, mid_y, "road")
        for y in range(self.rows):
            self.set_cell_terrain(mid_x, y, "road")

        # Diagonal supply road linking spawn corners
        for i in range(4, min(self.cols, self.rows) - 4):
            self.set_cell_terrain(i, i, "road")

        # Dense and light forest clusters
        forest_centers = [(5, 9), (14, 5), (6, 15), (15, 11)]
        for fx, fy in forest_centers:
            for dx in range(-2, 3):
                for dy in range(-2, 3):
                    nx, ny = fx + dx, fy + dy
                    if self._in_spawn_zone(nx, ny):
                        continue
                    dist = abs(dx) + abs(dy)
                    if dist <= 1:
                        self.set_cell_terrain(nx, ny, "forest")
                    elif dist <= 2 and rng.random() < 0.75:
                        self.set_cell_terrain(nx, ny, "light forest")

        # Wheatfields
        for wx, wy in [(7, 4), (12, 14)]:
            for dx in range(-1, 2):
                for dy in range(-1, 2):
                    nx, ny = wx + dx, wy + dy
                    if not self._in_spawn_zone(nx, ny):
                        self.set_cell_terrain(nx, ny, "wheatfield")

        # Hills & rocky ridges
        for hx, hy in [(4, 13), (15, 6), (11, 4)]:
            for dx in range(-1, 2):
                for dy in range(-1, 2):
                    nx, ny = hx + dx, hy + dy
                    if self._in_spawn_zone(nx, ny):
                        continue
                    if dx == 0 and dy == 0:
                        self.set_cell_terrain(nx, ny, "hill")
                    elif rng.random() < 0.65:
                        self.set_cell_terrain(nx, ny, "rough")

        # Swamp / mud pocket
        for dx in range(-1, 2):
            for dy in range(-1, 2):
                nx, ny = 3 + dx, 16 + dy
                if not self._in_spawn_zone(nx, ny):
                    self.set_cell_terrain(nx, ny, "swamp" if (dx == 0 and dy == 0) else "mud")

        # Dry river bed
        for y in range(2, self.rows - 2):
            if y != mid_y and not self._in_spawn_zone(13, y):
                self.set_cell_terrain(13, y, "dry river")

        # Hedgerows, cobblestone walls, trenches, craters
        for x in range(6, 9):
            self.set_cell_terrain(x, 6, "hedgerow")
        for x in range(11, 14):
            self.set_cell_terrain(x, 12, "cobblestone wall")
        for x in range(8, 12):
            if x != mid_x:
                self.set_cell_terrain(x, 11, "trench")
        for cx, cy in [(8, 8), (11, 9), (9, 12), (12, 8)]:
            self.set_cell_terrain(cx, cy, "crater")

        # Central village buildings & rubble
        for bx, by in [(9, 9), (11, 11), (8, 11)]:
            if not self._in_spawn_zone(bx, by):
                self.set_cell_terrain(bx, by, "building")
        for rx, ry in [(9, 11), (11, 8)]:
            if not self._in_spawn_zone(rx, ry):
                self.set_cell_terrain(rx, ry, "rubble")

    def get_cell(self, gx, gy):
        if 0 <= gx < self.cols and 0 <= gy < self.rows:
            return self.cells[gx][gy]
        return None

    def world_to_grid(self, wx, wy):
        return int(wx // CELL_SIZE), int(wy // CELL_SIZE)

    def grid_to_world_center(self, gx, gy):
        return pygame.Vector2(gx * CELL_SIZE + CELL_SIZE / 2, gy * CELL_SIZE + CELL_SIZE / 2)

    def draw(self, surface, camera_offset=(0, 0)):
        ox, oy = int(camera_offset[0]), int(camera_offset[1])
        surf_w, surf_h = surface.get_size()
        for x in range(self.cols):
            for y in range(self.rows):
                c = self.cells[x][y]
                rect = pygame.Rect(x * CELL_SIZE - ox, y * CELL_SIZE - oy, CELL_SIZE, CELL_SIZE)
                if rect.right < 0 or rect.left > surf_w or rect.bottom < 0 or rect.top > surf_h:
                    continue
                pygame.draw.rect(surface, c.color, rect)
                pygame.draw.rect(surface, (38, 48, 34), rect, 1)

                if c.terrain_type == "road":
                    pygame.draw.line(surface, (140, 140, 125), (rect.left + 20, rect.centery), (rect.right - 20, rect.centery), 2)
                elif c.terrain_type in ("forest", "light forest"):
                    tree_col = (18, 48, 22) if c.terrain_type == "forest" else (28, 72, 34)
                    pygame.draw.circle(surface, tree_col, (rect.centerx - 22, rect.centery - 18), 16)
                    pygame.draw.circle(surface, tree_col, (rect.centerx + 20, rect.centery + 16), 14)
                elif c.terrain_type == "hill":
                    pygame.draw.ellipse(surface, (124, 138, 92), rect.inflate(-36, -54), 2)
                elif c.terrain_type == "crater":
                    pygame.draw.circle(surface, (50, 44, 36), rect.center, 22)
                    pygame.draw.circle(surface, (105, 96, 82), rect.center, 22, 2)
                elif c.terrain_type == "building":
                    pygame.draw.rect(surface, (72, 68, 65), rect.inflate(-24, -24))
                    pygame.draw.rect(surface, (38, 34, 34), rect.inflate(-24, -24), 2)
                elif c.cover_val >= 0.7:
                    pygame.draw.circle(surface, (20, 42, 18), rect.center, 5)


def astar_pathfind(grid: TacticalGrid, start_gx, start_gy, goal_gx, goal_gy, order_mode, moving_team):
    goal_cell = grid.get_cell(goal_gx, goal_gy)
    if not goal_cell or goal_cell.move_weight >= 999.0:
        if moving_team is not None:
            moving_team.astar_debug = {
                "start": (start_gx, start_gy), "goal": (goal_gx, goal_gy),
                "order_mode": order_mode, "nodes_explored": 0,
                "path_len": 0, "total_cost": 0.0, "status": "BLOCKED GOAL", "waypoints": []
            }
        return []
    if goal_cell.occupant is not None and goal_cell.occupant != moving_team:
        if moving_team is not None:
            moving_team.astar_debug = {
                "start": (start_gx, start_gy), "goal": (goal_gx, goal_gy),
                "order_mode": order_mode, "nodes_explored": 0,
                "path_len": 0, "total_cost": 0.0, "status": "OCCUPIED GOAL", "waypoints": []
            }
        return []

    frontier = []
    heapq.heappush(frontier, (0, (start_gx, start_gy)))
    came_from = {(start_gx, start_gy): None}
    cost_so_far = {(start_gx, start_gy): 0}
    step_costs = {}
    nodes_explored = 0

    while frontier:
        _, current = heapq.heappop(frontier)
        cx, cy = current
        nodes_explored += 1

        if current == (goal_gx, goal_gy):
            break

        for dx, dy in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
            nx, ny = cx + dx, cy + dy
            neighbor = grid.get_cell(nx, ny)
            if not neighbor or neighbor.move_weight >= 999.0:
                continue
            if neighbor.occupant is not None and (nx, ny) != (goal_gx, goal_gy) and neighbor.occupant != moving_team:
                continue

            if order_mode in ["Normal", "Quick"]:
                step_cost = neighbor.move_weight
            elif order_mode == "Fast":
                step_cost = 0.2 if neighbor.terrain_type == "road" else (neighbor.move_weight * 1.5)
            elif order_mode == "Sneak":
                step_cost = (1.05 - neighbor.cover_val) * 8.0
            elif order_mode == "Assault":
                has_adj_cover = False
                for ax, ay in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
                    adj = grid.get_cell(nx + ax, ny + ay)
                    if adj and adj.cover_val >= 0.4:
                        has_adj_cover = True
                        break
                step_cost = 0.6 if has_adj_cover else (neighbor.move_weight * 1.8)
            else:
                step_cost = neighbor.move_weight

            new_cost = cost_so_far[current] + step_cost
            if (nx, ny) not in cost_so_far or new_cost < cost_so_far[(nx, ny)]:
                cost_so_far[(nx, ny)] = new_cost
                step_costs[(nx, ny)] = step_cost
                h = abs(goal_gx - nx) + abs(goal_gy - ny)
                heapq.heappush(frontier, (new_cost + h, (nx, ny)))
                came_from[(nx, ny)] = current

    if (goal_gx, goal_gy) not in came_from:
        if moving_team is not None:
            moving_team.astar_debug = {
                "start": (start_gx, start_gy), "goal": (goal_gx, goal_gy),
                "order_mode": order_mode, "nodes_explored": nodes_explored,
                "path_len": 0, "total_cost": 0.0, "status": "NO PATH", "waypoints": []
            }
        return []

    curr = (goal_gx, goal_gy)
    path = []
    while curr != (start_gx, start_gy):
        path.append(curr)
        curr = came_from[curr]
    path.reverse()

    if moving_team is not None:
        wp_details = []
        for wx, wy in path:
            nc = grid.get_cell(wx, wy)
            t_name = nc.terrain_type if nc else "?"
            wp_details.append((wx, wy, t_name, round(step_costs.get((wx, wy), 1.0), 2)))
        moving_team.astar_debug = {
            "start": (start_gx, start_gy),
            "goal": (goal_gx, goal_gy),
            "order_mode": order_mode,
            "nodes_explored": nodes_explored,
            "path_len": len(path),
            "total_cost": round(cost_so_far.get((goal_gx, goal_gy), 0.0), 2),
            "status": "OK",
            "waypoints": wp_details,
        }
    return path