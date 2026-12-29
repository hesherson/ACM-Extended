# ACM Extended patch notes

See the [current development and Workshop versions](README.md#current-version). The entries below document this branch’s patch history.

## v1.5.0.2 (B457)

### Changes

* Updated equipment and supply weights to better reflect what you’re carrying. **Check your saved loadouts** as some kits may no longer fit in the same backpack
* The LIFEPAK 15 now weighs 8.39 kg, the ACCUVAC 5.10 kg, the Tempus Pro 2.90 kg and the Tempus LS 1.95 kg
* The packed SKED now weighs 6.35 kg. The Talon II weighs 7.44 kg folded or 8.07 kg in its carry bag
* Updated the weights of the HPMK, LifeWarmer Quantum, Pocket BVM, blood coolers, IV supplies, dressings and smaller medical equipment
* Full D and M9 oxygen cylinders now weigh 3.61 kg and 2.46 kg respectively. Empty cylinders weigh less
* Updated the inventory icons for the laryngoscope, drag straps and all five nitrile glove colors

### Fixes

* Fixed the LIFEPAK 15, Tempus Pro and Tempus LS showing an incorrect electrical heart rate across all 11 rhythms. Pulse deficits still apply, so a pulse check can read lower than the ECG
* Fixed ECG waveforms falling out of sync between players during rhythm changes, CPR, pacing and defibrillation
* Fixed the debug menu showing an outdated heart rate in multiplayer. It now shows `--` while waiting for a current ECG reading
* Fixed blood bags changing weight when they spoil and adjusted cooler capacity so each cooler still fits its rated volume
* Fixed prepared IV sets and Y tubing using the wrong weight with certain bag combinations and supported modded saline weights

## v1.5.0.1 (B456)

### Transport

* Releasing the wheeled Talon with **Let Go** now parks the carrier and applies the brakes automatically. The separate parking and brake actions have been removed.

### CPR

* Added stamina drain during CPR with support for ACE Advanced Fatigue and vanilla stamina. The base cost is 25% per minute and scales with your stamina settings.
* Added a warning to switch medics when CPR effectiveness drops to 65%. Fatigue lowers EtCO₂ readings and the chance of restoring circulation.
* Added a configurable floor for CPR quality on EtCO₂ monitors. It defaults to 50% and respects the medic’s maximum quality.
* Added options to disable medical role limits for CPR and adjust quality, stamina drain, endurance, recovery and effectiveness at exhaustion under ACME: Circulation → Cardiac arrest & CPR.

### Fixes

* Fixed a script error when saving a newly drawn syringe that could leave the wrong syringe selected
* Fixed Y tubing staying busy after a successful bag change and blocking the next medic from adding a bag
* Fixed treatment options such as inserting an i-gel being unavailable when the item was inside an EFAK kit

## v1.5.0 (B455)

Published on both Main and DEV. See the [full release notes](docs/patch-notes/1.5.0-b455-full.txt) for all changes since B442.

### Changes

* The LifeWarmer Quantum battery and controller lamps glow brighter under night vision while warming a running line. The lamps stay dark on staged sets.
* Updated the label on the underside of the LifeWarmer Quantum battery.

## After v1.4.1.2 (B454, not released)

B454 is B453 with the rebuilt LifeWarmer Quantum. Each line below is one change that can be taken out alone.

### Changes

* The LifeWarmer Quantum has a new model, drawn after the real one: the battery with its status panel and dust cap, the controller, the power lead and all labels
* The LifeWarmer Quantum's green lamps now glow only while it warms a line that runs into a casualty, and they show at night. On a set that is only staged, the lamps are dark
* The LifeWarmer Quantum has a new inventory picture and a new action icon

## After v1.4.1.2 (B453, not released)

B453 is B452 with three fixes for faults the four-player test found. Each line below is one change that can be taken out alone.

### Fixes

* The chest seal screen now opens on a casualty in an HPMK with the chest exposed. It used to give up after 30 seconds
* Progress bars and screens no longer close at once after a chest seal screen was closed while the medical menu was open
* A downed player is no longer pushed by people running over them while Enhanced Movement is loaded

## After v1.4.1.2 (B452, not released)

B452 is built on top of B451 and kept apart from it. Each line below is one change that can be taken out alone.

### New

* The Tempus Pro's TC3 card has a new Update from patient button. It adds the name, the tourniquets, what was done and the drugs and fluids that were given, with their times
* A medic beside the casualty with their own LifePak now takes the sensors over when the medic who placed them leaves
* An evacuation point now has one entry, Evacuate Casualties, for everybody lying there, also on a litter
* Give Drawn Syringe is now one entry on the casualty that opens the body map with your syringes
* A warning now shows when a drug is drawn into a syringe with one it must not be mixed with. It is a warning only
* A logged-in admin and the host now get one chat line when a player has no ACM Extended, another version or another build
* The ventilator's O2 SUPPLY warning now sounds the ventilator's own alarm beep

### Changes

* A SKED or litter held by its two ends is now lifted with left click. Your weapon is put away when you take a handle
* A group with a single row in the medical menu now shows that row itself
* Shake Awake is now under Examine, beside Slap Awake
* Transfer Patient is now called Load into Vehicle or Move to Litter
* Unload Litter, All now also takes out the casualties in the seats
* The ventilator now goes on with the casualty's own oxygen tank when its first tank is gone or empty
* With Reusable Syringes on, a syringe pushed from the Narc Box now comes back empty
* Step hints in procedure windows are now on for a new player. They can be turned off in the addon options
* Pressors now count blood, plasma and saline, and fade between 5.1 L and 3.6 L instead of switching off. The players at the casualty are told when a pressor is held back
* Very fast breathing of their own now costs a casualty a little oxygen (up to 6 % at 44 breaths a minute)
* A chest that was needled more than twice now breathes worse until a chest tube is in
* Too much midazolam or propofol now stops the breathing
* Adenosine into a muscle no longer ends a fast rhythm, and the one who gave it is told
* Naloxone now also weakens an opioid given soon after it
* EtCO2 during CPR now follows how good the compressions are: who compresses and for how long
* The five [HARDCORE] options for direct pressure, chest seals, rewarming, TBI and shock now do what their texts say
* A synchronized shock on the Tempus LS is now given only while the shock key is held
* The Tempus LS pacer in Fix mode now only takes over a heart that is slower than its rate
* A gas zone is now as high as it is wide, so an aircraft high above it stays clean
* A sealed vehicle that took gas in now becomes clean again after 5 minutes in clean air
* Blast Overpressure (beta, off by default) now uses the real weight of the explosive where ACE knows it

### Fixes

* Fixed the Narc Box title not naming the picked drug and its syringe
* Fixed prepared syringes that stopped working after a mission restart staying in the kit: they are taken out, and the medic is told
* Fixed a bag hung on an IV pole that was set down hanging upside down until the pole was moved
* Fixed the Tempus close-up window drawing its screen over a leg in front of the monitor
* Fixed the leads of a Tempus on the casualty's litter falling over the litter's edge
* Fixed the laryngoscope's slot in its tray looking empty while the blade was in the mouth
* Fixed the HPMK hood's draw cord showing in loose pieces, and a dark sharp-edged patch on the forehead beside the hood
* Removed an old syringe window that nothing opened and 204 start-up values that nothing read

## v1.4.1.2 development notes through B451

### New

* Added Dismantle Set to Prepared IV Sets, with a Confirm step, returning all parts of an unused set
* Assessment actions in the medical menu now have their own icons
* Talon II litters now take a two-piece IV pole that can be raised, lowered and hung with IV bags
* A medic bagging a casualty on a litter now walks along when it is wheeled, carried by its handles or lifted by a team, and keeps giving breaths on the way (suggested by exo; can be switched off in the addon options)
* A packed SKED can now be slung over the shoulder, put away and set down from the self actions
* Two new server settings for blood loss cardiac arrest: its chance and the blood volume where it can happen. The defaults play as before ([details](docs/blood-loss-arrest.md))
* The Tempus Pro's keys now all do what is printed on them: Main Menu, Display, Previous, Events, Snapshot and Send
* The Tempus Pro now keeps real trends, one reading a minute for up to an hour, as a graph, a table and a list of events
* The Tempus Pro now keeps a record for each casualty, with a New patient button, and can send the card, the last readings and a 12 lead result to BATDOK
* The Tempus Pro now warns on its screen of asystole, VF, VT, no breaths, and a lead or sensor that came off
* Unload Litter now offers All, or each casualty by name and triage, when a helicopter carries several litters
* Server admins can now choose which vehicles take litters on the cabin floor. The default is still the H-60
* The Field Manual now has 10 pages about ACM Extended: keys, IVs, intubation, the ventilator, chest procedures, litters, blood and monitors
* New option to show step hints in procedure windows. It is off by default

### Changes

* Nitrile gloves now look much more like real nitrile up close
* Picking the flush saline now builds the Y tubing set right away
* Escape now cancels a bag being built instead of closing the menu
* The Testing Zone starting kit now includes two full blood coolers
* A filled FBTK now becomes a real fresh whole blood bag, labeled with its blood type, that can be handed to anyone
* A medic setting up blood now sets their carried cooler down, opens it and draws from it in view of others
* A FAST1 IO now takes at most 3 seconds to insert
* Monitors and suction on a litter now sit on top of an HPMK wrapped casualty
* The HPMK now carries a real TCCC card (DD Form 1380) on its front
* The tape on the HPMK's TCCC card now shows the triage color set in the medical menu
* A Talon docked on the wheeled litter carrier now only offers wheeling at its handles
* "Release Clamps and Lift Talon" is now in the middle of a docked Talon
* Lift in Front and SKED or Talon team lifts are now set down or let go with right click, from either end
* Taking a litter by its handles while prone now gets you up. Lying down while carrying one lets go of it, so it no longer hangs in the air above you
* The SKED tow handle interaction now floats above the handle and is in the SKED menu
* The rescue hoist hook now clips to a SKED from up to 3 m away
* Bagging can no longer happen at the same time as any other airway procedure
* A casualty wrapped in an HPMK no longer plays any animations
* A casualty in semi-Fowler's now stays sitting up except for chest seals, CPR and BVM
* Direct pressure now ends when the casualty is moved or the medic drags or carries
* Removed the red "Bilateral chest tubes. Surgical casualty" line from the medical menu
* The 550 cord now reaches twice as far, up to 11.7 m between anchors
* Head injury vitals now respond faster to good treatment
* Minor head injuries now cause a concussion that heals; only serious ones progress (new setting)
* Removed 14 server and client options that no longer did anything, and renumbered the obtundation options
* 14 options that had no explanation in the addon options now have one
* The option "Allow Thoracostomy" is now called "Allow New Thoracostomies", since existing ones can always be cared for
* Two rescuers carrying a litter now walk in step, with both ends lifted together
* All ACME self actions are now in one menu, renamed from "Medical Equipment" to "ACME Functions" and sorted into Medications, Blood and IV, Monitors and Devices, Litters and Transport, CBRN, and General, with every entry in Title Case
* The Narc Box and a carried blood cooler now open straight from the self menu, one click less
* Paracetamol is now called by its US name, Acetaminophen, everywhere in game
* Litter, SKED, Talon and equipment menus now say "Take" for items going into your inventory, never "Pick up"
* Grabbing a handle or tow strap now says "Grab"; moving a Talon by its ends says "Drag from Head" or "Drag from Feet"
* A bagged or rolled SKED now has a "SKED" menu, like a laid out one
* Taking a SKED, Talon or HPMK off the ground is now in its ACE menu
* A SKED's tow strap, handles and side lift are now always usable unless the hoist slings are out
* People now walk through downed casualties instead of pushing them around
* A snapped IV line now pulls out the field IV set first, keeping the access IV
* The Tempus Pro blood pressure cuff now inflates fast and deflates slowly in steps, like a real cuff
* The Tempus Pro now shows "NIBP failed" when it cannot find a pulse
* Talon II litter rebuilt to the real NAR dimensions: fabric wraps the poles and meets in a stitched seam underneath, CAD-accurate skids, V spreaders and hinge knuckles
* Talon II: hinge pins read as steel rivets, strap buckles match the real side-release buckles, the folded litter's two straps wrap all the way around it, the folded fabric no longer pokes up jagged between the hinges, the wheeled carrier's front clamps sit clear of the casualty's hands, and the carry bag sits on the back when worn with a slim backpack like the Delta Bag
* The BVM is now smoother, with no hand jump when swapping with CPR and no bobbing when bagging from the head
* Intubate (Orotracheal) is renamed Intubate (Endotracheal)
* Check Breathing is merged into Measure Respirations, which notes breathing quality after a few breaths and logs it
* Transfer now lets you scroll between a seat and the cabin floor when a vehicle has room for both
* Litter straps now fit the casualty's clothing, vest or HPMK
* The Testing Zone now takes 8 players
* When a change from CPR to the BVM is not possible, it now says why and compressions go on
* A medic who is handcuffed or puts their hands up now lets go of whatever they drag, carry or hold, stops treating, and any open treatment window closes
* A medic who walks into deep water with a litter or casualty now lets go before it goes under
* A cric tube that is not strapped can now work loose when the casualty is carried or dragged, until someone secures it
* Cutting a chest open without antiseptic can now lead to an infection. Cleaning the skin first prevents it
* One suture now closes one wound
* Tempus Pro alarm limits are now kept on the monitor for every medic who uses it, active alarms show in turn, and the crossed limit is marked
* Tempus Pro automatic blood pressures now go on when the screen is closed
* Tempus Pro and Tempus LS clocks now show mission time
* Tempus Pro hemoglobin (SpHb) now follows the casualty's blood and drops when they get a lot of saline
* Shocks from a connected Tempus LS now show on the Tempus Pro
* Settings and values on the Tempus Pro and Tempus LS that did nothing are gone
* Pacing now shows on the ECG of both Tempus monitors, and the Tempus LS says CAPTURE or NO CAPTURE
* The Tempus LS shock key now says why it refuses, and a shock that could not be given is not counted
* The Tempus LS is now used by one medic at a time, and others see who is using it
* Volume and Tactical mode on the Tempus LS now change how loud it is, and Tactical also turns off its lamps
* CPR now cancels a waiting synchronized shock and stops an AED analysis on the Tempus LS
* The treatment log now shows the energy of each Tempus LS shock
* A casualty on a litter or in the HPMK-I now keeps breathing from the oxygen tank in their own kit
* The ventilator's screen now shows O2 SUPPLY when its oxygen tank is empty, out of reach or gone
* Load Casualty on a litter now loads the nearest casualty with one click and shows their name
* Medics are now warned when they start to move a casualty whose IV bag still hangs on a stand
* Bearers at the ends of a litter are now told when they wait for a partner and when they can lift
* A syringe push that gave nothing now says why
* A newly spiked bag or built Y set is now the selected one, so Hang Set hangs the set you just made
* Whether the IV lines of raised bags are drawn is now each player's own choice
* Item texts now say where to find the item's actions
* Four addon options that did nothing are gone, and the SKED casualty offsets are now under Evacuation & Transport
* AI casualties near players are now updated twice a second instead of all the time, so servers with many of them have less to do
* Vital signs, drips, syringes, coolers, the ventilator and gas now send much less over the network
* Loose hoist slings now cost less frame rate, most of all from farther away
* Joining now also checks the version of the equipment addons (SKED, Talon, Tempus, gloves, coolers and others)
* Every log now has one line at the start that says which ACM Extended build ran

### Fixes

* Fixed IV and IO pushes that need a saline flush (adenosine, amiodarone, calcium, standard epinephrine) never taking effect: the Narc Box Body Map has a Flush 10 mL button again, and a line with a dose waiting for its flush is marked
* Fixed the Talon carry bag hanging off the left side of the back: it now hangs straighter on your back with no backpack, and its two belt halves no longer dangle down to the thigh
* Fixed a script error popping up every time the self-interaction menu opened
* Fixed Split Medication Package listing the same pack several times; packs with the same amount now show once with a count
* Fixed drawing blood from a carried blood cooler failing for heavily loaded medics
* Fixed a set-down blood cooler getting stuck on "Withdrawing blood..."
* Fixed a blood cooler sometimes dropping to the ground after drawing blood with a full pack
* Fixed adding cooled blood to an empty Y line doing nothing
* Fixed Y tubing refusing new bags with a "wait" message on long running servers
* Fixed drawn syringes dropping to the ground and missing from the Body Map when gear was full
* Fixed a casualty on a litter stuttering and jerking forward every few seconds
* Fixed Collect Medical Litter picking up equipment a casualty is still using
* Fixed the Talon carry bag strap clipping the shoulder with 10th SFG and similar stances
* Fixed a hoisted SKED flinging the helicopter
* Fixed a SKED laid out from the inventory showing two tow straps and handles
* Fixed Carry during direct pressure leaving the casualty attached at the carrier's feet
* Fixed chest ecchymosis disappearing from the medical menu once the bleeding stopped
* Fixed frame drops when several 550 cords are set up
* Fixed SpO2 and blood pressure bouncing unpredictably on head injury casualties
* Fixed a dragged IV pole clipping into the floor, spinning out of control and killing people
* Fixed BVM sometimes failing to start
* Fixed the BVM animation restarting over and over
* Fixed a casualty in semi-Fowler's resetting over and over while being packaged or strapped
* Fixed a team-carried litter sometimes leaving the casualty behind
* Fixed the wheeled litter carrier jumping when a drag starts in multiplayer
* Fixed a SKED, Talon or casualty jumping to the medic's feet for a moment on other players' screens when a drag starts
* Fixed the drag scrape sound playing over the wheeled litter carrier's rolling sound
* Fixed a carried casualty flying into the air when Tempus leads were attached
* Fixed a casualty on a litter flipping around over and over, with or without an HPMK
* Fixed suction and Tempus monitor actions not working on a casualty packaged in a Talon or SKED
* Fixed Tempus Pro and Tempus LS monitors unlinking from a casualty after a vehicle ride
* Fixed a script error repeating every second after a ventilator battery swap
* Fixed a script error when starting a Hardcore medication push
* Fixed the Tempus Pro forgetting its last blood pressure reading when its screen is reopened
* Fixed a blood pressure request from the medical menu stopping a running Tempus Pro cuff cycle
* Fixed the HPMK hood showing blue stripes under a prepped casualty
* Fixed the SKED tow handle not being grabbable after a casualty was strapped in.
* Fixed the SKED tow handle dropping out of the medic's hand onto the ground whenever he stood still while dragging
* Fixed a litter with a casualty getting stuck when it was carried, dragged or hoisted while someone tried ACE Carry on it or got into a vehicle
* Fixed a litter staying in a destroyed or deleted helicopter's cabin slot, with its straps and IV pole left behind
* Fixed a cancelled strap-in leaving the litter blocked for everyone else
* Fixed the second bearer staying stuck to the litter or in the carry animation when the first one let go, died or left
* Fixed the medic waiting 15 seconds when the server turned down a transfer. Right click now stops the wait
* Fixed bagging staying blocked after a surgical airway or when the medic working on the airway disconnected
* Fixed treatment gloves being saved as a casualty's own eyewear when they were packaged
* Fixed empty chest access or HPMK swaps overwriting a casualty's stored vest and gear
* Fixed Dismantle Set returning expired blood as good blood, and losing the blood warmer in the set
* Fixed Dismantle Set staying greyed out after a lost request
* Fixed IV lines snapping in vehicles
* Fixed Tempus monitors being left behind when their litter goes into or out of a vehicle
* Fixed Tempus leads disappearing when the casualty was moved far from the monitor, and a stopped cuff still giving a reading
* Fixed a concussion being able to reach herniation with some server settings
* Fixed the worn SKED or Talon bag being invisible after a respawn
* Fixed hanging IV bags floating in the air when their Talon was deleted
* Fixed equipment packed in an EFAK first aid kit not being found: ventilator, Tempus monitors, SKED, Talon, HPMK, drag straps, blood warmer and eyewash water
* Talon II: no more thin dark spikes under the middle of the litter when a casualty is strapped in
* Talon II: the casualty no longer sinks through the deck; the fabric now sags under the body.
* Talon II: when folded the hinge knuckles now meet on their pins (silver pins added), the straps cinch the folded litter instead of clipping through it, and the wheeled carrier clamps fit the new poles and grip clear of the hinges.
* Fixed awake players strapped into a SKED or Talon not being able to get up on their own
* Fixed medics being able to grab a second SKED while already towing or carrying something
* Fixed a SKED being rolled up, or a Talon folded, while another medic was strapping a casualty in
* Fixed "Unload Litter" doing nothing when used at the nose, tail or far side of a large aircraft
* Fixed a litter casualty not going into a large aircraft from its ramp, nose or tail
* Fixed taking hold of a second litter, casualty or load while holding an IV bag up or carrying a litter in front
* Fixed starting CPR or bagging on one casualty while still holding another casualty or a litter, the medic is told to let go first
* Fixed Carry Patient on a vehicle putting the casualty into arms that already hold a load, an IV bag or another casualty
* Fixed a medic not being able to pick anything up after the helicopter stowed its hook while they were clipping the hoist slings
* Fixed direct pressure and a head tilt going on after the medic picks up a litter, casualty or load
* Fixed direct pressure going on, and clotting, while the medic does CPR on or bags another casualty
* Fixed a litter or crate not coming into the arms of a medic who was still holding pressure
* Fixed loading a casualty onto a litter, or clipping the hoist slings, with both hands full
* Fixed CPR and bagging starting with an IV bag still held up, the bag now comes down by itself
* Fixed a limping medic lifting a Talon off the wheeled carrier and leaving it hanging in the air
* Fixed a medic staying marked as doing CPR after being fully healed during compressions, which blocked every other action
* Fixed the interaction menu staying open to a medic who is bagging on a server, which let a medic take a litter handle with the mask still in hand
* Fixed litters not going in or out of an aircraft that stands on a ship, pier or roof
* Fixed a litter being unloaded into another litter or a parked wheeled carrier, or over the edge of a deck
* Fixed an empty litter being dragged or carried off while another medic straps a casualty into it
* Fixed the wheel case offering no actions after its carrier was deleted
* Fixed airway, chest seal, monitor and blood fridge windows staying open after the casualty was moved away or deleted
* Fixed a treatment window staying open, and keeping others off that chest or IV site, after the medic was knocked out or put into a vehicle
* Fixed other players seeing a medic's hands move 1.5 times too fast while bagging, holding a head tilt or taking a blood pressure, and after closing the medical menu
* Fixed network traffic on every frame while a LifePak capnograph was connected, felt as lag for the whole server
* Fixed a casualty in cardiac arrest getting a pulse back untreated, or changing rhythm, when their medic disconnected or their group changed hands
* Fixed a wheeled litter carrier standing tilted, and too high after every later pull, when the player pulling it disconnected
* Fixed Unstrap Casualty having to be chosen twice while dragging a Talon
* Fixed TCCC card entries getting lost when the casualty was dragged away, or the medic passed out, during writing
* Fixed phentolamine and hyaluronidase from the Narc Box having no effect
* Fixed the adenosine autoinjector being used up without any effect
* Fixed injections, needles and incisions not hurting casualties on other players' machines
* Fixed a bag being lost when its line was pulled out while it was being hung
* Fixed a flushed line showing twice in the casualty's log
* Fixed a syringe being lost when it was handed back to a medic with a full inventory
* Fixed ACE painkillers having no effect with advanced medication turned on
* Fixed one item being lost when two medics placed an IV, IO or airway at the same moment. The second medic now gets theirs back
* Fixed two medics seeing different ventilator settings after both turned a dial
* Fixed a casualty never accepting a ventilator again when the medic left the game while connecting or disconnecting one
* Fixed the stethoscope and chest windows closing at once, and slow pushes not starting, beside a litter inside an aircraft
* Fixed the Megacode panel and blood cooler window staying open after the manikin or cooler was deleted
* Fixed the SKED's foot strap cutting into an HPMK wrapped casualty
* Infusions running on many casualties no longer cause a small stutter four times a second
* SKEDs lying on the ground now cost far less frame rate
* Chest injuries, ventilators, aspiration, eye injuries, slow pushes and open airway windows now send far less over the network
* Fixed the medic's arms jumping when switching from CPR to the BVM at a Talon or wheeled carrier
* Fixed a slow push leaving the last drops of the dose in the syringe
* Fixed a medic who woke up and got up still lying there unconscious on other players' screens
* Fixed a litter bearer staying on the litter after being knocked out, reaching a ladder or being moved far away
* Fixed ACE Carry taking a casualty's litter out of a vehicle or out of the bearers' hands
* Fixed a SKED or Talon being lost when its casualty was removed from the game inside a vehicle
* Fixed a Talon sometimes staying in the air when it was set down after a longer drag or carry, or when the player holding it left the game
* Fixed a Talon dropping out of the hands of the next player who took it right after it was let go
* Fixed a casualty's pulse jumping, and the last seconds of bleeding and IV fluid being undone, when a new squad leader, another player or Zeus took them over
* Fixed CPR showing "CPR paused" and switching pose for a moment right after it starts in multiplayer
* Fixed a hand-held IV bag staying raised while its medic climbs a ladder
* Fixed a ventilator being lost when its casualty was removed from the game
* Fixed a casualty losing a little extra blood, and drugs wearing off too soon, when another player's computer took them over
* Fixed messages about antidotes, the recovery position, the HPMK and an empty ventilator battery showing to the wrong player
* Fixed a second medic's refused IV or IO still being written in the casualty's log
* Fixed neck IVs being refused below an old site and allowed above it. A refused IV stick now says why
* Fixed ACE's fatal injury settings being ignored for casualties in cardiac arrest
* Fixed the LifePak locking up on a casualty when Analyze was cancelled during CPR or bagging, and Analyze stopping for good on some casualties
* Fixed the LifePak giving no more blood pressure on a casualty after its cuff was taken off during a reading
* Fixed the LifePak numbers and the finger pulse oximeter freezing when the player whose computer ran the casualty left the game
* Fixed a medic who was killed beside their LifePak casualty not being able to use a LifePak on anyone else after respawning
* Fixed two medics at the same LifePak each having their own SYNC, so a shock could go out unsynchronized
* Fixed the Tempus LS not shocking or pacing a casualty who is a player, and pacing stopping when another computer took the casualty over
* Fixed Replace Ventilator Battery never using up the new battery and disappearing when the old one was empty. The old battery now comes back to the medic
* Fixed the blood fridge screen showing a wrong restock time
* Fixed one EMMA working on any number of casualties at once. It now stays on the last ones it was put on, one per EMMA carried
* Fixed the ET tube being lost when the airway window closed before the cuff was inflated
* Fixed an OPA, NPA or i-gel being lost when the casualty was seizing
* Fixed a cancelled or failed cric bleeding on with nothing shown and no way to stop it. Its cuts are now wounds that can be treated
* Fixed a finished gauze pack undoing an XStat or a full heal that came while packing
* Fixed strapping a casualty in, or wrapping them in the HPMK, taking the eye shield off an injured eye
* Fixed Convert Casualty bringing back a player from a litter or HPMK without their gear
* Fixed a blood cooler staying locked when the player picking it up lost connection
* Fixed monitor leads and bag masks missing after loading a single player save
* Fixed casualties staying critical, or getting stuck in the critical phase, when the player whose computer ran them left the game
* Fixed one pupil staying blown while the brain injury went on to its last stages
* Fixed brain injury, junctional wounds, hypothermia, local anesthetic toxicity and permissive hypotension still acting on casualties after their setting was switched off
* Fixed the Zeus cardiac arrest and chest injury modules not working on players
* Fixed the Zeus modules for brain injury, IV access and the blood fridge never opening their window on a dedicated server, and the other injury modules giving no message there
* Fixed plot armor, once switched off again, making that AI die instead of falling unconscious
* Fixed the gas zone and chemical device modules making one gas zone per player on a server
* Fixed gas zones having the wrong size for players who join later
* Fixed a chemical device releasing no gas after an hour, or after the Zeus who placed it left
* Fixed Replace Filter on a casualty changing the medic's own filter
* Fixed the chemical detector staying dead after its owner died with it switched on
* Fixed a chemical agent no longer harming a player who died in it and respawned at once
* Fixed the Full Heal Facility stopping at the first converted casualty, and missing for players who joined after Zeus placed it
* Fixed strapped casualties lying under their litter, and staying behind when it moved, for players who join later
* Fixed casualties lying in another pose, the HPMK looking torn open and a raised head lying flat, for players who joined later
* Fixed a casualty who passed out on a litter sitting upright as if awake once loaded into a vehicle seat
* Fixed a casualty lying loose beside their litter when taken out of a vehicle within a few seconds of being loaded
* Fixed a player who died strapped to a litter counting as lying down after respawning, with most interactions blocked until Get Up
* Fixed the response check and airway check poses not showing on other players' screens
* Fixed clotting, broken limbs, tourniquet damage, IV pain, fentanyl lozenges, the recovery position, a loose cric tube and gas exposure stopping when the player whose computer ran the casualty left the game
* Fixed a cric bleeding on for good when the medic cutting it left the game
* Fixed a slow push hanging for good when the casualty's computer left the game. The rest now goes back into the syringe
* Fixed one naloxone dose hardly undoing an opioid given as a slow push. It now takes away one full dose or the whole last push
* Fixed a slow push filling the casualty's log. It is now written once, with the full dose
* Fixed the blurred view after ketamine or lidocaine sometimes staying on, or ending at once after the next dose
* Fixed midazolam not calming the shaking from nerve gas
* Fixed CS gas building up twice as fast as it should, and sarin wearing off far too soon
* Fixed a casualty getting another chance to vomit each time another player's computer took them over
* Fixed low blood pressure never becoming critical again, or the next cardiac arrest starting in asystole, after an earlier arrest
* Fixed a pressure cuff being lost when two medics put one on the same arm
* Fixed a used blood or fluid bag disappearing when it could not be hung in time
* Fixed the breathing sound of a chest with an air leak turning irregular, or never coming back after another sound
* Fixed the stethoscope not opening when it was chosen twice on a casualty lying face down
* The stutter every second while the interaction menu is held open near a casualty is now much smaller, also inside a vehicle
* Fixed the game freezing for half a minute when the Narc Box was switched from the casualty's inventory back to your own
* Fixed a double click at a low frame rate starting a treatment twice, which used up two items or closed the window it had just opened
* Fixed the stethoscope opening before a casualty lying face down had been turned onto their back
* Fixed a casualty's plate carrier staying off after the stethoscope had been refused in a running aircraft
* Fixed a medic waiting up to 20 seconds for a chest that was already bare when a second medic had started on it too
* Fixed a hemothorax that never clotted, and a silent LifePak arrest alarm, on players who had died with one and respawned
* Fixed a casualty in semi-Fowler's leaving their plate carrier behind, and loading the network, when loaded straight into a vehicle
* Fixed the thoracostomy window not always showing a widened opening or what another medic did on the same side
* Fixed a casualty with two chest tubes not always counting as a surgical casualty for evacuation
* Fixed the transfusion menu staying closed after a field blood bag was pulled
* Fixed the ventilator giving room air for some breaths with a full oxygen tank connected, in single player and for the host
* Fixed a medic staying locked in a kneel after a tourniquet, bandage or drug given from the medical menu
* Fixed a medic staying stuck in the direct pressure pose when another medic starts CPR or bagging on that casualty
* Fixed direct pressure not coming back after a treatment while another medic does CPR on that casualty
* Fixed not being able to get up after bagging lying down, or after direct pressure on another casualty
* Fixed the pulse on every monitor dropping to 0 for a second during CPR when the casualty passes to another player's computer
* Fixed a casualty staying locked prone after a Zone 3 AAJT-S is taken off or a full heal
* Fixed a medic staying locked in a kneel after getting in and out of a vehicle during a held pose
* Fixed the direct pressure pose never ending when intervention animations are switched off during it
* Fixed direct pressure controlling one casualty's bleeding while the medic rolls, examines or does a procedure on another. It now pauses and comes back
* Fixed a slow push going on while the medic does CPR, bags, drags or carries. It now stops and the rest stays in the syringe
* Fixed a raised IV bag staying up while the medic uses both hands on a casualty. It now comes down by itself
* Fixed a push doing nothing when its syringe was not ready yet. The medic is now told
* Fixed a drug or dressing still going in after the casualty was driven or dragged away. The treatment now stops and the item comes back
* Fixed a double click on Add Bag hanging two bags
* Fixed an IV bag staying stopped after a drug was mixed into it, and the Narc Box opening in mixing mode afterwards
* Fixed direct pressure staying paused after any treatment in a vehicle, and after a surgical airway
* Fixed direct pressure ending at once when a seated medic holds it on a casualty lying on a litter in the same aircraft
* Fixed a medic staying locked in a kneel after a bandage or an exam done with one IV bag held up
* Fixed a timed push going on by itself while the medic does a procedure with both hands
* Fixed Add Bag and Move Bag finishing after the casualty was taken away. A bag that was not moved can be moved again
* Fixed an IV bag staying "already being moved" for everybody after Move Bag was refused or the window was closed. The log no longer says a bag was moved when it was not
* Fixed the transfusion window closing at once for a seated medic whose casualty lies on a litter in the same aircraft
* Fixed Pull Bag, Remove Bag, refilling a Y line and stopping the ventilator being refused between two seats of one vehicle
* Fixed the mixing window staying open, with the drip stopped, after the casualty was taken away
* Fixed a drip staying stopped when the medic mixing into it left the game
* Fixed a prepared bag or a blood warmer being lost when the casualty left the game at that moment
* Escape in the roller clamp goes back to the transfusion window after a mixed bag was hung
* Fixed LifePak pads, SpO2, cuff and capnograph, and the non-rebreather mask, coming off at once when the medic sits in a vehicle and the casualty lies on a litter on its floor
* Fixed the same medic being refused the pulse, breaths, airway, skin and temperature checks, exam gloves, starting the ventilator, and every IV step after the needle
* Fixed LifePak pads that were put on inside a vehicle staying on at any distance after both got out
* Fixed direct pressure, spiking a bag, the pressure infuser and burping a chest seal being refused between two far seats of one vehicle
* CPR, bagging, chest care and other hands-on care on a casualty in a vehicle seat now say why they do not start from outside
* Fixed the oxygen from a casualty's own tank stopping for good after the medic who put the mask on left the game
* Fixed a casualty's plate carrier staying off after the medic who took it off for care left the game
* Fixed an IV bag staying "already being moved" after the medic moving it lost connection
* A timed syringe push now stops when the medic is handcuffed or surrenders
* Fixed injections, line flushes, prepared IV sets, airway suction, the triage card and a borrowed EMMA failing at speed when the casualty lies on a litter on the aircraft's floor
* A casualty on a litter on a cabin floor now counts as aboard: the ventilator runs on the vehicle's power, cabin cold and shelter apply, the Personal Aid Kit works, and brain herniation holds off as it does in a seat
* Fixed an IV being pulled out when a casualty was loaded onto a cabin floor while a medic held up the bag
* Fixed a casualty held upright by hand being let go at once, with no benefit to their brain injury
* Fixed a casualty's kit staying off after Carry Patient took them out of a vehicle
* Fixed two medics each getting a SAM splint or a pulse oximeter when they took off the same one, and a second splint on one limb being lost
* Fixed a fentanyl lozenge being used up when the casualty could not take it
* Fixed a dropped HPMK being lost when it was picked up with no room for it. It now lies at your feet
* Fixed the eye shield never going onto a casualty who is a player
* Fixed a carried player being dropped when they pass out again on the medic's shoulder
* Fixed players who die strapped into a litter or wrapped in an HPMK respawning without their kit when ACE's Save Gear is on. Evacuation reinforcements get the full kit too
* Fixed players who die with their plate carrier taken off beside them respawning without it when ACE's Save Gear is on. It comes back with what was left in it
* Fixed opened vials being lost from the second respawn on, on dedicated servers with ACE's Save Gear on
* Fixed the prepared syringe in a plate carrier that lies beside its owner, and their opened vials, being lost when they die and respawn with ACE's Save Gear on
* Fixed blood coolers on dedicated servers: setting one down, drawing from a set-down cooler and picking it up again were refused for every player
* Fixed Take Golden Hour 4U always being refused on dedicated servers
* Fixed a running bag not pausing while a drug is mixed into it, for AI casualties on dedicated servers
* Fixed the medic freezing in the lifting pose, or the casualty being lifted during compressions, when CPR was started while a plate carrier was going back on
* Fixed Remove and Replace Plate Carrier both being missing after the casualty changed machines in the middle of a replacement
* Fixed a plate carrier staying off when the casualty changed machines during a chest seal
* Fixed bags running faster for good after the medic holding one up lost connection
* Fixed the second of two rescuers carrying a SKED being pulled back to it when a mission moves them somewhere else. They let go now
* Fixed a casualty who was strapped into a litter while someone was at their chest ending up with two plate carriers once unstrapped
* Fixed Remove Plate Carrier not working on a player who had died with their carrier off, until the old body was gone
* Fixed muffled hearing of an obtunded player being cancelled every second by ACE's hearing
* Fixed the EMMA display staying on screen when the medic is knocked out or dies
* Fixed one medic's treatment ending because another medic stopped holding a head up
* Fixed an IV pole or 550 cord outside taking the bag of a casualty inside a vehicle. Only the pole of their own litter does
* Fixed a 1000 mL Plasma-Lyte bag, and any bag with a drug in it, being logged as blood when it was moved
* Fixed the ventilator logbook filling up with the same alarm, and the panel leaving the menu when ventilation could not be started
* Ventilated casualties send far less network traffic: values that did not change are no longer sent again
* Fixed a respawn with ACE's Save Gear losing opened vials, drawn syringes and IV sets when a fresh whole blood bag was in the kit
* Fixed syringes, IV sets and blood coolers given back by persistence being dead items, one item that did not fit stopping all others, and items given away before leaving coming back a second time
* Fixed the Megacode manikin not working on servers with a headless client
* Fixed a deleted medical chest cabinet leaving a floating lid and an invisible container behind
* Fixed the blood collection kit being lost when the casualty disappears while it is being hung
* Fixed evacuated casualties not counting for their own side
* Fixed a Talon's IV pole and running bags being out of place after the casualty rode in a vehicle seat
* Fixed the Tempus LS screen losing its charge, stopping the pacer and setting its timers back when it was opened again
* Fixed two casualties with a LifePak each sharing one CPR beat
* Fixed chemical detectors switching off, and muted alarms coming back on, whenever somebody joined the server
* Fixed gas zones not reaching AI in open vehicles, and AI staying weak and afraid after the gas was out of them
* Fixed a sealed vehicle that drove through gas being contaminated by the next door opened
* Fixed Wash Eyes staying after the eyes were washed, and missing for chlorine and lewisite until the first washing
* Fixed a gas zone deleted by Zeus still working
* Fixed a blinded player seeing again because one of their AI was healed
* Fixed a half used gas mask filter being full again after the unit moved to another machine
* Fixed the Tempus Pro showing an SpO2 of 0 for a finger without a pulse. It now shows no reading, like the real probe
* Fixed a second casualty in singleplayer taking over the shocks and timers of the first on the Tempus LS
* Fixed a push from the Narc Box sometimes giving nothing while the syringe's last change was still on its way to the server. It now waits up to 3 seconds for it
* Fixed the Push action of the medical menu giving nothing, or pushing an older syringe of the same drug, when the Narc Box took the new syringe in at that moment
* Fixed a push from the Narc Box that was refused, for blood in the line, a line pulled out or a step back, giving nothing without telling the medic
* Fixed the Push action pushing the medic's own syringe when the one it was offered for lies in the casualty's kit or a vehicle
* Fixed Blast Overpressure (beta) placing explosions too high on maps above sea level, so they hurt almost nobody
* Fixed infection and sepsis pain stopping at a few percent instead of building up with the stage
* Fixed some weapon lights from other mods showing twice in the flashlight menu
* Fixed Blast Overpressure (beta) counting one explosion many times over, and hurting people farther away more than people close to it
* Fixed Blast Overpressure (beta) knocking only AI off their feet: a player close to a blast now goes down too, and can get up again at once
* Fixed holding up the head of a casualty without a backpack or plate carrier: it ended at once, and the medic stood upright beside them. The medic now kneels with a hand out to them until they let go
* Fixed the game slowing down more and more while a casualty whose plate carrier was off was bagged or on a ventilator for a long time
* Fixed the vials of a casualty lying on a helicopter's floor being refused to the medic beside them

## v1.4.1.1 (B442)

### New

* **Outdated server warning:** players on a server running a different ACM Extended version see a large warning they must accept

### Changes

### Fixes

* Fixed medication screen effects going dark after a mission restart
* Fixed BattlEye kicking players on some servers when lifting or setting down a Talon or SKED

## v1.4.1 (B433)

### New

* **Tempus in the medical menu:** a connected Tempus Pro or LS shows its readings in the medical menu like the LifePak
* **Two-person SKED side lift:** two players can lift an occupied SKED together, one on each side
* **Tubing physics setting:** choose Full, Simple, Static or Off for IV lines and oxygen hoses (ACME: Systems > Performance)

### Changes

* IV poles and 550 cords now have just two options: Stage IV Bag and Hang IV Bag
* A second bag can be raised while another bag of the same casualty hangs on a pole or cord
* The Testing Zone starting kit keeps unlimited carry weight; any other kit uses normal weight
* Taking off nitrile gloves now plays a quick doffing motion
* The Talon carry bag is now the **NAR Talon® II 90C Bag**, remodeled to match the real black carrier
* All SKED, Talon and litter carrier options now show from 3 m away

### Fixes

* Fixed IV lines and oxygen hoses causing frame drops, desync and server crashes
* Fixed the SKED floating above the ground in buildings with raised floors
* Fixed torsades showing as a regular rhythm or plain V-tach on monitors
* Fixed items not coming out of an open Medical Chest
* Fixed nitrile gloves showing dark shadow marks and clipping through the wrist and watches
* Fixed dragged SKEDs and litters swinging the wrong way when turning
* Smoother dragging and wheeling of SKEDs, litters and the litter carrier in multiplayer
* Fixed a docked litter facing backwards for players who join mid-mission
* Fixed dragged or carried litters following you over walls when climbing or vaulting
* Fixed dragged or carried litters following you into vehicles
* Fixed patients floating up and down while being moved onto a litter
* Fixed Lift in Front sometimes refusing to set the SKED down
* Fixed the Talon carry bag strap sinking into the shoulder
* Fixed providers bouncing on the ground during CPR or bagging
* Fixed a staged HPMK coming off a casualty loaded into a vehicle
* Fixed Transfer to placing the patient facing the wrong way, then turning them around
* Fixed the litter carrier and its docked litter not being set down together when let go
* Fixed lifting and setting down a SKED or Talon jumping instead of moving smoothly
* Fixed the litter carrier jumping ahead of its docked litter while being pulled
* Fixed the litter carrier jolting when taken up after parking
* Fixed a carried Talon not docking in the litter carrier's clamps or being held too high when lifted off
* Fixed Drag SKED doing nothing when started from more than an arm's length away
* Fixed the litter carrier sometimes being thrown away on its first pull
* Fixed a Talon briefly facing the wrong way for other players when docked on the litter carrier
* Fixed a SKED in Lift in Front flicking a quarter turn for other players
* Fixed CPR and BVM on a carrier-docked Talon putting the provider on the floor instead of standing
* Fixed CPR, BVM and other held treatments continuing while the casualty or their litter is moved
* Fixed a staged HPMK staying spread out when the casualty is moved
* Fixed a Talon jumping into the litter carrier clamps when mounted from the ground
* Fixed the provider crouch-walking before standing BVM on a carrier-docked Talon
* Fixed a removed plate carrier going back on or vanishing when the casualty is moved
* Fixed the Megacode Kelly laptop cable lying on the floor instead of plugging into the manikin

## v1.4.0 (B432)

Everything below is new since B419.

### New

* **Nitrile exam gloves:** medics pull on gloves as a treatment starts, without delaying it, in blue, purple, black, gray or khaki (ACE Arsenal or ACME: Equipment). They get bloodier as you work and tear as you do more treatments, with small bunched wrinkles around the wrist and less wrist skin showing through the cuff during direct pressure
* **Talon II carry bag:** a packed Talon is carried on your left shoulder in the launcher slot, beside your backpack if you wear one
* **Talon II remodel:** new knuckles and skid hinges, olive matching the real Talon, deck wear and handle release buttons
* **Talon to carrier:** a Talon lying next to a wheeled carrier can be mounted from the Talon's handles or from the carrier, with or without a casualty
* **Talon carry:** carry a Talon by its handles and move freely, it pivots on its far end, spin around without it turning, and it docks when set down over a wheeled carrier
* **Transfusion menu redesign:** square, flat layout, each bag has its own pause button and dropdown menu
* **Two bags up:** while you hold an IV or blood bag up, Hang Bag on another bag of the same casualty raises it in your other hand, each bag with its own tubing. A bag that runs dry or pulls free comes down alone and the other stays up

### Changes

* ACME settings are condensed into 10 menus, all on/off switches are under ACME: Systems. Saved values are kept
* Burns, infection and eye injury settings are part of ACME: Trauma
* Wheeled litter carrier: wheel it by the handles and turn freely, it always pivots on its wheels and spinning around doesn't turn it. A docked Talon stays on it and you hold the litter's handles
* The carrier's wheels make a rolling sound everyone nearby hears, following wheel speed and fading out when you stop
* Wheeled litter carrier options are one "Wheeled carrier" list at the handles, or at the litter's head handles when one is docked. A docked Talon offers Transfer to
* The carrier and Talon use the real product's darker olive, and the carrier has spring-loaded clamp posts with L handles, the real straight-lever brake and zinc hex bolts and springs
* Testing Zone: field hospital medics keep their positions, a 550 cord hangs over each ward bed and there is a new loadout
* Item weights are brought in line with ACM and ACE, litters and the carrier have ACE cargo sizes
* Norepinephrine works like a real vasoconstrictor, a fast heart rate settles as pressure recovers and slows slightly if pressure overshoots, and it never adds to a head injury's slow heart rate
* "Load into nearby litter" is in the ACE menu only, no longer in the medical menu
* Oxygen tubing is built like IV tubing, the same short segments and the same movement, and its first segment at the regulator and at the mask or BVM is rigid and stays in place on the fitting

### Fixes

* Fixed a crash to desktop (stack overflow) in the transfusion menu when a selected bag card was removed or hidden, for example when its bag ran empty
* A bag held up has its drip chamber and tubing on the raised bag again, the tubing had stayed at hip height and lay on the ground, with or without an oxygen mask on the casualty
* Tubing to an arm IO or an upper arm IV ends on the arm, not on the ground under the casualty
* About 30 treatment actions ACME changes had lost their ACE and ACM base settings (and logged errors in the RPT): IV and IO insert and remove, chest tube, Check Airway, Check Breathing, stethoscope, Inspect Chest, chest seal, CPR, Direct Pressure, the transfusion menu and the Personal Aid Kit. All work as intended again
* Eye protection (glasses, goggles, visors, masks, protective helmets) and closed vehicles now block dust, rotor wash and blast irritation
* Small blasts no longer injure eyes, only a strong blast can do lasting damage, and only a bare face gets both eyes hurt
* Dust only irritates eyes after about 10 seconds and never does lasting damage
* Eye irritation clears on its own within a few minutes, blinking helps
* Eye shields come off once the eye heals and night vision goes back on, eyewash can use water when saline runs out
* Stitched wounds no longer get infected, other wounds can after an hour
* One antibiotic dose now protects for an hour
* Infection pain matches its stage, and an infection shows on one limb only
* Wheeled carriers show their ACE options again
* Ventilator dial scrolls at the speed of its clicks
* Second chest seal after a finger thoracostomy now works in multiplayer
* TCCC card works on player patients and yourself
* Ventilator oxygen highlight follows the dial
* Undressed patients get their full outfit back when redressed
* Conscious patients on litters keep a calm, natural face with eye and head movement, also on the wheeled carrier and while pushed or dragged; eyes and mouth no longer come off the face
* Wheeled carrier casts proper shadows
* Capillary refill plays its animation and gives a result
* Two IV bags on one limb no longer mix up their medication
* LifeWarmer works on every clip of a 550 cord rig
* Fixed transfusion menu pause and dropdown buttons not responding, and a flashing duplicate volume tooltip on fluid bags
* Fixed keybind errors in the RPT at startup
* The bag placement tuner no longer pops up when you raise a bag with debug features on
* Fixed stray characters in the "Elevate Head to 30°" action name and in the label of a running bag on an IV pole
* Stethoscope lowers outside sound again while you listen (lost since B418)
* Exam gloves: fixed the wrist skin clipping through the cuff
* Bandaging and other short treatments animate when they are the first treatment
* Transfusion menu dropdown rows highlight instantly as you move over them
* A blood cooler that had been picked up no longer throws a script error when its contents change

## v1.3.3 hotfix (B419)

- Reworked the Low Profile SKED tow web and metal grip, sling preparation, thigh harness attachments, stitching and sheet finish.
- Added front lifting and surface placement for litters, the packed wheel case and portable ACE equipment. A Talon can be lowered onto the wheeled carrier and lifted back off.
- Reduced the ground-drag volume for empty SKEDs and Talons.
- Reworked the SKED rescue hoist hookup and winching, the SKED and casualty stay steady on the hoist.
- Animated the SKED tow pickup, you can sprint while towing a loaded SKED.
- The Testing Zone has a wheeled field hospital.

## v1.3.3 hotfix (B418)

### SKED

* **(NEW!)** The SKED carries its maker's badge on the top face under the casualty's head, it replaces the black data label that lay there
* The sheet is clean, the scratches and blotches are gone from the top face and the underside keeps only a few faint drag lines

### Wheeled litter carrier transport case

* The case has the same sprung handles and butterfly latches as the medical chests, the handles sit in pockets molded into the walls
* The shell is repainted as smooth charcoal plastic with soft wear on its edges

## v1.3.3 hotfix (B417)

### Wheeled litter carrier and transport case

* **(NEW!)** The NAR wheeled litter carrier is remodeled to its real size and build, olive frame with four clamp posts, sprung rear tube, brake levers and 20 inch knobby wheels
* **(NEW!)** Its transport case is remodeled, channeled lid, three latches, lift handles and gray foam that holds the folded frame with both wheels on top
* The carrier rolls smoothly with whoever pushes it, push and park are now done at the handles
* The unpacked carrier is set down clear of the open case lid

### IV lines and 550 cord

* Fixed the IV line swelling to a huge size for a moment when a bag is hung
* Bags and clips on a 550 cord are offered to casualties within 4 m of any part of the cord, it was 3 m from one clip

### Dragging

* Changing weapons while dragging one handed now slings the rifle before the pistol comes out, the rifle no longer stays in your hand

## v1.3.3 hotfix (B416)

### NPC recovery and patient checks

* **(NEW!)** Untreated NPCs wake into normal prone and can follow orders again, treated NPCs get up once their vitals are stable and their treatment pose ends
* Casualties stay strapped in when they wake on a litter, players can still choose when to get up
* Active seizures and the postictal phase now show in the medical overview and on every body part, you can see them without checking pupils first
* Checking a wound on a septic patient now reads “The wound appears infected and is hot to the touch.”
* Restored the No pain label in the medical menu

### Brain injury meds and circulation

* Hypertonic saline and mannitol use the selected IV or IO and take effect as they circulate, giving either drug in multiplayer preserves the patient's latest brain injury readings when ownership moves between machines
* Losing access before the push finishes returns the unused medication, repeating the request can't deliver a second dose
* Fixed medication timing after the last infusion ends, pending doses also clear when a patient dies

### Oxygen and bagging

* NRBs, BVMs and ventilators recognize compatible D and M9 tanks from other mods, including when applying an NRB to a conscious patient
* Bagging switches to room air on the next squeeze if the oxygen source is lost, losing the bag ends the session

### Blood bags and Y-tubing

* Fixed busy multiplayer sessions forgetting recent blood bag pulls and rehangs, so repeating a request keeps the original result
* Returned blood bags keep their original recipient through a save and restore, even if the bag was pulled before the patient's first save

### Treatment sounds

* Fixed missing crackles during lung checks and missing sounds for HPMK use, chest seals, stopping suction, exposing wounds, direct pressure and junctional wound care

## v1.3.2 hotfix (B415)

* The SKED and Talon II now fit in your inventory and appear under Misc in the ACE Arsenal, you can deploy either one from your inventory or through ACE after dropping it
* Picking up a packed stretcher leaves it on the ground if your inventory is full, carrying one no longer adds a model to your back
* Pull a blood bag from Y-tubing and it keeps its icon, blood type, remaining volume and the patient's name in Prepared IV sets, you can rehang it on that same patient
* The empty blood port blinks red when it needs a bag, then Build Y-Tubing blinks green when the set is ready
* The pocket BVM stays in your kit between patients, chest seals and suction bags take up less space

## v1.3.1 hotfix (B414)

- Reduced frame stalls when the debug menu is open on a patient in cardiac arrest.
- The ventilator can now connect to a patient with an i-gel.
- Removing an empty blood bag from Y-tubing leaves the blood port open for a replacement and preserves the saline reserve.

## 1.2.4.1 — B293 (first React medical panel)

- Adds an opt-in, offline React IV/IO fluid overview with live connected-bag presentation, native bag scales and captured access navigation.
- Adds a shared versioned local presentation bridge with patient/session/epoch fencing, stale-state handling and bounded snapshots. Native treatment and inventory transactions continue through existing controls.
- Keeps native controls outside the browser and provides automatic startup fallback. The client CBA option defaults off; Arma 2.20+ is required. BATDOK and Tempus Pro device views remain future work.
- Public version stays **1.2.4.1**, multiplayer protocol **2**, with all **19 addons** required.

## 1.2.4.1 — B292 (ocular network publication)

- Shield wearers and casualties with permanent ocular injuries no longer broadcast unchanged eye severity and shield history every second.
- Ordinary eye recovery still publishes changed anatomy immediately. Exact healthy endpoints, severity changes, removed-shield metadata and expired settled history still publish once.
- Unresolved spent shield records remain protected, including on dead casualties. Public version remains **1.2.4.1**, network protocol **2**, with all **19 addons** required.

## 1.2.4.1 — B291 (burns, infection and ocular injuries)

- Integrates the previously withheld medical content from PR #2, including later dev fixes: burns, infection/sepsis, ocular trauma and TCCC/DD1380 cards.
- Connects source-separated burn and infection effects to the current authoritative vital-sign, temperature, coagulation and airway writers. Preserves normal-mode recovery and hardcore evacuation requirements.
- Extends clinical persistence and owner reconciliation for the new disease states and card records without replacing the newer IV, inventory or networking implementation.
- Corrects imported treatment, antibiotic, eye-shield side and card patient/save lifecycle defects. Existing external EFAK compatibility remains optional; no legacy FAK PBOs are bundled.
- The complete candidate now contains **19 addons**. Public version remains **1.2.4.1**, network protocol **2**.

## 1.2.4.1 — B290 (IV connections and transfusion presentation)

- Allows physical tubing attachment to bare catheters and extension/lock ports without requiring a completed flush or dressing first. Fluid delivery keeps its existing patency rules.
- Matches IV finishing-tool labels to the existing tray typography, spacing, inventory counts and unavailable-stock tint.
- Fixes plain saline piggyback selection behind transfusion cards and adds direct loose-bag preparation/connection with real branch tubing and native inventory custody.
- Aligns paired transfusion actions and tabs, unifies rounded corners and prevents pressed-label jumps and duplicate legacy return controls.
- Removes duplicate IV sound cues and improves treatment transition/session handling. React and Rust remain discussion proposals.
- Public version remains **1.2.4.1**, network protocol **2**.

## 1.2.4.1 — B283 (community PR integration)

- Integrates the non-Medmash community PR work on top of B282: Spanish localization, reviewed medical-item masses, controlled medic identity, optional intervention animation controls, and remaining IV/airway lifecycle fixes.
- Corrects erroneous classification/mass edits and reconciles filled, empty and prepared inventory weights. Newer B282 ownership, audio, chest pathology and compatibility behavior takes precedence over obsolete branches.
- Retains the NRB EFAK source fallback already included in B282. Medmash remains on `dev` and is excluded from this stable candidate.
- Public version remains **1.2.4.1**, build **B283**, network protocol **1**. Native dedicated-server acceptance remains separate from automated validation.

## 1.2.4.1 — B272 (vented thoracostomy seals / PTX resolution)

- Chest seals over completed finger thoracostomies now retain a bounded vented outlet and can be applied while the internal leak is still healing. They protect the selected surgical tract without declaring unrelated penetrating wounds covered.
- A functioning covered finger can earn the same controlled recovery interval as an open finger or chest tube. Seal placement, burping, peeling and repeat finger sweeps preserve injury identity and earned recovery; continuing leaks can still overwhelm an obstructed or insufficient outlet.
- Once the leak settles, all communicating wounds are covered and pressure is controlled, remaining air and its residual floor gradually clear. The new residual-air clearance setting defaults to 600 seconds per normalized air unit; open finger and tube drainage accelerate clearance.
- Historical covered-finger records are interpreted as vented dressings. Ordinary wound sealing no longer silently closes a surgical incision; actual surgical closure keeps its owner readiness gate.
- Owner-authoritative inventory receipts, seal request retries, clinical epochs and pressure-scaled retained-blood drainage remain intact. No continuous blood drainage is added to finger dressings.
- Stable version remains **1.2.4.1**, network protocol **1**. B272 is a draft development candidate pending automated and native multiplayer acceptance.

## 1.2.4.1 — B264 (manual carrier / modded gear integrity)

- Manual **Remove Plate Carrier** now initiates the original patient-owner Grab/Hold/Remove/Release transaction without waiting for a separate medic4/provider animation acknowledgement, which could consume the entire eight-second deadline under a slow or heavily modded server.
- Successful removal commits through a single idempotent lease-checked patient-owner worker. A locality-transfer owner can finish the same verified removal; old callbacks cannot duplicate medical activity or replace a later episode.
- The removal timeout now has a 20-second bounded failure path, retaining identity across owner handoffs. An unsuccessful removal explicitly reports failure instead of falsely logging `Plate carrier automatically returned (remove-timeout)` when the vest never left the patient. Failed real returns preserve custody records for retry.
- Hang Bag removes only the temporary primary/launcher weapons via `removeWeapon` and restores the original classes, attachments and partially loaded magazines via `addWeapon`/`addWeaponItem` without `setUnitLoadout`. Restoration validates each saved slot and retains unmatched records if a third-party weapon mod refuses them.
- The pre-B218 legacy carrier-restoration fallback now re-equips only the saved vest and its contents, never rebuilding the casualty's full uniform/loadout. Live carrier inventory/supply custody remains authoritative and unchanged.
- Reviewed unmerged equipment compatibility submissions PRs #42 and #43; integrated an audited variant of their no-full-loadout-reset approach. Unrelated unmerged medical-item mass/weight PRs are **not** implicitly applied.
- Added B264 regression coverage and dedicated-server acceptance checks for mixed player/AI ownership, the provider-queue timeout, exact ammo and magazine restoration, live vest contents, and uniform hidden selections (boots, gloves, camouflage, sleeves). Public version remains **1.2.4.1**; B264 is a candidate pending strict CI, HEMTT and live multiplayer acceptance.

## 1.2.4.1 — B263 (multiplayer modal procedure resilience)

- Chest Seal and Thoracostomy now retire BOTH ACE's native medical-menu PFH and ACME's generation-bound independent renderer **before** closing the old menu, preventing the stale ACE closeDialog call from destroying their new panel.
- Chest-seal patient-owner enrollment retries only missing identical idempotent tokens, up to four times; a 30-second hard deadline or unexpected owner change yields full token-scoped cleanup and a visible retry reason. No clinical chest edits or supply debits are replayed.
- Patient-owner closure retains a bounded short-lived session tombstone so an out-of-order delayed Begin cannot resurrect a canceled workspace and re-remove carrier gear. Deleted casualties are guarded before membership lookups.
- Thoracostomy pre-open abort, timeout and failed panel creation now use the complete close path; late callbacks are lease-scoped and stale panel onUnload is display-identity guarded. Heavy modpack preparation is given up to 20 seconds before clean abort.
- Cached/legacy ACM `ApplyChestSeal` and `PerformThoracostomy` requests normalize to ACME's canonical permission/supply-checked launchers, and the obsolete AI presenter no longer tries to animate these modal-only actions.
- Modal eligibility, context and distance refusals produce a diagnostic; runtime compatibility check detects replacement of the ACE treatment bridge by another addon. This does not forcibly overwrite other mods.
- Added B263 regression coverage and a multiplayer modpack acceptance matrix. Stable public version stays **1.2.4.1**; B263 remains a **candidate** until strict CI, HEMTT and dedicated multiplayer acceptance pass.

## 1.2.4.1 — B262 (NRB kit oxygen / empty-cylinder compatibility)

- Non-rebreather oxygen-source selection now accepts an ACM oxygen tank packed inside an Enhanced First Aid Kits (EFAK) kit, as long as EFAK's actual draw-charge API is loaded. The usual medic/patient donor order remains authoritative.
- Loose cylinders with zero reserve no longer block an otherwise available EFAK cylinder (or cause the native reserve debit to select an empty magazine ahead of a charged magazine).
- Added executable donor-selection regressions and reserve/source contract checks. This includes no-EFAK behavior, depleted tanks, a medic's kit vs a patient's cylinder, and correct donor-bound debit.
- Ported the compatibility approach reported in community PR #32 without merging that PR into main. Public version remains 1.2.4.1, B262 candidate pending CI and dedicated-server/EFAK verification.

## 1.2.4.1 — B261 (transfusion UI refresh / CI parity)

- Restored the historical B34 ventilation-test identifier without discarding the revised advanced-ventilation assertions; fixes B260's sole known strict regression-parity blocker (an accidentally renamed test).
- Transfuse Fluids: the Adjust Infusion button now receives its own reserved row below the ordinary fluid list, so the action control cannot overlap live bag rows.
- Active medicated-bag labels now show the authoritative remaining mL of the physical hung bag, rather than an out-of-date infusion-entry amount.
- Infusion-list rebuild identity excludes the changing volume suffix; remaining mL and tooltip update in place while retaining the selected row and avoiding list flicker.
- Added executable geometry/signature regressions, live-volume source contracts, and a focused multiplayer verification checklist.
- Public version remains 1.2.4.1. B261 is a candidate until strict CI, HEMTT and dedicated-server acceptance pass.


## 1.2.4.1 — B260 (B259 regression stabilization)

- Preserved exact measured push-dose epinephrine selector/debit semantics for extended-duration specialty syringes, rather than migrating them to the generic slow-push worker. Long normal calcium/other vascular pushes retain B259's incremental, acknowledged delivery; IM and short/default pushes remain unchanged.
- When unsupported high-rate SIMV ventilation overlaps actual chest compressions, propagate its reduced gas-exchange fraction into the current respiratory-acidosis deficit calculation as well as PaCO2 clearance.
- Updated the historical ventilation test from the retired Simple-only policy to require both Simple and advanced machine-owned ventilation to use their measured delivery, while hand BVM retains its fallback.
- Fixed the B259 executed batch-cadence test harness for SQF-VM's unimplemented HashMap getOrDefault primitive without weakening the one-second normal / five-second Hardcore expectations.
- Fixed a legacy HPMK inventory test's string-actor mock for B258's physical patient CPR gate. Native module ownership and dedicated-server acceptance remain required.
- Public version stays 1.2.4.1; B260 is a candidate until CI and multiplayer acceptance pass.


## 1.2.4.1 — B259 (live slow pushes / high-rate SIMV)

- Normal-mode vascular syringe pushes with a selected duration longer than three seconds now use the existing provider-owned incremental/acknowledged plunger transaction, shared with Hardcore but with its own 1-second physiological batch cadence. Partial dosing enters circulation during the push, retains exact syringe inventory mass, supports Stop Push, and validates provider/line locality on every tick. Default/short 1–3-second actions and IM use their previous normal choreography.
- High-rate SIMV now discounts useful alveolar gas exchange when expiratory time is too short for the modeled lung emptying time. Measured exhaled minute-volume remains separate from effective alveolar ventilation.
- During CPR with a connected advanced ventilator, the acid-base model no longer substitutes a 75% hand-bagging floor for poor actual machine ventilation. Non-CPR modes at extreme rates lose additional effective gas transport due to compression/ventilator interference; IMV VC (CPR) is not penalized this way.
- Retained oxygen-carrying blood and metabolic acidosis are unchanged by these corrections: ventilator settings alone must not directly restore circulation or neurologic consciousness.
- Repaired B258 historical HPMK mocks with native CPR-provider reads, and corrected native circulation test paths in B257 regression coverage. New executed and structural B259 regressions added.
- Public version stays 1.2.4.1. B259 is a dedicated-server candidate pending full CI and multiplayer physiology testing.


## 1.2.4.1 — B258 (community-reported clinical bugs)

- Pleural suction now requires an actual in-situ chest tube at both menu admission and the patient-owner fluid mutation. Explicit Extended left/right tube state overrides stale native ACM aggregates, while genuine legacy native-only tubes remain supported.
- Pulling the last chest tube synchronizes ACM's aggregate thoracostomy state, retires the removed side's definitive pleural outlet, and rechecks residual PTX and ongoing leak. Removing one of two tubes preserves the other.
- Needle decompression retains a higher residual PTX floor than an open finger-thoracostomy or functioning tube, including when a traumatic wound is chest-sealed.
- A removed carrier's temporary model and cargo are retired when the patient is deleted, but not simply on death.
- HPMK preparation/wrapping is refused during any active or paused CPR reservation, with inventory refund on a rejected preparation callback.
- An awake patient with an ETT or bloody/vomitus-obstructed airway can use Check Airway; an awake obstructed patient can access suction.
- Pupil examination displays a temporary arrest-related nonreactive finding even without permanent TBI.
- A new, configurable native-blood compartment threshold prevents ROSC based solely on plasma/crystalloid preload immediately after severe exsanguination; deeper extended-time red-cell accounting still requires multiplayer physiology validation.
- Added nine regression checks for these field reports. The separately reported transfusion-menu bar overlap/animation requires a reproducible screenshot and UI-specific repair; bag list and volume sync are already present in source and should not be replaced speculatively.
- Public version remains 1.2.4.1. B258 is a candidate pending CI and dedicated-server testing.


## 1.2.4.1 — B257 (final planned code audit)

- Fixed B256's SQF-VM handoff-distance fixture (the game uses a real object distance; the VM uses a controlled scalar). The actual BVM → CPR admission/range logic is unchanged.
- The CPR AnimDone event now verifies its live provider locality and recorded generation before reasserting compressions; a stale callback retires only its matching handler rather than overwriting another owner's animation.
- The provider Local event immediately retires its own machine-local CPR AnimDone handler on both ownership edges, closing the gap before the CPR controller's next frame.
- Added regression tests for valid/invalid CPR AnimDone re-entry and the owner Local retirement contract.
- Added a 13-case dedicated-server multiplayer acceptance matrix. B257 remains a 1.2.4.1 release candidate until full CI and live multiplayer sign-off.


## 1.2.4.1 — B256

- CPR now binds its local per-frame episode to the provider-locality generation. A rapid away/back transfer cancels the old session without starting new compressions or a BVM swap.
- BVM → CPR's 0.1-second delayed transition now checks the captured locality generation as well as the continuous-action epoch, preventing stale CPR launches following owner transfers.
- B255 cleanup was moved to run after shared native patient-owner worker retirement, keeping locality event preflight and existing B209/B249/PTX contracts intact.
- Corrected the B255 SQF-VM fixture extraction comment header and added six handoff/ownership tests.
- Public version remains 1.2.4.1, candidate build B256.


## 1.2.4.1 — B255

- On both provider-locality edges, retire the exact Direct Pressure claim and cancel any pending ACK token, including rapid away/back changes that prevent the original worker from running.
- Departing machines dispose of their own pressure input/PFH handles. The incoming owner retires inherited provider pressure state without clearing a replacement token.
- Patient-owner invalid claim cleanup immediately clears matching torso/limb markers and recalculates external limb blood loss.
- Normal stops and dedicated-server disconnect/death cleanup now replicate the body-part reset, preventing stale site labels.
- Added SQF-VM/source regression coverage. Public version remains 1.2.4.1, candidate build B255.


## 1.2.4.1 — B254

- BVM provider tracking now remembers the owning machine and detects ownership migration with a server-side 1 Hz worker over **tracked BVM sessions only**. Old session tokens are released atomically; paused BVM still has no heartbeat expiry.
- The same worker retires finished/canceled session records after the existing 3-second out-of-order network grace so abandoned registry entries no longer accumulate.
- Added execution regressions for owner transfer, replacement-session safety, normal retirement and non-expiring paused BVM.
- Fixed the SQF-VM-only B253 regression failure by adapting the unsupported finite check for the numeric timer fixture.
- Public version remains 1.2.4.1; B254 / NA8-B254-1.2.4.1-candidate.


## 1.2.4.1 — B253

- Reconciler now compares a recorded continuous-action worker's original provider-locality generation with the current provider generation. A stopped worker can therefore release stale BVM/head-tilt/other continuous reservations after a rapid away/back transfer without waiting for its six-second heartbeat expiry (existing one-second invalid-state debounce retained).
- Legacy continuous controllers with no locality-generation field retain their heartbeat recovery fallback.
- Repaired the B72 historical stance regression contract to recognize B251's new locality parameter rather than demanding retired callback signatures. New SQF-VM checks cover new, healthy and legacy controller ownership.
- Public version remains 1.2.4.1, B253 candidate.


## 1.2.4.1 — B252

- Continuous-treatment workers now bind to the provider's locality generation. Rapid away/back transfers cancel stale controllers and release their clinical reservation and global action gate instead of letting old PFHs continue.
- Delayed crouch-entry animations and deferred animation-speed resets verify the original provider locality generation, so old callbacks cannot overwrite the returning/new owner's pose.
- Repaired B250 SQF-VM test incompatibility with the unimplemented finite primitive; added collision-restoration assertions and five B252 regression checks.
- Public version remains 1.2.4.1; B252 / NA8-B252-1.2.4.1-candidate.


## 1.2.4.1 — B251

- Delayed treatment-pose exits now capture and verify the provider's locality generation. The 0.12 s crouch correction, subsequent timed stance release, and both 0.35 s / 4.25 s handoff callbacks cannot change a provider after an away/back locality transition, even when the old treatment-pose epoch is unchanged.
- Active, matching-owner callbacks retain their existing movement timing and cleanup behavior.
- Added executed SQF-VM regression coverage for stale and valid callbacks. Public version stays 1.2.4.1; runtime marker B251 / NA8-B251-1.2.4.1-candidate.


## 1.2.4.1 — B250

- Expired patient-animation leases now use the token-checked owner-authoritative release helper instead of directly deleting only the lock. This restores animation speed and collision state when the patient owner reconciles a missed expiry.
- Orphan speed tokens from malformed legacy leases are released only when no newer animation lease exists; natural expiry remains non-retiring.
- Added SQF-VM and source regressions for expired, active, and malformed lease cleanup. Public version remains 1.2.4.1; candidate build B250.



## 1.2.4.1 — B249

- Explicitly release the patient breathing-sound per-frame handler on both locality-transition edges, preventing stale machine-local handles after dedicated-server/HC ownership changes.
- Preserve the clinical breath-pattern state; only the local worker handle is retired and may be recreated by the new owner.
- Added audio-locality regression coverage; release candidate B249, public version 1.2.4.1.


## 1.2.4.1 — B248

- Disabling Cheyne–Stokes now releases its active respiratory-rate drive on the owning machine instead of leaving an obsolete override pinned.
- Cheyne–Stokes breath audio stops when the feature is disabled, while patient enrollment is preserved for later re-enable.
- Added toggle lifecycle tests; version remains 1.2.4.1, B248 candidate.


## 1.2.4.1 — B247

- Cheyne–Stokes: unchanged rounded respiration rates no longer invoke the network publication helper at 10 Hz; actual RR changes still publish immediately.
- Delayed post-ROSC Biot gasp audio now verifies patient locality, preventing a departed owner from emitting an extra sound after migration.
- Added regression contracts. Public version stays 1.2.4.1, runtime build B247 (release candidate).



## 1.2.4.1 — B246

Updated 7 October 2026.

- Consolidated circulation, coagulation, medicated-infusion, preoxygenation, aspiration, shock, and rhythm-threshold missed-transition discovery into one 1 Hz owner-registry pass. The hot 4-5 Hz clinical workers no longer rescan every server-owned unit.
- Preserved the previous circulation fallback's one-second worst-case discovery latency while removing the duplicate 1 s / 2 s / 2 s broad scans.
- Fixed medicated-infusion lifecycle retirement: after the final tracked bag disappears or completes, the owner publishes the final empty structured state and removes the patient from the 4 Hz infusion registry, preventing an indefinite post-treatment 1 Hz state heartbeat.
- Gated chest-seal server maintenance when there are no live sessions and no pending edit outcomes, removing its otherwise permanent one-second `allPlayers` scan on healthy idle servers.
- Added regression coverage that keeps healthy owned units out of every consolidated active registry, preserves direct treatment enrollments until their first worker tick, and rejects reintroduction of independent owner scans.
- Public version remains 1.2.4.1; runtime marker is B246 / NA8-B246-1.2.4.1-candidate.

## 1.2.4.1 — B243

- IV component click capture widened to 1.8% while preserving the 5.2% attraction field and 0.4% hard-seat.
- Field IV second-catheter placement keeps both 14g and 16g selections and supports direct gauge switching.
- Extension/line geometry seats 20 authored pixels deeper into the catheter hub with aligned downstream targets.
- Historical import-time regression modules are being converted to named current-behavior checks so collection can complete.
- Public version remains 1.2.4.1; runtime marker is B243 / NA8-B243-1.2.4.1-candidate.


## 1.2.4.1 — B207

Updated 30 September 2026.

- Direct Pressure and Hang Bag now share bounded owner-side claim validation and cancellation history. Duplicate replies, canceled requests arriving late, reordered renewals and old releases cannot reapply or replace a newer action.
- Direct Pressure acceptance expires with its owner-granted reservation. Patient-side marker and clot updates carry the exact claim token so delayed work cannot overwrite or credit a replacement hold.
- Fixed Hang Bag episode collisions during rapid restart and long mission uptime. Renewal sequence numbers prevent replayed requests from extending a lease or reapplying flow.
- Continuous-action recovery tracks the actual provider and generation and runs the original cancellation worker. A second local medic cannot replace a live controller; failed startup and interrupted callbacks release the matching session once.
- Direct Pressure's medical-menu bridge reports queued requests correctly. Its accepted-claim path owns the one-shot treatment sound, removing the remaining global sound broadcast from the core override.
- Manual plate-carrier checks use an active patient registry with a 30-second recovery scan. Ventilator alarm discovery runs twice per second while retaining the existing 20 Hz beep scheduler and checking nearby vehicle occupants.
- Added per-PBO build/protocol stamps and bounded server/client/headless-client verification. Mixed or unverified installations produce diagnostics without kicking players or disabling treatment.
- Added opt-in, bounded local network diagnostics and a dedicated-server validation runbook. Strengthened CI to reject new failures, new skips, missing tests and incomplete runs while reporting the historical failing baseline separately.
- Public version remains 1.2.4.1; runtime marker is B207 / NA7-B207-1.2.4.1-stable. Live dedicated-server validation remains required before broad rollout.

## 1.2.4.1 — B206

Updated 30 September 2026.

- Fixed Direct Pressure failing to start on dedicated servers: provider requests now carry the originating client's ID, and acknowledgements target the provider object. Pending reservations remain protected on player and headless-client casualty owners.
- Fixed the same client ownership mismatch in Hang Bag claims and seizure gesture validation.
- Fixed HPMK preparation/removal callbacks interpreting ACE treatment arguments as internal transaction flags.
- Fixed facility and evacuation modules parsing numeric position coordinates as strings.
- Includes the B205 network snapshot, infusion queue, procedural handoff and cleanup fixes. Public version remains 1.2.4.1; runtime marker is B206 / NA6-B206-1.2.4.1-stable.

## 1.2.4

Updated 27 September 2026.

### Stable release identity

- Public and debug version is 1.2.4.
- HEMTT package version is 1.2.4.0.
- Stable runtime identity uses internal build B190 with no RC or hotfix suffix in the debug menu.
- CPR now treats an HPMK in the `exposed` state as genuine chest access and normalizes the action to the Body selection before both menu eligibility and treatment execution. Fully wrapped HPMKs still block chest CPR.
- IO fluid syncope is now one-shot per physical IO-line generation. Eligibility is decided only by the casualty's consciousness when the first admitted fluid enters that IO; an IO that first flowed while the casualty was unconscious can never make them pass out later after they wake.
- A conscious casualty can experience at most one short IO fluid syncope event on that IO generation. ACE's timed unconscious transition is used with stable-vitals forced wake, so the event is transient rather than a repeatedly re-armed knockout.
- Medication pushes through an IO no longer use the fluid-pressure syncope path or force raw pain to maximum. They use only a moderate IO medication-pain floor, allowing analgesics pushed through the IO to behave as medication rather than repeatedly recreating fluid syncope.
- Fixed the remaining first-open Narc Box Seconds to Push over focus race. Deferred Draw-page tag controls are no longer created after Body Map takes ownership, and hidden medication/list refreshes are suspended while the duration editor owns keyboard focus.
- A manually removed plate carrier can now be borrowed directly as the Semi-Fowler support when no backpack is present. The same saved vest and world prop are reused, so no duplicate carrier is spawned and manual custody remains authoritative.
- Semi-Fowler now resumes automatically after manual carrier-removal choreography if it had been temporarily flattened for the removal. The casualty replays the normal patient lift/hold sequence, and the provider replays the normal supported Semi-Fowler lift.
- The chest-access carrier watchdog no longer pulls a manually borrowed Semi-Fowler support prop back to the ground park while the patient is elevated.
- Lowering/canceling Semi-Fowler returns a borrowed manual carrier to its parked manual-custody position instead of re-wearing it. The carrier still remains off until Replace Plate Carrier or an automatic wake/transport return.
- Wake, Get Up, drag/carry, vehicle loading, or independent movement while Semi-Fowler is borrowing the manual carrier now retires Semi-Fowler first and then force-restores the carrier to the casualty.
- Manual plate-carrier eligibility now uses explicit HEMTT-safe alive/awake checks instead of the previously ambiguous compound expression.
- i-gel and ETT removal continue to sever Ventway clinical state and initiate ventilator custody return before the airway state is cleared.
- Removing an i-gel or extubating an ETT now immediately stops patient-side Ventway ventilation and starts a full custody return of the mounted ventilator to the airway-removing medic.
- ETT extubation no longer clears only the connected/driving flags; airway loss uses the same complete Ventway patient/custody teardown path for both ETT and i-gel removal.
- Ventway's patient-as-BVM gas-exchange sentinel no longer counts as AED motion. Analyze can complete while the Ventway is ventilating in CPR mode, while real chest compressions and a real BVM provider still register as motion exactly as before.
- Fixed a manual plate-carrier completion callback argument mismatch that unpacked the provider object into the lease slot. The resulting string-vs-object comparison threw every scheduler pass and stranded the provider animation.
- Fixed manual plate-carrier medical log entries to pass ACE a string message instead of an array, eliminating the repeated `isLocalized: Type Array, expected String` medical-log errors.
- Manual Plate Carrier eligibility now uses valid SQF lazy-evaluation syntax for the medic-awake guard, fixing the HEMTT `SPE2` parse failure in `fn_manualPlateCarrierCanToggle.sqf`.
- Transient-state reconciliation now treats IV band presence as a boolean existence problem end-to-end. Malformed replicated band flags are type-normalized before logical use, and the old numeric `findIf >= 0` path that could throw `Type Bool, expected Number` has been removed.
- Native treatment animation handling now canonicalizes non-string/blank animation config to an empty string and completely skips animation-duration lookup when no native provider animation exists. ACME-owned Chest Seal, Inspect Chest, Thoracostomy, IV minigame and similar modal actions no longer emit empty-animation duration warnings.
- Structured item descriptions now XML-escape ampersands. The HPMK description no longer produces repeated `Unknown entity: Management Kit. Reusable warming blanket` log spam, and the AAJT-S description was corrected at the same boundary.
- Remove/Replace Plate Carrier is now a global medical-menu control pinned above every category instead of living only under Advanced.
- Manual carrier removal now uses the same chest-access medic4 provider choreography, patient lift/release animation and fixed above-head carrier prop as automatic chest access.
- Manual removal is represented by a persistent chest-access lease. Later CPR/BVM, Chest Seal and other chest procedures reuse the already-open chest and skip the carrier-removal choreography instead of creating a second custody system.
- A manually removed carrier is automatically and forcefully returned if the casualty wakes, starts Get Up, is dragged/carried, enters a vehicle, is externally moved away from the removal point, or another system restores a vest.
- Manual carrier leases do not expire with provider lifetime or the ordinary 15-minute temporary chest-access stale-lease cleanup; another medic can still explicitly replace the carrier while the casualty remains down.
- LifePak stock button hitboxes have been restored to ACM's native AED pixel grid. The separately tuned SYNC button/LED remains on the 1.05x rendered-background mapping; applying that mapping to the stock controls was what shifted them downward.
- Provider animation speed now has an explicit ownership contract. Native treatment, treatment-pose and Semi-Fowler rate leases retire without leaving getAnimSpeedCoef above 1, preventing a completed medical action from making that player run/sprint abnormally fast.
- Remove/Replace Plate Carrier uses the shared animated chest-access custody path: provider medic4 theater, patient lift/release, and the parked carrier above the casualty. It is pinned above every medical-menu category and automatically returns on wake, Get Up, movement or transport.
- Deferred provider gestures now capture the treatment patient explicitly in the next-frame callback arguments. This removes the HEMTT undefined-`_patient` warning and prevents the gesture from depending on an out-of-scope local variable.
- Applied bandages are now mechanically stable: platelet count, coagulopathy and ACE wound-reopen probability no longer schedule a dressing to fail or move a bandaged wound back to open state.
- Clot popping now acts only on unsecured clotted wounds. One event can affect only one selected clot and can reopen at most 0.15 of one wound by default, hard-capped at 0.25.
- The dilutional clot-pop roll is now genuinely rare: 0.1% base chance per 60-second evaluation, 0.3% hard ceiling after severity scaling, with a shared 10-minute casualty cooldown.
- ACM native unstable-clot reopening now uses the same single partial-pop function and the same cooldown instead of independently scheduling multiple full-wound reopens.
- TXA detection in native clot stability now reads the actual TXA medication count instead of an always-positive multiplier.
- LifePak/AED physical buttons now use the exact same 1.05x background transform as the rendered device artwork, eliminating invisible hitbox drift at 1680x1050 and other nonstandard aspect ratios. Analyze, Charge, NIBP, Speed Dial/Cancel and Shock all resolve the actual monitor operator rather than the legacy casualty sentinel.
- The Narc Box Seconds to Push over editor now owns an explicit focus lease from mouse-down through KillFocus. Carousel, stock-list and 25 Hz UI refreshes cannot move, hide, disable or rewrite the edit while typing, and the lease is cleared on dialog teardown.
- Get Up is mutually exclusive with ACE carry ownership. An attached/carried casualty cannot clear lying state or force a new animation underneath the carry transaction, and the Get Up prompt retires while carry ownership is active.
- Same-vehicle medical care is clinically allowed while provider/patient animation remains suppressed. Generic progress bars, chest-access preparation, Chest Seal and Thoracostomy now treat a shared vehicle as a valid interaction context rather than failing because the animation cannot run.
- Penetrating chest-hole state is authoritatively capped at six front and six back. New impacts cannot bypass the cap, and existing over-cap casualties are migrated down to the first six records per side.
- Accepted medical-menu treatments now start native treatment/progress immediately on the click frame. Provider weapon/stance preparation is presentation-only and can no longer hold a clinical button for 0.5–3 seconds before anything happens.
- Suture Chest Tube no longer inherits the Thoracostomy launcher's one-second treatment delay; it uses a 0.001 s ACE treatment window so the state commit is effectively immediate while retaining the normal treatment callback path.
- Intentionally timed transfusion assembly buttons repaint their active state on the click frame before their assembly timer begins. Existing deferred menu transitions already close the current UI or start the native move flow first.
- Conscious patients retain ownership of their own body animation during native treatment. A conscious prone casualty may use the normal downed-target provider animation, but ACME/ACM no longer starts an `animationPatient` state on that conscious casualty.
- Conscious casualties who are independently standing or crouched retain their worn plate carrier during chest-access interventions; if they wake and return to either stance while a carrier is already parked, it is restored immediately.
- Chest Seal, NAR SPEAR, Thoracostomy and shared chest-access preparation recognize locally controlled NPC/Zeus medics through ACE's player-control predicate rather than requiring the provider object to equal the cached ACE_player object.
- Conscious independently standing or crouched casualties use provider-only ambulatory treatment presentation instead of downed-casualty poses. Explicit treatments select validated vanilla `AinvPknl...medicUp0-5` empty-hands states and fall back safely if a state is unavailable.
- Conscious prone casualties deliberately return to the normal downed-target provider animation family, but ACME does not take over or settle the patient's animation while that casualty remains independently conscious.
- Standing/crouched auscultation uses the existing Semi-Fowler Putdown reach, freezes the frame already on screen without seeking backward into the RTM, then resumes directly through the authored Putdown return animation on close.
- Ambulatory `medicUp` animations are now strict one-shot gestures: no hold recovery, no watchdog replay, no repeated seek, and no independent Chest Seal reassert loop. Chest Seal and NAR SPEAR no longer replay the ambulatory workspace animation after their one-shot gesture ends.
- The debug overlay is now pinned to the absolute left safe edge and uses one height-based reference geometry across aspect ratios. Its panel width, typography and spacing scale uniformly instead of widening on ultrawide displays.
- Debug rows dynamically expand their value columns before rendering, then the entire overlay receives one common width/height fit. Normal values no longer word-wrap, and the body control is hard-bounded to the panel bottom so 1680x1050 and other short safe areas cannot clip the final sections.
- Launcher metadata now identifies the package as ACM Extended rather than the development fork.
- The current stable thoracostomy preparation lifecycle and its providerless menu handoff are included in this release.

## 1.2.3

Updated 24 September 2026.

### Player-facing hotfix

- IV tray catheter stacks are centered on the visible catheter artwork, fan upward only, use lighter overlap opacity, and keep the extra-stock `+` badge inside the tray tile.
- Tibial IO flow is now occluded by a tourniquet on that leg and by Zone 3 AAJT-S/REBOA occlusion.
- Narc Box syringe carousel hover no longer forces repeated full-opacity repaints, and typed push-duration seconds remain stable while editing and across syringe selection changes.
- Medication cannot be pushed through an IV/IO line that still contains a non-empty Blood, FreshBlood, or FBTK bag. The blood bag must be empty or removed; blood on a different access does not block the selected line.
- Medic-role providers retain thoracostomy access but no longer receive a chest-tube tray option. Doctor-role providers retain thoracostomy plus chest-tube access.
- Check Breathing / Inspect Chest no longer enter a redundant ACME roll-only `Preparing...` stage when native ACM already owns the patient roll.
- Leaving interaction range during `Preparing...` now permanently cancels that preparation generation; it cannot later launch when range changes again.
- `Preparing...` is now text-only with no black background panel.
- Patient-spawner casualties now receive their plate carrier inside the initial spawn/loadout transaction, before unconsciousness or injuries are applied.
- Semi-Fowler can now be initiated with no backpack or plate carrier as a true provider-held continuous maneuver. The provider freezes in the authored Putdown support pose and releasing/moving/leaving range or losing the maneuver lays the casualty back down.
- Unsupported/manual Semi-Fowler never auto-resumes after the provider yields; it must be initiated again.
- Supported Semi-Fowler remains compatible with BVM. CPR permanently cancels Semi-Fowler and direct BVM -> CPR swaps perform one authored lay-flat before compressions while keeping the chest-access lease alive.

### Wake posture

- Successful on-foot clinical wakes now pre-arm ACM's treatment/lying contract before ACE clears unconsciousness, so the casualty wakes into `ACM_LyingState` instead of immediately exiting to a normal prone/get-up animation.
- `Get Up` remains a separate patient action after consciousness returns. Vehicle wake behavior is unchanged.

### Consciousness and wake stimuli

- Fixed a CBA state-machine calling-convention regression introduced by the September 22 wake refactor. CBA invokes transition conditions with the casualty object directly, while the new wake gate expected an argument array; this could abort every normal wake transition.
- `ACM_core_fnc_canWake` now accepts both CBA's direct casualty-object call and normal array-style calls.
- The `ace_medical_WakeUp` observer now accepts the actual direct-object event payload instead of running `params` on an object.
- Ammonia inhalant, Slap Awake, Shake Awake, spontaneous wake and fracture-pressure stimulation now reach the same functioning canonical wake path again.
- Fracture-pressure stimulation now calls `ACM_core_fnc_requestWake` directly instead of manually publishing a parallel WakeUp event.
- Sedation, paralysis, active seizure, cardiac arrest and other explicit forced-unconscious blockers remain authoritative; the fix restores eligible waking rather than bypassing those gates.

### CPR / BVM chest access

- The chest-access preflight is now a single-click state: the medical menu closes immediately, a top-center **Preparing...** banner appears, and repeated CPR/BVM clicks cannot enqueue duplicate carrier animations.
- Escape/F0 during Preparing cancels that exact generation, releases only its chest-access lease, clears the banner and reopens the medical menu.
- Direct Pressure now yields before carrier/head/intervention animation ownership and remains animation-passive for the full native CPR/BVM lifetime instead of resuming when the short launcher treatment ends.
- Direct Pressure episodes now persist across CPR/BVM: its PFH, input ownership and target remain intact while the clinical marker/provider pose yield, then resume only after CPR, BVM and their bounded transfer window are all clear.
- Semi-Fowler suspension is lower priority than active intervention patient animation/physics and will not re-elevate during CPR, BVM or the CPR/BVM transfer window.
- CPR/BVM use one stable maneuver-family chest-access lease across repeated middle-mouse swaps. Provider-local and patient-owner transfer windows both prevent carrier restoration in the gap.
- Carrier restoration now has its own accelerated patient choreography: 0.75 s lift + 0.02 s hold + 0.88 s lower, with a token-scoped 1.60x patient animation speed and guaranteed reset to 1.0.
- A new chest intervention clicked during the short carrier-return animation queues behind that restore instead of waiting until the 12-second fail-open timeout.
- CPR and all BVM variants now use the same plate-carrier chest-access preflight.
- Plate-carrier custody remains active while either CPR or BVM is active, including repeated middle-mouse swaps between the two interventions.
- CPR -> BVM and BVM -> CPR handoffs use a bounded provider-local transfer token so the carrier cannot be restored during the transition gap. If the replacement maneuver fails to start, normal restoration resumes automatically.
- Patient-owner restoration also refuses to put the carrier back while live CPR or BVM is present, providing a second guard against stale provider cleanup.
- Carrier-off choreography now uses dedicated faster chest-access timing: 0.70 s lift, 0.04 s top hold and 0.78 s lower. These values do not change Semi-Fowler/head-elevation timing.
- Removed the extra synthetic settle delay after carrier removal/lowering. The queued intervention may launch on the first readiness frame, before the medic4 provider pose reaches its 2.2 s frozen hold.

### Version identity

- Public/debug version advanced to 1.2.3.
- HEMTT package version advanced to 1.2.3.0.
- Stable 1.2.3 runtime identity uses internal build B152 with no RC suffix in the debug menu.

## 1.2.2 cumulative update

Updated 19 September 2026. Version 1.2.2 incorporates the complete 1.2.1-rc1 patch series and aligns the release metadata. Consolidates all subsequent patches from 18–19 September, through [8fd12c0](https://github.com/hesherson/ACM-Extended/commit/8fd12c016f17504b05781925f095d75f0fbe9424). The [covered commit range](https://github.com/hesherson/ACM-Extended/compare/f2b6c482123aff1a60234e4d2b737e44de33767c...8fd12c016f17504b05781925f095d75f0fbe9424) includes 132 commits. The release check corrections and removal of the experimental drag handle are also included.

Build public releases from `main`. The experimental drag handle remains on `dev` only.

These notes describe the combined current behavior. Later corrections take precedence over intermediate implementations in the individual patch records.

### Build, debug and settings

- Removed Attach Drag Handle and Release Drag Handle from release packages, including releases built from dev. Experimental actions are available only in dev or launch builds from the dev branch.

- Fixed a missing UI scaling definition when changing syringe size in the Narc Box.
- Fixed the duplicate ACE_Actions declaration and invalid inheritance that stopped HEMTT with L-C03/L-C04. Patient actions use the existing action tree, preserving Get Up.
- Updated the public/runtime version and debug overlay to 1.2.2. HEMTT and native addon metadata now use 1.2.2.0.
- Separated shared gameplay settings from client preferences. Gameplay rules remain globally controlled; presentation, accessibility, interface and debug preferences are controlled by each client and cannot be overridden by the server or mission.

### Medication pushes and IV tray

- Reworked the Seconds to Push field with an explicitly editable control and click focus. Carousel shortcuts and click areas now leave the field available for typing.
- Moved the gray recommended time onto a separate label so it cannot replace entered digits. Correcting an invalid duration now updates the Push button while typing. The duration row still follows the Push button layout.
- A blank seconds field defaults to a push lasting 3 seconds in both normal and Hardcore medication modes. Gray suggested times are guidance; entering a duration selects that duration, within 1–300 seconds.
- Restored continuous syringe plunger movement during Hardcore pushes, following the actual remaining medication volume.
- Corrected the IV tray catheter fan's visual anchoring.

### Transfusions and access selection

- Fixed held IV bag and custom line visibility for other players, including players joining during a hold. Observer props follow the existing lowering and cleanup lifecycle. Corrected a remaining client ownership check that rejected observer visuals after the initial patch.
- Removed the separate Hardcore Transfusion setting. Bag preparation, Y lines, flushing, infusion and access site management are now the standard workflow.
- Removed the 250 mL saline bag minimum. Y lines still require compatible saline and retain the configured flush volume rule.
- Retained the standard calcium/citrate and hypothermic coagulation values. Old exported Hardcore Transfusion values no longer select an alternate model.
- Fixed IV/IO access selection so clicking a site updates the selected access, top left name, artwork and bag lists together.
- Added the normal button sound to access site clicks and removed the top left IV/IO toggle. The inventory source switch remains available.

### Shared menus and provider cleanup

- Carry Assist now handles left click and Escape directly as well as through CBA. Cancellation removes both input paths and releases the patient, and the shared holding animations include native crouch and prone exits. Stale callbacks cannot cancel a later action.
- Chest seal and ventilator menu entry no longer waits for a provider stance or holster animation. Each provider has one pending menu request and one display update loop.
- Fixed duplicate chest menu updates bypassing finger drag resistance. Reopening cannot inherit an old panel's drag state, and a late unload cannot close a newer panel.
- Chest workspace restoration waits for the last viewer and cannot restore gear or positioning over a new session. Server cleanup releases viewers lost through death, respawn or disconnect.
- Dead patients no longer trigger the ventilator recovery warning or disable its controls solely because they died. Connected devices remain available to multiple viewers and for manual recovery.
- Fixed Head Tilt–Chin Lift, Carry Assist, Feel Pulse and stethoscope startup or cleanup aborting on string key handler IDs. Manual holds have a server watchdog for abandoned providers and preserve another provider's replacement session.
- Patient death preserves treatment evidence and attached equipment. Provider death or replacement clears the affected local action and UI without opening menus on the replacement player.

### CPR and BVM on servers

- Restored ACM BVM control flow and removed the added heartbeat, server expiry worker and per-frame replicated session check. Native breath timing, oxygen use, pause/resume and CPR compatibility are retained.
- In 1.2.2, starting BVM fully released that provider's Direct Pressure. In 1.2.3 RC3 this is superseded: CPR/BVM now temporarily yield the same-provider pressure episode and allow it to resume after the maneuver family ends.
- Prevented new pressure on any body region during an active maneuver. Stale pressure callbacks and earlier queued menu/stance callbacks cannot cancel BVM or replace its controls.
- Fixed CPR cancellation leaving the provider in the compression animation. Cancellation disables animation re-entry and releases the patient before removing input handlers, then plays the existing exit animation and queues a normal movable crouch. CPR loop states now include native exit connections, and stale assessment holds are retired before a new maneuver starts.
- Pausing CPR disables the compression loop before changing pose. Repeated starts, respawn, disconnect and abandoned CPR sessions now receive session cleanup without stopping another provider's BVM.
- Corrected boolean status comparisons that interrupted CPR and BVM updates, including BVM oxygen status.
- Fixed string input handler IDs interrupting BVM startup or cleanup and leaving providers stuck or patients permanently reserved.
- Release the captured BVM session on cancellation or respawn, with server cleanup for provider death and disconnect. Pausing ventilation still reserves the patient, and old cleanup cannot cancel a newer session.

### Field Blood Transfusion Kit

- Blood collection now requires IV access. IO collection is disabled with an IV required message and is rejected before consuming the kit.
- Corrected collected volume yield and recognition of a full bag.
- Collection respects bag capacity and available donor blood, with consistent volume accounting. Existing fresh blood metadata and multiplayer transfer are retained.

### PEA and the AED monitor

- Default PEA now uses a narrow tracing resembling sinus rhythm, with P, QRS and T components, including obstructive PEA without severe uncovered transfusion burden.
- The existing wide complex PEA tracing is reserved for a severe transfusion burden not covered by calcium. ACME uses its current transfusion/calcium model as a gameplay proxy for this appearance; it does not simulate a measured potassium level.
- At an 80 BPM resting baseline, more than 2 L of uncovered burden selects the wide tracing. Calcium coverage can narrow it while another unresolved cause keeps the patient in PEA.
- The monitor detects this morphology change while open and when reopened, preserving electrical beat timing. Both forms remain pulseless and nonshockable; arrest entry and ROSC rules are unchanged.

### Seizures and the patient spawner

- Added Head > Debug > Induce Seizure for living patients who are not in cardiac arrest. It requires the provider's debug setting and runs on the patient owner without the normal treatment stance/weapon preparation.
- Unified seizure presentation around the shared seizure state machine, including Sarin while preserving ACM's original Sarin onset threshold.
- Reworked startup so a settled unconscious or spawned training patient can begin convulsing without needing CPR or a manual roll first. The driver starts the gesture directly and preserves a downed patient's supine, prone or elevated hold during the animation handoff.
- Corrected seizure speed to 1.05 times each native clip's speed. The previous shared speed value made the clips much too fast. Spasm3–6 now last approximately 4.0, 4.1, 4.6 and 7.4 seconds.
- Published seizure state before collapse, prevented patients from waking spontaneously during active seizures, and stopped generic pose settling or manikin pose maintenance from canceling the episode.
- Seizures yield to CPR, active rolls, vehicles and drag/carry. Repeating the debug action can recover an interrupted visual driver without repeating the collapse.
- Full heal, episode replacement and stop clear the seizure gesture and invalidate delayed callbacks, preventing an old episode from restarting.

### Patient positioning

- Release builds omit the experimental drag handle regardless of branch. It remains available in dev or launch builds from dev. Standard ACE dragging and carrying remain available.
- Semi-Fowler's is unavailable for standing or crouching patients, including when an old lying flag remains. Eligibility is checked in the menu and again before positioning.

### Finger thoracostomy and chest seals

- Added removal and burping of a seal over a finger thoracostomy tract. After removing the seal, the existing tract can be swept again without consuming another kit, then used for a chest tube.
- In Adjust Thoracostomy, put down the held tool. Right click the surgical seal to remove it; scroll five notches to lift and burp a corner, and reverse the wheel to lay it flat. Select the finger and click the open tract to repeat the sweep.
- Traumatic and surgical chest seal burping has no timer or cooldown. Each completed five-notch peel triggers one treatment, activity log entry and animation request. Scroll again to start another peel immediately, or reverse the wheel to lay the corner flat.
- Accepted burps request the corresponding chest seal treatment animation on the provider. Scrolling a fully lifted corner immediately starts another peel cycle without moving off the seal. Both seal types remain usable on a corpse without restarting physiology.
- Chest seal Flip waits for the actual provider roll animation before physically rolling the patient. Entry transitions no longer trigger the flip; closing, canceling or timing out the panel cancels a pending roll.
- Aftercare acts on the selected side and preserves unrelated seals and a chest tube on the opposite side.
- Current gameplay behavior: an open finger tract vents air, while sealing it can allow pressure to recur if an internal leak remains. No penalty is added for time spent open, and the tract does not close spontaneously. Continuous passive blood drainage belongs to chest tubes; inadequate preparation can flag the incision for infection.

### Auscultation controls, sound and posterior view

- Fixed remote observers seeing Feel Pulse and Auscultate Chest continue animating after the provider reached the frozen pose. The followup corrects the same client ownership check used by bag visuals.
- The bell opens at the cursor and is 19% larger. Hold left mouse to listen and move it with drag resistance; it shrinks by 12% while pressed. Releasing lifts it and stops contact sound.
- Left lung, right lung and cardiac sounds mix continuously as the bell moves, without restarting their phase at each listening point.
- Restored all 21 stethoscope sounds to their original levels. Outside audio now drops to 10% while listening, with chest sounds kept separate from that reduction.
- Added a Front/Back view button using the existing body textures at matching scale. Anatomical left/right mapping follows the selected view. Switching views lifts the bell and changes the diagram without physically rolling the patient.
- Added basal crackles on the affected lung when hemothorax fluid exceeds 0.3 L, increasing to full contribution at 1.1 L. Draining fluid reduces the finding; findings in the upper zones and opposite lung remain.
- Hemothorax listening uses ACM's pooled pleural fluid and finding for the affected lung, rather than introducing separate left/right fluid volumes.
- Lung sounds fade out at the diaphragm. Below it, the front view retains only a narrow centerline cardiac field, fading sideways and downward; lower lateral areas are silent. The back view uses lung fields without anterior cardiac listening points.
- Closing or replacing the scope panel removes its sound objects and restores hearing attenuation; release and focus loss clear held contact.

### Visual effects, descriptors and icons

- Reduced ketamine water distortion amplitudes by another 25% across dose and debug tiers, preserving wave timing, easing, blur and chromatic response.
- Clinical descriptor mode now uses Severe Ecchymosis for extensive bruising in chest inspection and injury list rows.
- Dress Junctional Wound now uses the same medical menu icon as Pressure Bandage.

### Validation status

The initial ACE action config correction passed its focused config check and the existing 20 RC1, drag and seizure checks at that point. Subsequent patches received source or numerical checks covering registration, class duplication, UI selection, animation ownership, sound mixing, waveform samples and handling of stale callbacks.

The earlier supplied Windows release log confirmed successful packaging of 14 PBOs for 1.2.2.0. The missing UI scaling definition has been corrected, and the experimental drag handle has now been removed from the public release. The current release source passed all 31 focused tests, including HEMTT 1.21.0 strict checks with no code diagnostics, complete addon config compilation, release transport boundaries, seizure behavior contracts and chest interaction contracts.

Pull `main` and rebuild the release package to include the removal. This new package has not been built on Windows or tested in Arma here. Confirmation in Arma remains necessary for normal ACE dragging and carrying, seizure startup and speed, chest animations, transfusion selection, audible auscultation mixing and PEA transitions, including patients owned by another machine.

The version update changes release metadata and documentation; the cumulative gameplay changes are listed above.

The medication duration followup passed 25 focused checks on this branch, including strict HEMTT diagnostics, complete config compilation and SQF execution of the duration readers and input filtering. Mouse focus and actual keyboard entry still require verification in Arma. See the detailed input patch record below.

The release build followup produced 14 PBOs from each branch with HEMTT 1.21.0 using `--no-bin --no-sign --no-archive`. Inspection of the packaged binary config, GUI renderer and startup script confirmed that every drag handle action and startup call is absent. The separate development build retains its actions. Main passed 9 checks with its development-only check skipped; dev passed all 21 checks. Full Windows asset binarization and in-game verification remain outstanding.

The provider hold followup passed 18 checks on each branch, including SQF execution of observer recovery and packet ordering, strict HEMTT diagnostics and full addon config compilation. Two-client Arma verification remains outstanding.

The server bag and BVM followup passed 33 checks on each branch, with one optional development package check skipped. Both branches built 14 PBOs with HEMTT 1.21.0 using `--no-bin --no-sign --no-archive`; targeted package inspection confirmed the new runtime is included. Dedicated server gameplay remains unverified. Update the server and every client, then restart the mission.

The bag visibility and CPR stop followup passed 72 focused checks on each branch, with one optional development package check skipped. Both produced 14 release PBOs. Revised client/server tests reproduce the earlier failures and verify the corrected paths. Actual multiplayer rendering and animation still need verification.

The seal burping and Carry Assist followup passed 124 focused checks on each branch, with one optional development package check skipped. Both built 14 release PBOs without binarization, signing or archiving. The new tests reproduce the previous seal latch failure and execute the actual Carry Assist cancel callbacks. Arma multiplayer input and animation still need verification.

The removal of the burping timer passed 25 focused checks on each branch, including immediate repeat peels, strict HEMTT diagnostics and config compilation.

The BVM startup followup passed 95 focused checks on each branch, including complete startup, pause/resume, cancellation, CPR, Carry Assist, shared menus, strict HEMTT diagnostics and config compilation. Both branches built 14 release PBOs using `hemtt release --no-bin --no-sign --no-archive`. Windows asset binarization, signing and live multiplayer playback were not tested here.

The native BVM restoration passed 108 focused checks on each branch, including repeated Direct Pressure to BVM transitions, native breath delivery, pause/resume, cancellation, rejected starts, provider lifecycle cleanup, CPR, Carry Assist, shared menus, strict HEMTT diagnostics and config compilation. Both branches built 14 release PBOs with `hemtt release --no-bin --no-sign --no-archive`. Windows asset binarization, signing and live Arma multiplayer behavior were not tested here.

The stethoscope audio correction passed 37 focused checks on each branch, including chest interaction contracts, treatment cleanup, strict HEMTT diagnostics and complete config compilation. All 21 diagnostic gains were compared with the original source and match exactly. Both branches built 14 release PBOs without binarization, signing or archiving. In-game listening remains unverified.

### Detailed patch records

- [Stethoscope audio correction](docs/patch-notes/2026-09-20-stethoscope-audio.md)
- [Restore ACM BVM flow](docs/patch-notes/2026-09-20-bvm-native-flow.md)
- [BVM startup cancellation](docs/patch-notes/2026-09-20-bvm-startup.md)
- [Chest seal burping without a timer](docs/patch-notes/2026-09-20-burp-no-timer.md)
- [Repeat seal burping and Carry Assist release](docs/patch-notes/2026-09-19-burp-carry-release.md)
- [Shared menus and death cleanup](docs/patch-notes/2026-09-19-shared-menus-death-cleanup.md)
- [Bag visibility and CPR stop followup](docs/patch-notes/2026-09-19-bag-visibility-cpr-stop.md)
- [Server bag visibility and BVM recovery](docs/patch-notes/2026-09-19-server-bag-bvm.md)
- [Provider hold synchronization](docs/patch-notes/2026-09-19-provider-hold-observers.md)
- [Release build drag handle exclusion](docs/patch-notes/2026-09-19-release-drag-build-gate.md)

- [Transfusion and thoracostomy](docs/patch-notes/2026-09-19-transfusion-thoracostomy.md)
- [Patient motion and ketamine](docs/patch-notes/2026-09-19-patient-motion.md)
- [Chest interactions, drag rope and held auscultation](docs/patch-notes/2026-09-19-chest-interactions.md)
- [Final seizure speed correction, posterior auscultation and clinical descriptors](docs/patch-notes/2026-09-19-auscultation-seizures.md)
- [PEA morphology](docs/patch-notes/2026-09-19-pea-morphology.md)
- [Release check corrections](docs/patch-notes/2026-09-19-release-warnings.md)
- [Release drag handle removal](docs/patch-notes/2026-09-19-release-drag-removal.md)
- [Medication push duration input](docs/patch-notes/2026-09-19-push-duration-input.md)
- [Discord posts and patch index](docs/patch-notes/README.md)
