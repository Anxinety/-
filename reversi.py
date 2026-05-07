"""
反转棋（黑白棋 / Reversi）Python 实现
支持：双人对战、人机对战（含简单AI）、自动演示
"""

import copy
import random
import time

# 棋盘常量
BOARD_SIZE = 8
EMPTY = 0
BLACK = 1
WHITE = 2

# 方向向量，用于检查8个方向
DIRECTIONS = [(-1, -1), (-1, 0), (-1, 1),
              (0, -1),           (0, 1),
              (1, -1),  (1, 0),  (1, 1)]


def opponent(color):
    return WHITE if color == BLACK else BLACK


def color_symbol(color):
    """返回棋子符号"""
    return {BLACK: '●', WHITE: '○', EMPTY: '·'}[color]


def color_name(color):
    return {BLACK: '黑棋(●)', WHITE: '白棋(○)'}[color]


class ReversiBoard:
    """反转棋棋盘"""

    def __init__(self):
        self.board = [[EMPTY] * BOARD_SIZE for _ in range(BOARD_SIZE)]
        self.reset()

    def reset(self):
        """初始化棋盘，中心放置2黑2白"""
        for r in range(BOARD_SIZE):
            for c in range(BOARD_SIZE):
                self.board[r][c] = EMPTY
        mid = BOARD_SIZE // 2
        self.board[mid - 1][mid - 1] = WHITE
        self.board[mid - 1][mid] = BLACK
        self.board[mid][mid - 1] = BLACK
        self.board[mid][mid] = WHITE

    def in_bounds(self, r, c):
        return 0 <= r < BOARD_SIZE and 0 <= c < BOARD_SIZE

    def get_valid_moves(self, color):
        """获取当前颜色所有合法走法"""
        moves = []
        for r in range(BOARD_SIZE):
            for c in range(BOARD_SIZE):
                if self.board[r][c] != EMPTY:
                    continue
                if self._is_valid_move(r, c, color):
                    moves.append((r, c))
        return moves

    def _is_valid_move(self, r, c, color):
        """判断在(r,c)落子是否合法"""
        opp = opponent(color)
        for dr, dc in DIRECTIONS:
            nr, nc = r + dr, c + dc
            if not self.in_bounds(nr, nc) or self.board[nr][nc] != opp:
                continue
            nr += dr
            nc += dc
            while self.in_bounds(nr, nc):
                if self.board[nr][nc] == EMPTY:
                    break
                if self.board[nr][nc] == color:
                    return True
                nr += dr
                nc += dc
        return False

    def place_piece(self, r, c, color):
        """落子并翻转对方棋子，返回实际翻转数"""
        if self.board[r][c] != EMPTY:
            return 0
        opp = opponent(color)
        to_flip = []
        for dr, dc in DIRECTIONS:
            line = []
            nr, nc = r + dr, c + dc
            while self.in_bounds(nr, nc) and self.board[nr][nc] == opp:
                line.append((nr, nc))
                nr += dr
                nc += dc
            if line and self.in_bounds(nr, nc) and self.board[nr][nc] == color:
                to_flip.extend(line)
        if not to_flip:
            return 0
        self.board[r][c] = color
        for fr, fc in to_flip:
            self.board[fr][fc] = color
        return len(to_flip)

    def count(self):
        """统计黑白棋子数量"""
        black_cnt = sum(row.count(BLACK) for row in self.board)
        white_cnt = sum(row.count(WHITE) for row in self.board)
        return black_cnt, white_cnt

    def is_game_over(self):
        if self.get_valid_moves(BLACK):
            return False
        if self.get_valid_moves(WHITE):
            return False
        return True

    def copy(self):
        return copy.deepcopy(self)


class ReversiAI:
    """反转棋 AI 对手"""

    # 位置权重表（角最重要，边次之）
    POSITION_WEIGHT = [
        [120, -20, 20, 5, 5, 20, -20, 120],
        [-20, -40, -5, -5, -5, -5, -40, -20],
        [20, -5, 15, 3, 3, 15, -5, 20],
        [5, -5, 3, 3, 3, 3, -5, 5],
        [5, -5, 3, 3, 3, 3, -5, 5],
        [20, -5, 15, 3, 3, 15, -5, 20],
        [-20, -40, -5, -5, -5, -5, -40, -20],
        [120, -20, 20, 5, 5, 20, -20, 120],
    ]

    def __init__(self, difficulty='medium'):
        self.difficulty = difficulty
        self.depth_map = {'easy': 1, 'medium': 3, 'hard': 5}

    def get_move(self, board, color):
        depth = self.depth_map.get(self.difficulty, 3)
        moves = board.get_valid_moves(color)
        if not moves:
            return None
        # 开局前4步加入随机性，避免套路化
        black_cnt, white_cnt = board.count()
        total = black_cnt + white_cnt
        if total < 6:
            return random.choice(moves)
        _, best_move = self._minimax(board, color, depth, float('-inf'), float('inf'))
        return best_move if best_move else random.choice(moves)

    def _minimax(self, board, color, depth, alpha, beta):
        """带 Alpha-Beta 剪枝的 Minimax 搜索"""
        opp = opponent(color)
        moves = board.get_valid_moves(color)
        if depth == 0 or not moves:
            return self._evaluate(board, color), None
        best_move = None
        for move in moves:
            new_board = board.copy()
            new_board.place_piece(move[0], move[1], color)
            score, _ = self._minimax(new_board, opp, depth - 1, -beta, -alpha)
            score = -score
            if score > alpha:
                alpha = score
                best_move = move
            if alpha >= beta:
                break
        return alpha, best_move

    def _evaluate(self, board, color):
        """局面评估函数"""
        opp = opponent(color)
        black_cnt, white_cnt = board.count()
        my_cnt = black_cnt if color == BLACK else white_cnt
        opp_cnt = white_cnt if color == BLACK else black_cnt

        # 1. 棋子差（终局时权重极高）
        score = 0
        if board.is_game_over():
            return 10000 if my_cnt > opp_cnt else (-10000 if my_cnt < opp_cnt else 0)

        # 2. 移动性（可走步数差）
        my_moves = len(board.get_valid_moves(color))
        opp_moves = len(board.get_valid_moves(opp))
        score += 10 * (my_moves - opp_moves)

        # 3. 位置权重
        pos_score = 0
        for r in range(BOARD_SIZE):
            for c in range(BOARD_SIZE):
                if board.board[r][c] == color:
                    pos_score += self.POSITION_WEIGHT[r][c]
                elif board.board[r][c] == opp:
                    pos_score -= self.POSITION_WEIGHT[r][c]
        score += pos_score

        # 4. 角稳定性（控制角）
        corners = [(0, 0), (0, 7), (7, 0), (7, 7)]
        for cr, cc in corners:
            if board.board[cr][cc] == color:
                score += 100
            elif board.board[cr][cc] == opp:
                score -= 100

        return score


class ReversiGame:
    """反转棋游戏控制器"""

    def __init__(self):
        self.board = ReversiBoard()
        self.ai = ReversiAI(difficulty='medium')
        self.current_player = BLACK
        self.game_mode = 'pvp'  # 'pvp' 或 'pve'
        self.move_history = []
        self.pass_count = 0

    def set_mode(self, mode):
        self.game_mode = mode  # 'pvp', 'pve_black'(人执黑), 'pve_white'(人执白)

    def set_difficulty(self, difficulty):
        self.ai = ReversiAI(difficulty=difficulty)

    def reset(self):
        self.board.reset()
        self.current_player = BLACK
        self.move_history.clear()
        self.pass_count = 0

    def current_valid_moves(self):
        return self.board.get_valid_moves(self.current_player)

    def make_move(self, r, c):
        """执行一步棋，返回 (是否成功, 翻转棋子数)"""
        flipped = self.board.place_piece(r, c, self.current_player)
        if flipped == 0:
            return False, 0
        self.move_history.append((self.current_player, r, c))
        self.current_player = opponent(self.current_player)
        self.pass_count = 0
        return True, flipped

    def pass_turn(self):
        """跳过当前玩家（无合法走法时）"""
        self.pass_count += 1
        self.current_player = opponent(self.current_player)

    def is_game_over(self):
        if self.board.is_game_over():
            return True
        if self.pass_count >= 2:
            return True
        return False

    def get_winner(self):
        black, white = self.board.count()
        if black > white:
            return BLACK
        elif white > black:
            return WHITE
        return None  # 平局

    def ai_move(self):
        """AI 走一步，返回走法或 None"""
        move = self.ai.get_move(self.board, self.current_player)
        if move:
            self.make_move(move[0], move[1])
        return move


def print_board(board, valid_moves=None, last_move=None):
    """打印棋盘到控制台"""
    print("\n  " + " ".join(str(i) for i in range(BOARD_SIZE)))
    for r in range(BOARD_SIZE):
        print(f"{r} ", end="")
        for c in range(BOARD_SIZE):
            sym = color_symbol(board.board[r][c])
            if last_move and (r, c) == last_move:
                sym = '◆'  # 标记上一步
            elif valid_moves and (r, c) in valid_moves:
                sym = '+'  # 标记可走位置
            print(sym, end=" ")
        print()
    black, white = board.count()
    print(f"\n黑棋(●): {black}  |  白棋(○): {white}")


def player_vs_player():
    """双人对战模式"""
    game = ReversiGame()
    game.set_mode('pvp')
    print("\n" + "=" * 50)
    print("          反转棋（黑白棋）— 双人对战")
    print("=" * 50)

    while not game.is_game_over():
        valid_moves = game.current_valid_moves()
        print_board(game.board, valid_moves)

        if not valid_moves:
            print(f"\n{color_name(game.current_player)} 无合法走法，跳过。")
            game.pass_turn()
            continue

        print(f"\n当前回合: {color_name(game.current_player)}")
        print(f"合法走法: {valid_moves}")
        try:
            inp = input("请输入行号-列号 (如 2 3)，输入 q 退出: ").strip()
            if inp.lower() == 'q':
                print("游戏退出。")
                return
            r, c = map(int, inp.split())
            if (r, c) in valid_moves:
                game.make_move(r, c)
            else:
                print("非法走法，请重新输入。")
        except (ValueError, IndexError):
            print("输入格式错误，请输入两个数字。")

    _show_result(game)


def player_vs_ai():
    """人机对战模式"""
    game = ReversiGame()
    print("\n" + "=" * 50)
    print("        反转棋（黑白棋）— 人机对战")
    print("=" * 50)
    print("难度: 中等 | 你执黑棋(●)，AI执白棋(○)")
    game.set_mode('pve_black')

    while not game.is_game_over():
        valid_moves = game.current_valid_moves()
        print_board(game.board, valid_moves)

        if game.current_player == BLACK:
            # 玩家回合
            if not valid_moves:
                print("\n黑棋无合法走法，跳过。")
                game.pass_turn()
                continue
            print(f"\n你的回合 ({color_name(BLACK)})")
            print(f"合法走法: {valid_moves}")
            try:
                inp = input("请输入行号-列号 (如 2 3)，输入 q 退出: ").strip()
                if inp.lower() == 'q':
                    print("游戏退出。")
                    return
                r, c = map(int, inp.split())
                if (r, c) in valid_moves:
                    game.make_move(r, c)
                else:
                    print("非法走法，请重新输入。")
                    continue
            except (ValueError, IndexError):
                print("输入格式错误，请输入两个数字。")
                continue
        else:
            # AI 回合
            if not valid_moves:
                print("\nAI 无合法走法，跳过。")
                game.pass_turn()
                continue
            print("\nAI 思考中...")
            time.sleep(0.5)
            move = game.ai_move()
            if move:
                print(f"AI 落子: {move[0]} {move[1]}")

    _show_result(game)


def run_demo():
    """自动演示模式 — AI vs AI"""
    game = ReversiGame()
    game.set_mode('pvp')
    game.set_difficulty('easy')
    ai2 = ReversiAI(difficulty='easy')

    print("\n" + "=" * 50)
    print("       反转棋（黑白棋）— 自动演示 (AI vs AI)")
    print("=" * 50)

    step = 0
    while not game.is_game_over():
        valid_moves = game.current_valid_moves()
        if not valid_moves:
            game.pass_turn()
            continue

        if game.current_player == BLACK:
            move = game.ai.get_move(game.board, BLACK)
        else:
            move = ai2.get_move(game.board, WHITE)

        if move:
            game.make_move(move[0], move[1])
            step += 1
            print_board(game.board, valid_moves=None, last_move=move)
            print(f"第 {step} 步: {color_name(opponent(game.current_player))} → ({move[0]}, {move[1]})")
            time.sleep(0.3)

    _show_result(game)


def _show_result(game):
    """显示游戏结果"""
    print("\n" + "=" * 50)
    print("                    游戏结束")
    print("=" * 50)
    print_board(game.board)
    black, white = game.board.count()
    print(f"\n最终比分: 黑棋 {black} : {white} 白棋")
    winner = game.get_winner()
    if winner is None:
        print("结果: 平局！")
    else:
        print(f"胜者: {color_name(winner)}")


# ========== 性能分析工具 ==========

def benchmark(depth=3, games=10):
    """对 Minimax 搜索进行基准测试"""
    print(f"\n基准测试: Minimax 深度={depth}, 对局数={games}")
    print("-" * 40)
    total_time = 0
    total_moves = 0
    for g in range(games):
        board = ReversiBoard()
        ai = ReversiAI(difficulty='medium')
        ai.depth_map['medium'] = depth
        color = BLACK
        moves_in_game = 0
        while not board.is_game_over():
            valid = board.get_valid_moves(color)
            if not valid:
                color = opponent(color)
                if not board.get_valid_moves(color):
                    break
                continue
            start = time.perf_counter()
            move = ai.get_move(board, color)
            elapsed = time.perf_counter() - start
            total_time += elapsed
            total_moves += 1
            moves_in_game += 1
            if move:
                board.place_piece(move[0], move[1], color)
            color = opponent(color)
        black, white = board.count()
        winner = "黑胜" if black > white else ("白胜" if white > black else "平局")
        print(f"  第{g + 1}局: {moves_in_game}步, {winner}, 比分 {black}:{white}")

    avg_time = total_time / total_moves * 1000 if total_moves > 0 else 0
    print(f"\n总计: {games}局, {total_moves}步")
    print(f"总搜索时间: {total_time:.3f}s")
    print(f"平均每步搜索时间: {avg_time:.2f}ms")


if __name__ == '__main__':
    print("=" * 50)
    print("       反转棋（黑白棋）Python 实现")
    print("=" * 50)
    print("\n请选择模式:")
    print("  1. 双人对战")
    print("  2. 人机对战 (你执黑)")
    print("  3. 自动演示 (AI vs AI)")
    print("  4. 性能基准测试")
    choice = input("\n请输入选项 (1-4): ").strip()

    if choice == '1':
        player_vs_player()
    elif choice == '2':
        player_vs_ai()
    elif choice == '3':
        run_demo()
    elif choice == '4':
        benchmark(depth=3, games=5)
    else:
        print("无效选项。")
