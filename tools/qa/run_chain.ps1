# Runs many multiplayer missions one after the other with the SAME test players: every player starts, and asks Steam for a ticket, once.
# (run_mp.ps1 starts all games anew for each mission. On 25 December Steam refused most of those starts.)
#   .\run_chain.ps1 -Build <release folder> -List chain.txt [-Name a] [-NoWatch]
# chain.txt: one line for each mission, part#mission folder#letters of its log lines#time limit in minutes, for example
#   syna#missions/mp/sync.VR#SYN#12
# A mission that asks for it (JIPGO in the actor's log) gets its helper thrown out and back in, as -Rejoin of run_mp.ps1 does.
# Every mission begins with a roll call: a player who is missing is started again, and the mission begins anew. That happens at about two
# of five changes, so keep the list short: most missions take several blocks at once (misbcde = blocks B to E of misuse.VR).
# Missions that need other mods still go through run_mp.ps1.
# Output: <runs>\chain<Name><time>\<part>\{server,actor,helper,watch}\*.rpt, the logs cut at the missions' borders, so that the analysers
# of run_mp.ps1 read each part like a run of its own; result.txt has one line for each part.
param([Parameter(Mandatory)][string]$Build,[Parameter(Mandatory)][string]$List,[ValidatePattern('^[a-z0-9]*$')][string]$Name='',[switch]$NoWatch,[int]$ServerFps=120,[int]$Tries=40)
$ErrorActionPreference='Stop'
$root=$PSScriptRoot
$runs=if ($env:ACME_QA_RUNS) {$env:ACME_QA_RUNS} else {'M:\ACME-qa-runs'}
New-Item -ItemType Directory $runs -Force | Out-Null
$arma='F:\Program Files (x86)\Steam\steamapps\common\Arma 3'
$stamp=Get-Date -Format yyyyMMddHHmmss
$out=Join-Path $runs ('chain'+$Name+$stamp)
New-Item -ItemType Directory $out | Out-Null
function Log($m){ $l=(Get-Date -Format 'HH:mm:ss.fff')+' [chain] '+$m; try {[IO.File]::AppendAllText((Join-Path $out 'chain.log'),$l+"`r`n")} catch {}; Write-Output $l }
. (Join-Path $root 'WindowStation.ps1')
Add-Type -AssemblyName System.Windows.Forms
if (Get-NetUDPEndpoint -LocalPort 2342 -ErrorAction SilentlyContinue) { throw 'port 2342 in use' }
$roles=@('actor','helper'); if (-not $NoWatch) { $roles+='watch' }
$parts=@([pscustomobject]@{part='lobby';mission=(Join-Path $root 'missions\mp\chain_lobby.VR');tag='CHN';limit=0})
foreach ($l in Get-Content -LiteralPath $List) {
  if (-not $l.Trim() -or $l.StartsWith('//')) { continue }
  $f=$l.Trim().Split('#'); $m=if ([IO.Path]::IsPathRooted($f[1])) {$f[1]} else {Join-Path $root $f[1]}
  if ($f[0] -notmatch '^[a-z0-9]+$' -or -not (Test-Path -LiteralPath (Join-Path $m 'mission.sqm'))) { throw "not a mission: $l" }
  $parts+=[pscustomobject]@{part=$f[0];mission=$m;tag=$f[2];limit=[double]$f[3]}
}
if ($parts.Count -lt 2) { throw 'nothing in the list' }
foreach ($p in $parts) { $p | Add-Member name ('mp'+$p.part+$stamp+'.VR') }
$pids=@{}; $all=@(); $since=Get-Date; $made=$false; $copies=@(); $bad=$null
function Text($role){ $t=''; foreach ($r in Get-ChildItem -LiteralPath (Join-Path $out $role) -File -ErrorAction SilentlyContinue | Where-Object { $_.Extension -eq '.rpt' } | Select-Object -First 1) {
  try { $fs=[IO.File]::Open($r.FullName,'Open','Read','ReadWrite'); $sr=New-Object IO.StreamReader $fs; $t=$sr.ReadToEnd(); $sr.Close(); $fs.Close() } catch {} }; return $t }
function Up($role){ [bool](Get-Process -Id $pids[$role] -ErrorAction SilentlyContinue) }
function StartRole($role,$exe,$extra){
  $pf=Join-Path $out $role; New-Item -ItemType Directory $pf -Force | Out-Null
  $opts=(@(('"-profiles='+$pf+'"'),"-name=$role",('"-mod='+$mods+'"'))+$extra) -join ' '
  $p=[Ws47]::Start($desk,(Join-Path $arma $exe),$opts,$arma,$false); $pids[$role]=$p; $script:all+=$p; Log "$role pid $p" }
# A start that Steam refuses costs nothing but time here: the others wait in the lobby mission. (25 December, 124 starts: one in three
# got in, no matter whether the last try was 30 seconds or five minutes ago; within 20 seconds it was one in nine.)
function StartClient($role){
  for ($try=1; $try -le $Tries; $try++) {
    StartRole $role 'arma3_x64.exe' $client
    $t=(Get-Date).AddSeconds(75)
    do { Start-Sleep 1; $x=Text $role; $in=$x -match ('\|join '+$role) } while ((Up $role) -and -not $in -and $x -notmatch 'Invalid Steam ticket' -and (Get-Date) -lt $t)
    if ($in) { Log "$role is in (try $try)"; return }
    Log $(if (-not (Up $role)) {"$role crashed while it started (try $try)"} elseif ($x -match 'Invalid Steam ticket') {"Steam refused $role (try $try)"} else {"$role stays in the menu (try $try)"})
    try { Stop-Process -Id $pids[$role] -Force } catch {}
    Close-CrashReports $script:all $script:since
    if (-not (Up 'server')) { throw 'server exited' }
    if ($try -lt $Tries) { Start-Sleep 22 }
    Get-ChildItem -LiteralPath (Join-Path $out $role) -File | Where-Object { $_.Extension -eq '.rpt' } | Rename-Item -NewName { $_.Name + '.refused' }
  }
  throw "$role could not be started in $Tries tries"
}
try {
  for ($i=0; $i -lt $parts.Count; $i++) {
    $p=$parts[$i]; $dst=Join-Path $arma ('MPMissions\'+$p.name)
    if (Test-Path -LiteralPath $dst) { throw "exists: $dst" }
    Copy-Item -LiteralPath $p.mission -Destination $dst -Recurse; $copies+=$dst
    # its DONE line also tells the server that it is over
    $told=if ($p.part -eq 'lobby') {1} else {0}
    foreach ($s in Get-ChildItem -LiteralPath $dst -Filter '*.sqf') {
      $a=[IO.File]::ReadAllText($s.FullName); $b=$a
      $b=[regex]::Replace($b,'(\w+_log = \{diag_log text \("\w+\|" \+ _this\))\}','$1; if (profileName == "actor" && {(_this select [0, 4]) == "DONE"}) then {CHN_over = true; publicVariableServer "CHN_over"}}')
      $b=[regex]::Replace($b,'(diag_log text format \["\w+\|DONE\|[^;]*;)','$1 if (profileName == "actor") then {CHN_over = true; publicVariableServer "CHN_over"};')
      if ($b -ne $a) { [IO.File]::WriteAllText($s.FullName,$b); $told++ }
    }
    if (-not $told) { throw "$($p.part): no DONE line that could be read" }
    $next=if ($i+1 -lt $parts.Count) {$parts[$i+1].name} else {''}
    @"
// written by run_chain.ps1
diag_log text "CHN|start|$($p.part)";
// All players enter a mission of the chain at once. What one says about himself in its first second is lost for a machine that is
// still reading the mission (the load test waited 700 s for its observer): everybody says it three times more, and answers the
// server's roll call. (On 25 December the server went on without a word when nothing came any more from one player.)
if (hasInterface) then {
    "CHN_void" addPublicVariableEventHandler {diag_log text "CHN|void|$($p.part)"};
    [] spawn {
        waitUntil {sleep 0.2; !isNull player && {time > 0}};
        diag_log text ("CHN|join " + profileName);
        private _mine = [format ["_%1in", profileName], format ["_in_%1", profileName], "_actor", "mpx_helperunit"];
        _mine = _mine select {(_x find profileName) >= 0};
        {
            uiSleep _x;
            CHN_here = profileName; publicVariableServer "CHN_here";
            {publicVariable _x} forEach ((allVariables missionNamespace) select {
                private _n = toLowerANSI _x;
                (_n select [0, 4]) in ["bwk_", "gas_", "lft_", "lod_", "mis_", "mpx_"] && {(_mine findIf {_n find _x >= 0}) >= 0} && {!isNil _x}
            });
        } forEach [1, 7, 7, 15, 30];
    };
};
if (isServer) then {
    CHN_heard = [];
    "CHN_here" addPublicVariableEventHandler {CHN_heard pushBackUnique (_this select 1)};
    [] spawn {
        private _all = [$(($roles | ForEach-Object {'"'+$_+'"'}) -join ', ')];
        private _t = diag_tickTime; private _void = false; private _players = {{!(_x isKindOf "HeadlessClient_F")} count allPlayers};
        if ("$($p.part)" == "lobby") then {
            waitUntil {sleep 1; (_all - CHN_heard) isEqualTo []}; sleep 5; CHN_over = true;
        } else {
            // (its time runs from the first player's arrival)
            waitUntil {sleep 1; (call _players) > 0}; _t = diag_tickTime; private _used = 0;
            waitUntil {sleep 1; (_all - CHN_heard) isEqualTo [] || {!isNil "CHN_over"} || {diag_tickTime - _t > 40}};
            if ((_all - CHN_heard) isNotEqualTo [] && {isNil "CHN_over"}) exitWith {_void = true};
            // (and stands still while one of them joins again: Steam may refuse him many times)
            waitUntil {sleep 1; if ((call _players) >= $($roles.Count)) then {_used = _used + 1}; !isNil "CHN_over" || {_used > $([int](60*$p.limit))}};
        };
        // Somebody was left behind or is silent. His connection never recovers (seen in 72 mission changes, also without our mod: "Packets
        // acknowledged in an incorrect order"), so the runner starts his game again, and then the mission begins anew.
        if (_void) exitWith {
            {private _i = getUserInfo _x; diag_log text format ["CHN|user|%1|client state %2|owner %3|unit %4", _i param [3, "?"], _i param [6, -1], _i param [1, -1], _i param [10, objNull]]} forEach allUsers;
            diag_log text format ["CHN|missing|$($p.part)|%1", _all - CHN_heard];
            {diag_log text ("CHN|deaf|" + _x)} forEach (_all - CHN_heard);
            waitUntil {sleep 1; (_all - CHN_heard) isEqualTo [] || {diag_tickTime - _t > 3000}};
            CHN_void = true; publicVariable "CHN_void"; diag_log text "CHN|void|$($p.part)";
            sleep 3;
            "acmepw" serverCommand "#mission $($p.name) Regular";
        };
        diag_log text format ["CHN|end|$($p.part)|%1|%2 s", ["time limit", "done"] select (!isNil "CHN_over"), round (diag_tickTime - _t)];
        sleep 5;
        // nobody is left behind: the next mission would wait for a player who is still outside, and test nothing
        private _w = diag_tickTime;
        waitUntil {sleep 1; (call _players) >= $($roles.Count) || {diag_tickTime - _w > 2700}};
        if ("$next" != "") then {"acmepw" serverCommand "#mission $next Regular"} else {diag_log text "CHN|all over"};
    };
};
"@ | Set-Content -LiteralPath (Join-Path $dst 'chain.sqf') -Encoding ascii
    [IO.File]::AppendAllText((Join-Path $dst 'init.sqf'),"`r`ncall compile preprocessFileLineNumbers ""chain.sqf"";`r`n")
  }
  $cfg=Join-Path $out 'server.cfg'
  @"
hostname="ACME mp chain";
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
class Missions {class T {template="$($parts[0].name)";difficulty="Regular";};};
"@ | Set-Content -LiteralPath $cfg -Encoding ascii
  $vcfg=Join-Path $out 'video.cfg'
  @('steamLanguage="";','language="English";','vsync=0;') | Set-Content $vcfg
  $mods=(('CBA_A3','ace' | % {Join-Path $arma ("!Workshop\@"+$_)}) + $Build) -join ';'
  $client=@('-connect=127.0.0.1','-port=2342','-password=acmesm','-noSound','-noSplash','-noPause','-skipIntro','-window','-x=960','-y=540','-limitFPS=60',('"-cfg='+$vcfg+'"'))
  $desk=[Ws47]::Create('x'); $made=$true
  if (-not $desk -or $desk -like 'WinSta0*') { throw "no separate window station ($desk)" }
  Log "desktop $desk; $($parts.Count-1) missions; mods $mods"
  StartRole 'server' 'arma3server_x64.exe' @('-port=2342','-autoInit',('"-config='+$cfg+'"'),('-limitFPS='+$ServerFps))
  Start-Sleep 20
  foreach ($r in $roles) { StartClient $r }
  if (-not $NoWatch) {
    $mv=Start-Process python -ArgumentList @((Join-Path $root 'analyse\shotmover.py'),('"'+(Join-Path $out 'watch\Users\watch\Screenshots')+'"'),('"'+(Join-Path $out 'frames')+'"')) -WindowStyle Hidden -PassThru
  }
  $sv='arma3server_x64'
  $tp=Start-Process typeperf -ArgumentList @(('"\Process('+$sv+')\% Processor Time"'),('"\Process('+$sv+')\IO Other Bytes/sec"'),('"\Process('+$sv+')\IO Write Bytes/sec"'),('"\Process('+$sv+')\IO Read Bytes/sec"'),('"\Process('+$sv+')\Private Bytes"'),'"\UDPv4\Datagrams Sent/sec"','"\UDPv4\Datagrams Received/sec"','-si','1','-f','CSV','-o',('"'+(Join-Path $out 'perf.csv')+'"'),'-y') -WindowStyle Hidden -PassThru
  $seen=0; $gone=0; $deaf=0; $last=Get-Date; $slack=3600
  while ($true) {
    Start-Sleep 2
    foreach ($k in @($pids.Keys)) { if (-not (Up $k)) { $bad="$k exited"; break } }
    if ($bad) { break }
    if ($pids.Values -contains [Ws47]::FgPid()) { $bad='a test process came to the foreground'; break }
    $silent=[regex]::Matches((Text 'server'),'CHN\|deaf\|(\w+)')
    if ($silent.Count -gt $deaf) {
      if ($silent.Count -gt 60) { $bad='players fall silent again and again'; break }
      for ($j=$deaf; $j -lt $silent.Count; $j++) {
        $r=$silent[$j].Groups[1].Value; Log "the server does not hear $r (pid $($pids[$r])): his game starts again"
        try { Stop-Process -Id $pids[$r] -Force } catch {}
        Start-Sleep 8
        Get-ChildItem -LiteralPath (Join-Path $out $r) -File | Where-Object { $_.Extension -eq '.rpt' } | Rename-Item -NewName { $_.Name + '.left' }
        StartClient $r
        if ($r -eq 'actor') { $gone=0 }
      }
      $deaf=$silent.Count; continue
    }
    $go=[regex]::Matches((Text 'actor'),'\|JIPGO').Count
    if ($go -gt $gone) {
      $gone=$go; Log "helper leaves and joins again (pid $($pids['helper']))"
      try { Stop-Process -Id $pids['helper'] -Force } catch {}
      Start-Sleep 8
      Get-ChildItem -LiteralPath (Join-Path $out 'helper') -File | Where-Object { $_.Extension -eq '.rpt' } | Rename-Item -NewName { $_.Name + '.left' }
      StartClient 'helper'
    }
    $x=Text 'server'; $n=[regex]::Matches($x,'CHN\|(start|end|missing|void)\|[^\r\n]*')
    if ($n.Count -gt $seen) { for ($j=$seen; $j -lt $n.Count; $j++) { Log $n[$j].Value }; $seen=$n.Count; $last=Get-Date }
    if ($x -match 'CHN\|all over') { break }
    if (((Get-Date)-$last).TotalSeconds -gt $slack) { $bad='the server does not go on'; break }
  }
  if ($bad) { Log "STOP: $bad" }
} catch { $bad="$_"; Log "STOP: $bad" } finally {
  if ($mv) { Start-Sleep 2; if (Get-Process -Id $mv.Id -ErrorAction SilentlyContinue) { try { Stop-Process -Id $mv.Id -Force } catch {} } }
  if ($tp -and (Get-Process -Id $tp.Id -ErrorAction SilentlyContinue)) { try { Stop-Process -Id $tp.Id -Force } catch {} }
  foreach ($k in @($pids.Keys)) { if (Up $k) { try { Stop-Process -Id $pids[$k] -Force } catch {}; Log "stopped $k $($pids[$k])" } }
  Start-Sleep 2
  Close-CrashReports $all $since
  if ($made) { [Ws47]::Close(); Log 'window station closed' }
  foreach ($c in $copies) { if (Test-Path -LiteralPath $c) { Remove-Item -LiteralPath $c -Recurse -Force } }
  python (Join-Path $root 'analyse\split_chain.py') $out
  Log "finished=$(-not $bad) out=$out"
}
