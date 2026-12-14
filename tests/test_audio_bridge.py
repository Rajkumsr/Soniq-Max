"""
Tests for AudioBridge and VstDirectEngine.
Verifies hardware device discovery, parameter dispatching, and pure-math VST DSP processing.
"""

import math
import os
import pytest

from audio_bridge import (
    AudioBridge,
    VstDirectEngine,
    PARAM_BASS_BOOST,
    PARAM_CLARITY,
    PARAM_SPATIAL,
    PARAM_LIMITER,
    PARAM_MASTER_GAIN,
    PARAM_SPATIAL_MODE,
    PARAM_PREAMP,
    PARAM_EQ_ENABLE,
    PARAM_EQ_1KHZ,
    PARAM_SPEAKER_HPF,
)


def test_device_discovery():
    devs = AudioBridge.get_audio_devices()
    assert "inputs" in devs
    assert "outputs" in devs
    assert isinstance(devs["inputs"], list)
    assert isinstance(devs["outputs"], list)


def test_find_physical_output():
    phys = AudioBridge.find_physical_output()
    assert phys is not None
    assert isinstance(phys, int)


def test_vst_engine_loading_and_processing_pure_math():
    dll_path = os.path.join(os.path.dirname(__file__), "..", "vst", "bin", "SoniqVSTPlugin.dll")
    if not os.path.isfile(dll_path):
        pytest.skip("SoniqVSTPlugin.dll not found in vst/bin/")

    engine = VstDirectEngine(dll_path, sample_rate=48000, max_block_size=1024)
    assert engine.plugin is not None

    # Verify parameter writes and reads
    engine.set_param(PARAM_BASS_BOOST, 0.75)
    assert pytest.approx(engine.get_param(PARAM_BASS_BOOST), 0.01) == 0.75

    engine.set_param(PARAM_CLARITY, 0.50)
    assert pytest.approx(engine.get_param(PARAM_CLARITY), 0.01) == 0.50

    # Process test block with pure math
    in_l = [math.sin(2.0 * math.pi * 60.0 * (i / 48000.0)) for i in range(512)]
    in_r = [math.sin(2.0 * math.pi * 60.0 * (i / 48000.0)) for i in range(512)]

    out_l, out_r = engine.process(in_l, in_r)
    assert len(out_l) == 512
    assert len(out_r) == 512
    assert not any(math.isnan(x) for x in out_l)
    assert not any(math.isnan(x) for x in out_r)

    engine.close()


def test_audio_bridge_profile_update():
    bridge = AudioBridge()
    profile = {
        "bass": 60.0,
        "clarity": 80.0,
        "spatial": 45.0,
        "volume": 90.0,
    }
    bridge.update_from_profile(profile, is_headphone=True, master_effects_on=True)
    assert pytest.approx(bridge.param_bass, 0.001) == 0.60
    assert pytest.approx(bridge.param_clarity, 0.001) == 0.80
    assert pytest.approx(bridge.param_spatial, 0.001) == 0.45
    assert pytest.approx(bridge.param_volume, 0.001) == 0.90
    assert bridge.is_headphone is True
    assert bridge.master_effects_on is True

    # Test master effects toggle off (clean bypass)
    bridge.update_from_profile(profile, is_headphone=True, master_effects_on=False)
    assert bridge.master_effects_on is False

    # External subwoofer / full-range speaker override must bypass 65 Hz HPF without enabling headphone HRTF
    bridge.update_from_profile(
        profile, is_headphone=False, master_effects_on=True, force_full_range=True
    )
    assert bridge.is_headphone is False
    assert bridge.force_full_range is True
    if bridge.vst_engine:
        assert pytest.approx(bridge.vst_engine.get_param(PARAM_SPEAKER_HPF), 0.01) == 0.0
        assert pytest.approx(bridge.vst_engine.get_param(PARAM_SPATIAL_MODE), 0.01) == 0.0
    bridge.close()


def test_vst_eq_and_preamp_parameters():
    dll_path = os.path.join(os.path.dirname(__file__), "..", "vst", "bin", "SoniqVSTPlugin.dll")
    if not os.path.isfile(dll_path):
        pytest.skip("SoniqVSTPlugin.dll not found in vst/bin/")

    engine = VstDirectEngine(dll_path, sample_rate=48000, max_block_size=1024)
    engine.set_param(PARAM_PREAMP, -3.5)
    assert pytest.approx(engine.get_param(PARAM_PREAMP), 0.01) == -3.5

    engine.set_param(PARAM_EQ_ENABLE, 1.0)
    assert pytest.approx(engine.get_param(PARAM_EQ_ENABLE), 0.01) == 1.0

    engine.set_param(PARAM_EQ_1KHZ, 4.5)
    assert pytest.approx(engine.get_param(PARAM_EQ_1KHZ), 0.01) == 4.5

    engine.set_param(PARAM_SPEAKER_HPF, 1.0)
    assert pytest.approx(engine.get_param(PARAM_SPEAKER_HPF), 0.01) == 1.0
    engine.close()


def test_audio_callback_zero_numpy_interleaved_buffers():
    from array import array
    bridge = AudioBridge()
    if bridge.vst_engine is None:
        pytest.skip("SoniqVSTPlugin.dll not available")

    frames = 256
    in_arr = array("f", [0.25 * math.sin(2.0 * math.pi * 100.0 * (i // 2) / 48000.0) for i in range(frames * 2)])
    out_arr = array("f", [0.0] * (frames * 2))
    in_mv = memoryview(in_arr).cast("B").cast("f", shape=(frames, 2))
    out_mv = memoryview(out_arr).cast("B").cast("f", shape=(frames, 2))

    bridge.update_from_profile({"bass": 50.0, "clarity": 40.0, "spatial": 20.0, "volume": 0.0}, master_effects_on=True)
    bridge._audio_callback(in_mv, out_mv, frames, None, None)
    assert any(abs(v) > 0.0 for v in out_arr)
    assert all(math.isfinite(v) for v in out_arr)

    # Bypass path copies input directly without modification
    out_bypass = array("f", [0.0] * (frames * 2))
    out_bypass_mv = memoryview(out_bypass).cast("B").cast("f", shape=(frames, 2))
    bridge.master_effects_on = False
    bridge._audio_callback(in_mv, out_bypass_mv, frames, None, None)
    assert list(out_bypass) == list(in_arr)
    bridge.close()
