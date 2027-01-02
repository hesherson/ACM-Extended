# ACME POCUS IV System

The peripheral IV minigame offers optional ultrasound guidance.
It uses the experimental handheld ultrasound and a procedural cross-section
of the IV site. The chest eFAST examination remains separate.

## Try it in Arma

1. Load the experimental eFAST addon, enable ultrasound and equip an ACE
   Doctor with `ACME_HandheldUltrasound` and IV supplies. Open the usual IV
   screen on a limb or the neck. A Medic or a provider without the scanner
   should see only the ordinary IV tools.
2. Prepare the site as usual. On a limb, placing the NAR band above the
   site can change vein size. With an empty hand, click **POCUS** beside
   the 20g catheter. Sweep the probe, then click to lock its position.
   Right-click the grip to reposition it.
3. In **Simple** mode, center the desired vein before locking the probe.
   Start the puncture close to the lens and in line with its center.
   Push or pull to move the bright tip vertically. Scroll up to thread at
   the current depth. If you pass the vein, you can pull back before
   threading. Threading outside the vein can still miss.
4. Finish threading and withdraw the needle. Check patency and try a
   deliberate miss. An off-target stick can leave a compromised catheter
   that needs removal.

### Choosing a mode

Simple is the default for the arms, legs and neck. The phone's **Centerline**
control changes the visibility of the guide. The needle stays on the same
axis either way. On a branching scan the vein under the center at puncture
must also be present at the skin entry. Other branches remain visible.

To add lateral steering, enable **[HARDCORE] POCUS IV** under
**Addon Options → ACME: Systems → Hardcore**. Reopen the IV screen to apply
the change. In Hardcore mode the skin entry acts as a pivot and you can
steer between branches before threading. The server can enforce this setting.
Both modes leave the ordinary procedure available without a probe.

## What the scan represents

The scan and the hit test use the same patient vein pattern and vessel
positions. The scan accounts for pulse, volume loss, band placement,
catheter gauge and deformation around the tip. A non-perfusing patient
loses arterial pulsation. The image is a gameplay model.

The neck supports left and right external jugular (EJ) access and one
ultrasound-guided peripheral internal jugular (IJ) catheter on either side.
The IJ uses the selected peripheral catheter's gauge, flow and supply rules.
Central venous access is outside this change.

## Review the treatment paths

On the medical menu, check the gauge and the catheter's position beside the
airway. Open **Transfuse fluids** and **Body Map → IV / IO**. Buttons beside
the head and the catheter markers on the figure select the individual lines.
Verify the same side and gauge after attaching an extension or reopening
the menu. Removing one line should leave the others available.

The two EJs use head slots 0 and 1. Slot 2 requires a matching IJ record,
patient episode, catheter generation and access type. A bare value in slot
2 is insufficient. The patient owner publishes and retires the IJ record.

## Test coverage

### B5.2 placement

In the single-player ACME Testing Zone, a Doctor used Simple mode to place
two 18G catheters on the same patient, one in the left arm and one in the
left leg. Diagonal mouse input changed depth while the tip stayed on the
centerline. Each placement consumed one catheter, displayed a hub and
passed the patency check. Both lines remained registered together.

The automated mode tests cover all three sites on each arm and leg, the
neck, overshoot and withdrawal, missed sticks and Hardcore steering.

### B4.8 neck delivery

Single-player B4.8 passed eight delivery checks with both EJs and one IJ
present. Each row used a fresh practice patient for each treatment.

| Target | Saline entered circulation | Medication recorded once | Adjacent line flushed first |
| --- | --- | --- | --- |
| Left EJ 16G | Yes | Yes | Left IJ |
| Right EJ 18G | Yes | Yes | Right IJ |
| Left IJ 20G | Yes | Yes | Left EJ |
| Right IJ 20G | Yes | Yes | Right EJ |

The fluid checks followed **Spike Bag** and **Hang Set** through initial
flow and compared bag loss with patient volume gain. Each medication check
used the in-game adenosine syringe. The dose remained pending after the
adjacent flush and appeared once in ACE after the target line was flushed.

### Further checks

The [mode tests](../../addons/acm_extended/tools/test_iv_pocus_modes.py),
[threading tests](../../addons/acm_extended/tools/test_iv_guided_threading.py),
[medical menu tests](../../addons/acm_extended/tools/test_iv_pij_medical_menu.py)
and [neck routing tests](../../addons/acm_extended/tools/test_iv_neck_menus.py)
cover these interactions at the script level.

Before merging, check multiplayer handoff, simultaneous providers and
catheter replacement during a pending treatment. Confirm both clients use
the server's selected mode when opening a fresh IV screen.
