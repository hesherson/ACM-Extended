// The first mission of run_chain.ps1: it waits until every test player is in the game, then the server goes on to the first test.
if (hasInterface) then {
    [] spawn {waitUntil {sleep 0.2; !isNull player && {time > 0}}; diag_log text ("CHN|join " + profileName)};
};
