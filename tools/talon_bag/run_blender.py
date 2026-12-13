"""Run one Blender job at a time, at low priority, and never beside another heavy job.

    python tools/talon_bag/run_blender.py <script.py> [args for the script ...]

mavis's PC has frozen when several heavy jobs ran together (2026-12-11), so every Blender run of the Talon bag
pipeline goes through here:
  - a lock file lets only ONE of these runs exist at a time (others wait their turn);
  - it waits while Arma, hemtt or another Blender is running (another thread's job), up to WAIT_OTHERS seconds;
  - Blender runs below normal priority on a few threads, and is killed after LIMIT seconds.
The script gets its arguments after "--" (sys.argv[sys.argv.index("--") + 1:]) and tbl on its path.
"""
import msvcrt
import os
import subprocess
import sys
import time
from pathlib import Path

BLENDER = r"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
HERE = Path(__file__).resolve().parent
LOCK = Path(os.environ.get("TEMP", ".")) / "talon_bag_blender.lock"
HEAVY = ("arma3", "hemtt", "blender", "arma3_x64", "arma3server", "arma3server_x64")
THREADS = int(os.environ.get("TB_THREADS", "6"))
LIMIT = int(os.environ.get("TB_LIMIT", "900"))
WAIT_OTHERS = int(os.environ.get("TB_WAIT", "1800"))


def heavy_running():
    out = subprocess.run(["tasklist", "/fo", "csv", "/nh"], capture_output=True, text=True).stdout.lower()
    names = {line.split('","')[0].strip('"').rsplit(".exe", 1)[0] for line in out.splitlines() if line}
    return sorted(n for n in names if n in HEAVY)


def main():
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    script = Path(sys.argv[1]).resolve()
    with open(LOCK, "a+b") as lock:
        t0 = time.time()
        while True:                                   # our own runs, one at a time
            try:
                lock.seek(0)
                msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
                break
            except OSError:
                if time.time() - t0 > WAIT_OTHERS:
                    raise SystemExit("run_blender: another Talon bag Blender run held the lock for %d s" % WAIT_OTHERS)
                time.sleep(2)
        try:
            while True:                               # other threads' heavy jobs
                busy = heavy_running()
                if not busy:
                    break
                if time.time() - t0 > WAIT_OTHERS:
                    raise SystemExit("run_blender: gave up waiting for %s to finish" % ", ".join(busy))
                time.sleep(5)
            env = dict(os.environ, TB_ROOT=str(HERE), PYTHONPATH="")
            cmd = [BLENDER, "-b", "--factory-startup", "-t", str(THREADS), "--python-exit-code", "3",
                   "-P", str(script), "--"] + sys.argv[2:]
            flags = subprocess.BELOW_NORMAL_PRIORITY_CLASS | subprocess.CREATE_NO_WINDOW
            p = subprocess.Popen(cmd, env=env, creationflags=flags, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                 text=True, errors="replace")
            try:
                out, _ = p.communicate(timeout=LIMIT)
            except subprocess.TimeoutExpired:
                p.kill()
                out, _ = p.communicate()
                out += "\nrun_blender: killed after %d s" % LIMIT
            skip = ("Fra:", "Saved:", " Time:", "Blender quit", "DeprecationWarning", "Info: Baking map saved")
            for line in out.splitlines():
                if line.strip() and not any(s in line for s in skip):
                    print(line)
            print("run_blender: exit %s in %.1f s" % (p.returncode, time.time() - t0))
            sys.exit(p.returncode or 0)
        finally:
            lock.seek(0)
            msvcrt.locking(lock.fileno(), msvcrt.LK_UNLCK, 1)


if __name__ == "__main__":
    main()
