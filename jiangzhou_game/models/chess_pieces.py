from enum import Enum, auto
from dataclasses import dataclass, field
from typing import List, Tuple, Optional, Set
from abc import ABC, abstractmethod


class Faction(Enum):
    LIU = "刘"
    CAO = "曹"
    SUN = "孙"
    ZHANG = "张"


class ForceType(Enum):
    NAVAL = "舟师"
    FORTRESS = "坞堡"
    SUPPLY = "粮秣"


class SupplyStatus(Enum):
    FULL = "充足"
    LOW = "不足"
    CRITICAL = "告急"
    NONE = "断绝"


@dataclass
class ChessPiece(ABC):
    piece_id: str
    pos: Tuple[int, int]
    faction: Faction
    force_type: ForceType = field(init=False)
    name: str = ""
    morale: int = 100
    max_morale: int = 100
    supply: int = 100
    max_supply: int = 100
    movement_range: int = 3
    has_moved: bool = False
    
    @abstractmethod
    def get_display_char(self) -> str:
        pass
    
    @abstractmethod
    def can_traverse_terrain(self, terrain: str) -> bool:
        pass
    
    def get_supply_status(self) -> SupplyStatus:
        ratio = self.supply / self.max_supply if self.max_supply > 0 else 0
        if ratio >= 0.7:
            return SupplyStatus.FULL
        elif ratio >= 0.4:
            return SupplyStatus.LOW
        elif ratio > 0:
            return SupplyStatus.CRITICAL
        else:
            return SupplyStatus.NONE
    
    def consume_supply(self, amount: int) -> int:
        consumed = min(amount, self.supply)
        self.supply -= consumed
        if self.supply == 0:
            self.morale = max(0, self.morale - 20)
        elif self.supply < self.max_supply * 0.3:
            self.morale = max(0, self.morale - 5)
        return consumed
    
    def resupply(self, amount: int) -> int:
        added = min(amount, self.max_supply - self.supply)
        self.supply += added
        if self.supply >= self.max_supply * 0.7:
            self.morale = min(self.max_morale, self.morale + 10)
        return added
    
    def is_destroyed(self) -> bool:
        return self.morale <= 0 or (self.supply <= 0 and self.morale < 30)


@dataclass
class NavalForce(ChessPiece):
    ship_count: int = 10
    max_ships: int = 20
    crew_morale: int = 100
    
    def __post_init__(self):
        self.force_type = ForceType.NAVAL
        if not self.name:
            self.name = f"{self.faction.value}舟师"
    
    def get_display_char(self) -> str:
        return "舟"
    
    def can_traverse_terrain(self, terrain: str) -> bool:
        return terrain in ['river', 'lake', 'marsh', 'port']
    
    def get_movement_bonus(self, current_direction: Tuple[int, int], river_direction: str) -> int:
        downstream_bonus = {
            'east': (1, 0),
            'west': (-1, 0),
            'north': (0, 1),
            'south': (0, -1),
        }
        downstream = downstream_bonus.get(river_direction, (0, 0))
        if current_direction == downstream:
            return 1
        elif current_direction == (-downstream[0], -downstream[1]):
            return -1
        return 0


@dataclass
class Fortress(ChessPiece):
    garrison: int = 50
    wall_strength: int = 100
    max_wall_strength: int = 100
    is_connected_to_supply: bool = True
    
    def __post_init__(self):
        self.force_type = ForceType.FORTRESS
        self.movement_range = 0
        if not self.name:
            self.name = f"{self.faction.value}坞堡"
    
    def get_display_char(self) -> str:
        return "堡"
    
    def can_traverse_terrain(self, terrain: str) -> bool:
        return terrain in ['land', 'fortress', 'port', 'supply_depot']
    
    def repair_walls(self, materials: int) -> int:
        repaired = min(materials, self.max_wall_strength - self.wall_strength)
        self.wall_strength += repaired
        return repaired
    
    def take_damage(self, damage: int) -> int:
        actual_damage = damage
        if self.wall_strength > 0:
            wall_damage = min(damage, self.wall_strength)
            self.wall_strength -= wall_damage
            actual_damage = damage - wall_damage
        if actual_damage > 0:
            self.garrison = max(0, self.garrison - actual_damage // 2)
            self.morale = max(0, self.morale - actual_damage // 5)
        return damage
    
    def is_destroyed(self) -> bool:
        return self.garrison <= 0 or (self.morale <= 0 and self.supply <= 0)


@dataclass
class SupplyDepotPiece(ChessPiece):
    stockpile: int = 200
    max_stockpile: int = 400
    
    def __post_init__(self):
        self.force_type = ForceType.SUPPLY
        self.movement_range = 0
        if not self.name:
            self.name = f"{self.faction.value}粮秣"
    
    def get_display_char(self) -> str:
        return "粮"
    
    def can_traverse_terrain(self, terrain: str) -> bool:
        return terrain in ['land', 'supply_depot', 'port']
    
    def distribute_supplies(self, target: ChessPiece, amount: int) -> int:
        if self.stockpile < amount:
            amount = self.stockpile
        actual_added = target.resupply(amount)
        self.stockpile -= actual_added
        return actual_added
    
    def receive_supplies(self, amount: int) -> int:
        added = min(amount, self.max_stockpile - self.stockpile)
        self.stockpile += added
        return added
