# Commercial Studio

Direct, edit and review original commercials with an AI model. Start with a decision the product changes. Build the shot that proves it, then cut the rest of the film around that moment.

**[Download the brief builder](https://github.com/MrsHorrid/commercial-studio/releases/latest/download/Studio-Brief.html)** · **[Get the skill ZIP](https://github.com/MrsHorrid/commercial-studio/releases/latest/download/commercial-studio.zip)** · **[Read the standalone prompt](Commercial-Studio.md)**

[![A photographer changes a noon shoot to 18:42. A red point on the dial opens onto a sunset over the mountains.](media/sunfold.webp)](https://github.com/MrsHorrid/commercial-studio/releases/download/v3.0.0/Sunfold.mp4)

[Watch Sunfold with sound](https://github.com/MrsHorrid/commercial-studio/releases/download/v3.0.0/Sunfold.mp4) · [Rebuild it in After Effects](skills/commercial-studio/after-effects/recipes.md) · [Read the 37-second production case](skills/commercial-studio/references/on-set.md)

## Try it in a chat

1. Save [Studio-Brief.html](https://github.com/MrsHorrid/commercial-studio/releases/latest/download/Studio-Brief.html) and open it in a browser. It works offline.
2. Choose **Pitch**, **Produce** or **Review**. Enter your brief or click **Try an example**.
3. Click **Copy prompt** and paste into your AI chat. Alternatively, save a Markdown file and attach it with your permitted source material.

Prefer plain text? Paste [Commercial-Studio.md](Commercial-Studio.md) into a chat with your brief. A text-only model can give you a treatment, timed script, shot instructions and a production handoff. Rendering, provider access and playback require tools in that session.

> Pitch a 15-second silent vertical ad for a sewing app. A shopper saved a photo of a fabric scrap at home and now has to choose buttons in a shop. The app can retrieve that photo. There’s no verified color matching. Give me the first image, the decision, the final action and one cut worth testing.

## Install the full skill

With Node.js and the [skills CLI](https://github.com/vercel-labs/skills), run this in your project.

```sh
npx skills add MrsHorrid/commercial-studio --skill commercial-studio
```

Or download [commercial-studio.zip](https://github.com/MrsHorrid/commercial-studio/releases/latest/download/commercial-studio.zip). It contains a single [Agent Skills](https://agentskills.io/specification) folder. Keep its scripts, examples and references together.

| Host | Project setup |
| --- | --- |
| [Codex](https://learn.chatgpt.com/docs/build-skills) | Extract to `.agents/skills/commercial-studio/SKILL.md`. Ask for `$commercial-studio`. |
| [Claude Code](https://code.claude.com/docs/en/skills) | Extract to `.claude/skills/commercial-studio/SKILL.md`. Invoke `/commercial-studio`. |
| [Gemini CLI](https://geminicli.com/docs/cli/skills/) | Extract to `.gemini/skills/commercial-studio/SKILL.md`. Describe the commercial you want to make or review. |
| [Claude with custom skills](https://support.claude.com/en/articles/12512180-use-skills-in-claude) | Use the skill ZIP as the upload where available. The full repository archive has a different layout. |
| Other chat models | Use the standalone guide or brief builder. No install is required. |

If you already have a copy of the skill, preserve local changes before updating. Start a fresh session or refresh skill discovery as appropriate for your host.

## Give it a real editing decision

**Pitch** — “Show me two ways the app could change the ending. Choose one and give me the rough cut in seconds. Stay at the pitch stage.”

**Produce** — “Use the supplied demo to make a 30-second film. Keep the edit in After Effects. Use Kling for the difficult action and ElevenLabs for a quiet, conversational performance. Get a quote before any paid generation. Leave the product result readable on a phone.”

**Review** — “Compare these cuts at their own timestamps. Which one sells the change on mute? What does the sound add? Give me a verdict and the first change you would test. Leave the files alone.”

## What comes with it

| Part | What you can do |
| --- | --- |
| [Direction](skills/commercial-studio/references/direction.md) | Check what a product can prove. Take the demonstration away and see whether the ending still makes sense. |
| [Reference library](skills/commercial-studio/references/library.md) | Search 22 tutorial and film studies and 12 editing cases by intent, risk and the test to run next. |
| [Shoot and performance](skills/commercial-studio/references/shoot.md) | Direct action, lens, light, continuity, handles, voice delivery and musical changes. |
| [After Effects tools](skills/commercial-studio/after-effects/guide.md) | Match moving landmarks, place cameras, hold and release a frame, track an aperture, audit a comp and import review markers. |
| [Camera](skills/commercial-studio/camera/guide.md) and [sound](skills/commercial-studio/audio/guide.md) | Solve a camera move, audition takes at matched loudness and measure the mix. |
| [Review desk](skills/commercial-studio/references/workflow.md) | Compare two edits at their own speeds, keep timecoded notes and move feedback into the timeline. |
| [Delivery](skills/commercial-studio/references/delivery.md) | Decode an MP4, catch missing picture or sound, review suspicious holds and build a portable player with captions. |
| [Handoff](skills/commercial-studio/references/handoff.md) | Move the current cut or plan to a model with different tools without losing decisions or overstating what was done. |

## Rebuild the example

**Sunfold** is a fictional app for photographers. All four compositions, 71 layers and 14 live text layers are created by [Sunfold.jsx](skills/commercial-studio/after-effects/Sunfold.jsx). Run it with **File → Scripts → Run Script File** in After Effects 23 or newer. The [sound generator](skills/commercial-studio/audio/sunfold.py) makes the synchronized 48 kHz stereo track locally. The red point on the dial and the sun share the same position at the handoff. Try cutting straight to the view and decide which version makes the time choice clearer.

No subscription, API key or generated footage is needed for the writing guide. The bundled helpers do not contact generation providers. You supply the editor, fonts, media, service connections and permissions required by a particular job. No account access or credit allowance travels with the skill.

### Local tools

Use Python 3.10+ for the planning commands. For media analysis and tests, install NumPy and put FFmpeg and ffprobe on PATH. The fixtures use an FFmpeg build with libx264 and AAC. Node.js 18+ runs the motion checks. Adobe After Effects and Blender are only needed for their native workflows.

```sh
cd skills/commercial-studio
python -B scripts/studio.py check assets/pitch.json --through concept --strict
python -B scripts/library.py "match cut"
python -B scripts/library.py "sunfold"
```

[Build and test the ZIP](tools/README.md) · [Latest release and checksums](https://github.com/MrsHorrid/commercial-studio/releases/latest)

## Credits and license

Created by **MrsHorrid**. The original code, written materials and Sunfold example are available under the [MIT license](LICENSE). Keep the copyright and permission notice with copies and substantial portions.

The original [reference commercial and study thread by @beegnyc](https://x.com/beegnyc/status/2134363157141582132) inspired the editing study. The [study index](skills/commercial-studio/assets/techniques.json) links to the creators’ work and identifies the scope of each observation. Third-party footage, voices, fonts, logos, services and linked works remain with their respective owners. No affiliation or endorsement is implied.
