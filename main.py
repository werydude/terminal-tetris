import curses, time
from random import choice
import subprocess

W = 10
H = 20
SYMBOL = "⯀"
CW_KEY = ord('e')
CCW_KEY = ord('q')
# For the GRID, 0,0 is the bottom left
# For blocks, notation is relative to CENTERMOST TOP pixel,
# i.e. 0,0 = W//2, H-1
MINO_TYPES = list("0IOTSZJL")
MINOS = {
    "I": [
        [[-2, -1], [-1, -1], [0, -1], [1, -1]],
        [[0, 0], [0, -1], [0, -2], [0, -3]],
        [[1, -2], [0, -2], [-1, -2], [-2, -2]],
        [[-1, -3], [-1, -2], [-1, -1], [-1, 0]],
    ],
    "O": [
        [[-1, 0], [0, 0], [-1, -1], [0, -1]],
        [[-1, 0], [0, 0], [-1, -1], [0, -1]],
        [[-1, 0], [0, 0], [-1, -1], [0, -1]],
        [[-1, 0], [0, 0], [-1, -1], [0, -1]],
    ],
    "T": [
        [[-1, 0], [-2, -1], [-1, -1], [0, -1]],
        [[0, -1], [-1, 0], [-1, -1], [-1, -2]],
        [[-1, -2], [0, -1], [-1, -1], [-2, -1]],
        [[-2, -1], [-1, -2], [-1, -1], [-1, 0]],
    ],
    "S": [
        [[-1, 0], [0, 0], [-2, -1], [-1, -1]],
        [[0, -1], [0, -2], [-1, 0], [-1, -1]],
        [[-1, -2], [-2, -2], [0, -1], [-1, -1]],
        [[-2, -1], [-2, 0], [-1, -2], [-1, -1]],
    ],
    "Z": [
        [[-2, 0], [-1, 0], [-1, -1], [0, -1]],
        [[0, 0], [0, -1], [-1, -1], [-1, -2]],
        [[0, -2], [-1, -2], [-1, -1], [-2, -1]],
        [[-2, -2], [-2, -1], [-1, -1], [-1, 0]],
    ],
    "J": [
        [[-2, 0], [-2, -1], [-1, -1], [0, -1]],
        [[0, 0], [-1, 0], [-1, -1], [-1, -2]],
        [[0, -2], [0, -1], [-1, -1], [-2, -1]],
        [[-2, -2], [-1, -2], [-1, -1], [-1, 0]],
    ],
    "L": [
        [[0, 0], [-2, -1], [-1, -1], [0, -1]],
        [[0, -2], [-1, 0], [-1, -1], [-1, -2]],
        [[-2, -2], [0, -1], [-1, -1], [-2, -1]],
        [[-2, 0], [-1, -2], [-1, -1], [-1, 0]],
    ],
}
# https://tetris.wiki/Super_Rotation_System#How_Guideline_SRS_Really_Works
KICK_OFFSETS = {
    "I": [
        [[0, 0], [-1, 0], [2, 0], [-1, 0], [2, 0]],    # 0
        [[-1, 0], [0, 0], [0, 0], [0, 1], [0, -2]],    # R
        [[-1, 1], [1, 1], [-2, 1], [1, 0], [-2, 0]],   # 2
        [[0, 1], [0, 1], [0, 1], [0, -1], [0, 2]],     # L
    ],
    "O": [
        [[0, 0]],     # 0
        [[0, -1]],    # R
        [[-1, -1]],   # 2
        [[-1, 0]],    # L
    ],
    "X": [  # Everything else (J, L, S, T, Z)
        [[0, 0], [0, 0], [0, 0], [0, 0], [0, 0]],     # 0
        [[0, 0], [1, 0], [1, -1], [0, 2], [1, 2]],    # R
        [[0, 0], [0, 0], [0, 0], [0, 0], [0, 0]],     # 2
        [[0, 0], [-1, 0], [-1, -1], [0, 2], [-1, 2]], # L
    ],
}
LOGO = [
"████████╗███████╗████████╗██████╗ ██╗███████╗",
"╚══██╔══╝██╔════╝╚══██╔══╝██╔══██╗██║██╔════╝",
"   ██║   █████╗     ██║   ██████╔╝██║███████╗",
"   ██║   ██╔══╝     ██║   ██╔══██╗██║╚════██║",
"   ██║   ███████╗   ██║   ██║  ██║██║███████║",
"   ╚═╝   ╚══════╝   ╚═╝   ╚═╝  ╚═╝╚═╝╚══════╝",
]

def rotate(mino, rotation, key):
    new_rot = (rotation+int(key == CW_KEY)-int(key == CCW_KEY))%4
    return (new_rot, MINOS[mino][new_rot])

def sum_2d(a, b, op=1):
    result = []
    for i in range(len(a)):
        row = []
        for j in range(len(a[0])):
            row.append(a[i][j] + (op*b[i][j]))
        result.append(row)

    return result
def add_offset(a, o):
    return [[p[0]+o[0], p[1]+o[1]] for p in a]

def get_offset(key):
    return [
            int(key==curses.KEY_RIGHT)-int(key==curses.KEY_LEFT),
            -int(key == curses.KEY_DOWN)
    ]

def check_bounds(GRID, shape):
    for x,y in shape:
        if not (0 <= x < W):
            return 1
        if not (0 <= y < H):
            return 2
        if GRID[x][y] > 0:
            return 3
    return 0

def shape_to_grid(s, GRID, curr_shape, mino):
    for x,y in curr_shape:
        GRID[x][y] = MINO_TYPES.index(mino)

def clear_shape(GRID, curr_shape):
    for x,y in curr_shape:
        GRID[x][y] = 0

def deep_copy(source):
    return [[j for j in i] for i in source]

def reset_screen(stdscr):
    y, _ = stdscr.getyx()
    stdscr.move(max(0, y - (H + 1)), 0)
    stdscr.clrtobot()
    curses.doupdate()

def draw_grid(stdscr, GRID, w, h, next_mino):
    stdscr.erase()  # Clears the virtual buffer (no flicker, unlike stdscr.clear())
    
    for i in range(len(LOGO)):
        stdscr.addstr(i, 0, LOGO[i])

    for y in range(h):
        # Build the full row string: e.g., "[x| |x]"
        cells = (SYMBOL if GRID[x][h-y-1] else " " for x in range(w))
        row_str = "[" + "|".join(cells) + "]"
        
        try:
            # Draw directly at row `y`, column `0`
            stdscr.addstr(y+len(LOGO), 0, "[")
            for x in range(w):
                curr = GRID[x][h-y-1]
                if curr and curr!="x": stdscr.addstr(y+len(LOGO),2*x+1,SYMBOL,curses.color_pair(curr))
                else: stdscr.addstr(y+len(LOGO),2*x+1," ")
                stdscr.addstr(y+len(LOGO),2*x+2,"|" if x<w-1 else "]")
        except curses.error:
            # Prevents a crash if the terminal window is resized smaller than H or W
            pass

    stdscr.addstr(len(LOGO), h+4, "NEXT: ")
    # raise ValueError(MINOS[next_mino][0])
    for i in range(len(MINOS[next_mino][0])):
        x,y = MINOS[next_mino][0][i]
        stdscr.addstr(h-y+len(LOGO), w+10+2*x,"██",curses.color_pair(MINO_TYPES.index(next_mino)))
            
    stdscr.noutrefresh()

def tick(last_tick, remaining, paused = False):
    now = time.monotonic()
    if not paused:
        remaining -= (now - last_tick)
    return (remaining, now)

def rng(last):
    minos = list(MINOS.keys())
    roll = choice(len(minos)+1)
    if roll == last or roll == len(minos)+1:
        # Re-roll
        return choice(minos)
    else:
        return minos[roll]

def main(stdscr): 
    for i in range(len(LOGO)):
        stdscr.addstr(i, 0, LOGO[i])
    stdscr.addstr(H//2,0,"Press space to start")
    stdscr.refresh()
    while stdscr.getch() != ord(' '):
        pass


    curses.curs_set(0) # Hide cursor
    stdscr.nodelay(True)  # Non-blocking input
    
    # Colors
    #IOTSZJL
    curses.COLOR_PURPLE = 141
    curses.COLOR_ORANGE = 208
    curses.init_pair(1, curses.COLOR_CYAN, curses.COLOR_BLACK)
    curses.init_pair(2, curses.COLOR_YELLOW, curses.COLOR_BLACK)
    curses.init_pair(3, curses.COLOR_MAGENTA, curses.COLOR_BLACK)
    curses.init_pair(4, curses.COLOR_GREEN, curses.COLOR_BLACK)
    curses.init_pair(5, curses.COLOR_RED, curses.COLOR_BLACK)
    curses.init_pair(6, curses.COLOR_BLUE, curses.COLOR_BLACK)
    curses.init_pair(7, curses.COLOR_ORANGE, curses.COLOR_BLACK)

    GRID = [[0 for i in range(H)] for j in range(W)]
    bounds = 0

    # Time stuff
    duration = 0.7             # Countdown duration in seconds
    remaining = duration
    last_tick = time.monotonic()
    paused = False

    LAST = choice(list(MINOS.keys()))
    DID_CLEAR = False
    next_mino = choice(list(MINOS.keys()))

    rows = []
    while True:

        # Check for clears
        rows = [sum([1 for x in row if x != 0]) for row in zip(*GRID)]
        clears = []
        for i,x in enumerate(rows):
            if x >= W: # Line clear!
                clears.append(i)

        DID_CLEAR = (len(clears) == 0)
        idxs = []
        OLD_GRID = deep_copy(GRID) # Used for blinking

        if len(clears) > 0:

            for i in range(len(GRID)):
                for c in clears:
                    GRID[i][c] = "x"

            # Blink "cleared" lines
            for x in range(3):
                curses.beep()
                draw_grid(stdscr, GRID, W, H, next_mino)
                reset_screen(stdscr)
                curses.napms(200)
                draw_grid(stdscr, OLD_GRID, W, H, next_mino)
                reset_screen(stdscr)
                curses.napms(200)
            draw_grid(stdscr, GRID, W, H, next_mino)
            reset_screen(stdscr)
            
            # Actually clear
            for i in range(len(GRID)):
                GRID[i] = [x for x in GRID[i] if x != "x"]
                GRID[i] += [0 for _ in range(len(clears))]

            rows = [sum([1 for x in row if x != 0]) for row in zip(*GRID)]

            


        ### stdscr.addstr(H+7,0,repr(rows))

        # Setup new shape
        rotation = 0
        mino = next_mino
        next_mino = choice(list(MINOS.keys()))
        shape = MINOS[mino][rotation]
        saved_grid = deep_copy(GRID)
        offset = [0,0] # Offset of rotation point
        new_offset = [0,0]

        ATTEMPTED_KICK = False
        LAST_KICK_OFFSET = []
        SLOW = False

        # Check for loss
        if check_bounds(saved_grid, shape) != 0:
            break
        
        remaining = duration
        draw_grid(stdscr, GRID, W, H, next_mino)
        reset_screen(stdscr)


        while True:

            kick_offset = [0,0]
            shape_to_grid(stdscr, GRID, shape, mino)

            # Time + gravity stuff
            remaining, last_tick = tick(last_tick, remaining, paused)
            if remaining <= 0:
                new_offset = get_offset(curses.KEY_DOWN)
                new_shape = [[p[0]+new_offset[0], p[1]+new_offset[1]] for p in shape]
                bounds = check_bounds(saved_grid, new_shape)
                if 2 <= bounds <= 3:
                    break
                if bounds == 0:
                    shape = new_shape
                    offset = [offset[0]+new_offset[0], offset[1]+new_offset[1]]
                else:
                    raise RuntimeError("LR bounds fail on a down move!")
                remaining = duration


            draw_grid(stdscr, GRID, W, H, next_mino)
            # stdscr.addstr(H,0,repr(shape))
            # stdscr.addstr(H+1,0,repr(bounds))


            key = stdscr.getch()
            new_offset = get_offset(key)


            new_rotation, new_rot_shape = rotate(mino, rotation, key)
            new_shape = add_offset(shape if new_rotation == rotation else add_offset(new_rot_shape, offset), new_offset)

            bounds = check_bounds(saved_grid, new_shape)

            # Hard drop
            if key == ord(" "):
                old_bounds = 0
                old_offset = (0,0)
                old_shape = add_offset(new_shape, (0,0))
                next_offset = [old_offset[i]+x for i,x in enumerate(get_offset(curses.KEY_DOWN))]
                next_shape = add_offset(old_shape, old_offset)
                while bounds == 0:
                    old_offset = [x for x in next_offset]
                    old_bounds = bounds
                    old_shape = add_offset(next_shape, (0,0))
                    next_offset = [old_offset[i]+x for i,x in enumerate(get_offset(curses.KEY_DOWN))]
                    next_shape = add_offset(next_shape, get_offset(curses.KEY_DOWN))
                    bounds = check_bounds(saved_grid, next_shape)
                new_shape = old_shape
                new_offset = old_offset
                bounds = old_bounds

            
            ### stdscr.addstr(H,0,repr(new_shape))
        
            ### stdscr.addstr(H+1,0,repr(shape)+", B: "+repr(bounds)+", N.O: "+repr(new_offset))
            
            if (bounds != 0) and (new_rotation != rotation):
                # Wall kick
                ATTEMPTED_KICK = 0
                kick_shape = KICK_OFFSETS[rotation if rotation in ["I", "O"] else "X"]
                kick_offsets = sum_2d(kick_shape[rotation], kick_shape[new_rotation],-1)
                LAST_KICK_OFFSET = kick_offsets
                for kick in kick_offsets:
                    kicked = add_offset(new_shape, kick)
                    kicked_bounds = check_bounds(saved_grid, kicked)
                    if kicked_bounds == 0:
                        bounds = kicked_bounds
                        new_shape = kicked
                        kick_offset=kick
                        break
                    ATTEMPTED_KICK += 1
                        
            elif (new_rotation == rotation):
                ATTEMPTED_KICK = False

            ###stdscr.addstr(H+2,0,repr(LAST_KICK_OFFSET)+", "+repr(rotation)+", "+repr(new_rotation))
            ###stdscr.addstr(H+7,0,repr(rows))
            
            if bounds == 0:
                shape = new_shape
                offset = [offset[0]+new_offset[0]+kick_offset[0], offset[1]+new_offset[1]+kick_offset[1]]
                rotation = new_rotation

            
            ### stdscr.addstr(H+3,0,repr(ATTEMPTED_KICK)+", "+repr(rotation)+", SLOW: "+repr(SLOW)+", DID_CLEAR: "+repr(DID_CLEAR))
            ### stdscr.noutrefresh()
            
            GRID = deep_copy(saved_grid) # Reload grid w/o working piece
            LAST = mino
            reset_screen(stdscr)

            ###if SLOW:
            ###    curses.napms(1000)
            

    stdscr.addstr(H+2,0,"You lose! (Press space to continue)")
    stdscr.refresh()
    while stdscr.getch() != ord(' '):
        pass

if __name__ == "__main__":
    for key in MINOS.keys():
        for rotation in range(len(MINOS[key])):
            for pixel in range(len(MINOS[key][rotation])):
                MINOS[key][rotation][pixel][0] += W//2-1
                MINOS[key][rotation][pixel][1] += H-1
    curses.wrapper(main)
