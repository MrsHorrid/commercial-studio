# A short memory for the next model

Use this if the model jumps straight to rendering, forgets a constraint or hands off a long job. It uses Python 3.10+ standard library only. Keep the same job directory, including its files. Each command prints the next assignment and the exact local guide. The coach records decisions. It does not operate provider accounts or inspect the meaning of your files.

## Begin or resume

Start from the installed Commercial Studio directory. Replace the example path with an actual working directory outside the installation. If another job has a run.json, use a fresh folder. New runs never replace existing records.

```sh
python -B scripts/coach.py start ../Cut-04 --brief "Private 20 s vertical film. Use our recording, check the archive and keep the edit in AE." --use sources,voice,blender,ae
python -B scripts/coach.py next ../Cut-04
```

Use `--mode pitch` for an idea or `--mode review` for critique. The default is `produce`. Include `sources` when research or evidence matters, `voice` for a dialogue pass, `blender` for practical 3D work, `generated` for provider plates, `ae` for After Effects and `silent` for a silent deliverable. Tool choices describe the brief. A mention here does not grant permission to spend, upload or publish.

## Complete one assignment

Do the work before recording a decision. Use the last execution result as evidence. A source log can be a Markdown file, a WAV can prove an edit was printed, and a rough cut can surface a problem you missed on paper. Supply as many `--file` options as useful. Their paths are relative to the job.

```sh
python -B scripts/coach.py log ../Cut-04 scope --saw "25 fps. Portrait screen. Two takes on one roll. Editor available." --decide "Use the longer final note and keep the client recording local."
python -B scripts/coach.py log ../Cut-04 premise --saw "Both first notes match. Only the second take sustains." --decide "Repeat the opening and reveal the tail."
python -B scripts/coach.py log ../Cut-04 sequence --saw "The first cut interrupts a phrase." --decide "Make the listener want the rest. Use the same start twice and withhold the full ending."
```

Continue with the stage it prints. For a real obstacle, record what could not be checked with `--defer`. Continue independent work. A deferred step stays open. For a simple edit you can skip the software and follow [the written sequence](run.md) directly.

## Give another model just the next step

```sh
python -B -X utf8 scripts/coach.py prompt ../Cut-04 --out 03-sources.md
```

After scope, premise and sequence in the example above the next step is sourcing. The command writes a fresh Markdown file inside the job. Leave off `--out` to print it. The file contains the brief, decisions, local filenames and one focused lesson. It leaves media behind. Review it for sensitive names and client details before sharing. Provide only authorized media. For a text-only host ask for the exact search plan and open questions. For a tool-enabled host require the observed selects. Reinspect the returned work before using `log`. If the evidence has changed, use `reopen` first.

## Revise or hand off

```sh
python -B scripts/coach.py reopen ../Cut-04 premise --why "In the phone test the first ending was already audible."
python -B scripts/coach.py handoff ../Cut-04
```

Reopening archives the current and dependent decisions in history. It leaves media alone. The next run checks the hashes of attached artifacts so an earlier result cannot quietly stand in for a revised file. Recheck the current instruction, access, permissions and the artifact itself before relying on a prior observation. Share the smallest permitted excerpt and omit private source notes from public kits.
