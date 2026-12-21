# Assemble a real After Effects edit

Protect the decisive movement in the photography. Decide which words must be read, what part of the frame must stay clear and when type should yield to the action. Watch each move with the previous and next shots in place.

Use the editor the user requested. For an After Effects deliverable, build and check a native project. A flattened MP4 on a single layer leaves the next editor with no timing, type, masks or mix to adjust. The examples here can be re-run in fresh projects. A plan can also describe existing footage, a new shot order and different words.

## 1. Establish the project

Work outside the installation. Place the plan beside its job-relative media. Use new version names. Probe sources before importing, confirm FPS, color, rotation, pixel aspect and duration, and choose the delivery raster first. In a live project inspect the active item, selection, current time, existing render queue and unsaved work. Preserve the user's current session. Use a new blank project for the supplied full builder. Use [the targeted tools](guide.md) when adding a move to a current selection.

Set bins for master, shots, plates and mix. Add a single master comp and nested sequence comps at one cadence. Use evenly named shot IDs. Put the verified selects, range, credit, license and source locator in the private shot log. Add scene markers on the master, contact or line markers in each sequence and named stems from time zero. Make an editable pass before baking any visual that still needs a timing adjustment.

## 2. Run a three-second build

Use Python 3.10+. Copy [first-cut.json](first-cut.json) into an existing job folder. This silent test contains only type. Look up the exact PostScript font names on the workstation. If Arial Bold or Times New Roman Bold is unavailable, select a licensed installed font and adjust the plan. From this skill directory run the following after replacing JOB.

```sh
python -B after-effects/assemble.py compile JOB/first-cut.json --name Edit01
```

Inspect Edit01.jsx. In a new empty After Effects project choose File → Scripts → Run Script File and select it. The script creates Edit01.aep and Edit01.log beside the plan. It protects pre-existing project content and output names. Check the log for the saved project and review warnings. Open the main composition and scrub. If the log reports missing assets, verify their names or handles before building with a fresh version. Use `--headless` only for a separate process created just for this run. That flag closes the new project and quits its instance after the save or a caught error.

A Windows example for an isolated, inspected script follows. First locate the actual AfterFX.com and aerender.exe binaries. Replace the example paths. Do not use `--headless` against an existing session. Output template names can vary by host and language. Choose a locally available high-quality 4:2:2 master and confirm the file type.

```powershell
python -B after-effects/assemble.py compile C:/Jobs/Example/first-cut.json --name Edit02 --headless
& "C:/Adobe/Support Files/AfterFX.com" -m -noui -r "C:/Jobs/Example/Edit02.jsx"
Get-Content -LiteralPath "C:/Jobs/Example/Edit02.log"
& "C:/Adobe/Support Files/aerender.exe" -project "C:/Jobs/Example/Edit02.aep" -comp "Keep Both Ends" -s 0 -e 74 -OMtemplate "High Quality" -output "C:/Jobs/Example/Edit02.mov"
```

The plan ends at 75, excluded. The last rendered frame is 74, included. If building on another OS use the editor's script command or supported batch process. Only count a render after the chosen file decodes.

## 3. Turn the example into a new project

Replace the plan in the job. Keep its top-level title, width, height, fps, frames, shots and audio. The shot intervals must cover the film once, in order. Use a single visual source per slot for the base track. Add the overlays, transitions or multi-source composites inside the resulting native comp or extend the generator in the job. All media paths are relative to the plan and stay within the job. A source with embedded audio is muted. Supply time-aligned WAV or AIFF stems in `audio`, or a single mix. Never place both the finished mix and its underlying stems at unity.

| Shot field | Meaning |
| --- | --- |
| `start`, `end` | Absolute frames in the master, end excluded |
| `media`, `first` | Relative file and source offset in comp-frame units. For a conformed plate with ten head frames use 10. A still can fill the interval. |
| `anchor`, `position` | Measured source pixel and its intended comp pixel. Default is center to center. |
| `scale`, `rotation` | Uniform percent and clockwise degrees. Default scale covers the frame. |
| `to`, `to_scale` | Optional destination position and scale. Resolved at the last visible frame. Split the shot or add keys for an earlier landing. |
| `burn` | Optional pair of y positions for a white-to-black multiply ramp. Put the first below the mouth and the second before the brightest part behind type. Reverse them for the header. |
| `titles` | Each line has text, relative in and out, center at, size, max width, color and optionally font, rise and settle. Defaults to 6 frames of arrival. Zero makes a static label. |
| `bars` | Relative in/out, center at, size [width,height], hex color. Optional angle, multiply or still. For an exact marker on a moving document build the marker in the document precomp. |
| `marks` | Relative frame and marker label pairs, e.g. `[[7,"switch bottoms"]]` |
| `wave` | Optional normalized amplitude bins, accent color, attack and release frames. Match them to the actual source. This graphic is sized for portrait. |

A real shot object might look like this. Include the plate and adapt the measured coordinates to its pixels.

```json
{
  "name":"04 Reading the details","start":75,"end":125,
  "media":"Media/Detail.mov","first":10,
  "anchor":[924,358],"position":[502,650],
  "scale":181,"to":[506,625],"to_scale":191,
  "burn":[895,1210],
  "marks":[[13,"hand reaches mark"]],
  "titles":[{"text":"Read the last line.","in":9,"out":50,"at":[503,1310],"size":109,"max":820,"color":"FFF3D8","font":"Arial-BoldMT"}]
}
```

For a 50-frame shot beginning on master frame 75, local frame 13 maps to frame 88. With 10 frames of source handles it displays plate frame 23. Add a label, substitute shot or marker only after translating all three clocks.

## 4. Direct typography and contrast

Build the spoken thought in chunks. Let one important word change size, color or material when the meaning changes. Keep dates, speaker and source labels quieter but readable. Use an actual screen overlay to protect controls. On the outgoing frame check the moving blur as well as the title's settled bounds. A pair of labels can collide while both endpoints fit. Move one element sideways before bringing it up or stagger their starts.

For native point text, set the font and style first, query sourceRectAtTime, anchor to the measured bounds and cap the width. Use a controlled arrival of roughly 4–8 frames as a starting experiment. Land before the viewer needs to read. If an unkeyed property reports three dimensions on a flat layer, supply all three components. For scale use 100 for neutral Z, for position use 0. Inspect a frame after render. A reported width of zero calls for resetting character and paragraph styles, assigning the actual string and measuring again. Never mark empty type as a pass.

For titles over a bright page, drop light only behind type. A near-black multiply ramp on black-and-white documents can leave ghost letters visible. Fade to full black when necessary, then add a subtle screen-blended tint above the fade. For a printed highlight identify the source line at full resolution. Parent the bar to the page in the same space and verify corners after every zoom. If the point is an omitted qualifier, hold the full sentence long enough to read both halves before separating them.

## 5. Preserve right-to-left copy and fonts

1. Keep normal logical Unicode order in the source. Test the real editor with a question, quotation marks, one number, a date and a Latin acronym. Compare the result at phone size with a native reading. Avoid manual reversal of shaped scripts.
2. For live text select the correct paragraph direction and composer in the editor and a typeface with the required glyphs. Place a Latin source ID or timestamp on a separate layer to keep it stable. Check punctuation placement, word connections, line breaks and safe margins.
3. If the host renders a line unreliably and fixed wording is acceptable, use the optional outline path. Python needs `fonttools` and `uharfbuzz` in that environment. Use a local licensed TTF within the job. Add `"outline_font":"Fonts/Display.ttf"` to a title. Add `"weight":800` only for a variable font with that weight. The script shapes one directional run, verifies glyphs and constructs native Bézier contours. Keep different scripts or numerals on separate runs. Test diacritics and counters. Use the full editor for complex mixed-direction paragraphs, color fonts and multiline layout.
4. Outline layers remain animatable shapes. Change words in the local plan and regenerate with a new version, or rebuild in native live type. Give the editor readable copy and timed subtitles. Never assume font redistribution rights.

## 6. Build and check the final layers

Match cut points to physical events. For a covered source change, render the two frames before and after the proposed cut and check the covered region. A streak alone can leave a visible pop outside its mask. Try the simpler cut. For archive speech keep the continuous source clock across reframings. If captions touch the chin, lower type, move the subject or remove nonessential words. Do not time-stretch the recorded quote to fit a title.

Save a new project before render. Close only the disposable session. Reopen from the intended delivery path, check all imported files, title substitution, disabled expressions, in/out limits and layer switches. Use [Audit Composition](Audit%20Composition.jsx) with the relevant comp active. Scrub the first and last frames of every imported interval. Export a review pass. For a chaptered film verify a continuous audio stem starts at zero. Preserve Media beside the AEP. If an editor is unavailable hand over the runnable plan and builder, plus the limit on actual render verification.
