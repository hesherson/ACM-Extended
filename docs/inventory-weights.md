# Inventory weights

ACME sets native Arma inventory mass on its own classes. ACE Arsenal displays
`mass / 22.046` kg. ACE Advanced Fatigue applies its configured load factor to the
player's load. ACME adds no virtual weight multiplier and leaves ACE items alone.
EFAK versions with virtual load support read the item configs and apply the kit's
contents weight setting. A mission can therefore change the effective load.

Use `ItemInfo.mass` for items, `WeaponSlotsInfo.mass` for launcher-slot carriers
and top-level `mass` for magazines and glasses. Model geometry mass is separate.
Check the final loaded config if a compatibility patch replaces any of these fields.

## Equipment

The targets below refer to the carried configuration. Inventory values are rounded.
Accessories already included in a device's listed weight count once.

| Item | Mass | Reference or assumption |
| --- | ---: | --- |
| LIFEPAK 15 (`ACME_AED`) | 185 | [Stryker](https://www.stryker.com/content/dam/stryker/ems/resources/operating-instructions/international/3314911-030_int-eng_lifepak_15_operating_instructions.pdf#page=229), 8.4 kg with paper and two batteries |
| Tempus Pro | 64 | [Philips](https://www.documents.philips.com/assets/Instruction%20for%20Use/20241213/e8ab40402d9a4339a0dcb245010cf93e.pdf#page=224), 2.9 kg with battery and clip |
| Tempus LS | 43 | [Philips](https://www.documents.philips.com/assets/Instruction%20for%20Use/20220617/6f2ae7d2cd9d4bfda8d1aeb700e4ff1e.pdf), 1.95 kg with battery |
| ACCUVAC Rescue | 112.4 | [Rescue specification](https://www.fs-medizintechnik.at/wp-content/uploads/pdf/prod/AccuVac%20Rescue.pdf#page=2), 5.1 kg |
| Ventway Sparrow Robust | 29 | [Inovytec](https://www.inovytec.com/wp-content/uploads/2021/08/Ventway-Sparrow-User-Manual-Rev.16.pdf#page=94), 1.3 kg including battery. The spare remains separate. |
| Pocket BVM | 9.9 | [Micro BVM](https://www.microbvm.com/pocketbvm), 450 g including mask and case. Opening it keeps the case with the kit. |
| SKED, packed or shoulder slot | 140 | [Skedco PJ](https://skedco.com/product/pj-sked-reg-rescue-system-with-cobra-quick-release-buckles-o-d-green/), 14 lb for the 28 in × 8 ft system |
| Talon II 90C, folded / bagged | 164 / 178 | [NAR litter](https://www.narescue.com/operational-rescue-products/movement-packaging-extract-evacuation/talon-ii-model-90c-litter.html), 16 lb 6 oz, plus [carrier](https://www.narescue.com/all-products/talon-ii-assault-litter-carrier.html), 1 lb 7.3 oz |
| HPMK | 49 | [NAR HPMK-I](https://www.narescue.com/hpmk-i-hypothermia-prevention-management-kit-insulated.html), 4 lb 14 oz. ACME uses the insulated model. |
| LifeWarmer Quantum | 13.75 | [NAR](https://www.narescue.com/media/wysiwyg/CMS/nar_catalogs/NAR_Quantum_eBrochure_EMS.pdf#page=2), 22 oz operational |
| SureTemp Plus 690 | 7.9 | [Welch Allyn](https://assets.hillrom.com/is/content/hillrom/80022663LITPDFpdf#page=24), 357 g |
| Stethoscope | 3.3 | [Classic III](https://assets.solventum.com/is/content/mmmspinco/Classic-III_SellSheet_HRpdf#page=1), 150 g reference |
| FAST1 / EZ-IO | 2.8 / 9.4 | [FAST1](https://www.teleflex.com/emea/en/product-areas/military-federal/intraosseous-access/fast1-io-infusion-system/index.html), 127.6 g. The single EZ-IO item represents the [cased G3 driver](https://www.narescue.com/downloadable/download/sample/sample_id/1470/), 15 oz. |
| Pressure infuser | 7.1 | [Reusable WIV cuff](https://promedentecuador.com/wp-content/uploads/2025/07/descargar-ficha-tecnica-de-bolsa-de-subadministracion-venosa-marca-spencer.pdf), 320 g reference |
| AAJT-S / BOA | 15.6 / 0.94 | [AAJT-S](https://www.narescue.com/abdominal-aortic-and-junctional-tourniquet-stablized-aajt-s.html), 25 oz. [BOA](https://www.narescue.com/all-products/circulation/boa-constricting-band.html), 1.5 oz. |
| XStat 30 / SAM splint | 2.4 / 2.8 | [XStat single pack](https://www.accessdata.fda.gov/cdrh_docs/pdf18/K180051.pdf#page=7), 110 g. [SAM Splint II](https://www.narescue.com/military-products/splinting-immobilization/sam-splint-ii.html), 4.5 oz. |
| Pressure bandage / gloves | 1.56 / 0.2 | [4 inch pressure dressing](https://www.survivalmetrics.com/store/Item/id-israeli-bandage-battle-dressing-trauma), 2.5 oz. Estimated 9 g per glove pair. |

## Oxygen, blood and fluids

* D and M9 cylinders use the model's 2.6 and 1.7 kg tare estimates plus 0.4 kg for
  the regulator (`tools/build_ventway_o2.py`). The charged magazines add 425 or
  255 L at 1.429 g/L. Arma keeps a magazine's mass constant until the empty
  cylinder replaces it. The charge counts stay at 283 and 170.
* Typed, fresh and spoiled bags use the same estimated packaged weights by
  volume. The 250, 500 and 1000 mL sizes use 6.7, 12.9 and 25 units respectively.
  Collection kits represent the bag and tubing, estimated at 1.4 and 2.3 units.
  The latter follows the [NAR bag and preservative example](https://www.narescue.com/nar-blog/how-do-you-know-when-a-blood-bag-is-full-in-the-field.html).
  The 500 mL mannitol, 250 mL esmolol and 50 mL propofol use estimated packaged
  masses of 12.9, 6.3 and 1.65.
* A new cooler issues full. Its item and token magazine reserve the same packed
  load, even after withdrawal. The 1U, 2U and 4U cases use estimated tare masses
  of 20, 42 and 75 plus 12.9 per issued unit. The 4U follows the
  [soft cooler](https://www.bloodstonedivision.com/collections/cold-stored-whole-blood/products/cswb-4u-golden-hour-container).
  Deployed boxes hold physical cargo. Their limits accommodate the heaviest bag
  combination at the rated volume, including eight 250 mL bags in the 4U.
* Prepared IV sets read the active bag and tubing masses. The carrier classes
  cover stock ACE saline (2.5/5/10) and alternate 5/10/20, 5.5/11/22 and
  6.3/12/23.4 profiles. Older classes remain valid for saved gear. Other weights
  still follow the existing fallback in `fn_inventoryLedgerClass.sqf`. Add exact
  masses and matching rows in `CfgPreparedGearSlots.hpp` for new combinations.
