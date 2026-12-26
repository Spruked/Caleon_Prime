# ORB_Vault_Template

This vault holds what Caleon reasons with: four philosophers, a set of logic seeds, and reference knowledge. Each one does a different job, and they are kept apart on purpose.

**Version 2.0, 25 December 2026.** Owner and curator: Bryan A. Spruk.

## The three parts

| Part | What it is | How Caleon uses it |
|---|---|---|
| **Core Four SKGs** | Philosophy: Kant, Locke, Hume and Spinoza | Asks the questions that matter |
| **Logic seeds** | Methods of reasoning | Gives her a way to work through them |
| **Reference** | Knowledge | Gives her something to check against |

A philosopher is not a seed. Reference knowledge is not a way of reasoning. Keep new files in the part they belong to.

## Folders

```
Orb_Vault_Template/
├── core_four_skgs/            Core Four SKGs, v1.2
├── master_seed_vault/
│   ├── logic_seeds/           Logic seeds
│   └── refernence_only_seed/  Reference knowledge
└── contracts/                 Core Four review-record contract, v0.2
```

### `core_four_skgs/`

One file for each philosopher. Each file holds what he believes, the eight questions he asks, how he improves a conclusion, how he goes deeper, where he argues with the other three, and where he can go wrong.

These replace the old philosopher seed files. They are drafts until Bryan approves them.

### `master_seed_vault/logic_seeds/`

**In the random pull (12 so far):** A Priori, A Posteriori, Deductive, Inductive, Intuitive, Formal, Monotonic, Nonmonotonic, Ockham, Paradoxes, Hedonic, Proverbs.

**Not in the random pull:** Taleb and Gladwell. They advise inside the Harmonizer.

The old Reasoner and Resonator pairs are now one seed each: Deductive, Inductive and Intuitive. The list is not final. Some original seeds are still being recovered.

### `master_seed_vault/refernence_only_seed/`

Physics, Biology, Geography, History, Mathematics, Psychology, physical constants and measurement units.

Every organ can look things up here. Reference knowledge is never pulled at random and never takes a logic seed's place.

### `contracts/`

`CORE4_REVIEW_RECORD_CONTRACT.md` is version 0.2, approved and locked on 22 October 2026. Its SHA-256 is in the `.sha256` file beside it. It was written for the ORB, before the v1.2 SKGs. Do not edit it: any change breaks the seal.

## How the parts work together

| | Philosophers | Logic seeds | Taleb and Gladwell |
|---|---|---|---|
| **Each organ, every cycle** | 1 at random | 4 at random | Not used |
| **Harmonizer, every turn** | All 4 | 7 at random, shared by all four | Advisory |

The organs are the Anterior Helix, Posterior Helix, EchoStack and EchoRipple. Any organ can pull any philosopher, and repeats are fine. They run five cycles, and up to ten when a conflict is still open.

## Rules for this vault

1. **Nothing here is an answer.** These files are ways to reason and things to know. Never load test cases or finished answers.
2. **A missing or broken file is always reported.** It is never skipped quietly.
3. **No scores.** A file may not decide anything by a preset number.
4. **Philosophers have no fixed home.** Do not assign one to a single organ.
5. **Changes are Bryan's.** Do not add, remove, rename or edit a file here without his approval.
6. **New versions get a new version number.** Do not overwrite an approved one.

## Status

| Item | Status |
|---|---|
| Core Four SKGs v1.2 | Draft, awaiting Bryan's review |
| Logic seed list | Provisional |
| What each logic seed does | Not written yet |
| Caleon reasoning with these files | Not demonstrated yet |

For the full design, see the Core Four SKG Executive Summary for Caleon, version 2.0.