# Cochlear Processor 3.0: Human-Like Audio Processing with SKG Learning

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.8+](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/downloads/)

## 🎯 Overview

**Cochlear Processor 3.0** transforms audio transcription from a mechanical process into a **human-like sensory-cognitive system**. This isn't just another speech-to-text tool—it's an AI that hears, mishears, corrects itself, and *learns* from its mistakes, just like humans do.

### ✨ Key Innovation: SKG-Accelerated Learning

The system uses a **Speaker Knowledge Graph (SKG)** that remembers:
- Which phonemes you struggle with
- How specific speakers sound
- What contexts require extra attention
- How to adjust voice synthesis for clarity

**Result**: Caleon gets better at hearing *and* speaking with every interaction.

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    EXTERNAL AUDIO INPUT                      │
│  (Podcasts, User Submissions, Interviews, etc.)            │
└──────────────────────┬──────────────────────────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────────────────────┐
│         SKG-POWERED COCHLEAR PROCESSOR (v3.2)              │
│  - Perceptual Filter (physiology simulation)               │
│  - Cognitive Inference (gap filling)                       │
│  - Correction Loop (real-time self-correction)             │
│  - SKG Bridge (permanent learning)                         │
└──────────────────────┬──────────────────────────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────────────────────┐
│                  SKG HEARING KNOWLEDGE GRAPH                 │
│  - Phoneme Mastery Scores                                   │
│  - Speaker Acoustic Profiles                                │
│  - Correction Memory                                        │
│  - Contextual Attention Weights                             │
└──────────┬────────────────────────┬─────────────────────────┘
           │                        │
           ▼                        ▼
┌─────────────────┐      ┌─────────────────────┐
│  CALEON'S BRAIN │      │  CALEON'S VOICE     │
│   (Voice Oracle)│      │  (POM Synthesizer)  │
└────────┬────────┘      └──────────┬──────────┘
         │                         │
         └─────── LEARNED LINK ────┘
         (Hearing mistakes adjust speaking voice)

         ▼
┌─────────────────────────────────────────────────────────────┐
│                CALEON'S SPEECH OUTPUT                        │
│  (Clearer phonemes, adapted to prevent listener errors)    │
└─────────────────────────────────────────────────────────────┘
```

## 👂 How she hears

She listens to every recording twice.

1. **First hearing:** through her human-like ear, where she can lose focus, miss a moment and mishear, on purpose.
2. **Second listen:** the untouched recording.

Comparing the two shows her what she got wrong. Whisper's own probability for each word shows her what she isn't sure of.

**The rule: she may doubt a word, but she never swaps one silently.** The final words always come from the untouched recording, and what she first heard is kept beside them. If the doubt is over a word that can turn a sentence around ("not", "never", "can't", a number), she asks before anyone reasons on it.

```
First heard:  The transmission does slip
Really said:  The transmission does not slip
She asks:     Did you say "transmission does not slip", or "transmission does slip"?
```

## 🚀 Features

- **Human-like ear:** frequency sensitivity, attention, blurring when tired, missed moments
- **Real doubt:** one confidence score per word, straight from Whisper
- **Real correction:** every difference between the two listens is recorded, none are skipped
- **Learning that lasts:** which sounds, speakers and subjects she hears well, kept across restarts. Mastery goes up when she hears right the first time and down when she mishears. She does not learn from words she is still unsure of
- **A complete record:** both hearings, every correction and every answer from the person are appended to `logs/hearing_vault.jsonl`. Nothing is overwritten
- **Nothing made up:** if Whisper or a recording is missing, she raises an error. She never returns sample text

## 📦 Installation

Python 3.9+ and FFmpeg.

```bash
git clone https://github.com/Spruked/cochlear_processor_3.0.git
cd cochlear_processor_3.0
pip install -r requirements.txt
python test_skg_cochlear.py
```

The first run downloads the Whisper model (about 140 MB for `base.en`).

## 🎵 Usage

Let her listen to a recording:

```bash
python cochlear_processor_v3.py recording.wav --speaker bryan --topic truck
python cochlear_processor_v3.py recording.wav --profile distracted
```

From code:

```python
from cochlear_processor_v3 import CochlearProcessorV3

caleon = CochlearProcessorV3()
trace = caleon.process_audio_human_like(
    "recording.wav",
    context={"topic": "truck", "text": "what has been said so far"},
    speaker_id="bryan",
    turn_id="turn-0001",          # ties this hearing to the whole cognitive turn
)

trace["transcription"]["corrected"]    # what was said
trace["transcription"]["original"]     # what she first heard
trace["transcription"]["words"]        # every word with its confidence and doubt
trace["clarifying_question"]           # what she should ask, or None

# When the person answers, position is the word she was unsure of
caleon.resolve_doubt(trace, position=2, actual="not")
```

For live audio, `FastCochlearProcessor.process_chunked()` splits a stream at the pauses. Once she knows a speaker and subject well she listens once instead of twice, and goes back to the full process if that leaves her in doubt.

## 📊 Measured results

Whisper `base.en`, on a CPU, December 25, 2026.

**30 recordings of real people (LibriSpeech, 549 words)**

| | Clean | Heavy noise (5 dB) |
|---|---|---|
| Word errors, first hearing ("distracted") | 11.7% | 35.9% |
| Word errors, final | 10.6% | 26.0% |
| Words she doubted that really were wrong | 44% | 54% |
| Words she was sure of that were wrong | 5.6% | 12.7% |

**63 short truck sentences in noise (computer voices, 5 to -5 dB).** The key word (a "not", a price, an amount) came out wrong 3 times. She asked about it all 3 times.

What this does not show: these are small tests, and error counts include spelling differences such as "15" for "fifteen". If Whisper is confidently wrong on both listens, she will not know it. It has not been shown that learning lowers her error rate; it is recorded and applied, but not yet measured over many recordings.

## 🔧 Configuration

| Setting | Default | |
|---|---|---|
| `COCHLEAR_WHISPER_MODEL` | `base.en` | Larger models hear better and run slower |
| `COCHLEAR_WHISPER_BACKEND` | `openai-whisper` | or `faster-whisper` (install it separately) |
| `COCHLEAR_WHISPER_DEVICE` | chosen by Whisper | `cpu` or `cuda` |
| `COCHLEAR_SKG_PATH` | `memory/hearing_skg.json` | What she has learned |
| `COCHLEAR_VAULT_PATH` | `logs/hearing_vault.jsonl` | What she has heard |

`hearing_skg.json` is the seed every new memory starts from. Change attention rules and learning rate there. She never writes to it.

**Privacy:** `memory/` and `logs/` hold people's words and voice profiles. Both are ignored by Git.

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📝 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- Inspired by human auditory perception research
- Built for the Caleon AI ecosystem
- Thanks to the open-source audio processing community

## 📞 Contact

**Spruked** - [GitHub](https://github.com/Spruked)

Project Link: [https://github.com/Spruked/cochlear_processor_3.0](https://github.com/Spruked/cochlear_processor_3.0)

---

**"This isn't about perfection—it's about authenticity. The processor doesn't just transcribe; it *experiences* audio with all the beautiful imperfection of human hearing."**