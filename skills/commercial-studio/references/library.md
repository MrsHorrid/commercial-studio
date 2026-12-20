# Reference library and transfer exercises

## Study, decide, transfer

Before planning a reference-led job, find a relevant prior lesson. Retain the mechanism only if its job matches this brief. Review each source on its own terms, then map **intent, evidence, eye position, motion, foreground sound, change of meaning and competing explanation** to the relevant timestamps. Distinguish what is in the picture from a creator's commentary. Test the move on the new subject against the simplest credible control. Capture what failed as well as what survived.

From the skill folder, these commands run locally. Python 3.10+, NumPy, FFmpeg and ffprobe are needed for study. Use an existing job folder and fresh paths. Omit `--top` unless a 16:9 ad occupies the top of a recording.

```powershell
python -B scripts/library.py "match cut"
python -B scripts/study.py C:/Jobs/Film/source.mp4 --top --out C:/Jobs/Film/map.json --sheet C:/Jobs/Film/frames.html --frames 30 75 142
```

Study reads short movies up to five minutes. It ranks frame differences from 64 × 36 grayscale proxies, spaces selected peaks by at least roughly 250 ms, and lists intervals of low change. The nearest loud 10 ms window can be a vowel, an impact or a sustained note. Quiet spans use at least 200 ms under −48 dBFS on a mono fold-down. Rises compare the next 30 ms to the preceding 100 ms. These are viewing cues. A moving camera can outrank a cut and a soft dissolve can disappear. Review on either side and in stereo. Seconds assume average fps. Verify timebase and any rotation metadata independently. The optional sheet samples the exact zero-based frames in display order from a normally oriented file. Inspect it in color, grayscale and small mode. A frame sheet cannot stand in for continuous playback.

For example, in the GetHookd reference look near the 40-second break, first on the full mix and then with picture. If the score for a new film rests while a line continues, describe it as a music break. Only a listening pass on the complete mix can say whether the audience hears quiet.

## Reuse a verified decision

[Cases](../assets/cases.json) are searchable with AND terms. Keep future lessons in project files or a user-designated shared folder. When a project has an existing book, search it with `--book` before creating more material. Never store private preferences or secrets in a shared case. The library is retrieved explicitly. There is no background training or automatic write to user memory.

```powershell
python -B scripts/library.py --add C:/Jobs/Film/one-case.json --out C:/Jobs/Film/book-01.json
python -B scripts/library.py --book C:/Jobs/Film/book-01.json --add C:/Jobs/Film/next-case.json --out C:/Jobs/Film/book-02.json
python -B scripts/library.py --book C:/Jobs/Film/book-02.json --kind lesson camera
```

Use a single entry or list matching the cases. Write a unique key, source and moment, observation, condition for use, risk, test and tags. Observed means the reference was inspected. Tested, kept or rejected also require a real alternative and outcome, including whether it was a paper, motion, sound or viewer test. Do not promote a trial just because it was proposed. Follow [the sound guide](../audio/guide.md#local-sound-library) for sound records and checks. New books contain only the local entries, and are read alongside the bundled cases.

Use each source to answer a production question. Preserve the difference between what was observed, how an artist describes their process and what this team wants to try. The assignments below are original suggestions. Do not imply a studio endorses this workflow.

## How much does one screen have to prove?

In the [GetHookd reference](https://x.com/beegnyc/status/2134363157141582132), the search and speaker overlap around 17.27 seconds. At about 37.10 seconds the question stays in place across changing interfaces. Around 40–41 seconds a quiet passage leads into a billboard and a wider view. In the earlier local study, audio was checked throughout and frames sampled. Its commentary panel describes editorial choices. It does not prove how the ad was made.

**Transfer.** For an itinerary tool, hold the changed departure time fixed across a text, a notification and a station clock. Let a train sound lead into the platform only after the viewer has read the time. Reject the match if differing time zones make it misleading. For a product that performs a physical action, carry the action itself rather than a number.

## When can type carry the story?

[Ordinary Folk’s Gemini project](https://www.ordinaryfolk.co/project/gemini) describes the challenge of conveying product capability with animated text. Their [production process](https://www.ordinaryfolk.co/process) connects script, design, movement and audio planning.

**Transfer.** For a writing tool, keep one paragraph still while the writer changes “maybe” to a committed date. Move only the altered phrase. Compare with a full-screen kinetic headline. On the first play, ask what the customer actually promised and whether the tool or the person made that choice. Keep a literal interface view if the distinction becomes unclear.

## How can a tech film feel physical?

[BUCK’s Asana film](https://buck.co/work/asana-brand-film) treats interface elements and people within a shared collage language. [Their Nothing project](https://www.buck.co/work/nothing-playground) brought organic imagery into a visual system with strict brand geometry and explored multiple options before settling on the film.

**Transfer.** For a work-order app, photograph a real repair tag on a bench. Keep its punched hole in the same place as the status circle in the software. Compare a clean match cut with an elaborate tracked transition. Reject the embellishment if the actual status loses a beat of recognition. In the opposite direction, give live action the rhythmic stops of a mechanical counter and let the digital interface move continuously.

## How should the product change the style?

[BUCK’s Misfits Market case](https://buck.co/work/misfits-market) relates playful photography and animation choices to the specific qualities of its produce. [Ordinary Folk’s Solimar case](https://www.ordinaryfolk.co/project/the-trade-desk-solimar) describes a campaign designed to work across formats and deliverables.

**Transfer.** Pick one attribute of a real product that would disappear in a generic template. Test a macro detail, the full interaction and the smallest crop. A design based on a meaningful flaw, like a repaired seam, should survive a vertical cut and an end card. Test an alternate crop using a real product logo with its required clear space.

## Source boundaries

The professional studio references above are written case descriptions. No claim is made about watching those films end to end. Each entry records the scope of the original study. Where the sound was muted, the lesson describes the instructor’s explanation or a visible timeline. Keep those distinctions when crediting an influence.

[The technique index](../assets/techniques.json) turns the earlier 22 study entries into searchable decisions. The original links preserve any supplied start parameters. Each moment field identifies where the particular observation came from. The proposed tests are applications, not claims that an instructor endorsed them. For each new source save the link, version, time window, access method, sensory coverage, observation, inference, competing explanation, transfer condition and failure case. Use a new subject for the practical test. Record whether the experiment was designed, executed, reviewed or rejected. A source count is never a measure of editing quality.
