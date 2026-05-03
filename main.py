import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from jiangzhou_game.map.jiangzhou_map import initialize_game_state, create_jiangzhou_map
from jiangzhou_game.rules.game_rules import GameEngine
from jiangzhou_game.gui.interface import run_gui


def main():
    print("=" * 50)
    print("   江州地缘推演棋 v1.0")
    print("=" * 50)
    print()
    print("正在初始化游戏...")
    
    try:
        game_state = initialize_game_state()
        print("√ 游戏状态已初始化")
        
        jiangzhou_map = create_jiangzhou_map()
        print("√ 江州地图已加载")
        
        game_engine = GameEngine(game_state, jiangzhou_map.map_data)
        print("√ 游戏引擎已启动")
        
        print()
        print("游戏特色:")
        print("  • 古典水网地理系统")
        print("  • 汛期与洪水机制")
        print("  • 粮道与后勤拉扯")
        print("  • 无直接兵力兑换")
        print()
        print("棋子类型: 舟师、坞堡、粮秣")
        print()
        print("正在启动GUI界面...")
        print()
        
        run_gui(game_engine)
        
    except Exception as e:
        print(f"错误: {str(e)}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
