import curses
import time
from .engine import GameOfLife
from .presets import PRESETS

def draw_grid(stdscr, game, start_y, start_x):
    # Draw border around the game area
    for r in range(game.rows + 2):
        for c in range(game.cols + 2):
            if r == 0 or r == game.rows + 1 or c == 0 or c == game.cols + 1:
                try:
                    stdscr.addch(start_y + r, start_x + c, '#')
                except curses.error:
                    pass

    # Draw cells
    for r in range(game.rows):
        for c in range(game.cols):
            char = 'O' if game.get_cell(r, c) == 1 else ' '
            try:
                stdscr.addch(start_y + r + 1, start_x + c + 1, char)
            except curses.error:
                pass

def draw_menu(stdscr, start_y, paused, speed, current_preset, generation):
    status = "PAUSED" if paused else "RUNNING"
    try:
        stdscr.addstr(start_y, 0, f"=== Conway's Game of Life ===")
        stdscr.addstr(start_y + 1, 0, f"Generation: {generation} | Status: {status} | Delay: {speed:.2f}s")
        stdscr.addstr(start_y + 2, 0, f"Current Pattern: {current_preset or 'Custom'}")
        stdscr.addstr(start_y + 4, 0, "Controls:")
        stdscr.addstr(start_y + 5, 0, "  [Space]  - Pause / Resume")
        stdscr.addstr(start_y + 6, 0, "  [S]      - Next step (when paused)")
        stdscr.addstr(start_y + 7, 0, "  [C]      - Clear grid")
        stdscr.addstr(start_y + 8, 0, "  [+] / [-] - Faster / Slower speed")
        stdscr.addstr(start_y + 9, 0, "  [1-5]    - Load Presets:")
        for idx, (name, _) in enumerate(PRESETS.items()):
            stdscr.addstr(start_y + 10 + idx, 4, f"{idx+1}: {name}")
        stdscr.addstr(start_y + 16, 0, "  [Q]      - Quit")
    except curses.error:
        pass

def main(stdscr):
    curses.curs_set(0)
    stdscr.nodelay(True)
    stdscr.keypad(True)

    rows = 20
    cols = 40
    game = GameOfLife(rows, cols)

    # Initial pattern: Glider in top-left
    game.load_pattern(PRESETS["Glider"], 1, 1)
    current_preset = "Glider"

    paused = True
    speed = 0.1
    last_update = time.time()

    while True:
        stdscr.erase()
        draw_grid(stdscr, game, 0, 0)
        draw_menu(stdscr, game.rows + 3, paused, speed, current_preset, game.generation)
        stdscr.refresh()

        key = stdscr.getch()

        if key in [ord('q'), ord('Q')]:
            break
        elif key == ord(' '):
            paused = not paused
        elif key in [ord('s'), ord('S')] and paused:
            game.step()
            current_preset = None
        elif key in [ord('c'), ord('C')]:
            game.clear()
            current_preset = None
            paused = True
        elif key == ord('+'):
            speed = max(0.01, speed - 0.02)
        elif key == ord('-'):
            speed = min(1.0, speed + 0.02)
        elif ord('1') <= key <= ord('5'):
            idx = key - ord('1')
            preset_names = list(PRESETS.keys())
            if idx < len(preset_names):
                game.clear()
                name = preset_names[idx]
                game.load_pattern(PRESETS[name], (rows - len(PRESETS[name])) // 2, (cols - len(PRESETS[name][0])) // 2)
                current_preset = name
                paused = True

        if not paused and time.time() - last_update >= speed:
            game.step()
            last_update = time.time()

        time.sleep(0.01)

def run_cli():
    curses.wrapper(main)
