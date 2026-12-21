# Watch, compare, repair and deliver

Watch once without counting. Name the promise, where you first lost interest, what felt unearned and what you remember afterward. Separate those observations from timing and file checks.

For a critique, give a verdict and explain what to change. Respect a request to stop before production. For an authorized production, carry out useful repairs and check the new result. Keep the original file. Use [the review guide](../references/review.md) for reference comparison.

## 1. Watch before measuring

Start with the actual viewing copy. Play it at normal speed with sound in its intended shape. Write the first thing you noticed, what changed and why, the decision you remember, and the first moment you lost the thread. Avoid consulting the script until after this pass. If you cannot watch video, report the actual samples you could inspect. Do not call a contact sheet a full viewing.

1. **Mute.** Watch the whole cut. Point to the evidence with no help from narration. Shrink to phone scale and cover the real player controls. Check reading direction, dates, counter values, document text, labels, eyes and hands. Note which phrase you failed to finish.
2. **Sound only.** Listen with the screen away. Mark slates, swallowed starts, clipped final consonants, audible room jumps, doubled audio, unexplained holes, overbearing music and whether the turn is audible. Listen summed to mono. Then listen again in context.
3. **Evidence.** Reopen the original source with the cited passage in context. Check on-screen quote, source label, date, crop, mask, caption and narration together. A correct isolated phrase can still mislead when paired with an unrelated reaction.
4. **Motion.** For each difficult join inspect the last three outgoing and first three incoming frames, then every frame through the full acceleration. Look for a discontinuity hidden by blur, exposed matte corners, highlights drifting onto the next line, pupil and label collisions, floating contact, or a shadow going the wrong way. Watch it again at 1×. Only fix slow-motion artifacts that matter to the actual shot or its integrity.
5. **Payoff.** Compare the first and final images. Verify the last word stays long enough to read once. Check whether the first image makes sense when the short loops. If the demonstration cannot change the decision, fix the premise before tweaking motion.

For a reference use comparable events at their own timestamps. Compare the first understandable image, proof, most expensive transition, performance, sound change and payoff. Name the actual observed difference. Label conclusions based on a still, a transcript, a model review or a real viewer separately. If the reference is inaccessible, give an absolute critique and state that comparison remains unverified.

## 2. Make the revision falsifiable

Use one line per issue. `timestamp | observation | consequence | change | second inspection`. For a close call, keep the same mix and compare two cuts at the same loudness. Test the ambitious join against a direct cut and the elaborate score against a quiet bed. Show a fresh viewer the unprimed version where possible. Ask “What changed?” and “What did you see that made you think so?” Do not supply the desired answer first.

| Actual symptom | First repair | Compare |
| --- | --- | --- |
| A word and a number touch halfway through a move | Reroute the word horizontally, then lift it after the number contracts | Look at every travel frame with the blur turned on |
| Text from the next line is also highlighted | Measure the source ink box after rasterizing. Transform its corners with the same page | First stable frame, last held frame, then intervening zoom |
| Speech has an unexplained jump | Restore handles and compare adjacent takes. Match room and distance before level | Dialogue alone against both original windows |
| The featured face is dark or looking down | Choose a nearby, relevant shot where the gaze is clear. Grade from a neutral reference | Same event, same meaning, original sound |
| The paper label clips only as it enters | Widen the first camera pose, shift the sheet, test the moving corner | Frame 1, maximum roll, start of tear and release |
| The button sounds early | Locate the visible stop and the actual transient inside the sample | With click, muted and slightly delayed |
| A thumbnail looks good but the clip freezes | Decode the file, seek early, middle and end, then try a different native or browser decoder | Check both time progression and changing pixels |

Prioritize factual, rights, privacy, broken-media and intelligibility failures. Then repair the story, timing and composition. Texture and incidental details come last. If a problem persists, choose the simpler proven cut and disclose what was lost.

## 3. Verify the handoff file

For a CFR 25 fps project with a silent picture master and one aligned stereo mix, this is a practical web copy. If the master already contains the correct mix, map its audio directly. Keep its original cadence and color management. The example assumes SDR, square pixels and a properly rendered master. Do not add a second soundtrack by accident.

```sh
ffmpeg -n -v error -i JOB/master.mov -i JOB/Mix.wav -map 0:v:0 -map 1:a:0 -map_metadata -1 -map_chapters -1 -c:v libx264 -crf 15 -pix_fmt yuv420p -movflags +faststart -c:a aac -ar 48000 -b:a 256k JOB/film.mp4
ffprobe -v error -show_entries stream=codec_name,width,height,pix_fmt,r_frame_rate,duration,nb_frames,channels,start_time -of json JOB/film.mp4
ffmpeg -v error -xerror -i JOB/film.mp4 -map 0:v:0 -map 0:a:0 -f null -
python -B scripts/delivery.py JOB/film.mp4 --fps 25 --size 1080x1920 --expect-frames 357 --player JOB/Watch.html --title "The Last Note" --report JOB/checked.json
```

Change dimensions and frame count to the actual job. For timed subtitles add `--srt JOB/captions.srt` when creating the player. For intentionally silent output use the silent option in [delivery instructions](../references/delivery.md) and omit audio maps. Keep the player beside its MP4. Use new file paths. The checker verifies decoded audio, video and timings. Review flagged holds yourself. A deliberate final title can explain low motion.

To compare the same recorded sound in two files, give its source time, expected movie time and duration in seconds. Use Python with NumPy and FFmpeg. For the training exercise run this command.

```sh
python -B review/sync.py JOB/lab/Roll.wav JOB/film.mp4 --pair .20 1.76 .72 --pair 2.20 5.60 .98 --pair 2.20 11.68 .95
```

Check the audio clock first. In an MP4, a full-length decode can hide collapsed audio timestamps during digital silence. The sync and delivery checks compare decoded block times with the sample count on short MP4, M4A, M4V and MOV inputs through the first 301 seconds. If they diverge, inspect the original timeline. For continuous edited sound, print the full aligned mix to PCM, encode from that file and recheck. Preserve intentional gaps. Moving a correct attack to compensate for damaged timestamps can create a second error.

The helper compares short mono windows near each expected position. Positive offset means the sound arrives late. The default search is ±150 ms, with 30 ms as the review threshold. Change `--search` or `--limit` for the job. A fixed shift calls for checking origin and encoder delay. Growing shift calls for checking the cadence and source resampling. Periodic notes, low signal, heavy processing and repeated words can produce multiple plausible peaks. An inconclusive result calls for another distinct anchor. The tool measures audio agreement only. Check visible mouth closure, release or mechanical contact independently.

## 4. Check where it will play

- Reopen the editable project from its delivery folder. Confirm comp size, frame count, missing links, font substitutions, expression errors, native titles versus outline layers, marker positions, edit boundaries and audible stems. Keep dependencies beside the project.
- Play the MP4 in a separate player. For a browser player check the first image changes, displayed width and height, playback time, middle seek, final frame, captions and full screen. A moving time counter with a black screen fails. Decode one actual early, middle and final frame. If playback shows only audio, verify the mapped video stream, decode errors, pixel format and output orientation. Try an 8-bit H.264/AAC copy with fast start, direct MP4 playback and the local canvas player. Distinguish encoded gaps from dropped presentation frames in one player.
- Copy the player, MP4 and accompanying files to a fresh directory. Verify paths are relative. Test a portrait viewport and desktop size. Use a mobile-width test surface rather than assuming a narrow desktop window changed its internal layout.
- Pack only explicitly listed files. Reopen the archive, check CRC, compare filenames and content hashes, and extract into a new folder. A project pointing to an original drive can appear healthy on its creator's machine. Check the linked paths, including packed textures and optional font licenses.
- For a public kit, independently inspect the archive entries, source strings and embedded metadata. Exclude customer footage, voices, signing material, histories, private paths, credentials, unpublished premises and licenses you cannot pass on. Distribution requires its own authorization.

Return the film first. Then provide the project, credits, precise remaining limits and what you actually checked. Never express a self-assessment as blind audience validation.
