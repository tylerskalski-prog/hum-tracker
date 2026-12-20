# User manual

Hum tracker finds where a steady hum comes from, measures low rumble, and lets you hear a single tone on its own. It runs in your phone's browser.

## Getting started

1. Open **https://tylerskalski-prog.github.io/hum-tracker/** in Safari (iPhone) or Chrome (Android). It has to be the https address: phones only allow the microphone and GPS on secure pages.
2. Tap **Start**. Allow the **microphone** and **location**. On iPhone, also allow **motion and orientation**, which the compass uses.
3. Optional: in Safari tap **Share → Add to Home Screen**, or in Chrome **⋮ → Add to Home screen**, to open it like an app.
4. Keep the page open with the screen on while you measure. The app asks the phone to keep the screen on, but if you lock it or switch apps, the microphone stops. See [Paused messages](#troubleshooting).

Nothing you record leaves the phone unless you export or save it.

## Tour of the screen

### Header

| Chip | Meaning |
|---|---|
| **Mic** | Sample rate when running, for example 48.0 kHz |
| **GPS ±m** | Current accuracy. Green means good enough to use (within the "Ignore GPS worse than" setting, 10 m by default); amber means worse |
| **Speed** | Your walking speed, m/s |
| **Heading** | Your walking direction, degrees from north (shown when moving) |
| **Compass** | Where the phone points, if the phone has a compass |
| **Screen on** | The screen is being kept awake |

**Start** turns into **Stop** while running.

### Map

A top-down map in metres around where you started, with north up.

- **You:** a white dot, a ring for the GPS accuracy, and an arrow for your walking direction.
- **Track:** a faint line along your path.
- **Readings:** dots colored by pitch shift. **Red** means you were moving toward the tone, **blue** away from it, **gray** past it.
- **Rays:** each reading draws two faint lines, the two directions the tone could be in.
- **Magenta cloud:** where all readings agree. The **magenta pin** is the best estimate, solid once it's trustworthy.
- **Rumble mode:** amber dots show how loud the rumble was at each spot, brighter meaning louder, with the loudest marked.
- **Buttons:** **+**, **−** and **⤢** (fit to your walk).
- **Bottom banner:** the current result in words, such as "240 Hz source ≈ 24 m SW, ±6 m · 40 readings".

### Rumble meter, 30–130 Hz

- **Big number:** the rumble level right now, in dB relative to the phone's full scale. A higher number (closer to 0) is louder; these aren't calibrated sound-level-meter decibels.
- **Line under it:** the 10 s average and range.
- **Bars:** the levels from 25 to 200 Hz in third-octave bands, which shows where the rumble sits.
- **Mark A (before), Mark B (after):** each takes a 10 s average. The app then shows **B − A** and what it means. See [workflow B](#b-is-it-the-heating-or-an-appliance-ab-test).

### Tracked tones

Each tone you track gets a card:

| Field | Meaning |
|---|---|
| Big number | The tone's live frequency, to 0.001 Hz |
| ref | The tone's reference pitch (standing still), or "not calibrated" |
| **pitch shift** | How far the pitch is from the reference, in %. Red is higher (approaching), blue is lower (moving away) |
| **closing m/s** | Your speed toward the source, worked out from the shift. Negative means moving away |
| **level dBFS** | How loud the tone is, relative to the phone's full scale |
| **above noise** | How far the tone stands above the background, in dB. Under 10 dB, readings aren't used for the map |
| Status line | What to do next, or the result |

Buttons: **Show on map** (which tone the map follows), **Re-calibrate**, **Remove**. You can track up to 5 tones.

Under the cards:
- **Quick add** buttons add tones measured before, with their pitch already set as the reference.
- **Track this frequency** adds any frequency from 20 to 2000 Hz.

### Live spectrum

The sound from 40 to 620 Hz. **Amber dots** mark steady peaks, with their frequency, and **magenta lines** mark the tones you're tracking. **Tap a peak to track it.**

### Listen: pull out a sound and amplify it

- **Use the last 30 s from the mic**, or **Open a recording…** (a voice memo or a phone video).
- **What to hear:** the rumble (30–130 Hz), everything (just louder), a tracked tone, a tone found in the clip, or a frequency you type.
- **Start at, s:** where in the clip to begin. 30 s is used.
- **True pitch (headphones)** or **Raised for the phone speaker.** Raised moves a tone to 440 Hz, or shifts the rumble up by 330 Hz, so a small speaker can play it. The timing and any wobble stay the same.
- **Play** (and **Stop playback**), **Loop**, **Save WAV**. The line under the buttons says what's playing and how much it was amplified.

### Session

- **Calibrate (stand still 5 s):** sets the reference pitch of all tracked tones.
- **Clear map:** starts the map over.
- **Map: tones / Map: rumble:** switches what the map shows.
- **Export CSV:** saves everything measured, every 0.5 s.
- **Copy JSON:** copies the session to the clipboard.
- **Summary line:** minutes recorded, Doppler readings, and pauses.

### Settings

| Setting | Default | What it does |
|---|---|---|
| Air temperature, °C | 5 | Sets the speed of sound (334 m/s at 5 °C). 10 °C off changes results by under 2 % |
| Minimum walking speed to use, m/s | 0.35 | Readings taken slower than this aren't used for the map |
| Ignore GPS worse than, m | 10 | Readings with worse GPS accuracy aren't used |
| Reading error, m/s (σ) | 0.15 | How much one reading is trusted. A larger value gives a wider, more cautious map |
| Map search radius, m | 80 | How far from your start point the map searches |
| If GPS gives no speed, assume, m/s | 0 (off) | Fallback walking speed, used with the compass |
| Use the compass for walking direction | Off | Hold the phone pointing where you walk. Useful when GPS heading is poor |

Settings are saved on the phone.

## Workflows

### A. Find where a steady tone comes from

1. Go somewhere you can hear the tone clearly, ideally outdoors, where GPS works.
2. Tap **Start**. Wait a few seconds for amber dots to appear in the spectrum.
3. Tap the tone's peak in the spectrum, or use a Quick add button.
4. **Stand still for 5 s.** The app calibrates automatically, or you can tap **Calibrate**. The card then shows "ref …".
5. **Walk steadily in a straight line** for 20–30 s, at a normal pace (above 0.35 m/s) with the phone held steady. Don't talk.
6. **Turn and walk a different direction**, at least 40° off the first. One straight line can't tell left from right.
7. Watch the banner. Once it reads "Source ≈ … m …, ±… m", walk toward it. A third direction tightens the estimate.
8. Near the source, stop and listen. The tone should be clearly louder.

### B. Is it the heating or an appliance? (A/B test)

1. Stand where you hear the rumble. Tap **Start** and hold the phone still, on a table if possible.
2. Tap **Mark A (before)** and wait 10 s.
3. Change **one** thing: turn the thermostat down until the heat stops, or switch the appliance off.
4. Wait about 2 minutes for pumps and fans to stop. Keep the page open.
5. Put the phone back in **exactly the same place**, tap **Mark B (after)** and wait 10 s.
6. Read the verdict:

| B − A | Meaning |
|---|---|
| −6 dB or more | What you changed is the source, or a big part of it |
| −3 to −6 dB | Possibly part of it. Repeat to confirm |
| Between −3 and +3 dB | No real change: that isn't the source |
| +3 dB or more | It got louder after the change |

Then switch the thing back on and repeat in reverse to confirm.

### C. Map where the rumble is loudest

1. Remove all tracked tones, or tap **Map: tones** to switch to **Map: rumble**.
2. Tap **Start** and walk slowly through the rooms or around the outside, pausing a few seconds in each spot.
3. Amber dots show the level, and the brightest spot is marked "loudest". The banner gives the distance and direction to it.

Indoors, GPS is rough (several metres), so compare rooms rather than exact spots. Hold the phone the same way throughout.

### D. Pull out and listen to a tone or the rumble

1. To use the live mic, run the app for at least a few seconds, then tap **Use the last 30 s from the mic**. Or tap **Open a recording…** and choose a voice memo or video.
2. The app lists any steady tones it finds in the clip.
3. Pick what to hear. For headphones choose **True pitch**; for the phone speaker choose **Raised**.
4. Tap **Play**. On iPhone, tap **Stop** at the top first, or Safari may play very quietly through the earpiece.
5. **Save WAV** keeps the result.

### E. Export and share data

- **Export CSV** saves a spreadsheet with a row every 0.5 s: position, speed, heading, the rumble levels and every tracked tone. The [architecture document](architecture.md#csv-export-csv) lists the columns.
- **Copy JSON** puts the whole session on the clipboard (positions, readings, rumble points, the last 33 min of rows) to paste into a message or file.

Exports include GPS positions. Share them only with people you'd tell where you were.

## Reading the results

- **"Source ≈ 24 m SW":** the distance and compass direction from where you are now to the best estimate.
- **"±6 m":** about a 68 % range. The source is probably within that distance of the pin, if the readings are good. The range widens automatically when the readings disagree with each other.
- **"from 40 readings":** how many readings went into it. At least 16 are needed.
- **"all in one direction":** every reading came from walking roughly one way, so the app can't tell which side of your path the source is on (the mirror ambiguity). Walk a different way.
- **"at the edge of the search area":** the best spot is at the search radius, so the source may be farther away. Walk toward it, or raise the radius.
- **Pitch shift colors:** red while you approach the source, blue as you move away, gray as you pass it. Walking straight past a source gives red, then gray, then blue, and the gray moment is when it's directly beside you.

## Tips

- Calibrate again whenever you've been walking a while, or if the source might have changed speed.
- Quieter is better. Night usually gives the cleanest readings; traffic and wind raise the background.
- Steady walking beats fast walking. 1 m/s already gives a clear 0.3 % shift.
- Outdoors, keep away from walls you'd stand right next to; reflections confuse direction.
- The main microphone is usually on the bottom edge. Don't cover it with your hand or a case.

## Troubleshooting

| Problem | What to do |
|---|---|
| "Open this page over https" | Use the https address above, not a saved file |
| Mic or location blocked | Allow them in the browser's settings for this site (in Safari on iPhone: the **aA** menu → **Website Settings**), then reload |
| GPS shows ±20 m or worse | Step outside or away from buildings. Indoors, Doppler readings are mostly rejected; use the rumble tools instead |
| No amber dots in the spectrum | The tone may be too quiet or masked by background noise. Move closer or try a quieter time |
| "Couldn't calibrate" | The tone was too faint or unsteady for 5 s. Stand still somewhere you can hear it clearly and try again |
| "Track a tone first" | Calibrate only works once a tone is tracked |
| "Resumed after a pause" | The screen locked or you switched apps, so the microphone stopped. Each pause loses about 3 s. Keep the page open |
| Pitch shift jumps around | Hold the phone steadier, don't talk, and check "above noise" is over 10 dB |
| Playback is very quiet on iPhone | Tap **Stop** at the top first, so Safari uses the speaker, then play |
| A recording won't open | Some formats can't be read by the browser. Voice memos (.m4a) and phone videos usually work |

## Glossary

| Term | Meaning |
|---|---|
| Doppler shift | The change in pitch caused by moving toward or away from a sound |
| Reference (ref) | The tone's pitch measured while standing still |
| Closing speed | How fast you're moving toward the source; negative means away |
| dBFS | Decibels relative to the phone's digital full scale. 0 is the loudest possible, so −80 is quiet |
| Third-octave band | A frequency slice one third of an octave wide, used to show the shape of a sound |
| SNR, "above noise" | How far a tone stands above the background around it, in dB |
| Mirror ambiguity | One straight walk can't tell whether the source is to its left or right |
| Rumble | Broadband low-frequency sound with no single pitch, such as machinery, traffic or water flow |
| Steady peak | A tone that stays at the same frequency for at least 1.5 s |

## 3D view and scene files (v3)

### The 3D view

Tap **3D** in the map's corner (it then reads **2D**, to switch back). Drag to orbit, pinch to zoom, and drag with two fingers to pan. The 3D view shows everything the 2D map does, standing up:

- **Tone mode:** a stalk for each reading, coloured by pitch shift, with taller stalks for a louder tone; the direction rays; and the magenta agreement surface, peaking at the best fit.
- **Rumble mode:** bars as tall as the rumble was loud at each spot, plus the loudest spot.

It needs an internet connection the first time, to load the 3D engine. Your data isn't sent anywhere.

### Scene files: your street under the map

A scene file puts a map picture, the roads and the houses under your walk, in both 2D and 3D. It's a `.json` file, made once for a particular place.

1. Save the scene file to your phone, for example in the Files app.
2. In **Scene**, tap **Import scene file…** and pick it. The map picture and house outlines appear under the map.
3. Check the fit. Press **Start**, stand outdoors somewhere you can recognise on the picture, and see whether your white dot is in the right place.
4. If it's off, **align it**:
   - Stand still at a spot you can find on the map, for example your front door or a driveway end. Tap **Align: I'm here**, then tap that spot on the map.
   - Walk 25 m or more to a second recognisable spot, for example a road corner. Tap **Align: I'm here** again and tap that spot. Two spots fix both the position and the rotation.
   - The alignment is saved with the scene. **Reset alignment** goes back to the file's own placement.
5. **Remove scene** deletes the scene and its alignment from the phone.

**Privacy:** a scene file shows where you live. It stays on your phone: the app never uploads it. Don't post it publicly or add it to a public repository.

