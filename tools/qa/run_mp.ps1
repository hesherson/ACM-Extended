# Runs one multiplayer test mission: hidden dedicated server + clients on this PC.
#   .\run_mp.ps1 -Build <build or release folder> -Part a -Mission missions\mp\sked.VR -LimitMin 12 [-Helper] [-Rejoin] [-NoWatch]
# Analyse with: python analyse\smoke.py <run folder>. Output goes to %ACME_QA_RUNS%, or M:\ACME-qa-runs.
param([Parameter(Mandatory)][string]$Build,[Parameter(Mandatory)][ValidatePattern('^[a-z0-9]+$')][string]$Part,[Parameter(Mandatory)][string]$Mission,[double]$LimitMin=9,[switch]$Helper,[string]$WatchAfter='MPS\|join',[switch]$Rejoin,[switch]$NoWatch,[string]$JoinPattern='MPS\|join',[string]$DonePattern='MPS\|DONE',[string[]]$ExtraMods=@(),[int]$ServerFps=120,[switch]$ServerOnly)
# MP smoothness rig: dedicated server + "actor" client (runs the scripted drags) + "watch" client (logs what another
# player sees), all three on ONE separate window station (WindowStation.ps1): no window can take the user's focus, keyboard or
# cursor. Only the processes started here are ever stopped. Never touches the user's own Arma.
# B439 (run_mpv2): -Rejoin stops the helper client when the actor logs MPS|JIPGO and starts it again: it joins the
# mission in progress (JIP). The server drops a lost client after 5 s (disconnectTimeout).
$ErrorActionPreference='Stop'
$root=$PSScriptRoot
$runs=if ($env:ACME_QA_RUNS) {$env:ACME_QA_RUNS} else {'M:\ACME-qa-runs'}
New-Item -ItemType Directory $runs -Force | Out-Null
if (-not [IO.Path]::IsPathRooted($Mission)) { $Mission=Join-Path $root $Mission }
$arma='F:\Program Files (x86)\Steam\steamapps\common\Arma 3'
$rlog=Join-Path $runs ('mp_'+$Part+'.log')
function Log($m){ $l=(Get-Date -Format 'HH:mm:ss.fff')+' [mp] '+$m; try {[IO.File]::AppendAllText($rlog,$l+"`r`n")} catch {}; Write-Output $l }
. (Join-Path $root 'WindowStation.ps1')
Add-Type -AssemblyName System.Windows.Forms
if (Get-NetUDPEndpoint -LocalPort 2342 -ErrorAction SilentlyContinue) { throw 'port 2342 in use' }
$tag='mp'+$Part+(Get-Date -Format yyyyMMddHHmmss)
$out=Join-Path $runs $tag
New-Item -ItemType Directory $out -Force | Out-Null
$name=$tag+'.VR'; $dst=Join-Path $arma "MPMissions\$name"
if (Test-Path -LiteralPath $dst) {throw 'Mission exists'}
$cfg=Join-Path $out 'server.cfg'
@"
hostname="ACME mp smooth";
password="acmesm";
loopback=1;
kickDuplicate=0;
disconnectTimeout=5;
maxPlayers=8;
BattlEye=0;
verifySignatures=0;
persistent=1;
serverCommandPassword="acmepw";
allowedFilePatching=0;
localClient[]={"127.0.0.1"};
class Missions {class T {template="$name";difficulty="Regular";};};
"@ | Set-Content -LiteralPath $cfg -Encoding ascii
$vcfg=Join-Path $out 'video.cfg'
@('steamLanguage="";','language="English";','vsync=0;') | Set-Content $vcfg
$mods=(('CBA_A3','ace' | % {Join-Path $arma ("!Workshop\@"+$_)}) + ($ExtraMods | % {Join-Path $arma ("!Workshop\@"+$_)}) + $Build) -join ';'
$pids=@{}; $all=@(); $since=Get-Date; $made=$false; $done=$false; $bad=$null; $rejoined=$false
function Rpt($role){ Get-ChildItem -LiteralPath (Join-Path $out $role) -Filter '*.rpt' -ErrorAction SilentlyContinue | Select-Object -First 1 }
function RptCount($role,$pat){ $r=Rpt $role; if (!$r) {return 0}; try { $fs=[IO.File]::Open($r.FullName,'Open','Read','ReadWrite'); $sr=New-Object IO.StreamReader $fs; $t=$sr.ReadToEnd(); $sr.Close(); $fs.Close() } catch { return 0 }; return ([regex]::Matches($t,$pat)).Count }
function RptHas($role,$pat){ $r=Rpt $role; if (!$r) {return $false}; try { $fs=[IO.File]::Open($r.FullName,'Open','Read','ReadWrite'); $sr=New-Object IO.StreamReader $fs; $t=$sr.ReadToEnd(); $sr.Close(); $fs.Close() } catch { return $false }; return ($t -match $pat) }
function StartRole($role,$exe,$extra){
  $pf=Join-Path $out $role; New-Item -ItemType Directory $pf -Force | Out-Null
  $opts=(@(('"-profiles='+$pf+'"'),"-name=$role",('"-mod='+$mods+'"'))+$extra) -join ' '
  $p=[Ws47]::Start($desk,(Join-Path $arma $exe),$opts,$arma,$false); $pids[$role]=$p; $script:all+=$p; Log "$role pid $p"; $p }
# Not every start works: Steam refuses a game ("Invalid Steam ticket" in its log, 12 s after the start), gives it no ticket at all
# (it then stays in the main menu), or it crashes in the engine at that moment. Mostly after many starts on one day, when Steam's own
# stats_log.txt speaks of rate limiting. Without that game the run is worthless: it is closed and started again, three times at most,
# with a longer pause each time, and after that the run ends. The wait also keeps the starts of two games apart.
function StartClient($role,$extra){
  $in='\|join '+$role   # every mission's script logs this line when its player is in the game
  StartRole $role 'arma3_x64.exe' $extra | Out-Null
  foreach ($try in 1,2,3,4) {
    $t=(Get-Date).AddSeconds(60)
    $up={ [bool](Get-Process -Id $pids[$role] -ErrorAction SilentlyContinue) }
    while ((& $up) -and -not (RptHas $role $in) -and -not (RptHas $role 'Invalid Steam ticket') -and (Get-Date) -lt $t) { Start-Sleep 1 }
    $gone=-not (& $up)
    if (RptHas $role $in) { return }
    Log $(if ($gone) {"$role crashed while it started (try $try)"} elseif (RptHas $role 'Invalid Steam ticket') {"Steam refused $role (try $try)"} else {"$role stays in the menu (try $try)"})
    if ($try -eq 4) { throw "$role could not be started in four tries" }
    if ($try -lt 4) {
      try { Stop-Process -Id $pids[$role] -Force } catch {}
      Close-CrashReports $script:all $script:since
      Start-Sleep (15,45,90)[$try-1]
      Get-ChildItem -LiteralPath (Join-Path $out $role) -Filter '*.rpt' | Rename-Item -NewName { $_.Name + '.refused' }
      StartRole $role 'arma3_x64.exe' $extra | Out-Null
    }
  }
}
$script:rejoins=0
try {
  Copy-Item -LiteralPath $Mission -Destination $dst -Recurse
  $desk=[Ws47]::Create('x'); $made=$true
  if (-not $desk -or $desk -like 'WinSta0*') { throw "no separate window station ($desk)" }
  $fg0=[Ws47]::FgPid(); $clip0=[Ws47]::Clip()
  Log "desktop $desk; user foreground $fg0; clip $clip0; mods $mods"
  StartRole 'server' 'arma3server_x64.exe' @('-port=2342','-autoInit',('"-config='+$cfg+'"'),('-limitFPS='+$ServerFps)) | Out-Null
  Start-Sleep 25
  $client=@('-connect=127.0.0.1','-port=2342','-password=acmesm','-noSound','-noSplash','-noPause','-skipIntro','-window','-x=960','-y=540','-limitFPS=60',('"-cfg='+$vcfg+'"'))
  # -ServerOnly: no player at all, the mission runs on the server and logs its DONE line there (no Steam ticket needed)
  $lead=if ($ServerOnly) {'server'} else {'actor'}
  if ($ServerOnly) { $NoWatch=$true; $Helper=$false } else {
  StartClient 'actor' $client
  $t=(Get-Date).AddSeconds(150)
  while (-not (RptHas 'actor' $JoinPattern) -and (Get-Date) -lt $t) { Start-Sleep 2 }
  if (-not (RptHas 'actor' $JoinPattern)) { throw 'actor did not join' }
  Log 'actor joined'
  }
  if ($Helper) { StartClient 'helper' $client }
  if ($WatchAfter -ne 'MPS\|join') {
    $t=(Get-Date).AddMinutes($LimitMin)
    while (-not (RptHas 'actor' $WatchAfter) -and (Get-Date) -lt $t) { Start-Sleep 2; foreach ($k in @($pids.Keys)) { if (!(Get-Process -Id $pids[$k] -ErrorAction SilentlyContinue)) { throw "$k exited" } } }
    if (-not (RptHas 'actor' $WatchAfter)) { throw 'actor never asked for the watcher' }
    Log 'watcher asked for'
  }
  if (-not $NoWatch) {
  # the observer films (SQF screenshots, 1280x720); the server's process and UDP counters are sampled once a second
  $wcl=$client
  $mv=Start-Process python -ArgumentList @(('"'+(Join-Path $root 'analyse\shotmover.py')+'"'),('"'+(Join-Path $out 'watch\Users\watch\Screenshots')+'"'),('"'+(Join-Path $out 'frames')+'"')) -WindowStyle Hidden -PassThru
  $script:mvpid=$mv.Id; Log "shot mover pid $($mv.Id)"
  StartClient 'watch' $wcl
  }
  $sv='arma3server_x64'
  $tp=Start-Process typeperf -ArgumentList @(('"\Process('+$sv+')\% Processor Time"'),('"\Process('+$sv+')\IO Other Bytes/sec"'),('"\Process('+$sv+')\IO Write Bytes/sec"'),('"\Process('+$sv+')\IO Read Bytes/sec"'),('"\Process('+$sv+')\Private Bytes"'),'"\UDPv4\Datagrams Sent/sec"','"\UDPv4\Datagrams Received/sec"','-si','1','-f','CSV','-o',('"'+(Join-Path $out 'perf.csv')+'"'),'-y') -WindowStyle Hidden -PassThru
  $script:tpid=$tp.Id; Log "typeperf pid $($tp.Id)"
  $limit=(Get-Date).AddMinutes($LimitMin); $lastClip=$clip0; $lastFg=$fg0
  while ((Get-Date) -lt $limit) {
    Start-Sleep -Milliseconds 500
    $clip=[Ws47]::Clip(); $fg=[Ws47]::FgPid()
    if ($clip -ne $lastClip) { Log "cursor clip changed to $clip"; $lastClip=$clip }
    if ($fg -ne $lastFg) { $lastFg=$fg; if ($pids.Values -contains $fg) { $bad='a test process came to the foreground'; break } }
    if ($Rejoin -and $Helper -and ((RptCount 'actor' 'MPS\|JIPGO') -gt $script:rejoins)) {
      $script:rejoins++
      $hp=$pids['helper']; Log "helper leaves for the rejoin (pid $hp)"
      try { Stop-Process -Id $hp -Force } catch {}
      Start-Sleep 8
      StartRole 'helper' 'arma3_x64.exe' $client | Out-Null
      $rejoined=$true
    }
    foreach ($k in @($pids.Keys)) { if (!(Get-Process -Id $pids[$k] -ErrorAction SilentlyContinue)) { $bad="$k exited"; break } }
    if ($bad) { break }
    if (RptHas $lead $DonePattern) { $done=$true; Log 'DONE'; Start-Sleep 4; break }
  }
  if ($bad) { Log "STOP: $bad" }
  if (-not $done -and -not $bad) { Log 'time limit' }
} finally {
  if ($script:mvpid) { Start-Sleep 2; if (Get-Process -Id $script:mvpid -ErrorAction SilentlyContinue) { try { Stop-Process -Id $script:mvpid -Force } catch {}; Log "stopped mover" } }
  if ($script:tpid -and (Get-Process -Id $script:tpid -ErrorAction SilentlyContinue)) { try { Stop-Process -Id $script:tpid -Force } catch {}; Log "stopped typeperf" }
  foreach ($k in @($pids.Keys)) { $p=$pids[$k]; if (Get-Process -Id $p -ErrorAction SilentlyContinue) { try { Stop-Process -Id $p -Force } catch {}; Log "stopped $k $p" } }
  Start-Sleep 2
  Close-CrashReports $all $since
  if ($made) { [Ws47]::Close(); Log 'window station closed' }
  if (Test-Path -LiteralPath $dst) { Remove-Item -LiteralPath $dst -Recurse -Force; Log 'mission removed' }
  Log "finished=$done out=$out"
}
