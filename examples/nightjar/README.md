# Nightjar

Two original 18-second vertical edits from the same eight miniature sets. A fictional sleeper train travels from the city to the Alps. One cut introduces the itinerary. The other puts you on the train.

[Screening pack](https://github.com/MrsHorrid/commercial-studio/releases/download/v4.0.0/Nightjar.zip) · [Cut A](https://github.com/MrsHorrid/commercial-studio/releases/download/v4.0.0/Nightjar-A.mp4) · [Cut B](https://github.com/MrsHorrid/commercial-studio/releases/download/v4.0.0/Nightjar-B.mp4) · [Uncut practice material](https://github.com/MrsHorrid/commercial-studio/releases/download/v4.0.0/Nightjar-Rushes.zip) · [Editorial decisions](https://github.com/MrsHorrid/commercial-studio/blob/v4.0.0/skills/commercial-studio/edit/casebook.md)

## Watch first

Extract the screening pack. Keep `Compare.html`, `Departure.jpg` and both MP4s together. Open the HTML file locally in a browser with H.264 and AAC playback. No server or login. Use **1** and **2** to exchange versions at the playhead. **Space** plays or pauses. **M** mutes. **R** replays. **F** toggles full screen. The arrow keys step through the edit. The counter is seconds and frames at 25 fps. Open the director's notes to jump to a shot or hear a join.

First ask when you understood the route. Next ask when you wanted to take it. Check frames 68 and 69 of B, listen through the lamp going dark at 175 and watch how the same room returns at 295. The train continues under the name in B. A makes a separate end card. Neither replaces a test with the actual audience.

## Rebuild with local tools

The release includes the source for the models, printed props, score, effects, typography and edit. The movies are ready to play. Regenerating the project is optional. This recipe creates the editable files on your own machine. Native project files can retain absolute media paths.

Work in this folder with a fresh, short job path. Keep originals elsewhere. Use Python 3.10+ with Pillow, NumPy and SciPy, and FFmpeg and ffprobe on PATH. FFmpeg needs ProRes KS, libx264 and AAC. The build used Python 3.14, Blender 5.2.3 Cycles, After Effects 2026 and FFmpeg 9.0. It uses no downloaded models, libraries of sound samples, provider accounts or paid generation. Rendering time, fonts and color can vary across machines. Use local typefaces you have permission to use.

### 1. Audition each set

The prop generator looks for `arialbd.ttf`, `consolab.ttf`, `georgiab.ttf` and `impact.ttf`. Point it at a local font folder. On a different platform adapt the names in `shoot.py`, `prints.py` and `scenes.py` as needed. Match the width of the letters and recheck the board, card and train. Fonts are not distributed.

```sh
python -B -X utf8 shoot.py Look --fonts "C:/Windows/Fonts" --blender "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe"
```

The default is one small proof from each set and a corresponding `.blend` file. Each shot runs in a fresh background process with factory startup. Add `--only ticket approach` to test the hardest join. Add `--cpu` if a rendering device fails. If Blender is already on PATH omit `--blender`. Reuse the same font and executable choices below. Every new job needs its own directory.

Open a set and scrub the action. Look at local camera position, subject scale, focus distance and the source of motion. The clock uses hinged faces. The plug and stock share a print. The inspection lamp on the cab must read at the same place as the punched hole. The compartment uses moving cloth geometry, a dimming shade and lights that change the real scene illumination. The morning version retains the end pose. The foreground trees, viaduct, distant ranges and carriage travel resolve at different depths.

### 2. Render intact handles

```sh
python -B -X utf8 shoot.py Picture --fonts "C:/Windows/Fonts" --full
python -B -X utf8 plates.py Picture/renders Edit
```

`--full` requests 668 frames at 1080 × 1920. Allow several GB for images, project media and movie masters. The default proof jobs do not supply all the frames. `plates.py` checks every required image and encodes silent 25 fps ProRes 422 HQ with a video-range Rec.709 conversion. It keeps one file per set. The saved scene may contain more animation than the handles needed for these two cuts.

| Set | Render directory | Source images | Adaptive sample cap | Look for |
| --- | --- | ---: | ---: | --- |
| clock | before | 60 | 20 | Flip to departure time |
| ticket | pass | 58 | 25 | Contact at label 35 and the opening |
| approach | rush | 80 | 24 | Headlight at label 11 |
| berth | sleeper | 110 | 32 | Switch at label 63 and the last slit at 100 |
| night | cross | 68 | 26 | Beam on the diagonal |
| alarm | after | 62 | 21 | Return of the changing digits |
| morning | dawn | 84 | 28 | Light arriving through the curtains |
| summit | alps | 146 | 30 | A foreground reveal with a long moving tail |

Use `scenes.py` directly to inspect a few full-resolution labels in a separate folder. Adapt the path to Blender. The original proof job must have generated the prints first.

```sh
blender -b --factory-startup --disable-autoexec --python-exit-code 8 -P scenes.py -- berth Switch --fonts "C:/Windows/Fonts" --prints Look/Print --frames 60-65,100 --samples 32 --percent 100 --save
```

### 3. Score the two cuts

```sh
python -B -X utf8 score.py Edit/Sound
```

The synth makes 48 kHz, 24-bit stereo WAVs. Each directory has Music, World, Close and their summed Mix. Listen to the components alone and in combination. The lamp change is an arrangement decision. B removes the pulse there. A keeps the two-second meter. The final encodes are both close to −16 LUFS. Recheck levels if you change the edit. Do not stack Mix over its own stems.

`edits.py` holds picture order, titles and trims. Timeline values start at zero. End frames are excluded. The fourth value on a picture row is the **one-based** Blender label. Thus `(69, 119, "approach", 11)` uses labels 11 through 60. The equivalent practice clip trim is [10, 60). The score uses the same map for contacts. Its musical phrases also contain deliberate absolute times. Revisit both if restructuring.

### 4. Build the native edit

```sh
python -B -X utf8 edits.py Edit NJ01
```

Read `Edit/NJ01.jsx`. In a **new, empty** After Effects project, allow local script file writes and run it via File → Scripts → Run Script File. The script refuses a populated or saved current project and an existing version. It creates `NJ01.aep` and `NJ01.log` beside Plates and Sound. If an error leaves a partial composition, inspect the log and use a new empty project and version. The optional `--isolated` switch closes its own batch instance. Leave it off in an interactive session.

In `01    Films` open **Nightjar A** and **Nightjar B**. Check the title fonts Georgia, Georgia Italic, Georgia Bold and Arial Bold. Check every incoming and outgoing plate. Find the two markers inside the cabin. Compare the master picture with and without the title ramp. It must darken only the lower portion. The upper sky must retain its original color. The two top-level comps each need 450 frames at 25 fps. The musical, location and close layers remain editable.

### 5. Make the comparison

Export both comps at full resolution, work area 0 through 449 inclusive, to `Edit/A.mov` and `Edit/B.mov`. Use a high-quality video-range Rec.709 master. The following step takes picture from those exports and sound from the printed mixes. If you changed sound in After Effects, print those new mixes first. Use a fresh job version.

```sh
python -B -X utf8 screen.py Edit Edit/A.mov Edit/B.mov Screening --player
```

Open `Screening/Compare.html` after encoding. If the cut changes, update the frame map and comments in `Compare.html` or omit `--player`. Check both files to the end, switch in the middle and listen without looking. Finishing a render alone does not establish that a particular browser can play it.

### 6. Make a different film

Download the [12-second exercise](https://github.com/MrsHorrid/commercial-studio/releases/download/v4.0.0/Nightjar-Rushes.zip) to get a clean prompt, all eight silent 450 × 800 proxies and twelve WAV selects. To regenerate the media yourself, run `python -B -X utf8 rushes.py Edit Practice/Media`. Use `exercise.md` as the brief and the [rehearsal helper](https://github.com/MrsHorrid/commercial-studio/blob/v4.0.0/skills/commercial-studio/edit/rehearse.py) to try a new cut. The screening and practice packs are separate so an editor can be given only the material.

Original example, music, effects, code and materials © 2026 MrsHorrid. MIT license. Retain the license when sharing. Adobe and Blender applications, third-party libraries and fonts are separate.
