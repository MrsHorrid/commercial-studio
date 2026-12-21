# Direct the soundtrack

## Score the decisions before the polish

Before locking picture, try two musical approaches on the same rough timing. Vary the idea, such as a dry mechanical rhythm versus one suspended chord with a late melody. Keep the decision moment, mix level and duration comparable. Record the real cue, source rights and emotional effect. Listen for a foreground event that can carry each turn on its own. Leave room for syncopation, offbeats and holds. Avoid mechanically changing shots on every downbeat.

Mark the moment of curiosity, the first product evidence, the largest accent and the release. Run one pass where the narrator stops after the premise and another with the minimum line restoring any missing information. Ask a listener what changed. If the music and the hero shot glorify a prop, move the musical arrival onto a demonstrated product consequence or change the story. Inspect the **complete mix** for a planned pause. A muted score can leave loud effects or speech in that space.

## Blind audition

Choose one demanding turn. For example, direct a speaker to catch a colleague making a mistake, then try the same words as an amused private discovery. Capture distinct intentions or voices within the authorized scope. Two similar outputs from one prompt do not settle casting. Once authorized sources exist, compare them at matched levels. For a music trial, pick the same structural passage and substitute a question about the arrangement.

```powershell
python -B audio/audition.py C:/Jobs/Film/one.wav C:/Jobs/Film/two.wav C:/Jobs/Film/hear.html --a 1 7.5 --b 0 6.1 --question "Which read sounds like a real interruption?"
```

The local page shuffles two excerpts when built. It waits for both endings, a choice and a reason before showing identities. Too close and neither are valid results. Paste the outcome into the relevant review entry. The page does not store notes after closing. Source names and paths remain in the HTML, so use it for internal review. It links to audio, and moving files breaks those links. Open the HTML in a current desktop browser. Check actual playback since browser seek precision and gain control vary.

The tool measures the requested windows with FFmpeg EBU R128, treating mono as dual mono. It only attenuates, matching the quieter integrated level or −16 LUFS, whichever is lower. Measurements require audible 0.4–300 second excerpts and timed mono or stereo streams. Use sustained context for transients. A single click is best compared inside an equal-duration surrounding passage. Confirm consonants and perceived loudness against picture before choosing.

## Local sound library

Keep a small index of actual recordings, stems and commissioned sounds. Mark whether a cue was recorded, generated or synthesized. Categorize room tone, mechanical action, movement, contact, environmental texture and release by what the listener can recognize. Prefer a new recording of the real mechanism when it is distinctive and available. Check every license for the intended use. An index entry alone grants no rights.

```json
{"kind":"sound","key":"door-close-03","source":"Field recorder, take 3","file":"audio/door.wav","moment":"Latch clicks after the soft close","family":"mechanism","start":1.2,"end":2.9,"rights":"Check the release for this location before use.","tags":["door","dry"],"use":"Latch on screen","risk":"Late click implies a second closure.","test":"Check the latch point with the preceding footstep."}
```

```powershell
python -B scripts/library.py --add C:/Jobs/Film/sounds.json --root C:/Jobs/Film --out C:/Jobs/Film/shelf.json
python -B scripts/library.py --book C:/Jobs/Film/shelf.json --kind sound --root C:/Jobs/Film latch
```

Give start and end in seconds within each original file. With `--root`, the tool verifies timing, checks that each asset stays within that folder and fingerprints the content. Store the returned book to detect replacements. Recheck rights, recording quality and perspective each time.

Start by listing what someone must hear to understand the ad with their eyes shut. List separately what the picture already explains. Cut any sentence from the script that does nothing beyond reading the screen aloud. Keep a sentence that changes the meaning of a familiar image or makes a visual demonstration accessible.

## Direct a performance

1. Mark each line with a listener, the speaker's intention, its one stressed word and a point to breathe. Record the line that names the product in ordinary speech. Check brand spelling against pronunciation and write a phonetic version only for the voice input. Preserve the approved spelling in titles.
2. For offline planning, describe the listener, tone and landing word in writing. Leave the voice identity open. For approved ElevenLabs production, use the available text-to-speech integration and its voice catalogue. Compare a short audition of the hardest pivot before committing a whole script. For example, a speaker who just discovered the answer might soften the first word, pause before the verb and land the last word firmly. Direct a concrete change the model supports and listen for spoken directions. Give a cost estimate before charged work when required. Keep the job ID so a slow response can be checked without starting another generation.
3. Audition takes blind at matched perceived volume against the same music excerpt. Reject clipped consonants, an implausible emotional turn or a pace that forces the viewer to read and listen to different claims. A quiet take can feel closer than a loud one. Use the most credible read, preserving its internal timing. Keep the raw take, edit copy, settings and selected time ranges together.
4. Mark the reveal. Play it once with the explanatory line and once with that line removed. Give the music, mechanism or room a chance to answer the setup. If a listener loses the product's role, restore the shortest explanatory phrase at the action that proves it.

For a complete short score, see [Sunfold](sunfold.py) and the [timing notes](../after-effects/recipes.md#add-sound). The example uses synthesized instruments and foley without a spoken performance.

## Stage music and effects

Write each turn as **event → foreground sound → release**. For example, a press slows → an irregular roller tick takes over from the drums → the tick stops on the last sheet. Let the silent interval end with the next action. Reuse the tick as the first note of a new musical phrase only if the two sounds belong to the same idea.

- **Music.** Audition the entrance, a sparse bridge and the payoff at matched loudness. Change arrangement, register or pulse at the reveal before trying extra gain. Preserve reverb tails across an edit unless the abrupt cutoff has a clear purpose. Keep the source, rights and modifications with the project.
- **Contact.** Mark visible contact frame by frame. At frame 1230 and 30 fps, the first sample of that frame is 1,968,000 at 48 kHz on a zero-start timeline. Sync the attack to contact. Let a separate sweep lead if it represents approach. Judge sync at speed through the cut, then in isolation. Avoid triggering the same impact again on a second angle.
- **Masking.** In a dense passage identify the exact syllable or product sound that disappears. Mute one competing part, move it into a gap or automate a brief dip in that part. Compare equal-loudness passes. If the consonant still disappears on a phone, try a simpler arrangement before adding processing.
- **Mono.** Compare stereo to (L + R) / 2 at a comfortable level. If an important voice or transient thins, solo its source, check time offset, polarity and widening, then test the repaired mix. Preserve the stereo shape elsewhere. Listen to the actual delivery encode at quiet level, with eyes closed, and again against picture. Record any listening conditions you could not check.

## Inspect existing files

Only pass `--split` when you also give `--voice` an isolated recording. Use `--cue` to check an effect, music attack or other event without voice.

Use Python 3.10+, NumPy, FFmpeg with the ebur128 filter and ffprobe on PATH. These commands run from this folder. Replace filenames and seconds with the actual sources and events. The tool decodes the first audio track in memory, writes no media, and refuses to overwrite JSON. Omit `--out` to print the report.

```text
python -B inspect_audio.py spot.mp4 --voice Voice.wav --music Score.wav --effects Foley.wav --split 19 --split 41 --cue 5.2 --cue 41 --out spot-audio.json
python -B inspect_audio.py reference.mp4 --cue 41 --out reference-audio.json
python -B test_inspect_audio.py -v
```

Use local, continuous mono or stereo material up to five minutes. Supply equal-length, zero-start stems with silence retained. The tool checks duration and reported stream start. Check internal alignment yourself using a known shared event. Verify that the stem gains and pan law reflect the master before comparing levels. Separate mono prints are treated as centered at unity gain in each channel for the music plus effects comparison.

| Evidence | How to use it |
| --- | --- |
| `tracks.mix` | FFmpeg integrated LUFS, loudness range in LU and true peak in dBTP. Use the actual delivery specs. A null value means a gate floor or unavailable finite reading. Other levels are sample-based, with a −120 dBFS calculation floor. |
| `quiet_mix_s` | Listen inside runs of at least 200 ms where every 10 ms block of the mix falls below −48 dBFS RMS across channels. Quiet room tone may qualify. |
| `voice_activity` | Available with an isolated voice stem only. Blocks at or above −40 dBFS are joined across gaps up to 180 ms. Spans under 80 ms are dropped. `above_gate_s` counts the raw blocks. `occupied_s` includes the bridged pauses. Breaths and reverb can count, whispering can disappear. Try `--voice-gate -45` and `--voice-gate -35` to check sensitivity. Use the spans as listening cues. |
| `cue_candidates` | The highest RMS 10 ms block per track within approximately 350 ms either side of the cue. A negative offset leads picture. Identify the actual attack by ear. `until_voice_ms` measures time until the next estimated phrase, zero during a phrase and null after the last one. |
| `listen_for_masking` | Up to five 250 ms windows, separated by at least one second, with the smallest voice margin over summed music and effects. Only compares windows with voice at least −30 dBFS and bed at least −48 dBFS. A weak syllable or half-empty window can trigger this. Verify audibility before making changes. |
| `mono_loss_over_6db_s` | Stereo passages at least 100 ms long where the mix or a stem folds down more than 6 dB below its channel-averaged RMS. Listen for lost detail even with a clean result. |
| `mix_minus_stems_rms_dbfs` | RMS of the residual after subtracting three channel-matched stems. Large residuals can come from timing, channel gain or bus processing. Lossy delivery alone can leave an audible difference. |

Intervals are measured from zero in seconds, ending just before the second value. Analysis omits any incomplete final 10 ms block. A stereo master alone cannot establish who spoke when, whether a particular instrument masked dialogue or which effect caused a transient. A report is a listening schedule. Record a decision and its evidence for each consequential change.
