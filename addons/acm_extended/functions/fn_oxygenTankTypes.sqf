/* The portable oxygen tanks, so no caller keeps its own class list.
   Each row: [full class, empty class, units when full (the CfgMagazines count), litres when full, short name].
   Row order is the tie-break when two charged tanks hold the same charge: the smaller M9 is used first.
   Both tanks spend about 1.5 L per unit (255/170 and 425/283). */
[
    ["ACME_OxygenTank_255", "ACME_OxygenTank_255_Empty", 170, 255, "M9"],
    ["ACME_OxygenTank_425", "ACME_OxygenTank_425_Empty", 283, 425, "D"]
]
