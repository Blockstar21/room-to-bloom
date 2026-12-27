# Room to Bloom, working notes

**Save id: `room-to-bloom`. It never changes.** It is in `js/title.js` (`SAVE_ID`). Progress lives under it on the device, and later on the player's account.

## Where it lives
- Repo: Blockstar21/room-to-bloom, public, with GitHub Pages from main. Every update is pushed to main.

## What is in this version (1.0)
- First client: Marian Whitlock and the beach cottage. Brief, design, reveal by day and evening, five petal result, before and after slider, keep adjusting or finish.
- Own room: the garden studio, no client, no budget.
- 24 paints, 20 fabrics, 6 woods, 6 floors, 6 fireplace tiles, 10 rugs, 46 furniture and decor pieces shaped by hand code.

## Switches
- `js/title.js`: `LIVE = false` keeps Share hidden until the public address opens for everybody. Turn it on only after the repo is public and Pages is on.
- `game-accounts/firebase-config.js`: still PASTE_HERE, so saves stay on the device. Fill it in to switch on sign-in.

## Where things are
- `js/main.js` pages, camera, fingers, keys, controller. `js/ui.js` every button and card, drawn on one canvas (the same canvas is the floating panel in the headset). `js/design.js` placing, turning, samples, undo, bill. `js/judge.js` what Marian notices. `js/jobs.js` her words and wishes. `js/catalog.js` everything in the trays. `js/vr.js` headset.
- `js/gi.js` bounced daylight and lamplight, worked out live on the graphics chip from simple solid stand-ins. `js/mats.js` the one surface shader. `js/world.js` puts room, things and light together. `js/outside.js` sea and garden.
- `tools/` makes the assets: `bake_textures.py`, `bake_models.py` (needs `slim.mjs`), `person.py`, `thumbs.mjs`, `icons.mjs`.

## Adding a client later
Add a job to `js/jobs.js`, a start state to `START` in `js/design.js`, and a room in `tools/rooms.py` if it needs a new one. `judge()` takes the job; Marian's taste (soft sea colors, open view) is written in `js/judge.js` and would need to move into the job.

## Tests (Node, no browser)
`npm i gl@9.0.0-rc.10 @napi-rs/canvas`, then under Xvfb: `tools/test/play.mjs OUT W H [job|reveal|own|all]`, `controls.mjs`, `headset.mjs OUT`, `still.mjs`. They play the real game code with stand-in fingers, controller and headset. Nothing has been measured on a real phone or a real headset yet.

## Known weak spots
- Marian's hair and lashes look a little drawn up close, and she stands still apart from her head, face and breathing.
- The rooms are heavier than most browser games. Phones and headsets start on a lighter setting, and the picture softens by itself if it runs slowly.
