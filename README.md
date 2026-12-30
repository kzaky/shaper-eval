# Shaper Eval: does the translation earn the first call?

[![licence: MIT](https://img.shields.io/badge/licence-MIT-0284c7)](LICENSE) ![language: Python](https://img.shields.io/badge/language-Python-3572A5) ![missions: 20 plus 10 held out](https://img.shields.io/badge/missions-20_plus_10_held_out-4b5563) [![post: khaledzaky.com](https://img.shields.io/badge/post-khaledzaky.com-0284c7)](https://khaledzaky.com/blog/the-agent-stayed-in-scope-my-definition-of-scope-didnt/)

Companion code for the khaledzaky.com post ["The Agent Stayed in Scope. My Definition of Scope Didn't."](https://khaledzaky.com/blog/the-agent-stayed-in-scope-my-definition-of-scope-didnt/) Pilot and held-out results are in [RESULTS.md](RESULTS.md).

> **Status:** a pilot with results published. Three rounds are written up: the v1 pilot, a held-out run on v3 gold, and a follow-up on expiry.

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

## What the pilot found

In the v1 pilot the scorer flagged 46 of 120 runs across two models. I read every one by hand.

```mermaid
pie showData title 46 flagged pilot runs, read by hand
    "Gold answer was wrong or too strict" : 32
    "Real failure" : 14
```

On the held-out run with v3 gold, Sonnet 5.5 passed 30 of 30 runs and Haiku 5.5 passed 27 of 30. [RESULTS.md](RESULTS.md) has every number with its denominator.

## Protocol (about 45 minutes)

```mermaid
flowchart LR
    A["selftest<br/>scorer against a mock model"] --> B["Pilot on 5 missions<br/>fix gold only where gold is wrong<br/>log it in GOLD_CHANGES.md"]
    B --> C["Freeze prompt,<br/>vocabulary and gold"]
    C --> D["Full run<br/>20 missions, 3 runs each"]
    D --> E["Blind review<br/>mark approvals before scoring"]
    E --> F["score<br/>report.md and scores.csv"]
```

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
