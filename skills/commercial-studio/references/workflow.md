# From brief to review desk

Use [the production record](production.md) for the full studio workflow. The basic example below is a timing sheet. The two review modes share the same file format.

## Compare different films by purpose

Run `python -B scripts/studio.py compare C:/Jobs/Film/story.json C:/Jobs/Film/screen.html` after setting [the two clocks and paired excerpts](production.md#compare-moments). The page plays the original files at normal speed. The first source to finish holds its last frame. Its soundtrack ends too. Play each full film alone before making a side-by-side judgment. Use the soundtrack selector, loop a passage, or step along the longer clock. Switch to a solo view to step through that film's precise frame interval. Browser seeking remains approximate.

Open the page with `#first-a` or `#first-b` for a neutral solo viewing before any notes appear. This hides the visible critique, not the brand inside a video. For truly blind tests supply a clean file without the embedded plan. Keep notes local. Export before closing. To send paired notes to the appropriate AE timeline, run the following commands with the original source names. The converter checks revision, excerpt map, times and clock. A note on one angle stays on that angle.

```powershell
python -B scripts/markers.py C:/Jobs/Film/story.json C:/Jobs/Film/changes.tsv --notes C:/Jobs/Film/Screening-notes.json --side b
python -B scripts/markers.py C:/Jobs/Film/story.json C:/Jobs/Film/reference.tsv --notes C:/Jobs/Film/Screening-notes.json --side a
```

## Plan the timeline

Run these commands from the commercial-studio skill directory with Python 3.10+. All generated output paths must be new. Keep each job in its own writable folder. Here the project folder is C:\Jobs\Film and already exists.

```powershell
python -B scripts/studio.py init C:\Jobs\Film\story.json --title "Late checkout" --fps 30 --seconds 15
```

Fill in viewer, promise and the beat fields before checking the draft. Use short labels and plain words. Each beat is one change a viewer notices. A beat may span several technical cuts. For a shot list, use one row per shot. An intentional pause gets a row too.

```json
{
  "title": "Late checkout", "version": "v01",
  "viewer": "A traveler with a late flight.",
  "promise": "Request an extra hour without calling reception.",
  "fps": 30, "frames": 150,
  "a": {"name": "First cut"}, "b": {"name": "Shorter cut"},
  "sources": {"phone": "Illustrative schema only. Replace with inspected footage before tagging any row as recorded."},
  "beats": [
    {"start": 0, "end": 90, "name": "Send request", "role": "demo",
     "picture": "At 11 am, press Request one more hour.",
     "sound": "Quiet room. Thumb lands at the clock tick.",
     "landing": 41, "attack": 41, "sync": "contact",
     "basis": "planned", "shows": ["receipt"], "decision": "test",
     "test": "Can we see a real receipt for this request?"},
    {"start": 90, "end": 150, "name": "Receipt", "role": "payoff",
     "picture": "The request is pending. The traveler puts down the phone.",
     "sound": "The room tone returns.", "settled": 100, "read": 40,
     "basis": "planned", "needs": ["receipt"], "decision": "open",
     "test": "Does the message distinguish a request from approval?"}
  ]
}
```

The example deliberately flags an unmet dependency. Any planned beat declaring what it shows is also flagged until verified. Only after inspecting an actual receipt should the appropriate preceding row use `basis: recorded` with a real `source` key. If the receipt is first shown in the payoff itself, identify it as proof there and place any reliance on it in the next beat.

## Field conventions

- Zero-based `start` is included. `end` is the first excluded frame. Cover [0, frames) once, in order. An intentional overlap goes inside a transition beat. Set `fps` to an integer or a fraction string such as `"30000/1001"`. Frame numbers are authoritative. The desk shows nominal non-drop timecode.
- `role` can be hook, problem, demo, turn, bridge, hold, payoff or action. `decision` can be open, keep, test or revise. The desk uses `note` for the diagnosis, `ref` for the reference observation and `change` for the proposed alternative. `test` names a specific decision question. The CSV also carries `voice`, `join` and `owner`.
- `basis` is recorded, illustration, pending or planned. A recorded row must point to a named source. `shows` labels observable facts and `needs` refers to earlier recorded labels with exact spelling. A source description alone guarantees nothing. Verify identity and continuity yourself. Keep a separate list of commercial claims and permissions.
- Optional `settled` is an absolute frame. `read` is a trial duration in whole frames, set from a real read or explicitly named experiment. The checker compares that duration to the available hold. Use `landing` for a picture event. Optional `attack` and `sync` go together. Choose contact, lead, tail or free. An offset can be intentional.
- Set each angle’s `file` to a path relative to the JSON, using forward slashes. No links, credentials or percent encoding. Leave it out to load manually in a local browser. Default `crop` is fit. Use `"crop":"top"` only for a vertical comparison with the actual 16:9 film along the top. The optional top-level `"stems":{"vo":"Voice.wav","score":"Score.wav","fx":"Effects.wav"}` names separate synchronized recordings of B with exactly the same start and duration.
- For synchronized playback use matching zero-start CFR video files in a browser-supported format. For unequal stories use `compare` and pair moments by purpose. The reference can have its own duration and rate.

## Commands

```powershell
python -B scripts/studio.py check C:\Jobs\Film\story.json
python -B scripts/studio.py check C:\Jobs\Film\story.json --strict --media
python -B scripts/studio.py csv C:\Jobs\Film\story.json C:\Jobs\Film\shots.csv
python -B scripts/studio.py desk C:\Jobs\Film\story.json C:\Jobs\Film\review.html
```

`--media` calls ffprobe on the named candidate and any benchmark, checking decoded frame counts and timestamps against each declared cadence to within one clock tick or one tenth of a frame, whichever is smaller. Without it the checker needs no media. Invalid structure exits 1. `--strict` exits 2 for open questions. A review page can be built with flags. Resolve consequential flags or explicitly document the judgment.

The HTML file contains the plan and relative links to local footage. It plays in a desktop browser without a server. Place media on the same drive as the page. Keep private paths, review quotes and unreleased material local. The interface can hide critique, solo the B voice, audition its score with effects, play a beat on repeat or pin notes to frames. Notes stay in memory until exported. Load the same project revision before importing notes. Stem playback across browser media elements is approximate. The score may already contain dialogue ducking. Verify sync in the master sequence.

## Send notes to After Effects

For the original beat questions use the first command. To bring in pinned notes choose **Export notes** on the desk and use the second command. Both examples expect a new output path.

```powershell
python -B scripts/markers.py C:\Jobs\Film\story.json C:\Jobs\Film\beats.tsv
python -B scripts/markers.py C:\Jobs\Film\story.json C:\Jobs\Film\notes.tsv --notes C:\Jobs\Film\Review-notes.json
```

The converter checks the revision and timebase and groups notes on the same frame. Labels identify reference audio (a), alternate mix (b), music plus effects (bed), voice (solo) or silent viewing (mute). Check source names manually, particularly if a reviewer swapped media. The sheet is UTF-8 text. Keep it out of spreadsheets to preserve the tabs and character encoding. Run [Review Markers.jsx](../after-effects/Review%20Markers.jsx) as described in [the AE guide](../after-effects/guide.md#jump-from-the-review-desk-to-the-timeline).

## Editorial handoff

In Premiere or a comparable NLE, keep a clean selection sequence, choose a master edit rate, and hand off only the shots requiring motion work. Supply source handles, incoming and outgoing reference frames, alpha interpretation, color transform and original audio sync. In AE, keep footage, mattes, type, data, shadows and grade independently replaceable. Link clean native art rather than baking volatile prices, offers or translated copy. Compare each returned shot against its in and out markers in the master. The CSV is a human-readable handoff sheet, not an importable Premiere timeline.

Keep all media and project revisions in the job folder. Do not write over prior masters. Round-trip a short transition before committing the full piece, subject to the user's instructions on rendering. For final handoff, list what is editable, what is pre-rendered, the actual checks performed and any external dependencies.
