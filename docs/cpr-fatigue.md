# CPR fatigue and provider rotation

Open **Addon Options → Server → ACME: Circulation → Cardiac arrest & CPR**.

| Setting | Default | Effect in game |
| --- | --- | --- |
| CPR fatigue | On | Stamina and sustained compressions affect both EtCO₂ and the chance of restoring circulation. |
| Drain stamina during CPR | On | Active compressions spend the provider's movement stamina. This works independently of the CPR fatigue toggle. |
| CPR stamina drain per minute | 25% | Base cost per minute as a share of a full stamina bar. Adjustable from 0% to 45%. |
| CPR endurance (seconds) | 180 | Time from fully rested to exhausted. Adjustable from 30 to 600 seconds. |
| CPR recovery (seconds) | 90 | Time off compressions to recover a full round of effort. Adjustable from 10 to 600 seconds. |
| CPR effectiveness at exhaustion | 20% | Remaining effectiveness at maximum fatigue. Set to 0% to require relief for a fully exhausted provider to restore circulation through CPR. |
| Limit CPR by medical qualification | On | Turn off to give every provider doctor-level CPR. ACE permissions for other procedures stay unchanged. |
| CPR quality multiplier | 100% | Adjust the compression quality used for EtCO₂ from 0% to 200%. Quality caps at 100% before fatigue applies. |
| Minimum CPR quality | 50% | Lower limit for quality used by EtCO₂ during active compressions, including buildup and fatigue. Set to 0% to disable. |
| CPR Effectiveness Multiplier | 1.0 | Adjust the chance of restoring circulation from 0.1× to 4×. |

## When to switch

With the defaults, a rested, unloaded provider retains about 91% of their compression effectiveness after one minute, 64% after two and 20% after three. These percentages multiply the existing CPR calculations. The actual chance of success also depends on the casualty's condition.

The provider sees a warning when effectiveness falls to 65% or lower. Another player can take over. The game does not force a stop. Each provider carries their own fatigue between patients. Pausing gives time to recover, and an immediate restart keeps the accumulated effort.

Each new compression session builds quality over the first minute. The minimum applies after buildup and fatigue, up to the provider's maximum quality with the current qualification and multiplier. It never grants quality while compressions are stopped. It does not change stamina, the rotation warning or the chance of restoring circulation.

To restore B455 behavior, turn off both **CPR fatigue** and **Drain stamina during CPR**, set **Minimum CPR quality** to 0%, leave qualification limits on and use the default multipliers.

## Movement stamina

With ACE Advanced Fatigue, ACME spends the reserve behind the stamina bar. It reads the provider's performance override or the server's performance factor, the recovery and load factors, and the provider's gear including ACE virtual mass. Higher performance or recovery reduces the cost. Carrying more increases it. With Advanced Fatigue off, ACME uses Arma's stamina system and the unit's stamina drain coefficient. Disabled Arma stamina stays disabled.

At the default rate, a rested, unloaded provider with standard ACE factors has about half a bar left after two minutes. CPR alone costs at most 45% of a full bar per minute, leaving at least 10% at two minutes from a full start. A player who arrives tired or spends stamina on something else can run out sooner.

Compressions prevent idle recovery from refilling the bar while the provider kneels. Pausing, stopping or handing off lets normal stamina recovery resume. **CPR recovery (seconds)** controls the separate compression effort penalty. It never refills movement stamina.
