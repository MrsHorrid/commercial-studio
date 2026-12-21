# Commercial Studio 4

Direct and finish a short film with an AI editor. Give the whole job to one skill or call a specialist for the part that needs attention. Start with the way the sequence should feel. Find the material that creates that feeling, direct each shot and compare two ways to cut the difficult passage.

**[Get the full offline kit](https://github.com/MrsHorrid/commercial-studio/releases/download/v4.0.0/Commercial-Studio-4.zip)** · **[Install all eight skills](https://github.com/MrsHorrid/commercial-studio/releases/download/v4.0.0/commercial-studio-bundle.zip)** · **[Get one complete skill](https://github.com/MrsHorrid/commercial-studio/releases/download/v4.0.0/commercial-studio.zip)** · **[Open the offline brief builder](https://github.com/MrsHorrid/commercial-studio/releases/download/v4.0.0/Studio-Brief.html)**

[![The sleeper ticket, headlight, cabin, crossing and sunrise from Nightjar](media/nightjar.webp)](https://github.com/MrsHorrid/commercial-studio/releases/download/v4.0.0/Nightjar-B.mp4)

**[Watch Nightjar · 18 s](https://github.com/MrsHorrid/commercial-studio/releases/download/v4.0.0/Nightjar-B.mp4)** · **[Compare the two cuts](https://github.com/MrsHorrid/commercial-studio/releases/download/v4.0.0/Nightjar.zip)** · **[Try two models offline](https://github.com/MrsHorrid/commercial-studio/releases/download/v4.0.0/Nightjar-Lab.html)** · [Rebuild in Blender and After Effects](examples/nightjar/README.md)

The same eight shots can sell a route or a night off. In one cut a ticket opens the film. In the other a deadline comes first. The hole in a ticket becomes a headlight. The music falls away when the lamp goes out. See [what changed between renders](skills/commercial-studio/edit/casebook.md), including the bad join and the washed-out sky.

To try it yourself, extract the comparison and open `Compare.html`. Watch both with sound, then switch at the same playhead with **1** and **2**. Choose your version before opening the director’s notes.

## Choose a starting point

| You have | Start here |
| --- | --- |
| A mix of models and editors | [The offline kit](https://github.com/MrsHorrid/commercial-studio/releases/download/v4.0.0/Commercial-Studio-4.zip) includes the eight folders, standalone prompt, brief builder, example films and two editing exercises. Extract it and start at `START-HERE.md`. |
| An agent that reads skill folders | Extract [the bundle](https://github.com/MrsHorrid/commercial-studio/releases/download/v4.0.0/commercial-studio-bundle.zip) into the host's skills directory. Keep the eight sibling folders intact. Choose `commercial-studio` for the full job or one of the seven specialists below. |
| A host that accepts one skill ZIP | Use [commercial-studio.zip](https://github.com/MrsHorrid/commercial-studio/releases/download/v4.0.0/commercial-studio.zip). The lead contains all the lessons and helpers. You can also choose a single specialist ZIP. |
| A chat that accepts pasted instructions | Download [Studio-Brief.html](https://github.com/MrsHorrid/commercial-studio/releases/download/v4.0.0/Studio-Brief.html), open locally and try the example. Choose Pitch, Produce or Review and either the whole film or one department. Copy the prompt or save Markdown. The page works offline. |
| Plain text only | Paste [Commercial-Studio.md](Commercial-Studio.md) with your brief. Ask for a timed plan and a handoff for any tools the model cannot use. |

For a project install, extract into your host's skill directory so the path ends in `commercial-studio/SKILL.md` or `studio-blender/SKILL.md`. Check the host's instructions for [Codex](https://learn.chatgpt.com/docs/build-skills), [Claude Code](https://code.claude.com/docs/en/skills) or [Gemini CLI](https://geminicli.com/docs/cli/skills/). Save any local edits before upgrading. Ask the host to rediscover the skills or start a new session. The [source folder](skills/commercial-studio/SKILL.md) is the complete lead. The release ZIPs assemble the independent specialists from that shared source.

## Give it a real decision

> Use $commercial-studio to make a 20-second vertical film from my microphone roll and workshop clips. Pick the strongest take. Show the latch catching just once, then let us hear it. Use After Effects for the edit. Test a Blender close-up only if the latch is too small on a phone. Keep the material local. Deliver the MP4 and an editable project.

For a **pitch**, ask for the decisive image, timed treatment and a cheaper test. For a **review**, supply the actual cut and ask where it first loses you. A review stops with a verdict. **Produce** asks the editor to make and check the work it has tools and permission to perform.

## Seven specialists

The ZIP links below work independently. Download only the role you want if the host has limited context.

| Skill | What to ask for | Lesson |
| --- | --- | --- |
| [studio-editing](https://github.com/MrsHorrid/commercial-studio/releases/download/v4.0.0/studio-editing.zip) | Direct the feeling and pace of the whole film. Choose what should move, what to hold back and how to connect the sources. | [Creative editing](skills/commercial-studio/edit/lesson.md) |
| [studio-direction](https://github.com/MrsHorrid/commercial-studio/releases/download/v4.0.0/studio-direction.zip) | Turn an idea into timed shots. Track a landmark across the cut and find collisions between moving titles. | [Direction](skills/commercial-studio/direct/lesson.md) |
| [studio-sourcing](https://github.com/MrsHorrid/commercial-studio/releases/download/v4.0.0/studio-sourcing.zip) | Trace a clip to its original source. Check context and credits. Audition the vertical crop and prepare a select with spare frames. | [Footage research](skills/commercial-studio/sources/lesson.md) |
| [studio-audio](https://github.com/MrsHorrid/commercial-studio/releases/download/v4.0.0/studio-audio.zip) | Find the clean reading inside a roll of false starts. Print aligned stems, cue times and a caption draft. | [Dialogue and sound](skills/commercial-studio/audio/lesson.md) |
| [studio-blender](https://github.com/MrsHorrid/commercial-studio/releases/download/v4.0.0/studio-blender.zip) | Stage an object, set the lens and light, test travel, mark the visible contact and render an editable scene. | [Blender workshop](skills/commercial-studio/blender/lesson.md) |
| [studio-after-effects](https://github.com/MrsHorrid/commercial-studio/releases/download/v4.0.0/studio-after-effects.zip) | Build a native timeline from a shot plan. Keep plates, titles and audio editable. Check multilingual type. | [Assembly](skills/commercial-studio/after-effects/lesson.md) |
| [studio-review](https://github.com/MrsHorrid/commercial-studio/releases/download/v4.0.0/studio-review.zip) | Compare cuts at their own timestamps. Diagnose sync, missing picture and readability. Check the exported copy. | [Review and delivery](skills/commercial-studio/review/lesson.md) |

## Keep a smaller model on one step

The optional [coach](skills/commercial-studio/references/coach.md) runs locally with Python 3.10+. It chooses the next step from the brief and the departments you name. It remembers what the editor observed, which decision followed and which files supported it. It flags changed files. A recorded decision is still subject to inspection.

```sh
cd skills/commercial-studio
python -B -X utf8 scripts/coach.py start ../Cut-01 --brief "20 seconds, one real click, private" --use sources,voice,blender,ae
python -B -X utf8 scripts/coach.py next ../Cut-01
python -B -X utf8 scripts/coach.py prompt ../Cut-01 --out current-step.md
```

Use a separate job folder outside the installation. Carry out the printed assignment, then use `log` with what you observed and decided. Use `--file` for work you made, `--defer` for a real blocker and `reopen` to revise a decision. To continue with a different model, pass only the next assignment and the permitted files. Check the note for private details first.

## Compare two models

**Using two chat models?** Download [the edit lab](https://github.com/MrsHorrid/commercial-studio/releases/download/v4.0.0/Nightjar-Lab.html) and open it locally. It includes the picture and sound. No setup or API key.

1. Choose **Copy assignment**. Give each model the same text. Choose **Save frame sheet** to give both the same 64 images, too.
2. Paste one JSON response into A and the other into B. Press **Load cut** for each. The lab checks the source names, trims, sound placements and total duration. It plays the actual choices.
3. Listen and watch before looking at the model names. Switch with **1** and **2**. Save each JSON file to keep it. The page uses 270 × 480 previews. The practice pack can turn each list into a 450 × 800 MP4.

**Using two editors with media tools?** Give each editor just the [Nightjar practice pack](https://github.com/MrsHorrid/commercial-studio/releases/download/v4.0.0/Nightjar-Rushes.zip). It contains the same 12-second brief, eight silent clips, twelve sound selects and a small local renderer. Let the editors choose order, trims, omissions and sound. If a model cannot render, it can return a JSON edit list that you can play with the same tool. Hide the model names and compare where you felt the change. The [rehearsal guide](skills/commercial-studio/edit/rehearsal.md) explains the comparison and how to use your own material.

**Check technical decisions separately.** Give two fresh sessions the same [KITE exercise](https://github.com/MrsHorrid/commercial-studio/releases/download/v4.0.0/KITE-Drill.zip). Each gets a silent test panel, three audio takes and a five-second vertical editing brief. Collect the declared decisions and the exported cut separately. The [comparison guide](skills/commercial-studio/references/trial.md) checks which light changed, cue placement, take, crop and evidence. It also shows how to inspect the actual MP4. Judge clarity and pacing by watching both without model names.

## Learn by changing a cut

[![Five stills from The Last Note. A tape reel turns, the first take cuts short, a paper waveform tears, a play switch clicks and the second take rings out.](media/last-note.webp)](https://github.com/MrsHorrid/commercial-studio/releases/download/v4.0.0/The-Last-Note.mp4)

**[Play The Last Note with sound · 14.28 s](https://github.com/MrsHorrid/commercial-studio/releases/download/v4.0.0/The-Last-Note.mp4)** · [Rebuild the film](skills/commercial-studio/references/lab.md) · [Read the production sequence](skills/commercial-studio/references/run.md)

In **The Last Note**, the same four notes end two different ways. The paper carries the actual waveform of each take. The tear driver begins dropping the lower half at Blender frame 52. A paper bridge is still visible at 54. At 55 the halves are apart. The snap therefore lands on master frame 235, with the shot starting at 181 and the first included Blender label at 1. Try moving that sound three frames early, then watch both versions.

The [exercise](skills/commercial-studio/references/lab.md) builds the source recording and score locally, models two practical shots in Blender and authors nine native After Effects sequences. No paid generation is needed. For a three-second test that requires no footage, compile [first-cut.json](skills/commercial-studio/after-effects/first-cut.json) with the [assembly instructions](skills/commercial-studio/after-effects/lesson.md).

[![Sunfold moves from a dial to a sunset.](media/sunfold.webp)](https://github.com/MrsHorrid/commercial-studio/releases/download/v3.0.0/Sunfold.mp4)

[Watch Sunfold](https://github.com/MrsHorrid/commercial-studio/releases/download/v3.0.0/Sunfold.mp4) · [Rebuild the original After Effects example](skills/commercial-studio/after-effects/recipes.md) · [Read the 37-second production case](skills/commercial-studio/references/on-set.md)

The [reference library](skills/commercial-studio/references/library.md), [shoot and casting guide](skills/commercial-studio/references/shoot.md), [camera exercise](skills/commercial-studio/camera/guide.md), [editing tools](skills/commercial-studio/references/workflow.md) and [comparison desk](skills/commercial-studio/references/review.md) remain available.

## Tools and limits

Reading and planning need no installation. Media helpers use Python 3.10+, NumPy, Pillow 10.1+, FFmpeg and ffprobe. The examples use libx264, AAC and ProRes. Use the editor and fonts the job requires. The original films were built with Blender 5.2 and After Effects 2026. Rebuilding Nightjar’s score also uses SciPy. See the [build and test guide](tools/README.md) for optional dependencies and checks.

Model judgment, access to tools and viewing capability vary. The instructions cannot give a chat model a local renderer, licensed material or provider credentials. The local helpers do not call generation services. Agree on permission and budget separately. Keep client media and job records out of public examples.

[Release files and checksums](https://github.com/MrsHorrid/commercial-studio/releases/tag/v4.0.0) · [Build the ZIPs](tools/README.md)

## Credits and license

Created by **MrsHorrid**. The original code, written materials and examples including Nightjar, KITE, The Last Note and Sunfold are available under the [MIT license](LICENSE). Retain the copyright and permission notice with copies and substantial portions.

The original [reference commercial and study thread by @beegnyc](https://x.com/beegnyc/status/2134363157141582132) inspired the editing study. The [study index](skills/commercial-studio/assets/techniques.json) links to the creators’ work and identifies the scope of each observation. Third-party footage, voices, fonts, logos, services and linked works remain with their respective owners. No affiliation or endorsement is implied.
