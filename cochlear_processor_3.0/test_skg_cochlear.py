#!/usr/bin/env python3
"""
Tests for the Cochlear Processor.

The logic tests hand her two scripted hearings, so each case is exact and repeatable.
The last group uses the real Whisper on a real recording. It is skipped, and says so,
if Whisper is not installed.

    python test_skg_cochlear.py
"""
import json
import os
import subprocess
import sys

import numpy as np
import pytest

from cochlear_processor_v3 import SAMPLE_RATE, CochlearProcessorV3, FastCochlearProcessor, HumanHearingProfile
from phonemes import confused_phonemes
from transcribe import Hearing, Word, WhisperTranscriber, WhisperUnavailable, _join_pieces
from vault_writer import HearingVault

HERE = os.path.dirname(os.path.abspath(__file__))
SAMPLE = os.path.join(HERE, "samples", "quilter.flac")
TONE = (0.1 * np.sin(2 * np.pi * 300 * np.arange(SAMPLE_RATE * 2) / SAMPLE_RATE)).astype(np.float32)


def heard(text, confidence=0.97, **unsure):
    words = [Word(w, i * 0.3, i * 0.3 + 0.25, unsure.get(w.strip(".,?").replace("'", ""), confidence))
             for i, w in enumerate(text.split())]
    return Hearing(text, words, "en")


class Script:
    """Returns the given hearings in order: first hearing, second listen, and so on."""

    def __init__(self, *hearings):
        self.hearings, self.audio = list(hearings), []

    def __call__(self, audio, rate):
        self.audio.append(audio.copy())
        return self.hearings.pop(0)


def ear(tmp_path, *hearings, cls=CochlearProcessorV3):
    return cls(str(tmp_path / "skg.json"), HearingVault(str(tmp_path / "vault.jsonl")), Script(*hearings), seed=1)


# ------------------------------------------------------------------- doubt

def test_not_is_never_lost(tmp_path):
    p = ear(tmp_path, heard("The transmission does slip"), heard("The transmission does not slip", **{"not": 0.55}))
    t = p.process_audio_human_like(TONE, {"topic": "truck"}, "bryan")
    assert t["transcription"]["corrected"] == "The transmission does not slip"
    assert t["transcription"]["original"] == "The transmission does slip"
    assert t["needs_clarification"]
    assert t["clarifying_question"] == \
        'Did you say "transmission does not slip", or "transmission does slip"?'


def test_not_missing_from_the_clean_listen_is_asked_about(tmp_path):
    p = ear(tmp_path, heard("it does not slip"), heard("it does slip", **{"does": 0.7}))
    t = p.process_audio_human_like(TONE)
    assert t["transcription"]["corrected"] == "it does slip"
    assert t["clarifying_question"] == 'Did you say "it does slip", or "it does not slip"?'


def test_sure_on_the_second_listen_needs_no_question(tmp_path):
    p = ear(tmp_path, heard("it does slip"), heard("it does not slip", 0.99))
    t = p.process_audio_human_like(TONE)
    assert t["transcription"]["corrections"][0]["kind"] == "missed"
    assert t["spoken_corrections"] == ['I missed "not" the first time.']
    assert not t["needs_clarification"]


def test_doubted_word_is_marked_and_not_replaced(tmp_path):
    p = ear(tmp_path, heard("he wanted to sell"), heard("he wanted to sell", **{"sell": 0.3}))
    t = p.process_audio_human_like(TONE)
    assert t["transcription"]["corrected"] == "he wanted to sell"
    assert t["doubted_words"] == [3]
    assert not t["needs_clarification"]


def test_unsure_number_is_asked_about(tmp_path):
    p = ear(tmp_path, heard("I can pay fifteen dollars"), heard("I can pay fifty dollars", **{"fifty": 0.75}))
    t = p.process_audio_human_like(TONE)
    assert t["clarifying_question"] == 'Did you say "can pay fifty dollars", or "can pay fifteen dollars"?'


def test_mostly_unclear_asks_to_repeat(tmp_path):
    p = ear(tmp_path, heard("um the", 0.2), heard("on the", 0.2))
    assert "say it again" in p.process_audio_human_like(TONE)["clarifying_question"]


# ------------------------------------------------------------- her answers

def test_the_person_settles_a_doubt(tmp_path):
    p = ear(tmp_path, heard("I pay fifteen"), heard("I pay fifty", **{"fifty": 0.6}))
    t = p.process_audio_human_like(TONE, {"topic": "price"}, "bryan", turn_id="turn-7")
    r = p.resolve_doubt(t, 2, "fifteen")
    assert r["transcription"]["corrected"] == "I pay fifteen"
    assert (r["she_heard"], r["person_said"], r["she_was_right"]) == ("fifty", "fifteen", False)
    assert (r["clarifies"], r["turn_id"], r["needs_clarification"]) == (t["trace_id"], "turn-7", False)
    records = p.vault.read()
    assert [x["event"] for x in records] == ["hearing", "clarification"]
    assert records[0]["transcription"]["corrected"] == "I pay fifty"      # the first record still stands
    assert p.skg.data["correction_memory"]["total_corrections"] == 1


def test_the_person_confirms_she_was_right(tmp_path):
    p = ear(tmp_path, heard("it does not slip", **{"not": 0.6}), heard("it does not slip", **{"not": 0.6}))
    r = p.resolve_doubt(p.process_audio_human_like(TONE), 2, "not")
    assert r["she_was_right"] and r["transcription"]["corrections"] == []
    with pytest.raises(IndexError):
        p.resolve_doubt(r, 9, "x")


# ---------------------------------------------------------------- learning

def test_mishearing_lowers_mastery_and_hearing_well_raises_it(tmp_path):
    p = ear(tmp_path, heard("ship it"), heard("slip it"), heard("slip it"), heard("slip it"))
    p.process_audio_human_like(TONE, speaker_id="amy")
    low = p.skg.data["phoneme_mastery"]["l"]["mastery_score"]
    assert low < 0.5 < p.skg.data["phoneme_mastery"]["t"]["mastery_score"]
    p.process_audio_human_like(TONE, speaker_id="amy")
    assert p.skg.data["phoneme_mastery"]["l"]["mastery_score"] > low


def test_nothing_is_learned_from_a_word_she_doubts(tmp_path):
    p = ear(tmp_path, heard("ship"), heard("slip", 0.3))
    p.process_audio_human_like(TONE, speaker_id="amy")
    assert p.skg.data["phoneme_mastery"] == {} and p.skg.data["speaker_acoustic_profiles"] == {}


def test_memory_survives_a_restart(tmp_path):
    ear(tmp_path, heard("ship it"), heard("slip it")).process_audio_human_like(TONE, {"topic": "truck"}, "amy")
    again = ear(tmp_path)
    assert again.skg.data["speaker_acoustic_profiles"]["amy"]["recordings_heard"] == 1
    assert again.skg.data["context_mastery"]["truck"]["recordings_heard"] == 1
    assert again.get_learning_summary()["total_corrections_processed"] == 1


def test_hard_sounds_get_more_attention_once_known(tmp_path):
    p = ear(tmp_path)
    p.skg.data["phoneme_mastery"]["s"] = {"mastery_score": 0.3, "times_met": 9, "frequency_range": 6000.0}
    assert p.perceptual_filter.difficult_phonemes() == ["s"]
    s = np.sin(2 * np.pi * 6000 * np.arange(SAMPLE_RATE) / SAMPLE_RATE)
    louder, hard = p.perceptual_filter._enhance_difficult_phonemes(s)
    assert hard == ["s"] and np.abs(louder).max() > 1.2


def test_damaged_memory_is_not_erased(tmp_path):
    (tmp_path / "skg.json").write_text("{broken")
    with pytest.raises(json.JSONDecodeError):
        ear(tmp_path)
    assert (tmp_path / "skg.json").read_text() == "{broken"


def test_the_seed_cannot_be_written_to():
    with pytest.raises(ValueError):
        CochlearProcessorV3(os.path.join(HERE, "hearing_skg.json"))


# --------------------------------------------------------------- her ear

def test_only_the_first_hearing_is_altered(tmp_path):
    p, original = ear(tmp_path, heard("a"), heard("a")), TONE.copy()
    p.process_audio_human_like(TONE)
    first, second = p.transcriber.audio
    assert np.array_equal(TONE, original) and np.array_equal(second, original)
    assert not np.array_equal(first, original)


def test_attention_does_not_drift_between_recordings(tmp_path):
    p = ear(tmp_path, *[heard("a")] * 40)
    levels = {p.process_audio_human_like(TONE, {"text": "so, you know"})["perceptual"]["attention_level"]
              for _ in range(20)}
    assert len(levels) == 1


def test_context_rules_use_whole_words(tmp_path):
    p = ear(tmp_path, *[heard("a")] * 4)
    plain = p.process_audio_human_like(TONE, {"text": "I also dislike it"})["perceptual"]["attention_level"]
    casual = p.process_audio_human_like(TONE, {"text": "so it goes"})["perceptual"]["attention_level"]
    assert plain == 0.75 and casual == pytest.approx(0.6)


def test_less_attention_means_more_missed(tmp_path):
    p, missed = ear(tmp_path), {}
    for name in ("expert_listener", "distracted"):
        HumanHearingProfile.apply_profile(p, name)
        _, report = p.perceptual_filter.apply_perceptual_filter(np.tile(TONE, 5))
        missed[name] = sum(d["duration_ms"] for d in report["dropouts"])
    assert missed["distracted"] > missed["expert_listener"]


# ------------------------------------------------------------- the record

def test_every_trace_keeps_both_hearings_and_is_linked(tmp_path):
    p = ear(tmp_path, *[heard("ship"), heard("slip")] * 2)
    a = p.process_audio_human_like(TONE, turn_id="turn-1")
    b = p.process_audio_human_like(TONE)
    assert a["turn_id"] == "turn-1" and b["prev_trace_id"] == a["trace_id"]
    assert a["hearings"]["first"]["text"] == "ship" and a["hearings"]["second"]["text"] == "slip"
    assert p.vault.verify() == []
    lines = p.vault.path.read_text(encoding="utf-8").splitlines()
    p.vault.path.write_text(lines[0].replace("slip", "skip") + "\n" + lines[1] + "\n", encoding="utf-8")
    assert p.vault.verify() == [1]


# --------------------------------------------------------- nothing made up

def test_missing_recording_is_an_error(tmp_path):
    with pytest.raises(FileNotFoundError):
        ear(tmp_path).process_audio_human_like("not_there.wav")


def test_missing_whisper_is_an_error():
    with pytest.raises(WhisperUnavailable):
        WhisperTranscriber(model="no-such-model").listen(TONE)


def test_silence_is_nothing(tmp_path):
    t = ear(tmp_path).process_audio_human_like(np.zeros(SAMPLE_RATE, dtype=np.float32))
    assert t["nothing_heard"] and t["mode"] == "silence" and t["transcription"]["confidence"] is None


def test_split_words_are_joined():
    words = _join_pieces([(" is", 0, .1, .9), (" $15", .1, .4, .9), (",500", .4, .8, .6), (".", .8, .8, .7)])
    assert [w.text for w in words] == ["is", "$15,500."] and words[1].confidence == .6


def test_confused_sounds_come_from_the_dictionary():
    assert confused_phonemes("ship", "slip") == [("s", "sh"), ("l", "")]
    assert confused_phonemes("zzqx", "qqzx") == []


# ---------------------------------------------------------------- live audio

def test_stream_is_split_at_pauses(tmp_path):
    quiet = np.zeros(SAMPLE_RATE, dtype=np.float32)
    stream = np.concatenate([quiet, TONE, quiet, TONE, quiet])
    p = ear(tmp_path, *[heard("one")] * 4, cls=FastCochlearProcessor)
    results = list(p.process_chunked(stream[i:i + 1600] for i in range(0, stream.size, 1600)))
    assert len(results) == 2 and all(1.9 < r["duration_seconds"] < 3.2 for r in results)


def test_fast_path_only_when_familiar_and_sure(tmp_path):
    p = ear(tmp_path, heard("good morning"), heard("not now", **{"not": 0.5}), heard("not now"), heard("not now"),
            cls=FastCochlearProcessor)
    p.skg.data["speaker_acoustic_profiles"]["bryan"] = {"mastery_score": 0.9, "recordings_heard": 9,
                                                        "dominant_frequency": None, "common_mishearings": {}}
    p.skg.data["context_mastery"]["general"] = {"mastery_score": 0.9, "recordings_heard": 9,
                                                "words_doubted": 0, "words_heard": 9}
    assert p.process_utterance(TONE, speaker_id="bryan")["mode"] == "fast"
    assert p.process_utterance(TONE, speaker_id="bryan")["mode"] == "human_like"


# ------------------------------------------- real Whisper, real recording

@pytest.fixture(scope="module")
def real(tmp_path_factory):
    pytest.importorskip("whisper", reason="Whisper is not installed, so real speech was NOT tested")
    folder = tmp_path_factory.mktemp("real")
    return CochlearProcessorV3(str(folder / "skg.json"), HearingVault(str(folder / "v.jsonl")), seed=1)


def test_real_speech(real):
    t = real.process_audio_human_like(SAMPLE, {"topic": "reading"}, "reader")
    said = t["transcription"]["corrected"].lower()
    assert "apostle of the middle classes" in said and "welcome his gospel" in said
    scores = [w["confidence"] for w in t["transcription"]["words"]]
    assert len(set(scores)) > 5 and all(0 <= s <= 1 for s in scores)
    assert real.skg.data["speaker_acoustic_profiles"]["reader"]["dominant_frequency"] > 80


def test_real_whisper_hears_no_words_in_silence(real):
    assert real.process_audio_human_like(np.zeros(SAMPLE_RATE * 3, dtype=np.float32))["nothing_heard"]


def test_command_line(tmp_path):
    pytest.importorskip("whisper", reason="Whisper is not installed")
    env = {**os.environ, "COCHLEAR_SKG_PATH": str(tmp_path / "s.json"), "COCHLEAR_VAULT_PATH": str(tmp_path / "v.jsonl")}
    out = subprocess.run([sys.executable, os.path.join(HERE, "cochlear_processor_v3.py"), SAMPLE],
                         capture_output=True, text=True, encoding="utf-8", env=env)
    assert out.returncode == 0, out.stderr
    assert "Really said:" in out.stdout and "gospel" in out.stdout


if __name__ == "__main__":
    sys.exit(pytest.main([__file__, "-v", "-rs"]))
