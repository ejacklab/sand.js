# Instructions for the AI lead

You choose what runs. Start with the reference, the original frame, the user's visual goal and any constraints. Read the output of `python workflow.py brief`. On later waves, read the last summary, open the actual frames and consider the independent review. Summary numbers alone do not tell you which image looks better.

1. Name the visible problem and what must stay intact. If the reference or evidence is insufficient, record the gap. Never invent a preference.
2. Pick the smallest useful subset from the brief. One question per selected module. Choose the amount and explain the expected visible difference. Use skip for irrelevant techniques and defer for pending hypotheses. A dry surface is a reason to omit the pool.
3. Supply one JSON object. The runner determines paths, build and verification. No shell commands or custom code belong in the plan.
4. Run the plan with `--render` for visual evidence. Inspect the returned status. A build-only check establishes syntax and isolation only. If the run fails, diagnose the cause before retrying. Keep the same folder to reuse valid evidence.
5. Give the review request and its linked files to an independent reviewer. Ask for one possible regression, observations beyond the selected region, limitations, and PASS, FAIL or BLOCKED for each hypothesis.
6. Compare the review with the original goal. Record the decision and prior evidence. Choose another plan only if it answers a remaining question. An empty run list stops the workflow. Preserve the original unless a separate change has been authorized.

## Example outside the shadow pilot

If a sharp ridge appears to bleed into a defocused foreground, start with depth of field. If the bright specks remain implausible in the sharp area, compare glints separately. This is an example of reasoning, with no rule that selects a module based on keywords.

```json
{
  "case": "focus-ridge",
  "scene": "Study 01, dry sand and a sharp ridge behind a blurred foreground",
  "goal": "Reduce blur leaking over the ridge while keeping the shallow focus.",
  "run": [
    {"id": "D3-05", "amount": 0.65, "why": "Depth-aware taps may protect the near edge. Check for an artificially sharp cutout."}
  ],
  "skip": {"D3-03": "There is no water in the reference."},
  "defer": {"D3-08": "First check whether the bright flecks are a blur artifact."}
}
```

An agent that can use a terminal can write a temporary plan and execute `python workflow.py run my-plan.json --render`. Another integration can pass the identical JSON to `python workflow.py run - --render`. The caller supplies the agent. The program never starts a model or sends frames to a third party.

## Reviewer handoff

Inspect the baseline and each candidate at the same zoom. Recheck the promised effect and a control area. Distinguish visible changes from inferred causes. Name any missing comparison. Show a reproducible observation before declaring a pass and state which question the verdict covers. End with the remaining uncertainty. Return the result to the lead for the next decision.
