# Blood loss and cardiac arrest

Open **CBA Addon Options → Server → ACME: Circulation → Cardiac arrest & CPR**.

| Setting | Range | Default |
| --- | --- | --- |
| Blood Loss Cardiac Arrest Chance | 0–100% | 100% |
| Blood Loss Cardiac Arrest Threshold | 30–50% lost | 40% lost |

The threshold uses total circulating volume, including replacement fluids. With the defaults, the direct arrest check fires below 3.6 L out of 6 L. The default pair keeps the original circulation and vital-sign checks.

With a custom chance, the patient gets one random roll on crossing the threshold. The same roll stays in effect until volume recovers to at least 4.2 L or the patient resets. Waiting at a steady volume never adds more rolls.

For a nonzero chance and a threshold below 50%, risk rises linearly from the selected chance to 100% at 50% loss. For example, with 40% loss selected and a 35% chance, risk starts at 35% and reaches 67.5% at 45% loss. This is the cumulative chance for the episode.

At 0%, blood loss alone cannot trigger cardiac arrest. The patient can still lose consciousness, arrest from other causes or bleed out. If ACE bleedout is enabled, it takes priority below 3 L. At a 50% threshold there is no room for risk to rise before bleedout. CPR and return-of-circulation requirements are unchanged.

## Example server preset

These CBA values set a 35% chance at 40% blood loss. The sliders display percentages and the preset uses fractions.

```sqf
force ACM_circulation_bloodLossArrestChance = 0.35;
force ACM_circulation_bloodLossArrestThreshold = 0.4;
```

