"""
SONIQ MAX PRO — Settings Tab View Component.
Unified System Audio Pipeline Engine selector (Direct Soniq Engine vs Equalizer APO),
native VST engine controls, global system hotkeys, diagnostics, Windows startup toggle,
and application info.
"""
import webbrowser
import customtkinter as ctk
from constants import THEME, APO_DEFAULT_PATH, APP_GITHUB_URL, APP_ORGANIZATION, APP_VERSION
from ui.fluent_effects import CollapsibleSection, FluentTooltip


class SettingsTab(ctk.CTkFrame):
    def __init__(self, parent, controller):
        super().__init__(parent, fg_color="transparent")
        self.controller = controller
        self.pack(fill="both", expand=True)
        self.build_content()

    def build_content(self):
        self.container = ctk.CTkScrollableFrame(self, fg_color="transparent")
        self.container.pack(fill="both", expand=True, padx=4, pady=4)

        # Card 1: Unified System Audio Pipeline Engine & VST DSP
        self.c_engine = ctk.CTkFrame(
            self.container,
            fg_color=THEME["card_bg"],
            corner_radius=12,
            border_width=1,
            border_color=THEME["card_border"],
        )
        self.c_engine.pack(fill="x", pady=(0, 8))

        eng_top = ctk.CTkFrame(self.c_engine, fg_color="transparent")
        eng_top.pack(fill="x", padx=16, pady=(12, 8))

        ctk.CTkLabel(
            eng_top,
            text="System audio pipeline",
            font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"),
            text_color=THEME["text_main"],
        ).pack(side="left")

        self.lbl_engine_badge = ctk.CTkLabel(
            eng_top,
            text="● Equalizer APO active",
            font=ctk.CTkFont(family="Consolas", size=11),
            text_color=THEME["accent_green"],
        )
        self.lbl_engine_badge.pack(side="right")

        sel_row = ctk.CTkFrame(self.c_engine, fg_color="transparent")
        sel_row.pack(fill="x", padx=16, pady=(0, 8))

        self.seg_engine = ctk.CTkSegmentedButton(
            sel_row,
            values=["Equalizer APO driver (Native VST)", "Direct Soniq Engine (No APO)"],
            command=self.on_engine_mode_selected,
            font=ctk.CTkFont(family="Segoe UI", size=11, weight="bold"),
            selected_color=THEME["accent_fill"],
            selected_hover_color=THEME["btn_primary_hover"],
            unselected_color=THEME["bg_dark"],
            unselected_hover_color=THEME["pill_bg"],
            text_color=THEME["text_main"],
            text_color_disabled=THEME["text_subtle"],
            corner_radius=8,
        )
        self.seg_engine.pack(fill="x")

        # Direct Soniq Engine Box
        self.box_direct = ctk.CTkFrame(
            self.c_engine,
            fg_color=THEME["bg_dark"],
            corner_radius=8,
            border_width=1,
            border_color=THEME["card_border"],
        )
        self.box_direct.pack(fill="x", padx=16, pady=(0, 12))

        ctk.CTkLabel(
            self.box_direct,
            text=(
                "• Intercepts Windows audio in RAM and processes samples through SoniqVSTPlugin.dll\n"
                "• Bypasses Equalizer APO with no driver installation or config file writes\n"
                "• Includes sub-harmonic bass, 2.9 kHz vocal presence, spatial width, and 4 ms peak limiting"
            ),
            font=ctk.CTkFont(family="Segoe UI", size=11),
            text_color=THEME["text_dim"],
            justify="left",
        ).pack(anchor="w", padx=12, pady=(12, 8))

        self.lbl_pipeline_flow = ctk.CTkLabel(
            self.box_direct,
            text="Pipeline: detecting endpoints",
            font=ctk.CTkFont(family="Consolas", size=11),
            text_color=THEME["accent_gold"],
        )
        self.lbl_pipeline_flow.pack(anchor="w", padx=12, pady=(0, 8))

        vst_toggle_row = ctk.CTkFrame(self.box_direct, fg_color="transparent")
        vst_toggle_row.pack(fill="x", padx=12, pady=(0, 8))

        self.switch_vst = ctk.CTkSwitch(
            vst_toggle_row,
            text="Enable native VST processing",
            font=ctk.CTkFont(family="Segoe UI", size=11),
            text_color=THEME["text_main"],
            progress_color=THEME["accent_bronze"],
            command=self.controller.toggle_vst,
        )
        self.switch_vst.pack(side="left", padx=(0, 12))
        FluentTooltip(
            self.switch_vst,
            title="Native VST processing",
            text="Enables or bypasses the real-time C++17 DSP plugin",
        )

        self.vst_status_lbl = ctk.CTkLabel(
            vst_toggle_row,
            text="Active (SoniqVSTPlugin.dll)",
            font=ctk.CTkFont(family="Consolas", size=11),
            text_color=THEME["accent_green"],
        )
        self.vst_status_lbl.pack(side="left")

        direct_btns = ctk.CTkFrame(self.box_direct, fg_color="transparent")
        direct_btns.pack(fill="x", padx=12, pady=(0, 12))

        btn_restart_engine = ctk.CTkButton(
            direct_btns,
            text="Restart pipeline",
            font=ctk.CTkFont(family="Segoe UI", size=11, weight="bold"),
            fg_color=THEME["btn_primary"],
            text_color=THEME["accent_fg"],
            hover_color=THEME["btn_primary_hover"],
            corner_radius=8,
            height=32,
            command=self.controller.restart_direct_engine,
        )
        btn_restart_engine.pack(side="left", padx=(0, 8))
        FluentTooltip(btn_restart_engine, title="Restart stream", text="Restarts the audio pipeline and reconnects endpoints")

        self.btn_compile_vst = ctk.CTkButton(
            direct_btns,
            text="Recompile VST",
            font=ctk.CTkFont(family="Segoe UI", size=11),
            fg_color=THEME["btn_secondary"],
            text_color=THEME["text_main"],
            hover_color=THEME["btn_secondary_hover"],
            border_width=1,
            border_color=THEME["pill_border"],
            corner_radius=8,
            height=32,
            command=self.controller.build_vst_plugin,
        )
        self.btn_compile_vst.pack(side="left", padx=(0, 8))
        FluentTooltip(self.btn_compile_vst, title="Build VST plugin", text="Compiles SoniqVSTPlugin.dll via vst/build_vst.bat")

        btn_sound_cpl_direct = ctk.CTkButton(
            direct_btns,
            text="Windows sound settings",
            font=ctk.CTkFont(family="Segoe UI", size=11),
            fg_color=THEME["pill_bg"],
            text_color=THEME["text_dim"],
            hover_color=THEME["btn_secondary_hover"],
            border_width=1,
            border_color=THEME["pill_border"],
            corner_radius=8,
            height=32,
            command=self.controller.open_sound_cpl,
        )
        btn_sound_cpl_direct.pack(side="left")
        FluentTooltip(btn_sound_cpl_direct, title="Windows Sound Control Panel", text="Set your default playback device to a virtual cable for direct routing")

        # Equalizer APO Box (shown only when APO mode is selected)
        self.box_apo = ctk.CTkFrame(
            self.c_engine,
            fg_color=THEME["bg_dark"],
            corner_radius=8,
            border_width=1,
            border_color=THEME["card_border"],
        )

        ctk.CTkLabel(
            self.box_apo,
            text=(
                f"• System audio driver: Equalizer APO ({APO_DEFAULT_PATH})\n"
                "• Native DSP engine: SoniqVSTPlugin.dll loaded directly inside Windows audio pipeline\n"
                "• Zero virtual cables required; works system-wide across apps and games"
            ),
            font=ctk.CTkFont(family="Segoe UI", size=11),
            text_color=THEME["text_dim"],
            justify="left",
        ).pack(anchor="w", padx=12, pady=(12, 8))

        vst_apo_row = ctk.CTkFrame(self.box_apo, fg_color="transparent")
        vst_apo_row.pack(fill="x", padx=12, pady=(0, 8))

        self.switch_vst_apo = ctk.CTkSwitch(
            vst_apo_row,
            text="Enable native VST processing",
            font=ctk.CTkFont(family="Segoe UI", size=11),
            text_color=THEME["text_main"],
            progress_color=THEME["accent_bronze"],
            command=self.controller.toggle_vst,
        )
        self.switch_vst_apo.pack(side="left", padx=(0, 12))
        FluentTooltip(
            self.switch_vst_apo,
            title="Native VST processing",
            text="When on, VST owns EQ, bass, clarity, spatializer, and limiter; when off, falls back to APO filters",
        )

        self.vst_status_lbl_apo = ctk.CTkLabel(
            vst_apo_row,
            text="Active (SoniqVSTPlugin.dll)",
            font=ctk.CTkFont(family="Consolas", size=11),
            text_color=THEME["accent_green"],
        )
        self.vst_status_lbl_apo.pack(side="left", padx=(0, 12))

        self.btn_compile_vst_apo = ctk.CTkButton(
            vst_apo_row,
            text="Recompile VST",
            font=ctk.CTkFont(family="Segoe UI", size=11),
            fg_color=THEME["btn_secondary"],
            text_color=THEME["text_main"],
            hover_color=THEME["btn_secondary_hover"],
            border_width=1,
            border_color=THEME["pill_border"],
            corner_radius=8,
            height=28,
            command=self.controller.build_vst_plugin,
        )
        self.btn_compile_vst_apo.pack(side="left")

        yield_apo_row = ctk.CTkFrame(self.box_apo, fg_color="transparent")
        yield_apo_row.pack(fill="x", padx=12, pady=(0, 8))

        self.switch_auto_yield_oem = ctk.CTkSwitch(
            yield_apo_row,
            text="Yield Stereo width and Dialogue clarity when Realtek OmniSound is on",
            font=ctk.CTkFont(family="Segoe UI", size=11),
            text_color=THEME["text_main"],
            progress_color=THEME["accent_bronze"],
            command=self.controller.toggle_auto_yield_oem,
        )
        if getattr(self.controller, "auto_yield_oem_effects", True):
            self.switch_auto_yield_oem.select()
        self.switch_auto_yield_oem.pack(side="left")
        FluentTooltip(
            self.switch_auto_yield_oem,
            title="Auto-yield to Realtek OmniSound",
            text="Temporarily pauses SONIQ MAX Stereo width and Dialogue clarity while Realtek OmniSound / Voice EXP is active; Bass boost and 10-band EQ remain on",
        )

        apo_btn_row = ctk.CTkFrame(self.box_apo, fg_color="transparent")
        apo_btn_row.pack(fill="x", padx=12, pady=(0, 12))

        btn_sync = ctk.CTkButton(
            apo_btn_row,
            text="Re-sync system audio",
            font=ctk.CTkFont(family="Segoe UI", size=11, weight="bold"),
            fg_color=THEME["btn_primary"],
            text_color=THEME["accent_fg"],
            hover_color=THEME["btn_primary_hover"],
            corner_radius=8,
            height=32,
            command=self.controller.apply_to_system_audio,
        )
        btn_sync.pack(side="left", padx=(0, 8))
        FluentTooltip(btn_sync, title="Synchronize Equalizer APO", text="Updates the SONIQ MAX managed filter file and ensures config.txt includes it")

        btn_guide = ctk.CTkButton(
            apo_btn_row,
            text="Driver setup guide",
            font=ctk.CTkFont(family="Segoe UI", size=11),
            fg_color=THEME["btn_secondary"],
            text_color=THEME["text_main"],
            hover_color=THEME["btn_secondary_hover"],
            border_width=1,
            border_color=THEME["pill_border"],
            corner_radius=8,
            height=32,
            command=self.controller.open_driver_setup,
        )
        btn_guide.pack(side="left", padx=(0, 8))
        FluentTooltip(btn_guide, title="APO setup guide", text="Opens instructions for installing Equalizer APO on your playback device")

        btn_sound_cpl_apo = ctk.CTkButton(
            apo_btn_row,
            text="Windows sound settings",
            font=ctk.CTkFont(family="Segoe UI", size=11),
            fg_color=THEME["pill_bg"],
            text_color=THEME["text_dim"],
            hover_color=THEME["btn_secondary_hover"],
            border_width=1,
            border_color=THEME["pill_border"],
            corner_radius=8,
            height=32,
            command=self.controller.open_sound_cpl,
        )
        btn_sound_cpl_apo.pack(side="left")

        # Card 2: Collapsible Accordion for Global System Hotkeys
        self.c_hk = CollapsibleSection(
            self.container,
            title="Global system hotkeys",
            subtitle="7 global shortcuts",
            is_expanded=False,
        )
        self.c_hk.pack(fill="x", pady=(0, 8))

        ctk.CTkLabel(
            self.c_hk.content_frame,
            text="Switch profiles or toggle effects without leaving fullscreen apps or games.",
            font=ctk.CTkFont(family="Segoe UI", size=11),
            text_color=THEME["text_dim"],
            justify="left",
        ).pack(anchor="w", pady=(0, 8))

        hk_grid = ctk.CTkFrame(
            self.c_hk.content_frame,
            fg_color=THEME["bg_dark"],
            corner_radius=8,
            border_width=1,
            border_color=THEME["card_border"],
        )
        hk_grid.pack(fill="x")

        shortcuts = [
            ("Ctrl + Alt + B", "Toggle master bypass (Effects On / Off)"),
            ("Ctrl + Alt + N", "Toggle night mode"),
            ("Ctrl + Alt + S", "Show / restore SONIQ MAX from tray"),
            ("Ctrl + Alt + 1", "Preset 1: Music"),
            ("Ctrl + Alt + 2", "Preset 2: Movie"),
            ("Ctrl + Alt + 3", "Preset 3: Gaming"),
        ]

        for idx, (combo, action) in enumerate(shortcuts):
            col = idx % 2
            row = idx // 2
            cell = ctk.CTkFrame(hk_grid, fg_color="transparent")
            cell.grid(row=row, column=col, sticky="w", padx=12, pady=4)

            badge = ctk.CTkLabel(
                cell,
                text=combo,
                font=ctk.CTkFont(family="Consolas", size=10),
                fg_color=THEME["pill_bg"],
                text_color=THEME["text_main"],
                corner_radius=4,
                padx=8,
                pady=2,
            )
            badge.pack(side="left")

            ctk.CTkLabel(
                cell,
                text=action,
                font=ctk.CTkFont(family="Segoe UI", size=11),
                text_color=THEME["text_dim"],
            ).pack(side="left", padx=(8, 0))

        # Card 3: Collapsible Accordion for Diagnostics & Engine Details
        self.c_advanced = CollapsibleSection(
            self.container,
            title="Diagnostics and engine details",
            subtitle="Audio routing and paths",
            is_expanded=False,
        )
        self.c_advanced.pack(fill="x", pady=(0, 8))

        adv_box = ctk.CTkFrame(
            self.c_advanced.content_frame,
            fg_color=THEME["bg_dark"],
            corner_radius=8,
            border_width=1,
            border_color=THEME["card_border"],
        )
        adv_box.pack(fill="x")

        adv_details = (
            f"• APO primary file: {APO_DEFAULT_PATH}\n"
            "• Local fallback config: SONIQ_APO_Config.txt\n"
            "• VST binary: vst/bin/SoniqVSTPlugin.dll (x64 C++17)\n"
            "• Processing rate: WASAPI 48 kHz stereo\n"
            "• DWM accent hook: HKCU\\Software\\Microsoft\\Windows\\DWM\\AccentColor\n"
            "• Pipeline modes: Equalizer APO or Direct Soniq Engine"
        )
        self.lbl_adv = ctk.CTkLabel(
            adv_box,
            text=adv_details,
            font=ctk.CTkFont(family="Consolas", size=11),
            text_color=THEME["text_dim"],
            justify="left",
        )
        self.lbl_adv.pack(anchor="w", padx=12, pady=12)
        self.update_diagnostics(getattr(self.controller, "oem_info", None))

        # Card 4: Windows Startup Configuration
        self.c_boot = ctk.CTkFrame(
            self.container,
            fg_color=THEME["card_bg"],
            corner_radius=12,
            border_width=1,
            border_color=THEME["card_border"],
        )
        self.c_boot.pack(fill="x", pady=(0, 8))

        boot_row = ctk.CTkFrame(self.c_boot, fg_color="transparent")
        boot_row.pack(fill="x", padx=16, pady=12)

        self.switch_startup = ctk.CTkSwitch(
            boot_row,
            text="Launch SONIQ MAX on Windows startup",
            font=ctk.CTkFont(family="Segoe UI", size=12),
            text_color=THEME["text_main"],
            progress_color=THEME["accent_bronze"],
            command=self.controller.toggle_startup,
        )
        self.switch_startup.pack(side="left")
        if self.controller.is_startup_registered():
            self.switch_startup.select()
        else:
            self.switch_startup.deselect()

        # Card 5: Application Info & Build
        self.c_about = ctk.CTkFrame(
            self.container,
            fg_color=THEME["card_bg"],
            corner_radius=12,
            border_width=1,
            border_color=THEME["card_border"],
        )
        self.c_about.pack(fill="x", pady=0)

        about_box = ctk.CTkFrame(self.c_about, fg_color="transparent")
        about_box.pack(fill="x", padx=16, pady=12)

        about_top = ctk.CTkFrame(about_box, fg_color="transparent")
        about_top.pack(fill="x")

        ctk.CTkLabel(
            about_top,
            text=f"SONIQ MAX PRO v{APP_VERSION} · {APP_ORGANIZATION}",
            font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
            text_color=THEME["text_main"],
        ).pack(side="left")

        btn_github = ctk.CTkButton(
            about_top,
            text="GitHub",
            font=ctk.CTkFont(family="Segoe UI", size=11),
            fg_color=THEME["pill_bg"],
            text_color=THEME["text_dim"],
            hover_color=THEME["btn_secondary_hover"],
            border_width=1,
            border_color=THEME["pill_border"],
            corner_radius=8,
            height=28,
            width=76,
            command=lambda: webbrowser.open(APP_GITHUB_URL),
        )
        btn_github.pack(side="right", padx=(8, 0))

        self.btn_check_updates = ctk.CTkButton(
            about_top,
            text="Check for updates",
            font=ctk.CTkFont(family="Segoe UI", size=11),
            fg_color=THEME["btn_secondary"],
            text_color=THEME["text_main"],
            hover_color=THEME["btn_secondary_hover"],
            border_width=1,
            border_color=THEME["pill_border"],
            corner_radius=8,
            height=28,
            command=self.controller.check_for_updates,
        )
        self.btn_check_updates.pack(side="right")
        FluentTooltip(
            self.btn_check_updates,
            title="GitHub Releases updater",
            text="Checks GitHub Releases only when clicked (never connects automatically)",
        )

        ctk.CTkLabel(
            about_box,
            text=f"Maintained by {APP_ORGANIZATION}. System-wide DSP and adaptive profile routing for Windows 11.",
            font=ctk.CTkFont(family="Segoe UI", size=11),
            text_color=THEME["text_dim"],
            justify="left",
        ).pack(anchor="w", pady=(4, 0))

        update_row = ctk.CTkFrame(about_box, fg_color="transparent")
        update_row.pack(fill="x", pady=(6, 0))

        self.lbl_update_status = ctk.CTkLabel(
            update_row,
            text="Updates: offline until you click Check for updates",
            font=ctk.CTkFont(family="Consolas", size=10),
            text_color=THEME["text_subtle"],
            anchor="w",
        )
        self.lbl_update_status.pack(side="left", fill="x", expand=True)

        self.btn_install_update = ctk.CTkButton(
            update_row,
            text="Download & install",
            font=ctk.CTkFont(family="Segoe UI", size=11, weight="bold"),
            fg_color=THEME["btn_primary"],
            text_color=THEME["accent_fg"],
            hover_color=THEME["btn_primary_hover"],
            corner_radius=8,
            height=28,
            command=self.controller.install_available_update,
        )

        self.update_engine_ui()

    def on_engine_mode_selected(self, choice):
        mode = "apo" if "APO" in choice or "Equalizer" in choice else "direct"
        self.controller.set_engine_mode(mode)

    def update_engine_ui(self):
        mode = getattr(self.controller, "engine_mode", "apo")
        if mode == "apo":
            self.seg_engine.set("Equalizer APO driver (Native VST)")
            self.lbl_engine_badge.configure(text="● Equalizer APO active", text_color=THEME["accent_green"])
            self.box_apo.pack(fill="x", padx=16, pady=(0, 12))
            self.box_direct.pack_forget()
        else:
            self.seg_engine.set("Direct Soniq Engine (No APO)")
            self.lbl_engine_badge.configure(text="● Direct VST active", text_color=THEME["accent_green"])
            self.box_direct.pack(fill="x", padx=16, pady=(0, 12))
            self.box_apo.pack_forget()

            bridge = getattr(self.controller, "audio_bridge", None)
            if bridge and bridge.is_running:
                flow_text = f"Pipeline: [{bridge.last_status_msg}] · 48 kHz stereo float32"
            elif bridge:
                flow_text = f"Pipeline: standby ({bridge.last_status_msg})"
            else:
                flow_text = "Pipeline: initializing"
            self.lbl_pipeline_flow.configure(text=flow_text)

        self.update_vst_ui()

    def update_vst_ui(self):
        installed = self.controller.is_vst_installed()
        use_vst = getattr(self.controller, "use_vst", True)

        status_text = (
            "Active (SoniqVSTPlugin.dll)" if (installed and use_vst) else (
                "Bypassed (APO filters mode)" if installed else "Source ready (vst/src)"
            )
        )
        status_color = THEME["accent_green"] if (installed and use_vst) else (
            THEME["accent_gold"] if installed else THEME["text_dim"]
        )
        btn_text = "Recompile VST" if installed else "Compile VST"

        for lbl in (getattr(self, "vst_status_lbl", None), getattr(self, "vst_status_lbl_apo", None)):
            if lbl:
                lbl.configure(text=status_text, text_color=status_color)

        for btn in (getattr(self, "btn_compile_vst", None), getattr(self, "btn_compile_vst_apo", None)):
            if btn:
                btn.configure(text=btn_text)

        for sw in (getattr(self, "switch_vst", None), getattr(self, "switch_vst_apo", None)):
            if sw:
                if use_vst and installed:
                    sw.select()
                else:
                    sw.deselect()

    def update_diagnostics(self, oem_info=None):
        """Updates diagnostics text with live endpoint APO hook and OmniSound status."""
        if not hasattr(self, "lbl_adv"):
            return
        info = oem_info or {}
        fx_label = info.get("effect_label") or "None detected"
        eq_hook = "Hooked in FxProperties" if info.get("equalizer_apo_hooked") else "Not hooked in FxProperties"
        if info.get("omnisound_active"):
            omni_status = "ON (Stereo width & Dialogue yielded)" if getattr(self.controller, "auto_yield_oem_effects", True) else "ON (manual override)"
        elif info.get("device_effects_active"):
            omni_status = "OFF"
        else:
            omni_status = "Not active on current device"

        adv_details = (
            f"• APO primary file: {APO_DEFAULT_PATH}\n"
            f"• Equalizer APO hook: {eq_hook}\n"
            f"• Endpoint driver FX: {fx_label}\n"
            f"• Realtek OmniSound / Voice EXP: {omni_status}\n"
            "• VST binary: vst/bin/SoniqVSTPlugin.dll (x64 C++17)\n"
            "• Processing rate: WASAPI 48 kHz stereo\n"
            "• DWM accent hook: HKCU\\Software\\Microsoft\\Windows\\DWM\\AccentColor"
        )
        self.lbl_adv.configure(text=adv_details)

    def set_update_state(self, message, color=None, show_install=False, install_text="Download & install", busy=False):
        """Update the Settings About/Updater status row safely."""
        if hasattr(self, "lbl_update_status"):
            self.lbl_update_status.configure(
                text=message,
                text_color=color or THEME["text_subtle"],
            )
        if hasattr(self, "btn_check_updates"):
            self.btn_check_updates.configure(state="disabled" if busy else "normal")
        if hasattr(self, "btn_install_update"):
            if show_install:
                self.btn_install_update.configure(
                    text=install_text,
                    state="disabled" if busy else "normal",
                )
                self.btn_install_update.pack(side="right", padx=(8, 0))
            else:
                self.btn_install_update.pack_forget()

    def animate_staggered_entrance(self):
        """No-op to keep tab transitions steady without layout reflow flicker."""
        return
