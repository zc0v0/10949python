from enum import Enum, auto
from dataclasses import dataclass, field
from typing import Dict, List, Tuple, Optional, Set
from .chess_pieces import ChessPiece, Faction, ForceType, NavalForce, Fortress, SupplyDepotPiece


class TurnPhase(Enum):
    SUPPLY = "后勤阶段"
    MOVEMENT = "移动阶段"
    COMBAT = "战斗阶段"
    FLOOD = "汛期阶段"
    END = "回合结束"


@dataclass
class FactionState:
    faction: Faction
    name: str = ""
    resources: int = 1000
    supply_bases: List[Tuple[int, int]] = field(default_factory=list)
    controlled_territory: Set[Tuple[int, int]] = field(default_factory=set)
    active_pieces: List[str] = field(default_factory=list)
    is_active: bool = True
    supply_line_status: Dict[Tuple[int, int], bool] = field(default_factory=dict)
    
    def calculate_supply_efficiency(self) -> float:
        if not self.supply_bases:
            return 0.0
        connected_bases = sum(1 for connected in self.supply_line_status.values() if connected)
        return connected_bases / len(self.supply_bases) if self.supply_bases else 0.0
    
    def get_total_supply_income(self) -> int:
        base_income = len(self.controlled_territory) * 2
        for depot_pos in self.supply_bases:
            if self.supply_line_status.get(depot_pos, False):
                base_income += 20
        return base_income


@dataclass
class GameState:
    turn: int = 1
    current_faction: Faction = Faction.LIU
    phase: TurnPhase = TurnPhase.SUPPLY
    flood_level: int = 0
    max_flood_level: int = 3
    season: str = "夏"
    pieces: Dict[str, ChessPiece] = field(default_factory=dict)
    faction_states: Dict[Faction, FactionState] = field(default_factory=dict)
    dam_positions: Set[Tuple[int, int]] = field(default_factory=set)
    breached_dams: Set[Tuple[int, int]] = field(default_factory=set)
    blocked_routes: Set[Tuple[Tuple[int, int], Tuple[int, int]]] = field(default_factory=set)
    
    def get_piece_at(self, pos: Tuple[int, int]) -> Optional[ChessPiece]:
        for piece in self.pieces.values():
            if piece.pos == pos:
                return piece
        return None
    
    def get_pieces_by_faction(self, faction: Faction) -> List[ChessPiece]:
        return [p for p in self.pieces.values() if p.faction == faction]
    
    def get_faction_state(self, faction: Faction) -> Optional[FactionState]:
        return self.faction_states.get(faction)
    
    def advance_phase(self) -> TurnPhase:
        phases = list(TurnPhase)
        current_index = phases.index(self.phase)
        next_index = (current_index + 1) % len(phases)
        self.phase = phases[next_index]
        return self.phase
    
    def advance_faction(self) -> Faction:
        factions = [Faction.LIU, Faction.CAO, Faction.SUN, Faction.ZHANG]
        current_index = factions.index(self.current_faction)
        next_index = (current_index + 1) % len(factions)
        while next_index != current_index:
            next_faction = factions[next_index]
            if self.is_faction_active(next_faction):
                self.current_faction = next_faction
                return self.current_faction
            next_index = (next_index + 1) % len(factions)
        return self.current_faction
    
    def advance_turn(self) -> int:
        self.turn += 1
        self.phase = TurnPhase.SUPPLY
        self.current_faction = self.get_next_active_faction()
        return self.turn
    
    def is_faction_active(self, faction: Faction) -> bool:
        state = self.get_faction_state(faction)
        if not state:
            return False
        return state.is_active and len(self.get_pieces_by_faction(faction)) > 0
    
    def get_next_active_faction(self) -> Faction:
        factions = [Faction.LIU, Faction.CAO, Faction.SUN, Faction.ZHANG]
        for faction in factions:
            if self.is_faction_active(faction):
                return faction
        return self.current_faction
    
    def check_victory(self) -> Optional[Faction]:
        active_factions = [f for f in self.faction_states.keys() if self.is_faction_active(f)]
        if len(active_factions) == 1:
            return active_factions[0]
        return None
    
    def remove_piece(self, piece_id: str) -> bool:
        if piece_id in self.pieces:
            piece = self.pieces[piece_id]
            state = self.get_faction_state(piece.faction)
            if state and piece_id in state.active_pieces:
                state.active_pieces.remove(piece_id)
            del self.pieces[piece_id]
            return True
        return False
    
    def update_season(self):
        seasons = ["春", "夏", "秋", "冬"]
        turn_mod = (self.turn - 1) % 12
        if turn_mod < 3:
            self.season = "春"
        elif turn_mod < 6:
            self.season = "夏"
        elif turn_mod < 9:
            self.season = "秋"
        else:
            self.season = "冬"
    
    def get_flood_risk(self) -> float:
        if self.season == "夏":
            return 0.6
        elif self.season == "春":
            return 0.4
        elif self.season == "秋":
            return 0.3
        else:
            return 0.1
