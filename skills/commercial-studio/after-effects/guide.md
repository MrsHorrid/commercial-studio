# After Effects tools

Keep the scripts in this folder together. In After Effects, choose **File → Scripts → Run Script File** and open the desired `.jsx` file. The `.jsxinc` files supply the shared functions. No command starts a render, installs a panel, saves the project or calls a service.

For a complete editable demo, start with [the Sunfold build and two transition recipes](recipes.md).

## Match motion across a cut

Select two visual items in the Project panel, including precomps if appropriate. Run [Match Cut.jsx](Match%20Cut.jsx). Check the listed order and choose which clip plays first. Measure the center and width of one shared landmark in **each source's native pixels**. Use unscaled width for a horizontal span like a button. Give each source its own media offset in seconds. Set crop, rate, frames on either side of the cut, arrival point and speed on the output canvas. Positive Y goes down. The seam pose is halfway between the last outgoing and first incoming frames.

At 8 px per frame, a seam at x = 600 puts the last outgoing center at 596 and the first incoming center at 604. The movement eases from rest, holds the specified velocity across the cut and arrives at rest. Any width velocity is also in pixels per frame. The transform solves the required source scale exactly. A full-frame plate fails preflight rather than silently sliding its target to cover a border. The inset option deliberately permits exposed edges. Inspect the actual join at full speed with editorial audio. Source sound is disabled on these layers.

The dialog expects a fixed landmark per source. Use tracked input for moving features. Compare a direct cut, a stationary match and a moving one. The shared edge can survive a cut even when the incoming plate changes texture. Check lighting, physical contact, exposure, grain, reading time and motion blur manually. A hidden border, matte or rolling shutter can defeat a clean mathematical match.

## Script motion as a sequence

Include [Studio.jsxinc](Studio.jsxinc) followed by [Motion.jsxinc](Motion.jsxinc) inside an isolated function in a working project. Use one undo group around each meaningful change. Supply existing approved footage or precomps in place of `a` and `b`. The example assumes 2400 × 2160 and 1260 × 1440 sources with sufficient handles.

```javascript
var M=StudioMotion;
var c=M.bridge({source:a,key:[1200,1080,400],offset:.2},
               {source:b,key:[610,740,205],offset:.12},
    {w:1920,h:1080,n:48,fps:30,cut:16,start:1,end:44,
     from:[880,540,620],seam:[960,540,690],speed:[6,-4,3],to:[1008,540,700]});
var slot=M.swap(c,[[0,"May"],[14,"August"],[30,"September"]],
    {baseline:[250,830],width:530,size:112,color:[1,1,1],tracking:-15});
```

- `bridge` builds a fresh native composition with a zero-based cut. Supply a fixed key or a list of measured triples, one per included output frame on that side after retiming. Inputs can have different frame rates. Check the sampled landmarks against the actual source frames. `start` and `end` set optional holds. `guard` defaults to two pixels or accepts false for an inset. `blur:true` enables comp blur. Inspect subframes with the intended shutter, as the clearance check samples whole frames only.
- `swap` creates one live text layer with changing source text, one measured scale for the longest word and a fixed baseline. Use `right:true` to lock the other edge. Set `font` to an installed PostScript name. Check actual font substitution. Read the returned `size`, `top` and `bottom` and reject a slot that forces the type too small. New layers only. Never bake brand text into generated plates.
- `card(c, [x,y], [width,height], radius, [r,g,b], texture)` adds an editable rounded shape with optional stock footage. A supplied texture is clipped by a parented alpha matte using setTrackMatte, requiring AE 23 or newer. Move the returned shape. Keep texture off labels and UI. Use RGB from 0 to 1.

## Multiplane camera and layouts

Use a consistent camera to relate a single ad, a group and the hero. For example, distribute equal-aspect precomps with `M.grid(1920,1080,7,3,80,20,16/9)`. It returns centered [x,y,width,height] cells and centers the last row. Solve a move from the projected position of a selected cell. Put card centers on the same Z for a flat mosaic, or offset other planes deliberately for parallax.

```javascript
var cameraComp=M.stage([
  {source:a,at:[900,450,0],width:2400},
  {source:b,at:[1230,690,400],width:540}
],{w:1920,h:1080,n:25,fps:25,world:[900,450,0],span:400,zoom:1500,
   from:[900,440,400],to:[1100,620,620]});
```

The camera faces positive Z, with a fixed zoom in pixels. The world point is the center of a horizontal world span. The from and to triples give its projected x, y and width. Optional `inSpeed` and `outSpeed` are screen-space derivatives per frame. Use the final measured movement as the next shot's starting derivative. Cubic interpolation can overshoot. Inspect intersections, field of view and negative space. `stage` does not ensure every plane covers the frame. Use [the Blender solver](../camera/guide.md) for 3D subjects with real geometry.

Run `node after-effects/check_motion.cjs` from the skill folder to exercise numerical behavior. A separate unsaved AE 26.2.1 test checked projected centers and widths across a 48-frame cut, text bounds through three swaps, a texture matte and 25 camera projections via toComp. Those checks cover the constructors. The Match Cut dialog and final rendered appearance need their own review.

## Check a cut

Open the master comp and run [Audit Composition.jsx](Audit%20Composition.jsx). It displays a copyable report and leaves the project untouched.

- **For an existing cut**, deselect all layers in the master. The audit looks for full-frame candidates among moving footage with an aspect ratio within 0.2% of the comp. Review intentional insets separately.
- **For a particular plate**, select the full-frame layer in its composition. A selection suppresses automatic candidates throughout the tree. To include background stills, cross-format shots or precomps in future audits, put `[cover]` in each intended layer's comment or name. Tags work with either selection mode.
- **For a reported gap**, open the named comp at the reported local frame, counting from zero. Solo the plate and inspect the edge. Reposition the anchor or change the zoom at the offending key, then check both neighbors. The centred scale in the report assumes no rotation. A tilted or off-centre shot may need more.

The script checks each reachable comp once, including nested or unused portions of a scene. It measures plate corners at whole frames from the layer in-point up to but excluding its out-point. It checks text bounds at the middle frame of each visible span, flags missing source references and checks expression errors on the transforms and source text it inspects. It reports skips, including any plate that would exceed a total of 90,000 frame checks.

**Limits.** These are geometric checks. A rectangle may still contain baked-in borders, alpha holes, an obscured subject or unreadable type. Manually check real-time playback, title entrance and exit, masks, mattes, effects, subframes and motion blur. Open complicated precomps directly. The audit skips parented, 3D, collapsed precomp and split-position geometry. It reads local transforms independently of a parent's timing, time remapping and final framing.

## Build a controlled push

Select one square-pixel video or still in the **Project** panel and run [Focus Move.jsx](Focus%20Move.jsx). The command adds a separate, editable composition in one undo group. The original footage remains linked. It starts at source frame zero. Audio starts muted. Stills use 30 fps and video uses source fps.

1. Choose the destination aspect ratio. Enter the total frames and a zero-based landing frame. Frames after the landing hold the crop while the footage continues.
2. Locate a subject landmark in the source. Enter its horizontal and vertical percentages from the upper left. Enter where you want it to land in the destination. For a match cut, use the last visible landmark in the preceding shot as the target.
3. Set the final zoom relative to the minimum cover scale. If an aim would uncover a frame edge, the script clamps the crop and records the achieved position on the landing marker. Verify a moving subject manually. The script anchors one point and does no tracking.
4. Optional headline text appears at the landing as live point type. Set contrast, font, text length and line breaks for the actual artwork. Recheck framing after editing copy.

**Example.** For a 1280 × 720 plate in a 1920 × 1080 composition, 100% scale leaves 320 pixels on each horizontal side. Centred coverage starts at 150%. A zoom of 1.08 ends at 162%. The actual move adds a two-pixel safety margin where the plate meets an edge. With a 720p source at this aspect the first scale is about 150.56%. Try a 54-frame shot with a landing at frame 30 and inspect the remaining 24 frames to judge the hold.

## Jump from the review desk to the timeline

To prepare a marker sheet, follow [the review handoff](../references/workflow.md#send-notes-to-after-effects). Open the master composition in AE, run [Review Markers.jsx](Review%20Markers.jsx) and choose the TSV. Check the title, revision and any media labels against the source. Timing checks alone cannot distinguish two different edits of the same length and frame rate.

Confirm to create a new review comp with the master as its only layer. Markers on the new timeline use zero-based frame positions from the start of the movie. Select a marker to read the question. Original layers and source markers stay intact. To remove the review comp immediately, undo **Add review comp**.

An isolated AE 26.2.1 test imported 13 markers onto a 30 fps comp, confirmed the tenth marker at 41 seconds, preserved a marker on the source at that same time and rejected the wrong timebase. The native test exercised file reading and composition creation. The file picker and confirmation dialog still need a manual check.

## For custom scripts

Include `Studio.jsxinc` inside a local function. `Studio.fit(sw, sh, cw, ch, point, aim, zoom)` accepts normalized pairs from zero to one and returns the scale percentage, layer position and actual subject location. `Studio.mark(comp, frame, note)` returns false when the nearest marker is within half a frame. `Studio.tween(prop, t0, t1, from, to, depart, arrive)` takes seconds and two influence percentages on a fresh property. The helper eases to rest. For continuous travel across a cut, use matching velocities across the join instead.

The implementation follows the scripting guide for [temporal ease array sizes](https://ae-scripting.docsforadobe.dev/property/property/#propertysettemporaleaseatkey) and [text bounds](https://ae-scripting.docsforadobe.dev/layer/avlayer/#avlayersourcerectattime).

**Validation.** Focus Move and Audit Composition were exercised with simulated After Effects objects in Node across 480 framing cases. In an isolated After Effects 26.2.1 process, the native placement and audit functions flagged the 320-pixel gap on all 54 frames of an undersized 720p plate. After the margin correction, the same audit found no uncovered frames in five 54-frame placement tests, including portrait, square and landscape. The dialogs were simulated. These tests used unsaved compositions and did not render a picture.
