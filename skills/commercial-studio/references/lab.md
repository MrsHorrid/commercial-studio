# The Last Note

A 14.28-second vertical practice film with two performances of the same four notes. One ends abruptly. The other rings out. The assignment is to let somebody hear the difference, see where it occurs on a waveform, cut away the short version and hear the surviving performance again. This is an editing exercise using original synthesized sounds. It makes no claim about an external product.

## Before building

Read this part first. If another person has prepared the source roll, listen to it without looking at the answer. Choose a take, mark the source time and name the smallest audible difference. Test it on headphones and a phone speaker. For a different brief replace the device, wording, proof and timing. Preserve the method of matching the graphic to the actual recording.

Start in the commercial-studio skill directory. Use a new job directory outside the installation. In the commands below replace JOB with its absolute path. Python 3.10+, NumPy, Pillow 10.1+, FFmpeg with a ProRes encoder and ffprobe are needed for the full build. Use a local environment rather than changing a shared Python installation. Use Blender with Cycles and layered actions, tested on 5.2, and After Effects, tested on 2026. Use installed PostScript faces Arial-BoldMT and TimesNewRomanPS-BoldMT, or select local substitutes in the generated cut.json. Blender uses its own bundled Python. Run only inspected scripts in new sessions. No downloads, provider calls or purchases occur in the exercise.

## 1. Generate and inspect the roll

```sh
python -B audio/exercise.py JOB/lab
python -B audio/selects.py scan JOB/lab/Roll.wav JOB/candidates.csv
```

Listen before reading the selections in JOB/lab/takes.json. The two windows are [0.20,1.80) and [2.20,3.80). The first loses its tail at source 0.92. The second sustains. The mix contains three aligned stems in JOB/lab/mix. The example uses the Archive track name for its prerecorded bell phrases. The exercise makes the score, impacts, paper crackle, motor and two measured waveform drawings locally. Inspect JOB/lab/Print.png. The full tail should be on the part that survives the tear.

## 2. Test the hardest frames before rendering

```sh
blender -b --factory-startup --disable-autoexec --python-exit-code 8 -P blender/stage.py -- transport JOB/reel-draft --frames keys
blender -b --factory-startup --disable-autoexec --python-exit-code 8 -P blender/stage.py -- tear JOB/paper-draft --art JOB/lab/Print.png --frames 1,20,35-68,83
ffmpeg -n -framerate 25 -start_number 35 -i JOB/paper-draft/frames/Paper_%04d.png -frames:v 34 -vf "scale=trunc(iw/2)*2:trunc(ih/2)*2,format=yuv420p" -c:v libx264 JOB/split-test.mp4
```

Verify the lower label is fully readable on entry. Check the split moves right to left and the surviving tail remains legible. Look at the physical release before approving a title over the gap. This project uses geometry and controlled shape keys. There is no flat image warp. For variants, see [the Blender lesson](../blender/lesson.md).

## 3. Assemble a native film

```sh
blender -b --factory-startup --disable-autoexec --python-exit-code 8 -P blender/stage.py -- transport JOB/transport --percent 100 --frames all
blender -b --factory-startup --disable-autoexec --python-exit-code 8 -P blender/stage.py -- tear JOB/tear --art JOB/lab/Print.png --percent 100 --frames all
python -B after-effects/assemble.py lab JOB --name LastNote
```

The command makes Reel.mov, Paper.mov, cut.json and LastNote.jsx. It will not overwrite a previous build. Inspect LastNote.jsx and run it in a blank After Effects project. The master named **The Last Note** contains nine nested sequences and three aligned stems. Check the .log for five linked assets. Open the .aep from this folder. Render the master from frame 0 through 356 inclusive at 1080 × 1920 and 25 fps. Use a high-quality file called master.mov. See [native build instructions](../after-effects/lesson.md) for the separate background route.

For a fresh variation edit a copy of cut.json and run `python -B after-effects/assemble.py compile JOB/variant.json --name LastNote02`. There is no need to render Blender again for a timing or type-only change. For a very small test with no 3D dependencies, start with [first-cut.json](../after-effects/first-cut.json).

## 4. Check the shot decisions

| Edit frames | Picture | Sound and review |
| --- | --- | --- |
| [0,42) | Pull out from the supply reel | The relay starts the motor. The title must fit before the cut. |
| [42,85) | Audition 01 | Attack at 44. At 62 the tail vanishes. The moving playhead continues. |
| [85,107) | Rewind switch | Source label 48 becomes master frame 90. Align the mechanical stop. |
| [107,138) | Reverse | Speed rises then falls. A new request to listen arrives in the lower field. |
| [138,181) | Audition 02 | Attack at 140. Same framing and time scale. The note goes beyond 158. |
| [181,271) | Printed takes separate | The seam starts at 215. At 234 the bridge remains and at 235 it is gone. Land the snap there. Leave the survivor on screen. |
| [271,288) | Play switch | Contact is at 278. |
| [288,312) | Needle | The same long selection restarts at 292. |
| [312,357) | Keeper | The tail continues over the cut. The final card deliberately holds. |

## 5. Export and check the independent copy

```sh
ffmpeg -n -v error -i JOB/master.mov -i JOB/lab/mix/Mix.wav -map 0:v:0 -map 1:a:0 -map_metadata -1 -map_chapters -1 -vf "scale=in_color_matrix=bt709:out_color_matrix=bt709:in_range=tv:out_range=tv,format=yuv420p" -c:v libx264 -crf 15 -preset slow -maxrate 24M -bufsize 40M -colorspace bt709 -color_primaries bt709 -color_trc bt709 -movflags +faststart -c:a aac -b:a 256k -ar 48000 JOB/film.mp4
python -B scripts/delivery.py JOB/film.mp4 --fps 25 --size 1080x1920 --expect-frames 357 --player JOB/Watch.html --title "The Last Note" --report JOB/checked.json
python -B review/sync.py JOB/lab/Roll.wav JOB/film.mp4 --pair .20 1.76 .72 --pair 2.20 5.60 .98 --pair 2.20 11.68 .95
```

The conversion assumes a standard-range Rec.709 source. Confirm the editor's interpretation before using it on other footage. Check all three anchors. Play through once with sound and once on mute. The exercise succeeds if a listener can tell which version survived and a muted viewer can see why. A clean decode alone cannot answer that.

## Change one thing and teach the lesson

Replace the cut with a deliberately late “01” label, or play the first short version under the final card. Ask someone who has not seen the timeline which take survived. Repair the smallest thing that caused a wrong answer. For a fresh job keep the evidence sequence and replace the device. A camera shutter with a clipped flash, a stamp missing a line, or a hood that fails to latch are different production problems.
