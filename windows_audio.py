"""
SONIQ MAX PRO — Windows Core Audio API Integration.
Provides hardware output endpoint detection, active audio session tracking,
and heuristic app/window classification.
"""
import ctypes
import logging
import re
import time
import winreg
from ctypes import wintypes, POINTER
import psutil

from constants import (
    GAMING_INDICATORS,
    VOICE_INDICATORS,
    MUSIC_INDICATORS,
    VIDEO_INDICATORS,
    SENSE_BROWSER_PROCESSES,
    SENSE_VOICE_PROCESSES,
    SENSE_LOCAL_MUSIC_PROCESSES,
    SENSE_LOCAL_VIDEO_PROCESSES,
)

logger = logging.getLogger(__name__)
_last_session_error_log = 0.0

try:
    import comtypes
    from comtypes import COMObject, IUnknown, GUID, COMMETHOD, HRESULT
    from pycaw.pycaw import AudioUtilities, IAudioMeterInformation

    class PROPERTYKEY(ctypes.Structure):
        _fields_ = [('fmtid', GUID), ('pid', wintypes.DWORD)]

    class IMMNotificationClient(IUnknown):
        _iid_ = GUID('{7991EEC9-7E89-4D85-8390-6C703CEC60C0}')
        _methods_ = [
            COMMETHOD([], HRESULT, 'OnDeviceStateChanged',
                      (['in'], wintypes.LPCWSTR, 'pwstrDeviceId'),
                      (['in'], wintypes.DWORD, 'dwNewState')),
            COMMETHOD([], HRESULT, 'OnDeviceAdded',
                      (['in'], wintypes.LPCWSTR, 'pwstrDeviceId')),
            COMMETHOD([], HRESULT, 'OnDeviceRemoved',
                      (['in'], wintypes.LPCWSTR, 'pwstrDeviceId')),
            COMMETHOD([], HRESULT, 'OnDefaultDeviceChanged',
                      (['in'], ctypes.c_int, 'flow'),
                      (['in'], ctypes.c_int, 'role'),
                      (['in'], wintypes.LPCWSTR, 'pwstrDefaultDeviceId')),
            COMMETHOD([], HRESULT, 'OnPropertyValueChanged',
                      (['in'], wintypes.LPCWSTR, 'pwstrDeviceId'),
                      (['in'], POINTER(PROPERTYKEY), 'key')),
        ]

    class AudioEndpointNotificationHandler(COMObject):
        _com_interfaces_ = [IMMNotificationClient]

        def __init__(self, on_change_callback):
            super().__init__()
            self.callback = on_change_callback

        def OnDeviceStateChanged(self, _pwstrDeviceId, _dwNewState):
            if self.callback:
                try:
                    self.callback()
                except Exception:
                    logger.exception("Windows audio endpoint callback failed")
            return 0

        def OnDeviceAdded(self, _pwstrDeviceId):
            return 0

        def OnDeviceRemoved(self, _pwstrDeviceId):
            return 0

        def OnDefaultDeviceChanged(self, flow, _role, _pwstrDefaultDeviceId):
            # flow == 0: eRender (audio output endpoint)
            if flow == 0 and self.callback:
                try:
                    self.callback()
                except Exception:
                    logger.exception("Windows default-endpoint callback failed")
            return 0

        def OnPropertyValueChanged(self, _pwstrDeviceId, _key):
            return 0

    class WindowsEndpointWatcher:
        """
        Manages event-driven Windows Core Audio endpoint notifications via IMMNotificationClient.
        Eliminates the need for continuous polling loops.
        """
        def __init__(self, on_change_callback):
            self.callback = on_change_callback
            self.handler = None
            self.client_ptr = None
            self.enumerator = None

        def start(self):
            try:
                comtypes.CoInitialize()
                self.handler = AudioEndpointNotificationHandler(self.callback)
                self.client_ptr = self.handler.QueryInterface(IMMNotificationClient)
                self.enumerator = AudioUtilities.GetDeviceEnumerator()
                self.enumerator.RegisterEndpointNotificationCallback(self.client_ptr)
            except Exception:
                logger.exception("Could not register Windows audio endpoint notifications")

        def stop(self):
            if self.enumerator and self.client_ptr:
                try:
                    self.enumerator.UnregisterEndpointNotificationCallback(self.client_ptr)
                except Exception:
                    logger.exception("Could not unregister Windows audio endpoint notifications")
                self.enumerator = None
                self.client_ptr = None
                self.handler = None
            try:
                comtypes.CoUninitialize()
            except Exception:
                pass

    PYCAW_AVAILABLE = True
except Exception:
    PYCAW_AVAILABLE = False
    class WindowsEndpointWatcher:
        def __init__(self, _on_change_callback): pass
        def start(self): pass
        def stop(self): pass

# In-memory PID to process name cache (cuts kernel OpenProcess churn by 99%)
_PID_NAME_CACHE = {}

def get_process_name_by_pid(pid):
    """
    Fast in-memory cached lookup of process executable name by PID.
    Avoids expensive OpenProcess/QueryFullProcessImageName kernel calls on every loop tick.
    """
    if not pid or pid <= 0:
        return ""
    cached = _PID_NAME_CACHE.get(pid)
    if cached is not None:
        return cached
    try:
        name = psutil.Process(pid).name().lower()
        if len(_PID_NAME_CACHE) >= 256:
            # Evict oldest half to avoid full-cache cold misses
            for old_pid in list(_PID_NAME_CACHE)[:128]:
                _PID_NAME_CACHE.pop(old_pid, None)
        _PID_NAME_CACHE[pid] = name
        return name
    except Exception:
        _PID_NAME_CACHE[pid] = ""
        return ""

def get_hwnd_for_pid(target_pid):
    """Finds a visible top-level HWND belonging to target_pid."""
    found_hwnd = None
    user32 = ctypes.windll.user32
    WNDENUMPROC = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

    def enum_cb(h, _):
        nonlocal found_hwnd
        if user32.IsWindowVisible(h):
            p = wintypes.DWORD()
            user32.GetWindowThreadProcessId(h, ctypes.byref(p))
            if p.value == target_pid:
                length = user32.GetWindowTextLengthW(h)
                if length > 0:
                    found_hwnd = h
                    return False
        return True

    try:
        user32.EnumWindows(WNDENUMPROC(enum_cb), 0)
    except Exception:
        pass
    return found_hwnd

def get_hwnd_for_process_family(target_pid, proc_name=None):
    """
    Finds top-level visible window handle for a target process ID.
    If the PID belongs to a headless child worker (e.g. Chrome Audio Service, Spotify helper),
    falls back to finding the main visible window of the parent/family process name.
    """
    hwnd = get_hwnd_for_pid(target_pid)
    if hwnd:
        return hwnd
    if not proc_name:
        return None

    proc_base = proc_name.lower().replace(".exe", "")
    user32 = ctypes.windll.user32
    WNDENUMPROC = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    found_hwnd = None

    def enum_family_cb(h, _):
        nonlocal found_hwnd
        if user32.IsWindowVisible(h):
            p = wintypes.DWORD()
            user32.GetWindowThreadProcessId(h, ctypes.byref(p))
            name = get_process_name_by_pid(p.value)
            if name and proc_base == name.lower().replace(".exe", ""):
                length = user32.GetWindowTextLengthW(h)
                if length > 0:
                    found_hwnd = h
                    return False
        return True

    try:
        user32.EnumWindows(WNDENUMPROC(enum_family_cb), 0)
    except Exception:
        pass
    return found_hwnd

def get_active_windows_output_device():
    """
    Queries Windows Core Audio API to dynamically find current active playback device
    and determine whether it is headphones/earphones or laptop internal speakers.
    Combines native PKEY_AudioEndpoint_FormFactor hardware queries with friendly-name heuristics.
    """
    if not PYCAW_AVAILABLE:
        logger.warning("pycaw/COM is unavailable; using a generic audio endpoint label")
        return "Speakers (Default Audio)", False
    try:
        comtypes.CoInitialize()
        spk = AudioUtilities.GetSpeakers()
        if spk and spk.FriendlyName:
            name = spk.FriendlyName
            is_hp = False
            # 1. Hardware FormFactor Query via PKEY_AudioEndpoint_FormFactor ({1da5d803...}, 0)
            try:
                props = getattr(spk, "properties", {})
                for k, v in props.items():
                    k_str = str(k).upper()
                    if "1DA5D803" in k_str and k_str.strip().endswith(" 0"):
                        # EndpointFormFactor: 3=Headphones, 5=Headset, 6=Handset
                        if v in (3, 5, 6):
                            is_hp = True
                            break
                        elif v == 1:  # Speakers
                            is_hp = False
                            break
            except Exception:
                pass

            # 2. String heuristic fallback / refinement
            if not is_hp:
                is_hp = any(w in name.lower() for w in ("headphone", "earphone", "headset", "usb-c", "type-c", "buds", "airpod", "iem", "dac"))
            return name, is_hp
    except Exception:
        logger.exception("Could not query the active Windows audio endpoint")
    finally:
        try:
            comtypes.CoUninitialize()
        except Exception:
            logger.debug("Could not uninitialize endpoint COM call", exc_info=True)
    return "Speakers (Default Audio)", False

def get_default_render_guid():
    """
    Retrieves the Windows MMDevice GUID of the active default playback endpoint.
    Example: '{8fae6401-2e2f-4cb2-9d26-d68c75106bb3}'
    """
    if PYCAW_AVAILABLE:
        try:
            comtypes.CoInitialize()
            spk = AudioUtilities.GetSpeakers()
            if spk and getattr(spk, "id", None):
                m = re.search(r"\{[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}\}", spk.id)
                if m:
                    return m.group(0).lower()
        except Exception:
            logger.debug("Could not get render GUID from pycaw", exc_info=True)
        finally:
            try:
                comtypes.CoUninitialize()
            except Exception:
                pass

    # Registry Fallback: scan active render endpoints
    try:
        render_path = r"SOFTWARE\Microsoft\Windows\CurrentVersion\MMDevices\Audio\Render"
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, render_path) as k:
            num_subkeys = winreg.QueryInfoKey(k)[0]
            for i in range(num_subkeys):
                sub_name = winreg.EnumKey(k, i)
                if not sub_name.startswith("{"):
                    continue
                try:
                    with winreg.OpenKey(k, sub_name) as dev_k:
                        state, _ = winreg.QueryValueEx(dev_k, "DeviceState")
                        # DeviceState == 1 (DEVICE_STATE_ACTIVE)
                        if state == 1:
                            return sub_name.lower()
                except OSError:
                    continue
    except Exception:
        logger.debug("Could not get render GUID from registry", exc_info=True)
    return None

EQUALIZER_APO_CLSIDS = frozenset({
    "{eacd2258-fcac-4ff4-b36d-419e924a6d79}",  # Equalizer APO Pre-Mix (SFX)
    "{ec1cc9ce-faed-4822-828a-82a81a6f018f}",  # Equalizer APO Post-Mix (EFX)
})

MICROSOFT_INBOX_APO_CLSIDS = frozenset({
    "{00000000-0000-0000-0000-000000000000}",
    "{13ab3ebd-137e-4903-9d89-60be8277fd17}",  # WM GFX APO (WMALFXGFXDSP.dll)
    "{5860e1c5-f95c-4a7a-8ec8-8aef24f379a1}",  # Microsoft SysFxUI CplPage
    "{c18e2f7e-933d-4965-b7d1-1eef228d2af3}",  # Microsoft Audio Home Theater composite FX
})

DISABLE_SYSFX_KEY = "{1da5d803-d492-4edd-8c23-e0c0ffee7f0e},5"
FX_LABEL_KEY = "{b725f130-47ef-101a-a5f1-02608c9eebac},10"
REALTEK_OMNISOUND_KEY = "{0547889b-ef4e-4801-86ac-80ef1d19d680},2"


def _extract_clsids(value):
    if isinstance(value, (list, tuple)):
        items = value
    else:
        items = [value]
    found = []
    for item in items:
        for match in re.findall(
            r"\{[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}\}",
            str(item),
        ):
            found.append(match.lower())
    return found


def _analyze_fx_properties(fx_values, prop_disable_val=None):
    """
    Analyze FxProperties / Properties entries for an audio render endpoint.
    Distinguishes real OEM APO suites (e.g. Realtek RltkAPOU64.dll) from
    Microsoft's generic inbox Audio Home Theater container (WMALFXGFXDSP.dll).
    """
    lowered = {k.lower(): v for k, v in (fx_values or {}).items()}
    disable_val = lowered.get(DISABLE_SYSFX_KEY, prop_disable_val)

    effect_label = str(lowered.get(FX_LABEL_KEY, "") or "").strip()
    fx_clsids = []
    for key, val in lowered.items():
        if key.startswith("{d04e05a6-594b-4fb6-a80d-01af5eed7d1d},") or key.startswith(
            "{d3993a3f-99c2-4402-b5ec-a92a0367664b},"
        ):
            fx_clsids.extend(_extract_clsids(val))

    equalizer_apo_hooked = any(c in EQUALIZER_APO_CLSIDS for c in fx_clsids)
    oem_clsids = sorted({
        c for c in fx_clsids
        if c not in EQUALIZER_APO_CLSIDS and c not in MICROSOFT_INBOX_APO_CLSIDS
    })

    is_ms_generic = (
        effect_label.casefold() == "microsoft audio home theater effects"
        and not oem_clsids
    )

    if disable_val == 1:
        device_effects_active = False
    elif oem_clsids:
        device_effects_active = True
    elif effect_label and not is_ms_generic:
        device_effects_active = True
    elif is_ms_generic:
        device_effects_active = False
    elif disable_val == 0:
        device_effects_active = True
    else:
        device_effects_active = True

    omnisound_raw = lowered.get(REALTEK_OMNISOUND_KEY)
    omnisound_active = bool(device_effects_active and omnisound_raw == 1)

    return {
        "device_effects_active": device_effects_active,
        "effect_label": effect_label,
        "omnisound_active": omnisound_active,
        "equalizer_apo_hooked": equalizer_apo_hooked,
        "oem_clsids": oem_clsids,
    }


def get_endpoint_oem_info(guid=None):
    """Inspect active playback endpoint FxProperties for OEM APOs and Realtek OmniSound."""
    if not guid:
        guid = get_default_render_guid()
    if not guid:
        return _analyze_fx_properties({})

    dev_path = rf"SOFTWARE\Microsoft\Windows\CurrentVersion\MMDevices\Audio\Render\{guid.lower()}"
    fx_values = {}
    prop_disable_val = None

    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, rf"{dev_path}\Properties") as pk:
            try:
                prop_disable_val, _ = winreg.QueryValueEx(pk, DISABLE_SYSFX_KEY)
            except OSError:
                pass
    except OSError:
        pass

    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, rf"{dev_path}\FxProperties") as fk:
            num_vals = winreg.QueryInfoKey(fk)[1]
            for i in range(num_vals):
                val_name, val_data, _ = winreg.EnumValue(fk, i)
                fx_values[val_name] = val_data
    except OSError:
        pass

    return _analyze_fx_properties(fx_values, prop_disable_val=prop_disable_val)


def is_device_default_effects_active(guid=None):
    """
    Returns True if OEM / Windows Device Default Effects are actively processing
    (excluding Microsoft's generic inbox Home Theater container on USB headsets).
    """
    return get_endpoint_oem_info(guid)["device_effects_active"]


def is_realtek_omnisound_active(guid=None):
    """
    Returns True when Realtek OmniSound / VoiceBack EXP ({0547889B-...},2 == 1)
    is actively enabled alongside Windows Device Default Effects.
    """
    return get_endpoint_oem_info(guid)["omnisound_active"]

def classify_audio_stream_dynamically(pid, hwnd, proc_name):
    """
    Rule-based Windows metadata detection:
    Determines audio content type (Cinema/Movie, Music, Voice, Gaming)
    from process names, window titles, and window size. Results are heuristic.
    """
    if not proc_name:
        return None, None

    proc_lower = proc_name.lower()
    # Skip our own manager and system services
    if proc_lower in ("soniq_max.exe", "python.exe", "pythonw.exe", "audiodg.exe"):
        return None, None

    # Skip development editors, terminals, system settings, and OS utilities from ever matching game filters
    DEV_AND_PRODUCTIVITY_PROCESSES = {
        "code.exe", "devenv.exe", "idea64.exe", "pycharm64.exe", "webstorm64.exe",
        "sublime_text.exe", "notepad.exe", "notepad++.exe", "windowsterminal.exe",
        "cmd.exe", "powershell.exe", "pwsh.exe", "explorer.exe", "taskmgr.exe",
        "systemsettings.exe", "settings.exe", "applicationframehost.exe", "control.exe",
        "mmc.exe", "regedit.exe", "calculator.exe", "calculatorapp.exe", "calc.exe",
        "searchhost.exe", "startmenuexperiencehost.exe", "shellexperiencehost.exe",
        "lockapp.exe", "textinputhost.exe", "dllhost.exe", "conhost.exe"
    }
    if proc_lower in DEV_AND_PRODUCTIVITY_PROCESSES:
        return None, None

    # If hwnd not provided or headless audio service, resolve main window of process family
    if not hwnd and pid:
        hwnd = get_hwnd_for_process_family(pid, proc_name)

    title = ""
    if hwnd:
        try:
            user32 = ctypes.windll.user32
            length = user32.GetWindowTextLengthW(hwnd)
            if length > 0:
                buff = ctypes.create_unicode_buffer(length + 1)
                user32.GetWindowTextW(hwnd, buff, length + 1)
                title = buff.value.strip().lower()
        except Exception:
            pass

    short_name = proc_name.replace(".exe", "").title()

    # Special Browser Fast-Path: inspect window tab title for instant zero-latency routing
    if proc_lower in SENSE_BROWSER_PROCESSES:
        # 1. Voice communications (Discord web, Zoom web, Teams, Meet)
        if any(k in title for k in VOICE_INDICATORS):
            return "voice", f"🎙️ {short_name}: Web Call"

        # 2. Dedicated web music services
        if any(k in title for k in ("youtube music", "soundcloud", "spotify", "pandora", "deezer", "music.apple", "tidal", "bandcamp")):
            return "music", f"🎵 {short_name}: Music Stream"

        # 3. Explicit music titles on YouTube / Web Media
        if any(k in title for k in MUSIC_INDICATORS):
            clean_title = title[:24] + "..." if len(title) > 24 else title
            return "music", f"🎵 {clean_title if clean_title else short_name}"

        # 4. Cinema streaming services & explicit movie/trailer keywords
        cinema_stream_indicators = (
            "netflix", "prime video", "primevideo", "hotstar", "disney+", "hulu",
            "hbo", "max.com", "twitch", "vimeo", "crunchyroll", "movie", "film",
            "trailer", "season", "episode", "series", "cinema", "documentary"
        )
        if any(k in title for k in cinema_stream_indicators):
            clean_title = title[:24] + "..." if len(title) > 24 else title
            return "movie", f"🎬 {clean_title if clean_title else short_name}"

        # 5. Unclassified browser media (including generic YouTube streams without keywords)
        # Return None, None so the DSP loopback classifier analyzes actual audio waveforms!
        return None, None

    # 2. Dedicated Game Platform, Engine & Game Title Keywords
    if any(k in title or k in proc_lower for k in GAMING_INDICATORS):
        return "gaming", f"{short_name} (💥 Battlefield 360)"

    # 3. Dynamic Voice / Communication keywords (Higher priority than general playback)
    if proc_lower in SENSE_VOICE_PROCESSES or any(k in title for k in VOICE_INDICATORS):
        return "voice", f"🎙️ {short_name}: Voice / Call"

    # 4. Dynamic Music / Audio keywords & Dedicated Music Players
    if proc_lower in SENSE_LOCAL_MUSIC_PROCESSES or any(k in title for k in MUSIC_INDICATORS):
        return "music", f"🎵 {short_name}: Music Stream"

    # 5. Multi-format players (VLC, MPC, PotPlayer, KMPlayer): check if audio file before cinema
    audio_extensions = (".mp3", ".flac", ".wav", ".m4a", ".aac", ".ogg", ".opus", ".wma", ".alac")
    if proc_lower in ("vlc.exe", "mpc-hc.exe", "mpc-be.exe", "potplayermini64.exe", "kmplayer.exe"):
        if any(ext in title for ext in audio_extensions) or any(k in title for k in MUSIC_INDICATORS):
            return "music", f"🎵 {short_name}: Audio Track"

    # 6. Dynamic Video / Cinema keywords in active window
    if proc_lower in SENSE_LOCAL_VIDEO_PROCESSES or any(k in title for k in VIDEO_INDICATORS):
        clean_title = title[:24] + "..." if len(title) > 24 else title
        return "movie", f"🎬 {clean_title if clean_title else short_name}"

    # 6. Generic streaming fallback only if title or audio was identified
    title_snippet = f": {title[:16]}" if title else ""
    return "movie", f"🔊 {short_name}{title_snippet}"

def get_dynamic_windows_audio_sources():
    """
    Dynamically inspects Windows Core Audio sessions (IAudioSessionManager2)
    to identify which processes are currently outputting audio to the speakers/headphones.
    """
    if not PYCAW_AVAILABLE:
        return []
    
    global _last_session_error_log
    active_list = []
    try:
        comtypes.CoInitialize()
        sessions = AudioUtilities.GetAllSessions()
        for s in sessions:
            pid = getattr(s, "ProcessId", 0)
            if pid:
                proc_name = get_process_name_by_pid(pid)
                if not proc_name and s.Process:
                    try:
                        proc_name = s.Process.name().lower()
                        _PID_NAME_CACHE[pid] = proc_name
                    except Exception:
                        pass
                if not proc_name or proc_name in ("soniq_max.exe", "python.exe", "rtkauduservice64.exe", "audiodg.exe"):
                    continue
                
                is_active = (s.State == 1)
                peak = 0.0
                try:
                    meter = s._ctl.QueryInterface(IAudioMeterInformation)
                    peak = float(meter.GetPeakValue())
                except Exception:
                    pass
                
                if is_active or peak > 0.0005:
                    active_list.append({
                        "name": proc_name,
                        "pid": s.ProcessId,
                        "active": is_active,
                        "peak": peak
                    })
    except Exception:
        now = time.monotonic()
        if now - _last_session_error_log >= 60:
            logger.warning("Could not enumerate Windows audio sessions", exc_info=True)
            _last_session_error_log = now
    finally:
        try:
            comtypes.CoUninitialize()
        except Exception:
            logger.debug("Could not uninitialize audio-session COM call", exc_info=True)

    # Sort: first by active state, then by peak volume level
    active_list.sort(key=lambda x: (1 if x["active"] else 0, x["peak"]), reverse=True)
    return active_list
