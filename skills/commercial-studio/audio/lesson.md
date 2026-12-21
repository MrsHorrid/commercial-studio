# Cut human takes and design the soundtrack

Decide where the listener stands and when that perspective changes. Find the small sound that gives the scene its identity. Give it space even if the music has to give something up.

Start with the recording. Identify the emotion that changes and the picture event that should carry sound. The aim is a performance somebody could have given, with room for the image to speak.

## 1. Inspect what arrived

Keep an untouched original and a short working ID. Probe the file for codec, channels, duration, rate and start time. Check left and right separately before summing. A stereo pair may be two microphones with different delays. A weak mono sum can mean polarity or timing trouble. Pick the clear microphone when appropriate. Listen all the way through, including apparent mistakes, slate and final room tone. Keep user audio local unless the user has authorized a particular upload.

Use Python 3.10+, NumPy and FFmpeg. Commands start from the skill directory. Use a new working directory outside it. For very long recordings prepare a numbered excerpt below 20 minutes for each scan and log its original offset. Plan memory for decoded audio. The builder works on edits up to five minutes.

```sh
ffprobe -v error -show_entries stream=index,codec_name,channels,sample_rate,start_time,duration -of json JOB/Read.wav
python -B audio/selects.py scan JOB/Read.wav JOB/listen.csv --threshold -42 --join .34
ffmpeg -n -v error -i JOB/Read.wav -ss 11.32 -t 5.30 -ar 48000 -c:a pcm_s24le JOB/Check01.wav
```

The CSV finds regions of energy, including coughing and room noise. It does not identify speech or decide which take is right. Lower the threshold when first consonants or sentence tails are outside the candidate marks. For each region write source seconds, exact audible words, alternate, tone, pronunciation, room noise and keep/reject. Listen with handles. Uncheck any apparent sentence that turns out to be an instruction like “insert the clip here.”

## 2. Choose a continuous thought

- Align each attempt with the intended line. Favor intelligibility, correct names, the right emphasis, matching distance and an ending that leads into the next picture. The last attempt may be worse. Listen to the neighboring line before choosing.
- For a stumble, first try a complete alternate sentence. Then try a clause from a performance with matching pitch and mouth distance. Swap one word only if stress and room agree. Cut around a pause, a closed consonant or a room-tone bed. A fade across a plosive can remove the word's first sound.
- Keep the inhale that motivates a turn. Lower a distracting breath instead of chopping every silence. Try 5–12 ms edge ramps outside speech and a 30–100 ms room-tone bridge. Replace an obvious click with clean atmosphere from the same location. Check the repair at 1×, 0.75× and again at 1×.
- For a real quotation compare the selected section with the whole original sentence. Preserve the question it answers, qualifiers and speaker. Keep a contiguous bite. A narrator can hand off halfway through a thought when the source finishes the idea in its original context. Avoid imitating a real person's voice.
- For a requested provider, confirm current use terms, voice permissions and the available budget. Audition a single difficult line containing names and a pause. Compare a restrained read and an active one at the same perceived level. Extend the chosen performance only after checking the exact pronunciation and that the first generation finished. If no permitted generation is available, keep a timed guide or use an authorized recording. See [sound direction](guide.md) for casting and score choices.

## 3. Fit the lines to actual frames

Write the plan beside its own media, using relative paths within that folder. Six seconds at 25 fps is 150 frames. The example is a format illustration. Listen to your file and replace all ranges, words and levels.

```json
{
  "fps": 25, "frames": 150, "ceiling_db": -2,
  "clips": [
    {"file":"Read.wav","track":"Voice","in_s":1.81,"out_s":2.86,"at":2,"db":0.8,"fade_ms":[8,14],"highpass_hz":70, "caption":"Listen.", "caption_end":32},
    {"file":"Read.wav","track":"Voice","in_s":12.12,"out_s":14.42,"at":38,"db":-0.5,"fade_ms":[5,18],"caption":"That last note keeps ringing.", "caption_end":101},
    {"file":"Click.wav","track":"Effects","in_s":0.12,"out_s":0.62,"at":100,"db":-10},
    {"file":"Bed.wav","track":"Music","in_s":0,"out_s":6,"at":0,"db":-12,"fade_ms":[55,350]}
  ],
  "rides":{"Music":[[0,-5],[94,-5],[107,0],[149,-3]]}
}
```

```sh
python -B audio/selects.py build JOB/takes.json JOB/Mix01
```

`in_s` and `out_s` are seconds in the source. `at` and `caption_end` are absolute picture frames, the latter excluded. Use the exact rate with e.g. `"30000/1001"`. The tool computes destination samples from absolute frame indices. At 48 kHz and 25 fps, frame 38 begins at sample 72,960. It prints aligned stereo 24-bit stems named Voice, Archive, Music and Effects for the tracks used, their sum Mix.wav, the edit map cuts.json and optional captions.srt. Listen to all cut points. Render simple gain ramps with `rides`. Shorten a clip or adjust the film length when a clip extends beyond the last frame. Dialogue overlap is reported unless the incoming clip explicitly sets `allow_overlap` true. Use this only for a checked crossfade or intentional overlapping speech. Ride down both edges to avoid doubling.

This transparent assembly helper uses gain, optional high-pass filtering and fades. Keep dry sources and the render report. Use a separate restoration pass when warranted. High-pass only audible rumble. Audition a gentle cut around 65–90 Hz for a close spoken mic, then compare the chest tone. Test a small corrective dip for boxiness before adding high end. For sibilants isolate harsh bursts and reduce them briefly. Start with a few dB of compression on the loud peaks. Back out any treatment that makes the person sound thin, watery or gated. A phone-size speaker exposes consonant loss quickly.

## 4. Score decisions and silence

Set contact frames before searching for loops. Write a cue list with the visual frame, audible attack, intended lead or lag, sound source, level and tail. For a key, use the frame it reaches the stop. Trim pre-roll by measuring the attack inside the effect. If the transient arrives 0.08 seconds into an effect and should hit frame 90 at 25 fps, place it at 88. For a moving tear, scatter small dry snaps across the traveling front. A single huge impact at the first frame suggests an explosion.

Choose a pulse that fits important intervals. `frames per beat = 60 × fps / BPM`. At 25 fps, 125 BPM gives twelve frames per beat. Build only the accents that matter. Let a complete sentence flow across the bar line. Use sparse piano or plucked strings under quick words and a held note after a turn. Leave the noisy first part of a quote open. Duck the score before the voice comes in and let the last consonant clear before a rise. Drop the arrangement with a disappearing object, then bring it back under a new idea. Name the exact effect of silence in the edit.

Make two short alternatives using the same dialogue and picture. Example A has a dry mechanical rhythm. B adds bowed sustain beneath the last turn. Match levels. Keep B only if the turn becomes easier to feel without burying a word. The [audition utility and listening tests](guide.md) let you compare without filenames giving away the intended winner.

## 5. Measure and listen again

Run the check with the stems that actually exist. Use `--split` only with an isolated `--voice` track. For music, effects or a mix by itself, mark points of interest with `--cue`. For separate Voice and Archive, sum only their time-aligned stems to make a dialogue reference, or inspect them individually.

```sh
python -B audio/inspect_audio.py JOB/Mix01/Mix.wav --voice JOB/Mix01/Voice.wav --music JOB/Mix01/Music.wav --effects JOB/Mix01/Effects.wav --split 1.5 --cue 4.08 --out JOB/listen.json
ffmpeg -hide_banner -i JOB/Mix01/Mix.wav -af ebur128=peak=true -f null -
```

The builder scales all stems together if a peak ceiling is exceeded. Sample peak does not measure true peak or loudness. Check the encoded export again, including integrated loudness, true peak, speech in mono, silent intervals and the final fade. Follow the delivery specification where supplied. A useful speech-led test is near −16 LUFS integrated with some true-peak headroom. Compare intelligibility before chasing any number. A deliberate quiet break should coincide with a visible event. An unexplained gap needs a source check. Keep only the stems or only the full mix audible in the editor.

## Try the isolated exercise

```sh
python -B audio/exercise.py JOB/lab
python -B audio/selects.py scan JOB/lab/Roll.wav JOB/roll.csv
```

Pillow 10.1+ is needed for the print. Listen to Roll.wav before opening takes.json. Find the phrase whose last note decays. Mark both regions and compare their tails. The first starts at 0.20 s and ends abruptly around 0.92 s. The second starts at 2.20 s. The exercise repeats that same clean selection at edit frames 140 and 292. Inspect the 160-bin envelopes and Print.png. Use your ears to confirm the choice. The generated performance is original synthesized music for practice. No person's recording or external service is involved.
