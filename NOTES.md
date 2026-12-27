# Room to Bloom, working notes

**Save id: `room-to-bloom`. It never changes.** It is in `js/title.js` (`SAVE_ID`). Progress lives under it on the device, and later on the player's account.

## Where it lives
- Repo: Blockstar21/room-to-bloom, public, with GitHub Pages from main. Every update is pushed to main.

## What is in this version (2.1)
- First client: Marian Whitlock and the beach cottage. Brief, design, reveal by day and evening, five petal result, before and after slider, keep adjusting or finish.
- The house: 12 rooms, no client, no budget. Go by the doors or the floor plan. Finishes lists every surface and fixture of the room, and a tap on anything in the room picks it. Furnish has 203 things in groups, with search. "Set this room out for me" arranges an empty room from `js/sets.js`.
- Saves: the house is `save.d.house = { at, rooms: { id: state } }`. The old one room version kept its garden studio in `save.d.own`. That is still read (`fromOld` in `js/hdesign.js`) when the studio has nothing newer, and it is never written again, so nothing made in 1.0 or 1.1 is lost. Keep it that way.
- The layout: Layout in the house opens the floor plan. Walls move, come out or go in, rooms are divided, made one or removed again, doors, windows and built-in places move along or to another wall, with undo and Original layout. `save.d.house.plan` holds it and is only there once something was changed, so a house saved by 2.0 opens exactly as it was. What has no room after a change waits in `save.d.house.aside`, shown as Put aside in Furnish. `save.d.house.redo` marks rooms whose things still have to find their places; that happens the next time the room opens. At most three rooms stand open together, and no room can lose its last way in.

## Switches
- `js/title.js`: `LIVE = true` shows Share, which gives out the public address.
- `game-accounts/firebase-config.js`: still PASTE_HERE, so saves stay on the device. Fill it in to switch on sign-in.

## Where things are
- `js/main.js` pages, camera, fingers, keys, controller. `js/ui.js` every button and card, drawn on one canvas (the same canvas is the floating panel in the headset). `js/design.js` placing, turning, samples, undo, bill. `js/judge.js` what Marian notices. `js/jobs.js` her words and wishes. `js/catalog.js` everything in the trays. `js/vr.js` headset.
- `js/gi.js` bounced daylight and lamplight, worked out live on the graphics chip from simple solid stand-ins. `js/mats.js` the one surface shader. `js/world.js` puts room, things and light together. `js/outside.js` sea and garden.
- The house: `js/house.js` rooms, fixtures and the list of things; `js/finish.js` every finish; `js/slots.js` which part takes which finish; `js/base.js` the house as it was first drawn (written by `tools/house.py`); `js/plan.js` the rules of the floor plan, with no drawing in it; `js/hplan.js` the plan she draws on and what a change does to the rooms; `js/shell.js` mouldings and casings; `js/hroom.js` builds one room, or up to three that stand open, from the plan; `js/hdesign.js` placing and changing; `js/hgame.js` moving about and saving; `js/hui.js` its menus; `js/sets.js` the arrangements. Shapes load by pack from `assets/house/`, one room at a time.
- `tools/` makes the assets: `bake_house.py` (house rooms and things, from `house.py` and `things.py`), `bake_more_textures.py`, `thumbs_house.mjs items|fins`, `bake_textures.py`, `bake_models.py` (needs `slim.mjs`), `person.py`, `thumbs.mjs`, `logo.py` (icons, title and share pictures from the logo).

## Putting out an update
`index.html` lists every module in an import map with `?v=210`, so a phone never mixes old and new files. On every release raise that number everywhere in `index.html` and in `js/geo.js` (the shapes), and in `js/person.js` when Marian changes. Add new modules to the map.

## Adding a client later
Add a job to `js/jobs.js`, a start state to `START` in `js/design.js`, and a room in `tools/rooms.py` if it needs a new one. `judge()` takes the job; Marian's taste (soft sea colors, open view) is written in `js/judge.js` and would need to move into the job.

## Tests (Node, no browser)
`npm i gl@9.0.0-rc.10 @napi-rs/canvas`, then under Xvfb: `tools/test/play.mjs OUT W H [job|reveal|own|all]`, `controls.mjs`, `headset.mjs OUT`, `still.mjs`. `house_play.mjs OUT W H [tour|things|old]` walks the house, `layout.mjs OUT W H [layout|home|rooms]` changes it by thumb (`STORE=save.json` for a decorated one), `plan.mjs N SEED` tries the plan's rules with random changes, `wild.mjs OUT W H SEED N` does the same to a decorated house and counts every thing in it, and `house.mjs OUT.jpg ROOM 0|1 W H "" set` takes a picture of one room. They play the real game code with stand-in fingers, controller and headset. The first version opened on a real phone. Nothing has been measured in a real headset yet.

## Known weak spots
- Marian's lashes look a little drawn up close, her face is a little stern at rest, and she stands still apart from her head, face and breathing.
- Layout: the porch and garden keep their shape, and so do the walls against them. Ceilings are one height, walls are straight, there is one floor and no stairs. Cabinets keep their widths. The mattress and quilt shapes are fixed. No string lights outside yet.
- The rooms are heavier than most browser games. Phones and headsets start on a lighter setting, and the picture softens by itself if it runs slowly.
