# Deliver picture and sound together

Run [delivery.py](../scripts/delivery.py) from the skill folder. Use Python 3.10+, NumPy and recent FFmpeg and ffprobe on PATH. The checker is designed for short, constant-rate MP4 deliveries with a single video track, zero start time, square pixels, baked orientation and at most one audio track. It accepts 1–120 fps and up to five minutes of picture. For other formats keep the source and make an appropriate viewing copy.

```sh
python -B scripts/delivery.py jobs/film.mp4 --fps 30 --expect-frames 1110 --size 1920x1080 --srt jobs/film.srt --title "Evening shift" --player jobs/Watch.html --report jobs/check.json
```

Use the actual contract for this film. For 23.976 use the rational rate `24000/1001` if that is how it was exported. Omit optional flags when they do not apply. A silent film requires `--allow-silent`. The player must be a new HTML file **beside** the MP4. The report must also be a new file. The script leaves source files alone.

## Interpret the check

- The checker decodes the picture through the end and compares the decoded frame count, duration, rate and presentation timestamps. It rejects missing picture, files containing only near-black or near-white frames and mismatched specifications. It expects one video packet per frame. Some unusual containers and edits need a conventional viewing copy first.
- Only proxy luma at 64 × 36 is measured. The report marks almost-black frames, almost-white frames and unusually little change lasting roughly 0.75 seconds or more. Each range includes its first frame and excludes its last. A logo, pause or fade may be intentional. Tiny motion or a colored image of constant brightness may disappear in this test.
- Sound is decoded as a 16 kHz stereo signal for basic detection. A peak below 0.0001 is treated as silent. The start and end tolerance is the larger of one frame or 60 ms. A matching duration cannot establish whether speech is in sync, intelligible or complete. Use the [sound tools](../audio/guide.md) and original-rate files to check the mix.
- A supplied UTF-8 SRT must contain timed, nonoverlapping cues inside the film. The player displays plain text. Check names, line breaks and cue boundaries visually. A valid file can still be the wrong script.
- Exit code 0 means the decode checks passed. Review warnings by eye and ear. Exit code 1 signals a failed check. A bad command line returns 2.

## Verify the local player

Open the generated HTML in a current desktop browser. It uses a relative MP4 link, embeds a first-frame poster and optional caption text, and draws decoded frames onto a canvas above the native video. The MP4 link opens the underlying file. Keep the player and movie together. The HTML contains the title, first image, filename and captions. Treat it with the same confidentiality as the film.

| Key | Action |
| --- | --- |
| Space or K | Play or pause |
| Comma or period | Step backward or forward by a frame interval |
| Left or right arrow | Seek three seconds outside the timeline control |
| M, C, F | Mute, captions when present, full screen |

Browser seeks are approximate. Use the editor or a decoded frame for exact decisions. If sound plays with a frozen or empty image, open the MP4 in a second player and step an early, middle and final frame. If decoding fails, inspect the render queue and video mapping. If only one browser fails, try H.264 in 8-bit yuv420p with AAC and fast start. Keep a full-quality master.

Before handoff, reopen the editable project from its intended location. Check missing assets, expressions, substitute fonts, in and out points and dimensions. Play the delivered copy at normal speed, on mute and audio alone. Watch the busiest transition at delivery size. Verify that the opening image changes, the final line can be read, the mix ends cleanly and the file still plays after the handoff folder is moved.
