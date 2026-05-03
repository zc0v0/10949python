from enum import Enum, auto
from dataclasses import dataclass, field
from typing import Dict, List, Tuple, Optional, Any
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from jiangzhou_game.models.chess_pieces import ChessPiece, Faction, NavalForce, Fortress, SupplyDepotPiece
from jiangzhou_game.models.game_state import GameState
from jiangzhou_game.rules.game_rules import GameEngine


class OrderType(Enum):
    MOVE = "移"
    ATTACK = "攻"
    BREACH = "决"
    FORTIFY = "守"
    SUPPLY = "粮"
    WAIT = "待"
    END = "终"


@dataclass
class OrderResult:
    success: bool
    message: str
    order_type: Optional[OrderType] = None
    affected_pieces: List[str] = field(default_factory=list)


@dataclass
class Order:
    order_type: OrderType
    piece_id: Optional[str] = None
    target_pos: Optional[Tuple[int, int]] = None
    target_piece_id: Optional[str] = None
    extra_params: Dict[str, Any] = field(default_factory=dict)
    
    def get_display_text(self) -> str:
        if self.order_type == OrderType.MOVE:
            return f"{self.order_type.value} - 移动至{self.target_pos}"
        elif self.order_type == OrderType.ATTACK:
            return f"{self.order_type.value} - 攻击位置{self.target_pos}"
        elif self.order_type == OrderType.BREACH:
            return f"{self.order_type.value} - 决堤于{self.target_pos}"
        elif self.order_type == OrderType.FORTIFY:
            return f"{self.order_type.value} - 加固防御"
        elif self.order_type == OrderType.SUPPLY:
            return f"{self.order_type.value} - 补给{self.target_piece_id}"
        elif self.order_type == OrderType.WAIT:
            return f"{self.order_type.value} - 待机"
        elif self.order_type == OrderType.END:
            return f"{self.order_type.value} - 结束回合"
        return "未知指令"


@dataclass
class MoveOrder(Order):
    from_pos: Tuple[int, int] = (0, 0)
    to_pos: Tuple[int, int] = (0, 0)
    
    def __post_init__(self):
        self.order_type = OrderType.MOVE


@dataclass
class AttackOrder(Order):
    attacker_id: str = ""
    target_pos: Tuple[int, int] = (0, 0)
    
    def __post_init__(self):
        self.order_type = OrderType.ATTACK


@dataclass
class BreachOrder(Order):
    dam_pos: Tuple[int, int] = (0, 0)
    
    def __post_init__(self):
        self.order_type = OrderType.BREACH


@dataclass
class FortifyOrder(Order):
    piece_id: str = ""
    materials: int = 0
    
    def __post_init__(self):
        self.order_type = OrderType.FORTIFY


class OrderParser:
    _COMMANDS = {
        '移': OrderType.MOVE,
        '移动': OrderType.MOVE,
        '攻': OrderType.ATTACK,
        '攻击': OrderType.ATTACK,
        '决': OrderType.BREACH,
        '决堤': OrderType.BREACH,
        '守': OrderType.FORTIFY,
        '防守': OrderType.FORTIFY,
        '粮': OrderType.SUPPLY,
        '补给': OrderType.SUPPLY,
        '待': OrderType.WAIT,
        '待机': OrderType.WAIT,
        '终': OrderType.END,
        '结束': OrderType.END,
        '过': OrderType.END,
    }
    
    def __init__(self, game_engine: GameEngine):
        self.game_engine = game_engine
        self.game_state = game_engine.game_state
        self.map_data = game_engine.map_data
    
    def parse(self, command_text: str, current_faction: Faction) -> Tuple[Optional[Order], str]:
        command_text = command_text.strip()
        if not command_text:
            return None, "空指令"
        
        cmd_type = self._detect_command_type(command_text)
        if not cmd_type:
            return None, f"无法识别指令: {command_text}\n可用指令: 移、攻、决、守、粮、待、终"
        
        if cmd_type == OrderType.END:
            return Order(order_type=OrderType.END), "结束回合"
        
        if cmd_type == OrderType.WAIT:
            return Order(order_type=OrderType.WAIT), "待机中"
        
        try:
            if cmd_type == OrderType.MOVE:
                return self._parse_move_command(command_text)
            elif cmd_type == OrderType.ATTACK:
                return self._parse_attack_command(command_text)
            elif cmd_type == OrderType.BREACH:
                return self._parse_breach_command(command_text)
            elif cmd_type == OrderType.FORTIFY:
                return self._parse_fortify_command(command_text)
            elif cmd_type == OrderType.SUPPLY:
                return self._parse_supply_command(command_text)
        except Exception as e:
            return None, f"指令解析错误: {str(e)}"
        
        return None, "指令解析失败"
    
    def _detect_command_type(self, text: str) -> Optional[OrderType]:
        text_lower = text.lower()
        for cmd, order_type in self._COMMANDS.items():
            if text_lower.startswith(cmd):
                return order_type
        return None
    
    def _parse_move_command(self, text: str) -> Tuple[Optional[Order], str]:
        parts = text.split()
        if len(parts) < 3:
            return None, "移动指令格式: 移 [棋子ID/位置] [目标位置]\n示例: 移 舟1 (12,7) 或 移 (10,7) (12,7)"
        
        from_ref = parts[1]
        to_ref = parts[2]
        
        from_pos = self._parse_position(from_ref)
        to_pos = self._parse_position(to_ref)
        
        if from_pos is None:
            piece = self._find_piece_by_id(from_ref)
            if piece:
                from_pos = piece.pos
            else:
                return None, f"无法解析起始位置: {from_ref}"
        
        if to_pos is None:
            return None, f"无法解析目标位置: {to_ref}"
        
        piece = self.game_state.get_piece_at(from_pos)
        if not piece:
            return None, f"位置{from_pos}无棋子"
        
        order = MoveOrder(
            order_type=OrderType.MOVE,
            piece_id=piece.piece_id,
            from_pos=from_pos,
            to_pos=to_pos,
            target_pos=to_pos
        )
        
        return order, f"移动指令: {piece.name}从{from_pos}前往{to_pos}"
    
    def _parse_attack_command(self, text: str) -> Tuple[Optional[Order], str]:
        parts = text.split()
        if len(parts) < 3:
            return None, "攻击指令格式: 攻 [攻击者位置/ID] [目标位置]\n示例: 攻 (10,7) (12,7)"
        
        attacker_ref = parts[1]
        target_ref = parts[2]
        
        attacker_pos = self._parse_position(attacker_ref)
        target_pos = self._parse_position(target_ref)
        
        if attacker_pos is None:
            piece = self._find_piece_by_id(attacker_ref)
            if piece:
                attacker_pos = piece.pos
            else:
                return None, f"无法解析攻击者位置: {attacker_ref}"
        
        if target_pos is None:
            return None, f"无法解析目标位置: {target_ref}"
        
        attacker = self.game_state.get_piece_at(attacker_pos)
        if not attacker:
            return None, f"位置{attacker_pos}无棋子"
        
        order = AttackOrder(
            order_type=OrderType.ATTACK,
            attacker_id=attacker.piece_id,
            target_pos=target_pos,
            piece_id=attacker.piece_id
        )
        
        return order, f"攻击指令: {attacker.name}攻击{target_pos}"
    
    def _parse_breach_command(self, text: str) -> Tuple[Optional[Order], str]:
        parts = text.split()
        if len(parts) < 2:
            return None, "决堤指令格式: 决 [堤坝位置]\n示例: 决 (11,8)"
        
        dam_ref = parts[1]
        dam_pos = self._parse_position(dam_ref)
        
        if dam_pos is None:
            return None, f"无法解析堤坝位置: {dam_ref}"
        
        order = BreachOrder(
            order_type=OrderType.BREACH,
            dam_pos=dam_pos,
            target_pos=dam_pos
        )
        
        return order, f"决堤指令: 于{dam_pos}决堤"
    
    def _parse_fortify_command(self, text: str) -> Tuple[Optional[Order], str]:
        parts = text.split()
        if len(parts) < 2:
            return None, "防守指令格式: 守 [位置/ID]\n示例: 守 (12,6)"
        
        target_ref = parts[1]
        target_pos = self._parse_position(target_ref)
        
        if target_pos is None:
            piece = self._find_piece_by_id(target_ref)
            if piece:
                target_pos = piece.pos
            else:
                return None, f"无法解析防守位置: {target_ref}"
        
        piece = self.game_state.get_piece_at(target_pos)
        if not piece:
            return None, f"位置{target_pos}无棋子"
        
        if not hasattr(piece, 'wall_strength'):
            return None, f"只有坞堡可以加固防御"
        
        order = FortifyOrder(
            order_type=OrderType.FORTIFY,
            piece_id=piece.piece_id,
            materials=20
        )
        
        return order, f"防守指令: {piece.name}加固防御"
    
    def _parse_supply_command(self, text: str) -> Tuple[Optional[Order], str]:
        parts = text.split()
        if len(parts) < 3:
            return None, "补给指令格式: 粮 [补给点位置] [目标位置]\n示例: 粮 (10,7) (8,7)"
        
        supply_ref = parts[1]
        target_ref = parts[2]
        
        supply_pos = self._parse_position(supply_ref)
        target_pos = self._parse_position(target_ref)
        
        if supply_pos is None:
            return None, f"无法解析补给点位置: {supply_ref}"
        
        if target_pos is None:
            target_piece = self._find_piece_by_id(target_ref)
            if target_piece:
                target_pos = target_piece.pos
            else:
                return None, f"无法解析目标位置: {target_ref}"
        
        supply_piece = self.game_state.get_piece_at(supply_pos)
        if not supply_piece:
            return None, f"位置{supply_pos}无补给点"
        
        order = Order(
            order_type=OrderType.SUPPLY,
            piece_id=supply_piece.piece_id,
            target_pos=target_pos
        )
        
        return order, f"补给指令: 从{supply_pos}补给{target_pos}"
    
    def _parse_position(self, text: str) -> Optional[Tuple[int, int]]:
        text = text.strip()
        if text.startswith('(') and text.endswith(')'):
            inner = text[1:-1]
            parts = inner.split(',')
            if len(parts) == 2:
                try:
                    x = int(parts[0].strip())
                    y = int(parts[1].strip())
                    return (x, y)
                except ValueError:
                    pass
        elif text.isdigit():
            pass
        return None
    
    def _find_piece_by_id(self, piece_id: str) -> Optional[ChessPiece]:
        for pid, piece in self.game_state.pieces.items():
            if pid.lower() == piece_id.lower():
                return piece
            if piece.name == piece_id:
                return piece
        return None
    
    def execute_order(self, order: Order, faction: Faction) -> OrderResult:
        if order.order_type == OrderType.MOVE:
            return self._execute_move(order, faction)
        elif order.order_type == OrderType.ATTACK:
            return self._execute_attack(order, faction)
        elif order.order_type == OrderType.BREACH:
            return self._execute_breach(order, faction)
        elif order.order_type == OrderType.FORTIFY:
            return self._execute_fortify(order, faction)
        elif order.order_type == OrderType.SUPPLY:
            return self._execute_supply(order, faction)
        elif order.order_type == OrderType.WAIT:
            return OrderResult(success=True, message="待机中", order_type=OrderType.WAIT)
        elif order.order_type == OrderType.END:
            return self._execute_end_turn(order, faction)
        
        return OrderResult(success=False, message="未知指令类型", order_type=order.order_type)
    
    def _execute_move(self, order: Order, faction: Faction) -> OrderResult:
        if not order.piece_id:
            return OrderResult(success=False, message="缺少棋子ID", order_type=OrderType.MOVE)
        
        piece = self.game_state.pieces.get(order.piece_id)
        if not piece:
            return OrderResult(success=False, message="棋子不存在", order_type=OrderType.MOVE)
        
        if piece.faction != faction:
            return OrderResult(success=False, message="不能移动敌方棋子", order_type=OrderType.MOVE)
        
        if not order.target_pos:
            return OrderResult(success=False, message="缺少目标位置", order_type=OrderType.MOVE)
        
        success, message = self.game_engine.execute_move(order.piece_id, order.target_pos)
        
        return OrderResult(
            success=success,
            message=message,
            order_type=OrderType.MOVE,
            affected_pieces=[order.piece_id] if success else []
        )
    
    def _execute_attack(self, order: Order, faction: Faction) -> OrderResult:
        if not order.piece_id:
            return OrderResult(success=False, message="缺少攻击者ID", order_type=OrderType.ATTACK)
        
        attacker = self.game_state.pieces.get(order.piece_id)
        if not attacker:
            return OrderResult(success=False, message="攻击者不存在", order_type=OrderType.ATTACK)
        
        if attacker.faction != faction:
            return OrderResult(success=False, message="不能指挥敌方棋子", order_type=OrderType.ATTACK)
        
        if not order.target_pos:
            return OrderResult(success=False, message="缺少目标位置", order_type=OrderType.ATTACK)
        
        target = self.game_state.get_piece_at(order.target_pos)
        if not target:
            return OrderResult(success=False, message="目标位置无棋子", order_type=OrderType.ATTACK)
        
        if target.faction == faction:
            return OrderResult(success=False, message="不能攻击友军", order_type=OrderType.ATTACK)
        
        success, message = self.game_engine.execute_move(order.piece_id, order.target_pos)
        
        return OrderResult(
            success=success,
            message=message,
            order_type=OrderType.ATTACK,
            affected_pieces=[order.piece_id, target.piece_id] if success else []
        )
    
    def _execute_breach(self, order: Order, faction: Faction) -> OrderResult:
        if not order.target_pos:
            return OrderResult(success=False, message="缺少堤坝位置", order_type=OrderType.BREACH)
        
        success, message = self.game_engine.execute_breach(order.target_pos, faction)
        
        return OrderResult(
            success=success,
            message=message,
            order_type=OrderType.BREACH
        )
    
    def _execute_fortify(self, order: Order, faction: Faction) -> OrderResult:
        if not order.piece_id:
            return OrderResult(success=False, message="缺少棋子ID", order_type=OrderType.FORTIFY)
        
        piece = self.game_state.pieces.get(order.piece_id)
        if not piece:
            return OrderResult(success=False, message="棋子不存在", order_type=OrderType.FORTIFY)
        
        if piece.faction != faction:
            return OrderResult(success=False, message="不能指挥敌方棋子", order_type=OrderType.FORTIFY)
        
        if not hasattr(piece, 'wall_strength') or not hasattr(piece, 'max_wall_strength'):
            return OrderResult(success=False, message="只有坞堡可以加固防御", order_type=OrderType.FORTIFY)
        
        materials = order.extra_params.get('materials', 20)
        piece.repair_walls(materials)
        
        return OrderResult(
            success=True,
            message=f"{piece.name}加固了防御，城墙强度+{min(materials, piece.max_wall_strength - piece.wall_strength + materials)}",
            order_type=OrderType.FORTIFY,
            affected_pieces=[order.piece_id]
        )
    
    def _execute_supply(self, order: Order, faction: Faction) -> OrderResult:
        if not order.piece_id:
            return OrderResult(success=False, message="缺少补给点ID", order_type=OrderType.SUPPLY)
        
        supply_piece = self.game_state.pieces.get(order.piece_id)
        if not supply_piece:
            return OrderResult(success=False, message="补给点不存在", order_type=OrderType.SUPPLY)
        
        if supply_piece.faction != faction:
            return OrderResult(success=False, message="不能使用敌方补给", order_type=OrderType.SUPPLY)
        
        if not order.target_pos:
            return OrderResult(success=False, message="缺少目标位置", order_type=OrderType.SUPPLY)
        
        target = self.game_state.get_piece_at(order.target_pos)
        if not target:
            return OrderResult(success=False, message="目标位置无棋子", order_type=OrderType.SUPPLY)
        
        if target.faction != faction:
            return OrderResult(success=False, message="不能补给敌方", order_type=OrderType.SUPPLY)
        
        if not hasattr(supply_piece, 'stockpile'):
            return OrderResult(success=False, message="该位置不是补给点", order_type=OrderType.SUPPLY)
        
        supply_amount = 50
        actual = supply_piece.distribute_supplies(target, supply_amount)
        
        return OrderResult(
            success=actual > 0,
            message=f"从{supply_piece.name}向{target.name}补给了{actual}单位粮草",
            order_type=OrderType.SUPPLY,
            affected_pieces=[order.piece_id, target.piece_id]
        )
    
    def _execute_end_turn(self, order: Order, faction: Faction) -> OrderResult:
        victory, message = self.game_engine.end_turn()
        
        return OrderResult(
            success=True,
            message=message,
            order_type=OrderType.END
        )
