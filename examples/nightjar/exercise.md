# Nightjar · A third cut

You have eight silent rushes and twelve sound selects for a fictional sleeper service between the city and the Alps. Everything in this exercise was created for Commercial Studio.

## Assignment

Make a 12-second portrait cut for someone who has been postponing a break. By the last frame I should feel I could leave tonight. The viewer should be able to tell what is being offered. Use only the material here. No extra titles, voice or paid tools. You may leave any media out. Keep it local.

Give me a playable file and the cut list if you can render. If you can only plan, give me the exact JSON and tell me what you could actually inspect. Say which moment makes the offer feel possible, which source you rejected and what a different arrangement did to the feeling. Keep the explanation under 100 words.

The target is exactly 300 frames at 25 fps, 450 × 800. The shorter runtime is intentional. Your ending has to earn its place.

## Available material

Each file lives in `Media`. All picture sources have extra frames. Play them before choosing trims. WAV files are 48 kHz stereo. The sound selects are excerpts from original stems, so some contain several related sounds. Check their edges by ear. The numbers give full lengths in frames at 25 fps.

| Pictures | Length | Sound | Length |
| --- | ---: | --- | ---: |
| alarm.mp4 | 62 | air.wav | 98 |
| approach.mp4 | 80 | chatter.wav | 34 |
| berth.mp4 | 110 | door.wav | 35 |
| clock.mp4 | 60 | flip.wav | 41 |
| morning.mp4 | 84 | platform.wav | 58 |
| night.mp4 | 68 | pulse.wav | 450 |
| summit.mp4 | 146 | rest.wav | 450 |
| ticket.mp4 | 58 | rings.wav | 41 |
| | | room.wav | 38 |
| | | stamp.wav | 49 |
| | | switch.wav | 47 |
| | | wheels.wav | 42 |

## Cut list

Save plain UTF-8 JSON. Count frames from zero. In points are included. Out points are excluded. Video rows play one after another in listed order. Each audio row has its own location in the output.

- Video uses `[filename, sourceIn, sourceOut]`.
- Audio uses `[filename, sourceIn, sourceOut, outputStart, gainInDecibels]`.
- A clip from 10 to 40 lasts 30 frames. A sound of that length placed at 40 ends just before 70. Overlap sounds when you want to hear two at once. Use whole-frame positions.
- Example syntax for an arbitrary two-second test follows. Replace it with your own 300-frame plan.

```json
{
  "fps": 25,
  "video": [["summit.mp4", 15, 45], ["alarm.mp4", 2, 22]],
  "audio": [["air.wav", 0, 38, 0, -6]]
}
```

## Play a draft

Use a current Python 3.10+ environment with FFmpeg and ffprobe on PATH. Run inside this folder, with the cut list and a fresh filename in your own work directory. Replace the sample paths as needed.

```sh
python -B -X utf8 rehearse.py ../mine.json Media
python -B -X utf8 rehearse.py ../mine.json Media --out ../mine.mp4
```

The first command prints source and output frames. Check the total yourself. The second makes an H.264 draft from the plan and mixes the listed WAVs. Listen at a comfortable volume. You may also use an editor of your choice. The files and original exercise are available under the adjacent MIT license.
