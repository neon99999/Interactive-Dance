# Components to drop into the project

## osc_out.tox: inputs to the projection rig (OSC)

Sends every input (wearables, body tracking, camera motion), the music clock, MIDI notes and the phase to the Projection Mapping Rig as OSC. The rig owns the connections and the looks; this only sends data.

- Address list (v0.2): `global-knowledge/coms/dance-workshop--projection-mapping-rig/osc-addresses.md` on the studio PC.
- Source: `TouchDesigner/project1/osc_out/osc_logic.py` (tested: `tests/test_osc_logic.py`) and `osc_frame.py`.

**Install (once, on the show laptop):**
1. Open `DanceWorkshop.toe`.
2. Drag `osc_out.tox` from this folder into `/project1` (the same network as `inputs`, `transport`, `phases`).
3. Select it, press P. OSC page: **Send OSC** on, **Rig Port** 9000. **Status** shows how many messages a second it sends.
4. Ctrl+S, so the `.toe` keeps it.

**Test with no sensors:** turn on **Test Signals**: moving tilt, a hit every 2 s, a button every 5 s, body and camera values on every address.

**Song BPM:** set it to send `/clock/beat` while the music plays (0 = no beats).

Why a `.tox` and not the `.toe`: it was built on the studio PC, whose saved `.toe` loses the laptop's media paths and webcam. Dropping the tox into the laptop's own `.toe` keeps the show settings.
