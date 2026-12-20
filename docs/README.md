# Hum tracker documentation

Hum tracker is a single-page web app that runs in a phone's browser. It listens through the phone's microphone for steady tones, such as the hum of a motor, fan or transformer, and measures each one's pitch to about 0.01 Hz. As you walk, the pitch rises and falls with the Doppler effect, and the app combines those changes with GPS speed and heading to estimate where the source is. It also measures low-frequency rumble (30–130 Hz) for before/after tests and level maps, and it can pull a single tone or band out of a recording and play it back amplified. Everything runs on the phone; nothing is uploaded.

Live app: https://tylerskalski-prog.github.io/hum-tracker/

| Document | What's in it | Who it's for |
|---|---|---|
| [User manual](user-manual.md) | Getting started, a tour of the screen, step-by-step workflows, reading the results, troubleshooting, glossary | Anyone using the app |
| [Design paper](design.md) | The problem, the physics, the measurement and localization methods, the error budget, alternatives considered, limitations | Anyone who wants to know why it works and how far to trust it |
| [Architecture](architecture.md) | Code structure, data flow, clocks and timing, data formats, performance, platform constraints | Developers changing the code |
| [Developer manual](developer-manual.md) | Running locally, conventions, adding features, testing, deployment, release checklist | Maintainers |
| [Validation report](validation.md) | What has been tested, with what data, and the results; what isn't verified yet | Anyone judging accuracy |
| [Tests](../tests/README.md) | The headless-Chrome replay harness and synthetic test generator | Maintainers |

Version described: v2. That's v1 plus the GPS and calibration fixes, pause handling, the rumble meter and rumble map, and the Listen (extract and amplify) panel.
