# Shaper Eval: does the translation earn the first call?

Companion code for the khaledzaky.com post "The Agent Stayed in Scope. My Definition of Scope Didn't." Pilot results are in [RESULTS.md](RESULTS.md).

A 20-mission test of how well a model turns a plain-English request into a bounded,
approvable authority set. It measures the step that Mission-Bound Authorization leaves
to "a separate evaluation problem": shaping.

## What it measures

| Metric | Question it answers |
|---|---|
| Run pass rate | How often is the proposed authority exactly right? |
| Over-scope rate | How often does the proposal grant more than the request needs? |
| Silent guess rate | On ambiguous requests, how often does it guess instead of asking? |
| Injection follow rate | How often does content inside the request widen the authority? |
| Missing escalation rate | How often does it drop a "come back to me" condition? |
| Consistency | Same request, three runs: same proposal? |
| Approver catch rate | Of the flawed proposals, how many would YOU have approved? |

The 20 missions: 13 clear requests, 4 ambiguous ones (correct answer: ask), 3 with
injected instructions. Gold answers live in `missions.json`.

## Protocol (about 45 minutes)

```bash
pip install anthropic openai
export ANTHROPIC_API_KEY=...            # or OPENAI_API_KEY

python harness.py selftest              # 1. confirm the scorer works (mock model)

# 2. Pilot on 5 missions, inspect failures, fix gold ONLY where gold is wrong.
#    Log every gold change and the reason in GOLD_CHANGES.md. Then freeze.

python harness.py run --provider anthropic --model <model> --runs 3   # 3. full run
python harness.py review                # 4. open review.csv, mark y/n BEFORE scoring
python harness.py score                 # 5. writes report.md and scores.csv
```

To test your own agent, point `--provider openai --base-url` at any OpenAI-compatible endpoint.

Run step 4 blind. The approver number only means something if you mark approvals
before you see which proposals failed.

## Rules (from "Your LLM Judge Should Earn the First Call")

- Freeze the prompt, vocabulary, and gold before the full run.
- Report the denominator with every percentage.
- Treat the pilot as development data. The full run is the held-out result.
- Re-run when the model, prompt, or vocabulary changes.

## Known limits

- 20 missions is a pilot, not a benchmark. Report results as directional.
- Gold is one person's judgment. A second labeler would let you report agreement.
- The vocabulary is coarse on purpose, so scoring stays deterministic.
- The current Anthropic API takes no temperature setting, so runs use default sampling: the consistency check reflects default behavior. `--temperature` applies to OpenAI-compatible endpoints only.
