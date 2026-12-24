"""Keep Arma's Screenshots folder under its 250 MB limit: move each finished picture to <dest> (python shotmover.py <src> <dest>)."""
import os, shutil, sys, time
src, dst = sys.argv[1], sys.argv[2]
os.makedirs(dst, exist_ok=True)
end = time.time() + 3600
while time.time() < end:
    try:
        for n in os.listdir(src):
            p = os.path.join(src, n)
            try:
                if time.time() - os.path.getmtime(p) > 0.4:
                    shutil.move(p, os.path.join(dst, n))
            except OSError:
                pass
    except FileNotFoundError:
        pass
    time.sleep(0.25)
