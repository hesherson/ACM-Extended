"""Observer video from the watch client's per-frame screenshots: python mkvideo.py <run folder> <out.mp4>
Each picture is shown for as long as it was on the observer's screen (CAP lines: diag_tickTime), one clip per caption
with the caption burned in, joined into one 30 fps mp4."""
import glob, os, subprocess, sys
FF = r"C:\Users\heshers\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-9.1-full_build\bin\ffmpeg.exe"
D, OUT = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
rpt = glob.glob(os.path.join(D, 'watch', '*.rpt'))[0]
SH = os.path.join(D, 'frames')
caps = []
for line in open(rpt, encoding='latin-1'):
    i = line.find('MPS|CAP|')
    if i >= 0:
        p = line[i:].strip().split('|')
        caps.append((int(p[2]), float(p[3]), p[5] if len(p) > 5 else ''))
work = os.path.join(D, 'video_work'); os.makedirs(work, exist_ok=True)
segs = []
for n, t, cap in caps:
    if not segs or segs[-1][0] != cap: segs.append([cap, []])
    segs[-1][1].append((n, t))
clips, total, shown, rate = [], 0.0, 0, []
for k, (cap, fr) in enumerate(segs):
    fr = [x for x in fr if os.path.exists(os.path.join(SH, 'v%d.png' % x[0]))]
    if len(fr) < 2: continue
    if any(cap.startswith(x) for x in os.environ.get('MKV_SKIP', '').split('|') if x): continue
    lst = os.path.join(work, 'seg%d.txt' % k)
    with open(lst, 'w') as f:
        for i, (n, t) in enumerate(fr):
            png = os.path.join(SH, 'v%d.png' % n)
            if not os.path.exists(png): continue
            dur = (fr[i + 1][1] - t) if i + 1 < len(fr) else 1 / 30
            dur = min(max(dur, 1 / 120), 0.5)
            f.write("file '%s'\nduration %.4f\n" % (png.replace('\\', '/'), dur)); total += dur; shown += 1
        if fr: f.write("file '%s'\n" % os.path.join(SH, 'v%d.png' % fr[-1][0]).replace('\\', '/'))
    if len(fr) > 1: rate.append((len(fr) - 1) / max(1e-3, fr[-1][1] - fr[0][1]))
    foot = os.path.join(work, 'foot.txt')
    open(foot, 'w', encoding='utf-8').write("Another player's view on a dedicated server")
    txt = os.path.join(work, 'cap%d.txt' % k)
    open(txt, 'w', encoding='utf-8').write(cap)
    clip = os.path.join(work, 'clip%d.mp4' % k)
    vf = ("scale=1280:720:flags=lanczos,fps=30,drawbox=x=0:y=0:w=iw:h=54:color=black@0.55:t=fill,"
          "drawtext=fontfile='C\\:/Windows/Fonts/arialbd.ttf':textfile='%s':fontcolor=white:fontsize=30:x=20:y=12,"
          "drawtext=fontfile='C\\:/Windows/Fonts/arial.ttf':textfile='%s':fontcolor=white@0.85:fontsize=20:x=20:y=h-34"
          % (txt.replace('\\', '/').replace(':', '\\:'), foot.replace('\\', '/').replace(':', '\\:')))
    subprocess.run([FF, '-y', '-loglevel', 'warning', '-f', 'concat', '-safe', '0', '-i', lst, '-vf', vf, '-c:v', 'libx264', '-crf', '18',
                    '-preset', 'medium', '-pix_fmt', 'yuv420p', clip], check=True)
    clips.append(clip)
cl = os.path.join(work, 'clips.txt')
open(cl, 'w').write(''.join("file '%s'\n" % c.replace('\\', '/') for c in clips))
subprocess.run([FF, '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', cl, '-c', 'copy', OUT], check=True)
print('video %s: %d pictures, %.1f s, observer captured %s pictures per second per clip' % (OUT, shown, total, ', '.join('%.0f' % r for r in rate)))
