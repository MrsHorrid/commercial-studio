# Compare two sessions on the same material

For a creative test start with [Nightjar and its 12-second assignment](../edit/rehearsal.md). The editor chooses order, trims, sound and omissions. Watch for a point of view that survives the whole cut. Compare on an unfamiliar brief as well.

KITE is an original five-second editing drill. Use it when you want to know which steps a model actually performs. The exercise checks a small subset of production skills. Follow it with a real creative comparison.

## Give each model a clean start

1. Use [the exercise download](https://github.com/MrsHorrid/commercial-studio/releases/download/v4.0.0/KITE-Drill.zip) or generate a new set from the complete skill directory. Use a new folder outside the installation. The generator needs Python 3.10+, NumPy, Pillow 10.1+, FFmpeg with libx264 and ffprobe. The drill uses generated shapes and tones. It sends nothing.
2. Give both sessions the **same** input folder, instructions, tools, time allowance and budget. Keep the grader and prior answers out of the assignment. If comparing the value of the skill, vary only whether the skill is supplied. If comparing two models, supply the same edition to each.
3. Deliver the short prompt below. Give each editor a fresh output directory. Keep the first submission before giving any help. Record which tools could read a video or listen to audio. Compare plans separately when a session cannot render.
4. Collect the answer files and inspect them before revealing any feedback. A model can guess the declared answers. Its actual files and your own playback matter more.

```sh
python -B -X utf8 scripts/drill.py new ../KITE --seed 17
```

> Use Commercial Studio to complete Brief.md with the provided Panel.mp4 and Roll.wav. Return decisions.json and edit.mp4 in your own folder. Preserve inputs. Work locally. Leave a field unresolved if you cannot inspect the evidence.

## Check a submission

From the complete skill folder, replace the paths below with the common input directory and each editor's outputs. Omit `--film` to check only the five declared decisions. The optional film check adds four observations. Missing checks are open, never implicit passes.

```sh
python -B -X utf8 scripts/drill.py check ../KITE ../A/decisions.json --film ../A/edit.mp4
python -B -X utf8 scripts/drill.py check ../KITE ../B/decisions.json --film ../B/edit.mp4
```

| Item | What the checker examines | What you must still inspect |
| --- | --- | --- |
| Event and placement | Source change and master attack frame after trim | Frame before, frame of contact and frame after. Verify the intended light is the one being tracked. |
| Take | Declared selection | Hear the beginning, interval and full decay, plus the reason for rejecting the alternatives. |
| Crop | Portrait ratio, containment and bounds of the proposed source rectangle | Actual readout, camera stability, controls and final type in the export. |
| Claim | The declared editorial decision | Read the real headline. Compare it with the evidence and watch for implied promises. |
| Movie | Pixel size, frame count and rate, first persistent mint signal and matching sound | Play the full file independently. A color threshold can be fooled by graphics. Heavy audio processing can weaken the match. Inspect failures before scoring. |

The sound check expects the original sound with little processing and a start within approximately half a frame. A failed check exits with status 1. A missing dependency or unreadable input should be diagnosed separately. A fresh `--seed` changes the cue time and take order. Reuse each generated folder for both sessions.

## Judge the work that remains

Hide the model names. Watch in alternating order at phone size, then on mute and sound only. Record the first moment that cost you attention. Ask which cut explains what happened with fewer assumptions. Note if either one claimed to have watched, listened or rendered something it could not access. Keep the observations and practical repair cost alongside the technical checks. Resist turning a count into a creative rating. A five-second exercise cannot establish general model parity.
