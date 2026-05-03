from abc import ABC, abstractmethod
from typing import Dict, List, Tuple, Optional, Any
from dataclasses import dataclass
import sys
import os
import random

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from jiangzhou_game.models.geo_data import JiangzhouMapData
from jiangzhou_game.models.chess_pieces import ChessPiece, Faction, NavalForce, Fortress, SupplyDepotPiece
from jiangzhou_game.models.game_state import GameState
from jiangzhou_game.rules.game_rules import GameEngine, SupplyStatus


@dataclass
class AIAction:
    action_type: str
    piece_id: str
    target_pos: Optional[Tuple[int, int]] = None
    target_piece_id: Optional[str] = None
    priority: int = 0


class AIPlayer(ABC):
    def __init__(self, faction: Faction, game_engine: GameEngine):
        self.faction = faction
        self.game_engine = game_engine
        self.game_state = game_engine.game_state
        self.map_data = game_engine.map_data
    
    @abstractmethod
    def generate_actions(self) -> List[AIAction]:
        pass
    
    def get_pieces(self) -> List[ChessPiece]:
        return [p for p in self.game_state.pieces.values() 
                if p.faction == self.faction and not p.has_moved]
    
    def get_navals(self) -> List[NavalForce]:
        return [p for p in self.get_pieces() if isinstance(p, NavalForce)]
    
    def get_fortresses(self) -> List[Fortress]:
        return [p for p in self.get_pieces() if isinstance(p, Fortress)]
    
    def get_supplies(self) -> List[SupplyDepotPiece]:
        return [p for p in self.get_pieces() if isinstance(p, SupplyDepotPiece)]
    
    def get_enemies(self) -> List[ChessPiece]:
        return [p for p in self.game_state.pieces.values() 
                if p.faction != self.faction]
    
    def get_distance(self, pos1: Tuple[int, int], pos2: Tuple[int, int]) -> int:
        dx = abs(pos1[0] - pos2[0])
        dy = abs(pos1[1] - pos2[1])
        return max(dx, dy)
    
    def get_nearest_enemy(self, piece: ChessPiece) -> Optional[Tuple[ChessPiece, int]]:
        enemies = self.get_enemies()
        if not enemies:
            return None
        
        nearest = None
        min_dist = 999
        
        for enemy in enemies:
            dist = self.get_distance(piece.pos, enemy.pos)
            if dist < min_dist:
                min_dist = dist
                nearest = enemy
        
        return (nearest, min_dist) if nearest else None


class SimpleAI(AIPlayer):
    def __init__(self, faction: Faction, game_engine: GameEngine):
        super().__init__(faction, game_engine)
        self.aggression_level = 0.5
    
    def generate_actions(self) -> List[AIAction]:
        actions = []
        
        for piece in self.get_navals():
            action = self._plan_naval_move(piece)
            if action:
                actions.append(action)
        
        for piece in self.get_fortresses():
            action = self._plan_fortress_action(piece)
            if action:
                actions.append(action)
        
        actions.sort(key=lambda a: -a.priority)
        
        return actions
    
    def _plan_naval_move(self, piece: NavalForce) -> Optional[AIAction]:
        valid_moves = self.game_engine.get_valid_moves(piece.piece_id)
        if not valid_moves:
            return None
        
        nearest_enemy_info = self.get_nearest_enemy(piece)
        
        if nearest_enemy_info:
            enemy, dist = nearest_enemy_info
            
            if dist <= 2:
                return AIAction(
                    action_type='attack',
                    piece_id=piece.piece_id,
                    target_pos=enemy.pos,
                    priority=100
                )
            
            best_move = None
            min_dist_to_enemy = dist
            
            for move_pos in valid_moves:
                new_dist = self.get_distance(move_pos, enemy.pos)
                if new_dist < min_dist_to_enemy:
                    min_dist_to_enemy = new_dist
                    best_move = move_pos
            
            if best_move:
                return AIAction(
                    action_type='move',
                    piece_id=piece.piece_id,
                    target_pos=best_move,
                    priority=80
                )
        
        if valid_moves and random.random() < self.aggression_level:
            random_move = random.choice(valid_moves)
            return AIAction(
                action_type='move',
                piece_id=piece.piece_id,
                target_pos=random_move,
                priority=30
            )
        
        return None
    
    def _plan_fortress_action(self, piece: Fortress) -> Optional[AIAction]:
        nearest_enemy_info = self.get_nearest_enemy(piece)
        
        if nearest_enemy_info:
            enemy, dist = nearest_enemy_info
            if dist <= 3:
                return AIAction(
                    action_type='attack',
                    piece_id=piece.piece_id,
                    target_pos=enemy.pos,
                    priority=90
                )
        
        if piece.wall_strength < piece.max_wall_strength * 0.7:
            return AIAction(
                action_type='fortify',
                piece_id=piece.piece_id,
                priority=50
            )
        
        return None


class AggressiveAI(SimpleAI):
    def __init__(self, faction: Faction, game_engine: GameEngine):
        super().__init__(faction, game_engine)
        self.aggression_level = 0.85
    
    def _plan_naval_move(self, piece: NavalForce) -> Optional[AIAction]:
        valid_moves = self.game_engine.get_valid_moves(piece.piece_id)
        if not valid_moves:
            return None
        
        nearest_enemy_info = self.get_nearest_enemy(piece)
        
        if nearest_enemy_info:
            enemy, dist = nearest_enemy_info
            
            if dist <= 2:
                return AIAction(
                    action_type='attack',
                    piece_id=piece.piece_id,
                    target_pos=enemy.pos,
                    priority=100
                )
            
            best_move = None
            min_dist_to_enemy = dist
            
            for move_pos in valid_moves:
                new_dist = self.get_distance(move_pos, enemy.pos)
                if new_dist < min_dist_to_enemy:
                    min_dist_to_enemy = new_dist
                    best_move = move_pos
            
            if best_move:
                return AIAction(
                    action_type='move',
                    piece_id=piece.piece_id,
                    target_pos=best_move,
                    priority=90
                )
        
        if valid_moves:
            center_pos = (JiangzhouMapData.MAP_WIDTH // 2, JiangzhouMapData.MAP_HEIGHT // 2)
            best_move = None
            min_dist_to_center = self.get_distance(piece.pos, center_pos)
            
            for move_pos in valid_moves:
                new_dist = self.get_distance(move_pos, center_pos)
                if new_dist < min_dist_to_center:
                    min_dist_to_center = new_dist
                    best_move = move_pos
            
            if best_move:
                return AIAction(
                    action_type='move',
                    piece_id=piece.piece_id,
                    target_pos=best_move,
                    priority=60
                )
        
        return None


class DefensiveAI(SimpleAI):
    def __init__(self, faction: Faction, game_engine: GameEngine):
        super().__init__(faction, game_engine)
        self.aggression_level = 0.3
    
    def _plan_naval_move(self, piece: NavalForce) -> Optional[AIAction]:
        nearest_enemy_info = self.get_nearest_enemy(piece)
        
        if nearest_enemy_info:
            enemy, dist = nearest_enemy_info
            if dist <= 2:
                return AIAction(
                    action_type='attack',
                    piece_id=piece.piece_id,
                    target_pos=enemy.pos,
                    priority=100
                )
        
        valid_moves = self.game_engine.get_valid_moves(piece.piece_id)
        if not valid_moves:
            return None
        
        supply_bases = []
        for depot in self.get_supplies():
            supply_bases.append(depot.pos)
        
        for fortress in self.get_fortresses():
            supply_bases.append(fortress.pos)
        
        if supply_bases:
            nearest_base = min(supply_bases, 
                              key=lambda pos: self.get_distance(piece.pos, pos))
            
            current_dist = self.get_distance(piece.pos, nearest_base)
            
            if current_dist > 3:
                best_move = None
                min_dist = current_dist
                
                for move_pos in valid_moves:
                    new_dist = self.get_distance(move_pos, nearest_base)
                    if new_dist < min_dist:
                        min_dist = new_dist
                        best_move = move_pos
                
                if best_move:
                    return AIAction(
                        action_type='move',
                        piece_id=piece.piece_id,
                        target_pos=best_move,
                        priority=70
                    )
        
        return None


class AIController:
    def __init__(self, game_engine: GameEngine):
        self.game_engine = game_engine
        self.game_state = game_engine.game_state
        
        self.ai_players: Dict[Faction, AIPlayer] = {}
        
        for faction in [Faction.CAO, Faction.SUN, Faction.ZHANG]:
            if faction == Faction.CAO:
                self.ai_players[faction] = AggressiveAI(faction, game_engine)
            elif faction == Faction.SUN:
                self.ai_players[faction] = SimpleAI(faction, game_engine)
            else:
                self.ai_players[faction] = DefensiveAI(faction, game_engine)
    
    def run_ai_turn(self, faction: Faction) -> List[str]:
        reports = []
        
        ai_player = self.ai_players.get(faction)
        if not ai_player:
            return reports
        
        reports.append(f"--- {faction.value}军行动 ---")
        
        actions = ai_player.generate_actions()
        
        action_count = 0
        for action in actions:
            if action_count >= 5:
                break
            
            if action.action_type == 'move':
                success, message = self.game_engine.execute_move(
                    action.piece_id,
                    action.target_pos
                )
                if success:
                    reports.append(f"  {message}")
                    action_count += 1
            
            elif action.action_type == 'attack':
                success, message = self.game_engine.execute_move(
                    action.piece_id,
                    action.target_pos
                )
                if success:
                    reports.append(f"  {message}")
                    action_count += 1
            
            elif action.action_type == 'fortify':
                piece = self.game_state.pieces.get(action.piece_id)
                if piece and hasattr(piece, 'repair_walls'):
                    piece.repair_walls(20)
                    reports.append(f"  {piece.name}加固了防御")
                    action_count += 1
        
        if action_count == 0:
            reports.append("  (无行动)")
        
        return reports
    
    def is_ai_faction(self, faction: Faction) -> bool:
        return faction in self.ai_players
