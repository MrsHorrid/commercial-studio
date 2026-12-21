# Direct a physical shot in Blender

Build the cause of the move first. The audience might be chasing a light, waiting for a catch or discovering a hidden space. Block that event, its scale and the adjoining cuts with a rough camera before adding surfaces.

Use 3D when depth, contact, repeatable action or a transition between objects must be exact. Start with a question the shot can answer. An archival statement still needs an authentic source. A rendered label or machine is an illustration. This workshop contains original object scenes. It uses no external models, fonts or people.

## 1. Choose a verb and an observable endpoint

Write a one-sentence test. “A viewer sees the key hit its stop, the tape speed change and the meter respond.” “The lower half leaves the card while the upper line remains readable.” A vague instruction to make the scene cinematic gives the model no way to choose a lens or reject a take.

Draw the first, contact and release silhouettes in the destination shape. Write the screen coordinates of the anchor at the cut, visible width, direction, critical letter or gesture, and the frame at which the eye can read it. Draw the protected regions for captions and controls first. Reserve handles before and after the edit. If the event must feel exact, put it on a known frame and align sound to that frame later.

## 2. Gather physical references

Use the user's approved views, a manufacturer's public manual, museum record, licensed photos or your own photographs. Look for front, side, scale cue, moving detail and surface under a grazing light. Record the role of each source, rights to use it and what remains uncertain. A reference can answer how a hinge turns without being available as a texture. Do not copy a protected model, brand mark or distinctive asset from a reference without appropriate source material.

Write a small parts list before modeling. For an open-reel machine, separate the base plate, screws, hubs, wound tape, rim, head block, meter window, needle and transport keys. Group by what moves together. For a carton, separate panels by hinge so each pivot can move independently. Decide the real or relative dimensions and where solid objects are allowed to touch.

## 3. Build a cheap version first

1. Work in a new file. Set axes and units. For the supplied deck the front lies in XY, +Z points toward the camera, and one scene unit represents a centimeter for geometry. Keep pivots at the physical joint. Parent the label, spoke and tape to the hub, the button markings to the switch, and leave the housing fixed.
2. Block the silhouette with primitive volumes. Use cylinders for hubs, annular strips for thin rings and shallow boxes for keys. Leave clearance. Scrub the full throw from a side view as well as from the lens. A switch that can pass through its metal base needs a depth or stop change.
3. Set camera and key light before screws or grain. Render flat clay at roughly one third output size. Decide if the object and action are clear without a label. If a button is hard to see, change camera height or rim lighting before increasing detail.
4. Add only the edges that catch the intended light. In the supplied scene `box` and `ann` create solid surfaces, `screw` adds a recessed assembly and `mat` assigns a material. For a new object, copy the file to the job and replace the section after `if not tear` with a new part hierarchy. Keep the camera, lighting helpers and output guard consistent with your scene. Do not edit the installation for a client.
5. For genuinely coupled motion specify the driver. A spool with no slip obeys `angular speed = tape speed / winding radius`. For an accelerating pulley key the driver angle and derive the other rotation using its radius and winding direction. The example uses art-directed angular keys for brief inserts. It does not simulate tension, tape transfer or sound pressure.

## 4. Light the material you modeled

- **Metal.** Make the rim catch a long narrow source. Start with a moderate roughness and test a soft box larger than the product plus a narrow edge strip. A uniformly gray metal often has nothing useful to reflect. Move the light in the reflection before making it brighter.
- **Paint and controls.** Use wider highlights on matte enamel than polished nickel. Bevel the outer edge before raising specular intensity. Try a cold strip on the shadow side and let the indicator be warmer. Inspect the red channel for clipped plastic or paper whites.
- **Paper.** Use a high, broad source biased to one side, a low-energy opposite fill and enough separation from the desk to cast a contact shadow. Add fine surface variation at real scale. At phone size fibers should disappear into the texture. If they obscure type, lower bump or back off.
- **Finish.** Lock the viewing transform and exposure before comparing versions. The examples use Cycles and AgX. Check the same frame in Blender, the rendered PNG, the plate and the editor. A different transfer or double color conversion can masquerade as a material problem.

## 5. Calculate a camera move

For a centered level pinhole camera and a flat subject perpendicular to its optical axis, start from `distance = visible span × focal length / active sensor span`. Keep the focal length and sensor dimensions in the same units. For a tall square-pixel frame with Blender AUTO fit and the example's 36 mm reference span, a 67 mm lens seeing 21.5 scene units on the tall axis starts about 40.01 units away. The horizontal span is 21.5 × 9 / 16. Confirm the actual camera fit and view in your scene. Off-axis subjects, shifted sensors and perspective on a tilted plane need a projection check.

Aim at the critical point. Key the camera relative to it. In `stage.py` search for `def pose`. Its samples give frame, target XYZ, vertical span, camera rotations in degrees, roll and a focus control. The focus-distance key follows the target. The example scales the aperture value to its miniature scene units. Do not transfer these aperture numbers to a real lens.

- During a reveal pull back to show new context. Land before the reader needs to read. A steady moving conveyor can take linear keys while a camera eases.
- Use a hard camera cut between separate shots in one scene. The deck uses constant outgoing keys at 42, 64, 95 and 112. Without them the camera can streak through the housing under motion blur.
- When joining a real plate, measure the projected anchor, width and motion at the cut. Try the [camera matching exercise](../camera/guide.md) for a level camera. A rolling camera looking at a tilted product needs frame-by-frame projection checks.
- Keep the action plane sharp and let the background fall away. Turn depth of field off temporarily if you cannot tell whether an error is focus or geometry. Put blur back before approving the shot.

## 6. Make the physical moment readable

The transport shot moves from reel to rewind, fast reverse, play and meter. The switch dips, bottoms, rebounds slightly and holds. Only the switch and attached icon travel. Check which frame reaches the bottom. A click belongs at that contact. For a springy mechanism test the lowest frame, rebound peak, hold and release separately. A preview showing only the start and end cannot reveal clipping.

For the paper, create two meshes sharing the same irregular seam. Use one original UV map for both halves. Model the inner fiber row as thin light edges. Keep the join closed until the tension front reaches it. In `def sheet` the variable `u` runs right to left. The delay `35 + 17 × u` staggers release over 17 frames. A moving front bends the lower stock and carries it forward before it falls, while the upper stock settles. Shape keys interpolate the modeled deformation. The animator controls the deformation directly. For a new tear, move the art away from the seam first. Then adjust wave speed, curvature, gravity-like release and lighting.

Artwork is a 25:32 PNG or JPEG. Example size 2000 × 2560. Center seam y=1280. As a trial, leave a clear strip around y=1180..1380 and keep important text about 8 percent inside the edges. If using a real record, clearly identify the visualization and preserve context. A quotation split for emphasis must retain its actual words and qualification.

## 7. Run the examples

Use a fresh shell and the installed Blender executable. The scripts require a new background process in factory settings. They use Blender's Python and NumPy, Blender 4.4+ layered actions and Cycles. Tested on Blender 5.2. Use the correct executable path for the workstation. All output directories must be new. `JOB` is an existing or planned folder outside the skill.

```sh
blender -b --factory-startup --disable-autoexec --python-exit-code 8 -P blender/stage.py -- transport JOB/reel-preview --frames keys
blender -b --factory-startup --disable-autoexec --python-exit-code 8 -P blender/stage.py -- tear JOB/paper-preview --art JOB/Print.png --frames 1,20,43,53,63,80
```

The first command works with no assets. Supply your own printed card for the second. The full bundle can make Print.png with the audio exercise. The default preview is 32 percent. Try `--frames 35-68` with the new output folder `JOB/paper-motion` at low cost for the whole split, `--frames none` to save only a scene, `--device cpu` when a GPU backend fails, or `--accent B95420` to change the red lacquer. The camera is framed for portrait. For a different shape, reframe the scene and check both extremes instead of stretching the sequence.

Inspect the key poses, then play an actual low-resolution interval. For a preview beginning on frame 35, give the sequence reader that exact first frame. Check the sheet's printed edges and moving lower corner. In the first exercise pass the lower 01 ran into the left border. Raising the camera from 26.2 to 30.6 and changing the starting X offset from −0.48 to 0.05 protected it. Frame 53 still needs space for the flap. Use your own projected edges to decide.

```sh
ffmpeg -n -framerate 25 -start_number 35 -i JOB/paper-motion/frames/Paper_%04d.png -frames:v 34 -vf "scale=trunc(iw/2)*2:trunc(ih/2)*2,format=yuv420p" -c:v libx264 JOB/tear-test.mp4
blender -b --factory-startup --disable-autoexec --python-exit-code 8 -P blender/stage.py -- transport JOB/transport --percent 100 --frames all
blender -b --factory-startup --disable-autoexec --python-exit-code 8 -P blender/stage.py -- tear JOB/tear --art JOB/Print.png --percent 100 --frames all
```

Expected outputs are transport.blend with Reel_0001.png through Reel_0136.png and tear.blend with Paper_0001.png through Paper_0096.png under their respective frames folders. Images are 1080 × 1920 at 100 percent. The packed print travels with the scene. No licensed font file is required. To reduce cost, test one frame and estimate runtime before a large batch.

## 8. Get the edit points right

| Insert | Blender labels inclusive | Plate frames, end excluded | Check |
| --- | --- | --- | --- |
| Introduction | 1–42 | [0,42) | Arc and title both fit |
| Rewind key | 43–64 | [42,64) | Stop at label 48 |
| Reverse | 65–95 | [64,95) | Clear direction without strobing |
| Play key | 96–112 | [95,112) | Stop at label 103 |
| Meter | 113–136 | [112,136) | Needle clears lettering |
| Paper | 1–96 | [0,96) | Compare intact, split and cleared |

**Read the rendered event.** A control key describes motion input. Light, occlusion, sampling and the camera determine what becomes visible. In the supplied tear, label 35 starts the seam and 52 starts the drop driver. In a 30 percent test, a clear gap appeared near 37, a bridge survived through 54 and both halves separated at 55. The lower half had cleared by 66. The marker at 75 designates a clean hold. The full-size render also showed that final bridge. Step at least two frames either side at final size before placing the attack. If the artwork, crop or speed changes, measure again.

At matched frame rates, normal speed and no interpolation use `edit event = placed start + Blender event label − first included Blender label`. For a trimmed preview of 16–80 placed at edit 52, the rip at 37 lands at 73 and the snap at 55 lands at 91. Placing the whole shot at 52 instead gives 88 and 106. For a retime, locate the actual displayed frame in the final timeline. Keep source labels, plate indices and edit positions in different columns.

For a shot beginning on edit frame 85 using source frame 42, the rewind stop at Blender 48 is `85 + (48 − 1) − 42 = 90`. Scrub 88–92 with the click. Return the actual files, ranges, device and quality used, what you inspected, and one useful correction to carry into the next shot.
