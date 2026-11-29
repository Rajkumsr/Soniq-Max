"""
SONIQ MAX PRO — Equalizer Tab View Component.
Renders genre curve presets with tooltips and 10-band graphic sliders.
"""
import customtkinter as ctk
from constants import THEME, EQ_FREQS, EQ_CURVES
from ui.fluent_effects import FluentTooltip, attach_haptic_slider_feedback

CURVE_TOOLTIPS = {
    "Flat": "Neutral EQ curve; speaker protection filters remain active if enabled",
    "Bass Punch": "+6 dB boost on sub and mid-bass (32 Hz - 125 Hz) for EDM, hip-hop, and electronic",
    "Vocal Clear": "+4 dB speech articulation lift (1 kHz - 2 kHz) with low-end rumble trim",
    "Rock / V-Curve": "Boosted lows and crisp highs (8 kHz - 16 kHz) with recessed mids",
    "Cinema": "Warm low-end with dialogue presence lift for movies and streaming",
    "Gaming": "Footstep and positional cue boost (2 kHz - 4 kHz) with reduced low-end masking",
}


class EqualizerTab(ctk.CTkFrame):
    def __init__(self, parent, controller):
        super().__init__(parent, fg_color="transparent")
        self.controller = controller
        self.eq_sliders = []
        self.eq_labels = []
        self.curve_buttons = {}

        self.pack(fill="both", expand=True)
        self.build_content()

    def build_content(self):
        self.eq_card = ctk.CTkFrame(
            self,
            fg_color=THEME["card_bg"],
            corner_radius=12,
            border_width=1,
            border_color=THEME["card_border"],
        )
        self.eq_card.pack(fill="both", expand=True, padx=4, pady=4)

        # Top title row with quick Flat reset
        top_row = ctk.CTkFrame(self.eq_card, fg_color="transparent")
        top_row.pack(fill="x", padx=16, pady=(16, 8))

        ctk.CTkLabel(
            top_row,
            text="10-Band graphic equalizer",
            font=ctk.CTkFont(family="Segoe UI", size=14, weight="bold"),
            text_color=THEME["text_main"],
        ).pack(side="left")

        ctk.CTkLabel(
            top_row,
            text="±12 dB",
            font=ctk.CTkFont(family="Consolas", size=11),
            text_color=THEME["text_subtle"],
        ).pack(side="left", padx=(12, 0))

        btn_reset_flat = ctk.CTkButton(
            top_row,
            text="Reset to flat (0 dB)",
            font=ctk.CTkFont(family="Segoe UI", size=11),
            fg_color=THEME["pill_bg"],
            text_color=THEME["text_dim"],
            hover_color=THEME["btn_secondary_hover"],
            border_width=1,
            border_color=THEME["pill_border"],
            corner_radius=8,
            height=28,
            command=lambda: self.controller.apply_eq_preset("Flat"),
        )
        btn_reset_flat.pack(side="right")
        FluentTooltip(
            btn_reset_flat,
            title="Reset equalizer",
            text="Resets all 10 frequency band gains to 0.0 dB",
        )

        # Plain row for the 6 fixed EQ presets (no unused scrollbar track)
        self.curves_bar = ctk.CTkFrame(self.eq_card, fg_color="transparent")
        self.curves_bar.pack(fill="x", padx=16, pady=(0, 12))

        self.curve_buttons = {}
        for idx, curve_name in enumerate(EQ_CURVES.keys()):
            btn = ctk.CTkButton(
                self.curves_bar,
                text=curve_name,
                font=ctk.CTkFont(family="Segoe UI", size=11),
                fg_color=THEME["btn_secondary"],
                text_color=THEME["text_dim"],
                hover_color=THEME["btn_secondary_hover"],
                border_width=1,
                border_color=THEME["pill_border"],
                corner_radius=8,
                height=28,
                width=112,
                command=lambda cn=curve_name: self.controller.apply_eq_preset(cn),
            )
            btn.pack(side="left", padx=(0 if idx == 0 else 8, 0))
            self.curve_buttons[curve_name] = btn

            tip_desc = CURVE_TOOLTIPS.get(curve_name, "Custom 10-band target curve")
            FluentTooltip(btn, title=f"EQ preset: {curve_name}", text=tip_desc)

        # Sliders Container: 10 Vertical Bands (the centerpiece moment)
        self.sliders_frame = ctk.CTkFrame(
            self.eq_card,
            fg_color=THEME["bg_dark"],
            corner_radius=8,
            border_width=1,
            border_color=THEME["card_border"],
        )
        self.sliders_frame.pack(fill="both", expand=True, padx=16, pady=(0, 16))

        for i in range(10):
            self.sliders_frame.grid_columnconfigure(i, weight=1, uniform="eq_col")
        self.sliders_frame.grid_rowconfigure(1, weight=1)

        self.eq_sliders = []
        self.eq_labels = []

        initial_eq = self.controller.get_current_eq_gains()

        for i, freq in enumerate(EQ_FREQS):
            val = initial_eq[i] if i < len(initial_eq) else 0.0

            sign = "+" if val > 0 else ""
            lbl_val = ctk.CTkLabel(
                self.sliders_frame,
                text=f"{sign}{val:.1f}",
                font=ctk.CTkFont(family="Consolas", size=11),
                text_color=THEME["accent_gold"],
            )
            lbl_val.grid(row=0, column=i, pady=(12, 4))
            self.eq_labels.append(lbl_val)

            slider = ctk.CTkSlider(
                self.sliders_frame,
                orientation="vertical",
                from_=-12.0,
                to=12.0,
                number_of_steps=48,
                progress_color=THEME["accent_bronze"],
                button_color=THEME["accent_gold"],
                button_hover_color=THEME["text_main"],
                command=lambda v, idx=i: self.controller.on_eq_slider_changed(idx, v),
            )
            slider.set(val)
            slider.grid(row=1, column=i, pady=4, sticky="ns")
            self.eq_sliders.append(slider)

            attach_haptic_slider_feedback(slider)

            lbl_freq = ctk.CTkLabel(
                self.sliders_frame,
                text=freq,
                font=ctk.CTkFont(family="Consolas", size=11),
                text_color=THEME["text_dim"],
            )
            lbl_freq.grid(row=2, column=i, pady=(4, 12))

    def highlight_preset(self, active_preset):
        """Highlights the matching preset pill when a curve is active."""
        for name, btn in self.curve_buttons.items():
            if name == active_preset:
                btn.configure(
                    fg_color=THEME["btn_primary"],
                    text_color=THEME["accent_fg"],
                    border_color=THEME["accent_gold"],
                    hover_color=THEME["btn_primary_hover"],
                )
            else:
                btn.configure(
                    fg_color=THEME["btn_secondary"],
                    text_color=THEME["text_dim"],
                    border_color=THEME["pill_border"],
                    hover_color=THEME["btn_secondary_hover"],
                )

    def update_eq_sliders(self, eq_gains, active_preset=None):
        """Updates the position and labels of all 10 sliders."""
        for i, val in enumerate(eq_gains):
            if i < len(self.eq_sliders):
                self.eq_sliders[i].set(val)
                sign = "+" if val > 0 else ""
                self.eq_labels[i].configure(text=f"{sign}{val:.1f}")
        matched = active_preset
        if matched is None:
            for name, curve in EQ_CURVES.items():
                if list(eq_gains) == curve:
                    matched = name
                    break
        self.highlight_preset(matched)

    def animate_staggered_entrance(self):
        """No-op to keep tab transitions steady without layout reflow flicker."""
        return
