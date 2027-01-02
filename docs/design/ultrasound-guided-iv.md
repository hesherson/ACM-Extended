# ACME POCUS IV System

B4.8 adds optional ultrasound guidance to the existing peripheral IV minigame.
It uses the experimental handheld ultrasound and a procedural cross-section
of the IV site. The chest eFAST examination remains separate.

## Try it in Arma

1. Load the experimental eFAST addon, enable ultrasound and equip an ACE
   Doctor with `ACME_HandheldUltrasound` and IV supplies. Open the usual IV
   screen on a limb or the neck. A Medic or a provider without the scanner
   should see only the ordinary IV tools.
2. Prepare the site as usual. On a limb, placing the NAR band above the
   site can change vein size. With an empty hand, click **Ultrasound**,
   sweep the probe and click again to lock the image. The centerline is
   optional. Right-click the probe grip to remove it.
3. Begin a puncture in the scan. Advance or withdraw the needle and move
   the handle sideways to steer its bright tip around the entry point.
   The first forward scroll commits the current position. Passing through
   a vein earlier in the attempt gives no credit.
4. Finish threading and withdraw the needle. Check patency and try a
   deliberate miss. An off-target stick can leave a compromised catheter
   that needs removal.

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

The [threading tests](../../addons/acm_extended/tools/test_iv_guided_threading.py),
[medical menu tests](../../addons/acm_extended/tools/test_iv_pij_medical_menu.py)
and [neck routing tests](../../addons/acm_extended/tools/test_iv_neck_menus.py)
cover these interactions at the script level.

Before merging, check multiplayer handoff, simultaneous providers and
catheter replacement during a pending treatment. B4.8 uses manual tip
steering. It has no difficulty toggle for POCUS IV.
