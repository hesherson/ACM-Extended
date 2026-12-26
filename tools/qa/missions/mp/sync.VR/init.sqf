// Do all machines agree about a casualty? Dedicated server, actor, helper, observer (run_mp.ps1 -Helper).
//   server.sqf  makes the casualties, changes their owner, compares what every machine holds
//   sample.sqf  runs on EVERY machine: once a second it sends what changed in its copy of each casualty
//   lib.sqf     treatments through the same entry points a player uses (actor and helper)
//   steps.sqf   the blocks (actor); block.sqf chooses them
//   poses.sqf   block E: the pose of medic and casualty on every machine, for each pose the mod uses
//   devices.sqf blocks G and H: LifePak, finger probe, Tempus LS, cric, ventilator battery, sutures, Zeus modules
//   vars.sqf    which variables are public, sent now and then, or local (written by make_vars.py from the source)
call compile preprocessFileLineNumbers "log.sqf";
call compile preprocessFileLineNumbers "vars.sqf";
call compile preprocessFileLineNumbers "sample.sqf";
call compile preprocessFileLineNumbers "poses.sqf";
call compile preprocessFileLineNumbers "devices.sqf";
if (isServer) then {call compile preprocessFileLineNumbers "server.sqf"};
if (hasInterface) then {[] execVM (switch (profileName) do {case "actor": {"actor.sqf"}; case "helper": {"helper.sqf"}; default {"watch.sqf"}})};
