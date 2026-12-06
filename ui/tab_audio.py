"""SONIQ MAX audio controls and manually selected sound profiles."""
import customtkinter as ctk
from constants import THEME, DEFAULT_PROFILES
from ui.fluent_effects import FluentTooltip, attach_haptic_slider_feedback


class AudioTab(ctk.CTkFrame):
    def __init__(self, parent, controller):
        super().__init__(parent, fg_color="transparent")
        self.controller = controller
        self.profile_buttons = {}
        self.profile_bar = None
        self._anim_timer = None
        self._anim_step = 0
        self._vst_active = True
        self._oem_yield_active = False

        self.pack(fill="both", expand=True)
        self.build_content()

    def build_content(self):
        # 1. Profile selector container (plain row by default; scrollable only when > 5 presets)
        self.prof_container = ctk.CTkFrame(self, fg_color="transparent")
        self.prof_container.pack(fill="x", padx=4, pady=(4, 8))

        # 2. Active preset summary card (quiet hairline; accent stays on active controls)
        self.active_hero_card = ctk.CTkFrame(
            self,
            fg_color=THEME["card_bg"],
            corner_radius=12,
            border_width=1,
            border_color=THEME["card_border"]
        )
        self.active_hero_card.pack(fill="x", padx=4, pady=(0, 8))

        hero_body = ctk.CTkFrame(self.active_hero_card, fg_color="transparent")
        hero_body.pack(fill="x", padx=16, pady=12)

        hero_row = ctk.CTkFrame(hero_body, fg_color="transparent")
        hero_row.pack(fill="x")

        self.hero_title = ctk.CTkLabel(
            hero_row,
            text="Music",
            font=ctk.CTkFont(family="Segoe UI", size=14, weight="bold"),
            text_color=THEME["text_main"]
        )
        self.hero_title.pack(side="left")

        self.hero_badge = ctk.CTkLabel(
            hero_row,
            text="Selected",
            font=ctk.CTkFont(family="Consolas", size=10),
            fg_color=THEME["pill_bg"],
            text_color=THEME["text_dim"],
            corner_radius=6,
            padx=8,
            pady=2
        )
        self.hero_badge.pack(side="left", padx=(8, 0))

        self.hero_desc = ctk.CTkLabel(
            hero_body,
            text="Hi-Fi psychoacoustic bass synthesis and crystal clarity with a balanced soundstage.",
            font=ctk.CTkFont(family="Segoe UI", size=11),
            text_color=THEME["text_dim"],
            anchor="w"
        )
        self.hero_desc.pack(anchor="w", pady=(4, 0))

        self.hero_auto_note = ctk.CTkLabel(
            hero_body,
            text="",
            font=ctk.CTkFont(family="Segoe UI", size=11),
            text_color=THEME["accent_gold"],
            anchor="w",
        )
        self.hero_auto_note.pack(anchor="w", pady=(4, 0))
        self.update_auto_mode_indicator(self.controller.auto_app_enabled)

        # 3. Four Effect Cards (2x2 Grid, consistent 4px rhythm and quiet hairline borders)
        self.deck_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.deck_frame.pack(fill="both", expand=True, padx=0, pady=(0, 8))
        self.deck_frame.grid_columnconfigure((0, 1), weight=1, uniform="c")
        self.deck_frame.grid_rowconfigure((0, 1), weight=1, uniform="r")

        # Card 1: Stereo width
        self.c1 = ctk.CTkFrame(self.deck_frame, fg_color=THEME["card_bg"], corner_radius=12, border_width=1, border_color=THEME["card_border"])
        self.c1.grid(row=0, column=0, padx=4, pady=4, sticky="nsew")

        c1_top = ctk.CTkFrame(self.c1, fg_color="transparent")
        c1_top.pack(fill="x", padx=16, pady=(12, 4))

        ctk.CTkLabel(c1_top, text="Stereo width", font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"), text_color=THEME["text_main"]).pack(side="left")

        self.switch_card_spatial = ctk.CTkSwitch(
            c1_top, text="On", font=ctk.CTkFont(family="Segoe UI", size=11),
            text_color=THEME["text_dim"], progress_color=THEME["accent_bronze"], width=44,
            command=lambda: self.on_effect_card_toggled("spatial", self.switch_card_spatial, self.c1)
        )
        self.switch_card_spatial.select()
        self.switch_card_spatial.pack(side="right")

        self.c1_desc = ctk.CTkLabel(self.c1, text="Center-preserving Mid/Side stereo widener", font=ctk.CTkFont(family="Segoe UI", size=11), text_color=THEME["text_dim"], justify="left")
        self.c1_desc.pack(anchor="w", padx=16, pady=(0, 8))

        self.lbl_spatial = ctk.CTkLabel(self.c1, text="Stereo width: 1.35x", font=ctk.CTkFont(family="Consolas", size=11, weight="bold"), text_color=THEME["text_main"])
        self.lbl_spatial.pack(anchor="w", padx=16)

        self.slider_spatial = ctk.CTkSlider(self.c1, from_=100, to=250, number_of_steps=150, progress_color=THEME["accent_bronze"], button_color=THEME["accent_gold"], command=self.controller.on_slider_spatial)
        self.slider_spatial.pack(fill="x", padx=16, pady=(4, 4))
        attach_haptic_slider_feedback(self.slider_spatial)

        self.c1_badge = ctk.CTkLabel(self.c1, text="Mid/Side width · HRTF binaural on headphones", font=ctk.CTkFont(family="Consolas", size=10), text_color=THEME["text_subtle"])
        self.c1_badge.pack(anchor="w", padx=16, pady=(0, 12))

        FluentTooltip(
            self.switch_card_spatial,
            title="Stereo width",
            text="Expands side stereo energy while keeping center dialogue intact",
        )

        # Card 2: Bass boost
        self.c2 = ctk.CTkFrame(self.deck_frame, fg_color=THEME["card_bg"], corner_radius=12, border_width=1, border_color=THEME["card_border"])
        self.c2.grid(row=0, column=1, padx=4, pady=4, sticky="nsew")

        c2_top = ctk.CTkFrame(self.c2, fg_color="transparent")
        c2_top.pack(fill="x", padx=16, pady=(12, 4))

        ctk.CTkLabel(c2_top, text="Bass boost", font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"), text_color=THEME["text_main"]).pack(side="left")

        self.switch_card_bass = ctk.CTkSwitch(
            c2_top, text="On", font=ctk.CTkFont(family="Segoe UI", size=11),
            text_color=THEME["text_dim"], progress_color=THEME["accent_bronze"], width=44,
            command=lambda: self.on_effect_card_toggled("bass", self.switch_card_bass, self.c2)
        )
        self.switch_card_bass.select()
        self.switch_card_bass.pack(side="right")

        self.c2_desc = ctk.CTkLabel(self.c2, text="Sub-bass harmonic synthesis and low-end punch", font=ctk.CTkFont(family="Segoe UI", size=11), text_color=THEME["text_dim"], justify="left")
        self.c2_desc.pack(anchor="w", padx=16, pady=(0, 8))

        self.lbl_bass = ctk.CTkLabel(self.c2, text="Bass boost: 80%", font=ctk.CTkFont(family="Consolas", size=11, weight="bold"), text_color=THEME["text_main"])
        self.lbl_bass.pack(anchor="w", padx=16)

        self.slider_bass = ctk.CTkSlider(self.c2, from_=0, to=100, number_of_steps=100, progress_color=THEME["accent_bronze"], button_color=THEME["accent_gold"], command=self.controller.on_slider_bass)
        self.slider_bass.pack(fill="x", padx=16, pady=(4, 4))
        attach_haptic_slider_feedback(self.slider_bass)

        self.c2_badge = ctk.CTkLabel(self.c2, text="130 Hz harmonic exciter · 28 Hz subsonic guard", font=ctk.CTkFont(family="Consolas", size=10), text_color=THEME["text_subtle"])
        self.c2_badge.pack(anchor="w", padx=16, pady=(0, 12))

        FluentTooltip(
            self.switch_card_bass,
            title="Bass boost",
            text="Synthesizes 2nd and 3rd harmonics below 130 Hz in VST mode, or applies bass EQ in APO-only mode",
        )

        # Card 3: Dialogue clarity
        self.c3 = ctk.CTkFrame(self.deck_frame, fg_color=THEME["card_bg"], corner_radius=12, border_width=1, border_color=THEME["card_border"])
        self.c3.grid(row=1, column=0, padx=4, pady=4, sticky="nsew")

        c3_top = ctk.CTkFrame(self.c3, fg_color="transparent")
        c3_top.pack(fill="x", padx=16, pady=(12, 4))

        ctk.CTkLabel(c3_top, text="Dialogue clarity", font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"), text_color=THEME["text_main"]).pack(side="left")

        self.switch_card_clarity = ctk.CTkSwitch(
            c3_top, text="On", font=ctk.CTkFont(family="Segoe UI", size=11),
            text_color=THEME["text_dim"], progress_color=THEME["accent_bronze"], width=44,
            command=lambda: self.on_effect_card_toggled("clarity", self.switch_card_clarity, self.c3)
        )
        self.switch_card_clarity.select()
        self.switch_card_clarity.pack(side="right")

        self.c3_desc = ctk.CTkLabel(self.c3, text="Vocal formant presence and 300 Hz mud reduction", font=ctk.CTkFont(family="Segoe UI", size=11), text_color=THEME["text_dim"], justify="left")
        self.c3_desc.pack(anchor="w", padx=16, pady=(0, 8))

        self.lbl_clarity = ctk.CTkLabel(self.c3, text="Vocal clarity: 60%", font=ctk.CTkFont(family="Consolas", size=11, weight="bold"), text_color=THEME["text_main"])
        self.lbl_clarity.pack(anchor="w", padx=16)

        self.slider_clarity = ctk.CTkSlider(self.c3, from_=0, to=100, number_of_steps=100, progress_color=THEME["accent_bronze"], button_color=THEME["accent_gold"], command=self.controller.on_slider_clarity)
        self.slider_clarity.pack(fill="x", padx=16, pady=(4, 4))
        attach_haptic_slider_feedback(self.slider_clarity)

        self.c3_badge = ctk.CTkLabel(self.c3, text="2.9 kHz formant · 300 Hz notch · 7.5 kHz de-esser", font=ctk.CTkFont(family="Consolas", size=10), text_color=THEME["text_subtle"])
        self.c3_badge.pack(anchor="w", padx=16, pady=(0, 12))

        FluentTooltip(
            self.switch_card_clarity,
            title="Dialogue clarity",
            text="Boosts speech formants and trims lower-mid mud; does not suppress background noise",
        )

        # Card 4: Output level & Night mode
        self.c4 = ctk.CTkFrame(self.deck_frame, fg_color=THEME["card_bg"], corner_radius=12, border_width=1, border_color=THEME["card_border"])
        self.c4.grid(row=1, column=1, padx=4, pady=4, sticky="nsew")

        c4_top = ctk.CTkFrame(self.c4, fg_color="transparent")
        c4_top.pack(fill="x", padx=16, pady=(12, 4))

        ctk.CTkLabel(c4_top, text="Output level", font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"), text_color=THEME["text_main"]).pack(side="left")

        self.switch_card_volume = ctk.CTkSwitch(
            c4_top, text="On", font=ctk.CTkFont(family="Segoe UI", size=11),
            text_color=THEME["text_dim"], progress_color=THEME["accent_bronze"], width=44,
            command=lambda: self.on_effect_card_toggled("volume", self.switch_card_volume, self.c4)
        )
        self.switch_card_volume.select()
        self.switch_card_volume.pack(side="right")

        c4_desc_row = ctk.CTkFrame(self.c4, fg_color="transparent")
        c4_desc_row.pack(fill="x", padx=16, pady=(0, 8))

        self.c4_desc = ctk.CTkLabel(c4_desc_row, text="Output trim with lookahead peak limiting", font=ctk.CTkFont(family="Segoe UI", size=11), text_color=THEME["text_dim"], justify="left")
        self.c4_desc.pack(side="left")

        self.switch_night_mode = ctk.CTkSwitch(
            c4_desc_row, text="Night mode", font=ctk.CTkFont(family="Segoe UI", size=11),
            text_color=THEME["text_dim"], progress_color=THEME["accent_bronze"], width=40,
            command=self.controller.toggle_night_mode
        )
        if self.controller.night_mode:
            self.switch_night_mode.select()
        self.switch_night_mode.pack(side="right")

        self.lbl_volume = ctk.CTkLabel(self.c4, text="Output level trim: +3.5 dB", font=ctk.CTkFont(family="Consolas", size=11, weight="bold"), text_color=THEME["text_main"])
        self.lbl_volume.pack(anchor="w", padx=16)

        self.slider_volume = ctk.CTkSlider(self.c4, from_=0, to=120, number_of_steps=120, progress_color=THEME["accent_bronze"], button_color=THEME["accent_gold"], command=self.controller.on_slider_volume)
        self.slider_volume.pack(fill="x", padx=16, pady=(4, 4))
        attach_haptic_slider_feedback(self.slider_volume)

        self.c4_badge = ctk.CTkLabel(self.c4, text="4 ms lookahead limiter · -0.2 dBFS ceiling", font=ctk.CTkFont(family="Consolas", size=10), text_color=THEME["text_subtle"])
        self.c4_badge.pack(anchor="w", padx=16, pady=(0, 12))

        FluentTooltip(
            self.switch_card_volume,
            title="Output level",
            text="Adjusts output gain with EQ peak headroom compensation",
        )
        FluentTooltip(
            self.switch_night_mode,
            title="Night mode",
            text="Subtracts 2 dB from the output target before headroom compensation",
        )

        # 4. Bottom Action Bar
        self.action_bar = ctk.CTkFrame(self, fg_color="transparent")
        self.action_bar.pack(fill="x", padx=4, pady=(0, 4))

        self.btn_reset = ctk.CTkButton(
            self.action_bar,
            text="Reset profile",
            font=ctk.CTkFont(family="Segoe UI", size=11),
            fg_color=THEME["pill_bg"],
            text_color=THEME["text_dim"],
            hover_color=THEME["btn_secondary_hover"],
            border_width=1,
            border_color=THEME["pill_border"],
            corner_radius=8,
            height=32,
            command=self.controller.reset_profile_defaults
        )
        self.btn_reset.pack(side="left", padx=(0, 8))

        self.btn_apply = ctk.CTkButton(
            self.action_bar,
            text="Apply to system audio",
            font=ctk.CTkFont(family="Segoe UI", size=11, weight="bold"),
            fg_color=THEME["btn_primary"],
            text_color=THEME["accent_fg"],
            hover_color=THEME["btn_primary_hover"],
            corner_radius=8,
            height=32,
            command=self.controller.apply_to_system_audio
        )
        self.btn_apply.pack(side="right")

        self.btn_save_custom = ctk.CTkButton(
            self.action_bar,
            text="Save custom preset",
            font=ctk.CTkFont(family="Segoe UI", size=11),
            fg_color=THEME["pill_bg"],
            text_color=THEME["text_main"],
            hover_color=THEME["btn_secondary_hover"],
            border_width=1,
            border_color=THEME["pill_border"],
            corner_radius=8,
            height=32,
            command=self.controller.prompt_save_custom_preset
        )
        self.btn_save_custom.pack(side="right", padx=(0, 8))

        self.btn_delete_custom = ctk.CTkButton(
            self.action_bar,
            text="Delete preset",
            font=ctk.CTkFont(family="Segoe UI", size=11),
            fg_color=THEME["pill_bg"],
            text_color=THEME["clip_red"],
            hover_color=THEME["btn_secondary_hover"],
            border_width=1,
            border_color=THEME["pill_border"],
            corner_radius=8,
            height=32,
            command=self.on_delete_custom_clicked
        )

    def update_engine_descriptions(self, vst_active):
        """Synchronize card subtitles with whether the native VST engine or APO fallback is active."""
        self._vst_active = bool(vst_active)
        if not hasattr(self, "c1_desc"):
            return
        if vst_active:
            self.c1_desc.configure(text="Center-preserving Mid/Side stereo widener")
            self.c1_badge.configure(text="Mid/Side width · HRTF binaural on headphones", text_color=THEME["text_subtle"])
            self.c2_desc.configure(text="Sub-bass harmonic synthesis and low-end punch")
            self.c2_badge.configure(text="130 Hz harmonic exciter · 28 Hz subsonic guard")
            self.c3_desc.configure(text="Vocal formant presence and 300 Hz mud reduction")
            self.c3_badge.configure(text="2.9 kHz formant · 300 Hz notch · 7.5 kHz de-esser", text_color=THEME["text_subtle"])
            self.c4_desc.configure(text="Output trim with lookahead peak limiting")
            self.c4_badge.configure(text="4 ms lookahead limiter · -0.2 dBFS ceiling")
        else:
            self.c1_desc.configure(text="Left/right channel mix; results vary by device")
            self.c1_badge.configure(text="Stereo channel mix · no Haas delay", text_color=THEME["text_subtle"])
            self.c2_desc.configure(text="Upper-bass EQ; low-end depends on speakers")
            self.c2_badge.configure(text="Static EQ filters · no harmonic synthesis")
            self.c3_desc.configure(text="Fixed presence EQ; does not isolate dialogue")
            self.c3_badge.configure(text="2.8 kHz presence peak · 7.0 kHz high shelf", text_color=THEME["text_subtle"])
            self.c4_desc.configure(text="Output trim with estimated EQ headroom")
            self.c4_badge.configure(text="Static preamp trim · no limiter")
        if self._oem_yield_active:
            self._apply_yield_card_visuals(True)

    def _apply_yield_card_visuals(self, yielded):
        if not hasattr(self, "c1_badge"):
            return
        if yielded:
            self.c1_badge.configure(
                text="Yielded · Realtek OmniSound / Voice EXP active",
                text_color=THEME["accent_gold"],
            )
            self.c3_badge.configure(
                text="Yielded · Realtek OmniSound / Voice EXP active",
                text_color=THEME["accent_gold"],
            )
            self.lbl_spatial.configure(text_color=THEME["text_subtle"])
            self.lbl_clarity.configure(text_color=THEME["text_subtle"])
            self.switch_card_spatial.configure(text="Yielded", text_color=THEME["accent_gold"])
            self.switch_card_clarity.configure(text="Yielded", text_color=THEME["accent_gold"])
        else:
            self.lbl_spatial.configure(text_color=THEME["text_main"])
            self.lbl_clarity.configure(text_color=THEME["text_main"])
            sp_on = bool(self.switch_card_spatial.get())
            cl_on = bool(self.switch_card_clarity.get())
            self.switch_card_spatial.configure(
                text="On" if sp_on else "Off",
                text_color=THEME["text_dim"] if sp_on else THEME["text_subtle"],
            )
            self.switch_card_clarity.configure(
                text="On" if cl_on else "Off",
                text_color=THEME["text_dim"] if cl_on else THEME["text_subtle"],
            )

    def set_oem_yield_state(self, yielded):
        """Show or clear temporary OEM-yield state on Stereo width and Dialogue clarity cards."""
        yielded = bool(yielded)
        if yielded == self._oem_yield_active:
            return
        self._oem_yield_active = yielded
        if yielded:
            self._apply_yield_card_visuals(True)
        else:
            self.update_engine_descriptions(self._vst_active)
            self._apply_yield_card_visuals(False)

    def on_effect_card_toggled(self, card_name, switch_widget, card_frame):
        """Updates switch state label and notifies controller."""
        is_on = bool(switch_widget.get())
        if self._oem_yield_active and card_name in ("spatial", "clarity"):
            switch_widget.configure(text="Yielded", text_color=THEME["accent_gold"])
        else:
            switch_widget.configure(
                text="On" if is_on else "Off",
                text_color=THEME["text_dim"] if is_on else THEME["text_subtle"],
            )
        card_frame.configure(border_color=THEME["card_border"])
        self.controller.on_card_switch_toggled(card_name)

    def render_profiles(self, profiles, active_key):
        """Renders profile selector buttons without an unused scrollbar when items fit."""
        for w in self.prof_container.winfo_children():
            w.destroy()
        self.profile_buttons = {}

        if len(profiles) > 5:
            self.profile_bar = ctk.CTkScrollableFrame(
                self.prof_container,
                orientation="horizontal",
                height=40,
                fg_color="transparent",
                scrollbar_button_color=THEME["pill_border"],
                scrollbar_button_hover_color=THEME["accent_bronze"],
            )
            self.profile_bar.pack(fill="x")
        else:
            self.profile_bar = ctk.CTkFrame(self.prof_container, fg_color="transparent")
            self.profile_bar.pack(anchor="center")

        for index, (key, p) in enumerate(profiles.items()):
            is_active = (key == active_key)
            btn = ctk.CTkButton(
                self.profile_bar,
                text=p["title"],
                font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold" if is_active else "normal"),
                fg_color=THEME["btn_primary"] if is_active else THEME["pill_bg"],
                border_color=THEME["accent_gold"] if is_active else THEME["pill_border"],
                border_width=1,
                text_color=THEME["accent_fg"] if is_active else THEME["text_dim"],
                hover_color=THEME["btn_primary_hover"] if is_active else THEME["btn_secondary_hover"],
                height=36,
                width=140,
                corner_radius=8,
                command=lambda k=key: self.controller.select_profile(k)
            )
            btn.pack(side="left", padx=(0 if index == 0 else 8, 0), pady=0)
            self.profile_buttons[key] = btn

            FluentTooltip(
                btn,
                title=p["title"],
                text=p.get("desc", "Optimized sound profile"),
            )

        self.update_active_hero_card(active_key, profiles.get(active_key, {}))

    def update_active_hero_card(self, key, profile):
        """Update the manually selected profile card cleanly."""
        if not profile:
            return
        self.hero_title.configure(text=profile.get("title", "Custom"))
        self.hero_badge.configure(text="Selected")
        self.hero_desc.configure(text=profile.get("desc", "Optimized sound profile."))

        if key not in DEFAULT_PROFILES and hasattr(self, "btn_delete_custom"):
            self.btn_delete_custom.pack(side="right", padx=(0, 8))
        elif hasattr(self, "btn_delete_custom"):
            self.btn_delete_custom.pack_forget()

    def update_auto_mode_indicator(self, enabled):
        if enabled:
            note = "Soniq Sense auto-adapt is on; your manual preset remains selected here"
        else:
            note = "Soniq Sense auto-adapt is off; this preset is applied directly"
        self.hero_auto_note.configure(text=note)

    def highlight_profile_button(self, active_key):
        """Updates active button styling and synchronizes summary card."""
        for k, btn in self.profile_buttons.items():
            if k == active_key:
                btn.configure(
                    fg_color=THEME["btn_primary"],
                    border_color=THEME["accent_gold"],
                    text_color=THEME["accent_fg"],
                    hover_color=THEME["btn_primary_hover"],
                    font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
                )
            else:
                btn.configure(
                    fg_color=THEME["pill_bg"],
                    border_color=THEME["pill_border"],
                    text_color=THEME["text_dim"],
                    hover_color=THEME["btn_secondary_hover"],
                    font=ctk.CTkFont(family="Segoe UI", size=12, weight="normal"),
                )

        p = self.controller.profiles.get(active_key, {})
        self.update_active_hero_card(active_key, p)

    def on_delete_custom_clicked(self):
        active_key = self.controller.active_profile_key
        if active_key in DEFAULT_PROFILES:
            return
        p = self.controller.profiles.get(active_key, {})
        title = p.get("title", active_key)
        self.controller.delete_custom_preset_from_disk(active_key)
        self.controller.show_toast("Preset deleted", f"'{title}' was removed", icon="●")

    def animate_staggered_entrance(self):
        """No-op to keep tab transitions steady without grid reflow flicker."""
        return

    def cancel_slider_animation(self):
        """Immediately halts any in-progress slider interpolation."""
        if hasattr(self, "_anim_timer") and self._anim_timer:
            try:
                self.after_cancel(self._anim_timer)
            except Exception:
                pass
            self._anim_timer = None

    def animate_sliders_to_profile(self, profile, duration_ms=160, steps=6):
        """Smoothly interpolates audio sliders and labels to target profile values."""
        self.cancel_slider_animation()

        try:
            start_bass = float(self.slider_bass.get())
            start_clarity = float(self.slider_clarity.get())
            start_spatial = float(self.slider_spatial.get())
            start_vol = float(self.slider_volume.get())
        except Exception:
            self.update_sliders_from_profile(profile)
            return

        target_bass = float(profile["bass"])
        target_clarity = float(profile["clarity"])
        target_spatial = float(profile["spatial"])
        target_vol = float(profile["volume"] * 10)

        if (abs(start_bass - target_bass) < 0.5 and
            abs(start_clarity - target_clarity) < 0.5 and
            abs(start_spatial - target_spatial) < 0.5 and
            abs(start_vol - target_vol) < 0.5):
            self.update_sliders_from_profile(profile)
            return

        interval = max(15, duration_ms // steps)
        self._anim_step = 0

        def step_frame():
            self._anim_step += 1
            t = min(1.0, self._anim_step / steps)
            ease = 1.0 - (1.0 - t) ** 3

            cur_b = start_bass + (target_bass - start_bass) * ease
            cur_c = start_clarity + (target_clarity - start_clarity) * ease
            cur_s = start_spatial + (target_spatial - start_spatial) * ease
            cur_v = start_vol + (target_vol - start_vol) * ease

            if self.winfo_exists():
                self.slider_bass.set(cur_b)
                self.lbl_bass.configure(text=f"Bass boost: {int(cur_b)}%")

                self.slider_clarity.set(cur_c)
                self.lbl_clarity.configure(text=f"Vocal clarity: {int(cur_c)}%")

                self.slider_spatial.set(cur_s)
                self.lbl_spatial.configure(text=f"Stereo width: {(cur_s/100.0):.2f}x")

                self.slider_volume.set(cur_v)
                self.lbl_volume.configure(text=f"Output level trim: +{(cur_v/10.0):.1f} dB")

            if self._anim_step < steps:
                self._anim_timer = self.after(interval, step_frame)
            else:
                self._anim_timer = None
                self.update_sliders_from_profile(profile)

        self._anim_timer = self.after(interval, step_frame)

    def update_sliders_from_profile(self, profile):
        """Instant non-animated slider snapshot update."""
        self.cancel_slider_animation()
        self.slider_bass.set(profile["bass"])
        self.lbl_bass.configure(text=f"Bass boost: {profile['bass']}%")

        self.slider_clarity.set(profile["clarity"])
        self.lbl_clarity.configure(text=f"Vocal clarity: {profile['clarity']}%")

        self.slider_spatial.set(profile["spatial"])
        self.lbl_spatial.configure(text=f"Stereo width: {(profile['spatial']/100.0):.2f}x")

        self.slider_volume.set(profile["volume"] * 10)
        self.lbl_volume.configure(text=f"Output level trim: +{profile['volume']:.1f} dB")
