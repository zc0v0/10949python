from .models.geo_data import MapTile, MapTerrain, RiverSegment, SupplyDepot, JiangzhouMapData
from .models.chess_pieces import ChessPiece, ForceType, Faction, NavalForce, Fortress, SupplyDepotPiece
from .models.game_state import GameState, TurnPhase, FactionState

from .map.jiangzhou_map import JiangzhouMap, create_jiangzhou_map, generate_initial_positions, initialize_game_state

from .rules.game_rules import (
    MovementCalculator, FloodController, SupplySystem,
    CombatSystem, GameEngine, MoveResult, SupplyStatus
)

from .commands.orders import (
    Order, OrderType, MoveOrder, AttackOrder, BreachOrder,
    FortifyOrder, OrderParser, OrderResult
)

from .ai.ai_player import AIPlayer, SimpleAI, AggressiveAI, DefensiveAI, AIController

from .gui.interface import GameGUI, run_gui

__version__ = "1.1.0"
__all__ = [
    'MapTile', 'MapTerrain', 'RiverSegment', 'SupplyDepot', 'JiangzhouMapData',
    'ChessPiece', 'ForceType', 'Faction', 'NavalForce', 'Fortress', 'SupplyDepotPiece',
    'GameState', 'TurnPhase', 'FactionState',
    'JiangzhouMap', 'create_jiangzhou_map', 'generate_initial_positions', 'initialize_game_state',
    'MovementCalculator', 'FloodController', 'SupplySystem',
    'CombatSystem', 'GameEngine', 'MoveResult', 'SupplyStatus',
    'Order', 'OrderType', 'MoveOrder', 'AttackOrder', 'BreachOrder',
    'FortifyOrder', 'OrderParser', 'OrderResult',
    'AIPlayer', 'SimpleAI', 'AggressiveAI', 'DefensiveAI', 'AIController',
    'GameGUI', 'run_gui'
]
