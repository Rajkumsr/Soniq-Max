import copy
import os
import tempfile
import time
import unittest
from pathlib import Path

from constants import (
    DEFAULT_PROFILES,
    SENSE_LOCAL_MUSIC_PROCESSES,
    resolve_sense_profile,
    should_classify_browser_audio,
    validate_profile_data,
)
from export_system_apo import (
    MANAGED_CONFIG_NAME,
    generate_apo_config,
    estimate_peak_filter_gain_db,
    install_apo_config,
    profile_filter_values,
)


class ProfileValidationTests(unittest.TestCase):
    def test_builtin_profiles_are_valid(self):
        self.assertEqual(list(DEFAULT_PROFILES.keys()), ["music", "movie", "gaming"])
        for profile in DEFAULT_PROFILES.values():
            validate_profile_data(profile)

    def test_rejects_invalid_eq_gain(self):
        profile = copy.deepcopy(DEFAULT_PROFILES["movie"])
        profile["eq"][0] = 13
        with self.assertRaisesRegex(ValueError, "between -12 and \\+12"):
            validate_profile_data(profile)

    def test_rejects_boolean_as_numeric_value(self):
        profile = copy.deepcopy(DEFAULT_PROFILES["movie"])
        profile["bass"] = True
        with self.assertRaisesRegex(ValueError, "must be a number"):
            validate_profile_data(profile)

    def test_soniq_sense_assignments_override_detected_category_defaults(self):
        assignments = {
            "gaming": "gaming",
            "music": "movie",
            "speech": "movie",
            "other": "music",
        }

        self.assertEqual(resolve_sense_profile("gaming", assignments), "gaming")
        self.assertEqual(resolve_sense_profile("fps_gaming", assignments), "gaming")
        self.assertEqual(resolve_sense_profile("music", assignments), "movie")
        self.assertEqual(resolve_sense_profile("bass_beast", assignments), "movie")
        self.assertEqual(resolve_sense_profile("voice", assignments), "movie")
        self.assertEqual(resolve_sense_profile("voice_meeting", assignments), "movie")
        self.assertEqual(resolve_sense_profile("voice", {"speech": "voice"}), "movie")
        self.assertEqual(resolve_sense_profile("other", assignments), "music")
        self.assertEqual(resolve_sense_profile("unknown_target", assignments), "unknown_target")

    def test_soniq_sense_runs_content_classifier_only_for_browser_sessions(self):
        self.assertTrue(should_classify_browser_audio(["chrome.exe"]))
        self.assertTrue(should_classify_browser_audio(["other.exe", "msedge.exe"]))
        self.assertFalse(should_classify_browser_audio([]))
        self.assertFalse(
            should_classify_browser_audio(["chrome.exe", "spotify.exe"])
        )
        for process_name in SENSE_LOCAL_MUSIC_PROCESSES:
            with self.subTest(process_name=process_name):
                self.assertFalse(should_classify_browser_audio([process_name]))


class ApoConfigTests(unittest.TestCase):
    def test_selected_profile_values_do_not_depend_on_old_slider_values(self):
        profile = DEFAULT_PROFILES["movie"]
        values = profile_filter_values(
            profile,
            {"bass": True, "clarity": True, "spatial": True, "volume": True},
        )

        self.assertEqual(values["bass_boost"], profile["bass"] / 100)
        self.assertEqual(values["clarity"], profile["clarity"] / 100)
        self.assertEqual(values["spatial_width"], profile["spatial"] / 100)
        self.assertEqual(values["volume_boost_db"], profile["volume"])

    def test_disabled_effects_generate_neutral_filter_values(self):
        values = profile_filter_values(
            DEFAULT_PROFILES["movie"],
            {"bass": False, "clarity": False, "spatial": False, "volume": False},
        )

        self.assertEqual(
            values,
            {
                "bass_boost": 0.0,
                "clarity": 0.0,
                "spatial_width": 1.0,
                "volume_boost_db": 0.0,
            },
        )

    def test_generates_speaker_and_headphone_configs(self):
        gains = [0.0] * 10
        speaker = generate_apo_config("Test", gains, 0.5, 0.5, 1.5, 4.0, device_effects_active=False)
        headphones = generate_apo_config(
            "Test", gains, 0.5, 0.5, 1.5, 4.0, is_headphone=True, device_effects_active=False
        )

        self.assertIn("Filter: ON HP Fc 65 Hz", speaker)
        self.assertNotIn("Filter: ON HP Fc 65 Hz", headphones)
        self.assertIn("static eq with estimated peak headroom compensation", speaker.lower())
        self.assertIn("no dynamic limiter or compressor", speaker.lower())
        self.assertIn("does not synthesize harmonics", speaker.lower())
        self.assertIn("no haas delay", speaker.lower())
        self.assertIn("Filter: ON LSC 6 dB Fc 200 Hz", speaker)
        self.assertIn("Filter: ON PK Fc 2800 Hz", speaker)

    def test_peak_headroom_covers_combined_eq_bass_voice_and_spatial_filters(self):
        gains = [6.0, 5.0, 4.0, 3.0, 2.0, 3.0, 5.0, 6.0, 4.0, 2.0]
        bass = 0.8
        clarity = 0.9
        width = 2.5
        target_boost = 6.0

        estimated_peak = estimate_peak_filter_gain_db(
            gains, bass, clarity, width, is_headphone=False
        )
        config = generate_apo_config(
            "Headroom Test", gains, bass, clarity, width, target_boost
        )
        preamp_line = next(line for line in config.splitlines() if line.startswith("Preamp:"))
        applied_preamp = float(preamp_line.split()[1])

        self.assertGreater(estimated_peak, 0.0)
        self.assertLessEqual(applied_preamp + estimated_peak, target_boost + 0.1)
        self.assertIn("Copy: L=", config)

    def test_builtin_profiles_receive_headroom_for_their_generated_effects(self):
        for profile in DEFAULT_PROFILES.values():
            with self.subTest(profile=profile["title"]):
                bass = profile["bass"] / 100
                clarity = profile["clarity"] / 100
                width = profile["spatial"] / 100
                estimated_peak = estimate_peak_filter_gain_db(
                    profile["eq"], bass, clarity, width, is_headphone=False
                )
                config = generate_apo_config(
                    profile["title"],
                    profile["eq"],
                    bass,
                    clarity,
                    width,
                    profile["volume"],
                )
                preamp_line = next(
                    line for line in config.splitlines() if line.startswith("Preamp:")
                )
                applied_preamp = float(preamp_line.split()[1])

                self.assertLessEqual(
                    applied_preamp + estimated_peak,
                    profile["volume"] + 0.1,
                )

    def test_flat_profile_preserves_requested_output_target(self):
        target_boost = 3.0
        config = generate_apo_config(
            "Flat", [0.0] * 10, 0.0, 0.0, 1.0, target_boost
        )

        preamp_line = next(line for line in config.splitlines() if line.startswith("Preamp:"))
        self.assertEqual(float(preamp_line.split()[1]), target_boost)

    def test_rejects_invalid_eq_shape_and_out_of_range_input(self):
        with self.assertRaisesRegex(ValueError, "exactly 10 gains"):
            generate_apo_config("Test", [0.0], 0.0, 0.0, 1.0, 0.0)
        with self.assertRaisesRegex(ValueError, "Bass level"):
            generate_apo_config("Test", [0.0] * 10, 1.1, 0.0, 1.0, 0.0)
        with self.assertRaisesRegex(ValueError, "line breaks"):
            generate_apo_config("Test\nPreamp: +20 dB", [0.0] * 10, 0.0, 0.0, 1.0, 0.0)

    def test_checked_in_local_config_matches_gaming_profile(self):
        profile = DEFAULT_PROFILES["gaming"]
        expected = generate_apo_config(
            "Gaming",
            profile["eq"],
            profile["bass"] / 100,
            profile["clarity"] / 100,
            profile["spatial"] / 100,
            profile["volume"],
            device_effects_active=True,
        )
        actual = (Path(__file__).resolve().parents[1] / "SONIQ_APO_Config.txt").read_text(
            encoding="utf-8"
        )
        self.assertEqual(actual, expected)

    def test_install_preserves_existing_config_and_is_idempotent(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            main_config = os.path.join(temp_dir, "config.txt")
            original = "\ufeff# User filters\nPreamp: -1 dB\n"
            with open(main_config, "w", encoding="utf-8") as stream:
                stream.write(original)

            managed_path = install_apo_config(main_config, "Preamp: +1 dB\n")
            with open(main_config, "r", encoding="utf-8") as stream:
                first_result = stream.read()

            install_apo_config(main_config, "Preamp: +2 dB\n")
            with open(main_config, "r", encoding="utf-8") as stream:
                second_result = stream.read()
            with open(managed_path, "r", encoding="utf-8") as stream:
                managed_content = stream.read()

            self.assertTrue(os.path.isfile(managed_path))
            self.assertTrue(managed_path.endswith(MANAGED_CONFIG_NAME))
            self.assertIn(original, first_result)
            self.assertEqual(first_result.count("Include: SONIQ_MAX_Config.txt"), 1)
            self.assertEqual(second_result.count("Include: SONIQ_MAX_Config.txt"), 1)
            self.assertIn("Preamp: +2 dB", managed_content)

    def test_vst_plugin_directive_generation(self):
        config = generate_apo_config(
            "VST Test",
            [0.0] * 10,
            0.5,
            0.5,
            1.2,
            2.0,
            vst_plugins=["VSTPlugins\\SoniqVSTPlugin.dll"]
        )
        self.assertIn("# Native VST Plugin Processing", config)
        self.assertIn('VSTPlugin: Library "VSTPlugins\\SoniqVSTPlugin.dll"', config)
        self.assertIn("Bass 0.5000", config)
        self.assertIn("Clarity 0.5000", config)
        self.assertIn("Limiter 1.0", config)
        self.assertIn("DeviceEffectsActive 1.0", config)

    def test_vst_mode_eliminates_duplicate_processing(self):
        # In VST mode, SoniqVSTPlugin owns all 10-band EQ, Preamp, bass, clarity, and spatial processing.
        # All duplicate APO filters and preamps must be completely omitted to prevent double-filtering!
        config = generate_apo_config(
            "VST Mode No Duplication",
            [2.0, 1.0, 0.0, 0.0, 0.0, 0.0, 0.0, 1.0, 2.0, 3.0],
            bass_boost=0.75,
            clarity=0.85,
            spatial_width=1.65,
            volume_boost_db=4.0,
            vst_plugins=["VSTPlugins\\SoniqVSTPlugin.dll"]
        )
        # Duplicate EQ, Preamp, and HP filters MUST NOT be present in APO
        self.assertNotIn("Filter: ON PK", config)
        self.assertNotIn("Preamp: ", config)
        self.assertNotIn("Filter: ON HP", config)

        # VST directive MUST be present with complete parameter set
        self.assertIn('VSTPlugin: Library "VSTPlugins\\SoniqVSTPlugin.dll"', config)
        self.assertIn("Bass 0.7500", config)
        self.assertIn("Clarity 0.8500", config)
        self.assertIn("EQ32Hz +2.0", config)
        self.assertIn("EQ16kHz +3.0", config)
        self.assertIn("Preamp ", config)
        self.assertIn("EQEnable 1.0", config)
        self.assertIn("SpeakerHPF 1.0", config)
        self.assertIn("DeviceEffectsActive 1.0", config)

        # Static tone shaping MUST be omitted (no duplicate processing!)
        self.assertNotIn("Filter: ON LSC 6 dB Fc 200 Hz", config)
        self.assertNotIn("Filter: ON PK Fc 150 Hz", config)
        self.assertNotIn("Filter: ON PK Fc 2800 Hz", config)
        self.assertNotIn("Filter: ON HSC 6 dB Fc 7000 Hz", config)
        self.assertNotIn("Copy: L=", config)

    def test_apo_only_mode_preserves_static_tone_shaping(self):
        # In APO-only mode (vst_plugins=None), static approximations are active
        config = generate_apo_config(
            "APO Only Mode",
            [0.0] * 10,
            bass_boost=0.75,
            clarity=0.85,
            spatial_width=1.65,
            volume_boost_db=4.0,
            vst_plugins=None
        )
        self.assertIn("Filter: ON LSC 6 dB Fc 200 Hz", config)
        self.assertIn("Filter: ON PK Fc 150 Hz", config)
        self.assertIn("Filter: ON PK Fc 2800 Hz", config)
        self.assertIn("Filter: ON HSC 6 dB Fc 7000 Hz", config)
        self.assertIn("Copy: L=", config)
        self.assertNotIn("VSTPlugin: Library", config)

    def test_install_avoids_unnecessary_rewrites(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            main_config = os.path.join(temp_dir, "config.txt")
            content = "Preamp: -1.0 dB\n"
            managed_path = install_apo_config(main_config, content)
            initial_mtime = os.path.getmtime(managed_path)

            time.sleep(0.05)
            # Re-install identical content
            install_apo_config(main_config, content)
            second_mtime = os.path.getmtime(managed_path)

            self.assertEqual(initial_mtime, second_mtime)

    def test_install_creates_main_config_without_replacing_managed_file(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            main_config = os.path.join(temp_dir, "config.txt")
            managed_path = install_apo_config(main_config, "Preamp: 0 dB\n")

            self.assertTrue(os.path.isfile(main_config))
            self.assertTrue(os.path.isfile(managed_path))
            self.assertIn(
                "Include: SONIQ_MAX_Config.txt",
                Path(main_config).read_text(encoding="utf-8"),
            )

    def test_windows_device_effects_auto_fallback_apo_generation(self):
        # Case A: Device Default Effects = ON (Realtek/Windows enhancements running)
        cfg_on = generate_apo_config(
            "Effects ON Mode",
            [0.0] * 10,
            bass_boost=0.5,
            clarity=0.5,
            spatial_width=1.2,
            volume_boost_db=3.0,
            device_effects_active=True,
            vst_plugins=None,
        )
        self.assertIn("Windows Device Default Effects: Enabled (SoniqMax Optimized)", cfg_on)
        self.assertIn("speaker protection handled by OEM driver", cfg_on)
        self.assertNotIn("Filter: ON HP Fc 65 Hz", cfg_on)

        # Case B: Device Default Effects = OFF (Auto-fallback mode engages)
        cfg_off = generate_apo_config(
            "Effects OFF Mode",
            [0.0] * 10,
            bass_boost=0.5,
            clarity=0.5,
            spatial_width=1.2,
            volume_boost_db=3.0,
            device_effects_active=False,
            vst_plugins=None,
        )
        self.assertIn("Windows Device Default Effects: Disabled (Auto-Fallback Limiter & 65Hz HPF Engaged)", cfg_off)
        self.assertIn("Filter: ON HP Fc 65 Hz", cfg_off)

        # Case C: Headphones with Device Default Effects = OFF (limiter only, 65 Hz HPF stays off)
        cfg_hp_off = generate_apo_config(
            "Headphone Fallback",
            [0.0] * 10,
            bass_boost=0.5,
            clarity=0.5,
            spatial_width=1.2,
            volume_boost_db=3.0,
            is_headphone=True,
            device_effects_active=False,
            vst_plugins=["VSTPlugins\\SoniqVSTPlugin.dll"],
        )
        self.assertIn("Windows Device Default Effects: Disabled (Auto-Fallback Limiter Engaged; 65Hz HPF Off)", cfg_hp_off)
        self.assertIn("SpeakerHPF 0.0 DeviceEffectsActive 0.0", cfg_hp_off)

    def test_device_default_effects_registry_detection(self):
        from windows_audio import is_device_default_effects_active, get_default_render_guid
        guid = get_default_render_guid()
        self.assertTrue(guid is None or (isinstance(guid, str) and guid.startswith("{") and guid.endswith("}")))
        res = is_device_default_effects_active()
        self.assertIsInstance(res, bool)

    def test_fx_properties_distinguishes_usb_home_theater_from_realtek_omnisound(self):
        from windows_audio import _analyze_fx_properties

        # Generic USB-C headphones (Microsoft Audio Home Theater Effects + Equalizer APO only)
        usb_fx = {
            "{b725f130-47ef-101a-a5f1-02608c9eebac},10": "Microsoft Audio Home Theater Effects",
            "{d04e05a6-594b-4fb6-a80d-01af5eed7d1d},5": "{EACD2258-FCAC-4FF4-B36D-419E924A6D79}",
            "{d04e05a6-594b-4fb6-a80d-01af5eed7d1d},6": "{13AB3EBD-137E-4903-9D89-60BE8277FD17}",
            "{d04e05a6-594b-4fb6-a80d-01af5eed7d1d},7": "{EC1CC9CE-FAED-4822-828A-82A81A6F018F}",
            "{d3993a3f-99c2-4402-b5ec-a92a0367664b},5": ["{C18E2F7E-933D-4965-B7D1-1EEF228D2AF3}"],
        }
        usb_info = _analyze_fx_properties(usb_fx)
        self.assertFalse(usb_info["device_effects_active"])
        self.assertFalse(usb_info["omnisound_active"])
        self.assertTrue(usb_info["equalizer_apo_hooked"])

        # Realtek Speakers with OmniSound / Voice EXP ON
        rtk_on_fx = {
            "{b725f130-47ef-101a-a5f1-02608c9eebac},10": "Realtek System Effect",
            "{d04e05a6-594b-4fb6-a80d-01af5eed7d1d},5": "{EACD2258-FCAC-4FF4-B36D-419E924A6D79}",
            "{d04e05a6-594b-4fb6-a80d-01af5eed7d1d},13": ["{DA2C9ECE-7418-4906-B4FA-0A00B3EB88AA}"],
            "{0547889B-EF4E-4801-86AC-80EF1D19D680},2": 1,
        }
        rtk_on = _analyze_fx_properties(rtk_on_fx)
        self.assertTrue(rtk_on["device_effects_active"])
        self.assertTrue(rtk_on["omnisound_active"])
        self.assertTrue(rtk_on["equalizer_apo_hooked"])

        # Realtek Speakers with OmniSound / Voice EXP OFF
        rtk_off_fx = dict(rtk_on_fx)
        rtk_off_fx["{0547889B-EF4E-4801-86AC-80EF1D19D680},2"] = 0
        rtk_off = _analyze_fx_properties(rtk_off_fx)
        self.assertTrue(rtk_off["device_effects_active"])
        self.assertFalse(rtk_off["omnisound_active"])

        # Explicitly disabled in Windows Sound Settings
        rtk_disabled = _analyze_fx_properties(
            rtk_on_fx,
            prop_disable_val=1,
        )
        self.assertFalse(rtk_disabled["device_effects_active"])
        self.assertFalse(rtk_disabled["omnisound_active"])

    def test_vst_yielded_clarity_and_spatial_emit_zero_enables(self):
        cfg = generate_apo_config(
            "Yielded OmniSound",
            [1.0, 2.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 1.0, 1.0],
            bass_boost=0.80,
            clarity=0.0,
            spatial_width=1.0,
            volume_boost_db=3.5,
            vst_plugins=["VSTPlugins\\SoniqVSTPlugin.dll"],
            device_effects_active=True,
        )
        self.assertIn("BassEnable 1.0", cfg)
        self.assertIn("ClarityEnable 0.0", cfg)
        self.assertIn("SpatialEnable 0.0", cfg)
        self.assertIn("EQEnable 1.0", cfg)

    def test_user_data_dir_falls_back_to_localappdata_when_frozen_in_program_files(self):
        import sys
        from unittest.mock import patch
        from constants import get_user_data_dir

        with tempfile.TemporaryDirectory() as tmp_dir:
            pf_dir = os.path.join(tmp_dir, "Program Files", "SONIQ MAX PRO")
            local_dir = os.path.join(tmp_dir, "LocalAppData")
            portable_dir = os.path.join(tmp_dir, "Portable")
            os.makedirs(pf_dir, exist_ok=True)
            os.makedirs(local_dir, exist_ok=True)
            os.makedirs(portable_dir, exist_ok=True)

            with patch.object(sys, "frozen", True, create=True), \
                 patch.dict(os.environ, {"ProgramFiles": os.path.join(tmp_dir, "Program Files"), "LOCALAPPDATA": local_dir}, clear=False):
                with patch.object(sys, "executable", os.path.join(pf_dir, "SONIQ_MAX.exe")):
                    self.assertEqual(get_user_data_dir(), os.path.join(local_dir, "SONIQ_MAX"))
                with patch.object(sys, "executable", os.path.join(portable_dir, "SONIQ_MAX.exe")):
                    self.assertEqual(get_user_data_dir(), portable_dir)


if __name__ == "__main__":
    unittest.main()
