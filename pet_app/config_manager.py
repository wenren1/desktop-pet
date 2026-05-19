"""
config_manager.py -- JSON read/write and Windows registry (auto-start).
MIT License. Dependencies: Python stdlib, pywin32 (winreg).
"""
import json
import os
import sys
import winreg

CONFIG_PATH = os.path.join(os.path.dirname(__file__), "config.json")

DEFAULTS = {
    "window_x": 800,
    "window_y": 400,
    "transparent_mode": True,
    "skin_name": "pig",
    "pet_name": "小宠物",
    "auto_start": False,
    "fps": 30,
    "edge_snap_enabled": True,
    "edge_snap_distance": 40,
    "edge_snap_min_interval": 20,
    "edge_snap_max_interval": 90,
    "edge_snap_stay_min": 5,
    "edge_snap_stay_max": 25,
    "snap_duration_minutes": 15,
    "name_auto_hide": True,
    "name_show_duration": 4.0,
}


def load_config() -> dict:
    """Read config.json. On any failure, return safe defaults."""
    try:
        if os.path.exists(CONFIG_PATH):
            with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
            merged = dict(DEFAULTS)
            merged.update(data)
            return merged
    except (json.JSONDecodeError, PermissionError, OSError):
        pass
    return dict(DEFAULTS)


def save_config(cfg: dict) -> None:
    """Write config to disk. Fail silently -- non-critical."""
    try:
        with open(CONFIG_PATH, "w", encoding="utf-8") as f:
            json.dump(cfg, f, indent=2, ensure_ascii=False)
    except (PermissionError, OSError):
        pass


def set_auto_start(enable: bool) -> bool:
    """Write or remove the registry entry for auto-start with Windows.
    Returns True on success."""
    key_path = r"Software\Microsoft\Windows\CurrentVersion\Run"
    app_name = "DesktopPet"
    try:
        if enable:
            key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path, 0, winreg.KEY_WRITE)
            exe_path = sys.executable
            script_path = os.path.join(os.path.dirname(__file__), "main.py")
            winreg.SetValueEx(key, app_name, 0, winreg.REG_SZ,
                              f'"{exe_path}" "{script_path}"')
            winreg.CloseKey(key)
        else:
            key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path, 0, winreg.KEY_SET_VALUE)
            try:
                winreg.DeleteValue(key, app_name)
            except FileNotFoundError:
                pass
            winreg.CloseKey(key)
        return True
    except OSError:
        return False


def get_auto_start() -> bool:
    """Check if auto-start registry entry exists."""
    key_path = r"Software\Microsoft\Windows\CurrentVersion\Run"
    try:
        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path, 0, winreg.KEY_READ)
        try:
            winreg.QueryValueEx(key, "DesktopPet")
            winreg.CloseKey(key)
            return True
        except FileNotFoundError:
            winreg.CloseKey(key)
            return False
    except OSError:
        return False
