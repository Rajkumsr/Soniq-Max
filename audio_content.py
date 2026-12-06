"""Local real-time acoustic DSP analyzer and Windows playback-loopback capture."""
from array import array
from dataclasses import dataclass
import logging
import math
import threading

logger = logging.getLogger(__name__)

SAMPLE_RATE = 48000
ANALYSIS_FRAMES = SAMPLE_RATE
SILENCE_RMS = 0.002
LOOPBACK_SAMPLE_RATE = 48000
DECIMATION_FACTOR = LOOPBACK_SAMPLE_RATE // 16000
LOOPBACK_ANALYSIS_FRAMES = ANALYSIS_FRAMES


class AudioBuffer:
    """Compact float32 buffer wrapper preserving shape/sequence duck-typing without NumPy."""

    __slots__ = ("_data", "_channels")

    def __init__(self, data=(), channels=1):
        self._channels = channels
        if isinstance(data, AudioBuffer):
            self._channels = data._channels
            self._data = array("f", data._data) if isinstance(data._data, array) else [list(row) for row in data._data]
        elif isinstance(data, array):
            self._data = array("f", data)
        elif channels == 1 and isinstance(data, (list, tuple)):
            if data and isinstance(data[0], (list, tuple)):
                self._channels = len(data[0])
                self._data = [list(row) for row in data]
            else:
                self._data = array("f", data)
        elif isinstance(data, memoryview):
            if data.ndim == 2:
                self._channels = data.shape[1]
            self._data = array("f", data.cast("B").cast("f"))
        else:
            self._data = array("f", data)

    @property
    def shape(self):
        if isinstance(self._data, array):
            if self._channels > 1:
                return (len(self._data) // self._channels, self._channels)
            return (len(self._data),)
        if self._data and isinstance(self._data[0], (list, tuple)):
            return (len(self._data), len(self._data[0]))
        return (len(self._data),)

    def __len__(self):
        if isinstance(self._data, array) and self._channels > 1:
            return len(self._data) // self._channels
        return len(self._data)

    def copy(self):
        return AudioBuffer(self)

    def extend_stereo(self, block):
        """Append stereo frames from an AudioBuffer, sequence, or buffer object into flat float32 array."""
        if not isinstance(self._data, array):
            flat = array("f")
            for row in self._data:
                flat.append(float(row[0]))
                flat.append(float(row[1]))
            self._data = flat
        self._channels = 2

        if isinstance(block, AudioBuffer):
            if isinstance(block._data, array):
                self._data.extend(block._data)
                return
            for row in block._data:
                self._data.append(float(row[0]))
                self._data.append(float(row[1]))
            return

        try:
            mv = memoryview(block)
        except TypeError:
            mv = None
        if mv is not None:
            try:
                if mv.ndim == 2 and mv.shape[1] == 2 and mv.c_contiguous:
                    if mv.format == "f":
                        self._data.frombytes(mv.tobytes())
                    else:
                        flat_mv = mv.cast("B").cast(mv.format)
                        try:
                            self._data.extend(float(v) for v in flat_mv)
                        finally:
                            flat_mv.release()
                    return
            finally:
                mv.release()

        for row in block:
            self._data.append(float(row[0]))
            self._data.append(float(row[1]))

    def discard_prefix_frames(self, frames):
        if isinstance(self._data, array) and frames > 0:
            del self._data[: frames * self._channels]

    def clear(self):
        if isinstance(self._data, array):
            del self._data[:]
        else:
            self._data.clear()

    def stereo_memoryview(self, frames=None):
        if isinstance(self._data, array) and self._channels == 2:
            total = len(self._data) // 2
            count = total if frames is None else min(frames, total)
            return memoryview(self._data)[: count * 2].cast("B").cast("f", shape=(count, 2))
        return None

    def window(self, frames):
        """Return a zero-copy prefix view of at most `frames` frames when array-backed."""
        if isinstance(self._data, array):
            count = min(int(frames), len(self))
            return _AudioWindow(self._data, self._channels, max(0, count))
        return self[:frames]

    def __iter__(self):
        if isinstance(self._data, array) and self._channels > 1:
            ch = self._channels
            data = self._data
            return ((data[i], data[i + 1]) for i in range(0, len(data), ch))
        return iter(self._data)

    def __getitem__(self, item):
        if isinstance(self._data, array) and self._channels > 1:
            ch = self._channels
            if isinstance(item, slice):
                start, stop, step = item.indices(len(self))
                if step == 1:
                    return AudioBuffer(self._data[start * ch : stop * ch], channels=ch)
                sliced = array("f")
                for idx in range(start, stop, step):
                    base = idx * ch
                    sliced.extend(self._data[base : base + ch])
                return AudioBuffer(sliced, channels=ch)
            if item < 0:
                item += len(self)
            base = item * ch
            return (self._data[base], self._data[base + 1])

        val = self._data[item]
        if isinstance(item, slice):
            return AudioBuffer(val)
        return val

    def __pow__(self, power):
        return AudioBuffer([x ** power for x in self])


class _AudioWindow:
    """Zero-copy read-only prefix view over an array-backed AudioBuffer."""

    __slots__ = ("_data", "_channels", "_frames")

    def __init__(self, data, channels, frames):
        self._data = data
        self._channels = channels
        self._frames = frames

    @property
    def shape(self):
        return (self._frames, self._channels) if self._channels > 1 else (self._frames,)

    def __len__(self):
        return self._frames

    def copy(self):
        return AudioBuffer(
            self._data[: self._frames * self._channels],
            channels=self._channels,
        )


@dataclass(frozen=True)
class AudioAnalysis:
    category: str
    category_score: float
    rms: float
    top_label: str
    top_score: float


class BiquadFilter:
    """Standard 2nd-order Audio EQ Cookbook biquad filter for real-time DSP."""

    def __init__(self, cutoff, q, sample_rate, filter_type="lowpass"):
        omega = 2.0 * math.pi * cutoff / sample_rate
        sn = math.sin(omega)
        cs = math.cos(omega)
        alpha = sn / (2.0 * q)
        a0 = 1.0 + alpha
        if filter_type == "lowpass":
            self.b0 = ((1.0 - cs) / 2.0) / a0
            self.b1 = (1.0 - cs) / a0
            self.b2 = ((1.0 - cs) / 2.0) / a0
        elif filter_type == "bandpass":
            self.b0 = alpha / a0
            self.b1 = 0.0
            self.b2 = -alpha / a0
        elif filter_type == "highpass":
            self.b0 = ((1.0 + cs) / 2.0) / a0
            self.b1 = -(1.0 + cs) / a0
            self.b2 = ((1.0 + cs) / 2.0) / a0
        else:
            raise ValueError(f"Unsupported filter type: {filter_type}")
        self.a1 = (-2.0 * cs) / a0
        self.a2 = (1.0 - alpha) / a0
        self.x1 = self.x2 = self.y1 = self.y2 = 0.0

    def process(self, in_sample):
        out = (
            self.b0 * in_sample
            + self.b1 * self.x1
            + self.b2 * self.x2
            - self.a1 * self.y1
            - self.a2 * self.y2
        )
        self.x2 = self.x1
        self.x1 = in_sample
        self.y2 = self.y1
        self.y1 = out
        return out


def downsample_48k_stereo_to_16k_mono(samples):
    """Anti-alias and downsample 48 kHz stereo to mono 16 kHz without NumPy or list boxing."""
    f1 = BiquadFilter(5500.0, 0.707, LOOPBACK_SAMPLE_RATE, "lowpass")
    f2 = BiquadFilter(5500.0, 0.707, LOOPBACK_SAMPLE_RATE, "lowpass")
    f1_proc = f1.process
    f2_proc = f2.process
    isfinite = math.isfinite
    step = DECIMATION_FACTOR

    mv = None
    owns_mv = False
    if isinstance(samples, AudioBuffer) and isinstance(samples._data, array):
        if samples._channels != 2:
            raise ValueError("Loopback input must be a frames-by-two-channels array.")
        mv = samples.stereo_memoryview()
        owns_mv = True
    elif not isinstance(samples, (list, tuple, AudioBuffer)):
        try:
            mv = memoryview(samples)
            owns_mv = not isinstance(samples, memoryview)
        except TypeError:
            mv = None

    if mv is not None:
        if mv.ndim != 2 or mv.shape[1] != 2:
            if owns_mv:
                mv.release()
            raise ValueError("Loopback input must be a frames-by-two-channels array.")
        n_frames = mv.shape[0]
        if n_frames == 0:
            if owns_mv:
                mv.release()
            return AudioBuffer()
        if mv.c_contiguous and mv.format in ("f", "d"):
            flat = mv.cast("B").cast(mv.format)
            try:
                out = array("f")
                for i in range(n_frames):
                    base = i * 2
                    l = flat[base]
                    r = flat[base + 1]
                    x = 0.0 if not (isfinite(l) and isfinite(r)) else (l + r) * 0.5
                    y = f2_proc(f1_proc(x))
                    if i % step == 0:
                        out.append(y)
                return AudioBuffer(out)
            finally:
                flat.release()
                if owns_mv:
                    mv.release()
        if owns_mv:
            mv.release()
        samples = samples.tolist() if hasattr(samples, "tolist") else list(samples)

    if isinstance(samples, (list, tuple, AudioBuffer)):
        if len(samples) > 0 and (not isinstance(samples[0], (list, tuple)) or len(samples[0]) != 2):
            raise ValueError("Loopback input must be a frames-by-two-channels array.")
    else:
        raise ValueError("Loopback input must be a frames-by-two-channels array.")

    if not samples or len(samples) == 0:
        return AudioBuffer()

    out = array("f")
    for i, s in enumerate(samples):
        l, r = float(s[0]), float(s[1])
        x = 0.0 if not (isfinite(l) and isfinite(r)) else (l + r) * 0.5
        y = f2_proc(f1_proc(x))
        if i % step == 0:
            out.append(y)

    return AudioBuffer(out)


def _classify_scores(scores, labels, rms, category_map=None):
    """Backwards-compatible helper for scoring unit tests."""
    if hasattr(scores, "tolist"):
        scores = scores.tolist()
    if not scores:
        raise ValueError("Scores must be a non-empty vector or matrix.")

    if isinstance(scores[0], (list, tuple)):
        num_rows = len(scores)
        num_cols = len(scores[0])
        mean_scores = [
            sum(scores[r][c] for r in range(num_rows)) / num_rows
            for c in range(num_cols)
        ]
    else:
        mean_scores = [float(s) for s in scores]

    if len(mean_scores) != len(labels) or not all(math.isfinite(s) for s in mean_scores):
        raise ValueError("Scores do not match labels.")

    top_index = max(range(len(mean_scores)), key=lambda i: mean_scores[i])
    top_label = labels[top_index]
    top_score = float(mean_scores[top_index])

    if rms < SILENCE_RMS or (top_label.casefold() == "silence" and top_score >= 0.5):
        return AudioAnalysis("silence", top_score, rms, top_label, top_score)

    if category_map:
        category_scores = {}
        for idx, label in enumerate(labels):
            cat = category_map.get(idx) or category_map.get(label.casefold())
            if cat and cat != "other":
                val = float(mean_scores[idx])
                if val > category_scores.get(cat, 0.0):
                    category_scores[cat] = val

        for cat in ("gaming", "speech", "cinema", "music"):
            if category_scores.get(cat, 0.0) >= 0.20:
                return AudioAnalysis(cat, category_scores[cat], rms, top_label, top_score)

    norm = [l.casefold() for l in labels]
    speech_indices = [i for i, l in enumerate(norm) if "speech" in l or "voice" in l]
    music_indices = [i for i, l in enumerate(norm) if "music" in l or "song" in l]
    s_score = max([mean_scores[i] for i in speech_indices], default=0.0)
    m_score = max([mean_scores[i] for i in music_indices], default=0.0)

    if s_score >= 0.20 and s_score > m_score:
        return AudioAnalysis("speech", s_score, rms, top_label, top_score)
    if m_score >= 0.20:
        return AudioAnalysis("music", m_score, rms, top_label, top_score)
    return AudioAnalysis("other", top_score, rms, top_label, top_score)


class LightweightDspClassifier:
    """
    Ultra-lightweight real-time acoustic DSP classifier.
    Computes spectral energy distribution, sub-bass ratio, vocal formant presence,
    and crest factor in pure Python with zero external C-dependencies.
    """

    def __init__(self, *args, **kwargs):
        self.labels = ["Silence", "Music", "Speech", "Cinema", "Gaming"]

    def analyze(self, samples, sample_rate=SAMPLE_RATE):
        if (
            isinstance(sample_rate, bool)
            or not isinstance(sample_rate, (int, float))
            or not math.isfinite(sample_rate)
            or sample_rate <= 10000
        ):
            raise ValueError(
                "Classifier requires a native sample rate above 10000 Hz."
            )

        if samples is None:
            return AudioAnalysis("silence", 1.0, 0.0, "Silence", 1.0)

        # Resolve compact zero-copy iterable without full-buffer list boxing
        is_stereo = False
        mv = None
        frame_limit = None
        if isinstance(samples, (AudioBuffer, _AudioWindow)):
            if len(samples) == 0:
                return AudioAnalysis("silence", 1.0, 0.0, "Silence", 1.0)
            if isinstance(samples._data, array):
                if samples._channels == 2:
                    is_stereo = True
                elif samples._channels != 1:
                    raise ValueError("Audio must be mono or a frames-by-channels array.")
                seq = samples._data
                if isinstance(samples, _AudioWindow):
                    frame_limit = samples._frames
            else:
                if isinstance(samples._data[0], (list, tuple)):
                    if len(samples._data[0]) != 2:
                        raise ValueError("Audio must be mono or a frames-by-channels array.")
                    is_stereo = True
                seq = samples._data
        elif isinstance(samples, (list, tuple)):
            if len(samples) == 0:
                return AudioAnalysis("silence", 1.0, 0.0, "Silence", 1.0)
            if isinstance(samples[0], (list, tuple)):
                if len(samples[0]) != 2:
                    raise ValueError("Audio must be mono or a frames-by-channels array.")
                is_stereo = True
            seq = samples
        else:
            try:
                mv = memoryview(samples)
            except TypeError:
                mv = None
            if mv is not None:
                if mv.shape[0] == 0:
                    return AudioAnalysis("silence", 1.0, 0.0, "Silence", 1.0)
                if mv.ndim == 2:
                    if mv.shape[1] != 2:
                        raise ValueError("Audio must be mono or a frames-by-channels array.")
                    is_stereo = True
                elif mv.ndim != 1:
                    raise ValueError("Audio must be mono or a frames-by-channels array.")
                seq = mv.cast("B").cast(mv.format) if mv.c_contiguous and mv.format in ("f", "d") else (
                    samples.tolist() if hasattr(samples, "tolist") else list(samples)
                )
            else:
                if hasattr(samples, "tolist"):
                    samples = samples.tolist()
                if not samples or len(samples) == 0:
                    return AudioAnalysis("silence", 1.0, 0.0, "Silence", 1.0)
                if isinstance(samples[0], (list, tuple)):
                    if len(samples[0]) != 2:
                        raise ValueError("Audio must be mono or a frames-by-channels array.")
                    is_stereo = True
                seq = samples

        bass_filter = BiquadFilter(100.0, 0.7, sample_rate, "bandpass")
        vocal_filter = BiquadFilter(1400.0, 0.55, sample_rate, "bandpass")
        high_filter = BiquadFilter(5000.0, 0.7, sample_rate, "highpass")
        bass_proc = bass_filter.process
        vocal_proc = vocal_filter.process
        high_proc = high_filter.process
        isfinite = math.isfinite

        sum_sq = 0.0
        peak = 0.0
        bass_energy = 0.0
        vocal_energy = 0.0
        high_energy = 0.0

        try:
            if is_stereo and isinstance(seq, (array, memoryview)):
                n = frame_limit if frame_limit is not None else len(seq) // 2
                for i in range(0, n * 2, 2):
                    x = (float(seq[i]) + float(seq[i + 1])) * 0.5
                    if not isfinite(x):
                        x = 0.0
                    elif x > 1.0:
                        x = 1.0
                    elif x < -1.0:
                        x = -1.0
                    sum_sq += x * x
                    ax = x if x >= 0.0 else -x
                    if ax > peak:
                        peak = ax
                    by = bass_proc(x)
                    bass_energy += by * by
                    vy = vocal_proc(x)
                    vocal_energy += vy * vy
                    hy = high_proc(x)
                    high_energy += hy * hy
            elif is_stereo:
                n = len(seq)
                for s in seq:
                    x = (float(s[0]) + float(s[1])) * 0.5
                    if not isfinite(x):
                        x = 0.0
                    elif x > 1.0:
                        x = 1.0
                    elif x < -1.0:
                        x = -1.0
                    sum_sq += x * x
                    ax = x if x >= 0.0 else -x
                    if ax > peak:
                        peak = ax
                    by = bass_proc(x)
                    bass_energy += by * by
                    vy = vocal_proc(x)
                    vocal_energy += vy * vy
                    hy = high_proc(x)
                    high_energy += hy * hy
            else:
                n = frame_limit if frame_limit is not None else len(seq)
                limit = n
                for idx, s in enumerate(seq):
                    if idx >= limit:
                        break
                    x = float(s)
                    if not isfinite(x):
                        x = 0.0
                    elif x > 1.0:
                        x = 1.0
                    elif x < -1.0:
                        x = -1.0
                    sum_sq += x * x
                    ax = x if x >= 0.0 else -x
                    if ax > peak:
                        peak = ax
                    by = bass_proc(x)
                    bass_energy += by * by
                    vy = vocal_proc(x)
                    vocal_energy += vy * vy
                    hy = high_proc(x)
                    high_energy += hy * hy
        finally:
            if isinstance(seq, memoryview):
                seq.release()
            if mv is not None and not isinstance(samples, memoryview):
                mv.release()

        if n == 0:
            return AudioAnalysis("silence", 1.0, 0.0, "Silence", 1.0)

        rms = math.sqrt(sum_sq / n)
        if rms < SILENCE_RMS:
            return AudioAnalysis("silence", 1.0, rms, "Silence", 1.0)

        crest = peak / (rms + 1e-9)

        total_power = sum_sq + 1e-12
        bass_ratio = bass_energy / total_power
        vocal_ratio = vocal_energy / total_power
        high_ratio = high_energy / total_power

        # 1. Impulsive transient spikes (Gunshots, explosions, impact cues in games)
        # Note: In gaming, gunshots occur against low ambient backgrounds with low spectral spread.
        # In music (e.g. EDM snare rolls, builds), transients are surrounded by high-frequency synth/sparkle.
        if crest > 7.5 and high_ratio < 0.10 and bass_ratio < 0.10:
            return AudioAnalysis("gaming", min(1.0, crest / 10.0), rms, "Dynamic Impact", 0.90)

        # 2. Pure human speech (Podcasts, meetings, calls)
        # Real speech has vocal formants, but negligible sub-bass (< 80 Hz) AND negligible high-frequency air (> 4 kHz).
        # Vocal songs (e.g., Manali Trance intro) have shimmering synth pads, breath air, and reverb tail (high_ratio >= 0.05).
        if vocal_ratio > 0.40 and bass_ratio < 0.08 and high_ratio < 0.05:
            return AudioAnalysis("speech", min(1.0, vocal_ratio), rms, "Dialogue / Voice", vocal_ratio)

        # 3. Music: Sub-bass, electronic hi-hats/synths, or singing with atmospheric air
        if bass_ratio >= 0.08 or high_ratio >= 0.10 or (vocal_ratio > 0.35 and high_ratio >= 0.05):
            score = min(1.0, max((bass_ratio + high_ratio) * 2.0, 0.70))
            return AudioAnalysis("music", score, rms, "Music / Audio Track", score)

        # 4. Cinema: Cinematic balance (Dialogue + background score/ambience)
        return AudioAnalysis("cinema", max(0.5, vocal_ratio), rms, "Cinema / Media", max(0.5, vocal_ratio))






class AudioContentMonitor:
    """Capture short playback-loopback blocks and analyze them with zero-latency DSP."""

    def __init__(self, on_result=None, on_status=None):
        self._on_result = on_result
        self._on_status = on_status
        self._enabled_event = threading.Event()
        self._shutdown_event = threading.Event()
        self._reconnect_event = threading.Event()
        self._lock = threading.Lock()
        self._latest_result = None
        self._thread = None

    @property
    def latest_result(self):
        with self._lock:
            return self._latest_result

    def start(self):
        with self._lock:
            self._latest_result = None
        self._enabled_event.set()
        if self._thread and self._thread.is_alive():
            self._reconnect_event.set()
            return
        self._shutdown_event.clear()
        self._thread = threading.Thread(
            target=self._capture_loop,
            name="SONIQ MAX audio content monitor",
            daemon=True,
        )
        self._thread.start()

    def stop(self):
        self._enabled_event.clear()
        self._reconnect_event.set()
        with self._lock:
            self._latest_result = None
        self._report_status("Audio analysis paused.")

    def shutdown(self):
        self.stop()
        self._shutdown_event.set()

    def reconnect(self):
        self._reconnect_event.set()

    def _report_status(self, message):
        if self._on_status:
            self._on_status(message)

    def _capture_loop(self):
        try:
            import soundcard as sc
        except ImportError:
            message = "Audio analysis unavailable: install the 'soundcard' package."
            logger.exception(message)
            self._report_status(message)
            return

        classifier = None
        while not self._shutdown_event.is_set():
            if not self._enabled_event.wait(0.25):
                continue
            try:
                if classifier is None:
                    classifier = LightweightDspClassifier()
                speaker = sc.default_speaker()
                if speaker is None:
                    raise RuntimeError("Windows has no active default playback device.")
                speaker_name = str(speaker.name)
                loopback = sc.get_microphone(
                    id=speaker_name,
                    include_loopback=True,
                )
                self._report_status(f"DSP acoustic monitor: {speaker_name}")
                self._reconnect_event.clear()
                with loopback.recorder(
                    samplerate=LOOPBACK_SAMPLE_RATE,
                    channels=[0, 1],
                    blocksize=4096,
                ) as recorder:
                    blocks_since_device_check = 0
                    while (
                        self._enabled_event.is_set()
                        and not self._shutdown_event.is_set()
                        and not self._reconnect_event.is_set()
                    ):
                        samples = recorder.record(numframes=LOOPBACK_ANALYSIS_FRAMES)
                        if not self._enabled_event.is_set() or self._shutdown_event.is_set():
                            break
                        result = classifier.analyze(samples, LOOPBACK_SAMPLE_RATE)
                        with self._lock:
                            self._latest_result = result
                        if self._on_result:
                            self._on_result(result)

                        blocks_since_device_check += 1
                        if blocks_since_device_check >= 5:
                            blocks_since_device_check = 0
                            current_speaker = sc.default_speaker()
                            if current_speaker is None or str(current_speaker.name) != speaker_name:
                                self._reconnect_event.set()
            except Exception as error:
                if self._shutdown_event.is_set():
                    break
                if self._enabled_event.is_set():
                    logger.warning("Playback loopback analysis failed: %s", error, exc_info=True)
                    self._report_status(f"Audio analysis unavailable: {error}")
                    self._shutdown_event.wait(5.0)

        self._report_status("Audio analysis stopped.")
