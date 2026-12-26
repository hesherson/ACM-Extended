// Block D: chest, IV, airway and ventilator windows must close by themselves.
disableSerialization;
(MNU_blockD apply {[_x, MNU_runAuto]}) call MNU_each;
