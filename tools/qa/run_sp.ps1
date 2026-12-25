# Runs one single-player test mission in a hidden Arma and waits for its DONE line.
#   .\run_sp.ps1 -Mission missions\sp\equipment.VR -Part a -Build <build or release folder> -DonePattern 'MPS\|DONE'
# -Overlay copies more files over the mission (the Testing Zone rig: -Mission ..\..\addons\mission\ACM_TestZone.VR
# -Overlay missions\sp\testzone). Output goes to %ACME_QA_RUNS%, or M:\ACME-qa-runs.
param([Parameter(Mandatory)][string]$Mission,[Parameter(Mandatory)][ValidatePattern('^[a-z0-9]+$')][string]$Part,[int]$W=1920,[int]$H=1080,[double]$LimitMin=7,
      [Parameter(Mandatory)][string]$Build,[string]$DonePattern='VW\| DONE',[int]$Msaa=8,[switch]$FullCfg,[string]$Overlay='',[string[]]$ExtraMods=@(),[int]$FpsCap=60)
# The test Arma runs on its own WINDOW STATION (WindowStation.ps1), not on a hidden desktop of WinSta0.
# Measured on this PC: from a hidden desktop of WinSta0 ClipCursor succeeds (that is what pulled the cursor into a
# box); from another window station ClipCursor is refused (error 5) and GetCursorPos fails (1459).
# This runner reads the user's cursor clip, cursor and foreground window 10x a second (read only) and stops Arma at once
# if the clip becomes a rectangle of the test window's kind or a test process comes to the foreground.
$ErrorActionPreference='Stop'
$root=$PSScriptRoot
$runs=if ($env:ACME_QA_RUNS) {$env:ACME_QA_RUNS} else {'M:\ACME-qa-runs'}
New-Item -ItemType Directory $runs -Force | Out-Null
if (-not [IO.Path]::IsPathRooted($Mission)) { $Mission=Join-Path $root $Mission }
if ($Overlay -and -not [IO.Path]::IsPathRooted($Overlay)) { $Overlay=Join-Path $root $Overlay }
$arma='F:\Program Files (x86)\Steam\steamapps\common\Arma 3'
$rlog=Join-Path $runs ('sp_'+$Part+'.log')
function Log($m){ $l=(Get-Date -Format 'HH:mm:ss.fff')+' [run] '+$m; try {[IO.File]::AppendAllText($rlog,$l+"`r`n")} catch {}; Write-Output $l }
. (Join-Path $root 'WindowStation.ps1')
Add-Type -AssemblyName System.Windows.Forms
$names='arma3_x64','arma3','arma3server_x64','arma3server'
if ($o=Get-Process $names -ErrorAction SilentlyContinue) { Log "other arma process running (left alone): $(($o | % {"$($_.ProcessName):$($_.Id)"}) -join ' ')" }
$world=($Mission.TrimEnd('\','/') -split '\.')[-1]
$tag='sp'+$Part+(Get-Date -Format yyyyMMddHHmmss)
$out=Join-Path $runs $tag
$pf=Join-Path $out 'Users/Edge'
New-Item -ItemType Directory $pf -Force | Out-Null
@('maxScreenShotFolderSizeMB=12000;','ppRotBlur=0;','ppRadialBlur=0;','ppDOF=0;','ppBloom=0;','ppBlur=0;','depthOfField=0;',
  'anisoFilter=16;','textureQuality=3;','shadowQuality=4;','shadowZDistance=100;','sceneComplexity=1300000;','viewDistance=3000;','preferredObjectViewDistance=2000;','terrainGrid=6.25;') | Set-Content (Join-Path $pf 'Edge.Arma3Profile')
$cfg=Join-Path $out 'video.cfg'
@('steamLanguage="";','language="English";','forcedAdapterId=-1;','displayMode=2;','winX=0;','winY=0;',"winWidth=$W;","winHeight=$H;","winDefWidth=$W;","winDefHeight=$H;",
  "fullScreenWidth=$W;","fullScreenHeight=$H;",'refresh=60;',"renderWidth=$W;","renderHeight=$H;","multiSampleCount=$Msaa;",'multiSampleQuality=0;','particlesQuality=2;','HDRPrecision=8;',
  'vsync=0;','AToC=11;','cloudsQuality=3;','dynamicLightsQuality=4;','PPAA=8;','ppSSAO=9;','ppCaustics=1;','ppHaze=0;','tripleBuffering=0;','ppBloom=0;','ppRotBlur=0;','ppRadialBlur=0;','ppDOF=0;','ppSharpen=1;') | Set-Content $cfg
if (-not $FullCfg) { @('steamLanguage="";','language="English";','vsync=0;') | Set-Content $cfg }
$name=$tag+'.'+$world; $dst=Join-Path $arma "Missions\$name"
if (Test-Path -LiteralPath $dst) {throw 'Mission exists'}
$mods=(('CBA_A3','ace' | % {Join-Path $arma ("!Workshop\@"+$_)}) + ($ExtraMods | % {if ([IO.Path]::IsPathRooted($_)) {$_} else {Join-Path $arma ("!Workshop\@"+$_)}}) + $Build) -join ';'
$apid=0; $since=Get-Date; $done=$false; $bad=$null; $made=$false
$watch=Join-Path $out 'watch.log'
function W($m){ try {[IO.File]::AppendAllText($watch,(Get-Date -Format 'HH:mm:ss.fff')+' '+$m+"`r`n")} catch {} }
try {
 Copy-Item -LiteralPath $Mission -Destination $dst -Recurse
 if ($Overlay) { Copy-Item -Path (Join-Path $Overlay '*') -Destination $dst -Recurse -Force }
 # the Testing Zone's own init.sqf knows nothing of the checks laid over it: start them from the copy
 if ($Overlay -and (Test-Path -LiteralPath (Join-Path $dst 'tqa.sqf'))) { [IO.File]::AppendAllText((Join-Path $dst 'init.sqf'), "`r`nif (hasInterface) then {[] execVM 'tqa.sqf'};`r`n") }
 Log "mission $Mission -> $dst; mods $mods"
 $desk=[Ws47]::Create('x'); $made=$true
 if (-not $desk -or $desk -like 'WinSta0*') { throw "no separate window station ($desk)" }
 Log "window station desktop: $desk"
 $fg0=[Ws47]::FgPid(); $clip0=[Ws47]::Clip()
 Log "user before launch: foreground pid $fg0 $((Get-Process -Id $fg0 -ErrorAction SilentlyContinue).ProcessName); clip $clip0; cursor $([Ws47]::Cursor()); virtual screen $([System.Windows.Forms.SystemInformation]::VirtualScreen)"
 $opts=@('-noSound','-skipIntro','-noPause','-noSplash','-window',('-limitFPS='+$FpsCap),"-x=$W","-y=$H",('"-profiles='+$out+'"'),('"-cfg='+$cfg+'"'),'-name=Edge',('"-mod='+$mods+'"'),('"-init=playMission['''','''+$name+''',true]"')) -join ' '
 $apid=[Ws47]::Start($desk,(Join-Path $arma 'arma3_x64.exe'),$opts,$arma,$false)
 Log "arma pid $apid started on $desk"
 $limit=(Get-Date).AddMinutes($LimitMin); $lastLen=0; $stillSince=Get-Date; $lastClip=$clip0; $lastFg=$fg0; $n=0; $clipChanges=0; $fgChanges=0; $nextRpt=Get-Date
 W "start clip $clip0 fg $fg0"
 while ($true) {
  Start-Sleep -Milliseconds 100
  $n++
  $clip=[Ws47]::Clip(); $fg=[Ws47]::FgPid()
  if ($clip -ne $lastClip) {
   $clipChanges++; $k=$clip.Split(',') | % {[int]$_}; $cw=$k[2]-$k[0]; $ch=$k[3]-$k[1]
   $v=[System.Windows.Forms.SystemInformation]::VirtualScreen
   $isVirtual=($k[0] -eq $v.Left -and $k[1] -eq $v.Top -and $k[2] -eq $v.Right -and $k[3] -eq $v.Bottom)
   $like=(-not $isVirtual) -and (($k[0] -eq 8 -and $k[1] -eq 1) -or ($cw -ge $W -and $cw -le $W+40 -and $ch -ge $H -and $ch -le $H+60))
   W "cursor clip $clip (cursor $([Ws47]::Cursor())) virtual=$isVirtual test-window-like=$like"
   $lastClip=$clip
   if ($like) { $bad="cursor clip became $clip"; break }
  }
  if ($fg -ne $lastFg) { $fgChanges++; $lastFg=$fg; W "foreground pid $fg $((Get-Process -Id $fg -ErrorAction SilentlyContinue).ProcessName)"; if ($fg -eq $apid) { $bad='the test Arma came to the foreground'; break } }
  if ((Get-Date) -lt $nextRpt) { continue }
  $nextRpt=(Get-Date).AddSeconds(1)
  if (!(Get-Process -Id $apid -ErrorAction SilentlyContinue)) { Log 'arma exited by itself'; break }
  $r=Get-ChildItem -LiteralPath $out -Filter '*.rpt' -ErrorAction SilentlyContinue | Select-Object -First 1
  if ($r) {
   $r.Refresh()
   try { $fs=[IO.File]::Open($r.FullName,'Open','Read','ReadWrite'); $sr=New-Object IO.StreamReader $fs; $txt=$sr.ReadToEnd(); $sr.Close(); $fs.Close() } catch { $txt='' }
   if ($txt -match $DonePattern) { $done=$true; Log 'mission DONE'; Start-Sleep 3; break }
   if ($txt.Length -ne $lastLen) {$lastLen=$txt.Length; $stillSince=Get-Date} elseif (((Get-Date)-$stillSince).TotalSeconds -gt 120) { Log 'RPT stalled 120 s'; break }
  } elseif (((Get-Date)-$stillSince).TotalSeconds -gt 60) { Log 'no RPT after 60 s'; break }
  if ((Get-Date) -gt $limit) { Log 'time limit'; break }
 }
 if ($bad) { Log "STOPPING ARMA: $bad" }
} finally {
 if ($apid -and (Get-Process -Id $apid -ErrorAction SilentlyContinue)) { try { Stop-Process -Id $apid -Force; (Get-Process -Id $apid -ErrorAction SilentlyContinue) | % { $_.WaitForExit(10000) | Out-Null } } catch {}; Log "stopped my arma pid $apid" }
 if ($apid) { Close-CrashReports @($apid) $since }
 Log "watch: samples $n; clip changes $clipChanges; foreground changes $fgChanges; stopped for the cursor: $([bool]$bad) $bad; clip now $([Ws47]::Clip())"
 if ($made) { [Ws47]::Close(); Log 'window station closed' }
 if (Test-Path -LiteralPath $dst) { Remove-Item -LiteralPath $dst -Recurse -Force; Log 'mission folder removed from the game' }
 Log "finished=$done; my arma running: $([bool]($apid -and (Get-Process -Id $apid -ErrorAction SilentlyContinue)))"
}
Log "out: $out; png: $((Get-ChildItem -Path $out -Recurse -Filter '*.png').Count); dumps: $((Get-ChildItem -Path $out -Recurse -Filter '*.mdmp').Count)"
