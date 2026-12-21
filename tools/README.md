# Build and test Commercial Studio 4

Run from the repository root with Python 3.10+. Packaging the skill folders uses the standard library. The full kit also uses FFmpeg and ffprobe for the edit lab. The complete content lives in [the lead skill](../skills/commercial-studio/SKILL.md). Each folder under `tools/units` contains one entry and one UI description for a standalone specialist. Links from those entries resolve in the assembled edition. Edit the shared lessons once.

## Prepare the releases

```sh
python -B -X utf8 tools/package.py
python -B -X utf8 tools/package.py --out commercial-studio.zip --bundle commercial-studio-bundle.zip --individual specialists
```

Use fresh filenames and a new directory for `--individual`. The first ZIP has one top-level directory. The bundle has eight. Each individual ZIP contains a self-contained folder with its own `SKILL.md`, local references, scripts, UI metadata and MIT notice. Keep downloads of the standalone brief builder, prompt and example movie separate from the skill folders.

The builder checks allowed file types, local links, Adobe includes, licenses and embedded prompts. It reads back the archives and compares every member to source. File order, timestamps, newlines and permissions are fixed. For identical compressed bytes, use the same Python and zlib versions.

After changing [the standalone guide](../Commercial-Studio.md) or a specialist's `lesson.md`, refresh the embedded text in [Studio-Brief.html](../Studio-Brief.html). Check the resulting diff.

```sh
python -B -X utf8 tools/package.py --refresh-brief
```

Open the standalone HTML without a network connection. Try all three stages with a complete guide and a single department. Read the generated prompt, copy or download it, change the scope and reset the form. Check mobile width, multilingual text, and whether an earlier editor's instructions survive in the handoff.

## Pack the original films and exercises

Use the release copy of The Last Note. Extract Nightjar.zip and Nightjar-Rushes.zip side by side. Only their example media is needed here. The builder checks the original films, poster and practice media against [their digests](nightjar-media.json). It uses current source files for the lessons, player and generators. It also checks KITE media against the exercise ticket, the blank decisions and the kit links. Change expected hashes only after reviewing a replacement and its permissions. Run from the repository root with the media dependencies below.

```sh
python -B -X utf8 skills/commercial-studio/scripts/drill.py new KITE --seed 23
python -B -X utf8 tools/offline.py The-Last-Note.mp4 KITE --nightjar Nightjar --media Nightjar-Rushes/Media --pair Screening.zip --rushes Practice.zip --lab Nightjar-Lab.html --kit Commercial-Studio-4.zip --drill KITE-Drill.zip
```

Use empty output locations. Name the new Screening and Practice outputs `Nightjar.zip` and `Nightjar-Rushes.zip` in the release. See the [Nightjar recipe](../examples/nightjar/README.md) to regenerate the sets and practice media, including the additional SciPy dependency for the score. Test the comparison in an extracted folder. Play both versions to the end with sound. Test switching in motion, scrubbing, the two sides of the match cut, the shot links, mute and replay.

The lab can also be built alone with `python -B -X utf8 tools/lab.py Nightjar-Rushes/Media --out Nightjar-Lab.html`. The builder takes the verified practice media, tiles the frames into WebP sheets and embeds stereo 16-bit WAV listening copies, the brief and MIT notice. Use FFmpeg with libwebp. Native encoders can differ across versions and platforms. Release hashes identify the distributed files.

Open the resulting page in a current browser. Try the example, a second cut with a different order, a clip trim beyond the source, a short cut and an audio overrun. Check that invalid submissions preserve the loaded version. Step across a cut, switch while playing, listen to a source by itself, save the frame sheet and export the valid JSON. The page has no external dependencies.

## Run the tests

Use a local Python environment with NumPy and Pillow 10.1+. Put FFmpeg and ffprobe on PATH. Media fixtures need libx264, AAC and ProRes. Node.js 18+ runs the motion checks. Blender is a separate executable with its own Python. The optional outline path uses fonttools and uharfbuzz with a locally authorized TTF.

```sh
python -B -X utf8 tools/smoke.py
cd skills/commercial-studio
python -B -X utf8 -m unittest discover -s scripts -p "test_*.py"
python -B -X utf8 audio/test_inspect_audio.py
node after-effects/check_motion.cjs
blender -b --factory-startup --disable-autoexec --python-exit-code 8 -P camera/check_camera.py
```

The smoke test copies one role at a time into a temporary folder and starts its supported Python commands and Node checks. It uses the source you are reviewing. The offline tests create their own fixtures. They check stage routing, changed evidence, a title collision, rotation, source timestamps on either side of an edit, handled plates, source records, sample placement, subtitle timing, overlapping speech, late sound, polarity, JSX assembly, playback failure modes and camera projection. A test can catch an incorrect timecode. Someone must still examine the shot.

## Rehearse from the ZIP

1. Extract the bundle outside the repository. Open each entry on its own. Confirm local links and scripts resolve without using a sibling skill. Try `--help` on the Python helpers.
2. Run the [coach](../skills/commercial-studio/references/coach.md) with a new job. Pass only the current step to another session. Verify the output, revise a file from a logged step, then confirm that `next` reports the change.
3. Rebuild [The Last Note](../skills/commercial-studio/references/lab.md) using a fresh job. Open the native project, inspect a transition at full size, play both sound selections and verify the copied MP4. For a smaller After Effects check, use [the three-second assembly exercise](../skills/commercial-studio/after-effects/first-cut.json) or [Sunfold](../skills/commercial-studio/after-effects/recipes.md).
4. Try a new brief where the strongest source is unavailable. Confirm the response marks the limitation, suggests a verifiable substitute and stops at the requested stage. Evaluate actual work in the target model before making claims about that model.

## Before sharing a fork

Review the files that will ship. Keep recordings, private references, local paths, project caches, credentials, provider IDs and job logs out of reusable code. Keep copyright and permission notices. Inspect the ZIP listing and verify a fresh copy of the downloads against the published `SHA256SUMS`. A package check cannot establish permission to publish material.
