# Gyro-Cortical Harmonizer (GCH) 3.1

What is new in 3.1, and how to connect it, is in `INTEGRATION.md`.

The GCH takes what Caleon's four organs found and works out where her conclusion comes to rest. The centrifuge and the gyroscope are how it works inside. The name stays the same.

**There is no language model in it, and it doesn't take one.** Nemotron stays outside, before the EGF and after `articulation.py`.

## How it works

**1. The centrifuge.** Findings are separated by what they rest on: seen, checked, told, figured out, guessed. Findings on the same facts that pull the same way count once, and every reason is kept.

**2. The gyroscope.** The claim is set spinning.
- **Push:** the organs' findings, all four philosophers and seven random logic seeds. The highest stake goes first: harm, then wrong, then missing, then wording.
- **Turn:** each push lands in a part of her conclusion, and what happens to the claim is worked out again.
- **Wobble:** real reasons are still standing on both sides.
- **Stand:** a full cycle goes by and nothing moves it.

**3. Taleb and Gladwell** look every cycle and get the last look before the verdict. They can only add cautions. They can't change the answer.

| Advisor | What he looks for | Idea in his own file |
|---|---|---|
| Taleb | The one fact the whole answer hangs on | Antifragility |
| Taleb | Who carries the risk and who makes the decision | Skin in the Game |
| Taleb | Whether not doing it keeps the choices open | Via Negativa |
| Gladwell | A judgment made from very little | Thin Slicing |
| Gladwell | A guess that would turn the answer around if it were true | The Tipping Point |
| Gladwell | A part of the situation nobody looked at | Power of Context |

His "10,000-Hour Rule" and "Connectors, Mavens, and Salesmen" are not used, because nothing in a conclusion calls for them.

**4. The tie breaker.** After ten cycles with both sides standing, the unused seeds are tried one at a time. If none can break it, the person decides. If anyone could be harmed, the tie breaker doesn't run. The person is told and asked.

## How the claim is settled

Nothing is counted, scored or voted on.

| What is left standing | Is it true? | Should it be done? |
|---|---|---|
| Only support | Holds | Holds |
| Only something against it | Does not hold | Does not hold |
| Both, on **different** facts | Does not hold. The support never dealt with the problem | Both sides stand, unless it does harm that can't be undone |
| Both, on the **same** facts | Both sides stand | Both sides stand |
| Only guesses | She doesn't know, and says what the "if" is | Same |

A finding can settle an earlier one by naming the facts it answers, such as a repair that answers a fault.

## Using it

```python
from gyro_harmonizer import GyroCorticalHarmonizer, Trace

gch = GyroCorticalHarmonizer("path/to/vault", examine=examine, trace=Trace("trace.jsonl"))
result = gch.harmonize(question, claim, facts, organs, deciding=False, action=None)
```

- **`facts`**: `id`, `says`, `source`, `kind`, and `withdrawn` if it was taken back. Anything whose source is Nemotron counts as a guess.
- **`organs`**: `anterior_helix`, `posterior_helix`, `echostack`, `echoripple`. Each gives a list of findings in the form the SKGs describe. An organ that found no problem gives `{"looked": True, "findings": []}`.
- **Two optional additions to a finding**: `harm` (`who`, `what`, `how_many`, `can_be_undone`, `agreed`) and `answers` (the facts it settles).
- **`examine(philosopher, skg, seeds, case)`**: runs a philosopher's own examinations and returns findings. This has to be the same coded engine the organs use, **never a language model**. The GCH can't tell what is behind this function, so that has to be checked where it is written.

`articulation.py` gets `result`. The main parts are `verdict`, `conclusion`, `cautions_about_the_reasoning` and `in_her_own_words`. Use `in_her_own_words` when Nemotron can't be used or changed her meaning.

`verdict` is one of: `stands`, `leans`, `ask the person`, `does not know`, `could not reason`. **`stands` means the conclusion came to rest, not that the claim is true.** Whether the claim holds is in `conclusion["stance"]`.

`clear_to_act` is not permission. Consent belongs to the person.

## SKGs

It uses the newest version in the vault, and all four have to match. Each needs `version`, `concepts` and `examinations`. `argues_with` is used when it is there.

## What isn't finished

- **The philosophers' own examinations inside the GCH.** Until `examine` is connected, all four still bring what the organs found and where they disagree, and she says they couldn't examine for themselves.
- **Intuitive** stays quiet until `remember` gives it past cases.
- **How each seed works in here is a first version** for Bryan to review. So are the axis and the two trips back to the organs.

## Tests

`python -m pytest tests` needs `pytest`. The GCH itself needs nothing beyond Python. The findings in the tests are written by hand and never belong in the app.
