# Interactive Dance

TouchDesigner tools for interactive dance projects.

> **Branch `feature/inputs-only` (from 2026-11-30): this project is now the input side only.** It reads the movement inputs and the music and sends them to the Projection Mapping Rig, which makes all the visuals. The visuals, mappings, engine, control panel and stage screen were removed; the Cali show version with visuals is git tag `cali-show-playback-2`. Most of this README and the student guides in `docs/` still describe that version.

What it does now:

- plays music and a MIDI file of events on one clock (play, pause, seek, reset)
- movement inputs: simulated controls, OSC, serial (USB) wearable sensors, camera motion, and body tracking with MediaPipe, including stage zones
- the piece in 10 phases, switched by MIDI notes of the song or number keys
- `osc_out`: sends every input, the music clock, the notes and the phase to the rig as OSC (address list: `global-knowledge/coms/dance-workshop--projection-mapping-rig/osc-addresses.md`)
- `video_out`: sends the webcam picture and the body mask to the rig with Spout
- monitor panels for MIDI notes, wearable sensors and body tracking
- English and Spanish labels for the monitors

**Status:** the development milestones are done and tested inside TouchDesigner on Windows. The wearables have run on a breadboard and MediaPipe with a webcam on the show laptop; macOS is untested; see [docs/archive/DEVELOPMENT_STATUS.md](docs/archive/DEVELOPMENT_STATUS.md) (old, from the visual project).

## Requirements

- [TouchDesigner](https://derivative.ca/download) 2025.32280 or later (the free Non-Commercial licence is enough)
- Tested on Windows 11. Nothing in the project is Windows-specific, but macOS is untested.

## Quick start

1. Clone or download this repository.
2. Open `TouchDesigner/DanceWorkshop.toe` in TouchDesigner.
3. Go into `project1` (double-click it). Open the **stage** (below) for one screen with everything, or use the components in the **Dance toolkit - start here** box. Click one and press **P** to see its controls; press **I** to go inside.
4. On **transport**, turn **Play** on. The test track plays (a click every second, tones at 5, 10, 15 and 20 s) and the demo assignments show a circle at 5 s, double its size at 10 s, hide it at 15 s and flash the screen at 20 s.
5. To check a MIDI file against your music, watch **midi_monitor** next to the components: each note number flashes up as it plays. To check a wearable motion sensor, watch **imu_monitor** (raw motion graphs) or **wearable_monitor** (every dancer signal).
6. On **visuals**, press **Open Output Window** (Output page) to show the result full screen.

The final image is `visuals/null_out`. It is also shown as the background of the `visuals` network.

## The stage (the main screen)

Click **stage** in `project1`, press **P** and pulse **Open Stage Window** on its Stage page (or run `op.Stage.Open()`). The window fills the screen; put it on the laptop screen and the output window on the projector.

- **Big view** (top left): the output. Click a tile to see that instrument or monitor big; click **Output** to go back.
- **Tiles**: Output, four instruments (Noise, Camera, Shapes, Particles; Colour Tiles, Media and Trigger Shape have no tile) and the three monitors (Body Tracking, Wearables, MIDI Notes). Each instrument tile has its **On** switch. A hidden instrument's tile stays dark, so it does not cost frame rate, until you click it.
- **Controls** (right): the control panel's five tabs, the same as below.
- **Bottom bar**: Play, Reset, the time, three tests, Open / Close Output Window and English / Español.

The tests change a few settings and put them back when you switch them off: **Test Track** plays `media/test` with the demo cues (a circle at 5 s, bigger at 10 s, gone at 15 s, a flash at 20 s), **Test Pattern** shows the Camera instrument with its test pattern, and **Test Dancer** sets inputs **Use** to Test (a made-up dancer, no webcam needed).

## The control panel (one panel for everything)

Click **control** in `project1` and press **P** (or run `op.Control.OpenPanel()` for a floating window). It has six tabs (Basic: five; Instruments is Advanced only):

| Tab | What is on it |
|---|---|
| **Show** | Level (Basic, Advanced), Language, the music (Play, Reset, files, position) and the output window (Screen, Borderless, open, close, Level, Saturation, Blackout); Advanced adds the whole-picture effects (Glitch, Outline, Melt) |
| **Phases** | The 10 phases of the piece, the note that starts each one, Save Show / Load Show (see **phases** below) |
| **Instruments** | Advanced only. One section per instrument (Particles, Camera, Noise, Colour Tiles, Media, Trigger Shape): Preset, Reset to Preset and sliders; Camera also its source and Status |
| **Composition** | Every instrument's On (Basic) and Opacity (Advanced), and the Media folder: what is in the picture (the stacking order is fixed). Shapes is Advanced only |
| **Movement** | The 4 connections of the phase, one section each: On, Source, Input, Instrument, Does, Note, Amount; Advanced adds From, To, Smoothing, Sensitivity |
| **Inputs** | Basic: Webcam Use and Status, Wearables Read Serial and Status. Advanced adds the webcam and port choice, Use Wearable 1-3, Stage Zones, body-tracking details, test signals and OSC |

**Level**: **Basic** is for students and shows what they need (music, phases, which instruments are on, the connections, inputs on or off); **Advanced** shows every setting. The panel holds no values of its own: each control is bound to the real parameter on its component, so changing either changes both, and MIDI, presets and mappings work as before. What the panel shows is the table `control/layout` (tab, section, component, parameter, level: 1 = Basic, 0 = Advanced only; a colour row such as `Colour1` is one colour control): edit a row and run `op.Control.Rebuild()`. Labels and help follow the Language switch. A tab with nothing on it at the current Level is left out.

## The four components

### transport: music and MIDI

| Control | What it does |
|---|---|
| **Audio File** | The music (WAV or MP3) |
| **MIDI File** | A Standard MIDI File (`.mid`) with the events for that music |
| **Play** | On plays, off pauses. Audio and MIDI always move together |
| **Reset** | Back to 0 seconds |
| **Seek To** + **Seek** | Jump to a position in seconds |
| **Position** / **Length** | Current position and track length (read-only) |

Only Note On messages are used: the note number (0-127) is what an assignment listens for. Velocity, channel and Note Off are ignored.

### engine: the assignment tables

On the **Assignments** page, **Edit MIDI Assignments** opens the MIDI table, which has up to 16 rows:

| note | target | action | value | duration |
|---|---|---|---|---|
| 60 | layer1 | show | | |
| 62 | layer1.scale | set | 2 | |
| 64 | layer1.opacity | fade | 0 | 2 |
| 65 | master.flash | trigger | 1 | 0.5 |

- **note**: the MIDI note number, 0-127.
- **target**: `layerN.value` or `master.value` (see below). A bare `layer1` means `layer1.visible`.
- **action**:
  - `show` / `hide` sets the value to 1 or 0.
  - `toggle` switches between 0 and 1.
  - `set` jumps to the value, or glides there over the duration if one is given.
  - `fade` glides to the value over the duration (seconds).
  - `trigger` holds the value for the duration (default 0.2 s), then returns to what it was.
- When two rows change the same target at the same moment, the **lower row wins**.

Layer values: `visible`, `opacity`, `red`, `green`, `blue`, `scale`, `x`, `y` (-1 to 1, 0 = centre), `rotate` (degrees), `content` (0 circle, 1 square, 2 triangle, 3 noise, 4 rings, 5 media, 6 text) and `effect` (0 none, 1 blur, 2 edges, 3 invert). Master values: `level`, `blackout`, `flash`.

Rows with a mistake are skipped, and the reason is listed under **Show Errors**. The rest keep working.

The look at any moment is worked out from the music position: every note before that point is replayed. So pausing never repeats an action, and seeking or Reset always shows the right state, including half-finished fades.

**Edit Input Assignments** opens the input table, which maps movement signals onto the same targets:

| signal | target | in_min | in_max | out_min | out_max | smoothing |
|---|---|---|---|---|---|---|
| sim_level | layer1.opacity | 0 | 1 | 0.2 | 1 | 0.3 |
| sim_zone | layer2 | | | | | |
| camera_left | layer3.scale | 0 | 0.3 | 1 | 2 | 0.5 |

- The signal is scaled from the in range to the out range and clamped. Blank ranges mean 0-1.
- **smoothing** is in seconds (0 = none).
- Input assignments are applied after MIDI ones, so a mapped input overrides the MIDI value for that target.
- They keep working while the music is paused.
- A signal that is not present (a sensor turned off or unplugged) is skipped, and the target falls back to its MIDI or starting value.

**Show Live Values** opens every value the engine is currently sending.

### inputs: movement signals

Every source adds signals to `inputs/signals`. Use their names in the input table.

| Page | Signals | Notes |
|---|---|---|
| **Simulated** | `sim_level` (0-1), `sim_trigger` (held button), `sim_zone` (on/off) | **Animate Level** moves `sim_level` on its own |
| **OSC** | one per OSC address: `/dancer/level` becomes `dancer/level` | Turn on **Receive OSC**; send to this computer on **OSC Port** (7000) |
| **Serial** | `serial_<name>` | Turn on **Read Serial** (off when the project opens), pick the **Port** and **Baud Rate** |
| **Webcam** | `camera_motion`, `camera_left`, `camera_right` | **Webcam**, **Use** and a read-only **Status** (below). Raise **Sensitivity** if the camera values stay small |
| **Pose** | `pose_present`, `pose_x`, `pose_hand_l`, `pose_hand_r`, `pose_spread`, `pose_energy`, `pose_handx_l`, `pose_handx_r`, `pose_level`, `pose_lean`, `pose_jump`, `pose_size`, `pose_zone`, `pose_zone1` ... `pose_zone5` | Body tracking settings. Turned on by Webcam page **Use: Body Tracking**. Needs the MediaPipe plugin (below) |

**One webcam, one switch.** On the **Webcam** page pick the **Webcam** once, then choose what it is for with **Use**:

| Use | Who opens the webcam | Camera signals | Pose signals and body mask |
|---|---|---|---|
| **Off** | nothing | 0 | 0 |
| **Movement Only** | camera_in (light) | yes | 0 (MediaPipe stopped) |
| **Body Tracking** | MediaPipe | yes, measured from MediaPipe's picture | yes |
| **Test (No Webcam)** | nothing | test pattern | test dancer |

**Status** (read-only, also shown over the picture on pose_monitor) says what is happening and what to do: no webcam chosen; the webcam does not open (another app holds it); MediaPipe starting (up to about 20 s); MediaPipe sees no webcam or cannot find yours (it lists what it sees); working, dancer seen or not. If Pose shows nothing, read Status first. The greyed **Motion From** (Webcam page) and **Tracking** (Pose page) show what Use set. The Camera instrument uses the same picture. MediaPipe's own overlay drawing is kept off, so the picture going to the visuals is clean; the tracked body is drawn on pose_monitor instead.

Serial devices should print one line per reading, in either of these forms:

```
accel=0.52, zone=1        name=value (or name:value) pairs -> serial_accel, serial_zone
0.52,1                    plain numbers (comma, space or ;) -> named by Value Names, e.g. "accel, zone"; otherwise serial_1, serial_2
```

Pieces that are not numbers are skipped, and lines starting with `#` or `[` are treated as log messages and ignored. Lines with non-printing characters (noise from a wrong baud rate, or a board's boot message) are skipped too. The values hold until the next line arrives.

The camera input measures how much the picture changes between frames, over the whole image and over the left and right halves. To use a value as an on/off zone, give it a narrow in range, e.g. `camera_left`, in 0.05-0.06, out 0-1.

### Body tracking (Pose page)

Body tracking uses the [MediaPipe TouchDesigner plugin](https://github.com/torinmb/mediapipe-touchdesigner) by Torin Blankensmith and Dom Scott (v0.6.0). It runs MediaPipe's pose model inside TouchDesigner, with no separate program and no internet.

**Setup, once per computer:** the plugin's `MediaPipe.tox` (187 MB) is too large for GitHub, so it is not in this repository.

1. Download `release.zip` from the plugin's [v0.6.0 release](https://github.com/torinmb/mediapipe-touchdesigner/releases/tag/v0.6.0).
2. Copy the `.tox` files from its `release/toxes/` folder into `TouchDesigner/toxes/` in this repository (create the folder). Git ignores it.
3. Open (or reopen) the project. `inputs/mediapipe` loads `toxes/MediaPipe.tox` itself.

**Use:** on **inputs**, Webcam page, pick the **Webcam** and set **Use** to **Body Tracking**, then watch **Status**. MediaPipe only runs with Use on Body Tracking, because it costs frame time. **Test (No Webcam)** adds a made-up dancer that walks and waves its arms, to try pose mappings without a camera.

| Signal | 0 | 1 |
|---|---|---|
| `pose_present` | nobody seen | a dancer is seen |
| `pose_x` | left edge of the picture | right edge (**Flip Left/Right** reverses it) |
| `pose_hand_l`, `pose_hand_r` (the dancer's own left and right hand, also in the mirrored webcam picture) | hand at hip height (0.5 = one torso length above the hips) | hand two torso lengths above the hips (arm straight up) |
| `pose_spread` | hands together | arms stretched wide |
| `pose_energy` | standing still (small landmark jitter is ignored) | big, fast movement: the head, arms and legs moving 1.5 torso lengths a second on average (**Energy Sensitivity** scales it; **Energy Smoothing**, default 0.3 s, calms it). Measured only between new MediaPipe results |
| `pose_handx_l`, `pose_handx_r` | arm stretched out to the picture left (0.5 = in line with the hips) | arm stretched out to the picture right (**Flip Left/Right** reverses it) |
| `pose_level` | deep crouch (hips 0.5 torso lengths above the ankles; the knees are used when the ankles are not seen) | standing (1.6 torso lengths) |
| `pose_lean` | upper body leaning 45 degrees to the picture left (0.5 = upright) | 45 degrees to the picture right (**Flip Left/Right** reverses it) |
| `pose_jump` | - | 1 for 0.15 s when a jump starts: both ankles (or the hips, when the ankles are not seen) rise faster than 2 torso lengths a second. **Jump Sensitivity** scales it. An event: OSC `/pose/jump` is sent once |
| `pose_size` | far from the camera: the torso is 0.1 of the picture (the whole body small) | near the camera: the torso is 0.5 of the picture. Use it as the distance from the camera. Not the same at every camera height or zoom |

- The level, jump and size thresholds are estimates from body proportions, not yet checked with a dancer.
- Left and right are the dancer's own. Sizes (except `pose_size`) are in torso lengths, so the values are the same near the camera or far from it. If the hips are out of the picture (a close webcam), the torso is estimated from the shoulders.
- **Smoothing** (seconds) steadies jittery values; **Hold When Lost** keeps the last values through short dropouts before they fall to 0.
- MediaPipe follows one dancer (its Pose page, number of poses = 1).

**An NDI camera** (for example a phone with an NDI camera app, placed better than the webcam): MediaPipe opens the webcam in its own browser, so it can use only a camera that Windows sees as a webcam; it cannot read an NDI stream inside TouchDesigner. To use NDI for body tracking:
1. Install NDI Tools (free, ndi.video) and start **NDI Webcam**.
2. In NDI Webcam, pick the NDI source. Windows now has a webcam named for NDI Webcam.
3. On **inputs**, Webcam page, pick that webcam in **Webcam**. Body tracking, camera motion and the Spout `camera` picture then all use the NDI stream.

Not yet tested here (NDI Tools is not installed on MINI-PC). NDI over Wi-Fi adds delay; use a wired network when you can.

**Stage zones:** **Stage Zones** (1-5, default 3) splits the picture into equal zones from left to right. `pose_zone` is the zone the dancer is in (1 = left, 0 = nobody seen), and `pose_zone1` ... `pose_zone5` are 1 in their zone and 0 elsewhere, ready for a layer's `visible`. **Zone Margin** (0.05 = 5 % of the picture width) is how far past a border the dancer must go before the zone changes, so standing on a border does not flicker. The zones follow `pose_x`, so **Flip Left/Right** flips them too.

**Body Mask** (default off) also asks MediaPipe for the dancer's outline, which the Camera instrument's **Echo: Dancer** uses. Turn it on only when you use Echo: Dancer: measured on MINI-PC with a C920 and a moving dancer, it cut MediaPipe's body updates from about 14 to 9 a second, with gaps of up to 2 s (off: under 1 s).

**Switching Use:** body tracking takes about 11-18 s to start every time (MediaPipe's browser starts and loads its model; Status says "starting"). When you leave Body Tracking, the browser is closed so it lets go of the webcam, and Movement Only opens it about 1.5 s later; going back, MediaPipe waits 2.5 s for the movement camera to let go. (Before this, Movement Only after Body Tracking failed with "Failed to start video" and TouchDesigner stuttered.)

If MediaPipe stops sending results (its browser stalls), the pose signals drop to 0 after 1 s instead of freezing on the last pose, and Status says so after 3 s: set **Use** to Off and back to Body Tracking.

### pose_monitor: see the body tracking

A panel next to wearable_monitor. The camera picture (from MediaPipe) fills the left, with the stage zones drawn over it: zone borders in amber, the margin either side as a shaded band, the dancer's position as a green line and the body as a teal skeleton. Below the picture, one block per zone lights up while the dancer is in it. On the right: BODY TRACKING, the source, DANCER SEEN or NO DANCER, bars for position, left and right hand, arms spread and energy, and the current zone.

- The top-left line is the Webcam page **Status**: read it when the picture or the skeleton is missing.
- The picture only shows with **Use: Body Tracking**; with **Test** the skeleton is drawn on a plain background.
- The skeleton is drawn from the same landmarks the pose signals use, so it shows exactly what is being measured. (MediaPipe's own overlay is switched off so it never reaches the visuals.)
- To see it bigger, right-click it and choose **View...**.

### midi_monitor: check your MIDI file

A panel next to the other components. While the music plays it shows the number of each MIDI note as it happens, large, with the background flashing on each new note, so you can see at a glance whether the notes land where you expect in the music. The line below shows the note names (60 = C4; Ableton calls the same note C3) and the playback time.

- **Hold Time** (Monitor page): how long each note stays on screen, 1.5 s by default. Notes played together are shown together.
- Like the engine it follows the playback position, so pausing, seeking and Reset show the notes due at that point.
- The numbers are the ones to use in the MIDI assignment table.
- To see it bigger, right-click it and choose **View...**.

### imu_monitor: check a wearable sensor

A panel that graphs the raw motion of a wearable (see `Firmware/`; up to three wearables send by radio to a receiver plugged into this computer): acceleration on top (x red, y green, z blue, in g; lying still, one axis reads about 1 g from gravity), rotation speed below (degrees per second), and the current values underneath.

1. Plug the wearable in by USB and close any other serial monitor (only one program can use the port).
2. On **inputs > Serial**: **Read Serial** on (it is off when the project opens), **Port** = the receiver's port, **Baud Rate** 921600 (for a wearable plugged in directly by USB: its port, 115200). **Status** shows `Reading COM3`, or `COM3 not found: plug in the receiver`, or `COM3 is a Bluetooth port, not the receiver`. A missing or Bluetooth port is never opened (either froze TouchDesigner), so a wrong Port is safe; reading starts within a second of picking the receiver's port or plugging it in.
   - **Use Wearable 1 / 2 / 3** (on by default): switch off the wearables a group does not use. Their `serial_wN_...` signals are dropped, so they reach no mapping, and wearable_monitor hides them.
3. Through the receiver, wearable 1 arrives as the signals `serial_w1_ax` ... `serial_w1_gz` (wearable 2 as `serial_w2_...`, wearable 3 as `serial_w3_...`), about 100 readings a second, plus `serial_w1_live` (1 while connected, 0 when lost). A wearable on USB arrives as `serial_ax` ... `serial_gz`. These names also work in the input assignment table.

Wearables on firmware v0.7 or later also send a small set of dancer signals, worked out on the wearable from every sensor sample (208 a second), so short movements are not missed. For wearable 1:

| Signal | Range | Meaning |
|---|---|---|
| `serial_w1_act` | 0 to 1 | Activity: how much the wearable is moving. Rises fast, falls over about half a second. Good for a level or opacity. |
| `serial_w1_gx` `_gy` `_gz` | degrees per second | Rotation speed. `gz` positive = turning left. |
| `serial_w1_pitch` | -90 to 90 | Forward end (towards the hand or toes) raised (positive) or lowered: arm or foot lifted. |
| `serial_w1_roll` | -180 to 180 | Rolled right (positive) or left. |
| `serial_w1_hit` | 0 or 1 | 1 for 0.12 s when a sharp hit starts: punch, stamp, sudden stop. Good for a flash, e.g. to `master.flash` with the default 0-1 ranges. |
| `serial_w1_hitdir` | 1 to 6 | Direction of the latest hit: 1 forward, 2 back, 3 up, 4 down, 5 left, 6 right (0 before the first). |
| `serial_w1_still` | 0 or 1 | 1 after half a second of holding still (a freeze). |
| `serial_w1_btn` | 0 or 1 | 1 while the wearable's button is held. |
| `serial_w1_mode` | 1 or 2 | Worn on the wrist (1) or the ankle (2); each mode has its own hit and movement thresholds. |
| `serial_w1_batt` | 0 to 100, -1 | Rough battery percentage, every 5 s (-1 = no reading). For checking the wearables; `serial_w1_battv` is the same in volts. |

Directions are on the body: the wearable is worn chip side out, USB connector towards the hand or the toes. Holding the button for 1.5 s switches between wrist and ankle mode (the motor buzzes once or twice). The wearable measures its gyro drift at power-up, so **keep it still for a second after switching it on** (the receiver's display shows `cal` until it has). When a wearable is lost, `act`, `hit`, `still` and `btn` drop to 0, so nothing stays switched on; the other values keep their last reading. The thresholds are starting values until they are tuned on recordings and on a body (see `Firmware/README.md`).

Controls (IMU page): **Window** (seconds shown), **Accel Range** and **Gyro Range** (the value at the edge of each graph) and **Signal Prefix** (pick Wearable 1-4 for `serial_w1_` ... through the receiver, or Wearable on USB for `serial_`). Until data arrives the panel says what to switch on.

### wearable_monitor: see every dancer signal

A panel with one card per wearable, so dancers can see what each signal does before it is mapped to anything. Each card shows the mode (WRIST or ANKLE, also as the colour of the top stripe), LIVE or NO SIGNAL, and one row per signal, in the same order as the receiver's display: an **activity** bar, **accel x/y/z** (`ax ay az`, in g, the receiver's top row of bars), **gyro x/y/z** and **pitch/roll** bars that grow left or right from the middle, and lamps for **hit** (with the hit direction), **still** and **button**. The value is printed at the right of each row.

- The second line of each card's header shows the battery (`batt 64% 3.92V`, or `batt --` until a reading arrives, every 5 s): orange at 20% or below, red at 10% or below.
- **Show Wearable** (Wearables page): **Wearables in use** (default) shows the ones switched on with **Use Wearable 1-3** on inputs > Serial, so a group with one wearable sees it full width with every signal live. Or **All three** side by side, or **Wearable 1/2/3** alone.
- **Accel Range** and **Gyro Range**: the values at the ends of the accel bars (2 g by default) and the gyro bars (500 degrees per second). Pitch runs to ±90° and roll to ±180°.
- **What the rows mean** (the wearable's x axis points along the forearm or foot, towards the hand or toes):
  - `ax ay az`: acceleration along the wearable's own three axes, in g. Lying still, the axis pointing up reads about +1 g from gravity and the others about 0; movement adds to that. This is where the wearable is pointing, plus how hard it is pushed.
  - `gx gy gz`: how fast it is turning around each axis, in degrees per second; 0 when not turning.
  - `pitch`: the hand or toe end raised (+) or lowered (-), -90° (pointing at the floor) to +90° (pointing at the ceiling). Lifting an arm forward raises it.
  - `roll`: the wearable twisted around the forearm or foot, -180° to 180°; 0 with the top facing up, about ±90° on its side. Turning a palm up or down changes it.
  - Pitch and roll are worked out on the wearable from the accel (gravity) and gyro rows, so they stay steady while the dancer moves.
- A wearable counts as LIVE while its readings keep changing (they do, slightly, even when it is held still) and the receiver has not reported it lost; after 1 s with no new reading it shows NO SIGNAL and fades.
- Each row is labelled with its signal name, and the card's header shows the prefix (`serial_w1_...`). Put them together for the input assignment table: the `act` row of wearable 1 is `serial_w1_act`. The hit row's value is the latest `hitdir` as a number and a name (`1 fwd`); the mode in the header is `serial_w1_mode` and LIVE is `serial_w1_live`.
- It reads the same `serial_wN_...` signals as the assignment table, so switch on **inputs > Serial** as for imu_monitor.

### mappings: connections (what students use)

Each phase has **4 connections** (mappings page **Connections**; control panel, Movement tab). A connection is one list of four menus:

| Control | What it does |
|---|---|
| **On** | Use this connection. It comes on when the four menus are set |
| **Source**, **Input** | Where the movement comes from (Wearable 1-3, Body, Camera motion, Song, Test) and which movement or moment. Input lists only that source's inputs |
| **Instrument** | The instrument it acts on; **Whole picture** is the master (Brightness, Saturation, Flash and the effects) |
| **Does** | Filtered by the Input. A **movement** (tilt, position, activity ...) offers **Controls: <setting>**: the movement sets the value all the time. A **moment** (hit, button, a song note, enters a zone ...) offers one-time actions: **Burst: <setting>** (jumps by Amount and falls back over 0.6 s) and the instrument's own actions (Trigger Shape: Pulse, Spin, More sides, Jump, Flash colour; Media: Play from the start, Next file, Random file; Colour Tiles: Shuffle the colours). Some inputs are both (still, dancer seen, in zone N): Does offers both |
| **Note** | The note number when Input is a note of the song (greyed out otherwise) |
| **Amount** | How much for a burst or a Trigger Shape action (greyed out for controls and counters) |
| **From**, **To**, **Smoothing**, **Sensitivity** | Advanced, for controls: the setting's values at the two ends of the movement (a new setting fills in its natural range), seconds of smoothing, and 2 = half the movement reaches To |

How it is stored: connection N is written into mapping slot N (Controls) or trigger N (a moment), so presets, phases and show files keep their format. Only slots 1-4 are used; slots 5-8 stay in the tables, unused. The mapping slots go to the engine after the input table, so a connection wins over both the input table and MIDI for its setting. The triggers are in `mappings/trigger_presets` (preset, slot, on, when, note, does, amount); does is a Trigger Shape action, `burst:<instrument>.<setting>` or `count:<instrument>.<counter>` (the engine adds 1 to the counter; Media and Colour Tiles watch theirs on `engine/live`). Logic and menus: `mappings/mapping_logic` (tested in `tests/test_mapping_logic.py`, `tests/test_triggers.py`).

- Song notes follow the playback position like the MIDI table: pausing repeats nothing, seeking and Reset land on the right state, and each note uses the phase in use at its moment. Wearable and body moments act live, also while paused. A continuous signal counts as a moment when it rises past 0.5.
- The Instrument and Does menus are built from the engine's list of targets, so new instrument settings appear by themselves (with their raw name until a translation is added to `lang/strings`).
- **Switching during the song:** the phase notes (Phases tab) switch the phase, and with it the connections. A MIDI table row `note, mapping.preset, set, 2` selects phase 2's connections only.
- The older pages (**Mappings 1-4**, **Mappings 5-8**, **Triggers**) still show the raw slots, for checking.

### phases: the piece in 10 phases, each with its own settings

The first way students build a piece: the music and its MIDI notes divide it into **phases**, and each phase keeps its own look: every instrument's settings, the triggers and the mappings. On the control panel: **Phases** tab. Student guides: `docs/student-guide-phases-en.md`, `docs/guia-estudiantes-fases-es.md`.

**Phases.** 10. The **Phase** menu selects one; **Note for This Phase** is the MIDI note of the song that starts it (-1 = none). With **Follow MIDI** on, the phase follows the song: before the first phase note it is phase 1, seeking moves it too, and the Phase menu follows. The number keys **1-9** select phases 1-9 and **0** selects phase 10, anywhere in TouchDesigner, the control panel too. A number key acts only when no other key comes 0.4 s before or after it, so typing a value (Note 60) does not switch the phase; keys with Ctrl/Alt/Shift are ignored.

**Snapshots.** While a phase is shown, every change to an instrument's Instrument, Source or Layer page is kept in that phase (checked every 10 frames). Selecting another phase first keeps the current one, then applies the new phase's values; a phase that was never shown starts as a copy of the one before. The connections of phase N are mapping preset N, so they switch with it. Stored in `phases/phase_settings` (phase, comp, par, value); rules in `phases/phase_logic` (tested in `tests/test_phases.py`). Old shows with presets A-D load as phases 1-4.

**Save Show / Load Show** (Phases tab) write and read one file, **Show File** (default `shows/my_show.json`, in the `TouchDesigner` folder next to the .toe; any other path works too). It holds the phases, their notes and settings, the song and MIDI file, the mappings and triggers, and every instrument's settings. **Autosave:** 3 s after a change the show is also written to `shows/autosave.json`; on open it is loaded when it is newer than the .toe. To move a show to a new version of the toolkit: Save Show, copy the `shows` folder into the new copy, open it and Load Show. **Show Status** says what happened.

### lang: English / Español

**Language / Idioma** on **lang** switches the labels, help texts and menus of the mapping page and the Pose page, and the texts on pose_monitor, between English and Spanish. The texts are in `lang/strings` (key, en, es): edit a cell to change a translation; a missing Spanish text falls back to English.

### visuals: four layers

`visuals/layer1` to `layer4` each have a **Layer** page with the starting look:

- **Visible**, **Opacity**, **Color**, **Scale**, **X**, **Y**, **Rotate**
- **Content**: circle, square, triangle, noise, rings, media or text
- **Effect**: none, blur, edges or invert
- **Media File**: a movie or still image, used when Content is media
- **Text**: used when Content is text

Assignments change these values while the show runs. Layer 4 is on top. The four layers reach the output through the **Shapes** instrument (below), which is **off by default**: turn **visuals/shapes > On** on (or MIDI `show shapes`) to see them. The visuals component itself has **Level**, **Blackout** and **Flash** for the whole image, and **Open/Close Output Window**.

`layer2`-`layer4` are clones of `layer1`: they share its network but keep their own settings. Edit the network inside `layer1` only.

**Resolution** (visuals, Output page) is the size of the final image, 1280 x 720 by default. Every layer (and every instrument) renders at it: set it to the projector's resolution on the show computer, or lower it if the frame rate drops.

#### Instruments

The output is made of **visual instruments**: Particles, Camera, Noise, Colour Tiles, Media, Trigger Shape and Shapes (the four layers). The rule, in one sentence: *any component inside visuals with a custom page named **Instrument** is an instrument.* Then, with nothing else to wire:

- each number, toggle or menu on its Instrument page (except **Preset**) is a target named `<instrument>.<parameter>`, e.g. `particles.energy`, usable in the MIDI table, the input table and the mapping page's Visual menu;
- a new slot's **From** / **To** come from that parameter's slider range;
- a **Visible** toggle makes `show particles` / `hide` / `toggle` work in the MIDI table;
- the engine publishes the value as the channel `particles_energy` on `engine/live`, which the instrument reads (as the layers do);
- its `out1` is its image, and the compositor puts it in the output (next).

**Compositor:** every instrument has two settings at the top of its Instrument page that place it in the output:

| Setting | What it does |
|---|---|
| **On** | In the output or not. An instrument that is off does not run at all, so it costs no frame time |
| **Opacity** | 0 invisible, 1 full |

The order is fixed, back to front: Media, Camera, Noise, Colour Tiles, Particles, Shapes, Trigger Shape. Each is laid **over** the ones below with its own alpha (Particles and Noise make their dark parts transparent), so the layers below show through. On and Opacity are mapping and MIDI targets too (`video.opacity` ...), and presets and Reset leave them alone. Up to four instruments show at once (the top four). After the compositor come the whole-picture effects (`visuals/master_fx`), then the master **Level**, **Saturation** (0 grey, 1 normal, 2 strong; target `master.saturation`), **Blackout** and **Flash**, then the output window as before.

**Whole-picture effects** (visuals Master page; control panel, Show tab, Advanced). Each is off at 0 and costs nothing then (a Switch TOP skips it). An effect acts only while a connection (or a MIDI or input-table row) drives it; the slider alone does nothing, so an effect never stays on after its connection changes. Targets `master.<name>`, so a connection can control one with a movement or burst it with a moment. Trails are on the Camera instrument (Echo: Whole Picture).

| Setting | What it does |
|---|---|
| **Glitch** | Bands slide sideways and the colours split (GLSL) |
| **Outline** | Mixes towards the edges only |
| **Melt** | The picture slides down, dark parts first, and slowly refreshes |


**Shapes** (`visuals/shapes`): the four layers as one instrument. On (off by default) and Opacity only; the layers keep their own settings and MIDI targets (`layer1.red` ...).

**Trigger Shape** (`visuals/trigger`, Instrument page): one polygon for teaching triggers. Off by default; always on top.

| Setting | What it does |
|---|---|
| **Sides** | 3 triangle ... 12 nearly a circle |
| **Size** | 1 = as tall as the image |
| **X** / **Y** | -1 to 1, 0 = centre |
| **Rotate** | Degrees |
| **Fill** / **Line** | Solid, or an outline of Line thickness |
| **Colour** / **Flash Colour** | White, Red, Orange, Yellow, Green, Cyan, Blue or Magenta |
| **Flash** | 0-1, how far towards Flash Colour |

The triggers (mapping page, above) act on these settings on top of everything else, so a mapping can set the size from a movement while a note pulses it. They are also ordinary targets (`trigger.sides`, `trigger.size` ...) for the MIDI table and mappings. The palette is `trigger/palette`.

**Particles** (`visuals/particles`, Instrument page): luminous particles flowing along a swirling field, on black. Built from POPs (a Particle POP loop with curl noise), rendered as soft glowing dots with trails and a colour palette.

| Setting | What it does |
|---|---|
| **On** | Show the particles |
| **Preset** | Calm, Flowing (default) or Energetic: sets the six settings below |
| **Reset to Preset** | Put the six settings back to the chosen preset |
| **Energy** | 0 almost still, 1 wild bursts |
| **Spread** | 0 a tight cloud in the centre, 1 the whole screen |
| **Turbulence** | 0 big smooth swirls, 1 small restless eddies |
| **Size** | 0 fine dust, 1 large glowing dots |
| **Colour** | Aurora, Ocean, Ember or Moon |
| **Trails** | 0 none, 1 long streaks |

Mapping targets: Particles: energy, spread, turbulence, size, colour, trails, on (`particles.energy` ...). The presets are in `particles/presets` (one row per setting, one column per preset): edit a cell to change a preset.

**Camera** (`visuals/video`; was Video Feedback): the webcam picture, with an optional echo (trails) of the dancer, of what moves, or of the whole picture. Off by default.

| Setting | What it does |
|---|---|
| **Echo** | **Off** (the plain picture), **Auto** (default: Dancer when available, otherwise Movement), **Dancer** (only the dancer repeats), **Movement** (only what moves repeats), **Whole Picture** (classic video feedback: the whole picture fed back into itself) |
| **Preset**, **Feedback**, **Zoom**, **Distortion**, **Colour** | The echo's length, zoom (grow outward), distortion (ripple and turn) and colour shift, in every Echo mode |

**Source** page: **Source** Webcam / Test Pattern and a read-only **Status**. Webcam never opens a camera itself: with **inputs > Webcam > Use** on Body Tracking it uses MediaPipe's image, on Movement Only the camera_in picture. **Dancer** needs **Body Mask** (Pose page) on. Targets `video.<setting>`.

**Colour Tiles** (`visuals/tiles`, from the ProjectionRig `scenes/scene_tiles.tox`): scrolling strips of colour tiles with shaped edges. Colour 1-5 are kept per phase (no palette menu). Connections offer only Tile Gap, Scroll Speed and Opacity (`tiles.tilegap`, `tiles.scrollspeed`, `tiles.opacity`; list in `mapping_logic.CONNECTION_SETTINGS`); the other settings stay on the Instruments tab; the moment **Shuffle the colours** re-deals the colours (counter `tiles.shufflecount`).

**Media** (`visuals/media`): the pictures and videos of one folder (sub-folders too) or one file.

| Setting | What it does |
|---|---|
| **Folder** | A folder or one file. Relative paths start at the TouchDesigner folder |
| **File** | The file shown now (the list comes from Folder; **Refresh** reads it again) |
| **Playback** | **Play** (videos play and loop) or **Position** (Position sets the place in the video: a movement can scrub it) |
| **Fade (s)** | Crossfade when the file changes; 0 = cut |
| **Fit** | Outside, Inside or Fill |

Moments: **Play from the start**, **Next file**, **Random file** (counters `media.restartcount`, `media.nextcount`, `media.randomcount`). No speed or zoom on purpose.

**Noise** (`visuals/noise`): moving noise patterns only (no camera): clouds, marble, lava, folded and smeared by feedback. Off by default; under Particles, its dark parts transparent.

| Setting | What it does |
|---|---|
| **Preset** | Smoke (default), Lava or Storm: sets the six settings below |
| **Reset to Preset** | Put the six settings back to the chosen preset |
| **Scale** | 0 fine grain, 1 big slow shapes |
| **Speed** | 0 almost still, 1 boiling. Changing it never makes the pattern jump |
| **Detail** | 0 soft and smooth, 1 rough and grainy |
| **Warp** | 0 plain noise, 1 marbled swirls folding into themselves |
| **Feedback** | 0 no trails, 1 long smears drifting outward |
| **Colour** | Smoke, Lava, Ocean or Neon |

Mapping targets: Noise: scale, speed, detail, warp, trails, colour (`noise.scale` ...), plus on, opacity, blend, order. Presets are in `noise/presets`, palettes in `noise/palette_*` (pos, r, g, b, a). It costs about 2 ms per frame on MINI-PC.

**Who sets a value** (layers and instruments alike), lowest to highest: the parameter itself (your manual setting), then MIDI events up to the song position, then the input table, then the mapping page. A mapping only takes over while it is **On** and its movement signal exists; switch it off and the manual setting (or MIDI) is back. Two things to know:

- once a MIDI event has set or faded a value, the parameter has no effect on it for the rest of the song, until you seek before that event or Reset;
- a wearable switched off with **Use Wearable** removes its signals, so its mappings hand back control; body tracking switched off keeps its signals at 0, so a mapping on it holds its From value.

## Testing

The automatic tests run inside TouchDesigner, take under a minute and leave your tables and settings as they were. Open the Textport (**Alt+T**) and run:

```python
op('/project1/tests/engine_tests').module.Run()
```

Results appear in `project1/tests/results` (106 checks): MIDI actions, conflicts, pause, seek, reset, real playback, invalid rows, rendered pixels for every content type and effect, four layers, simulated inputs, OSC, serial lines, the camera test pattern, the pose Test Dancer, the mapping page, MIDI preset switching, the language switch, and the visual instruments (MIDI set, show, hide and fade on instrument settings, mappings driving them and handing back to the sliders, presets and Reset, and the compositor order and opacity).

The plain-Python unit tests (show logic, serial parser, motion model, pose signals and the mapping page) need no TouchDesigner:

```
python -m unittest discover -s tests -v
```

`project1/test_t01` is the original audio/MIDI sync test: `op('/project1/test_t01/sync_test').module.Start()`.

The test media in `media/test/` is generated by `tools/make_test_media.py` (standard library only).

## Repository layout

```
TouchDesigner/
  DanceWorkshop.toe        the project; open this
  project1/
    transport.tdxn         music + MIDI clock
    engine.tdxn            assignment tables and the engine
    engine/show_logic.py   the rules (pure Python, unit-tested)
    inputs.tdxn            movement signals
    inputs/serial_parse.py serial line parser (pure Python, unit-tested)
    visuals.tdxn           layers, compositing, output
    midi_monitor.tdxn      shows MIDI notes as they play
    imu_monitor.tdxn       graphs a wearable's motion sensor
    wearable_monitor.tdxn  shows every wearable signal live, per wearable
    pose_monitor.tdxn      camera picture with stage zones and the tracked body
    mappings.tdxn          the mapping page (8 mappings and 8 triggers per phase)
    mappings/mapping_logic.py  catalogues and row building (pure Python, unit-tested)
    lang.tdxn, lang/strings.tsv  English / Spanish texts
    tests.tdxn, tests/     in-TouchDesigner tests
Firmware/                  wearable motion sensor firmware (PlatformIO, see Firmware/README.md)
media/test/                test audio, MIDI and image
tests/                     plain-Python unit tests
tools/                     helper scripts
docs/archive/              old plans and status from the visual project
```

The components are saved as text (`.tdxn` and `.py`) by [Embody](https://github.com/dylanroscover/Embody), so changes show up clearly in git. `CLAUDE.md`, `AGENTS.md` and `.claude/` hold instructions for AI coding assistants working on the project.
