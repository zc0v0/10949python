from enum import Enum, auto
from dataclasses import dataclass, field
from typing import Dict, List, Tuple, Optional, Set, Deque
from collections import deque
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from jiangzhou_game.models.geo_data import MapTile, MapTerrain, RiverSegment, JiangzhouMapData
from jiangzhou_game.models.chess_pieces import ChessPiece, Faction, ForceType, NavalForce, Fortress, SupplyDepotPiece, SupplyStatus
from jiangzhou_game.models.game_state import GameState, TurnPhase, FactionState


class MoveResult(Enum):
    SUCCESS = "移动成功"
    BLOCKED = "路径受阻"
    OUT_OF_RANGE = "超出移动范围"
    INVALID_TERRAIN = "地形不可通行"
    OCCUPIED = "位置已被占据"
    FLOOD_BLOCKED = "洪水阻挡"
    SUPPLY_LOW = "补给不足"
    BLOCKED_ROUTE = "粮道被截断"


class SupplyStatus(Enum):
    CONNECTED = "粮道畅通"
    PARTIALLY_CONNECTED = "粮道部分中断"
    DISCONNECTED = "粮道完全断绝"
    CRITICAL = "补给告急"


@dataclass
class MovementCalculator:
    game_state: GameState
    map_data: JiangzhouMapData
    
    def get_valid_moves(self, piece: ChessPiece) -> List[Tuple[int, int]]:
        if piece.movement_range <= 0:
            return []
        if piece.has_moved:
            return []
        
        valid_positions = []
        visited = set()
        queue = deque([(piece.pos, 0)])
        visited.add(piece.pos)
        
        directions = [(0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (1, -1), (-1, 1), (-1, -1)]
        
        while queue:
            (x, y), cost = queue.popleft()
            
            if cost > 0:
                if self._is_valid_position(piece, (x, y)):
                    valid_positions.append((x, y))
            
            if cost >= piece.movement_range:
                continue
            
            for dx, dy in directions:
                nx, ny = x + dx, y + dy
                if (nx, ny) in visited:
                    continue
                if not self._is_within_bounds(nx, ny):
                    continue
                
                move_cost = self._calculate_move_cost(piece, (nx, ny))
                if move_cost is None:
                    continue
                
                total_cost = cost + move_cost
                if total_cost <= piece.movement_range:
                    visited.add((nx, ny))
                    queue.append(((nx, ny), total_cost))
        
        return valid_positions
    
    def _is_within_bounds(self, x: int, y: int) -> bool:
        return 0 <= x < JiangzhouMapData.MAP_WIDTH and 0 <= y < JiangzhouMapData.MAP_HEIGHT
    
    def _is_valid_position(self, piece: ChessPiece, pos: Tuple[int, int]) -> bool:
        terrain = self._get_terrain_type(pos)
        piece_type = piece.get_display_char()
        
        if piece_type == '舟':
            if terrain not in ['river', 'lake', 'marsh', 'port']:
                return False
        elif piece_type in ['堡', '粮']:
            if terrain not in ['land', 'fortress', 'port', 'supply_depot']:
                return False
        
        existing_piece = self.game_state.get_piece_at(pos)
        if existing_piece and existing_piece.faction != piece.faction:
            return True
        
        if existing_piece and existing_piece.faction == piece.faction:
            return False
        
        return True
    
    def _get_terrain_type(self, pos: Tuple[int, int]) -> str:
        x, y = pos
        rivers = self.map_data.get_river_positions()
        lakes = self.map_data.get_lake_positions()
        marshes = self.map_data.get_marsh_positions()
        hills = self.map_data.get_hill_positions()
        fortresses = self.map_data.get_fortress_positions()
        ports = self.map_data.get_port_positions()
        supply_depots = self.map_data.get_supply_depot_positions()
        dams = self.map_data.get_dam_positions()
        
        if pos in dams:
            return 'dam'
        if pos in lakes:
            return 'lake'
        if pos in rivers:
            return 'river'
        if pos in marshes:
            return 'marsh'
        if pos in hills:
            return 'hill'
        if pos in fortresses:
            return 'fortress'
        if pos in ports:
            return 'port'
        if pos in supply_depots:
            return 'supply_depot'
        return 'land'
    
    def _calculate_move_cost(self, piece: ChessPiece, pos: Tuple[int, int]) -> Optional[int]:
        terrain = self._get_terrain_type(pos)
        base_cost = 1
        
        if terrain == 'marsh':
            base_cost = 2
        if terrain == 'hill' or terrain == 'dam':
            return None
        
        is_flooded = self._is_flooded(pos)
        if is_flooded:
            flood_level = self.game_state.flood_level
            if piece.get_display_char() == '舟':
                base_cost = max(1, base_cost - flood_level)
            else:
                base_cost += flood_level * 2
        
        if piece.get_display_char() == '舟':
            current_bonus = self._get_current_bonus(piece.pos, pos)
            base_cost = max(1, base_cost - current_bonus)
        
        return base_cost
    
    def _is_flooded(self, pos: Tuple[int, int]) -> bool:
        if self.game_state.flood_level <= 0:
            return False
        terrain = self._get_terrain_type(pos)
        if terrain in ['river', 'lake', 'marsh']:
            return True
        x, y = pos
        rivers = self.map_data.get_river_positions()
        for rx, ry in rivers:
            if abs(x - rx) <= 1 and abs(y - ry) <= 1:
                if self.game_state.flood_level >= 2:
                    return True
        return False
    
    def _get_current_bonus(self, from_pos: Tuple[int, int], to_pos: Tuple[int, int]) -> int:
        dx = to_pos[0] - from_pos[0]
        dy = to_pos[1] - from_pos[1]
        
        if dx > 0:
            return 1
        elif dx < 0:
            return -1
        return 0
    
    def check_move(self, piece: ChessPiece, target_pos: Tuple[int, int]) -> MoveResult:
        valid_moves = self.get_valid_moves(piece)
        
        if target_pos not in valid_moves:
            if not self._is_within_bounds(*target_pos):
                return MoveResult.OUT_OF_RANGE
            
            terrain = self._get_terrain_type(target_pos)
            piece_type = piece.get_display_char()
            
            if piece_type == '舟' and terrain not in ['river', 'lake', 'marsh', 'port']:
                return MoveResult.INVALID_TERRAIN
            if piece_type in ['堡', '粮'] and terrain not in ['land', 'fortress', 'port', 'supply_depot']:
                return MoveResult.INVALID_TERRAIN
            
            existing = self.game_state.get_piece_at(target_pos)
            if existing and existing.faction == piece.faction:
                return MoveResult.OCCUPIED
            
            if self._is_flooded(target_pos) and piece_type != '舟':
                return MoveResult.FLOOD_BLOCKED
            
            return MoveResult.BLOCKED
        
        return MoveResult.SUCCESS


@dataclass
class FloodController:
    game_state: GameState
    map_data: JiangzhouMapData
    
    def update_flood_level(self):
        flood_risk = self.game_state.get_flood_risk()
        import random
        roll = random.random()
        
        if roll < flood_risk * 0.3:
            self.game_state.flood_level = min(self.game_state.flood_level + 1, self.game_state.max_flood_level)
        elif roll > 0.8 and self.game_state.flood_level > 0:
            self.game_state.flood_level = max(0, self.game_state.flood_level - 1)
        
        if self.game_state.season == "冬" and self.game_state.flood_level > 0:
            self.game_state.flood_level = max(0, self.game_state.flood_level - 1)
    
    def breach_dam(self, dam_pos: Tuple[int, int], faction: Faction) -> Tuple[bool, str]:
        if dam_pos not in self.map_data.get_dam_positions():
            return False, "此处无堤坝"
        
        if dam_pos in self.game_state.breached_dams:
            return False, "堤坝已决堤"
        
        enemy_piece = self.game_state.get_piece_at(dam_pos)
        if enemy_piece and enemy_piece.faction != faction:
            return False, "堤坝被敌方控制"
        
        self.game_state.breached_dams.add(dam_pos)
        self.game_state.flood_level = min(self.game_state.flood_level + 2, self.game_state.max_flood_level)
        
        return True, f"{faction.value}军决堤，洪水暴涨！"
    
    def get_flood_affected_positions(self) -> Set[Tuple[int, int]]:
        affected = set()
        rivers = self.map_data.get_river_positions()
        lakes = self.map_data.get_lake_positions()
        
        for pos in rivers:
            affected.add(pos)
        for pos in lakes:
            affected.add(pos)
        
        if self.game_state.flood_level >= 2:
            for rx, ry in list(affected):
                for dx in [-1, 0, 1]:
                    for dy in [-1, 0, 1]:
                        if dx == 0 and dy == 0:
                            continue
                        nx, ny = rx + dx, ry + dy
                        if 0 <= nx < JiangzhouMapData.MAP_WIDTH and 0 <= ny < JiangzhouMapData.MAP_HEIGHT:
                            terrain = self._get_terrain_type((nx, ny))
                            if terrain in ['land', 'marsh', 'port', 'supply_depot']:
                                affected.add((nx, ny))
        
        return affected
    
    def _get_terrain_type(self, pos: Tuple[int, int]) -> str:
        x, y = pos
        rivers = self.map_data.get_river_positions()
        lakes = self.map_data.get_lake_positions()
        marshes = self.map_data.get_marsh_positions()
        hills = self.map_data.get_hill_positions()
        fortresses = self.map_data.get_fortress_positions()
        ports = self.map_data.get_port_positions()
        supply_depots = self.map_data.get_supply_depot_positions()
        dams = self.map_data.get_dam_positions()
        
        if pos in dams:
            return 'dam'
        if pos in lakes:
            return 'lake'
        if pos in rivers:
            return 'river'
        if pos in marshes:
            return 'marsh'
        if pos in hills:
            return 'hill'
        if pos in fortresses:
            return 'fortress'
        if pos in ports:
            return 'port'
        if pos in supply_depots:
            return 'supply_depot'
        return 'land'
    
    def apply_flood_damage(self):
        affected_positions = self.get_flood_affected_positions()
        damage_reports = []
        
        for piece in list(self.game_state.pieces.values()):
            if piece.pos in affected_positions:
                if isinstance(piece, NavalForce):
                    pass
                elif isinstance(piece, Fortress):
                    wall_damage = self.game_state.flood_level * 10
                    piece.wall_strength = max(0, piece.wall_strength - wall_damage)
                    damage_reports.append(f"{piece.name}城墙受洪水侵蚀，强度-{wall_damage}")
                elif isinstance(piece, SupplyDepotPiece):
                    supply_loss = self.game_state.flood_level * 20
                    piece.stockpile = max(0, piece.stockpile - supply_loss)
                    damage_reports.append(f"{piece.name}粮草被洪水冲走，损失{supply_loss}")
        
        return damage_reports


@dataclass
class SupplySystem:
    game_state: GameState
    map_data: JiangzhouMapData
    
    def calculate_supply_status(self, faction: Faction) -> SupplyStatus:
        faction_state = self.game_state.get_faction_state(faction)
        if not faction_state:
            return SupplyStatus.DISCONNECTED
        
        supply_bases = faction_state.supply_bases
        if not supply_bases:
            return SupplyStatus.CRITICAL
        
        connected_count = 0
        for base_pos in supply_bases:
            if self._is_base_connected(base_pos, faction):
                connected_count += 1
        
        ratio = connected_count / len(supply_bases) if supply_bases else 0
        
        if ratio >= 0.8:
            return SupplyStatus.CONNECTED
        elif ratio >= 0.4:
            return SupplyStatus.PARTIALLY_CONNECTED
        elif ratio > 0:
            return SupplyStatus.DISCONNECTED
        else:
            return SupplyStatus.CRITICAL
    
    def _is_base_connected(self, base_pos: Tuple[int, int], faction: Faction) -> bool:
        visited = set()
        queue = deque([base_pos])
        visited.add(base_pos)
        
        supply_routes = self.map_data.get_supply_routes()
        
        while queue:
            current = queue.popleft()
            piece = self.game_state.get_piece_at(current)
            if piece and piece.faction == faction:
                return True
            
            if current in supply_routes:
                for neighbor in supply_routes[current]:
                    if neighbor not in visited:
                        if self._is_route_clear(current, neighbor):
                            visited.add(neighbor)
                            queue.append(neighbor)
        
        return False
    
    def _is_route_clear(self, from_pos: Tuple[int, int], to_pos: Tuple[int, int]) -> bool:
        route = (from_pos, to_pos)
        reverse_route = (to_pos, from_pos)
        return route not in self.game_state.blocked_routes and reverse_route not in self.game_state.blocked_routes
    
    def block_supply_route(self, from_pos: Tuple[int, int], to_pos: Tuple[int, int], faction: Faction) -> bool:
        supply_routes = self.map_data.get_supply_routes()
        if from_pos in supply_routes and to_pos in supply_routes[from_pos]:
            self.game_state.blocked_routes.add((from_pos, to_pos))
            self.game_state.blocked_routes.add((to_pos, from_pos))
            return True
        return False
    
    def unblock_supply_route(self, from_pos: Tuple[int, int], to_pos: Tuple[int, int]) -> bool:
        route1 = (from_pos, to_pos)
        route2 = (to_pos, from_pos)
        if route1 in self.game_state.blocked_routes:
            self.game_state.blocked_routes.remove(route1)
        if route2 in self.game_state.blocked_routes:
            self.game_state.blocked_routes.remove(route2)
        return True
    
    def resupply_pieces(self, faction: Faction) -> List[str]:
        reports = []
        faction_state = self.game_state.get_faction_state(faction)
        if not faction_state:
            return reports
        
        supply_bases = [self.game_state.get_piece_at(pos) for pos in faction_state.supply_bases]
        supply_bases = [p for p in supply_bases if isinstance(p, SupplyDepotPiece)]
        
        pieces = self.game_state.get_pieces_by_faction(faction)
        
        for piece in pieces:
            if isinstance(piece, SupplyDepotPiece):
                continue
            
            for base in supply_bases:
                if self._can_supply(base, piece):
                    supply_amount = min(50, base.stockpile, piece.max_supply - piece.supply)
                    if supply_amount > 0:
                        base.stockpile -= supply_amount
                        piece.resupply(supply_amount)
                        reports.append(f"{base.name}向{piece.name}补给{supply_amount}单位粮草")
        
        for base in supply_bases:
            if self._is_base_connected(base.pos, faction):
                resupply_amount = 20
                base.receive_supplies(resupply_amount)
                reports.append(f"{base.name}收到后方补给{resupply_amount}单位")
        
        return reports
    
    def _can_supply(self, base: SupplyDepotPiece, target: ChessPiece) -> bool:
        if base.stockpile <= 0:
            return False
        
        dx = abs(base.pos[0] - target.pos[0])
        dy = abs(base.pos[1] - target.pos[1])
        
        if max(dx, dy) <= 2:
            return True
        
        return self._has_supply_route(base.pos, target.pos)
    
    def _has_supply_route(self, from_pos: Tuple[int, int], to_pos: Tuple[int, int]) -> bool:
        supply_routes = self.map_data.get_supply_routes()
        visited = set()
        queue = deque([from_pos])
        visited.add(from_pos)
        
        while queue:
            current = queue.popleft()
            if current == to_pos:
                return True
            if current in supply_routes:
                for neighbor in supply_routes[current]:
                    if neighbor not in visited and self._is_route_clear(current, neighbor):
                        visited.add(neighbor)
                        queue.append(neighbor)
        
        return False
    
    def consume_supplies_for_turn(self, faction: Faction) -> List[str]:
        reports = []
        pieces = self.game_state.get_pieces_by_faction(faction)
        
        for piece in pieces:
            if isinstance(piece, SupplyDepotPiece):
                continue
            
            consumption = self._calculate_consumption(piece)
            actual_consumed = piece.consume_supply(consumption)
            
            if actual_consumed < consumption:
                reports.append(f"{piece.name}粮草不足，士气下降")
            else:
                reports.append(f"{piece.name}消耗{actual_consumed}单位粮草")
        
        return reports
    
    def _calculate_consumption(self, piece: ChessPiece) -> int:
        if isinstance(piece, NavalForce):
            return 10
        elif isinstance(piece, Fortress):
            return 15
        else:
            return 5


@dataclass
class CombatSystem:
    game_state: GameState
    map_data: JiangzhouMapData
    
    def can_attack(self, attacker: ChessPiece, target: ChessPiece) -> Tuple[bool, str]:
        if attacker.faction == target.faction:
            return False, "不能攻击友军"
        
        dx = abs(attacker.pos[0] - target.pos[0])
        dy = abs(attacker.pos[1] - target.pos[1])
        
        if isinstance(attacker, NavalForce):
            if max(dx, dy) > 2:
                return False, "超出攻击范围"
        elif isinstance(attacker, Fortress):
            if max(dx, dy) > 3:
                return False, "超出攻击范围"
        else:
            if max(dx, dy) > 1:
                return False, "超出攻击范围"
        
        return True, "可以攻击"
    
    def execute_attack(self, attacker: ChessPiece, target: ChessPiece) -> Tuple[bool, str]:
        can_attack, reason = self.can_attack(attacker, target)
        if not can_attack:
            return False, reason
        
        attack_power = self._calculate_attack_power(attacker)
        defense_power = self._calculate_defense_power(target)
        
        import random
        roll = random.randint(1, 100)
        
        if roll < 50:
            damage = max(10, attack_power - defense_power // 2)
        else:
            damage = max(5, (attack_power - defense_power) // 2)
        
        if isinstance(target, Fortress):
            target.take_damage(damage)
        else:
            target.morale = max(0, target.morale - damage // 2)
            target.supply = max(0, target.supply - damage // 3)
        
        report = f"{attacker.name}攻击{target.name}，造成{damage}点伤害"
        
        if target.is_destroyed():
            self.game_state.remove_piece(target.piece_id)
            report += f"。{target.name}被击溃！"
        
        return True, report
    
    def _calculate_attack_power(self, piece: ChessPiece) -> int:
        base = 50
        
        if isinstance(piece, NavalForce):
            base = 60 + piece.ship_count * 2
        elif isinstance(piece, Fortress):
            base = 80 + piece.garrison
        
        morale_modifier = (piece.morale - 50) / 100
        base = int(base * (1 + morale_modifier))
        
        supply_status = piece.get_supply_status()
        if supply_status == SupplyStatus.LOW:
            base = int(base * 0.8)
        elif supply_status in [SupplyStatus.CRITICAL, SupplyStatus.NONE]:
            base = int(base * 0.5)
        
        return max(10, base)
    
    def _calculate_defense_power(self, piece: ChessPiece) -> int:
        base = 30
        
        if isinstance(piece, Fortress):
            base = 100 + piece.wall_strength
        elif isinstance(piece, NavalForce):
            base = 40 + piece.ship_count
        
        terrain = self._get_terrain_type(piece.pos)
        if terrain == 'fortress':
            base += 30
        elif terrain in ['hill', 'marsh']:
            base += 10
        
        return base
    
    def _get_terrain_type(self, pos: Tuple[int, int]) -> str:
        x, y = pos
        rivers = self.map_data.get_river_positions()
        lakes = self.map_data.get_lake_positions()
        marshes = self.map_data.get_marsh_positions()
        hills = self.map_data.get_hill_positions()
        fortresses = self.map_data.get_fortress_positions()
        ports = self.map_data.get_port_positions()
        supply_depots = self.map_data.get_supply_depot_positions()
        dams = self.map_data.get_dam_positions()
        
        if pos in dams:
            return 'dam'
        if pos in lakes:
            return 'lake'
        if pos in rivers:
            return 'river'
        if pos in marshes:
            return 'marsh'
        if pos in hills:
            return 'hill'
        if pos in fortresses:
            return 'fortress'
        if pos in ports:
            return 'port'
        if pos in supply_depots:
            return 'supply_depot'
        return 'land'


@dataclass
class GameEngine:
    game_state: GameState
    map_data: JiangzhouMapData
    movement_calculator: MovementCalculator
    flood_controller: FloodController
    supply_system: SupplySystem
    combat_system: CombatSystem
    
    def __init__(self, game_state: GameState, map_data: JiangzhouMapData):
        self.game_state = game_state
        self.map_data = map_data
        self.movement_calculator = MovementCalculator(game_state, map_data)
        self.flood_controller = FloodController(game_state, map_data)
        self.supply_system = SupplySystem(game_state, map_data)
        self.combat_system = CombatSystem(game_state, map_data)
    
    def start_new_turn(self):
        self.game_state.update_season()
        self.flood_controller.update_flood_level()
        
        for faction in self.game_state.faction_states.keys():
            if self.game_state.is_faction_active(faction):
                self.process_supply_phase(faction)
    
    def process_supply_phase(self, faction: Faction) -> List[str]:
        reports = []
        
        resupply_reports = self.supply_system.resupply_pieces(faction)
        reports.extend(resupply_reports)
        
        consumption_reports = self.supply_system.consume_supplies_for_turn(faction)
        reports.extend(consumption_reports)
        
        return reports
    
    def process_flood_phase(self) -> List[str]:
        reports = []
        
        flood_reports = self.flood_controller.apply_flood_damage()
        reports.extend(flood_reports)
        
        if self.game_state.flood_level > 0:
            reports.append(f"当前洪水等级：{self.game_state.flood_level}")
        
        return reports
    
    def execute_move(self, piece_id: str, target_pos: Tuple[int, int]) -> Tuple[bool, str]:
        piece = self.game_state.pieces.get(piece_id)
        if not piece:
            return False, "棋子不存在"
        
        if piece.has_moved:
            return False, "该棋子本回合已移动"
        
        result = self.movement_calculator.check_move(piece, target_pos)
        
        if result != MoveResult.SUCCESS:
            enemy_piece = self.game_state.get_piece_at(target_pos)
            if enemy_piece and enemy_piece.faction != piece.faction:
                return self.combat_system.execute_attack(piece, enemy_piece)
            return False, result.value
        
        piece.pos = target_pos
        piece.has_moved = True
        
        return True, f"{piece.name}移动至{target_pos}"
    
    def execute_breach(self, dam_pos: Tuple[int, int], faction: Faction) -> Tuple[bool, str]:
        return self.flood_controller.breach_dam(dam_pos, faction)
    
    def end_turn(self):
        for piece in self.game_state.pieces.values():
            piece.has_moved = False
        
        for faction in list(self.game_state.faction_states.keys()):
            pieces = self.game_state.get_pieces_by_faction(faction)
            for piece in pieces:
                if piece.is_destroyed():
                    self.game_state.remove_piece(piece.piece_id)
        
        self.game_state.advance_turn()
        
        victory = self.game_state.check_victory()
        if victory:
            return True, f"{victory.value}军获得胜利！"
        
        return False, "回合结束"
    
    def get_valid_moves(self, piece_id: str) -> List[Tuple[int, int]]:
        piece = self.game_state.pieces.get(piece_id)
        if not piece:
            return []
        return self.movement_calculator.get_valid_moves(piece)
