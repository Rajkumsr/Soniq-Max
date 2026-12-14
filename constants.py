"""
SONIQ MAX PRO — Global Constants, Paths, Color Theme, and Default Presets.
Developed by Rajkumar Patil.
"""
import os
import sys
import math
import tempfile
import colorsys

# Branding & Metadata
APP_NAME = "SONIQ MAX PRO"
APP_ORGANIZATION = "CodeCraftersIndia"
APP_AUTHOR = "Rajkumar Patil"
APP_VERSION = "2.5.0"
APP_COPYRIGHT = "© 2026 Rajkumar Patil. All rights reserved."
APP_GITHUB_URL = "https://github.com/Rajkumsr/Soniq-Max"

def get_base_dir():
    """Returns directory of executable or script."""
    if getattr(sys, 'frozen', False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))

def get_asset_dir():
    """Returns PyInstaller bundle temp path or source directory."""
    if getattr(sys, 'frozen', False):
        return getattr(sys, '_MEIPASS', os.path.dirname(sys.executable))
    return os.path.dirname(os.path.abspath(__file__))

def _is_writable_dir(path):
    """Returns True if the current process can create files inside `path`."""
    try:
        fd, test_path = tempfile.mkstemp(prefix=".soniq-w-", suffix=".tmp", dir=path)
        os.close(fd)
        os.unlink(test_path)
        return True
    except OSError:
        return False

def get_user_data_dir():
    """Returns a writable directory for user presets and active configuration.

    Keeps source/portable folders unchanged when writable, and routes installed
    Program Files runs to %LOCALAPPDATA%\\SONIQ_MAX so non-admin saves work.
    """
    base_dir = get_base_dir()
    if not getattr(sys, "frozen", False):
        return base_dir

    norm_base = os.path.normcase(os.path.abspath(base_dir))
    program_dirs = (
        os.environ.get("ProgramFiles"),
        os.environ.get("ProgramFiles(x86)"),
        os.environ.get("ProgramW6432"),
    )
    in_program_files = any(
        p and norm_base.startswith(os.path.normcase(os.path.abspath(p)) + os.sep)
        for p in program_dirs
    )
    if not in_program_files and _is_writable_dir(base_dir):
        return base_dir

    data_dir = os.path.join(
        os.environ.get("LOCALAPPDATA", os.path.expanduser("~")),
        "SONIQ_MAX",
    )
    os.makedirs(data_dir, exist_ok=True)
    return data_dir

# File Paths
USER_DATA_DIR = get_user_data_dir()
CONFIG_FILE = os.path.join(USER_DATA_DIR, "active_profile.json")
CUSTOM_PRESETS_FILE = os.path.join(USER_DATA_DIR, "custom_presets.json")
APO_DEFAULT_PATH = os.environ.get(
    "SONIQ_MAX_APO_CONFIG_PATH",
    r"C:\Program Files\EqualizerAPO\config\config.txt"
)
APO_VST_DIR = os.environ.get(
    "SONIQ_MAX_APO_VST_DIR",
    r"C:\Program Files\EqualizerAPO\VSTPlugins"
)
APO_VST_PLUGIN_NAME = "SoniqVSTPlugin.dll"
APO_VST_PLUGIN_PATH = os.path.join(APO_VST_DIR, APO_VST_PLUGIN_NAME)
LOCAL_VST_PLUGIN_PATH = os.path.join(get_base_dir(), "vst", "bin", APO_VST_PLUGIN_NAME)

try:
    import winreg
except ImportError:
    winreg = None

def get_windows_system_accent():
    """
    Reads the active Windows 10/11 system accent color directly from the Windows Registry.
    Returns hex string (e.g. '#0078d4') and integer BGR for Win32 DWM APIs.
    """
    if winreg:
        try:
            r = winreg.ConnectRegistry(None, winreg.HKEY_CURRENT_USER)
            k = winreg.OpenKey(r, r"Software\Microsoft\Windows\DWM")
            val, _ = winreg.QueryValueEx(k, "AccentColor")
            # Format is 0xAABBGGRR
            r_c = val & 0xFF
            g_c = (val >> 8) & 0xFF
            b_c = (val >> 16) & 0xFF
            hex_code = f"#{r_c:02x}{g_c:02x}{b_c:02x}"
            bgr_int = (b_c << 16) | (g_c << 8) | r_c
            return hex_code, bgr_int
        except Exception:
            pass
    return "#0078d4", 0x00d47800

def _relative_luminance(hex_color):
    r = int(hex_color[1:3], 16) / 255.0
    g = int(hex_color[3:5], 16) / 255.0
    b = int(hex_color[5:7], 16) / 255.0
    def _lin(c):
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    return 0.2126 * _lin(r) + 0.7152 * _lin(g) + 0.0722 * _lin(b)


def build_windows_fluent_theme():
    accent_hex, accent_bgr = get_windows_system_accent()

    # Generate Fluent lighting tints from the hooked Windows system accent
    try:
        r_f = int(accent_hex[1:3], 16) / 255.0
        g_f = int(accent_hex[3:5], 16) / 255.0
        b_f = int(accent_hex[5:7], 16) / 255.0
        h, l, s = colorsys.rgb_to_hls(r_f, g_f, b_f)

        # Readable highlight tint for text/icons on dark surfaces
        l_light = min(0.82, max(l * 1.35, 0.66))
        rl, gl, bl = colorsys.hls_to_rgb(h, l_light, min(1.0, s * 1.05))
        accent_light = f"#{int(rl*255):02x}{int(gl*255):02x}{int(bl*255):02x}"

        # Subtle hover state tint for primary accent buttons
        l_hover = min(0.85, max(l * 1.14, 0.28))
        rh, gh, bh = colorsys.hls_to_rgb(h, l_hover, s)
        accent_hover = f"#{int(rh*255):02x}{int(gh*255):02x}{int(bh*255):02x}"

        # Contrast-checked fill for segmented tabs/controls that share light text
        l_fill = min(l, 0.30)
        r_fill, g_fill, b_fill = colorsys.hls_to_rgb(h, l_fill, s)
        accent_fill = f"#{int(r_fill*255):02x}{int(g_fill*255):02x}{int(b_fill*255):02x}"

        # Contrast-checked foreground on primary accent fill (>= 4.5:1)
        accent_fg = "#121214" if _relative_luminance(accent_hex) > 0.34 else "#ededef"
    except Exception:
        accent_light = "#60cdff"
        accent_hover = "#1a86e0"
        accent_fill = "#005a9e"
        accent_fg = "#ededef"

    return {
        # Matte graphite neutral ramp (hardware rack surfaces + quiet hairlines)
        "bg_dark": "#141416",             # Window backdrop
        "card_bg": "#1b1b1e",             # Raised card surface
        "card_border": "#2a2a2f",         # Quiet 1px hairline
        "pill_bg": "#232327",             # Inset / control surface
        "pill_border": "#323238",         # Subtle control hairline

        # Live Windows DWM Accent Integration
        "accent_bronze": accent_hex,       # Hooked Windows Accent Color
        "accent_gold": accent_light,       # Readable Accent Tint on dark surfaces
        "accent_fill": accent_fill,        # Contrast-safe accent fill for white text
        "accent_fg": accent_fg,            # Contrast-safe text on accent fills
        "accent_green": "#4cc38a",         # Restrained positive status green

        # Three neutral text roles
        "text_main": "#ededef",           # Primary text
        "text_dim": "#a1a1a8",            # Secondary text
        "text_subtle": "#787880",         # Muted text & metadata

        # Interactive controls
        "btn_primary": accent_hex,
        "btn_primary_hover": accent_hover,
        "btn_secondary": "#232327",
        "btn_secondary_hover": "#2c2c31",

        # Audio visuals & status
        "meter_track": "#26262b",
        "clip_red": "#e5484d",

        # Win32 DWM metadata
        "accent_bgr": accent_bgr,
    }

# Windows Native Fluent Theme Palette
THEME = build_windows_fluent_theme()

# 3 Streamlined Core Built-In Profiles
DEFAULT_PROFILES = {
    "music": {
        "title": "Music",
        "icon": "🎵",
        "badge": "HI-FI / BASS",
        "desc": "Hi-Fi psychoacoustic bass synthesis and crystal clarity with a balanced soundstage.",
        "bass": 80,
        "clarity": 60,
        "spatial": 135,
        "volume": 3.5,
        "eq": [1.0, 2.0, 1.0, 0.0, -0.5, 0.5, 1.0, 1.5, 2.0, 1.5]
    },
    "movie": {
        "title": "Movie",
        "icon": "🎬",
        "badge": "CINEMA / DIALOGUE",
        "desc": "Optimized dialogue clarity contour (2.9 kHz) and expanded cinematic stereo soundstage.",
        "bass": 55,
        "clarity": 90,
        "spatial": 180,
        "volume": 4.0,
        "eq": [-1.0, 0.5, 1.0, -1.0, 1.0, 2.5, 3.5, 2.5, 1.5, 1.0]
    },
    "gaming": {
        "title": "Gaming",
        "icon": "💥",
        "badge": "360° COMBAT",
        "desc": "Pinpoint positional footsteps and directional imaging with high-transient presence.",
        "bass": 45,
        "clarity": 85,
        "spatial": 210,
        "volume": 4.5,
        "eq": [-1.5, 0.0, 0.5, -0.5, 1.5, 3.0, 4.0, 3.5, 2.5, 1.5]
    }
}

# Legacy key mapping for seamless migration and backward compatibility
LEGACY_PROFILE_KEY_MAP = {
    "cinema_dialogue": "movie",
    "bass_beast": "music",
    "fps_gaming": "gaming",
    "voice": "movie",
    "voice_meeting": "movie",
}

SENSE_BROWSER_PROCESSES = frozenset({
    "chrome.exe",
    "msedge.exe",
    "firefox.exe",
    "brave.exe",
    "opera.exe",
    "vivaldi.exe",
})

SENSE_LOCAL_MUSIC_PROCESSES = frozenset({
    "spotify.exe",
    "musicbee.exe",
    "foobar2000.exe",
    "aimp.exe",
    "winamp.exe",
    "itunes.exe",
    "applemusic.exe",
    "tidal.exe",
    "deezer.exe",
    "wmplayer.exe",
    "microsoft.media.player.exe",
    "media.player.exe",
    "music.ui.exe",
    "audacious.exe",
    "cider.exe",
    "amazonmusic.exe",
    "soundcloud.exe",
    "mediamonkey.exe",
    "dopamine.exe",
    "resonic.exe",
})

SENSE_LOCAL_VIDEO_PROCESSES = frozenset({
    "vlc.exe",
    "mpc-hc.exe",
    "mpc-be.exe",
    "potplayermini64.exe",
    "kmplayer.exe",
})

SENSE_VOICE_PROCESSES = frozenset({
    "zoom.exe",
    "teams.exe",
    "discord.exe",
    "skype.exe",
    "slack.exe",
    "webex.exe",
    "whatsapp.exe",
})

GAMING_INDICATORS = (
    "steam", "epicgames", "riot", "valorant", "csgo", "cs2", "dota", "fortnite",
    "call of duty", "callofduty", "cod.exe", "warzone", "minecraft", "overwatch", "apex", "pubg", "cyberpunk",
    "gta", "unreal", "unity", "directx", "vulkan", "battlefield", "rdr2", "forza",
    "eldenring", "witcher", "destiny", "tarkov", "genshin", "honkai", "gameloop",
    "roblox", "leagueoflegends", "ubisoft", "ea desktop", "origin", "battlenet",
    "tomb raider", "assassin", "halo", "fifa", "nba2k", "rocketleague"
)

VOICE_INDICATORS = (
    "zoom meeting", "zoom call", "teams meeting", "microsoft teams", "discord call",
    "skype call", "slack huddle", "google meet", "webex meeting", "incoming call",
    "in a call", "video call", "voice call", "conference call", "whatsapp call"
)

MUSIC_INDICATORS = (
    "music", "song", "track", "album", "spotify", "sound", "audio", "radio", 
    "podcast", "playlist", "official audio", "official video", "lyrics", "lyric video",
    "youtube music", "remix", "mix", "feat.", "ft.", "prod.", "visualizer",
    "instrumental", "acoustic", "live performance", "soundtrack", "ost", "lofi",
    "beats", "bass boosted", "slowed", "reverb", ".mp3", ".flac", ".wav",
    ".m4a", ".aac", ".ogg", ".opus", ".wma", ".alac", "soundcloud", "bandcamp"
)

VIDEO_INDICATORS = (
    "netflix", "prime", "hotstar", "twitch", "vimeo", "movie", "film", 
    "watch", "cinema", "trailer", "season", "episode", "1080p", "720p", "2160p", "4k", 
    ".mkv", ".mp4", ".avi", ".mov", ".wmv", ".webm"
)


def should_classify_browser_audio(session_process_names):
    """Classify browser playback unless a known local music player is active."""
    process_names = {
        process_name.casefold()
        for process_name in session_process_names
        if isinstance(process_name, str)
    }
    return bool(
        process_names.intersection(SENSE_BROWSER_PROCESSES)
        and not process_names.intersection(SENSE_LOCAL_MUSIC_PROCESSES)
    )


DEFAULT_SENSE_PROFILE_ASSIGNMENTS = {
    "gaming": "gaming",
    "music": "music",
    "speech": "movie",
    "other": "movie",
}

SENSE_TARGET_CATEGORIES = {
    "gaming": "gaming",
    "fps_gaming": "gaming",
    "voice": "speech",
    "voice_meeting": "speech",
    "movie": "speech",
    "cinema": "speech",
    "cinema_dialogue": "speech",
    "music": "music",
    "bass_beast": "music",
    "other": "other",
}


def resolve_sense_profile(target, assignments):
    """Apply a user's Soniq Sense preset assignment to a detected target."""
    normalized_target = LEGACY_PROFILE_KEY_MAP.get(target, target)
    category = SENSE_TARGET_CATEGORIES.get(target) or SENSE_TARGET_CATEGORIES.get(normalized_target)
    if not category:
        return target
    if not isinstance(assignments, dict):
        return target
    assigned = assignments.get(category, target)
    return LEGACY_PROFILE_KEY_MAP.get(assigned, assigned)
    if category is None:
        return target
    return assignments.get(category, target)


# 10-Band Graphic Equalizer Frequencies & Genre Curves
EQ_FREQS = ["32Hz", "64Hz", "125Hz", "250Hz", "500Hz", "1kHz", "2kHz", "4kHz", "8kHz", "16kHz"]
EQ_CURVES = {
    "Flat": [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
    "Bass Punch": [6.0, 5.0, 3.5, 1.5, 0.0, 0.0, 0.5, 1.0, 1.5, 2.0],
    "Vocal Clear": [-2.0, -1.0, 0.0, 0.5, 2.0, 4.0, 3.5, 2.0, 1.0, 0.0],
    "Rock / V-Curve": [5.0, 4.0, 2.0, -1.0, -2.0, -0.5, 2.0, 4.0, 5.0, 5.5],
    "Cinema": [3.0, 2.5, 1.0, 0.0, 1.5, 3.0, 2.5, 1.5, 2.0, 2.5],
    "Gaming": [1.0, 1.5, 0.0, -1.0, 1.0, 3.5, 4.0, 3.0, 2.0, 1.0]
}


def validate_profile_data(profile):
    """Validate the fields consumed by the UI and APO config generator."""
    if not isinstance(profile, dict):
        raise ValueError("Profile must be a JSON object.")

    for field in ("title", "icon", "badge", "desc"):
        value = profile.get(field)
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"Profile field '{field}' must be a non-empty string.")
        if field == "title" and any(character in value for character in "\r\n"):
            raise ValueError("Profile title cannot contain line breaks.")

    limits = {
        "bass": (0, 100),
        "clarity": (0, 100),
        "spatial": (100, 250),
        "volume": (0, 12),
    }
    for field, (minimum, maximum) in limits.items():
        value = profile.get(field)
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError(f"Profile field '{field}' must be a number.")
        if (isinstance(value, float) and not math.isfinite(value)) or not minimum <= value <= maximum:
            raise ValueError(
                f"Profile field '{field}' must be between {minimum} and {maximum}."
            )

    eq = profile.get("eq")
    if not isinstance(eq, list) or len(eq) != len(EQ_FREQS):
        raise ValueError(f"Profile EQ must contain exactly {len(EQ_FREQS)} gains.")
    for gain in eq:
        if isinstance(gain, bool) or not isinstance(gain, (int, float)):
            raise ValueError("Profile EQ gains must be numbers.")
        if (isinstance(gain, float) and not math.isfinite(gain)) or not -12 <= gain <= 12:
            raise ValueError("Profile EQ gains must be between -12 and +12 dB.")

    return profile
