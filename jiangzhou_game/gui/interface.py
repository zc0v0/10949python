import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
from typing import Dict, List, Tuple, Optional, Any
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from jiangzhou_game.models.geo_data import JiangzhouMapData
from jiangzhou_game.models.chess_pieces import ChessPiece, Faction, NavalForce, Fortress, SupplyDepotPiece
from jiangzhou_game.models.game_state import GameState, TurnPhase, FactionState
from jiangzhou_game.rules.game_rules import GameEngine, SupplyStatus
from jiangzhou_game.commands.orders import OrderParser, OrderResult, OrderType
from jiangzhou_game.ai.ai_player import AIController


class GameGUI:
    TILE_SIZE = 40
    MAP_WIDTH = JiangzhouMapData.MAP_WIDTH
    MAP_HEIGHT = JiangzhouMapData.MAP_HEIGHT
    
    FACTION_COLORS = {
        Faction.LIU: '#2E8B57',
        Faction.CAO: '#4169E1',
        Faction.SUN: '#DC143C',
        Faction.ZHANG: '#DAA520',
    }
    
    FACTION_NAMES = {
        Faction.LIU: "刘军",
        Faction.CAO: "曹军",
        Faction.SUN: "孙军",
        Faction.ZHANG: "张军",
    }
    
    TERRAIN_COLORS = {
        'land': '#D2B48C',
        'river': '#87CEEB',
        'lake': '#4682B4',
        'marsh': '#8FBC8F',
        'hill': '#A0522D',
        'fortress': '#696969',
        'port': '#48D1CC',
        'supply_depot': '#DEB887',
        'dam': '#8B4513',
    }
    
    FONT_NORMAL = ('Microsoft YaHei UI', 11)
    FONT_SMALL = ('Microsoft YaHei UI', 9)
    FONT_LARGE = ('Microsoft YaHei UI', 12)
    FONT_BOLD = ('Microsoft YaHei UI', 11, 'bold')
    FONT_TITLE = ('Microsoft YaHei UI', 14, 'bold')
    
    def __init__(self, game_engine: GameEngine):
        self.game_engine = game_engine
        self.game_state = game_engine.game_state
        self.map_data = game_engine.map_data
        self.order_parser = OrderParser(game_engine)
        self.ai_controller = AIController(game_engine)
        
        self.root = tk.Tk()
        self.root.title("江州地缘推演棋 v1.1")
        self.root.resizable(False, False)
        
        self.selected_piece: Optional[ChessPiece] = None
        self.valid_moves: List[Tuple[int, int]] = []
        self.command_history: List[str] = []
        self.current_command_index = -1
        self.is_running_ai = False
        
        self._create_menu()
        self._create_main_layout()
        
        self._update_map_display()
        self._update_game_info()
    
    def _create_menu(self):
        menubar = tk.Menu(self.root, font=self.FONT_SMALL)
        self.root.config(menu=menubar)
        
        game_menu = tk.Menu(menubar, tearoff=0, font=self.FONT_NORMAL)
        menubar.add_cascade(label="游戏", menu=game_menu)
        game_menu.add_command(label="新游戏", command=self._new_game)
        game_menu.add_separator()
        game_menu.add_command(label="退出", command=self.root.quit)
        
        help_menu = tk.Menu(menubar, tearoff=0, font=self.FONT_NORMAL)
        menubar.add_cascade(label="帮助", menu=help_menu)
        help_menu.add_command(label="指令说明", command=self._show_help)
        help_menu.add_command(label="关于", command=self._show_about)
    
    def _create_main_layout(self):
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        left_frame = ttk.Frame(main_frame)
        left_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        self._create_map_canvas(left_frame)
        
        right_frame = ttk.Frame(main_frame, width=350)
        right_frame.pack(side=tk.RIGHT, fill=tk.Y, padx=(10, 0))
        right_frame.pack_propagate(False)
        
        self._create_game_info_panel(right_frame)
        self._create_piece_info_panel(right_frame)
        self._create_command_panel(right_frame)
        self._create_log_panel(right_frame)
    
    def _create_map_canvas(self, parent):
        canvas_frame = ttk.LabelFrame(parent, text=" 江州战场 ", padding="5")
        canvas_frame.pack(fill=tk.BOTH, expand=True)
        
        canvas_width = self.MAP_WIDTH * self.TILE_SIZE
        canvas_height = self.MAP_HEIGHT * self.TILE_SIZE
        
        self.canvas = tk.Canvas(
            canvas_frame,
            width=canvas_width,
            height=canvas_height,
            bg='#D2B48C',
            scrollregion=(0, 0, canvas_width, canvas_height),
            highlightthickness=0
        )
        self.canvas.pack(fill=tk.BOTH, expand=True)
        
        self.canvas.bind('<Button-1>', self._on_canvas_click)
        self.canvas.bind('<Motion>', self._on_canvas_hover)
        
        self.map_tiles: Dict[Tuple[int, int], Any] = {}
        self.map_pieces: Dict[str, Any] = {}
        self.map_highlight: Dict[Tuple[int, int], Any] = {}
    
    def _create_game_info_panel(self, parent):
        info_frame = ttk.LabelFrame(parent, text=" 游戏状态 ", padding="10")
        info_frame.pack(fill=tk.X, pady=(0, 8))
        
        grid_frame = ttk.Frame(info_frame)
        grid_frame.pack(fill=tk.X)
        
        ttk.Label(grid_frame, text="回合:", font=self.FONT_NORMAL).grid(row=0, column=0, sticky=tk.W, padx=(0, 5))
        self.turn_label = ttk.Label(grid_frame, text="1", font=self.FONT_BOLD)
        self.turn_label.grid(row=0, column=1, sticky=tk.W)
        
        ttk.Label(grid_frame, text="季节:", font=self.FONT_NORMAL).grid(row=0, column=2, sticky=tk.W, padx=(15, 5))
        self.season_label = ttk.Label(grid_frame, text="夏", font=self.FONT_BOLD)
        self.season_label.grid(row=0, column=3, sticky=tk.W)
        
        ttk.Label(grid_frame, text="洪水:", font=self.FONT_NORMAL).grid(row=1, column=0, sticky=tk.W, padx=(0, 5), pady=(5, 0))
        self.flood_label = ttk.Label(grid_frame, text="0级", font=self.FONT_BOLD)
        self.flood_label.grid(row=1, column=1, sticky=tk.W, pady=(5, 0))
        
        ttk.Label(grid_frame, text="阶段:", font=self.FONT_NORMAL).grid(row=1, column=2, sticky=tk.W, padx=(15, 5), pady=(5, 0))
        self.phase_label = ttk.Label(grid_frame, text="后勤阶段", font=self.FONT_SMALL)
        self.phase_label.grid(row=1, column=3, sticky=tk.W, pady=(5, 0))
        
        faction_frame = ttk.Frame(info_frame)
        faction_frame.pack(fill=tk.X, pady=(10, 0))
        
        ttk.Label(faction_frame, text="当前势力: ", font=self.FONT_NORMAL).pack(side=tk.LEFT)
        self.current_faction_label = ttk.Label(faction_frame, text="刘军", font=self.FONT_TITLE)
        self.current_faction_label.pack(side=tk.LEFT)
    
    def _create_piece_info_panel(self, parent):
        piece_frame = ttk.LabelFrame(parent, text=" 棋子信息 ", padding="10")
        piece_frame.pack(fill=tk.X, pady=(0, 8))
        
        self.piece_info_text = scrolledtext.ScrolledText(
            piece_frame,
            height=6,
            width=38,
            font=self.FONT_NORMAL,
            wrap=tk.WORD
        )
        self.piece_info_text.pack(fill=tk.X)
        self.piece_info_text.insert(tk.END, "点击地图上的棋子或格子查看详情...")
        self.piece_info_text.config(state=tk.DISABLED)
    
    def _create_command_panel(self, parent):
        cmd_frame = ttk.LabelFrame(parent, text=" 军令输入 ", padding="10")
        cmd_frame.pack(fill=tk.X, pady=(0, 8))
        
        instructions_text = """指令格式:
  移 (位置) (目标)  - 移动棋子 (如: 移 (7,7) (10,7))
  攻 (位置) (目标)  - 攻击敌方
  决 (堤坝位置)     - 决堤阻水
  守 (位置)         - 加固防御
  终                - 结束回合"""
        
        instructions = ttk.Label(
            cmd_frame,
            text=instructions_text,
            font=self.FONT_SMALL,
            justify=tk.LEFT
        )
        instructions.pack(anchor=tk.W, pady=(0, 8))
        
        input_frame = ttk.Frame(cmd_frame)
        input_frame.pack(fill=tk.X)
        
        self.command_entry = ttk.Entry(input_frame, width=35, font=self.FONT_NORMAL)
        self.command_entry.pack(side=tk.LEFT, fill=tk.X, expand=True)
        self.command_entry.bind('<Return>', self._execute_command)
        self.command_entry.bind('<Up>', self._prev_command)
        self.command_entry.bind('<Down>', self._next_command)
        
        self.execute_btn = ttk.Button(
            input_frame,
            text="执行",
            command=self._execute_command,
            width=6
        )
        self.execute_btn.pack(side=tk.RIGHT, padx=(8, 0))
        
        btn_frame = ttk.Frame(cmd_frame)
        btn_frame.pack(fill=tk.X, pady=(10, 0))
        
        self.end_turn_btn = ttk.Button(
            btn_frame,
            text="结束回合",
            command=self._end_turn,
            width=12
        )
        self.end_turn_btn.pack(side=tk.LEFT, padx=(0, 5))
        
        self.clear_btn = ttk.Button(
            btn_frame,
            text="清除选择",
            command=self._clear_selection,
            width=10
        )
        self.clear_btn.pack(side=tk.LEFT, padx=(0, 5))
        
        self.quick_help_btn = ttk.Button(
            btn_frame,
            text="帮助",
            command=self._show_help,
            width=6
        )
        self.quick_help_btn.pack(side=tk.LEFT)
    
    def _create_log_panel(self, parent):
        log_frame = ttk.LabelFrame(parent, text=" 战报日志 ", padding="10")
        log_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 0))
        
        self.log_text = scrolledtext.ScrolledText(
            log_frame,
            height=12,
            width=38,
            font=self.FONT_SMALL,
            wrap=tk.WORD
        )
        self.log_text.pack(fill=tk.BOTH, expand=True)
        self._log_message("欢迎来到江州地缘推演棋！")
        self._log_message("")
        self._log_message("【提示】")
        self._log_message("1. 点击绿色高亮的棋子选中")
        self._log_message("2. 点击绿色虚线框移动")
        self._log_message("3. 或在输入框敲入指令")
        self._log_message("")
        self._log_message(f"当前势力: 刘军 (绿色)")
        self._log_message("请开始您的行动...")
    
    def _update_map_display(self):
        self.canvas.delete('all')
        self.map_tiles.clear()
        self.map_pieces.clear()
        self.map_highlight.clear()
        
        rivers = self.map_data.get_river_positions()
        lakes = self.map_data.get_lake_positions()
        marshes = self.map_data.get_marsh_positions()
        hills = self.map_data.get_hill_positions()
        fortresses = self.map_data.get_fortress_positions()
        ports = self.map_data.get_port_positions()
        supply_depots = self.map_data.get_supply_depot_positions()
        dams = self.map_data.get_dam_positions()
        
        region_names = JiangzhouMapData.REGION_NAMES
        
        for y in range(self.MAP_HEIGHT):
            for x in range(self.MAP_WIDTH):
                pos = (x, y)
                terrain = self._get_terrain_type(pos)
                color = self.TERRAIN_COLORS.get(terrain, '#D2B48C')
                
                if self.game_state.flood_level > 0:
                    if terrain in ['river', 'lake', 'marsh']:
                        color = '#5F9EA0'
                
                x1 = x * self.TILE_SIZE
                y1 = y * self.TILE_SIZE
                x2 = x1 + self.TILE_SIZE
                y2 = y1 + self.TILE_SIZE
                
                tile_id = self.canvas.create_rectangle(
                    x1, y1, x2, y2,
                    fill=color,
                    outline='#8B8B83',
                    tags=f"tile_{x}_{y}"
                )
                self.map_tiles[pos] = tile_id
                
                if pos in region_names:
                    cx = x1 + self.TILE_SIZE // 2
                    cy = y1 + self.TILE_SIZE // 2
                    name_text = region_names[pos][:2]
                    if len(region_names[pos]) > 2:
                        name_text = region_names[pos][:2]
                    
                    self.canvas.create_text(
                        cx, cy,
                        text=name_text,
                        font=('SimSun', 9, 'bold'),
                        fill='#2F4F4F',
                        tags=f"name_{x}_{y}"
                    )
        
        for piece in self.game_state.pieces.values():
            self._draw_piece(piece)
        
        self._draw_grid()
    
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
    
    def _draw_piece(self, piece: ChessPiece):
        x, y = piece.pos
        x1 = x * self.TILE_SIZE
        y1 = y * self.TILE_SIZE
        x2 = x1 + self.TILE_SIZE
        y2 = y1 + self.TILE_SIZE
        cx = (x1 + x2) // 2
        cy = (y1 + y2) // 2
        
        color = self.FACTION_COLORS.get(piece.faction, '#000000')
        
        bg_id = self.canvas.create_oval(
            x1 + 3, y1 + 3,
            x2 - 3, y2 - 3,
            fill=color,
            outline='white',
            width=2,
            tags=f"piece_{piece.piece_id}"
        )
        
        display_char = piece.get_display_char()
        text_id = self.canvas.create_text(
            cx, cy,
            text=display_char,
            font=('SimSun', 14, 'bold'),
            fill='white',
            tags=f"piece_text_{piece.piece_id}"
        )
        
        self.map_pieces[piece.piece_id] = (bg_id, text_id)
    
    def _draw_grid(self):
        for y in range(self.MAP_HEIGHT):
            for x in range(self.MAP_WIDTH):
                x1 = x * self.TILE_SIZE
                y1 = y * self.TILE_SIZE
                x2 = x1 + self.TILE_SIZE
                y2 = y1 + self.TILE_SIZE
                
                self.canvas.create_rectangle(
                    x1, y1, x2, y2,
                    outline='#6B6B6B',
                    tags="grid"
                )
    
    def _update_game_info(self):
        gs = self.game_state
        
        self.turn_label.config(text=f"{gs.turn}")
        self.phase_label.config(text=f"{gs.phase.value}")
        self.season_label.config(text=f"{gs.season}")
        self.flood_label.config(text=f"{gs.flood_level}级")
        
        faction_name = self.FACTION_NAMES.get(gs.current_faction, "未知")
        faction_color = self.FACTION_COLORS.get(gs.current_faction, '#000000')
        self.current_faction_label.config(
            text=faction_name,
            foreground=faction_color
        )
    
    def _on_canvas_click(self, event):
        x = event.x // self.TILE_SIZE
        y = event.y // self.TILE_SIZE
        
        if x < 0 or x >= self.MAP_WIDTH or y < 0 or y >= self.MAP_HEIGHT:
            return
        
        click_pos = (x, y)
        
        if click_pos in self.valid_moves and self.selected_piece:
            self._execute_move_to(click_pos)
            return
        
        piece = self.game_state.get_piece_at(click_pos)
        if piece:
            self._select_piece(piece)
        else:
            self._clear_selection()
            self._show_tile_info(click_pos)
    
    def _on_canvas_hover(self, event):
        pass
    
    def _select_piece(self, piece: ChessPiece):
        self._clear_highlight()
        
        self.selected_piece = piece
        
        if piece.faction == self.game_state.current_faction:
            self.valid_moves = self.game_engine.get_valid_moves(piece.piece_id)
            self._highlight_valid_moves()
        else:
            self.valid_moves = []
        
        self._show_piece_info(piece)
        
        self._highlight_piece(piece)
    
    def _highlight_piece(self, piece: ChessPiece):
        if piece.piece_id in self.map_pieces:
            bg_id, text_id = self.map_pieces[piece.piece_id]
            self.canvas.itemconfig(bg_id, outline='#FFFF00', width=4)
    
    def _highlight_valid_moves(self):
        for pos in self.valid_moves:
            x, y = pos
            x1 = x * self.TILE_SIZE
            y1 = y * self.TILE_SIZE
            x2 = x1 + self.TILE_SIZE
            y2 = y1 + self.TILE_SIZE
            
            highlight_id = self.canvas.create_rectangle(
                x1 + 3, y1 + 3,
                x2 - 3, y2 - 3,
                outline='#00FF00',
                width=3,
                dash=(5, 3),
                tags="highlight"
            )
            self.map_highlight[pos] = highlight_id
    
    def _clear_highlight(self):
        self.canvas.delete("highlight")
        self.map_highlight.clear()
        
        for piece_id, (bg_id, text_id) in self.map_pieces.items():
            self.canvas.itemconfig(bg_id, outline='white', width=2)
    
    def _clear_selection(self):
        self.selected_piece = None
        self.valid_moves = []
        self._clear_highlight()
        
        self.piece_info_text.config(state=tk.NORMAL)
        self.piece_info_text.delete(1.0, tk.END)
        self.piece_info_text.insert(tk.END, "点击地图上的棋子或格子查看详情...")
        self.piece_info_text.config(state=tk.DISABLED)
    
    def _execute_move_to(self, target_pos: Tuple[int, int]):
        if not self.selected_piece:
            return
        
        success, message = self.game_engine.execute_move(
            self.selected_piece.piece_id,
            target_pos
        )
        
        if success:
            self._log_message(message)
            self._update_map_display()
            self._update_game_info()
        else:
            self._log_message(f"行动失败: {message}")
        
        self._clear_selection()
    
    def _show_piece_info(self, piece: ChessPiece):
        self.piece_info_text.config(state=tk.NORMAL)
        self.piece_info_text.delete(1.0, tk.END)
        
        faction_name = self.FACTION_NAMES.get(piece.faction, "未知")
        supply_status = piece.get_supply_status()
        
        status_color = ""
        if supply_status.value == "充足":
            status_color = "充足"
        elif supply_status.value == "不足":
            status_color = "不足"
        elif supply_status.value == "告急":
            status_color = "告急"
        else:
            status_color = "断绝"
        
        info_lines = [
            f"【{piece.name}】",
            f"",
            f"势力: {faction_name}",
            f"位置: {piece.pos}",
            f"",
            f"士气: {piece.morale}/{piece.max_morale}",
            f"粮草: {piece.supply}/{piece.max_supply}",
            f"状态: {status_color}",
            f"",
        ]
        
        if isinstance(piece, NavalForce):
            info_lines.append(f"舰船: {piece.ship_count}/{piece.max_ships}")
        elif isinstance(piece, Fortress):
            info_lines.append(f"驻军: {piece.garrison}")
            info_lines.append(f"城墙: {piece.wall_strength}/{piece.max_wall_strength}")
        elif isinstance(piece, SupplyDepotPiece):
            info_lines.append(f"储备: {piece.stockpile}/{piece.max_stockpile}")
        
        if piece.has_moved:
            info_lines.append("")
            info_lines.append("(本回合已行动)")
        
        for line in info_lines:
            self.piece_info_text.insert(tk.END, line + "\n")
        
        self.piece_info_text.config(state=tk.DISABLED)
    
    def _show_tile_info(self, pos: Tuple[int, int]):
        terrain = self._get_terrain_type(pos)
        terrain_names = {
            'land': '陆地',
            'river': '河流',
            'lake': '湖泊',
            'marsh': '沼泽',
            'hill': '山地',
            'fortress': '要塞',
            'port': '港口',
            'supply_depot': '粮仓',
            'dam': '堤坝',
        }
        
        region_name = JiangzhouMapData.REGION_NAMES.get(pos, "")
        
        self.piece_info_text.config(state=tk.NORMAL)
        self.piece_info_text.delete(1.0, tk.END)
        
        info = [
            f"位置: {pos}",
            f"",
            f"地形: {terrain_names.get(terrain, '未知')}",
        ]
        
        if region_name:
            info.append(f"")
            info.append(f"地名: {region_name}")
        
        if terrain == 'dam':
            if pos in self.game_state.breached_dams:
                info.append(f"")
                info.append(f"状态: 已决堤")
            else:
                info.append(f"")
                info.append(f"状态: 完好")
        
        for line in info:
            self.piece_info_text.insert(tk.END, line + "\n")
        
        self.piece_info_text.config(state=tk.DISABLED)
    
    def _execute_command(self, event=None):
        command_text = self.command_entry.get().strip()
        if not command_text:
            return
        
        self.command_history.append(command_text)
        self.current_command_index = len(self.command_history)
        
        self._log_message(f"> {command_text}")
        
        order, parse_msg = self.order_parser.parse(
            command_text,
            self.game_state.current_faction
        )
        
        if not order:
            self._log_message(f"错误: {parse_msg}")
            self.command_entry.delete(0, tk.END)
            return
        
        result = self.order_parser.execute_order(
            order,
            self.game_state.current_faction
        )
        
        if result.success:
            self._log_message(f"成功: {result.message}")
        else:
            self._log_message(f"失败: {result.message}")
        
        self._update_map_display()
        self._update_game_info()
        self.command_entry.delete(0, tk.END)
        
        if result.order_type == OrderType.END:
            self._on_turn_end()
    
    def _end_turn(self):
        victory, message = self.game_engine.end_turn()
        
        self._log_message("")
        self._log_message(f"--- 回合结束 ---")
        self._log_message(message)
        
        self._update_map_display()
        self._update_game_info()
        self._clear_selection()
        
        if victory:
            messagebox.showinfo("胜利", message)
        else:
            self._on_turn_end()
    
    def _run_ai_turns(self):
        self.is_running_ai = True
        self.end_turn_btn.config(state=tk.DISABLED)
        self.execute_btn.config(state=tk.DISABLED)
        
        all_factions = [Faction.LIU, Faction.CAO, Faction.SUN, Faction.ZHANG]
        current_idx = all_factions.index(self.game_state.current_faction)
        
        for i in range(1, 4):
            next_idx = (current_idx + i) % 4
            faction = all_factions[next_idx]
            
            if self.ai_controller.is_ai_faction(faction):
                if self.game_state.is_faction_active(faction):
                    self.game_state.current_faction = faction
                    self._update_game_info()
                    
                    self.root.update()
                    self.root.after(300)
                    
                    reports = self.ai_controller.run_ai_turn(faction)
                    
                    for report in reports:
                        self._log_message(report)
                    
                    self._update_map_display()
                    self._update_game_info()
                    self.root.update()
                    self.root.after(500)
                    
                    victory = self.game_state.check_victory()
                    if victory:
                        messagebox.showinfo("胜利", f"{victory.value}军获得胜利！")
                        self.is_running_ai = False
                        self.end_turn_btn.config(state=tk.NORMAL)
                        self.execute_btn.config(state=tk.NORMAL)
                        return
                else:
                    continue
            else:
                break
        
        self.game_state.advance_turn()
        self.game_engine.start_new_turn()
        
        self._log_message("")
        self._log_message(f"=== 第{self.game_state.turn}回合 ===")
        self._log_message(f"当前势力: {self.FACTION_NAMES.get(self.game_state.current_faction, '未知')}")
        self._log_message(f"季节: {self.game_state.season}")
        
        flood_reports = self.game_engine.process_flood_phase()
        for report in flood_reports:
            self._log_message(report)
        
        self._update_map_display()
        self._update_game_info()
        
        self.is_running_ai = False
        self.end_turn_btn.config(state=tk.NORMAL)
        self.execute_btn.config(state=tk.NORMAL)
    
    def _on_turn_end(self):
        self._run_ai_turns()
    
    def _prev_command(self, event):
        if self.command_history:
            if self.current_command_index > 0:
                self.current_command_index -= 1
                self.command_entry.delete(0, tk.END)
                self.command_entry.insert(0, self.command_history[self.current_command_index])
    
    def _next_command(self, event):
        if self.command_history:
            if self.current_command_index < len(self.command_history) - 1:
                self.current_command_index += 1
                self.command_entry.delete(0, tk.END)
                self.command_entry.insert(0, self.command_history[self.current_command_index])
    
    def _log_message(self, message: str):
        self.log_text.config(state=tk.NORMAL)
        self.log_text.insert(tk.END, message + "\n")
        self.log_text.see(tk.END)
        self.log_text.config(state=tk.DISABLED)
    
    def _new_game(self):
        if messagebox.askyesno("新游戏", "确定要开始新游戏吗？"):
            self._log_message("")
            self._log_message("=== 新游戏开始 ===")
            self._clear_selection()
    
    def _show_help(self):
        help_text = """
【江州地缘推演棋 - 指令说明】

基本指令:
  移 (位置) (目标)  - 移动棋子
  攻 (位置) (目标)  - 攻击敌方
  决 (堤坝位置)     - 决堤阻水
  守 (位置)         - 加固防御
  终                - 结束回合

位置格式:
  使用坐标格式，如 (12,7)
  注意: 括号和逗号是英文符号

游戏规则:
  1. 舟师只能在水域移动(河流、湖泊、沼泽)
  2. 坞堡不可移动，但防御强大
  3. 粮秣用于补给军队
  4. 夏季洪水风险高，可决堤阻敌
  5. 粮道被切断会导致补给不足
  6. 士气降为0则棋子溃散

胜利条件:
  消灭所有敌方势力

操作提示:
  1. 点击自己的棋子(绿色)选中
  2. 绿色虚线框表示可移动位置
  3. 点击目标位置移动
  4. 点击敌方棋子可查看其状态
"""
        messagebox.showinfo("指令说明", help_text)
    
    def _show_about(self):
        about_text = """
江州地缘推演棋 v1.1

一款以古代江州为沙盘的
文字地缘推演游戏。

特色:
  • 古典水网地理系统
  • 汛期与洪水机制
  • 粮道与后勤拉扯
  • 无直接兵力兑换
  • AI对手自动行动

棋子类型:
  舟(舟师)  - 水上移动单位
  堡(坞堡)  - 防御据点
  粮(粮秣)  - 补给基地

势力:
  刘军(绿色) - 玩家控制
  曹军(蓝色) - AI (激进)
  孙军(红色) - AI (普通)
  张军(金色) - AI (保守)
"""
        messagebox.showinfo("关于", about_text)
    
    def run(self):
        self.root.mainloop()


def run_gui(game_engine: GameEngine):
    gui = GameGUI(game_engine)
    gui.run()
