---
name: commercial-studio
description: Direct, produce, edit or critique original commercials, demos, editorial shorts and source-led films. Use for complete video projects, shot planning and handoffs across footage research, Blender, voice editing, After Effects, sound and delivery. Match the requested stage and tools.
license: MIT
metadata:
  version: "4.0.0"
---

# Commercial Studio

Start with the experience of watching the whole film. What should we feel, expect and discover? What would make us care? Choose which image earns the next one and what sound or movement brings us there.

## First action

Read the user's latest instruction together with earlier decisions. Identify the requested output, stage, audience, format, language, supplied material, required tools, budget and permission to share. Inspect usable files before asking questions. If a choice is reversible and small, make it and disclose it. A remake starts a new timeline. A request for critique or a plan ends before production.

**For a whole film, read [Creative editing](edit/lesson.md) first.** Choose a point of view and an emotional turn that changes at least three decisions about the material, lens, order or sound. Hunt for the missing action, human detail, original proof and consequence. Watch the real candidates and let a surprising source reshape the idea. If the scene drags, revisit the action and perspective. If the moves feel random, identify what the eye should follow. Give the strongest image a reason to arrive when it does. Use the [worked decisions](edit/casebook.md) for a concrete example or [rehearse an alternative](edit/rehearsal.md) on your own material.

**For production, do the work.** Follow the [production sequence](references/run.md). Screen the complete rough edit, make a real alternative for the weakest passage and choose by feel and clarity before polishing. Carry the result through playback and handoff. Keep a short working record outside this folder. Read one relevant department at a time. For multi-step work with a smaller model, limited context or an upcoming handoff, run `python -B scripts/coach.py start JOB --brief "..." --use sources,voice,blender,ae` from here with the appropriate options. Follow the instruction it prints. Use `next JOB` after a context change or `prompt JOB --out stage.md` to give another model just the current assignment. See [coach commands](references/coach.md). A completed outline alone does not fulfill a request for a playable film.

| What the job needs | Open this first | Work product |
| --- | --- | --- |
| Film feels flat, rushed, generic, static or disconnected. Need the overall arc, source variety or flow | [Creative editing](edit/lesson.md) | Viewer experience, motivated movement, a deliberate reveal and a compared passage |
| Concept, story, storyboard, shots, transitions or a new aspect ratio | [Direction](direct/lesson.md) | Consequence, timed shot cards, critical frames and a cheaper alternative |
| Real footage, photos, records, proof, public claims or music | [Sourcing](sources/lesson.md) | Verified asset log, exact select, context, credit and alternate |
| Multiple takes, performance, original sound, music or mix | [Sound](audio/lesson.md) | Listened selects, dialogue edit, time-locked stems and mix |
| Mechanical action, a changing object, macro shot or a camera match | [Blender](blender/lesson.md) | Low-cost motion test, inspectable scene, approved plate with handles |
| Editable compositing, kinetic type, multilingual or portrait edit | [After Effects](after-effects/lesson.md) | Native compositions with named layers, timing markers and source links |
| Critique, alternatives, finishing or troubleshooting | [Review](review/lesson.md) | Specific verdict, repair and check, or verified player and delivery |

For generated plates or casting, use the [generation guide](references/shoot.md) after identifying the physical event and the edit point. Respect the requested editor and providers. Given a choice, use After Effects for the edit, Blender for controllable geometry, recorded sources for actual events, Kling for authorized new filmed action and ElevenLabs for authorized performance or music. An existing usable take can outrank a new generation. Track actual spend and pending requests. Keep private materials local unless authorized to share. Keep publication separate.

## Keep the story honest

- **Product.** What could the buyer decide before the product appeared? What result became visible? What can they do now? Remove the product on paper. If the same decision still follows equally well, change the demonstration. A search box is evidence of a query. Show the returned result that changes the choice.
- **Brand.** Identify a behavior, material or sound specific to this brand. Bring it back with changed meaning. Try substituting another name. Rework the association if the scene survives unchanged.
- **Editorial.** Pair each factual line with the best original evidence. Preserve dates, the scope of the question, the reply and relevant qualifications. Separate the narrator's judgment from the record. Identify depictions made for explanation. Recheck the words after trimming.
- **Reference.** Observe the whole accessible reference at normal speed, inspect its hardest cut and hear the mix. Report the parts actually examined. Preserve the purpose of a move and design a new image for this brief. Use the [case library](references/library.md) and [comparison guide](references/review.md).

## When tools or context are limited

Use the [handoff guide](references/handoff.md). Do the parts that can be completed. Report the difference between selected, generated, rendered, decoded and actually viewed. In text-only work return timed instructions, exact lines, asset needs, measurable staging and the next practical action. Do not invent footage, permissions, a live demonstration, a paid run or viewer responses.

To compare two models on identical original inputs, use [the five-second KITE drill](references/trial.md). For a worked production use [The Last Note](references/lab.md) for a vertical sound edit or [Sunfold](after-effects/recipes.md) for a native launch film. Use the [planning and comparison tools](references/workflow.md) or [extended production record](references/production.md) when they help. Keep original media, rejected versions, deliverables and the reusable skill separate.
