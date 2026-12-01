# ui/force_selector.py, pretty much half of everything here isn't in the game, or is basically a placeholder
from vehicles import T55, T62_1972, T64, T72_Ural, BRDM, ZIL131, Zachlam # import more when I add them

class ForceSelector:
    def __init__(self):
        self.active_team = "Team A"
        self.budget_req = 1800
        self.budget_rar = 500

        self.nations = [
            "PLaceholder"

        ]
        self.selected_nation = "PLaceholder"
        self.categories = ["Formations", "Vehicles", "Specialist Team", "Aircraft", "Artillery", "Fortification"]
        self.selected_category = "Formations"
 
        self.catalog_scroll = 0
        self.roster_scroll = 0

        self.purchased_units = []
        self.catalog = self.build_catalog()

    def build_catalog(self):
        return {
            "Formations": [
                {
                    "name": "Scouts",
                    "type": "formation",
                    "req": 345,
                    "rar": 0,
                    "desc": "Laceholder",
                    "subordinates": ["3x Scout Company", "1x BRDM-2"],
                    "deploy_teams": [
                        {"role": "SCOUT", "name": "Scout Team 1"},
                        {"role": "SCOUT", "name": "Scout Team 2"},
                        {"role": "SCOUT", "name": "Scout Team 3"},
                    ],
                    "deploy_vehicles": [{"cls": BRDM, "count": 1}],
                },
                {
                    "name": "Motor Rifle Platoon (car)",
                    "type": "formation",
                    "req": 380,
                    "rar": 85,
                    "desc": "Laceholder",
                    "subordinates": ["3x Rifle Platoon", "12x BTR-70", "1x Weapons Platoon"],
 
                    "deploy_teams": [
                        {"role": "RIFLE", "name": "Rifle Squad 1"},
                        {"role": "RIFLE", "name": "Rifle Squad 2"},
                        {"role": "RIFLE", "name": "Rifle Squad 3"},
                        {"role": "MG", "name": "Weapons Team"},
                    ],
                    "deploy_vehicles": [{"cls": Zachlam, "count": 2}],
                },
            
                {
                    "name": "Weapons Platoon",
                    "type": "formation",
                    "req": 125,
                    "rar": 85,
                    "desc": "PLaceholder",
                    "subordinates": ["2x ATGM Teams", "2x Recoiless Rifle", "1x Transport Truck"],
 
                    "deploy_teams": [
                        {"role": "ATGM", "name": "ATGM Team 1"},
                        {"role": "ATGM", "name": "ATGM Team 2"},
                    ],
                    "deploy_vehicles": [{"cls": ZIL131, "count": 1}],
                },
                {
                    "name": "Foward Observer",
                    "type": "formation",
                    "req": 150,
                    "rar": 30,
                    "desc": "PLaceholder",
                    "subordinates": ["1x F/O team", "1x Radio Jeep"], 
                    "deploy_teams": [
                        {"role": "FO", "name": "Forward Observer"},
                    ],
                    "deploy_vehicles": [{"cls": BRDM, "count": 1}],
                }
            ], 
            "Specialist Team":[ # low priority 
                {"name": "Forward Observer Team", "type": "specialist", "team_role": "FO", "req": 65, "rar": 10, "desc": "PLaceholder"},
                {"name": "Anti-Tank Team", "type": "specialist", "team_role": "ATGM", "req": 55, "rar": 5, "desc": "2 guys with rpgs"},
                {"name": "Sniper Team", "type": "specialist", "team_role": "SNIPER", "req": 75, "rar": 15, "desc": "PLaceholder"},
                {"name": "Machine Gun Team", "type": "specialist", "team_role": "MG", "req": 60, "rar": 5, "desc": "PLaceholder"},
    
            ],
            "Vehicles": [
                {"name": "Tank1", "type": "vehicle", "req": 180, "rar": 25, "is_full": False, "cls": T55},
                {"name": "Tank1 (3x)", "type": "vehicle", "req": 520, "rar": 25, "is_full": True, "cls": T55},
                {"name": "Tank2", "type": "vehicle", "req": 220, "rar": 40, "is_full": False, "cls": T62_1972},
                {"name": "Tank3 ", "type": "vehicle", "req": 290, "rar": 70, "is_full": False, "cls": T64},
                {"name": "Tank4 ", "type": "vehicle", "req": 310, "rar": 75, "is_full": False, "cls": T72_Ural},
                {"name": "BRDM scout car", "type": "vehicle", "req": 80, "rar": 15, "is_full": False, "cls": BRDM},
                {"name": "6x6 Truck", "type": "vehicle", "req": 45, "rar": 5, "is_full": False, "cls": ZIL131},
                {"name": "APC", "type": "vehicle", "req": 70, "rar": 10, "is_full": False, "cls": Zachlam},
            ],
            "Aircraft": [ 
                {"name": "plen with bombs", "type": "aircraft", "req": 270, "rar": 60, "loadout": ["FAB-250", "30mm GSh-30-2"], "sorties": 2, "caliber": 250, "blast_radius": 95},
                 
            ],
            "Artillery": [ 
                {"name": "Mortar", "type": "artillery", "req": 65, "rar": 10, "on_map": True, "is_full": False, "caliber": 82, "rounds_allotted": 36, "blast_radius": 55},
                {"name": "Off map mortar  ", "type": "artillery", "req": 150, "rar": 25, "on_map": False, "is_full": True, "caliber": 120, "rounds_allotted": 48, "blast_radius": 75},
                {"name": "Off map 122mm", "type": "artillery", "req": 210, "rar": 40, "on_map": False, "is_full": True, "caliber": 122, "rounds_allotted": 40, "blast_radius": 85},
                {"name": "Off map 152mm", "type": "artillery", "req": 270, "rar": 55, "on_map": False, "is_full": True, "caliber": 152, "rounds_allotted": 30, "blast_radius": 105},
                {"name": "On map SPG-9 Recoiless", "type": "artillery", "req": 55, "rar": 10, "on_map": True, "is_full": False, "caliber": 73, "rounds_allotted": 18, "blast_radius": 40},
                {"name": "Off map 122mm Rockets", "type": "artillery", "req": 360, "rar": 85, "on_map": False, "is_full": True, "caliber": 122, "rounds_allotted": 40, "blast_radius": 90},
            ],
            "Fortification": [ 
                {"name": "Sandbags", "type": "fortification", "fort_kind": "sandbags", "req": 35, "rar": 5, "count": 3},
                {"name": "Land Mines", "type": "fortification", "fort_kind": "mines", "req": 80, "rar": 15, "count": 3},
                
            ]
        }

    @property
    def spent_req(self):
        return sum(u["req"] for u in self.purchased_units)

    @property
    def spent_rar(self):
        return sum(u["rar"] for u in self.purchased_units)

    @property
    def remain_req(self):
        return self.budget_req - self.spent_req

    @property
    def remain_rar(self):
        return self.budget_rar - self.spent_rar
 # the scroll doesn;t work because there arent enough units for it to even scroll lmao
    def set_category(self, category):
        if category in self.categories:
            self.selected_category = category
            self.catalog_scroll = 0
 
    def scroll_catalog(self, delta, visible_count=10):
        items = self.catalog.get(self.selected_category, [])
        max_scroll = max(0, len(items) - visible_count)
        self.catalog_scroll = max(0, min(max_scroll, self.catalog_scroll + delta))

    def scroll_roster(self, delta, visible_count=14):
        max_scroll = max(0, len(self.purchased_units) - visible_count)
        self.roster_scroll = max(0, min(max_scroll, self.roster_scroll + delta))

    def add_item(self, item):
        if self.remain_req >= item["req"] and self.remain_rar >= item["rar"]: 
            self.purchased_units.append(dict(item))

    def remove_item(self, index):
        if 0 <= index < len(self.purchased_units):
            self.purchased_units.pop(index) 
            self.scroll_roster(0)



# S A T O R
# A R E P O
# T E N E T 
# O P E R A 
# R O T O R