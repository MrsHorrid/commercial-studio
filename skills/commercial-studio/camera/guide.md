# From a photographed plate to a camera move

Pick the **last object the viewer follows** and the **new information the next shot adds**. Draw the exit frame and the arrival frame before choosing a tool. Use a cut if the extra camera travel merely delays a clear answer.

## Choose the plate

| What carries the shot | First choice | What to protect |
|---|---|---|
| Someone completing a real task, a live interface, a specific product result | Shoot or capture it with permission | Preserve the action, its result and the relevant context |
| A hand, reflection or mechanical contact that must recur exactly | Practical insert, or a rigged Blender asset if the mechanism is known | The same silhouette, contact point and shadow on each side of the cut |
| An imagined environment, atmospheric insert or physical action with room for variation | Kling, when authorized | One readable action, a clean edit point and plausible material motion |
| A repeatable transition, precise product geometry or complex parallax | Blender | Solve scale, camera and timing against the outgoing plate |
| Lettering, logos, screen content and explanatory graphics | Native After Effects layers using approved art and captures | Preserve legibility, timing and editability |

Keep the evidence in the real product footage. For example, a printed card surviving a sort can dramatize longevity. A dated screen capture must carry any concrete claim about run time. Longevity alone cannot establish profitability.

## A Kling brief that can be edited

Write the shot contract **before generation**. Pull the outgoing frame, the intended arrival frame and the adjoining sound from the boards. Determine what this plate must accomplish that a real capture or a cheaper insert cannot. Avoid a paid take until the premise and rough movement survive a disposable test.

| Item | Specify before | Inspect after |
|---|---|---|
| Continuity | Subject key features, exact count, material, light direction, wet or dry state | Full-speed viewing, then check occlusions, reflection direction, contact, identity, weight and shadows at adjacent frames. |
| Camera | Shot size, height, horizon, view or focal-length intent, key positions at both ends | Measure the actual first and last usable subject positions, apparent width and velocity. A generated lens instruction is an intention. |
| Edit | Action phase, negative space, entry, exit, handles, expected foreground sound | Place a non-destructive trim beside its two neighbors. Check action, eye path, speed and audio attack. Log the surviving range and why. |
| Fallback | One simpler version and the failure that triggers it | Reject broken physics or unclear evidence. Recut, use the practical control or simplify before considering another paid request. |

For the rough review's plate observation record the accepted source and the exact tested range. An impressive standalone take can still lose to a plain insert. If a face, product, logo or location must be precise, use cleared reference material and verify identity in the returned footage.

Agree on the subject's reference image, silhouette, action, direction, key light, horizon and end framing. Where supported, supply cleared start or end frames. If only one reference is available, favor the hard-to-reproduce end of the move and stage a simpler entry. Keep future type and logos out of the generated plate.

**Example prompt**

> A single close shot inside a working print shop. A cream index card with a small ultramarine circular registration mark glides right on a matte steel belt. The light grazes the paper from upper left. Its near corner flutters once as it passes a seam. The camera tracks alongside at belt height, then rises until the card is seen square on. The mark grows gently as it travels toward screen center. Leave the last beat clear with all four card corners visible. Soft falloff into the background, neutral paper whites, no writing or logos.

**Production notes for this example**

- The blue mark is the visual handoff. If the turn into a square view bends the card, use a locked overhead take and build the move in Blender. If the circle drifts, track the four corners and add the mark in AE.
- Plan extra action on each end. For a 30 fps edit, eight frames of clean movement on each side give about a quarter second of trim room. Request a supported shot length with sufficient slack. Measure the actual frames after conforming to the edit rate.
- Keep a record of the take ID, model actually selected, prompt, reference rights, source frame rate, crop, usable in/out frames, continuity and reason to keep or reject it. Confirm the intended account, model options, estimate and generation scope before committing credits. A prompt is a plan. This kit never submits jobs.

## Match a real screen trajectory in Blender

In the final output crop, measure the mark's center and width over several outgoing frames. Use the left and right edges on a front-facing plane. Record **pixels from the upper left** with Y increasing downward. A 960 × 540 proxy scaled to 1920 × 1080 doubles coordinates, widths and speeds. Remove any display letterbox first. Convert source speed to pixels per edit frame by multiplying by source fps and dividing by edit fps, allowing for retimes.

Suppose the last three centers are (600, 404), (610, 408), (620, 412) and widths are 192, 204 and 216. The next picture should be centered at (630, 416), width 228. Repeating the last center would stall the move. Let the camera settle on the subject at (960, 540), width 720. Keep a short post-hold for the next graphic.

Run this in a working copy of a **1920 × 1080** Blender scene from the Python Console. Replace the path with the full local path to [anchor_move.py](anchor_move.py).

```python
import bpy, runpy
add_camera = runpy.run_path(r"C:\path\to\anchor_move.py")["add_camera"]
cam = add_camera(bpy.context.scene, (11, 630, 416, 228), (41, 960, 540, 720),
                 center=(0, 0, 1), span=0.60, lens_mm=50, sensor_mm=36,
                 incoming=(10, 4, 12), outgoing=(0, 0, 0), handles=(8, 8))
```

The helper adds one camera and keys its location each frame. The active camera, scene range, output and file stay under your control. The marked section occupies frames 11 through 41 inclusive. The handles extend the trajectory from frame 3 through 49. Preview through the new camera by selecting it and setting it as the scene camera in the working copy. No object is created for the subject. Place the real 0.60-unit reference span horizontally, centered at (0, 0, 1) in the XZ plane. Positive yaw rotates camera and expected plane around world Z. At zero yaw the camera looks along +Y and world Z is up.

The solver uses a fixed lens, a horizontal sensor fit and cubic interpolation in screen space. It physically moves the camera, so nearby surfaces move against distant ones. It works with a stationary, front-facing span and the full frame at 100% resolution, including pixel aspect. Tilt, roll, lens distortion, rotating subjects and independently moving objects require a tracked camera or another solve. Off-axis framing can put the subject far from the lens axis. Check occlusion, shadows, focus and the corners. If speed estimates cause an overshoot, change the duration or tangents and recheck the adjoining frames.

## Finish and inspect

1. Carry the frame rate, first/last included source frames, color transform, alpha interpretation and pixel aspect to After Effects. Keep the plate, UI, text and light interaction separate. Match brightness and grain at the cut in the delivery color space.
2. Overlay a guide on the anchor and a second fixed landmark. Step through three frames on either side without blur. Inspect velocity, width change, heading and any unexpected jump in perspective. Compare with a direct cut at full speed.
3. Reject changing card counts, mirrored shadows, fabric-like paper, drifting corners, invented text and vanishing contact. Fix a minor isolated blemish only when the object and action remain true. If the handoff needs a flash to hide it, test a shorter move or a cut on the seam.
4. Save the kept frame range and rejection reasons. Check the transition muted, then listen for a single paper sound at the seam. Avoid double-triggering contact from both plates.

## Verify the helper

Run from this directory with Blender on PATH, in a new process. The [check](check_camera.py) projects known 3D landmarks back to the frame across three aspect setups. It also exercises easing, input rejection and preservation of the active camera. It runs without rendering or saving a scene. Projection accuracy says nothing about visual quality.

```powershell
blender --background --factory-startup -noaudio --python-exit-code 1 --python check_camera.py
```
