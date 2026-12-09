# Hidden test Arma: `Start-HiddenArma.ps1`

The test Arma runs on its own Windows desktop, `WinSta0\acme_qa_<pid>`. The launcher never switches to that desktop.

A process on a desktop that is not the input desktop cannot activate a window on the user's desktop. It does not get the user's keyboard or mouse, and it cannot move or clip their cursor.

So a test Arma started this way cannot take focus or the mouse, whatever it does at startup. That covers the splash, Steam, D3D device creation and its own `SetForegroundWindow` and `ClipCursor` calls.

## What took the mouse before

The old runners started Arma on the user's desktop with `SW_SHOWNOACTIVATE` and a position off-screen. They also ran a watchdog that pushed focus back to the user.

**Arma activated its own window anyway.**
- `SW_SHOWNOACTIVATE` only covers the first show. The engine activates its window when it creates the D3D device and when it enters the mission, about 8 s and 60 to 70 s in.
- When Arma's window is active, it captures the mouse in windowed mode: the cursor is clipped and hidden.

**The watchdog then took focus a second time.** It called `AttachThreadInput`, `SetForegroundWindow` and `BringWindowToTop`, aimed at the window that had been in front when the test started. If the user had moved on since, that put them back in a window they had left.

**Several runners at once made it worse.** With two or three test threads running, each watchdog fought the others' Armas.

**Mission scripts.** `setMousePosition` (used for ACE menu stills) only reaches the OS cursor when Arma has focus. On the hidden desktop it cannot touch the user's cursor.

## Use

```powershell
. F:\ACM-Extended\_review\sked-field\source\tools\qa\Start-HiddenArma.ps1
$qa    = New-QaDesktop
$proof = Start-QaProof $qa "$out\proof.log"
$apid  = Start-QaProcess $qa "$arma\arma3_x64.exe" $armaArgs $arma
Add-QaProofPid $proof $apid
# helpers that must reach the test window (a PrintWindow recorder, ffmpeg) start on the same desktop:
$rpid  = Start-QaProcess $qa 'python.exe' "`"$root\recorder.py`" $apid `"$out`" `"$out`"" $root -NoWindow
Add-QaProofPid $proof $rpid
# ... wait for the mission's DONE line in the RPT ...
Stop-QaProcess $apid      # only a pid you started
Stop-QaProof $proof       # returns the summary line
Close-QaDesktop $qa
```

- Keep `-window -noPause -noSplash -skipIntro` in the Arma arguments. BattlEye stays off (no `-useBE`).
- `Get-QaWindows $qa` lists the windows on the hidden desktop. `EnumWindows` from the user's desktop does not see them.
- Do not add a focus watchdog. There is nothing for it to do, and calling `SetForegroundWindow` on the user's desktop is what took the mouse before.
- Clicks or cursor moves a test needs go through script in the engine (`setMousePosition`, ACE functions), or `PostMessage` from a helper started on the hidden desktop. Never real input.

## Proof log

`Start-QaProof` samples the user's desktop five times a second, from the runner's own thread. It records:
- the foreground window and its process;
- the cursor position and clip rectangle;
- the input desktop's name.

It writes a line on each change. `Stop-QaProof` returns a summary like this:

`samples N; foreground changes F, of them to a test process 0; cursor moved in C samples (the user's own hand); clip changes K; input desktop other than Default 0`

A clean run has:
- 0 foreground changes to a test process;
- the input desktop always `Default`.

Foreground, cursor and clip changes that do happen come from the user's own use. Their game clips the cursor itself, for example.
