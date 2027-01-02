/* Body-map access geometry for the syringe and transfusion menus.
   Pass the side from a verified peripheral IJ, or "" when absent.
   The neck rows include the texture offset in 1024 reference pixels as
   field 6. Their UV bounds already include that offset for hit testing.
   Transfusion can request both IJ images to clear inactive controls. */
params [["_ijSide",""],["_bothImages",false]];
private _sites = call ACME_fnc_skSiteGeometry;
private _side = ["left","right"] find _ijSide;
private _ij = [];
{
    _x params ["_art","_part","_site","","","_uv"];
    if (_part == "head" && {_site in [0,1]}) then {
        private _offset = [0,0];
        // Both catheters use the same side's EJ texture. Match fn_updateEJImage.
        _uv params ["_u","_v","_w","_h"];
        if (_bothImages || {_site == _side}) then {
            private _ijOffset = [[3,-12],[-5,-12]] select _site;
            private _ijUV = [_u + (_ijOffset select 0)/1024, _v + (_ijOffset select 1)/1024, _w, _h];
            _ij pushBack [_art,"head",2,7290022 + _site,84199,_ijUV,_ijOffset];
        };
        if (_site == _side) then {
            _offset = [[7,16],[-9,16]] select _site;
            _x set [5,[_u + (_offset select 0)/1024, _v + (_offset select 1)/1024, _w, _h]];
        };
        _x pushBack _offset;
    };
} forEach _sites;
_sites append _ij;
_sites
