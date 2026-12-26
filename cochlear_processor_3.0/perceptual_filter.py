import numpy as np
from scipy.signal import butter, lfilter
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

BASELINE_SENSITIVITY = {
    # Human hearing: strongest at 2-5 kHz, weaker at the extremes
    20: 0.10, 100: 0.30, 500: 0.60, 2000: 1.0,
    5000: 1.0, 10000: 0.70, 15000: 0.40, 20000: 0.15,
}


@dataclass
class PerceptualState:
    attention_level: float = 0.75         # 0.0-1.0 (fatigued to hyper-focused)
    frequency_sensitivity: Dict[float, float] = field(default_factory=lambda: dict(BASELINE_SENSITIVITY))


class HumanPerceptualFilter:
    """
    Simulates biological hearing limits and attention, so she can mishear on purpose.

    This only ever changes a copy of the audio. The recording itself is kept clean
    so she can go back and listen again.
    """

    def __init__(self, sample_rate: int = 16000, seed: Optional[int] = None):
        self.sample_rate = sample_rate
        self.rng = np.random.default_rng(seed)
        self.baseline_attention = 0.75
        self.baseline_sensitivity = dict(BASELINE_SENSITIVITY)
        self.state = PerceptualState()

    def reset_state(self):
        """Each recording starts from her baseline, so attention cannot creep up or fade away."""
        self.state.attention_level = self.baseline_attention
        self.state.frequency_sensitivity = dict(self.baseline_sensitivity)

    def apply_perceptual_filter(self, audio_chunk: np.ndarray,
                                attention_override: Optional[float] = None) -> Tuple[np.ndarray, Dict]:
        if attention_override is not None:
            self.state.attention_level = attention_override
        self.state.attention_level = float(np.clip(self.state.attention_level, 0.05, 1.0))

        filtered = np.array(audio_chunk, dtype=np.float64)          # never the caller's audio
        filtered = self._frequency_masking(filtered)                # 1. ear sensitivity
        filtered = self._attention_gate(filtered)                   # 2. attention
        filtered = self._temporal_smearing(filtered)                # 3. blurring when tired
        filtered, lapses = self._simulated_dropout(filtered)        # 4. moments she missed

        return filtered.astype(np.float32), {
            "attention_level": self.state.attention_level,
            "dropouts": lapses,
            "frequency_band_attenuation": self._calculate_attenuation(),
        }

    def _frequency_masking(self, audio: np.ndarray) -> np.ndarray:
        if audio.size < 2:
            return audio
        freqs = np.fft.rfftfreq(audio.size, 1 / self.sample_rate)
        return np.fft.irfft(np.fft.rfft(audio) * self._interpolate_sensitivity(freqs), n=audio.size)

    def _attention_gate(self, audio: np.ndarray) -> np.ndarray:
        return audio * (0.7 + self.state.attention_level * 0.3)

    def _temporal_smearing(self, audio: np.ndarray) -> np.ndarray:
        if self.state.attention_level < 0.5:
            b, a = butter(2, 0.5)
            return lfilter(b, a, audio)
        return audio

    def _simulated_dropout(self, audio: np.ndarray) -> Tuple[np.ndarray, List[Dict]]:
        """
        Moments she missed. The less attention she has, the more there are and the
        longer they last. At her normal attention (0.75) this is the original
        2% in 20 ms pieces; at full attention there are none.
        """
        attention = self.state.attention_level
        rate = 0.08 * (1.0 - attention)
        duration_ms = 20.0 + 300.0 * max(0.0, 0.75 - attention)
        length = int(duration_ms / 1000 * self.sample_rate)
        lapses: List[Dict] = []
        if length < 1 or audio.size <= length:
            return audio, lapses
        for _ in range(int(round(audio.size * rate / length))):
            start = int(self.rng.integers(0, audio.size - length))
            audio[start:start + length] = 0
            lapses.append({"start_ms": round(start * 1000 / self.sample_rate, 1),
                           "duration_ms": round(duration_ms, 1)})
        return audio, sorted(lapses, key=lambda d: d["start_ms"])

    def _calculate_attenuation(self) -> Dict:
        return {f"{f}Hz": round(1.0 - s, 3) for f, s in sorted(self.state.frequency_sensitivity.items())}

    def _interpolate_sensitivity(self, freqs):
        points = sorted(self.state.frequency_sensitivity.items())
        return np.interp(freqs, [p[0] for p in points], [p[1] for p in points], left=points[0][1], right=0.1)
