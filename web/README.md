# web/ — browser and WebXR demo

A male fly driven in real time by a subnetwork of the MaleCNS connectome model. Pure ES modules, three.js 0.170 from a
CDN (import map in `index.html`), no build step. Live: https://flyvr-courtship.vercel.app

## Run

```bash
python -m http.server 8234 --directory web
```

Open http://localhost:8234 (add `?net=full` for the 40,000-neuron subnetwork; default is 7,360 neurons).
WebXR needs HTTPS or `localhost`: on a headset open the deployed site, or forward the port with
`adb reverse tcp:8234 tcp:8234`.

## What you can do

- **Role "I am the female"**: WASD or your head position in VR moves the female; the male sees, turns, follows and
  extends its wing. Space or the controller grip = rejection (a dopamine pulse into PAM01); the male learns online.
- **Role "Experimenter"**: drag the flies with the mouse, or grab them with the controller ray or a hand pinch in VR;
  the brain keeps running while the male is held. A fast hand movement towards the male is a looming stimulus.
- **One or two females**, each with or without the pheromone cVA, with a running count of the time the male courts each.
- **Optogenetics panel**: switch neuron groups off / normal / on, including the 32 cVA→P1 neurons (mostly aSP-f/DC1)
  from Section 3.7 of the preprint.
- Naive or trained male (weights from the full-model training), recording to CSV, a view through the male's eyes.

The interface is in Russian: «с меткой cVA» = female carrying cVA (mated), «без метки» = without (virgin).

## Model in the browser

`brain.js` integrates the same equations as the full model, dr/dt = (clip(W·r + I + b, 0, 1) − r)/τ, and the same
compartment learning rule on KC→MBON synapses. `brain_worker.js` / `brain_proxy.js` run it in a Web Worker.
Behavior is read only from neurons: turning from DNa01/02 plus the mushroom-body valence asymmetry, wing extension from
pIP10, song from dPR1 and TN1a, take-off when the giant fiber (DNp01) responds; each readout is normalized to the
response of the same subnetwork in a standard scene. The only behavioral constant is a baseline walking speed, and the
flight trajectory itself is an animation.

`data/subnet.json` — 7,360 neurons, gain 2. `data/full.json` + `full.bin` — 40,000 neurons, gain 6. Both are exported
from the full model by `science/export_subnet.py` and checked against it (field `check` in the JSON).

## Files

`main.js` scene and main loop · `brain.js` model · `fly.js` fly model · `arena.js` arena · `brainview.js` neuron cloud ·
`grab.js` moving flies by hand · `tour.js` guided tour · `audio.js` song (WebAudio) · `controls.js` panel definition ·
`vrpanel.js` VR panel and input · `eyes.js` view through the male's eyes · `desktop.js` desktop controls · `logger.js` CSV.
