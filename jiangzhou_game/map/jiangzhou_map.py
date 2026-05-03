from typing import Dict, List, Tuple, Optional, Set
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from jiangzhou_game.models.geo_data import JiangzhouMapData
from jiangzhou_game.models.chess_pieces import Faction, NavalForce, Fortress, SupplyDepotPiece
from jiangzhou_game.models.game_state import GameState, FactionState


class JiangzhouMap:
    def __init__(self):
        self.map_data = JiangzhouMapData()
        self.width = JiangzhouMapData.MAP_WIDTH
        self.height = JiangzhouMapData.MAP_HEIGHT
    
    def get_terrain_at(self, x: int, y: int) -> str:
        pos = (x, y)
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
    
    def is_navigable(self, x: int, y: int) -> bool:
        terrain = self.get_terrain_at(x, y)
        return terrain in ['river', 'lake', 'marsh', 'port']
    
    def is_water(self, x: int, y: int) -> bool:
        terrain = self.get_terrain_at(x, y)
        return terrain in ['river', 'lake']
    
    def get_region_name(self, x: int, y: int) -> Optional[str]:
        return JiangzhouMapData.REGION_NAMES.get((x, y))


def create_jiangzhou_map() -> JiangzhouMap:
    return JiangzhouMap()


def generate_initial_positions() -> Dict[str, Tuple]:
    positions = {}
    
    positions['liu_naval_1'] = {'type': 'naval', 'pos': (8, 7), 'faction': Faction.LIU, 'name': '刘军舟师1'}
    positions['liu_naval_2'] = {'type': 'naval', 'pos': (10, 7), 'faction': Faction.LIU, 'name': '刘军舟师2'}
    positions['liu_fortress'] = {'type': 'fortress', 'pos': (12, 6), 'faction': Faction.LIU, 'name': '江州坞堡'}
    positions['liu_supply'] = {'type': 'supply', 'pos': (10, 7), 'faction': Faction.LIU, 'name': '江州粮秣'}
    
    positions['cao_naval_1'] = {'type': 'naval', 'pos': (3, 7), 'faction': Faction.CAO, 'name': '曹军舟师1'}
    positions['cao_naval_2'] = {'type': 'naval', 'pos': (5, 7), 'faction': Faction.CAO, 'name': '曹军舟师2'}
    positions['cao_fortress'] = {'type': 'fortress', 'pos': (0, 7), 'faction': Faction.CAO, 'name': '白帝坞堡'}
    positions['cao_supply'] = {'type': 'supply', 'pos': (5, 7), 'faction': Faction.CAO, 'name': '忠州粮秣'}
    
    positions['sun_naval_1'] = {'type': 'naval', 'pos': (18, 7), 'faction': Faction.SUN, 'name': '孙军舟师1'}
    positions['sun_naval_2'] = {'type': 'naval', 'pos': (21, 7), 'faction': Faction.SUN, 'name': '孙军舟师2'}
    positions['sun_fortress'] = {'type': 'fortress', 'pos': (18, 7), 'faction': Faction.SUN, 'name': '涪陵坞堡'}
    positions['sun_supply'] = {'type': 'supply', 'pos': (16, 7), 'faction': Faction.SUN, 'name': '长寿粮秣'}
    
    positions['zhang_fortress'] = {'type': 'fortress', 'pos': (8, 10), 'faction': Faction.ZHANG, 'name': '合川坞堡'}
    positions['zhang_naval'] = {'type': 'naval', 'pos': (12, 10), 'faction': Faction.ZHANG, 'name': '张军舟师'}
    positions['zhang_supply'] = {'type': 'supply', 'pos': (12, 11), 'faction': Faction.ZHANG, 'name': '渠州粮秣'}
    
    return positions


def initialize_game_state() -> GameState:
    game_state = GameState()
    
    map_data = JiangzhouMapData()
    positions = generate_initial_positions()
    
    piece_counter = 1
    for pid, data in positions.items():
        if data['type'] == 'naval':
            piece = NavalForce(
                piece_id=pid,
                pos=data['pos'],
                faction=data['faction'],
                name=data.get('name', ''),
                ship_count=12
            )
        elif data['type'] == 'fortress':
            piece = Fortress(
                piece_id=pid,
                pos=data['pos'],
                faction=data['faction'],
                name=data.get('name', ''),
                garrison=60
            )
        elif data['type'] == 'supply':
            piece = SupplyDepotPiece(
                piece_id=pid,
                pos=data['pos'],
                faction=data['faction'],
                name=data.get('name', ''),
                stockpile=150
            )
        else:
            continue
        
        game_state.pieces[pid] = piece
        piece_counter += 1
    
    factions = [Faction.LIU, Faction.CAO, Faction.SUN, Faction.ZHANG]
    supply_bases_map = {
        Faction.LIU: [(10, 7)],
        Faction.CAO: [(5, 7)],
        Faction.SUN: [(16, 7)],
        Faction.ZHANG: [(12, 11)],
    }
    
    for faction in factions:
        faction_state = FactionState(
            faction=faction,
            name=f"{faction.value}军",
            resources=800,
            supply_bases=supply_bases_map.get(faction, [])
        )
        
        for base_pos in faction_state.supply_bases:
            faction_state.supply_line_status[base_pos] = True
        
        for piece in game_state.pieces.values():
            if piece.faction == faction:
                faction_state.active_pieces.append(piece.piece_id)
                faction_state.controlled_territory.add(piece.pos)
        
        game_state.faction_states[faction] = faction_state
    
    game_state.dam_positions = map_data.get_dam_positions()
    
    game_state.update_season()
    
    return game_state
