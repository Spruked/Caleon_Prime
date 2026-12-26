# Caleon UI

A local web app: a page to speak or type to Caleon, and an admin panel.

- **Dictate** types your speech into the box as you pause; edit it, then send.
- **Talk** sends your speech straight to Caleon.
- **Read back** speaks text with a voice installed on your computer (not Caleon's voice).

```bash
pip install -r requirements.txt
python server.py
```

It prints the two addresses and the admin password. Set `CALEON_ADMIN_PASSWORD` to choose your own.
It listens on 127.0.0.1 only. Requires FFmpeg.

Recordings, her hearing record and her memory are stored in `data/`. Hearing is Cochlear Processor 3.2; when she is unsure she asks, and your answer is added as a new record. 

## Conversation

Press **Talk** and speak. When you pause she answers aloud, then listens again. **Stop** ends it.

## How an answer is made (`mind.py`)

1. Nemotron pass 1 proposes a hypothesis, a draft reply and the separate pieces of evidence.
2. The Epistemic Gravity Field step keeps every piece apart. (The 32^3 field in `space_field.py` is not used.)
3. The Anterior Helix, Posterior Helix, EchoStack and EchoRipple run in parallel. Each cycle pulls one SKG from
   `Orb_Vault_Template/core_four_skgs` and four of twelve seeds from `master_seed_vault/logic_seeds`: 5 cycles, up to 10. The Reference Vault is read on
   request.
4. The Harmonizer uses all four philosophers and seven random seeds, with Taleb and Gladwell advising, and reaches
   the verdict. It can overturn the draft or hold the answer.
5. Nemotron pass 2 words it and a word check guards it. Voice Studio speaks it.

**Who does the reading.** Nemotron reads the claim inside each examination and the Harmonizer, about 23 calls a
question. What it finds is recorded as a language model's suggestion. The text of the conversation, the SKGs and the
seeds are sent to NVIDIA; audio is not. An organ whose calls keep failing is noted and the rest carry on, with a
caution; if none come through she says she could not reason it through.

**Not wired.** The Harmonizer's push-back loop and tie break are only instructions to the model, not separate steps.
Also the original pain,
pleasure and bond calculations in the helix modules, and AIMS, which is not in this repository.
