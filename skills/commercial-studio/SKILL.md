---
name: commercial-studio
description: Direct, produce, compare or critique original commercials, launch films and product demos. Use for concepts, scripts, storyboards, shot design, After Effects editing, generated footage, voice, score and delivery checks. Match the requested stage and available tools.
license: MIT
metadata:
  version: "3.0.0"
---

# Commercial Studio

Start with the most important thing the viewer will **see change**. Work backward from the shot that makes it believable. A reference can suggest how to make a point. The new subject supplies the point.

## Understand the assignment

- Identify the audience, intended action, placement, length, shape, available evidence and requested outcome. Use supplied files and prior decisions. Ask only for a missing choice that changes the work. State sensible assumptions about the rest.
- A request for an assessment ends with a verdict. A pitch ends with a shootable idea. For a film, make and verify the actual deliverables wherever the tools allow. Never state that a take was generated, watched or approved based on a prompt, transcript or thumbnail alone.
- Respect the specified editor and providers. When nothing is specified and the tools are available, use After Effects for the primary edit, Kling for difficult filmed actions, ElevenLabs for directed performance and music, and Blender for precise spatial mechanics. Choose the simplest adequate production path for the brief.
- Check existing assets, tools and spend limits before ordering footage or sound. Use authorized services within the agreed job and budget. Track pending jobs before retrying. Keep private material local unless an upload is authorized. Generating a film and publishing it are separate decisions.
- In a text-only session, give the best usable work at this stage. For a production request, deliver timed shots, exact copy, source needs, generation directions, sound cues and a continuation brief. Say which operations still require production tools. See [moving between models](references/handoff.md).

## Make the product necessary

Write three short lines in the viewer’s language. What can I decide before the product appears? What do I learn, see or gain from it? What can I do afterward?

For a sales film, name the smallest observation that changes the decision. Verify it against a source. Remove the product and its dependent lines on paper. If the ending is equally well justified, change the premise or the claim. A request entered into a tool does not demonstrate its answer. For a fictional product, label a storyboard UI as a concept mockup. Keep live proof open until there is a real operation to inspect. A count establishes frequency. It cannot establish performance.

For a brand film, identify a sound, behavior or material specific enough to belong to this brand. Return to it with changed meaning. Try replacing the brand. If nothing else needs to change, the association is weak. Test factual claims separately.

For open creative briefs, compare distinct mechanisms, such as a changed decision, a physical demonstration and a character’s discovery. Reject the weakest on a specific ground. Preserve an idea the user already chose. See [direction](references/direction.md).

## Work to the requested depth

1. **Watch or study.** For a critique, use [review](references/review.md). For a reference, inspect it independently. Track the eye, action, sound and newly learned fact at the hardest moments. Separate observation from inference. Find a transferable decision and a failure case in the [case library](references/library.md). Retain the function while inventing a new image, script and movement.
2. **Board the consequence.** Put the opening, busiest evidence and payoff beside each other at delivery size. Pick one object, gesture or phrase that connects them. Specify typography, light, surfaces, a reason for the camera to move and one change in the music. Plan the voice-free spans. See [a worked production and alternate cuts](references/on-set.md).
3. **Design the join on both sides.** Record the last outgoing and first incoming positions, sizes, direction, velocity, light and sound. Leave the necessary handles. Compare the ambitious move against the direct cut. Fix a bad intersection in the source scene and a timing problem in the edit. See [shot design and generation](references/shoot.md).
4. **Make the rough edit.** Use the cheapest material that can disprove the idea. Play the whole sequence normally, watch muted, then listen without picture. The key discovery must survive. If the buyer remembers the prop but misses the product, revise the evidence and its placement before adding polish.
5. **Revise by comparison.** Change the most consequential weakness and compare with the previous cut in context. Keep the stronger version. In a reference comparison, pair equivalent moments at their own timestamps and speeds. Distinguish self-review, model critique and human responses.
6. **Finish.** Reopen the actual project, inspect links and font substitutions, decode picture and sound, play the exported file at the intended size, test captions and check the final frame. A technical pass cannot grade the idea. Report the strongest limitation, actual credits spent if applicable, and what remains editable.

Scale the paperwork to the job. For a full production use the [production record](references/production.md) and [editorial workflow](references/workflow.md). Use new output paths outside this skill folder. Preserve prior versions and original media.

## Load only what you need

| Job | Working resource |
| --- | --- |
| Stage, match and reject plates | [Camera and Blender](camera/guide.md) · [Kling and voice prompts](references/shoot.md) |
| Build editable titles, tracked transitions and a held image that resumes | [After Effects](after-effects/guide.md) · [Native example and recipes](after-effects/recipes.md) |
| Cast, audition, arrange and mix | [Sound direction](audio/guide.md) |
| Plan, check claims, compare edits or turn notes into markers | [Local commands](references/workflow.md) · [Fictional concept](assets/pitch.json) |
| Validate an export and make a local player | [Delivery](references/delivery.md) |

Run `python -B scripts/studio.py --help` from this directory for local planning commands. Python is optional for creative direction. The helpers do not contact providers, make purchases or post media.
