# ==============================================================================
"""DROP : a gravity-based drop game with cluster resolution"""
# ==============================================================================
__authors__  = "Moriba Haidara, Jean Reynet"
__version__ = "3.0"
__date__    = "2025-05-01"
# ==============================================================================
from ezTK import *
from random import shuffle, randrange as rr
import json, os
from D9B_gravitygrid import GravityGrid

# ------------------------------------------------------------------------------

# ==============================================================================
# Score management
# ==============================================================================

score_file = 'drop_scores.json'

def _load_scores():
    """return the whole json score file or an empty one"""
    if os.path.isfile(score_file):
        with open(score_file, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {}

def _save_scores(data):
    """save the json score file to the disk"""
    with open(score_file, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2)
        
def record_score(rows, cols, piece_size, value):
    """insert 'value' into the TOP 10 list for a specific configuration"""
    key = str(rows) + 'x' + str(cols) + '_size' + str(piece_size)
    data = _load_scores()
    if key not in data:
        data[key] = []
    data[key].append(int(value))
    data[key] = sorted(data[key], reverse=True)[:10]
    _save_scores(data)
    
def get_top_scores(rows, cols, piece_size):
    """return the top 10 list for the configuration"""
    key = str(rows) + 'x' + str(cols) + '_size' + str(piece_size)
    return _load_scores().get(key, [])

# ==============================================================================
# Game Engine
# ==============================================================================

class GameEngine(GravityGrid):
    """define game logic, shapes, movements, scoring and clusters resolution"""
    
    # all possible pieces shapes and orientations 
    PIECES = {
        1: [[(0, 0)]],
        2: [
            [(0, -1), (0, 0)],  # horizontal
            [(0, 0), (1, 0)],   # vertical
            [(0, 0), (0, 1)],   # horizontal reversed
            [(0, 0), (-1, 0)]   # vertertical reversed
        ],
        3: [
            [(-1, 0), (0, 0), (1, 0)],  # vertical
            [(0, -1), (0, 0), (0, 1)],  # horizontal
            [(1, 0), (0, 0), (-1, 0)],  # vertical reversed
            [(0, 1), (0, 0), (0, -1)]   # horizontal reversed
        ],
        4: [
            [(-1, 0), (0, 0), (1, 0), (2, 0)],   # vertical
            [(0, -2), (0, -1), (0, 0), (0, 1)],  # horizontal
            [(2, 0), (1, 0), (0, 0), (-1, 0)],   # vertical reversed
            [(0, 1), (0, 0), (0, -1), (0, -2)]   # horizontal reversed
        ]
    }
    
    def __init__(self, width, height, levels=7, piece_size=1):
        """initialise the game grid and parameters"""
        super().__init__(height, width, none=0)
        self.score = 0 
        self.levels = max(5, min(12, levels))
        
        # defines color progression and points per level
        GameEngine.COLOR_PROGRESSIONS = {i: i+1 for i in range(1, self.levels)}    # build color progression 1 to 2, 2 to 3...
        GameEngine.COLOR_PROGRESSIONS[self.levels] = self.levels
        GameEngine.POINTS = {level: level*10 for level in range(1, self.levels+1)}
        
        GameEngine.COLOR_POOL = [1, 2, 3, 4]
        self.piece_size = max(1, min(4, piece_size))
        self.first_spawn = True
        self.new_piece()
        self.interface = None
        
    def new_piece(self):
        """generate a new piece with colors and put the pivot in the preview lines"""
        
        # orientation choice
        orients = GameEngine.PIECES[self.piece_size]
        self.orientations = orients
        
        if self.first_spawn and self.piece_size > 1:
            flat = [i for i, s in enumerate(orients) if all(dr==0 for dr, dc in s)]
            self.orientation_index = flat[rr(0, len(flat))]
            self.first_spawn = False
        else:
            self.orientation_index = rr(0, len(self.orientations))
        self.current_shape = self.orientations[self.orientation_index]

        # random colors 
        def random_colors():
            cols = [GameEngine.COLOR_POOL[rr(0, len(GameEngine.COLOR_POOL))]
                    for _ in self.current_shape]
            if len(cols)>=3 and any(cols[i]==cols[i+1]==cols[i+2]  # 3 times the same color in a row => we start again
            for i in range(len(cols)-2)):
                return random_colors()
            return cols

        self.current_colors = random_colors()
        
        # position the pivot in the preview
        all_drs = [dr for orient in self.orientations for dr, dc in orient]
        min_dr, max_dr = min(all_drs), max(all_drs)
        
        pivot_row = -min_dr                         
        if pivot_row + max_dr > self.piece_size-1:  
            pivot_row = self.piece_size-1 - max_dr
        
        self.pivot = [pivot_row, self.col // 2]
        
        #last test to ensure the shape is valid
        for _ in range(20):
            if self._valid_shape(self.pivot, self.current_shape, ignore_preview=True): break
            self.orientation_index = rr(0, len(self.orientations))
            self.current_shape = self.orientations[self.orientation_index]
            self.current_colors = random_colors()

            
    def _valid_shape(self, pivot, shape, ignore_preview=False):
        """check if the shape fits in the grid without collisions."""
        for dr, dc in shape:
            r = pivot[0] + dr
            c = pivot[1] + dc
    
            if c < 0 or c >= self.col:  
                return False
            if r >= self.row:  
                return False
            if r >= 0 and self[r, c] != 0:  
                if not (ignore_preview and r < self.piece_size):
                    return False
        return True


    def set_block(self, row, col, value):
        """"set the value of a block in the grid"""
        self[row, col] = value

    def get_block(self, row, col):
        """"retrieve the value of a block in the grid"""
        return self[row, col]

    def move_block(self, direction):
        """move the current piece left or right"""
        delta = {'left':(0,-1),'right':(0,1)}.get(direction)
        if delta:
            new = [self.pivot[0]+delta[0], self.pivot[1]+delta[1]]
            if self._valid_shape(new, self.current_shape, ignore_preview=True):
                self.pivot = new

    def rotate(self):
        """rotate the current piece 90° clockwise with boundary adjustments"""
        new_shape = [(-dc, dr) for dr, dc in self.current_shape]
        new_pivot = self.pivot[:]         
    
        min_r = min(new_pivot[0] + dr for dr, _ in new_shape)
        max_r = max(new_pivot[0] + dr for dr, _ in new_shape)
        if min_r < 0:
            new_pivot[0] += -min_r
        if max_r >= self.piece_size:
            new_pivot[0] -= (max_r - self.piece_size + 1)
    
        min_c = min(new_pivot[1] + dc for _, dc in new_shape)
        max_c = max(new_pivot[1] + dc for _, dc in new_shape)
        if min_c < 0:
            new_pivot[1] += -min_c
        if max_c >= self.col:
            new_pivot[1] -= (max_c - self.col + 1)
    
        if self._valid_shape(self.pivot, new_shape, ignore_preview=True):
            self.pivot = new_pivot
            self.current_shape = new_shape

    rotate_block = rotate
            
    def resolve_clusters(self):
        """search for and resolve all clusters >=3 of matching colors."""
        changed = True
        while changed:
            changed = False
            for r in range(self.row):
                for c in range(self.col):
                    cluster = self.find_cluster(r, c)
                    if len(cluster) >= 3:
                        color = self[r, c]
                        self.score += len(cluster) * GameEngine.POINTS[color]
                        if color >= self.levels:
                            continue
                        changed = True
                        for rr, cc in cluster:
                            self.set_block(rr, cc, 0)
                        base_r, base_c = min(cluster, key=lambda x: (-x[0], x[1]))
                        next_color = GameEngine.COLOR_PROGRESSIONS.get(color, color)
                        self.set_block(base_r, base_c, next_color)
                        if next_color not in GameEngine.COLOR_POOL:
                            GameEngine.COLOR_POOL.append(next_color)
            if changed:
                self.gravity()

    def drop_block(self):
        """drop the current piece the the lowest valid position and resolve clusters"""
        while True:
            new_p = [self.pivot[0]+1, self.pivot[1]]
            if self._valid_shape(new_p, self.current_shape):
                self.pivot=new_p
            else:
                break
        for (dr,dc), col in zip(self.current_shape, self.current_colors):
            r,c = self.pivot[0]+dr, self.pivot[1]+dc
            self[r,c] = col
        self.gravity()
        self.resolve_clusters()
        self.new_piece()
        if self.interface: self.interface.show()
            
    def find_cluster(self, row, col):
        """return a cluster of matching blocks"""
        color = self[row, col]
        if color == 0:
            return []

        visited = set()
        cluster = []
        stack = [(row, col)]

        while stack:
            r, c = stack.pop()
            if (r, c) in visited:
                continue
            visited.add((r, c))
            cluster.append((r, c))

            for deltar, deltac in [(0, 1), (1, 0), (0, -1), (-1, 0)]:
                newr, newc = r + deltar, c + deltac
                if 0 <= newr < self.row and 0 <= newc < self.col:
                    if self[newr, newc] == color and (newr, newc) not in visited:
                        stack.append((newr, newc))

        return cluster
    
# ==============================================================================
# Drop Interface
# ==============================================================================

class DropInterface(Win):
    """define the graphical user interface for the Drop game"""
    
    def __init__(self, engine):
        """create the window and pack the widgets"""
        self.engine = engine
        self.move_zone_height = engine.piece_size
        super().__init__(title='Drop Game', op=5, click=self.on_click, key=self.on_key)
        self.score_lbl = Label(self, text='Score : ' + str(self.engine.score), width=18, anchor='SW')
        self.grid = Frame(self, fold=self.engine.col, op=2, border=1)
        colors = ('#DDD', '#F88', '#F00', '#800', '#8F8', '#0F0', '#080', '#AAF', '#00F', '#808', '#F0F')
        palette = colors[:self.engine.levels+1]
        for _ in range(self.move_zone_height * self.engine.col):
            Brick(self.grid, bg=palette, width=64, height=64)
        for _ in range(self.engine.col): 
            Brick(self.grid, bg='#000', width=64, height=64)
        for _ in range(self.engine.row * self.engine.col): 
            Brick(self.grid, bg=palette, width=64, height=64)
        self.show()
        self.loop()
    
    def game_over(self):
        """handle game over situation and display the final score"""
        record_score(self.engine.row, self.engine.col, self.engine.piece_size, self.engine.score)
        self.exit()
        dlg = Win(title='Game Over', fold=1, op=1, grow=False)
        Label(dlg, text='Game Over!\nScore : ' + str(self.engine.score), width=18)
        dlg.loop()
            
    def config_and_start(default_rows=9, default_cols=9, default_levels=7, default_size=1):
        """create a configuration window to select grid size, levels, and piece size"""
        win = Win(title='CONFIGURATION', fold=2, op=2, grow=False)
        
        Label(win, text='Hauteur :', width=16, anchor='SW')
        win.rowscale = Scale(win, scale=(5, 12), flow='W', state=default_rows)
        
        Label(win, text='Largeur :', width=16, anchor='SW')
        win.colscale = Scale(win, scale=(4, 10), flow='W', state=default_cols)
        
        Label(win, text='Niveaux :', width=16, anchor='SW')
        win.levelscale = Scale(win, scale=(5, 11), flow='W', state=default_levels)
        
        Label(win, text='Taille :', width=16, anchor='SW')
        win.sizescale = Scale(win, scale=(1, 4), flow='W', state=default_size)
        
        Label(win,text='Controles :\n'
               '<=  =>  :  deplacement gauche / droite\n'
               'fleche bas ou clic souris  :  drop bloc\n'
               'fleche haut  :  rotation', anchor='SW')
        
        
        
        def start():
            """launch the game with selected configuration"""
            rows, cols = win.rowscale.state, win.colscale.state
            lv, sz = win.levelscale.state, win.sizescale.state
            win.exit()
            engine = GameEngine(cols, rows, lv, sz)
            DropInterface(engine)
        Button(win, text='START', command=start)
        
        def show_scores():
            """display the top 10 score for the configuration"""
            rows, cols = win.rowscale.state, win.colscale.state
            sz = win.sizescale.state
            scores = get_top_scores(rows, cols, sz)    
            msg = "TOP 10\n"
            if scores:
                for s in scores:
                    msg += str(s) + '\n'
            else:
                msg += "Aucun score"
            dlg = Win(win, title='SCORES', fold=1, op=1, grow=False)
            Label(dlg, text=msg, anchor='SW')
            dlg.loop()   

        Button(win, text='HIGH SCORES', command=show_scores)
        win.loop()
    

    def on_click(self, widget, code, mods):
        """handle click events to drop the current piece"""
        if widget.master != self.grid or widget.index is None: return
        r, c = widget.index
        self.engine.drop_block()
        self.show()

    def on_key(self, widget, code, mods):
        """handle keyboard events for moving and rotating the piece"""
        if code == 'Left': self.engine.move_block('left')
        elif code == 'Right': self.engine.move_block('right')
        elif code == 'Up': self.engine.rotate_block()
        elif code in ('Down', 'Return'): self.engine.drop_block()
        self.show()

    def show(self):
        """update the graphical gris to reflect the current game state"""
        new_txt = 'Score : ' + str(self.engine.score)
        self.score_lbl['text'] = new_txt
        

        for c in range(self.engine.col):
            if self.engine.get_block(0, c) != 0:
                self.game_over()
                return
            
        for r in range(self.move_zone_height):
            for c in range(self.engine.col):
                self.grid[r][c].state = 0
        
        for (dr, dc), color in zip(self.engine.current_shape, self.engine.current_colors):
            pr = self.engine.pivot[0] + dr
            pc = self.engine.pivot[1] + dc
            if 0 <= pr < self.move_zone_height and 0 <= pc < self.engine.col:
                self.grid[pr][pc].state = color
        
        sep = self.move_zone_height
        for c in range(self.engine.col):
            self.grid[sep][c].state = 0
        
        off = sep + 1
        for r in range(self.engine.row):
            for c in range(self.engine.col):
                self.grid[r+off][c].state = self.engine.get_block(r, c)
            
    

# ==============================================================================
if __name__ == "__main__":
    DropInterface.config_and_start()
# ==============================================================================
