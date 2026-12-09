"""Optional pump bridge for a loaded carrier, in millimetres above the fabric."""
from build_qtts_set import housing, pipe, emit, col

FRAME = col(.11,.135,.10)
PAD = col(.055,.055,.05)

def shelf(mesh, detail):
    for side in (-1,1):
        x = side*101
        for y in (-149,149):
            pipe(mesh,[[x,1,y],[x,230,y]],4.5,FRAME)
            pipe(mesh,[[x,.8,y-12],[x,.8,y+12]],3,PAD)
        pipe(mesh,[[x,231,-155],[x,231,155]],5,FRAME)
    for y in (-148,0,148):
        pipe(mesh,[[-102,230,y],[102,230,y]],4.5,FRAME)
    # Two longitudinal runners support the feet, leaving the screen sides open.
    for x in (-65,65):
        housing(mesh,x,235,0,39,6,315,2.3,PAD)

if __name__ == "__main__":
    emit("litter_pump_shelf",shelf)
