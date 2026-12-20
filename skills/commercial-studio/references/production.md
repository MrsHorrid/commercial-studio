# Production record

Use this path for a full studio job, especially one held to a reference. The file is the editor's working record. Show the user actual work and the few decisions that matter. A critique, shot fix or pitch alone can stay in prose. A user asking for a fresh film has not agreed to a new charge or public distribution merely by choosing a concept.

## Start small

Run from the installed skill directory. Use new filenames in the job. [Which door?](../assets/pitch.json) is a **fictional exercise** showing the exact structure of a concept. It cannot substantiate a real claim. [The timing fields](workflow.md) describe frame units, media names and sources. The examples use a folder that already exists.

```powershell
python -B scripts/studio.py init C:/Jobs/Spot/story.json --title "Which door?" --fps 25 --seconds 12 --goal sales
python -B scripts/studio.py check C:/Jobs/Spot/story.json --through concept --strict
```

The starter is incomplete by design. Fill viewer, promise and beats first. Then make the record more specific as work proceeds. A beat describes a change someone can perceive. A successful test of a move in isolation does not certify the whole beat.

The command checks the requested phase and everything earlier. Without `--through`, a new plan uses its saved `phase` (initially concept). An older sheet without `direction` checks timing and declared dependencies only. Explicit `--through` on a legacy sheet requests an upgrade. Code 1 means invalid input. With `--strict`, code 2 means the record has questions. Resolve a failed creative decision in the cheapest medium that can test it. If the scope prevents resolution, keep the finding open, qualify the result and deliver whatever is useful. There is no cost or user-approval loop.

## Concept

Fill `direction`. Each field has a job.

| Fields | Decision |
|---|---|
| `goal`, `product`, `action` | Choose sales or brand. Specify one response possible in this placement. Use an action beat or explain the implicit action in `action_in_picture`. |
| `before`, `discovery`, `after` | Record the prior belief, the new observation or capability, and what the viewer can now do or recognize. State what remains unproven. |
| `removal`, `loss` | Use breaks, survives or unknown. Write exactly what disappears in a paper edit without the product. If the same story survives, change it. |
| `effect`, `solved_at` | Absolute candidate frames. Put effect inside the payoff, at the moment the consequence lands. For sales, mark the earliest frame where the viewer can reach the decision in solved_at. If unknown, leave null and keep the question open. An early promise on its own does not count as a solution. |
| `evidence` | Sales needs at least one specific observed result. Use the same label in an earlier recorded beat's `shows` and the relevant payoff's `needs`. Give the beat an absolute `observed` frame and `witness` identifying the actual source and range, what happened and any limitation. |
| `signature`, `return_meaning` | For a brand association describe how the brand owns the recurring cue and what the final use adds. Concrete factual claims still need evidence. |
| `routes`, `chosen` | For an open concept compare three entries with name, mechanism, reason. Declare the winner by name. If the brief fixes the concept, record that constraint in `fixed_by_brief`. Different words alone cannot establish different mechanisms. |
| `reference`, `voice`, `generated` | Booleans describing the actual brief. A reference requires `coverage` and top-level `pairs` (see below). Include casting and plate checks where used. |

The concept record maps inspected sources to a **proposed** edit. If a recorded action has not been inspected, use planned or pending. Use a separate action and consequence when their timing differs. In a continuous shot a recorded payoff may supply its own evidence with `shows` and `observed` at or before `effect`. Omit the self-dependency in `needs`. Label generated, staged and metaphorical shots as illustrations. Claims exceeding the source need an actual better source or different copy. If the user requests an investigative shoot, a cheap capture may be how to gather the missing evidence.

Use one primary payoff. If a second payoff makes a distinct claim, give it its own recorded observation or earlier dependency. A comparison that simply holds or restates the result belongs under hold. Marking the dramatic centerpiece as a bridge to escape a test defeats the purpose.

## Try the product removal on paper

Run `python -B scripts/paper.py C:/Jobs/Spot/story.json --srt C:/Jobs/Spot/copy.srt`. Without a subtitle file, put proposed speech in each beat's `voice` field. Read the surviving pictures and words alone. Then ask which fact or capability the removed section provided. Compare the restored version before changing the concept. For example, a director can ask for a better opening before a search. If the director asks for the exact new shot, the search must add something that changes that choice.

The tool omits demo and action beats by default. Set `omit` to true or false on individual beats to isolate the whole product-dependent passage. It removes cues crossing a boundary as a whole and lists them separately. Optional `direction.probe_terms` is an array of literal words or phrases to locate before the required facts first become available together. A recap of a known fact has no effect. If any fact still lacks a timed observation and source description the completion time stays unknown.

Add `--srt C:/Jobs/Spot/copy.srt` to `check` for a condensed paper test, or to `compare` for an interactive one. Both commands use beat-level `voice` copy when available without captions. A cue is a window, so use the isolated voice to check actual word timing. Check each match in context. A mention can ask a question, anticipate a result or spoil an answer. Only an editorial finding changes the decision. Neither command changes media.

## Compare moments

A is the benchmark, B the working cut. Master `frames` and `fps` describe B. A inherits them unless specified. When rating unequal stories, use each film's own frame numbers and align the **event** you are comparing, including its lead-in. Leave both at natural speed. For a plan, B ranges may describe planned timing. For a review, verify them against actual media. This fragment illustrates a pair with different frame rates.

```json
{
  "a":{"name":"Original","file":"A.mp4","frames":1725,"fps":30,"crop":"top"},
  "b":{"name":"Test","file":"B.mp4"},
  "frames":300,"fps":25,
  "pairs":[{
    "name":"Decision","a":[1113,1233],"b":[90,195],
    "observation":"One question holds position through changing backgrounds.",
    "transfer":"Keep the room letter still while the location changes.",
    "test":"Which door was selected and why?",
    "finding":"The new letter is obscured by the turn.",
    "decision":"revise"
  }]
}
```

Use `crop: top` only for a 16:9 film along the upper edge. Each span is [first included, first excluded). Name the transfer condition and an alternative in each test. Cover the hard comparisons, typically hook, evidence, movement, sound, climax and exit. Record which moment wins and why in `finding` at rough review. Keep honest limitations, including reference defects. An unresolved issue stays marked revise or test.

## Record observations as work proceeds

Use `direction.reviews` keyed by the lenses below. **Populate the observation after the trial.** Report what someone could identify, the cue and the remaining ambiguity. Use `by` self, model, viewer or client. A separate model's first viewing is an independent model pass, never human audience data. `frame` is the candidate frame. Status can be keep, revise, limited or untested. Only keep with a recorded observation closes the review. The last two phases require the current top-level version on each entry. Revisit affected earlier choices if the premise, look or soundtrack changes. Store prior records with their revisions.

```json
{
  "motion": {
    "by":"self","version":"v03","frame":162,"status":"keep",
    "observation":"I could follow D from the phone to the physical door.",
    "alternative":"A wider shot showed both doorways.",
    "result":"The wide shot required a second look. The tighter match kept the new destination readable."
  }
}
```

| Run through | Add to direction | Review keys |
|---|---|---|
| concept | The fields above and actual evidence. | premise |
| design | `look` with type, color, material, light, camera, rhythm and `frames` listing key candidate frames. Add `hardest_join`, `control` and `musical_turn`. Each beat after the opening records its incoming `join`. | look, music |
| animatic | `rough_test` describes the actual sequence watched. For generated plates, add `plate_brief` with entry, exit, continuity and rejection criteria. | flow, mute |
| rough | `recall`, `attribution`, `next_step` in the first viewer's own terms. `first` must be a fresh read for an independent review. If unavailable, leave the gap visible. | first, product, motion, sound. Add voice, plate and reference when applicable. |
| finish | `delivery` identifies the master, player and tested conditions. `revision_test` identifies an actual A/B comparison, its result and the revision kept. Resolve outstanding beats. | playback, claims |

For music, flow, motion, sound and voice include `alternative` and `result` from a real comparison. A simple direct cut, room tone, a previous take or no narration can be a control. If silence was specified, compare timing or the shape of pauses within that constraint. Do not commission extra work to populate a field. Keep an honest limitation when a test is out of scope.

## Finish deliberately

```powershell
python -B scripts/studio.py check C:/Jobs/Spot/story.json --through finish --strict --media
```

Use `--media` with local B and every paired A. It decodes video frames against each declared clock. Check sound, claims, comprehension, legibility, revisions and player output separately. An incomplete test and a weak choice are different findings. Never translate a count into a numerical taste score. A report cannot tell whether an observer actually saw the claimed result.
