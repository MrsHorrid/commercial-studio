# Make the comparison real

Use this for a rough assembly or a short alternate before polishing the requested project. It works with clips from your own film or [the original practice footage](https://github.com/MrsHorrid/commercial-studio/releases/download/v4.0.0/Nightjar-Rushes.zip). Preserve existing timelines. If the native project already lets you test this faster, duplicate the sequence there.

## Decide what could change your mind

Ask a question that an export can answer. For instance, “Do we understand why she stops if we hear the phone before the door?” Rehearse with enough material on both sides to perceive pace. Use the same level and playback size. Change one thing at first, like the pre-lap or the reveal. If the whole premise feels dull, test a different point of view and acknowledge that several things changed together.

When an assistant has a small context window, give it the brief, the source index, two or three relevant samples and the observed problem. Have it return an exact cut list. Give the second pass the **rendered result** and ask where it lost attention. Avoid answering for it in the prompt.

## Try it in a plain chat

Download [Nightjar-Lab.html](https://github.com/MrsHorrid/commercial-studio/releases/download/v4.0.0/Nightjar-Lab.html) and open it locally. The one file contains all eight picture sources and twelve sound selects for the exercise. Use **Copy assignment**. Give the same text to two fresh chats. Optionally use **Save frame sheet** and attach the same sheet to each. The sheet shows samples. A model that only received the assignment has descriptions of the action and sound, with no independent playback.

Paste each answer into its own slot and press **Load cut**. Use 1 and 2 during playback. The page rejects unknown clips, out-of-range trims, sound that runs off the end and lengths other than 300 frames. It reports the shortfall or overrun. Save the first response before returning an error for correction. Save the valid JSON before closing the page. Neither the name of the model nor any score appears in the preview. Treat the example as a playback test and keep it out of the comparison prompts.

The page makes local 270 × 480 previews with 16-bit listening copies. For the 450 × 800 MP4, extract [the practice pack](https://github.com/MrsHorrid/commercial-studio/releases/download/v4.0.0/Nightjar-Rushes.zip) and run the saved JSON with `rehearse.py`. The independent audio cues use the same frame offsets. The browser and FFmpeg use different dynamics processing.

## Rehearse with local media

Use Python 3.10+, FFmpeg with libx264 and AAC, and ffprobe on PATH. Use a separate job folder. Save the original source names and times when preparing proxies. Never overwrite them. Prepare square-pixel, constant-rate SDR clips of the same even size with upright orientation. The helper accepts 24, 25, 30, 48, 50 and 60 fps. Map fractional-rate media in the native edit or conform explicit proxies first. Clip sound is ignored. Extract any production sound you need as mono or stereo 48 kHz PCM WAV.

From the skill folder, run these commands with your paths. In the standalone exercise replace `edit/rehearse.py` with `rehearse.py`.

```sh
python -B -X utf8 edit/rehearse.py ../job/test.json ../job/Media
python -B -X utf8 edit/rehearse.py ../job/test.json ../job/Media --out ../job/take-01.mp4
```

The first command checks inputs and prints the frame map. The second creates a new video and checks its decoded frame count. Video entries are `[file, in, out]`. Audio entries are `[file, in, out, destination, gain dB]`. Times are whole frames from zero. The out frame is excluded. Files live below the media directory. Audio rows can overlap. Leave the audio list empty to work silently.

```json
{
  "fps": 25,
  "video": [["ticket.mp4", 14, 52], ["approach.mp4", 10, 55]],
  "audio": [["stamp.wav", 12, 49, 0, -2], ["platform.wav", 2, 58, 25, -3]]
}
```

This passage is 38 + 45 = 83 frames. Listen to the 13-frame sound lead before the headlamp. For an alternate, move the second sound to 38 and shorten its source out to 47. Compare both at speed. Did the approaching train make you lean forward or spoil the visual surprise? Inspect the ticket impact for sync. Correct the offset in a new pass. The example places the stamp about two frames late. Try source in 14 with the same placement and listen again.

The tool adds 5 ms sound edge fades and a protective limiter. It does not choose framing, add type, judge continuity, match loudness or preserve a native project. Rebuild the preferred arrangement against originals in the requested editor. Recheck color, source time, native sound, titles and rights there.

## Compare model effort or skill versions

1. Extract the practice footage. Hand two new sessions the same `Brief.md`, `Media` and `rehearse.py`. Keep the finished films and casebook out of the assignment. For a clean experiment avoid the Nightjar lesson as well. If using the full bundle, disclose the worked example to both sessions and test again on an unfamiliar subject to check transfer.
2. Keep the time, permissions, rendering tools and source access identical. Change just the effort setting or just the supplied instruction. Record which one changed. If the models can only return plans, render both lists through the same helper. Keep the first responses.
3. Rename the results to neutral identifiers. Randomize which you see first. Watch without pausing. Record the first thing you expected, the moment that expectation changed, the first time your attention drifted and the image or sound you recall ten seconds later. Ask what the service actually offers.
4. Mute both. Identify the source that does the most work, one cut you can follow without searching for the subject and any passage whose images could swap places without consequence. Listen blind for the turn. Then replay with sound.
5. Report a preference for **this brief** with two pieces of evidence and one thing the other version did better. If viewers disagree, preserve the difference. Track how much intervention each needed. Separate a technical failure from a creative one.
6. Change the material and repeat. A second subject matters more than increasingly precise ratings of the first one. Use a supplied real-world capture or recording to test search and judgment beyond this curated set.

A useful handoff can be as short as “The daylight arrived before I had time to settle into the room. Keep the window dark through the last wheel sound. Borrow the time from the second view of the clock. Return two files and name the first moment you felt the difference.”
