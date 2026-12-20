# Build Sunfold in After Effects

[Sunfold.jsx](Sunfold.jsx) builds a short commercial for a fictional photo planning app. The shoot moves from noon to the evening because the dial shows a better time. Its place, forecast and UI are illustrative. The [finished preview](https://github.com/MrsHorrid/commercial-studio/releases/download/v3.0.0/Sunfold.mp4) includes the original synthesized score.

## Build the picture

1. Keep the whole `after-effects` folder together. Start a new project or save your current one. Use After Effects 23 or later for the track matte API. The example was built and rendered in 26.2.1 on Windows.
2. Choose **File → Scripts → Run Script File** and select [Sunfold.jsx](Sunfold.jsx). It adds one project folder containing four compositions. No file is saved automatically. One Undo removes the build. Use a clean project if you run it again.
3. Open **Sunfold**, the 1920 × 1080 master at 30 fps. It lasts 288 frames or 9.6 seconds. The build contains 71 layers across the four comps, including 14 live text layers. Inspect available fonts before export. The defaults are Times New Roman regular and italic, Arial Bold and Courier New Bold. Edit the four PostScript names in `label`'s font declarations if needed. Text width adjusts to the face, but line spacing, baselines and the logo still need a visual check.
4. In **02   Choose the time**, change the question, location and result. In the master, update the response, lockup and action. If you change the red pin, adjust the evening sun to match. The other comps contain the two native illustrations. Use the master markers to review the handoffs.

| Frames, inclusive | What to inspect |
| --- | --- |
| 0–53 | The sun sets up the position of the locator. The question needs time to read. |
| 54–126 | The dial moves from noon toward the selected hour. The number lands in the position previously occupied by the question. |
| 127–142 | The aperture starts inside the red point at about (1533, 445). Evening source frame 0 stays on screen. |
| 143–150 | Evening advances to frame 1. Open to the farthest corner, including overscan. |
| 151–229 | The larger image, fresh chord and changed line all describe the new shoot. |
| 230–287 | The landscape recedes into the mark. Watch the background at the matte edge. Leave the action legible until the last frame. |

## Add sound

The JSX produces silent picture. From the skill directory, generate a 48 kHz stereo score and effects track with Python 3.10+ and NumPy. Use a new destination. Import the result into the master at time zero and enable audio for export.

```sh
python -B audio/sunfold.py Sunfold.wav
```

[The score source](../audio/sunfold.py) places each event on the picture clock. At 30 fps each frame is 1,600 samples. Listen to the dial slow down, the air around the transition and the final pair of notes. To test the pacing, move the chord at 144 by six frames and play both versions. If you already rendered silent picture as a 30 fps MOV, you can also combine the two files externally.

```sh
ffmpeg -n -i Sunfold.mov -i Sunfold.wav -map 0:v:0 -map 1:a:0 -map_metadata -1 -map_chapters -1 -c:v libx264 -crf 16 -pix_fmt yuv420p -c:a aac -b:a 224k -ar 48000 -movflags +faststart Sunfold.mp4
python -B scripts/delivery.py Sunfold.mp4 --size 1920x1080 --fps 30 --expect-frames 288 --player Watch.html
```

Keep job files outside the installed skill when possible. Replace the sample filenames with your job paths. Check your working space and export transform before comparing highlight colors.

## Reuse the two techniques

Include [Exposure.jsxinc](Exposure.jsxinc) inside your own script. Save this example beside the include file. Name a new master composition `Main` and select one timed source item in the Project panel. It adds **new** layers. The item needs at least 120 usable source frames. The master needs at least 262 frames. This example uses 1920 × 1080 square pixels with a common frame rate.

```js
(function () {
#include "Exposure.jsxinc"
    var c = null, selected = app.project.selection;
    for (var i=1; i<=app.project.numItems; i++) {
        var item = app.project.item(i);
        if (item instanceof CompItem && item.name === "Main") {
            if (c) throw Error("Use one unique Main composition.");
            c = item;
        }
    }
    if (!c || selected.length !== 1 || selected[0] === c)
        throw Error("Create Main and select one different video or precomp.");
    var source = selected[0], x = 1533, y = 445;
    var diameter = Exposure.cover(c, x, y, 14);
    app.beginUndoGroup("Enter a held exposure");
    try {
        var image = Exposure.hold(c, source, 127, 142, 262, 0);
        Exposure.aperture(c, image, [
            [127, x, y, 0, 0, 0],
            [134, x, y, 78, 78, 0],
            [142, x, y, 440, 440, 0],
            [150, x, y, diameter, diameter, 0]
        ]);
    } finally { app.endUndoGroup(); }
}());
```

**Hold.** `hold(comp, source, start, release, stop, index)` shows source frame `index` from `start` through `release`, both included. It advances by one frame at `release + 1`. The last visible master frame is `stop - 1`. It uses source frame `index + stop - 1 - release`. Check the exposure's crop and any upstream stabilization. The helper disables sound on the new layer. Place voice, location sound and music independently.

**Aperture.** Each row is `[frame, centerX, centerY, diameterX, diameterY, clockwiseDegrees]`. Supply increasing composition frames in the subject’s visible span. Use full diameters in output pixels, measured after transforms. The values interpolate linearly and hold outside the samples. Add denser rows during acceleration. Supply continuous angles across a turn. The helper creates an alpha matte on a new 2D shape layer. Pass `false` as the last argument to disable its motion blur. Existing mattes and locked layers are protected.

**Coverage.** `cover` returns a full circular diameter for the most distant corner plus a radial margin. Recompute for a new center or crop. An ellipse needs independent clearance checks. Compare with and without blur and look for a pale crescent at the edge.

Inspect the actual frames. The [math tests](check_motion.cjs) cover the clocks and projected positions. They cannot detect a missing font, bad acting or an unreadable offer.
