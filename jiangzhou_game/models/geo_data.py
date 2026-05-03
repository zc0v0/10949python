from enum import Enum, auto
from dataclasses import dataclass, field
from typing import List, Tuple, Optional, Dict, Set


class MapTerrain(Enum):
    LAND = auto()
    RIVER = auto()
    LAKE = auto()
    MARSH = auto()
    HILL = auto()
    FORTRESS = auto()
    PORT = auto()
    SUPPLY_DEPOT = auto()
    DAM = auto()


@dataclass
class MapTile:
    x: int
    y: int
    terrain: MapTerrain
    name: str = ""
    is_flooded: bool = False
    flood_level: int = 0
    elevation: int = 0
    connected_rivers: List['RiverSegment'] = field(default_factory=list)
    supply_value: int = 0
    strategic_value: int = 0
    
    def can_move_to(self, piece_type: str) -> bool:
        if piece_type == '舟师':
            return self.terrain in [MapTerrain.RIVER, MapTerrain.LAKE, MapTerrain.MARSH, MapTerrain.PORT]
        elif piece_type in ['坞堡', '粮秣']:
            return self.terrain in [MapTerrain.LAND, MapTerrain.FORTRESS, MapTerrain.PORT, MapTerrain.SUPPLY_DEPOT]
        return False
    
    def get_movement_cost(self, piece_type: str, flood_level: int) -> int:
        base_cost = 1
        if self.terrain == MapTerrain.MARSH:
            base_cost = 2
        if self.is_flooded:
            if piece_type == '舟师':
                base_cost = max(1, base_cost - self.flood_level)
            else:
                base_cost += self.flood_level * 2
        return base_cost
    
    def is_passable(self, piece_type: str) -> bool:
        if self.terrain == MapTerrain.HILL:
            return False
        if self.terrain == MapTerrain.DAM:
            return False
        return self.can_move_to(piece_type)


@dataclass
class RiverSegment:
    start_pos: Tuple[int, int]
    end_pos: Tuple[int, int]
    width: int = 1
    is_navigable: bool = True
    is_tidal: bool = False
    direction: str = 'east'
    current_strength: int = 1
    
    def get_upstream_direction(self) -> Tuple[int, int]:
        dirs = {
            'east': (-1, 0),
            'west': (1, 0),
            'north': (0, 1),
            'south': (0, -1),
            'northeast': (-1, -1),
            'southeast': (-1, 1),
        }
        return dirs.get(self.direction, (0, 0))


@dataclass
class SupplyDepot:
    pos: Tuple[int, int]
    name: str
    stockpile: int = 100
    max_capacity: int = 200
    is_connected: bool = True
    connected_to: List[Tuple[int, int]] = field(default_factory=list)
    
    def add_supplies(self, amount: int) -> int:
        added = min(amount, self.max_capacity - self.stockpile)
        self.stockpile += added
        return added
    
    def consume_supplies(self, amount: int) -> int:
        consumed = min(amount, self.stockpile)
        self.stockpile -= consumed
        return consumed


class JiangzhouMapData:
    MAP_WIDTH = 25
    MAP_HEIGHT = 15
    
    REGION_NAMES = {
        (0, 7): "白帝城",
        (3, 7): "瞿塘峡",
        (5, 7): "忠州",
        (8, 7): "丰都",
        (12, 7): "江州",
        (15, 7): "长寿",
        (18, 7): "涪陵",
        (21, 7): "黔州",
        (10, 4): "垫江",
        (14, 5): "南川",
        (8, 10): "合川",
        (12, 11): "渠州",
    }
    
    @classmethod
    def get_river_positions(cls) -> Set[Tuple[int, int]]:
        rivers = set()
        for y in range(cls.MAP_HEIGHT):
            for x in range(cls.MAP_WIDTH):
                if cls._is_river_tile(x, y):
                    rivers.add((x, y))
        return rivers
    
    @classmethod
    def _is_river_tile(cls, x: int, y: int) -> bool:
        if y == 7:
            return True
        if 8 <= x <= 12 and 6 <= y <= 8:
            return True
        if x == 8 and 7 <= y <= 10:
            return True
        if x == 12 and 7 <= y <= 11:
            return True
        if 10 <= x <= 12 and y == 4:
            return True
        if 12 <= x <= 15 and y == 5:
            return True
        return False
    
    @classmethod
    def get_lake_positions(cls) -> Set[Tuple[int, int]]:
        lakes = set()
        for x in range(9, 13):
            for y in range(6, 9):
                lakes.add((x, y))
        return lakes
    
    @classmethod
    def get_marsh_positions(cls) -> Set[Tuple[int, int]]:
        marshes = set()
        for x in range(7, 11):
            for y in range(9, 12):
                if (x, y) not in cls.get_river_positions():
                    marshes.add((x, y))
        for x in range(13, 17):
            for y in range(4, 6):
                marshes.add((x, y))
        return marshes
    
    @classmethod
    def get_hill_positions(cls) -> Set[Tuple[int, int]]:
        hills = set()
        for x in range(0, 5):
            for y in range(0, 5):
                hills.add((x, y))
        for x in range(20, 25):
            for y in range(11, 15):
                hills.add((x, y))
        for x in range(16, 22):
            for y in range(0, 4):
                hills.add((x, y))
        return hills
    
    @classmethod
    def get_fortress_positions(cls) -> Set[Tuple[int, int]]:
        return {
            (0, 7),
            (12, 6),
            (18, 7),
            (8, 10),
        }
    
    @classmethod
    def get_port_positions(cls) -> Set[Tuple[int, int]]:
        return {
            (3, 7),
            (8, 7),
            (12, 7),
            (15, 7),
            (21, 7),
        }
    
    @classmethod
    def get_supply_depot_positions(cls) -> Set[Tuple[int, int]]:
        return {
            (5, 7),
            (10, 7),
            (16, 7),
            (10, 4),
            (12, 11),
        }
    
    @classmethod
    def get_dam_positions(cls) -> Set[Tuple[int, int]]:
        return {
            (11, 8),
            (7, 8),
            (13, 6),
        }
    
    @classmethod
    def get_supply_routes(cls) -> Dict[Tuple[int, int], List[Tuple[int, int]]]:
        routes = {
            (5, 7): [(3, 7), (8, 7)],
            (10, 7): [(8, 7), (12, 7), (10, 4)],
            (16, 7): [(15, 7), (18, 7)],
            (10, 4): [(10, 7), (12, 5)],
            (12, 11): [(12, 10), (12, 9)],
        }
        return routes
