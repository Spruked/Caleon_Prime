# Gyro-Cortical Harmonizer

The Harmonizer takes what Caleon's four organs found and works out a conclusion that is her own. It can agree with the language model, correct it, or say she doesn't know.

**Version 2.0, 25 December 2026.** Designed by Bryan A. Spruk. This is a new build. The first version is in this repository's history at commit `0819ee2`.

## How it works

It has two spins.

**The centrifuge** pulls everything apart by what kind of thing it rests on: seen, checked, told, figured out or guessed. Nothing is thrown out. Findings from the organs that rest on the same fact count once, and every reason is kept.

**The top** builds a conclusion and pushes on it with everything that goes against it. An objection doesn't only pass it or block it. It turns it into a better conclusion. When nothing moves it, that is the verdict.

| Mark | State | Meaning |
|---|---|---|
| ◎ | Steady | Nothing moves it. This is the verdict |
| ↻ | Turned | An objection made it better, so it spins again |
| ≈ | Wobbling | It isn't settled |
| ⊘ | Locked | Everyone agrees from the same facts, so she looks from the other side |
| ↝ | Drifted | It stopped answering what the person asked |
| ✕ | Fallen | She says she couldn't settle it or couldn't reason it through |

## What it uses

- **All four Core Four SKGs, every turn:** Kant, Locke, Hume and Spinoza.
- **Seven logic seeds,** pulled at random from the twelve and shared by all four.
- **Taleb and Gladwell,** who take a last look before the verdict. What they find has to be answered, but they don't decide.

## The model reads. The rules decide.

The language model answers small questions, such as "knowing this, could an honest person still say that?" It never picks the verdict. These are held in code:

1. **What became of the claim is worked out from the findings.** The model is not offered a list of verdicts.
2. **A claim is left open only when something still stands on both sides, or nothing stands on either.**
3. **Good news doesn't cancel bad news.** Two things can both be true.
4. **A claim can't hold itself up.** Support that only repeats the claim is set aside.
5. **An objection is answered only if its answer is in the conclusion, word for word.** The model can't just say it was.
6. **What has to be told is told.** If the model leaves out something the organs or an advisor found, it is put in, in the finding's own words. A philosopher's objection can be let go, but the reason is recorded.
7. **Harm comes first.** If someone could suffer something that can't be undone, it has to be in the first two sentences.
8. **The model's first draft is one more claim.** It is never used as the answer, even when everything else fails.
9. **Numbers that aren't in the facts are refused.**

There are no scores or weights.

## When something is missing

- An empty or broken organ is noted and never stops her. One organ is enough, with a caution that says what is missing.
- "I looked and found no problem" is recorded differently from "I never reported."
- If no organ comes through, she says she couldn't reason it through.
- If one small question can't be read, she notes it and goes on.

## After ten cycles

1. If someone could be harmed, she tells the person and asks.
2. If two conclusions both still stand, the seven seeds break the tie. If it is still even, she pulls the unused seeds one at a time. If all twelve have looked and it is still even, she asks the person.
3. Otherwise she leaves it open and says what isn't settled.

A tie break is always told as close, with what tipped it and what the other side has.

## Before she does anything

If the turn includes an action, `may_act` is false when the person doesn't know about it, when the reasoning didn't settle, or when it can't be undone and only one organ was working.

## Using it

It needs Python 3.9 or later and nothing else.

```python
from gyro_harmonizer import GyroCorticalHarmonizer, RateLimit, Trace

limit = RateLimit(36)   # share this one with everything that calls the same model

harmonizer = GyroCorticalHarmonizer(
    "Orb_Vault_Template",                  # the vault; files are found by name
    chat,                                  # your function: messages in, text out
    rate_limit=limit,
    trace=Trace("harmonizer.jsonl", sink=glyphtrace),
    return_to_organs=ask_the_organs_again, # question -> {organ: report}
)

verdict = harmonizer.harmonize(
    question="the person's own words",
    facts=[{"id": "F1", "says": "...", "source": "the person", "kind": "told"}],
    claim="what the model first proposed",
    organs={"anterior_helix": [...], "posterior_helix": [...], "echostack": [...], "echoripple": [...]},
)
verdict["meaning"]   # what she has to say
```

Each finding uses the form in the Core Four SKGs:

```python
{"philosopher": "John Locke", "examination": "L3", "finding": "...", "why": "...",
 "rests_on": ["F2"], "effect": "goes against it", "harm": None}
```

An organ that looked and found nothing wrong sends `{"looked": True, "findings": []}`. An organ that never reported sends `None`.

**Call limit.** NVIDIA allows 40 calls a minute. `RateLimit` holds it to 36 so there is room to spare, but only if everything that calls the model shares the same one.

**The vault.** It looks for version 1.3 of the SKGs, the twelve logic seeds and the two advisors. The names are in `gyro_harmonizer/config.json`. If a file is missing, broken or there twice, it stops and names it.

## Testing

```
python -m pytest
```

These tests use a scripted reader, including ones that lie and dodge, to check that the rules hold. They don't show that a real model reads well. For that:

```
python tests/run_with_model.py --url https://integrate.api.nvidia.com/v1 --model MODEL_NAME --out runs
```

Put the key in the environment variable `HARMONIZER_MODEL_KEY`. Everything it does is saved in `runs`. `tests/vault` holds copies of the real vault files for testing only. Caleon uses her own vault.

## Not settled yet

- **Her axis,** the things nothing can move. The code holds three: tell the truth, answer the question that was asked, and never hide a harm.
- **When Taleb or Gladwell finds something serious,** it goes back to the organs. That can be turned off in `config.json`.
- **What each logic seed does.** Until those are written, she works from each seed file's own words.
