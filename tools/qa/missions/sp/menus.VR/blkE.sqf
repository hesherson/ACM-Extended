// Block E: medical menu, Narc Box, transfusion, monitors and card must close by themselves.
disableSerialization;
(MNU_blockE apply {[_x, MNU_runAuto]}) call MNU_each;
