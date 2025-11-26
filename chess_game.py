# chess_game.py
import pygame
import sys
import os
import chess
import random
import time

pygame.init()
FPS = 60
WIDTH, HEIGHT = 720, 780  
BOARD_SIZE = 640
SQUARE = BOARD_SIZE // 8
MARGIN_X = (WIDTH - BOARD_SIZE) // 2
MARGIN_Y = 20
STATUS_Y = BOARD_SIZE + MARGIN_Y * 2 + 20

WHITE_COLOR = (240, 217, 181)
BLACK_COLOR = (181, 136, 99)
HIGHLIGHT_COLOR = (106, 188, 235)
MOVE_HIGHLIGHT = (186, 202, 68)
CHECK_OVERLAY = (255, 80, 80, 110)
LAST_MOVE_COLOR = (250, 240, 150, 140)
OVERLAY_BG = (20, 20, 20, 180)

FONT = pygame.font.SysFont("Segoe UI", 18)
BIG_FONT = pygame.font.SysFont("Segoe UI", 28, bold=True)

IMAGES_DIR = "images"  

PIECES = {}
def load_images():
    mapping = {
        'P': 'wp','R':'wr','N':'wn','B':'wb','Q':'wq','K':'wk',
        'p': 'bp','r':'br','n':'bn','b':'bb','q':'bq','k':'bk'
    }
    for sym, name in mapping.items():
        path = os.path.join(IMAGES_DIR, f"{name}.png")
        if not os.path.exists(path):
            raise FileNotFoundError(f"Missing image: {path}")
        img = pygame.image.load(path).convert_alpha()
        PIECES[sym] = pygame.transform.smoothscale(img, (SQUARE, SQUARE))

def board_to_screen(square_index):
    """Return top-left pixel for a 0..63 square (python-chess: 0=a1..63=h8)."""
    file = chess.square_file(square_index)  
    rank = chess.square_rank(square_index)  
    row = 7 - rank
    col = file
    x = MARGIN_X + col * SQUARE
    y = MARGIN_Y + row * SQUARE
    return x, y

def pixel_to_square(mx, my):
    if not (MARGIN_X <= mx < MARGIN_X + BOARD_SIZE and MARGIN_Y <= my < MARGIN_Y + BOARD_SIZE):
        return None
    col = (mx - MARGIN_X) // SQUARE
    row = (my - MARGIN_Y) // SQUARE
    file = int(col)
    rank = 7 - int(row)
    return chess.square(file, rank)

def draw_board(surface, board_obj, legal_dests=set(), selected_sq=None, last_move=None):
    for r in range(8):
        for c in range(8):
            rect = pygame.Rect(MARGIN_X + c*SQUARE, MARGIN_Y + r*SQUARE, SQUARE, SQUARE)
            color = WHITE_COLOR if (r + c) % 2 == 0 else BLACK_COLOR
            pygame.draw.rect(surface, color, rect)

    if last_move:
        src, dst = last_move
        srect = pygame.Rect(*board_to_screen(src), SQUARE, SQUARE)
        drect = pygame.Rect(*board_to_screen(dst), SQUARE, SQUARE)
        s = pygame.Surface((SQUARE,SQUARE), pygame.SRCALPHA)
        s.fill(LAST_MOVE_COLOR)
        surface.blit(s, srect.topleft)
        surface.blit(s, drect.topleft)

    for sq in legal_dests:
        x,y = board_to_screen(sq)
        cx = x + SQUARE//2
        cy = y + SQUARE//2
        pygame.draw.circle(surface, MOVE_HIGHLIGHT, (cx,cy), SQUARE//8)

    if selected_sq is not None:
        x,y = board_to_screen(selected_sq)
        rect = pygame.Rect(x,y,SQUARE,SQUARE)
        pygame.draw.rect(surface, HIGHLIGHT_COLOR, rect, 3)

    if board_obj.is_check():
        for color in [chess.WHITE, chess.BLACK]:
            kp = board_obj.king(color)
            if kp is not None:
                if board_obj.is_check() and (board_obj.turn == color):
                    kx, ky = board_to_screen(kp)
                    surf = pygame.Surface((SQUARE, SQUARE), pygame.SRCALPHA)
                    surf.fill(CHECK_OVERLAY)
                    surface.blit(surf, (kx, ky))

def draw_pieces(surface, board_obj, dragging=None, drag_pos=None):
    for sq in chess.SQUARES:
        piece = board_obj.piece_at(sq)
        if piece:
            if dragging and sq == dragging[0]:
                continue
            sym = piece.symbol()
            img = PIECES[sym]
            x,y = board_to_screen(sq)
            surface.blit(img, (x,y))
    if dragging and drag_pos:
        sym = dragging[1].symbol()
        img = PIECES[sym]
        x = drag_pos[0] - SQUARE//2
        y = drag_pos[1] - SQUARE//2
        surface.blit(img, (x,y))

def render_status(surface, board_obj, ai_enabled):
    turn_text = "White to move" if board_obj.turn == chess.WHITE else "Black to move"
    texts = [
        f"{turn_text}    (SPACE toggles AI for Black — currently {'ON' if ai_enabled else 'OFF'})",
        "R = reset | Ctrl+Z = undo | Space = toggle AI | Click & drag to move | Promotion pops up"
    ]
    y = STATUS_Y
    for t in texts:
        surf = FONT.render(t, True, (20,20,20))
        surface.blit(surf, (MARGIN_X, y))
        y += 22

def promotion_choice(surface, color):
    choices = ['q','r','b']   
    texts = {'q':'Queen','r':'Rook','b':'Bishop','n':'Knight'}
    w, h = 360, 150
    rect = pygame.Rect((WIDTH-w)//2, (HEIGHT-h)//2, w, h)
    pygame.draw.rect(surface, (245,245,245), rect, border_radius=8)
    pygame.draw.rect(surface, (80,80,80), rect, 2, border_radius=8)
    title = BIG_FONT.render("Promote pawn to:", True, (10,10,10))
    surface.blit(title, (rect.x + 20, rect.y + 14))
    btns = []
    bx = rect.x + 20
    by = rect.y + 64
    bw = (w - 60)//4
    for i, ch in enumerate(choices):
        btn = pygame.Rect(bx + i*(bw+10), by, bw, 48)
        pygame.draw.rect(surface, (220,220,220), btn, border_radius=6)
        pygame.draw.rect(surface, (120,120,120), btn, 2, border_radius=6)
        label = FONT.render(texts[ch], True, (10,10,10))
        surface.blit(label, (btn.x + (bw - label.get_width())//2, btn.y + (48 - label.get_height())//2))
        btns.append((btn, ch))
    hint = FONT.render("Press 'N' for Knight", True, (100,100,100))
    surface.blit(hint, (rect.x + 20 + (bw+10)*3, by + 12))
    pygame.display.flip()
    while True:
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                pygame.quit(); sys.exit()
            if ev.type == pygame.MOUSEBUTTONDOWN:
                mx,my = ev.pos
                for btn,ch in btns:
                    if btn.collidepoint(mx,my):
                        return ch
            if ev.type == pygame.KEYDOWN:
                if ev.key == pygame.K_q: return 'q'
                if ev.key == pygame.K_r: return 'r'
                if ev.key == pygame.K_b: return 'b'
                if ev.key == pygame.K_n: return 'n'   
        time.sleep(0.01)

def ai_pick_move(board_obj):
    moves = list(board_obj.legal_moves)
    if not moves:
        return None
    caps = [m for m in moves if board_obj.is_capture(m)]
    if caps:
        return random.choice(caps)
    scored = []
    for m in moves:
        to_sq = m.to_square
        r,c = divmod(to_sq, 8)
        center_score = 4 - (abs(r-3.5) + abs(c-3.5))
        scored.append((center_score + random.random()*0.2, m))
    scored.sort(key=lambda x: x[0], reverse=True)
    return scored[0][1]

def start_menu(screen):
    selected_ai = True  
    clock = pygame.time.Clock()
    while True:
        clock.tick(FPS)
        screen.fill((15,15,15))
        title = BIG_FONT.render("Polished Chess", True, (240,240,240))
        screen.blit(title, ((WIDTH - title.get_width())//2, 80))

        subtitle = FONT.render("Choose mode: (SPACE toggles)  ENTER to start", True, (200,200,200))
        screen.blit(subtitle, ((WIDTH - subtitle.get_width())//2, 130))

        hvh_text = FONT.render("Human vs Human", True, (200,200,200) if not selected_ai else (140,140,140))
        hvai_text = FONT.render("Human vs AI (Black)", True, (200,200,200) if selected_ai else (140,140,140))
        screen.blit(hvh_text, ((WIDTH - hvh_text.get_width())//2, 220))
        screen.blit(hvai_text, ((WIDTH - hvai_text.get_width())//2, 260))

        hint = FONT.render("Press SPACE to toggle. Press ENTER to start.", True, (160,160,160))
        screen.blit(hint, ((WIDTH - hint.get_width())//2, 340))

        pygame.display.flip()

        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                pygame.quit(); sys.exit()
            if ev.type == pygame.KEYDOWN:
                if ev.key == pygame.K_SPACE:
                    selected_ai = not selected_ai
                if ev.key == pygame.K_RETURN:
                    return selected_ai

def show_game_over(surface, board_obj):
    w, h = 420, 220
    rect = pygame.Rect((WIDTH-w)//2, (HEIGHT-h)//2, w, h)
    s = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    s.fill(OVERLAY_BG)
    surface.blit(s, (0,0))
    pygame.draw.rect(surface, (245,245,245), rect, border_radius=8)
    pygame.draw.rect(surface, (60,60,60), rect, 2, border_radius=8)

    if board_obj.is_checkmate():
        winner = "White" if board_obj.turn == chess.BLACK else "Black"
        msg = f"Checkmate! {winner} wins"
    elif board_obj.is_stalemate():
        msg = "Stalemate! Draw"
    elif board_obj.is_insufficient_material():
        msg = "Draw by insufficient material"
    elif board_obj.can_claim_threefold_repetition():
        msg = "Draw by repetition"
    elif board_obj.can_claim_fifty_moves():
        msg = "Draw by 50-move rule"
    else:
        msg = "Game Over"

    title = BIG_FONT.render("GAME OVER", True, (10,10,10))
    surface.blit(title, (rect.x + 24, rect.y + 18))
    sub = FONT.render(msg, True, (40,40,40))
    surface.blit(sub, (rect.x + 24, rect.y + 72))

    btn = pygame.Rect(rect.x + 24, rect.y + 120, rect.w - 48, 52)
    pygame.draw.rect(surface, (100,180,120), btn, border_radius=6)
    pygame.draw.rect(surface, (60,120,70), btn, 2, border_radius=6)
    label = BIG_FONT.render("PLAY AGAIN", True, (10,10,10))
    surface.blit(label, (btn.x + (btn.w - label.get_width())//2, btn.y + (btn.h - label.get_height())//2))

    pygame.display.flip()

    while True:
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                pygame.quit(); sys.exit()
            if ev.type == pygame.MOUSEBUTTONDOWN:
                if btn.collidepoint(ev.pos):
                    return True
            if ev.type == pygame.KEYDOWN:
                if ev.key == pygame.K_RETURN:
                    return True
                if ev.key == pygame.K_ESCAPE:
                    pygame.quit(); sys.exit()
        time.sleep(0.02)

def main():
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Polished Chess (python-chess + Pygame)")
    clock = pygame.time.Clock()

    load_images()

    while True:
        ai_enabled = start_menu(screen)

        board_obj = chess.Board()
        dragging = None   
        drag_pos = None
        legal_destinations = set()
        last_move = None
        running = True
        animating = False

        while running:
            clock.tick(FPS)

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit(); sys.exit()
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_SPACE:
                        ai_enabled = not ai_enabled
                    if event.key == pygame.K_r:
                        board_obj.reset()
                        last_move = None
                    if event.key == pygame.K_z and (pygame.key.get_mods() & pygame.KMOD_CTRL):
                        if board_obj.move_stack:
                            board_obj.pop()
                            last_move = board_obj.move_stack[-1] if board_obj.move_stack else None
                    if event.key == pygame.K_ESCAPE:
                        pygame.quit(); sys.exit()

                if event.type == pygame.MOUSEBUTTONDOWN and not animating:
                    mx,my = event.pos
                    sq = pixel_to_square(mx,my)
                    if sq is not None:
                        piece = board_obj.piece_at(sq)
                        if piece and piece.color == board_obj.turn:
                            dragging = (sq, piece)
                            drag_pos = event.pos
                            legal_destinations = set()
                            for m in board_obj.legal_moves:
                                if m.from_square == sq:
                                    legal_destinations.add(m.to_square)

                if event.type == pygame.MOUSEMOTION and dragging:
                    drag_pos = event.pos

                if event.type == pygame.MOUSEBUTTONUP and dragging and not animating:
                    mx,my = event.pos
                    to_sq = pixel_to_square(mx,my)
                    from_sq, piece = dragging
                    chosen_move = None
                    if to_sq is not None and to_sq != from_sq:
                        poss = [m for m in board_obj.legal_moves if m.from_square == from_sq and m.to_square == to_sq]
                        if poss:
                            m = poss[0]
                            if board_obj.piece_type_at(from_sq) == chess.PAWN and chess.square_rank(to_sq) in (0,7) and m.promotion is None:
                                choice = promotion_choice(screen, 'w' if piece.color == chess.WHITE else 'b')
                                promo_map = {'q':chess.QUEEN,'r':chess.ROOK,'b':chess.BISHOP,'n':chess.KNIGHT}
                                m = chess.Move(from_sq, to_sq, promotion=promo_map[choice])
                            chosen_move = m
                    if chosen_move and chosen_move in board_obj.legal_moves:
                        board_obj.push(chosen_move)
                        last_move = (chosen_move.from_square, chosen_move.to_square)
                    dragging = None
                    drag_pos = None
                    legal_destinations = set()

            if ai_enabled and board_obj.turn == chess.BLACK and not board_obj.is_game_over():
                pygame.time.delay(120)
                mv = ai_pick_move(board_obj)
                if mv:
                    board_obj.push(mv)
                    last_move = (mv.from_square, mv.to_square)

            screen.fill((30,30,30))
            draw_board(screen, board_obj, legal_destinations, dragging[0] if dragging else None, last_move)
            draw_pieces(screen, board_obj, dragging, drag_pos)
            render_status(screen, board_obj, ai_enabled)
            pygame.display.flip()

            if board_obj.is_game_over():
                play_again = show_game_over(screen, board_obj)
                if play_again:
                    break
                else:
                    pygame.quit(); sys.exit()

if __name__ == "__main__":
    main()
