# Build and check Commercial Studio

Run from the repository root with Python 3.10 or later. The packaging tool uses the standard library. The second command writes a new ZIP and verifies every member. Use a fresh output filename for each build.

```sh
python -B tools/package.py
python -B tools/package.py --out commercial-studio.zip
```

The archive has one top-level directory, `commercial-studio/`. It includes the skill and its license. The repository’s standalone prompt, brief builder and rendered movie are separate downloads. The script checks text formats, local links, Adobe include paths, license consistency and the embedded guide. It normalizes newlines and fixes file order, permissions and timestamps. For identical compressed bytes, use the same Python and zlib versions.

## Run the checks

Use an environment with NumPy, FFmpeg and ffprobe. The media fixtures require libx264 and AAC. Node.js 18+ runs the After Effects math checks.

```sh
cd skills/commercial-studio
python -B -X utf8 -m unittest discover -s scripts -p "test_*.py"
python -B -X utf8 audio/test_inspect_audio.py
node after-effects/check_motion.cjs
```

The tests synthesize their own media. They cover planning, evidence rules, markers, comparison timing, audition, silent or missing tracks, delivery and camera math. They do not call providers or simulate an Adobe render.

For a native check, [build Sunfold](../skills/commercial-studio/after-effects/recipes.md) in a fresh Adobe project, inspect the held and first moving frames, render the master, add the local score and verify the MP4 in a second player. Compare storyboard and final result at actual size.

## Before distributing a fork

Read every file that will ship. The validator cannot establish permission to publish material. Keep recordings, voices, private references, project paths, service credentials and job logs out of the package. Keep the copyright and license notices. If you change [the standalone guide](../Commercial-Studio.md), update the matching text inside the `guide` block in [Studio-Brief.html](../Studio-Brief.html). Run the checks again and verify a fresh extraction.
