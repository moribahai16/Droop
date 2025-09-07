# ==============================================================================
"""GravityGrid : a generic rectangular grid with gravity"""
# ==============================================================================
__author__  = "Christophe Schlick"
__version__ = "1.0" # basic implementation without checking nor encapsulation
__date__    = "2023-10-15"
__usage__   = ""
# ------------------------------------------------------------------------------
from ezCLI import testcode, grid as make_grid
from D8B_grid import grid
# ------------------------------------------------------------------------------
class GravityGrid(grid):
  """a generic rectangular grid with gravity"""
  # ----------------------------------------------------------------------------
  def __init__(self, row=1, col=1, none=None):
    """initialize 'self' with provided arguments"""
    grid.__init__(self,row,col,none)
  # ----------------------------------------------------------------------------
  def gravity(self):
    """apply gravity rules to current grid"""
    for col in range(self.col): # loop over cols and apply gravity to items
      # put all non-empty items at the bottom of each column 
      items = [self._grid[row][col] for row in range(self.row)]
      items = [item for item in items if item != self.none]
      items = [self.none] * (self.row - len(items)) + items
      for row in range(self.row): self._grid[row][col] = items[row]
# ==============================================================================
if __name__ == "__main__": # test code for class "GravityGrid"
  code = r'''
a = GravityGrid(3, 6, 0)
a, a.row, a.col, a.none, len(a)
a()
str(a)
a(1,2,3,4,5,6,7,8,9) # set initial items
len(a)
str(a)
a.gravity() # apply gravity
str(a)
a[0,1] = a[0,3] = a[0,4] = a[0,5] = 1 # add 4 items on top row
a[2,1] = a[2,3] = 0 # remove 2 items on bottom row
del a[2,0] # alternative way to remove item
len(a)
str(a)
a.gravity() # apply gravity
str(a)
a.clear()
len(a)
str(a)
'''; testcode(code)
# ==============================================================================
