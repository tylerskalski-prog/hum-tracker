# hum-tracker
Live hum locator: finds steady tones with your phone's mic and maps where they come from using the Doppler shift as you walk. Runs in the browser, no data leaves the phone.

**Open it:** https://tylerskalski-prog.github.io/hum-tracker/

## How it works
Walking toward a steady tone raises its pitch by your closing speed ÷ the speed of sound (about 0.3% at 1 m/s). The app:

1. Finds steady peaks in the mic signal (32k-point FFT, peaks 10 dB above the local median).
2. Tracks each chosen tone to about 0.01 Hz: complex demodulation to 25 Hz, 6th-order 3 Hz low-pass, then a 2 s Blackman-Harris zoom FFT with parabolic peak interpolation.
3. Takes speed and heading from GPS (or the compass, if enabled).
4. Turns each reading into a closing speed, and from that an angle off your heading (two mirror-image rays).
5. Scores every 1 m cell within the search radius against all readings (χ²) and shows where they agree.

## Use
1. Open the page over https and press **Start**. Allow microphone, location and (iPhone) motion.
2. Track a tone: tap its peak in the spectrum, or use a quick-add button.
3. Stand still 5 s to calibrate the tone's true pitch.
4. Walk at a steady pace in straight lines, in at least two directions. Hold the phone steady, keep the mic uncovered, and don't talk.
5. The magenta area is where the source most likely is. **Export CSV** saves the whole session.
6. Optional: tap **3D** on the map for a 3D view, and import a private scene file (map picture, roads and houses) to see your walk over your street. Scene files stay on the phone and are never uploaded.

## Limits
- GPS error (±5–10 m) and building reflections limit accuracy.
- The source has to be running while you walk.
- Phones pause the mic when the page is in the background, so keep it open with the screen on.

## Documentation
- [Documentation index](docs/README.md): what each document covers and who it's for
- [Design paper](docs/design.md): the physics, measurement design, error budget and limitations
- [Architecture](docs/architecture.md): modules, data flow, clocks, file formats and the debug contract
- [User manual](docs/user-manual.md): how to measure, read the results and fix problems
- [Developer manual](docs/developer-manual.md): running locally, testing, deployment and the release checklist
- [Validation report](docs/validation.md): what has been tested and the results
- [Test tools](tests/README.md): the synthetic WAV generator and the walk-replay harness
