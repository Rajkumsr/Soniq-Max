"""SONIQ SENSE auto-adaptation and preset assignment controls."""
import customtkinter as ctk
from constants import THEME
from ui.fluent_effects import FluentTooltip


class SmartAppTab(ctk.CTkFrame):
    def __init__(self, parent, controller):
        super().__init__(parent, fg_color="transparent")
        self.controller = controller
        self.pack(fill="both", expand=True)
        self.build_content()

    def build_content(self):
        self.container = ctk.CTkScrollableFrame(self, fg_color="transparent")
        self.container.pack(fill="both", expand=True, padx=4, pady=4)

        # Card 1: Playback device used for output-mode profile tuning
        self.c_endpoint = ctk.CTkFrame(
            self.container,
            fg_color=THEME["card_bg"],
            corner_radius=12,
            border_width=1,
            border_color=THEME["card_border"],
        )
        self.c_endpoint.pack(fill="x", pady=(0, 8))

        ep_top = ctk.CTkFrame(self.c_endpoint, fg_color="transparent")
        ep_top.pack(fill="x", padx=16, pady=(12, 4))

        ctk.CTkLabel(
            ep_top,
            text="Playback device",
            font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"),
            text_color=THEME["text_main"],
        ).pack(side="left")

        hp_tag = "Headphones" if self.controller.is_headphone else "Speakers"
        hp_color = THEME["accent_green"] if self.controller.is_headphone else THEME["accent_gold"]
        self.lbl_endpoint_badge = ctk.CTkLabel(
            ep_top,
            text=f"● {hp_tag}",
            font=ctk.CTkFont(family="Consolas", size=11),
            text_color=hp_color,
        )
        self.lbl_endpoint_badge.pack(side="right")

        self.lbl_endpoint_device = ctk.CTkLabel(
            self.c_endpoint,
            text=f"Device: {self.controller.current_device_name}",
            font=ctk.CTkFont(family="Segoe UI", size=12),
            text_color=THEME["text_main"],
        )
        self.lbl_endpoint_device.pack(anchor="w", padx=16, pady=(0, 4))

        ep_mode_desc = (
            "• Headphones: no speaker high-pass filter is added\n"
            "• Speakers: Windows Device Default Effects handle speaker protection when active; "
            "Soniq Max engages a 65 Hz high-pass fallback only when they are off"
        )
        self.lbl_endpoint_details = ctk.CTkLabel(
            self.c_endpoint,
            text=ep_mode_desc,
            font=ctk.CTkFont(family="Segoe UI", size=11),
            text_color=THEME["text_dim"],
            justify="left",
        )
        self.lbl_endpoint_details.pack(anchor="w", padx=16, pady=(0, 8))

        ep_btn_row = ctk.CTkFrame(self.c_endpoint, fg_color="transparent")
        ep_btn_row.pack(fill="x", padx=16, pady=(0, 12))

        btn_refresh_ep = ctk.CTkButton(
            ep_btn_row,
            text="Refresh playback device",
            font=ctk.CTkFont(family="Segoe UI", size=11),
            fg_color=THEME["btn_secondary"],
            text_color=THEME["text_main"],
            hover_color=THEME["btn_secondary_hover"],
            border_width=1,
            border_color=THEME["pill_border"],
            corner_radius=8,
            height=28,
            command=self.controller.refresh_audio_endpoint_ui,
        )
        btn_refresh_ep.pack(side="left")
        FluentTooltip(
            btn_refresh_ep,
            title="Playback device",
            text="Refreshes the active output device used to select speaker or headphone tuning",
        )

        self.btn_toggle_override = ctk.CTkButton(
            ep_btn_row,
            text="External subwoofer (bypass 65 Hz HPF)",
            font=ctk.CTkFont(family="Segoe UI", size=11),
            fg_color=THEME["btn_secondary"],
            text_color=THEME["accent_green"],
            hover_color=THEME["btn_secondary_hover"],
            border_width=1,
            border_color=THEME["pill_border"],
            corner_radius=8,
            height=28,
            command=self.controller.toggle_speaker_headphone_override,
        )
        FluentTooltip(
            self.btn_toggle_override,
            title="External subwoofer / full-range mode",
            text="Bypasses Soniq Max's 65 Hz fallback high-pass filter when using an external subwoofer or full-range speakers",
        )

        # Card 2: Soniq Sense automatic switching
        self.c_stream = ctk.CTkFrame(
            self.container,
            fg_color=THEME["card_bg"],
            corner_radius=12,
            border_width=1,
            border_color=THEME["card_border"],
        )
        self.c_stream.pack(fill="x", pady=(0, 8))

        s_top = ctk.CTkFrame(self.c_stream, fg_color="transparent")
        s_top.pack(fill="x", padx=16, pady=(12, 4))

        self.switch_auto_app = ctk.CTkSwitch(
            s_top,
            text="Soniq Sense automatic profile switching",
            font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"),
            text_color=THEME["text_main"],
            progress_color=THEME["accent_bronze"],
            command=self.controller.toggle_auto_app,
        )
        if self.controller.auto_app_enabled:
            self.switch_auto_app.select()
        self.switch_auto_app.pack(side="left")

        FluentTooltip(
            self.switch_auto_app,
            title="Soniq Sense",
            text="Automatically applies your assigned presets for games, music, speech, and other playback locally",
        )

        s_desc = ctk.CTkLabel(
            self.c_stream,
            text="Switches happen quietly in the background; your manual preset selection stays visible.",
            font=ctk.CTkFont(family="Segoe UI", size=11),
            text_color=THEME["text_dim"],
            justify="left",
        )
        s_desc.pack(anchor="w", padx=16, pady=(0, 12))

        # Card 3: Listening preset assignments (sized so all 4 rows fit cleanly without clipping)
        self.c_assignments = ctk.CTkFrame(
            self.container,
            fg_color=THEME["card_bg"],
            corner_radius=12,
            border_width=1,
            border_color=THEME["card_border"],
        )
        self.c_assignments.pack(fill="x", pady=0)

        assignment_header = ctk.CTkFrame(self.c_assignments, fg_color="transparent")
        assignment_header.pack(fill="x", padx=16, pady=(12, 4))
        ctk.CTkLabel(
            assignment_header,
            text="Listening presets",
            font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"),
            text_color=THEME["text_main"],
        ).pack(side="left", anchor="w")
        self.btn_reset_assignments = ctk.CTkButton(
            assignment_header,
            text="Restore defaults",
            width=116,
            height=28,
            font=ctk.CTkFont(family="Segoe UI", size=11),
            fg_color=THEME["pill_bg"],
            text_color=THEME["text_dim"],
            hover_color=THEME["btn_secondary_hover"],
            border_width=1,
            border_color=THEME["pill_border"],
            corner_radius=8,
            command=self.controller.reset_sense_profile_assignments,
        )
        self.btn_reset_assignments.pack(side="right")

        ctk.CTkLabel(
            self.c_assignments,
            text="Choose which preset Soniq Sense applies to each listening category. Changes save automatically.",
            font=ctk.CTkFont(family="Segoe UI", size=11),
            text_color=THEME["text_dim"],
            anchor="w",
            wraplength=760,
        ).pack(anchor="w", padx=16, pady=(0, 8))

        self.profile_assignment_menus = {}
        self.profile_choice_keys = {}
        self._profile_choice_values = []
        self._build_profile_assignment_controls()

    def update_endpoint_display(
        self,
        dev_name,
        is_hp,
        force_full_range=False,
        device_effects_active=True,
        engine_mode="apo",
        oem_info=None,
    ):
        """Refreshes endpoint labels and shows the 65 Hz HPF bypass only when needed."""
        self.lbl_endpoint_device.configure(text=f"Device: {dev_name}")
        hpf_fallback_active = (not is_hp) and (engine_mode == "direct" or not device_effects_active)
        fx_label = str((oem_info or {}).get("effect_label") or "").strip()

        if is_hp:
            if device_effects_active:
                hp_tag = f"Headphones · {fx_label}" if fx_label else "Headphones · Windows effects active"
                hp_color = THEME["accent_green"]
                desc = (
                    "• Mode: Headphones / headset (Windows / OEM effects active; 4 ms limiter yielded)\n"
                    "• No speaker high-pass filter is added (full 20 Hz sub-bass active)"
                )
            elif fx_label:
                hp_tag = f"Headphones · {fx_label}"
                hp_color = THEME["accent_green"]
                desc = (
                    f"• Mode: Headphones / headset ({fx_label} does not collide; full Soniq Max DSP active)\n"
                    "• No speaker high-pass filter is added (full 20 Hz sub-bass active)"
                )
            else:
                hp_tag = "Headphones · Full 20 Hz"
                hp_color = THEME["accent_green"]
                desc = (
                    "• Mode: Headphones / headset\n"
                    "• No speaker high-pass filter is added (full 20 Hz sub-bass active)"
                )
            if hasattr(self, "btn_toggle_override"):
                self.btn_toggle_override.pack_forget()
        elif not hpf_fallback_active:
            hp_tag = "Speakers · Windows effects active"
            hp_color = THEME["accent_green"]
            desc = (
                "• Mode: Speakers with Windows Device Default Effects active\n"
                "• Windows / OEM audio drivers handle speaker protection; Soniq Max's 65 Hz high-pass is bypassed"
            )
            if hasattr(self, "btn_toggle_override"):
                self.btn_toggle_override.pack_forget()
        elif force_full_range:
            hp_tag = "External subwoofer · 20 Hz full range"
            hp_color = THEME["accent_green"]
            desc = (
                "• Mode: External speakers / subwoofer override\n"
                "• Fallback 65 Hz high-pass filter is bypassed for full 20 Hz sub-bass"
            )
            if hasattr(self, "btn_toggle_override"):
                self.btn_toggle_override.configure(
                    text="Re-enable 65 Hz speaker protection",
                    text_color=THEME["accent_gold"],
                )
                self.btn_toggle_override.pack(side="left", padx=(8, 0))
        else:
            hp_tag = "Speakers · 65 Hz auto-fallback"
            hp_color = THEME["accent_gold"]
            desc = (
                "• Mode: Speakers (Windows effects off / Direct engine)\n"
                "• Fallback 65 Hz high-pass filter is engaged for laptop speaker protection\n"
                "• Using an external subwoofer? Click External subwoofer below to bypass this cut"
            )
            if hasattr(self, "btn_toggle_override"):
                self.btn_toggle_override.configure(
                    text="External subwoofer (bypass 65 Hz HPF)",
                    text_color=THEME["accent_green"],
                )
                self.btn_toggle_override.pack(side="left", padx=(8, 0))

        self.lbl_endpoint_badge.configure(text=f"● {hp_tag}", text_color=hp_color)
        self.lbl_endpoint_details.configure(text=desc)

    def refresh_profile_choices(self):
        counts = {}
        for profile in self.controller.profiles.values():
            title = profile.get("title", "Custom")
            counts[title] = counts.get(title, 0) + 1

        self.profile_choice_keys.clear()
        for key, profile in self.controller.profiles.items():
            title = profile.get("title", "Custom")
            display = f"{title} ({key})" if counts[title] > 1 else title
            self.profile_choice_keys[display] = key
        self._profile_choice_values = list(self.profile_choice_keys)

        for category, menu in self.profile_assignment_menus.items():
            menu.configure(values=self._profile_choice_values)
            assigned_key = self.controller.sense_profile_assignments[category]
            menu.set(self._display_value_for_profile(assigned_key))

    def _display_value_for_profile(self, profile_key):
        for display, key in self.profile_choice_keys.items():
            if key == profile_key:
                return display
        return self._profile_choice_values[0] if self._profile_choice_values else ""

    def _on_profile_assignment_changed(self, category, display_value):
        profile_key = self.profile_choice_keys.get(display_value)
        if profile_key:
            self.controller.set_sense_profile_assignment(category, profile_key)

    def _build_profile_assignment_controls(self):
        self.refresh_profile_choices()
        categories = (
            ("gaming", "Games"),
            ("music", "Music playback"),
            ("speech", "Speech / calls"),
            ("other", "Other detected audio"),
        )
        for idx, (category, label) in enumerate(categories):
            row = ctk.CTkFrame(self.c_assignments, fg_color="transparent")
            row.pack(fill="x", padx=16, pady=(4, 12 if idx == len(categories) - 1 else 4))
            ctk.CTkLabel(
                row,
                text=label,
                width=192,
                font=ctk.CTkFont(family="Segoe UI", size=12),
                text_color=THEME["text_main"],
                anchor="w",
            ).pack(side="left")
            menu = ctk.CTkOptionMenu(
                row,
                values=self._profile_choice_values,
                command=lambda value, key=category: self._on_profile_assignment_changed(key, value),
                fg_color=THEME["pill_bg"],
                button_color=THEME["accent_bronze"],
                button_hover_color=THEME["btn_primary_hover"],
                dropdown_fg_color=THEME["card_bg"],
                text_color=THEME["text_main"],
                corner_radius=8,
                height=32,
                width=260,
                dynamic_resizing=False,
            )
            menu.pack(side="left", fill="x", expand=True)
            self.profile_assignment_menus[category] = menu
        self.refresh_profile_choices()

    def animate_staggered_entrance(self):
        """No-op to keep tab transitions steady without layout reflow flicker."""
        return
