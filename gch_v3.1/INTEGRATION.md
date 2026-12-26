# GCH 3.1: integration notes for Codex

Order stays: Nemotron (preliminary) → EGF → four organs → GCH → `articulation.py` → Nemotron (wording).
The GCH calls no model. Do not give it one.

## Status

| Part | State |
|---|---|
| Centrifuge, gyroscope, settling, verdicts | Works, tested with hand-written findings |
| 12 logic seeds inside the GCH | Coded, tested. A first version, not yet reviewed by Bryan |
| Taleb and Gladwell, with a disposition for each point | Works, tested |
| Open points: think_deeper, learn_more, ask, leave_open | Works, tested |
| GlyphTrace sink | Tested against `echo_ripple_module.modules.glyph_trace.GlyphTrace` |
| Loading the v1.6 SKGs, seeds and advisors from `Orb_Vault_Template` | Tested |
| Connected to the app | **No** |
| The four organs without a model | **Not done.** `caleon_ui/examiner.py` calls Nemotron |
| The philosophers' own examinations (`examine`) | **Not done.** No engine exists |
| MORB research | **Not done.** The GCH only returns the list in `research` |
| `articulation.py` | **Not done.** The file is not in the project |

## What blocks the reasoning itself

The v1.6 SKGs name operations. `caleon_operations.json` (version 1.2) describes Kant's 11 only.
The 24 operations used by Locke, Hume and Spinoza are not in it. The SKGs refer to it as
`caleon_operations_v1.json`. None of the 35 is implemented in code, and the seed files hold
definitions, not methods. By the operations file's own rule an unimplemented step returns
`cannot_establish`. Report that as `unsettled`. Do not write a stand-in.

The SKG inputs also come from `reading_form.section_N`. Nothing in the project produces that form.

## Call

```python
from gyro_harmonizer import GyroCorticalHarmonizer, Trace, glyph_sink

gch = GyroCorticalHarmonizer(VAULT, examine=None, return_to_organs=None,
                             trace=Trace(path, sink=glyph_sink(glyph_trace)))
result = gch.harmonize(question, claim, facts, organs, deciding=False, action=None)
```

This differs from the 2.0 call in `caleon_ui/mind.py`:

- No `chat` and no `rate_limit`.
- `claim` comes second: `(question, claim, facts, organs)`.
- `return_to_organs` receives the whole case (a dict), not a question string.
- The result has `verdict` and `in_her_own_words`, not `outcome` and `meaning`. Claim status is `conclusion["stance"]`.
- `mind.py` and `pipeline.py` read the old names, and so do their tests.

## In

`facts`: `[{"id", "says", "source", "kind", "withdrawn"}]`. kind: seen, checked, told, figured out, guessed.
A source of `language model`, `nemotron` or `llm` is always treated as a guess.

`organs`: `anterior_helix`, `posterior_helix`, `echostack`, `echoripple`. Each is a list of findings,
`{"looked": True, "findings": []}`, or `None` if it never reported.

A finding, in the SKGs' `finding_handed_to_harmonizer` form:

| Field | Note |
|---|---|
| `philosopher`, `examination`, `finding`, `why`, `rests_on`, `effect` | `finding` and `why` required. `rests_on` required for supports / goes against |
| `concepts_used`, `seed_used` | Kept on record |
| `better_conclusion` | Offered when the claim is limited or falls |
| `still_open` or `go_next` | `"learn_more: what to look for"`, or `{"next", "what"}` |
| `harm` (optional) | `who`, `what`, `how_many`, `can_be_undone`, `agreed` |
| `answers` (optional) | Ids of facts this finding settles |
| `bears_on` | How the evidence relates to the claim. Required for goes against / narrows; without it the finding is held as unsettled |

`examine(philosopher, skg, seeds, case) -> [findings]`: same finding form, coded, no model.

## Out

`verdict` (stands, leans, ask the person, does not know, could not reason), `conclusion`,
`research` (for MORB), `ask_the_person`, `think_deeper`, `left_open`, `advisors`,
`cautions_about_the_reasoning`, `clear_to_act`, `in_her_own_words`.

The GCH does not run MORB or wait for an answer. To continue after either one, add the new facts
and findings and call it again.

## Cycles

The five-to-ten cycles belong to the organs. Inside the GCH a turn runs up to ten and ends as soon
as a full cycle moves nothing.

## Bryan's decisions, applied

- An objection must say how it bears on the claim (`bears_on`), or it stays unresolved. A harm on it is
  still kept. The GCH checks that the link is stated. It cannot judge whether the link is sound; the
  seed method that fills it has to.
- No headcount decides. The Hedonic seed no longer reads the `extent` thresholds in its file.

## Tests

`python -m pytest tests`. The vault under `tests/vault` holds v1.3 copies; one test loads the real v1.6 vault.
