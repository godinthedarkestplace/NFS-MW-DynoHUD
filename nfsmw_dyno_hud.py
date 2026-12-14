from collections import deque
import ctypes
from ctypes import wintypes
import json
import math
import os
import random
import sys
import tempfile
import time
import tkinter as tk
from tkinter import colorchooser, ttk
import traceback

FILE_MAP_READ = 0x0004
GWL_EXSTYLE = -20
WS_EX_LAYERED = 0x00080000
WS_EX_TRANSPARENT = 0x00000020
WS_EX_TOOLWINDOW = 0x00000080
WS_EX_NOACTIVATE = 0x08000000
LWA_COLORKEY = 0x00000001
GA_ROOT = 2

VK_F4, VK_F5, VK_F6, VK_F7, VK_F8, VK_F9, VK_F10, VK_F11, VK_F12 = (
    0x73, 0x74, 0x75, 0x76, 0x77, 0x78, 0x79, 0x7A, 0x7B
)

kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
user32 = ctypes.WinDLL("user32", use_last_error=True)

kernel32.OpenFileMappingW.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.LPCWSTR]
kernel32.OpenFileMappingW.restype = ctypes.c_void_p
kernel32.MapViewOfFile.argtypes = [ctypes.c_void_p, wintypes.DWORD, wintypes.DWORD, wintypes.DWORD, ctypes.c_size_t]
kernel32.MapViewOfFile.restype = ctypes.c_void_p
kernel32.UnmapViewOfFile.argtypes = [ctypes.c_void_p]
kernel32.CloseHandle.argtypes = [ctypes.c_void_p]

user32.GetAncestor.argtypes = [wintypes.HWND, wintypes.UINT]
user32.GetAncestor.restype = wintypes.HWND
user32.GetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int]
user32.GetWindowLongW.restype = ctypes.c_long
user32.SetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_long]
user32.SetWindowLongW.restype = ctypes.c_long
user32.SetWindowPos.argtypes = [
    wintypes.HWND, wintypes.HWND, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, wintypes.UINT
]
user32.SetWindowPos.restype = wintypes.BOOL
user32.SetLayeredWindowAttributes.argtypes = [wintypes.HWND, wintypes.DWORD, wintypes.BYTE, wintypes.DWORD]
user32.SetLayeredWindowAttributes.restype = wintypes.BOOL
user32.GetAsyncKeyState.argtypes = [ctypes.c_int]
user32.GetAsyncKeyState.restype = ctypes.c_short


def clean_float(val, default=0.0):
    try:
        f = float(val)
        return f if math.isfinite(f) else default
    except (TypeError, ValueError):
        return default


class DynoPacketV4(ctypes.Structure):
    _pack_ = 1
    _fields_ = [
        ("magic", ctypes.c_uint32), ("version", ctypes.c_uint32), ("seq", ctypes.c_uint32),
        ("car_name", ctypes.c_char * 64),
        ("rpm", ctypes.c_float), ("idle_rpm", ctypes.c_float), ("redline_rpm", ctypes.c_float),
        ("max_rpm", ctypes.c_float), ("peak_tq_rpm", ctypes.c_float), ("speed_mps", ctypes.c_float),
        ("gear", ctypes.c_int32), ("mass_kg", ctypes.c_float), ("grip_factor", ctypes.c_float),
        ("live_hp", ctypes.c_float), ("max_hp", ctypes.c_float), ("drive_torque", ctypes.c_float),
        ("throttle", ctypes.c_float), ("brake", ctypes.c_float), ("slip_angle", ctypes.c_float),
        ("time_in_air", ctypes.c_float), ("wheels_on_ground", ctypes.c_uint32),
        ("wheel_traction", ctypes.c_float), ("wheelspin_pct", ctypes.c_float),
        ("nos_engaged", ctypes.c_uint32), ("nos_capacity", ctypes.c_float),
        ("nos_flow", ctypes.c_float), ("nos_boost", ctypes.c_float),
        ("induction_level", ctypes.c_int32), ("induction_max_psi", ctypes.c_float),
        ("speedbreaker_on", ctypes.c_uint32), ("near_miss_count", ctypes.c_uint32),
        ("threat_ahead", ctypes.c_uint32), ("pursuit_dodge_count", ctypes.c_uint32),
        ("has_vlted_curve", ctypes.c_uint32), ("torque_curve_len", ctypes.c_uint32),
        ("torque_curve", ctypes.c_float * 16),
    ]


class DynoPacketV5(ctypes.Structure):
    _pack_ = 1
    _fields_ = [
        ("magic", ctypes.c_uint32), ("version", ctypes.c_uint32), ("seq", ctypes.c_uint32),
        ("car_name", ctypes.c_char * 64), ("in_shop", ctypes.c_uint32),
        ("rpm", ctypes.c_float), ("idle_rpm", ctypes.c_float), ("redline_rpm", ctypes.c_float),
        ("max_rpm", ctypes.c_float), ("peak_tq_rpm", ctypes.c_float), ("speed_mps", ctypes.c_float),
        ("gear", ctypes.c_int32), ("mass_kg", ctypes.c_float), ("grip_factor", ctypes.c_float),
        ("live_hp", ctypes.c_float), ("max_hp", ctypes.c_float), ("drive_torque", ctypes.c_float),
        ("throttle", ctypes.c_float), ("brake", ctypes.c_float), ("slip_angle", ctypes.c_float),
        ("time_in_air", ctypes.c_float), ("wheels_on_ground", ctypes.c_uint32),
        ("wheel_traction", ctypes.c_float), ("wheelspin_pct", ctypes.c_float),
        ("nos_engaged", ctypes.c_uint32), ("nos_capacity", ctypes.c_float),
        ("nos_flow", ctypes.c_float), ("nos_boost", ctypes.c_float),
        ("upg_tires", ctypes.c_uint8), ("upg_brakes", ctypes.c_uint8),
        ("upg_chassis", ctypes.c_uint8), ("upg_trans", ctypes.c_uint8),
        ("upg_engine", ctypes.c_uint8), ("upg_induction", ctypes.c_uint8),
        ("upg_nos", ctypes.c_uint8), ("junkman_mask", ctypes.c_uint8),
        ("induction_max_psi", ctypes.c_float),
        ("speedbreaker_on", ctypes.c_uint32), ("near_miss_count", ctypes.c_uint32),
        ("threat_ahead", ctypes.c_uint32), ("pursuit_dodge_count", ctypes.c_uint32),
        ("has_vlted_curve", ctypes.c_uint32), ("torque_curve_len", ctypes.c_uint32),
        ("torque_curve", ctypes.c_float * 16),
    ]


class DynoPacketV6(ctypes.Structure):
    _pack_ = 1
    _fields_ = [
        ("magic", ctypes.c_uint32), ("version", ctypes.c_uint32), ("seq", ctypes.c_uint32),
        ("car_name", ctypes.c_char * 64), ("in_shop", ctypes.c_uint32),
        ("rpm", ctypes.c_float), ("idle_rpm", ctypes.c_float), ("redline_rpm", ctypes.c_float),
        ("max_rpm", ctypes.c_float), ("peak_tq_rpm", ctypes.c_float), ("speed_mps", ctypes.c_float),
        ("gear", ctypes.c_int32), ("mass_kg", ctypes.c_float), ("grip_factor", ctypes.c_float),
        ("live_hp", ctypes.c_float), ("max_hp", ctypes.c_float), ("drive_torque", ctypes.c_float),
        ("throttle", ctypes.c_float), ("brake", ctypes.c_float), ("slip_angle", ctypes.c_float),
        ("time_in_air", ctypes.c_float), ("wheels_on_ground", ctypes.c_uint32),
        ("wheel_traction", ctypes.c_float), ("wheelspin_pct", ctypes.c_float),
        ("nos_engaged", ctypes.c_uint32), ("nos_capacity", ctypes.c_float),
        ("nos_flow", ctypes.c_float), ("nos_boost", ctypes.c_float),
        ("upg_tires", ctypes.c_uint8), ("upg_brakes", ctypes.c_uint8),
        ("upg_chassis", ctypes.c_uint8), ("upg_trans", ctypes.c_uint8),
        ("upg_engine", ctypes.c_uint8), ("upg_induction", ctypes.c_uint8),
        ("upg_nos", ctypes.c_uint8), ("junkman_mask", ctypes.c_uint8),
        ("induction_max_psi", ctypes.c_float),
        ("speedbreaker_on", ctypes.c_uint32), ("near_miss_count", ctypes.c_uint32),
        ("threat_ahead", ctypes.c_uint32), ("pursuit_dodge_count", ctypes.c_uint32),
        ("cops_destroyed_count", ctypes.c_uint32), ("pursuit_heat_level", ctypes.c_uint32),
        ("has_vlted_curve", ctypes.c_uint32), ("torque_curve_len", ctypes.c_uint32),
        ("torque_curve", ctypes.c_float * 16),
    ]


class SharedMemoryReader:
    SHM_NAME = "Local\\NFSMW_DynoTelemetry"
    MAGIC = 0x4F4E5944

    def __init__(self):
        self.h_map = self.ptr = None
        self.last_seq = -1
        self.last_change_t = 0.0
        self.status = "NO-SHM"

    def read(self):
        if not self.ptr:
            h = kernel32.OpenFileMappingW(FILE_MAP_READ, False, self.SHM_NAME)
            if not h:
                self.status = "NO-SHM"
                return None, 0
            p = kernel32.MapViewOfFile(h, FILE_MAP_READ, 0, 0, ctypes.sizeof(DynoPacketV6))
            if not p:
                kernel32.CloseHandle(h)
                self.status = "MAP-ERR"
                return None, 0
            self.h_map, self.ptr = h, p

        magic, ver, seq = (ctypes.c_uint32 * 3).from_address(self.ptr)
        if magic != self.MAGIC:
            self.status = "WAIT"
            return None, 0
        if ver not in (4, 5, 6):
            self.status = f"VER-{ver}"
            return None, 0

        now = time.perf_counter()
        if seq != self.last_seq:
            self.last_seq, self.last_change_t = seq, now
        elif now - self.last_change_t > 1.5:
            self.close()
            self.status = "STALE"
            return None, 0

        self.status = f"v{ver}"
        cls = DynoPacketV6 if ver == 6 else (DynoPacketV5 if ver == 5 else DynoPacketV4)
        return cls.from_address(self.ptr), ver

    def close(self):
        if self.ptr:
            kernel32.UnmapViewOfFile(self.ptr)
            self.ptr = None
        if self.h_map:
            kernel32.CloseHandle(self.h_map)
            self.h_map = None


class VltEdModel:
    def __init__(self, cfg: dict):
        self.load(cfg)

    def load(self, cfg: dict):
        self.car_name = str(cfg.get("car_name", "NFSMW"))
        self.idle = max(100.0, clean_float(cfg.get("idle_rpm", 850.0), 850.0))
        self.redline = max(self.idle + 500.0, clean_float(cfg.get("redline_rpm", 7000.0), 7000.0))
        self.max_rpm = max(self.redline, clean_float(cfg.get("max_rpm", 7800.0), 7800.0))
        raw_curve = [clean_float(x, 0.0) for x in cfg.get("torque_curve", [])]
        self.has_curve = len(raw_curve) >= 2 and max(raw_curve) > 0.0
        self.curve = raw_curve if self.has_curve else [200.0, 260.0, 290.0, 250.0]
        self.mass_kg = max(200.0, clean_float(cfg.get("curb_mass_kg", 1400.0), 1400.0))

    def signature(self):
        return (self.car_name, round(self.idle, 1), round(self.max_rpm, 1), self.has_curve, tuple(round(x, 2) for x in self.curve))

    def torque_at_rpm(self, rpm: float) -> float:
        clamped = max(self.idle, min(self.max_rpm, rpm))
        pos = ((clamped - self.idle) / max(1.0, self.max_rpm - self.idle)) * (len(self.curve) - 1)
        idx = min(int(pos), len(self.curve) - 2)
        return self.curve[idx] + (self.curve[idx + 1] - self.curve[idx]) * (pos - idx)

    def hp_at_rpm(self, rpm: float) -> float:
        return (self.torque_at_rpm(rpm) * rpm) / 5252.0

    def peak_hp(self) -> float:
        return max(self.hp_at_rpm(self.idle + (self.max_rpm - self.idle) * (i / 40.0)) for i in range(41))

    def reference_sweep(self, steps: int = 50):
        return [(r := self.idle + (self.max_rpm - self.idle) * (i / steps), self.torque_at_rpm(r), self.hp_at_rpm(r)) for i in range(steps + 1)]


def _upg_mult(eng_lvl: int, ind_lvl: int, jm_mask: int) -> float:
    eng_m = {0: 1.00, 1: 1.12, 2: 1.26, 3: 1.44, 4: 1.62}.get(eng_lvl, 1.0)
    ind_m = {0: 1.00, 1: 1.14, 2: 1.30, 3: 1.50, 4: 1.68}.get(ind_lvl, 1.0)
    return eng_m * ind_m * (1.12 if ((jm_mask & 16) and eng_lvl < 4) else 1.0) * (1.12 if ((jm_mask & 32) and ind_lvl < 4) else 1.0)


class DrivingHPCache:
    def __init__(self, path: str):
        self.path, self.builds = path, {}
        if os.path.exists(self.path):
            try:
                with open(self.path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    if isinstance(data, dict):
                        self.builds = data.get("builds", {})
            except Exception:
                self.builds = {}

    @staticmethod
    def _key(car_name: str, eng: int, ind: int, jm_mask: int) -> str:
        return f"{car_name.strip().upper()}|e{eng}_i{ind}_j{jm_mask & 48}"

    @staticmethod
    def _parse_key(k: str):
        try:
            car, rest = k.split("|", 1)
            parts = rest.split("_")
            return car, int(parts[0][1:]), int(parts[1][1:]), int(parts[2][1:])
        except Exception:
            return None

    def record(self, car_name: str, eng: int, ind: int, jm_mask: int, max_hp: float, mass: float):
        if max_hp <= 20.0 or not car_name:
            return
        k = self._key(car_name, eng, ind, jm_mask)
        prev = self.builds.get(k)
        if prev and abs(prev.get("hp", 0.0) - max_hp) < 0.5 and abs(prev.get("mass", 0.0) - mass) < 1.0:
            return
        self.builds[k] = {"hp": round(max_hp, 2), "mass": round(mass, 1)}
        try:
            with open(self.path, "w", encoding="utf-8") as f:
                json.dump({"builds": self.builds}, f, indent=2)
        except Exception:
            pass

    def resolve_hp(self, car_name: str, stock_vlted_hp: float, eng: int, ind: int, jm_mask: int):
        k = self._key(car_name, eng, ind, jm_mask)
        if k in self.builds:
            return float(self.builds[k]["hp"]), "MEASURED"
        car_u, best = car_name.strip().upper(), None
        for bk, bval in self.builds.items():
            parsed = self._parse_key(bk)
            if parsed and parsed[0] == car_u:
                _, ae, ai, ajm = parsed
                dist = abs(ae - eng) + abs(ai - ind) + (0 if ajm == (jm_mask & 48) else 1)
                if best is None or dist < best[0]:
                    best = (dist, float(bval["hp"]), _upg_mult(ae, ai, ajm))
        target_m = _upg_mult(eng, ind, jm_mask)
        if best is not None:
            return best[1] * (target_m / max(0.5, best[2])), "SCALED"
        return stock_vlted_hp * target_m, "EST"


BLACKLIST_RIVALS = [
    (15, "#15 Sonny",   310, "0/3", "VW Golf GTI",               "#8B949E"),
    (14, "#14 Taz",     296, "1/3", "Lexus IS300",               "#9BA7B4"),
    (13, "#13 Vic",     306, "1/3", "Toyota Supra",              "#4FC3F7"),
    (12, "#12 Izzy",    392, "1/3", "Mazda RX-8",                "#4FC3F7"),
    (11, "#11 Big Lou", 397, "1/3", "Mitsubishi Eclipse GT",     "#3CE68A"),
    (10, "#10 Baron",   490, "1/3", "Porsche Cayman S",          "#FFD166"),
    (9,  "#9 Earl",     433, "1/3", "Mitsubishi Lancer Evo VIII","#3CE68A"),
    (8,  "#8 Jewels",   421, "1/3", "Ford Mustang GT",           "#3CE68A"),
    (7,  "#7 Kaze",     450, "1/3", "Mercedes-Benz CLK 500",     "#FF9F1C"),
    (6,  "#6 Ming",     714, "1/3", "Lamborghini Gallardo",      "#FF4D6D"),
    (5,  "#5 Webster",  754, "2/3", "Chevrolet Corvette C6",     "#FF4D6D"),
    (4,  "#4 JV",       768, "2/3", "Dodge Viper SRT-10",        "#F06292"),
    (3,  "#3 Ronnie",   690, "3/3", "Aston Martin DB9",          "#FF7043"),
    (2,  "#2 Bull",     796, "3/3", "Mercedes-Benz SLR McLaren", "#F06292"),
    (1,  "#1 Razor",    863, "3/3", "BMW M3 GTR",                "#E040FB"),
]


def nos_pi_bonus(nos_lvl: int, junkman_mask: int) -> float:
    if (junkman_mask & (1 << 6)) or nos_lvl >= 4:
        return 100.0
    return {1: 25.0, 2: 50.0, 3: 75.0}.get(nos_lvl, 0.0)


def compute_blacklist_pi(max_hp: float, mass_kg: float, grip_factor: float, nos_lvl: int = 0, junkman_mask: int = 0):
    if max_hp <= 0.0:
        return 0.0, "SUB-15", "Not Even Sonny, Son", "#7D8590", 0, None
    pwr = max_hp / max(0.5, mass_kg / 1000.0)
    pi = (0.45 * max_hp + 0.55 * (pwr * 1.40)) * max(0.8, grip_factor) + nos_pi_bonus(nos_lvl, junkman_mask)
    beaten = [r for r in BLACKLIST_RIVALS if pi >= r[2]]
    ahead = sorted([r for r in BLACKLIST_RIVALS if pi < r[2]], key=lambda x: x[2])
    next_rival = ahead[0] if ahead else None
    if pi < 296.0:
        return pi, "SUB-15", "Not Even Sonny, Son", "#7D8590", 0, next_rival
    if not ahead:
        return pi, "#0 GODLIKE", "Beats Razor (863+)", "#00E5FF", 15, None
    best = max(beaten, key=lambda x: x[2])
    return pi, best[1], f"Beats {len(beaten)}/15 (Next: {next_rival[1]} @ {next_rival[2]})", best[5], len(beaten), next_rival


def theoretical_vmax_kmh(hp: float, mass_kg: float, cda: float = 0.66) -> float:
    if hp <= 1.0:
        return 0.0
    p_wheel, crr_mg, lo, hi = hp * 745.7 * 0.85, 0.015 * mass_kg * 9.80665, 5.0, 200.0
    for _ in range(30):
        mid = 0.5 * (lo + hi)
        if 0.5 * 1.225 * cda * (mid ** 3) + crr_mg * mid < p_wheel:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi) * 3.6


class DragTimer:
    TARGETS = (100, 200, 300, 400)

    def __init__(self):
        self.reset()

    def reset(self):
        self.state, self.t_start, self.elapsed = "WAIT", 0.0, 0.0
        self.times = {k: None for k in self.TARGETS}

    def update(self, now: float, speed_kmh: float):
        if speed_kmh < 2.5:
            self.state = "READY"
            return
        if self.state == "READY" and speed_kmh >= 2.5:
            self.state, self.t_start, self.elapsed = "RUNNING", now, 0.0
            self.times = {k: None for k in self.TARGETS}
        if self.state == "RUNNING":
            self.elapsed = now - self.t_start
            for k in self.TARGETS:
                if self.times[k] is None and speed_kmh >= k:
                    self.times[k] = self.elapsed


class ScreenVignette:
    def __init__(self, root: tk.Tk, cfg: dict):
        self.root = root
        self.sw, self.sh = root.winfo_screenwidth(), root.winfo_screenheight()
        self.strips = []
        self.apply_config(cfg)

    def _compute_rects(self, t_outer: int):
        sw, sh, t_inner = self.sw, self.sh, max(1, t_outer // 2)
        return [
            (0, 0, sw, t_outer, 1.0), (0, sh - t_outer, sw, t_outer, 1.0),
            (0, t_outer, t_outer, sh - 2 * t_outer, 1.0), (sw - t_outer, t_outer, t_outer, sh - 2 * t_outer, 1.0),
            (t_outer, t_outer, sw - 2 * t_outer, t_inner, 0.42), (t_outer, sh - t_outer - t_inner, sw - 2 * t_outer, t_inner, 0.42),
            (t_outer, t_outer + t_inner, t_inner, sh - 2 * (t_outer + t_inner), 0.42), (sw - t_outer - t_inner, t_outer + t_inner, t_inner, sh - 2 * (t_outer + t_inner), 0.42),
        ]

    def apply_config(self, cfg: dict):
        for win, _ in self.strips:
            win.destroy()
        self.strips.clear()

        self.enabled = bool(cfg.get("enabled", True))
        self.thickness = max(4, min(60, int(cfg.get("thickness_px", 14))))
        self.base_alpha = max(0.05, min(0.85, float(cfg.get("opacity", 0.28))))
        self.color_mode = str(cfg.get("color_mode", "rank")).lower()
        self.custom_color = str(cfg.get("custom_color", "#FF4D6D"))
        self.pulse = bool(cfg.get("pulse", True))

        for x, y, w, h, mult in self._compute_rects(self.thickness):
            win = tk.Toplevel(self.root)
            win.overrideredirect(True)
            win.attributes("-topmost", True)
            win.geometry(f"{w}x{h}+{x}+{y}")
            win.configure(bg=self.custom_color)
            win.attributes("-alpha", self.base_alpha * mult)
            win.update()
            hwnd = user32.GetAncestor(win.winfo_id(), GA_ROOT) or win.winfo_id()
            style = user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
            user32.SetWindowLongW(hwnd, GWL_EXSTYLE, style | WS_EX_LAYERED | WS_EX_TRANSPARENT | WS_EX_TOOLWINDOW | WS_EX_NOACTIVATE)
            user32.SetWindowPos(hwnd, 0, 0, 0, 0, 0, 0x0027)
            self.strips.append((win, mult))

        self.cur_thickness = self.thickness
        self.was_shaking = False
        self.set_visible(self.enabled)

    def set_visible(self, visible: bool):
        self.enabled = visible
        for win, _ in self.strips:
            win.deiconify() if visible else win.withdraw()

    def update(self, now: float, rank_col: str, speed_kmh: float, score: float, pct: float, shake: float):
        if not self.enabled:
            return
        if self.color_mode == "custom":
            base_col = self.custom_color
        elif self.color_mode == "speed":
            base_col = "#E040FB" if speed_kmh >= 350 else ("#FF4D6D" if speed_kmh >= 280 else ("#FFB020" if speed_kmh >= 200 else "#38A3FF"))
        else:
            base_col = rank_col

        in_overdrive = (0.90 <= pct < 0.999)
        if in_overdrive:
            overdrive = min(1.0, (pct - 0.90) / 0.10)
            target_thick = max(2, int(round(self.thickness * (1.0 - 0.62 * overdrive))))
            flash_high = math.sin(now * (6.5 + 16.5 * overdrive) * 2.0 * math.pi) > 0.0
            alpha = min(0.75, self.base_alpha * (1.25 if flash_high else 0.25))
        else:
            target_thick, flash_high, alpha = self.thickness, False, self.base_alpha
            if shake > 0.0:
                alpha = min(0.75, self.base_alpha * (1.0 + 0.8 * shake))
            elif self.pulse and score >= 1500.0:
                alpha = self.base_alpha * (0.72 + 0.35 * (0.5 + 0.5 * math.sin(now * (6.0 if score >= 6000.0 else 3.2))))

        rects = self._compute_rects(target_thick)
        need_geom = (target_thick != self.cur_thickness) or (shake > 0.0) or self.was_shaking
        self.cur_thickness = target_thick
        shatter_palette = ("#00E5FF", "#FF4D6D", "#FFFFFF", base_col)

        for idx, (win, mult) in enumerate(self.strips):
            col = ("#FFFFFF" if flash_high else base_col) if in_overdrive else (shatter_palette[(idx + int(now * 28)) % 4] if shake > 0.0 else base_col)
            win.configure(bg=col)
            win.attributes("-alpha", max(0.02, min(0.90, alpha * mult)))
            if need_geom:
                bx, by, bw, bh, _ = rects[idx]
                if shake > 0.0:
                    amp = 2.0 + 7.0 * shake
                    win.geometry(f"{bw}x{bh}+{bx + int(random.uniform(-amp, amp))}+{by + int(random.uniform(-amp, amp))}")
                else:
                    win.geometry(f"{bw}x{bh}+{bx}+{by}")
        self.was_shaking = (shake > 0.0)


class BottomCenterComboOverlay:
    CHROMA = "#010101"

    def __init__(self, root: tk.Tk, hud):
        self.root, self.hud = root, hud
        self.width, self.height = 440, 130
        sw, sh = root.winfo_screenwidth(), root.winfo_screenheight()
        def_x, def_y = max(20, sw - 760), max(20, sh - 220)
        init_x = int(self.hud.settings.get("combo_overlay_x", def_x) or def_x)
        init_y = int(self.hud.settings.get("combo_overlay_y", def_y) or def_y)

        self.win = tk.Toplevel(root)
        self.win.overrideredirect(True)
        self.win.attributes("-topmost", True)
        self.win.configure(bg=self.CHROMA)
        self.win.attributes("-transparentcolor", self.CHROMA)
        self.win.geometry(f"{self.width}x{self.height}+{init_x}+{init_y}")

        self.canvas = tk.Canvas(self.win, width=self.width, height=self.height, bg=self.CHROMA, highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)
        self._drag_x = self._drag_y = 0
        self.canvas.bind("<Button-1>", self._on_start_drag)
        self.canvas.bind("<B1-Motion>", self._on_drag)

        self.win.update()
        hwnd = user32.GetAncestor(self.win.winfo_id(), GA_ROOT) or self.win.winfo_id()
        style = user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
        user32.SetWindowLongW(hwnd, GWL_EXSTYLE, style | WS_EX_LAYERED | WS_EX_TOOLWINDOW | WS_EX_NOACTIVATE)
        user32.SetLayeredWindowAttributes(hwnd, 0x00010101, 255, LWA_COLORKEY)
        user32.SetWindowPos(hwnd, 0, 0, 0, 0, 0, 0x0027)

        self.visible = False
        self.apply_click_through(self.hud.settings["click_through"])
        self.win.withdraw()

    def apply_click_through(self, click_through: bool):
        if not self.win:
            return
        hwnd = user32.GetAncestor(self.win.winfo_id(), GA_ROOT) or self.win.winfo_id()
        style = user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
        user32.SetWindowLongW(hwnd, GWL_EXSTYLE, (style | WS_EX_TRANSPARENT) if click_through else (style & ~WS_EX_TRANSPARENT))
        user32.SetWindowPos(hwnd, 0, 0, 0, 0, 0, 0x0027)

    def _on_start_drag(self, event):
        self._drag_x, self._drag_y = event.x, event.y

    def _on_drag(self, event):
        nx, ny = self.win.winfo_x() + (event.x - self._drag_x), self.win.winfo_y() + (event.y - self._drag_y)
        self.win.geometry(f"+{nx}+{ny}")
        self.hud.settings["combo_overlay_x"], self.hud.settings["combo_overlay_y"] = nx, ny

    def set_visible(self, visible: bool):
        if visible == self.visible:
            return
        self.visible = visible
        self.win.deiconify() if visible else self.win.withdraw()

    def _shadow_text(self, x, y, text, fill, font, anchor="center"):
        self.canvas.create_text(x + 2, y + 2, text=text, fill="#08080A", font=font, anchor=anchor)
        self.canvas.create_text(x, y, text=text, fill=fill, font=font, anchor=anchor)

    def draw(self, now: float, combo, hide_meter: bool):
        if not self.visible:
            return
        c = self.canvas
        c.delete("all")
        letter, lyric, shake, switched, pct, rank_col, _, _ = combo.rank_state(now)
        cx = self.width // 2

        self._shadow_text(cx, 32, letter, rank_col, ("Impact", 36, "bold"))
        ly = 72.0
        if shake > 0.0:
            split = 1.5 + 4.5 * shake
            jx, jy = random.uniform(-3.0, 3.0) * shake, random.uniform(-1.5, 1.5) * shake
            c.create_text(cx - split + jx, ly - 2.0, text=lyric, fill="#00E5FF", font=("Consolas", 14, "bold"))
            c.create_text(cx + split + jx, ly + 2.0, text=lyric, fill="#FF4D6D", font=("Consolas", 14, "bold"))
            self._shadow_text(cx + jx, ly + jy, lyric, "#FFFFFF", ("Consolas", 14, "bold"))
            c.create_line(cx - 140, ly, cx + 140, ly, fill=self.CHROMA, width=max(1, int(1 + shake * 2)))
        elif now < combo.smash_flash_until:
            self._shadow_text(cx, ly, lyric, "#FFFFFF", ("Consolas", 16, "bold"))
        else:
            self._shadow_text(cx, ly, lyric, "#FFFFFF" if switched else rank_col, ("Consolas", 14, "bold"))

        if not hide_meter:
            bx0, bx1, by0, by1 = cx - 80, cx + 80, 92, 97
            c.create_rectangle(bx0, by0, bx1, by1, fill="#1B222C", outline="#08080A")
            c.create_rectangle(bx0, by0, bx0 + (bx1 - bx0) * pct, by1, fill=rank_col, outline="")

        sub_y = 110 if not hide_meter else 98
        if combo.paused_sb:
            self._shadow_text(cx, sub_y, "[SPEEDBREAKER PAUSED]", "#00E5FF", ("Consolas", 9, "bold"))
        elif combo.active_drain > 0.0:
            self._shadow_text(cx, sub_y, f"DRAIN -{combo.active_drain:.0f}/s (NEED {combo.min_speed_req:.0f}+ KM/H!)", "#FF4D6D", ("Consolas", 9, "bold"))
        else:
            parts = [f"{combo.mult}x ({combo.t_150:4.1f}s)"] if combo.mult > 0 else []
            for ts, msg, _ in list(combo.feed):
                if now - ts <= 5.0:
                    parts.append(msg)
                    break
            if parts:
                self._shadow_text(cx, sub_y, "  |  ".join(parts), "#FFD166", ("Consolas", 9, "bold"))


DEFAULT_RANK_COLORS = {
    "D":   "#7D8590",
    "C":   "#4FC3F7",
    "B":   "#3CE68A",
    "A":   "#FFD166",
    "S":   "#FF9F1C",
    "SS":  "#FF4D6D",
    "SSS": "#E040FB",
}


class StyleComboTracker:
    RANKS = [
        (0.0,     250.0,   "D",   "Dirty",            "DIANA!!!"),
        (250.0,   750.0,   "C",   "Crawling",         "IN MY SKIN!!!"),
        (750.0,   1500.0,  "B",   "Be My...",         "ROCK & ROLL QUEEN!!!"),
        (1500.0,  3000.0,  "A",   "And Another One",  "BITES THE DUST!!!"),
        (3000.0,  6000.0,  "S",   "Somebody Help Me", "STAYIN' ALIVE!!!"),
        (6000.0,  10000.0, "SS",  "Smells Like..",    "A DENIAL!!!"),
        (10000.0, 20000.0, "SSS", "Starless",         "BIBLE BLACK!!!"),
    ]

    GATE_RULES = {
        "D":   (150.0, []),
        "C":   (150.0, [(150.0, 50.0)]),
        "B":   (200.0, [(150.0, 100.0), (200.0, 50.0)]),
        "A":   (250.0, [(150.0, 200.0), (200.0, 100.0), (250.0, 50.0)]),
        "S":   (300.0, [(150.0, 600.0), (200.0, 300.0), (250.0, 150.0), (300.0, 50.0)]),
        "SS":  (300.0, [(150.0, 800.0), (200.0, 400.0), (250.0, 200.0), (300.0, 100.0)]),
        "SSS": (300.0, [(150.0, 2000.0), (200.0, 1000.0), (250.0, 500.0), (300.0, 250.0)]),
    }

    COP_REWARDS = {1: 25, 2: 50, 3: 100, 4: 250, 5: 500}

    def __init__(self, rank_colors=None):
        self.rank_colors = dict(DEFAULT_RANK_COLORS)
        if rank_colors:
            self.rank_colors.update(rank_colors)
        self.reset()

    def reset(self):
        self.score, self.max_score = 0.0, 20000.0
        self.feed = deque(maxlen=4)
        self.t_150 = self.t_300 = 0.0
        self.stage_150 = self.stage_300 = self.mult = self.last_mult = 0
        self.t_limiter = self.t_drift = self.t_nos = self.t_air = 0.0
        self.air_announced = self.rev_announced = self.rev_park_announced = False
        self.drift_stage = 0
        self.cooldowns = {}
        self.crash_window = deque()
        self.corner_window = deque()
        self.crash_cd_until = self.clutch_armed_until = self.smash_flash_until = 0.0
        self.drain_grace_until = 0.0
        self.below_50_armed = True
        self.prev_near_miss = self.prev_pursuit_dodge = self.prev_cops_dead = None
        self.prev_breaker = self.last_switched = self.paused_sb = False
        self.active_drain = 0.0
        self.min_speed_req = 150.0
        self.prev_gear, self.prev_rpm, self.shift_streak = 1, 0.0, 0

    def _emit(self, key, text, pts, color, cd=4.0):
        now = time.perf_counter()
        if now - self.cooldowns.get(key, -999.0) < cd:
            return
        self.cooldowns[key] = now
        self.score = min(self.max_score, self.score + pts)
        self.feed.appendleft((now, text, color))

    def _drain_for_rank(self, letter: str, speed_kmh: float) -> tuple:
        min_spd, rules = self.GATE_RULES[letter]
        for thresh, rate in rules:
            if speed_kmh < thresh:
                return min_spd, rate
        return min_spd, 0.0

    def update(self, now, dt, speed_kmh, accel_mps2, rpm, redline, gear, throttle, slip_angle,
               wheels_on_ground, nos, speedbreaker_on, near_miss_cnt, threat_ahead,
               pursuit_dodge_cnt, cops_dead_cnt, heat_lvl):
        self.crash_window.append((now, speed_kmh))
        while self.crash_window and now - self.crash_window[0][0] > 0.35:
            self.crash_window.popleft()

        self.corner_window.append((now, speed_kmh))
        while self.corner_window and now - self.corner_window[0][0] > 2.0:
            self.corner_window.popleft()

        recent_impact_peak = max((s for _, s in self.crash_window), default=speed_kmh)
        recent_2s_peak = max((s for _, s in self.corner_window), default=speed_kmh)

        if speedbreaker_on and not self.prev_breaker and speed_kmh >= 250.0 and threat_ahead:
            self.clutch_armed_until = now + 1.4
        self.prev_breaker = speedbreaker_on

        if speedbreaker_on:
            self.paused_sb = True
            self.active_drain = 0.0
            self.prev_gear, self.prev_rpm = gear, rpm
            return
        self.paused_sb = False

        heavy_crashed = False
        if recent_impact_peak >= 80.0 and speed_kmh < recent_impact_peak * 0.50 and accel_mps2 < -35.0 and now >= self.crash_cd_until:
            heavy_crashed = True
            self.crash_cd_until = now + 2.0
            self.clutch_armed_until = 0.0
            self.shift_streak = 0
            self.crash_window.clear()
            self.score = max(0.0, self.score * 0.50)
            self._emit("crash", "HEAVY CRASH! (-50% STYLE)", 0, "#FF4D6D", cd=2.0)

        if self.clutch_armed_until > 0.0 and now >= self.clutch_armed_until and not heavy_crashed:
            self.clutch_armed_until = 0.0
            self._emit("clutch", "CLUTCH! SPEEDBREAKER SAVE +150", 150, "#E040FB", cd=4.0)

        if self.prev_cops_dead is None:
            self.prev_cops_dead = cops_dead_cnt
        elif cops_dead_cnt > self.prev_cops_dead:
            delta = cops_dead_cnt - self.prev_cops_dead
            self.prev_cops_dead = cops_dead_cnt
            hl = max(1, min(5, int(heat_lvl)))
            pts = self.COP_REWARDS[hl] * delta
            if speed_kmh < recent_2s_peak * 0.90 or accel_mps2 < -2.0:
                self.drain_grace_until = max(self.drain_grace_until, now + 1.5)
            self._emit("copkill", f"COP WRECKED (HEAT {hl}) +{pts}", pts, "#FF9F1C", cd=0.3)

        if recent_2s_peak >= 100.0 and speed_kmh < recent_2s_peak * 0.50:
            if self.below_50_armed:
                self.drain_grace_until = max(self.drain_grace_until, now + 0.5)
                self.below_50_armed = False
        elif speed_kmh >= recent_2s_peak * 0.70:
            self.below_50_armed = True

        if self.prev_near_miss is None:
            self.prev_near_miss = near_miss_cnt
        elif near_miss_cnt > self.prev_near_miss:
            delta = near_miss_cnt - self.prev_near_miss
            self.prev_near_miss = near_miss_cnt
            nm_mult = 15 if speed_kmh >= 400 else (10 if speed_kmh >= 350 else (5 if speed_kmh >= 300 else (3 if speed_kmh >= 200 else (2 if speed_kmh >= 150 else 1))))
            pts = (25 * nm_mult) * delta
            self._emit("nm", f"NEAR MISS! +{pts} ({nm_mult}x)", pts, "#00E5FF", cd=0.4)

        if self.prev_pursuit_dodge is None:
            self.prev_pursuit_dodge = pursuit_dodge_cnt
        elif pursuit_dodge_cnt > self.prev_pursuit_dodge:
            delta = pursuit_dodge_cnt - self.prev_pursuit_dodge
            self.prev_pursuit_dodge = pursuit_dodge_cnt
            pts = 250 * delta
            self._emit("pursuit", f"DODGE / BREAKER! +{pts}", pts, "#FFD166", cd=0.5)

        if gear > self.prev_gear and self.prev_gear >= 2 and throttle > 0.7 and self.prev_rpm >= redline * 0.93 and speed_kmh >= 80.0:
            self.shift_streak = min(4, self.shift_streak + 1)
            s_pts = 25 * self.shift_streak
            self._emit("shift", f"PERFECT SHIFT x{self.shift_streak} (+{s_pts})", s_pts, "#3CE68A", cd=0.6)
        elif gear < self.prev_gear and speed_kmh < 50.0:
            self.shift_streak = 0
        self.prev_gear, self.prev_rpm = gear, rpm

        drifting = abs(slip_angle) > 0.25 and speed_kmh > 50.0 and wheels_on_ground >= 2
        airborne = (wheels_on_ground == 0)

        if drifting:
            self.t_drift += dt
            self.score = min(self.max_score, self.score + min(35.0, 15.0 + abs(slip_angle) * 20.0) * dt)
            if self.t_drift >= 1.5 and self.drift_stage < 1:
                self.drift_stage = 1
                self._emit("drift1", "SIDEWAYS (tokyo drift ass)", 35, "#38A3FF", cd=2.0)
            if self.t_drift >= 4.0 and self.drift_stage < 2:
                self.drift_stage = 2
                self._emit("drift2", "DRIFT KING (tire shop loves u)", 90, "#3CE68A", cd=2.0)
        else:
            self.t_drift = 0.0
            self.drift_stage = 0

        if airborne:
            self.t_air += dt
            if self.t_air >= 0.30:
                self.score = min(self.max_score, self.score + 50.0 * dt)
                if not self.air_announced and self.t_air >= 0.65:
                    self.air_announced = True
                    self._emit("air", "TO THE MOON (bro thinks he's Razor)" if self.t_air > 1.2 else "AIRBORNE +50/s", 30, "#00D4FF", cd=4.0)
        else:
            self.t_air = 0.0
            self.air_announced = False

        cur_letter, _, _, _, _, _, _, _ = self.rank_state(now)
        min_spd_req, drain_rate = self._drain_for_rank(cur_letter, speed_kmh)
        self.min_speed_req = min_spd_req

        raw_mult = 300 if speed_kmh >= 400 else (100 if speed_kmh >= 350 else (20 if speed_kmh >= 300 else (10 if speed_kmh >= 250 else (5 if speed_kmh >= 200 else (1 if speed_kmh >= 150 else 0)))))

        if drain_rate > 0.0 and not drifting and not airborne:
            self.mult = 0
            if now < self.drain_grace_until:
                self.active_drain = 0.0
            else:
                self.active_drain = drain_rate
                self.score = max(0.0, self.score - drain_rate * dt)
            self.t_150 = self.t_300 = 0.0
            self.stage_150 = self.stage_300 = 0
        else:
            self.active_drain = 0.0
            self.mult = raw_mult if speed_kmh >= min_spd_req else 0
            if self.mult > 0:
                self.score = min(self.max_score, self.score + self.mult * dt)
                self.t_150 += dt
                if self.t_150 >= 3.0 and self.stage_150 < 1:
                    self.stage_150 = 1
                    self._emit("150_3", "150+ KM/H FOR 3s (poser)", 20, "#8B949E", cd=1.0)
                if speed_kmh >= 300.0:
                    self.t_300 += dt
                    if self.t_300 >= 10.0 and self.stage_300 < 1:
                        self.stage_300 = 1
                        self._emit("300_10", "300+ KM/H FOR 10s (GETTING SOMEWHERE)", 200, "#FF9F1C", cd=1.0)
                    if self.t_300 >= 30.0 and self.stage_300 < 2:
                        self.stage_300 = 2
                        self._emit("300_30", "300+ KM/H FOR 30s (F#CKING PSYCHOOO)", 750, "#E040FB", cd=1.0)
                else:
                    self.t_300 = 0.0
                    self.stage_300 = 0

                if threat_ahead:
                    self.score = min(self.max_score, self.score + 35.0 * dt)
                    self._emit("slip", "SLIPSTREAM +35/s", 10, "#00E5FF", cd=4.0)

        if self.mult > self.last_mult:
            if self.mult == 5: self._emit("x5", "200+ KM/H (5x)", 15, "#4FC3F7", cd=3.0)
            elif self.mult == 10: self._emit("x10", "250+ KM/H (10x)", 30, "#3CE68A", cd=3.0)
            elif self.mult == 20: self._emit("x20", "300+ KM/H (20x)", 60, "#FFD166", cd=3.0)
            elif self.mult == 100: self._emit("x100", "350+ KM/H (100x)", 200, "#FF4D6D", cd=4.0)
            elif self.mult == 300: self._emit("x300", "REACHED 400 KM/H (You crossed the line..)", 500, "#E040FB", cd=10.0)
        self.last_mult = self.mult

        if rpm >= redline * 0.985 and throttle > 0.7:
            self.t_limiter += dt
            if speed_kmh < 8.0 and self.t_limiter >= 2.0 and not self.rev_park_announced:
                self.rev_park_announced = True
                self._emit("rev_park", "PARKING LOT REV GOD (poser)", 10, "#4FC3F7", cd=8.0)
            elif speed_kmh >= 40.0 and self.t_limiter >= 2.5 and not self.rev_announced:
                self.rev_announced = True
                self._emit("rev_lim", "BOUNCING LIMITER (rip pistons)", 25, "#FF4D6D", cd=7.0)
        else:
            self.t_limiter = 0.0
            self.rev_announced = self.rev_park_announced = False

        if gear == 0 and speed_kmh >= 50.0:
            self._emit("rev_spd", "50+ KM/H IN REVERSE (tow mater)", 40, "#FFD166", cd=8.0)
        if nos:
            self.t_nos += dt
            if self.t_nos >= 2.5:
                self._emit("nos", "FULL SEND NOS (danger to manifold)", 40, "#2EE57D", cd=8.0)
        else:
            self.t_nos = 0.0

        _, _, _, switched, _, _, _, _ = self.rank_state(now)
        if switched and not self.last_switched:
            self.smash_flash_until = now + 0.28
        self.last_switched = switched

    def rank_state(self, now: float):
        rank = self.RANKS[-1]
        for r in self.RANKS:
            if self.score < r[1]:
                rank = r
                break
        start_s, next_s, letter, line_a, line_b = rank
        color = self.rank_colors.get(letter, DEFAULT_RANK_COLORS[letter])
        pct = max(0.0, min(1.0, (self.score - start_s) / max(1.0, next_s - start_s)))
        is_switched = pct >= 0.90
        shake = max(0.0, (pct - 0.80) / 0.10) if (0.80 <= pct < 0.90) else 0.0
        lyric = line_b if is_switched else ("Be My, Be My, Be My..." if (letter == "B" and pct >= 0.85) else ("Be My, Be My..." if (letter == "B" and pct >= 0.80) else line_a))
        return letter, lyric, shake, is_switched, pct, color, start_s, next_s


class ControlPanelWindow:
    def __init__(self, hud):
        self.hud = hud
        self.win = self.notebook = self.bl_tree = self.lot_tree = self.shop_tree = self.shop_header_lbl = self.search_var = None
        self.catalog_data, self.setting_vars, self.color_btns = [], {}, {}

    def open_tab(self, tab_index=0):
        if self.win and tk.Toplevel.winfo_exists(self.win):
            self.notebook.select(tab_index)
            if tab_index == 2:
                self.refresh_shop()
            return
        self._build(tab_index)

    def toggle(self, tab_index=0):
        if self.win and tk.Toplevel.winfo_exists(self.win):
            self.win.destroy()
            self.win = None
            return
        self._build(tab_index)

    def _load_catalog(self):
        path = os.path.join(tempfile.gettempdir(), "nfsmw_car_catalog.json")
        if os.path.exists(path):
            try:
                with open(path, "r", encoding="utf-8") as f:
                    self.catalog_data = json.load(f)
            except Exception:
                self.catalog_data = []

    def _pick_rank_color(self, letter: str):
        cur = self.hud.settings["rank_colors"].get(letter, DEFAULT_RANK_COLORS[letter])
        _, hex_col = colorchooser.askcolor(color=cur, title=f"Choose Color for Rank {letter}", parent=self.win)
        if hex_col:
            self.hud.settings["rank_colors"][letter] = hex_col
            if letter in self.color_btns:
                self.color_btns[letter].configure(bg=hex_col)
            self.hud.combo.rank_colors[letter] = hex_col

    def _reset_rank_colors(self):
        self.hud.settings["rank_colors"] = dict(DEFAULT_RANK_COLORS)
        self.hud.combo.rank_colors = dict(DEFAULT_RANK_COLORS)
        for letter, btn in self.color_btns.items():
            btn.configure(bg=DEFAULT_RANK_COLORS[letter])

    def _build(self, tab_index):
        self._load_catalog()
        w = tk.Toplevel(self.hud.root)
        w.title("NFSMW Dyno — Blacklist PI, Car Lot, Shop & Settings")
        w.geometry("690x600+110+60")
        w.configure(bg="#10141A")
        w.attributes("-topmost", True)
        self.win = w

        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TNotebook", background="#10141A", borderwidth=0)
        style.configure("TNotebook.Tab", background="#1B222C", foreground="#E6EDF3", padding=[10, 5])
        style.map("TNotebook.Tab", background=[("selected", "#2E3B4E")])
        style.configure("Treeview", background="#0B0E12", foreground="#E6EDF3", fieldbackground="#0B0E12", rowheight=22)
        style.configure("Treeview.Heading", background="#1B222C", foreground="#00D4FF")

        nb = ttk.Notebook(w)
        nb.pack(fill="both", expand=True, padx=8, pady=8)
        self.notebook = nb

        tab_bl = tk.Frame(nb, bg="#10141A")
        nb.add(tab_bl, text="Blacklist Rankings")
        pi, rank_lbl, sub_txt, _, _, _ = compute_blacklist_pi(
            self.hud.locked_blacklist_hp, self.hud.vlted.mass_kg, self.hud.locked_grip,
            self.hud.upgs["nos"], self.hud.upgs["junkman"]
        )
        vmax = theoretical_vmax_kmh(self.hud.locked_blacklist_hp, self.hud.vlted.mass_kg)
        tk.Label(
            tab_bl,
            text=f"YOUR CAR: {self.hud.vlted.car_name}  |  PI: {pi:.0f} ({rank_lbl} - {sub_txt})\n{self.hud.locked_blacklist_hp:.0f} HP / {self.hud.vlted.mass_kg:.0f} kg / Grip {self.hud.locked_grip:.2f}x / NOS Lv{self.hud.upgs['nos']} / Theo Vmax {vmax:.0f} km/h",
            bg="#0B0E12", fg="#00D4FF", font=("Consolas", 9, "bold"), pady=6
        ).pack(fill="x", padx=6, pady=6)

        bl_tree = ttk.Treeview(tab_bl, columns=("rank", "pi", "nos", "car", "status"), show="headings")
        for col, txt, wcol in [("rank", "Rival", 105), ("pi", "PI", 60), ("nos", "NOS", 55), ("car", "Car", 250), ("status", "Matchup", 130)]:
            bl_tree.heading(col, text=txt)
            bl_tree.column(col, width=wcol, anchor="center" if col in ("pi", "nos", "status") else "w")
        bl_tree.pack(fill="both", expand=True, padx=6, pady=(0, 6))
        for _, r_name, r_pi, r_nos, r_car, _ in reversed(BLACKLIST_RIVALS):
            bl_tree.insert("", "end", values=(r_name, r_pi, r_nos, r_car, "BEAT" if pi >= r_pi else f"NEED +{r_pi - pi:.0f} PI"))
        self.bl_tree = bl_tree

        tab_lot = tk.Frame(nb, bg="#10141A")
        nb.add(tab_lot, text="Car Lot Stock PI")
        top_bar = tk.Frame(tab_lot, bg="#10141A")
        top_bar.pack(fill="x", padx=6, pady=6)
        tk.Label(top_bar, text="Filter:", bg="#10141A", fg="#E6EDF3", font=("Consolas", 9)).pack(side="left")
        self.search_var = tk.StringVar()
        self.search_var.trace_add("write", lambda *_: self._refresh_lot())
        tk.Entry(top_bar, textvariable=self.search_var, bg="#0B0E12", fg="#E6EDF3", insertbackground="#E6EDF3").pack(side="left", fill="x", expand=True, padx=6)
        tk.Button(top_bar, text="Reload", command=lambda: (self._load_catalog(), self._refresh_lot()), bg="#1B222C", fg="#00D4FF").pack(side="right")

        lot_tree = ttk.Treeview(tab_lot, columns=("name", "pi", "beats", "hp", "vmax", "mass"), show="headings")
        for col, txt, wcol in [("name", "Car", 165), ("pi", "Stock PI", 75), ("beats", "Blacklist", 125), ("hp", "Stock HP", 75), ("vmax", "Vmax km/h", 85), ("mass", "Mass kg", 75)]:
            lot_tree.heading(col, text=txt)
            lot_tree.column(col, width=wcol, anchor="center" if col != "name" else "w")
        lot_tree.pack(fill="both", expand=True, padx=6, pady=(0, 6))
        self.lot_tree = lot_tree
        self._refresh_lot()

        tab_shop = tk.Frame(nb, bg="#10141A")
        nb.add(tab_shop, text="Shop Upgrade Preview")
        self.shop_header_lbl = tk.Label(tab_shop, text="", bg="#0B0E12", fg="#3CE68A", font=("Consolas", 9, "bold"), pady=6, justify="left")
        self.shop_header_lbl.pack(fill="x", padx=6, pady=6)

        shop_tree = ttk.Treeview(tab_shop, columns=("part", "tier", "dhp", "dgrip", "dvmax", "dpi", "new_pi"), show="headings")
        for col, txt, wcol in [("part", "Part", 105), ("tier", "Next Upgrade", 115), ("dhp", "+Power", 85), ("dgrip", "+Grip", 75), ("dvmax", "+Vmax", 85), ("dpi", "+PI", 70), ("new_pi", "New PI", 85)]:
            shop_tree.heading(col, text=txt)
            shop_tree.column(col, width=wcol, anchor="center" if col not in ("part", "tier") else "w")
        shop_tree.pack(fill="both", expand=True, padx=6, pady=(0, 6))
        self.shop_tree = shop_tree
        self.refresh_shop()

        tab_set = tk.Frame(nb, bg="#10141A")
        nb.add(tab_set, text="HUD Settings")
        s = self.hud.settings
        checks = [
            ("combo_only_mode", "Combo-Only Mode (F5 - Show Standalone Combo HUD Only)"),
            ("auto_shop_popup", "Auto-Open Shop Upgrade Preview in Performance Shop / Safehouse"),
            ("show_blacklist_strip", "Show Blacklist PI Header Strip"),
            ("show_main_graph", "Show Main Dyno Graph"),
            ("show_nos_graph", "Show Green Nitrous Graph"),
            ("show_ind_graph", "Show Blue Induction PSI Graph"),
            ("show_accel_traction", "Show Accelerometer & Wheelspin/Traction"),
            ("show_drag_timers", "Show 0-100 / 200 / 300 / 400 Drag Timers"),
            ("show_combos", "Show Mini-Panel DMC Combo Box"),
            ("show_bottom_combo", "Show Draggable Standalone Combo Counter"),
            ("hide_combo_meter", "Hide Combo Score & Progress Bar (Blind Mode)"),
            ("vignette_enabled", "Enable Screen-Edge Vignette (F10)"),
            ("vignette_pulse", "Pulse Vignette on High Rank"),
            ("click_through", "Click-Through Mode (F6 - Uncheck to drag HUDs)"),
            ("mini_mode", "Mini Mode (F7)"),
        ]
        self.setting_vars = {}
        for key, label in checks:
            var = tk.BooleanVar(value=bool(s.get(key, True)))
            self.setting_vars[key] = var
            tk.Checkbutton(
                tab_set, text=label, variable=var, bg="#10141A", fg="#E6EDF3",
                selectcolor="#1B222C", activebackground="#10141A", activeforeground="#00D4FF",
                font=("Consolas", 9), command=self._apply_settings
            ).pack(anchor="w", padx=14, pady=1)

        row_opts = tk.Frame(tab_set, bg="#10141A")
        row_opts.pack(fill="x", padx=14, pady=5)
        tk.Label(row_opts, text="Speed Unit:", bg="#10141A", fg="#9BA7B4", font=("Consolas", 9)).pack(side="left")
        u_var = tk.StringVar(value=s.get("speed_unit", "kmh"))
        self.setting_vars["speed_unit"] = u_var
        ttk.Combobox(row_opts, textvariable=u_var, values=["kmh", "mph"], width=6, state="readonly").pack(side="left", padx=6)

        tk.Label(row_opts, text="Vignette Mode:", bg="#10141A", fg="#9BA7B4", font=("Consolas", 9)).pack(side="left", padx=(10, 0))
        vm_var = tk.StringVar(value=s.get("vignette_color_mode", "rank"))
        self.setting_vars["vignette_color_mode"] = vm_var
        ttk.Combobox(row_opts, textvariable=vm_var, values=["rank", "speed", "custom"], width=8, state="readonly").pack(side="left", padx=6)

        tk.Label(row_opts, text="Thick:", bg="#10141A", fg="#9BA7B4", font=("Consolas", 9)).pack(side="left", padx=(8, 0))
        vt_var = tk.IntVar(value=int(s.get("vignette_thickness_px", 14)))
        self.setting_vars["vignette_thickness_px"] = vt_var
        tk.Spinbox(row_opts, from_=4, to=50, textvariable=vt_var, width=4, bg="#0B0E12", fg="#E6EDF3").pack(side="left", padx=4)

        col_row = tk.Frame(tab_set, bg="#10141A")
        col_row.pack(fill="x", padx=14, pady=5)
        tk.Label(col_row, text="Rank Colors:", bg="#10141A", fg="#9BA7B4", font=("Consolas", 9)).pack(side="left", padx=(0, 6))
        self.color_btns = {}
        for letter in ("D", "C", "B", "A", "S", "SS", "SSS"):
            col = s["rank_colors"].get(letter, DEFAULT_RANK_COLORS[letter])
            btn = tk.Button(col_row, text=letter, width=4, bg=col, fg="#08080A", font=("Consolas", 8, "bold"), command=lambda l=letter: self._pick_rank_color(l))
            btn.pack(side="left", padx=3)
            self.color_btns[letter] = btn
        tk.Button(col_row, text="Reset", command=self._reset_rank_colors, bg="#1B222C", fg="#E6EDF3", font=("Consolas", 8)).pack(side="left", padx=8)

        btn_row = tk.Frame(tab_set, bg="#10141A")
        btn_row.pack(fill="x", padx=14, pady=6)
        tk.Button(btn_row, text="Apply & Save to config.json", command=self._save_settings, bg="#1F2A38", fg="#3CE68A", font=("Consolas", 9, "bold")).pack(side="left")
        tk.Label(btn_row, text="  F4=Shop F5=CmbOnly F6=Drag F7=Mini F9=Reset F10=Vig F11=Set F12=PI", bg="#10141A", fg="#8B949E", font=("Consolas", 7)).pack(side="left")
        nb.select(tab_index)

    def refresh_shop(self):
        if not (self.win and tk.Toplevel.winfo_exists(self.win) and self.shop_tree):
            return
        u, car_name = self.hud.upgs, self.hud.vlted.car_name
        stock_hp = self.hud.vlted.peak_hp() if self.hud.vlted.has_curve else max(150.0, self.hud.locked_blacklist_hp)
        if self.hud.in_shop:
            cur_hp, src_tag = self.hud.hp_cache.resolve_hp(car_name, stock_hp, u["engine"], u["induction"], u["junkman"])
        else:
            cur_hp, src_tag = max(self.hud.locked_blacklist_hp, stock_hp), "LIVE"

        mass, grip = self.hud.vlted.mass_kg, self.hud.locked_grip
        cur_pi, cur_rank, _, _, _, _ = compute_blacklist_pi(cur_hp, mass, grip, u["nos"], u["junkman"])
        cur_vmax = theoretical_vmax_kmh(cur_hp, mass)

        self.shop_header_lbl.config(
            text=f"CAR: {car_name} [{src_tag}]  |  HP: {cur_hp:.0f} HP  |  GRIP: {grip:.2f}x  |  VMAX: {cur_vmax:.0f} km/h  |  PI: {cur_pi:.0f} ({cur_rank})\n"
                 f"INSTALLED -> ENG:{u['engine']} IND:{u['induction']} TIR:{u['tires']} CHS:{u['chassis']} TRN:{u['trans']} BRK:{u['brakes']} NOS:{u['nos']}  JM:0x{u['junkman']:02X}"
        )
        self.shop_tree.delete(*self.shop_tree.get_children())
        tier_names = {1: "Lv1 Street", 2: "Lv2 Pro", 3: "Lv3 Super Pro", 4: "Junkman"}

        def add_row(part_name, tier_lbl, eng_l, ind_l, new_grip, new_nos, new_jm, same_hp=False):
            if same_hp:
                new_hp, tag = cur_hp, ""
            else:
                new_hp, t = self.hud.hp_cache.resolve_hp(car_name, stock_hp, eng_l, ind_l, new_jm)
                tag = " *" if t == "MEASURED" else ""
            new_pi, _, _, _, _, _ = compute_blacklist_pi(new_hp, mass, new_grip, new_nos, new_jm)
            new_vmax = theoretical_vmax_kmh(new_hp, mass)
            self.shop_tree.insert("", "end", values=(
                part_name, tier_lbl + tag, f"{new_hp - cur_hp:+.1f} hp", f"{new_grip - grip:+.3f}x",
                f"{new_vmax - cur_vmax:+.1f} km/h", f"{new_pi - cur_pi:+.1f}", f"{new_pi:.0f}"
            ))

        for lv in range(u["engine"] + 1, 4): add_row("Engine", tier_names[lv], lv, u["induction"], grip, u["nos"], u["junkman"])
        if not (u["junkman"] & 16): add_row("Engine", "Junkman", u["engine"], u["induction"], grip, u["nos"], u["junkman"] | 16)
        for lv in range(u["induction"] + 1, 4): add_row("Induction", tier_names[lv], u["engine"], lv, grip, u["nos"], u["junkman"])
        if not (u["junkman"] & 32): add_row("Induction", "Junkman", u["engine"], u["induction"], grip, u["nos"], u["junkman"] | 32)
        for lv in range(u["tires"] + 1, 4): add_row("Tires", tier_names[lv], u["engine"], u["induction"], grip + (lv - u["tires"]) * 0.035, u["nos"], u["junkman"], same_hp=True)
        if not (u["junkman"] & 1): add_row("Tires", "Junkman", u["engine"], u["induction"], grip + 0.035, u["nos"], u["junkman"] | 1, same_hp=True)
        for lv in range(u["chassis"] + 1, 4): add_row("Chassis", tier_names[lv], u["engine"], u["induction"], grip + (lv - u["chassis"]) * 0.020, u["nos"], u["junkman"], same_hp=True)
        if not (u["junkman"] & 4): add_row("Chassis", "Junkman", u["engine"], u["induction"], grip + 0.020, u["nos"], u["junkman"] | 4, same_hp=True)
        for lv in range(u["nos"] + 1, 4): add_row("Nitrous", tier_names[lv], u["engine"], u["induction"], grip, lv, u["junkman"], same_hp=True)
        if not (u["junkman"] & 64): add_row("Nitrous", "Junkman", u["engine"], u["induction"], grip, u["nos"], u["junkman"] | 64, same_hp=True)

    def _refresh_lot(self):
        if not self.lot_tree:
            return
        self.lot_tree.delete(*self.lot_tree.get_children())
        q = self.search_var.get().strip().lower() if self.search_var else ""
        rows = []
        for item in self.catalog_data:
            name = str(item.get("name", ""))
            if q and q not in name.lower():
                continue
            hp, mass = float(item.get("hp", 0.0)), float(item.get("mass", 1400.0))
            pi, r_lbl, _, _, _, _ = compute_blacklist_pi(hp, mass, 0.94, 0, 0)
            rows.append((pi, name, r_lbl, hp, theoretical_vmax_kmh(hp, mass), mass))
        if not rows:
            self.lot_tree.insert("", "end", values=("(Spawn in-game to populate)", "-", "-", "-", "-", "-"))
            return
        for pi, name, r_lbl, hp, vmax, mass in sorted(rows, reverse=True):
            self.lot_tree.insert("", "end", values=(name, f"{pi:.0f}", r_lbl, f"{hp:.0f}", f"{vmax:.0f}", f"{mass:.0f}"))

    def _apply_settings(self):
        for k, var in self.setting_vars.items():
            self.hud.settings[k] = var.get()
        self.hud.apply_runtime_settings()

    def _save_settings(self):
        self._apply_settings()
        self.hud.save_config()


class DynoHUD:
    BG, BORDER, ACCENT = "#10141A", "#2B3544", "#00D4FF"
    TQ_COLOR, HP_COLOR, WHP_COLOR, NOS_COLOR, IND_COLOR = "#FFB020", "#FF4D6D", "#3CE68A", "#2EE57D", "#38A3FF"

    DEFAULT_SETTINGS = {
        "combo_only_mode": False, "auto_shop_popup": True,
        "show_blacklist_strip": True, "show_main_graph": True,
        "show_nos_graph": True, "show_ind_graph": True,
        "show_accel_traction": True, "show_drag_timers": True,
        "show_combos": True, "show_bottom_combo": True,
        "hide_combo_meter": False, "vignette_enabled": True,
        "vignette_thickness_px": 14, "vignette_opacity": 0.28,
        "vignette_color_mode": "rank", "vignette_custom_color": "#FF4D6D",
        "vignette_pulse": True, "click_through": False, "mini_mode": False,
        "speed_unit": "kmh", "combo_overlay_x": 0, "combo_overlay_y": 0,
        "rank_colors": dict(DEFAULT_RANK_COLORS),
    }

    def __init__(self):
        self.base_dir = (
            os.path.dirname(sys.executable)
            if getattr(sys, "frozen", False)
            else os.path.dirname(os.path.abspath(__file__))
        )
        self.config_path = os.path.join(self.base_dir, "config.json")
        self.hp_cache = DrivingHPCache(os.path.join(self.base_dir, "dyno_hp_cache.json"))

        if os.path.exists(self.config_path):
            with open(self.config_path, "r", encoding="utf-8") as f:
                self.cfg = json.load(f)
        else:
            self.cfg = {"hud": {"x": 30, "y": 30, "refresh_ms": 33}, "vlted_engine": {}, "vignette": {}}

        self.hud_cfg, self.vig_cfg = self.cfg.get("hud", {}), self.cfg.get("vignette", {})
        self.settings = dict(self.DEFAULT_SETTINGS)
        self.settings["rank_colors"] = dict(DEFAULT_RANK_COLORS)
        for k in self.DEFAULT_SETTINGS:
            if k in self.hud_cfg:
                if k == "rank_colors" and isinstance(self.hud_cfg[k], dict):
                    self.settings["rank_colors"].update(self.hud_cfg[k])
                else:
                    self.settings[k] = self.hud_cfg[k]
        if isinstance(self.cfg.get("rank_colors"), dict):
            self.settings["rank_colors"].update(self.cfg["rank_colors"])
        if "enabled" in self.vig_cfg:
            self.settings["vignette_enabled"] = self.vig_cfg["enabled"]
        for vk in ("thickness_px", "opacity", "color_mode", "custom_color", "pulse"):
            if vk in self.vig_cfg:
                self.settings[f"vignette_{vk}"] = self.vig_cfg[vk]

        self.vlted = VltEdModel(self.cfg.get("vlted_engine", {}))
        self.shm = SharedMemoryReader()
        self.combo = StyleComboTracker(self.settings["rank_colors"])
        self.drag = DragTimer()
        self.prev_keys = {k: False for k in (VK_F4, VK_F5, VK_F6, VK_F7, VK_F8, VK_F9, VK_F10, VK_F11, VK_F12)}
        self.upgs = {"tires": 0, "brakes": 0, "chassis": 0, "trans": 0, "engine": 0, "induction": 0, "nos": 0, "junkman": 0}
        self.in_shop = self.was_in_shop = False

        # Windows Taskbar presence via root window + borderless overlay on win
        self.root = tk.Tk()
        self.root.title("NFSMW Pseudo-Dyno HUD")
        self.root.geometry("1x1+0+0")
        self.root.configure(bg="#000000")
        self.root.protocol("WM_DELETE_WINDOW", self._on_exit)

        self.win = tk.Toplevel(self.root)
        self.win.overrideredirect(True)
        self.win.attributes("-topmost", True)
        self.win.attributes("-alpha", 0.92)
        self.win.configure(bg=self.BG)

        self.root.bind("<Unmap>", lambda e: self.win.withdraw() if e.widget == self.root else None)
        self.root.bind("<Map>", lambda e: self.win.deiconify() if e.widget == self.root else None)

        self.vignette = ScreenVignette(self.root, self._vignette_dict())
        self.bottom_combo = BottomCenterComboOverlay(self.root, self)
        self.panel = ControlPanelWindow(self)

        self.width, self.height = 435, 560
        init_x = int(self.hud_cfg.get("x", 30))
        init_y = int(self.hud_cfg.get("y", 30))
        self.win.geometry(f"{self.width}x{self.height}+{init_x}+{init_y}")
        self.canvas = tk.Canvas(self.win, width=self.width, height=self.height, bg=self.BG, highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)

        self._drag_x = self._drag_y = 0
        self.btn_rects = {}
        self.canvas.bind("<Button-1>", self._on_click)
        self.canvas.bind("<B1-Motion>", self._on_drag)
        self.win.bind("<Escape>", lambda e: self._on_exit())

        self.last_time = time.perf_counter()
        self.last_speed_mps = self.smooth_whp = self.smooth_psi = self.smooth_g = self.demo_phase = 0.0
        self.last_nos_time = -999.0
        self.active_sig = None
        self.locked_blacklist_hp, self.locked_grip = 0.0, 1.0
        self._reset_session()

        self.root.update()
        self.apply_runtime_settings()
        self.root.after(10, self._tick)

    def _on_exit(self):
        try:
            self.save_config()
            self.shm.close()
        except Exception:
            pass
        self.root.destroy()

    def _vignette_dict(self):
        return {
            "enabled": self.settings["vignette_enabled"], "thickness_px": self.settings["vignette_thickness_px"],
            "opacity": self.settings["vignette_opacity"], "color_mode": self.settings["vignette_color_mode"],
            "custom_color": self.settings["vignette_custom_color"], "pulse": self.settings["vignette_pulse"],
        }

    def apply_runtime_settings(self):
        self.combo.rank_colors = dict(self.settings["rank_colors"])
        self.vignette.apply_config(self._vignette_dict())
        if self.settings["combo_only_mode"]:
            self.win.withdraw()
            self.bottom_combo.set_visible(True)
        else:
            self.win.deiconify()
            self.bottom_combo.set_visible(bool(self.settings["show_bottom_combo"]))
        self._apply_click_through()

    def save_config(self):
        self.cfg.setdefault("hud", {})
        self.cfg.setdefault("vignette", {})
        for k, v in self.settings.items():
            if k == "rank_colors":
                self.cfg["rank_colors"] = dict(v)
            elif k.startswith("vignette_"):
                self.cfg["vignette"]["enabled" if k == "vignette_enabled" else k.replace("vignette_", "")] = v
            else:
                self.cfg["hud"][k] = v
        self.cfg["hud"]["x"], self.cfg["hud"]["y"] = self.win.winfo_x(), self.win.winfo_y()
        with open(self.config_path, "w", encoding="utf-8") as f:
            json.dump(self.cfg, f, indent=2)

    def _apply_click_through(self):
        hwnd = user32.GetAncestor(self.win.winfo_id(), GA_ROOT) or self.win.winfo_id()
        style = user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
        user32.SetWindowLongW(hwnd, GWL_EXSTYLE, (style | WS_EX_LAYERED | WS_EX_TRANSPARENT) if self.settings["click_through"] else ((style | WS_EX_LAYERED) & ~WS_EX_TRANSPARENT))
        user32.SetWindowPos(hwnd, 0, 0, 0, 0, 0, 0x0027)
        self.bottom_combo.apply_click_through(self.settings["click_through"])

    def _set_size(self, w, h):
        if w != self.width or h != self.height:
            self.width, self.height = w, h
            self.canvas.config(width=w, height=h)
            self.win.geometry(f"{w}x{h}")

    def _on_click(self, event):
        for name, (x0, y0, x1, y1) in self.btn_rects.items():
            if x0 <= event.x <= x1 and y0 <= event.y <= y1:
                if name == "mini": self.settings["mini_mode"] = not self.settings["mini_mode"]
                elif name == "cmbo":
                    self.settings["combo_only_mode"] = not self.settings["combo_only_mode"]
                    self.apply_runtime_settings()
                elif name == "rst": self._reset_session()
                elif name == "shop": self.panel.toggle(2)
                elif name == "set": self.panel.toggle(3)
                elif name == "pi": self.panel.toggle(0)
                return
        self._drag_x, self._drag_y = event.x, event.y

    def _on_drag(self, event):
        self.win.geometry(f"+{self.win.winfo_x() + (event.x - self._drag_x)}+{self.win.winfo_y() + (event.y - self._drag_y)}")

    def _poll_hotkeys(self):
        for vk in (VK_F4, VK_F5, VK_F6, VK_F7, VK_F8, VK_F9, VK_F10, VK_F11, VK_F12):
            down = (user32.GetAsyncKeyState(vk) & 0x8000) != 0
            if down and not self.prev_keys[vk]:
                if vk == VK_F4: self.panel.toggle(2)
                elif vk == VK_F5:
                    self.settings["combo_only_mode"] = not self.settings["combo_only_mode"]
                    self.apply_runtime_settings()
                elif vk == VK_F6:
                    self.settings["click_through"] = not self.settings["click_through"]
                    self._apply_click_through()
                elif vk == VK_F7: self.settings["mini_mode"] = not self.settings["mini_mode"]
                elif vk == VK_F8: self.settings["show_combos"] = not self.settings["show_combos"]
                elif vk == VK_F9: self._reset_session()
                elif vk == VK_F10:
                    self.settings["vignette_enabled"] = not self.settings["vignette_enabled"]
                    self.vignette.set_visible(self.settings["vignette_enabled"])
                elif vk == VK_F11: self.panel.toggle(3)
                elif vk == VK_F12: self.panel.toggle(0)
            self.prev_keys[vk] = down

    def _reset_session(self, max_hp_hint=0.0, grip_hint=1.0):
        self.peak_hp = self.peak_hp_rpm = self.peak_tq = self.peak_tq_rpm = self.peak_nos_hp = self.peak_psi = self.peak_g_pos = self.peak_g_neg = 0.0
        self.locked_blacklist_hp = max_hp_hint if max_hp_hint > 0.0 else 0.0
        self.locked_grip = grip_hint if grip_hint > 0.5 else 1.0
        self.recorded_pull, self.clean_hp_map = {}, {}
        self.nos_history, self.ind_history = deque([0.0] * 70, maxlen=70), deque([0.0] * 70, maxlen=70)
        self.drag.reset()
        self.ref_sweep = self.vlted.reference_sweep(50) if self.vlted.has_curve else []
        ref_max = max((max(p[1], p[2]) for p in self.ref_sweep), default=300.0)
        self.max_graph_val = max(150.0, max(ref_max, self.locked_blacklist_hp) * 1.15)
        self.active_sig = self.vlted.signature()

    def _lookup_baseline_hp(self, rpm: float) -> float:
        if self.clean_hp_map:
            closest = min(self.clean_hp_map.keys(), key=lambda k: abs(k - rpm))
            if abs(closest - rpm) <= 350.0:
                return self.clean_hp_map[closest]
        return self.vlted.hp_at_rpm(rpm) if self.vlted.has_curve else 0.0

    def _tick(self):
        try:
            self._poll_hotkeys()
            now = time.perf_counter()
            dt = max(0.005, now - self.last_time)
            self.last_time = now

            pkt, ver = self.shm.read()
            if pkt is not None:
                n = max(0, min(16, pkt.torque_curve_len))
                curve = [clean_float(pkt.torque_curve[i], 0.0) for i in range(n)] if pkt.has_vlted_curve else []
                car_name = pkt.car_name.decode("ascii", errors="ignore") or "Active Car"
                self.vlted.load({
                    "car_name": car_name,
                    "idle_rpm": clean_float(pkt.idle_rpm, 850.0), "redline_rpm": clean_float(pkt.redline_rpm, 7000.0),
                    "max_rpm": clean_float(pkt.max_rpm, 7800.0), "torque_curve": curve,
                    "curb_mass_kg": clean_float(pkt.mass_kg, 1400.0),
                })

                if ver >= 5:
                    new_upgs = {
                        "tires": int(pkt.upg_tires), "brakes": int(pkt.upg_brakes), "chassis": int(pkt.upg_chassis),
                        "trans": int(pkt.upg_trans), "engine": int(pkt.upg_engine), "induction": int(pkt.upg_induction),
                        "nos": int(pkt.upg_nos), "junkman": int(pkt.junkman_mask),
                    }
                    self.in_shop = bool(pkt.in_shop)
                    ind_lvl = int(pkt.upg_induction)
                else:
                    new_upgs, self.in_shop, ind_lvl = dict(self.upgs), False, max(0, int(pkt.induction_level))

                upgs_changed = (new_upgs != self.upgs)
                self.upgs = new_upgs
                stock_pk = self.vlted.peak_hp() if self.vlted.has_curve else 200.0
                if self.in_shop:
                    max_hp_hint, _ = self.hp_cache.resolve_hp(car_name, stock_pk, new_upgs["engine"], new_upgs["induction"], new_upgs["junkman"])
                else:
                    road_hp = clean_float(pkt.max_hp, 0.0)
                    max_hp_hint = road_hp if road_hp > 20.0 else stock_pk
                grip_hint = clean_float(pkt.grip_factor, 1.0)

                if self.vlted.signature() != self.active_sig or (self.in_shop and upgs_changed):
                    self._reset_session(max_hp_hint, grip_hint)
                    if self.in_shop:
                        self.panel.refresh_shop()

                if self.in_shop and not self.was_in_shop and self.settings["auto_shop_popup"]:
                    self.panel.open_tab(2)
                self.was_in_shop = self.in_shop

                mode = "SHOP" if self.in_shop else f"ASI-v{ver}"
                rpm = max(0.0, clean_float(pkt.rpm, 0.0))
                spd_mps = max(0.0, clean_float(pkt.speed_mps, 0.0))
                gear = int(pkt.gear)
                raw_hp = max(0.0, clean_float(pkt.live_hp, 0.0))
                throttle = max(0.0, min(1.0, clean_float(pkt.throttle, 0.0)))
                slip_angle = clean_float(pkt.slip_angle, 0.0)
                wheels_on_ground = int(pkt.wheels_on_ground)
                traction = max(0.0, min(1.0, clean_float(pkt.wheel_traction, 1.0)))
                wheelspin = max(0.0, clean_float(pkt.wheelspin_pct, 0.0))
                nos_engaged = bool(pkt.nos_engaged)
                nos_cap = max(0.0, min(1.0, clean_float(pkt.nos_capacity, 0.0)))
                nos_boost = clean_float(pkt.nos_boost, 0.0)
                ind_max_psi = clean_float(pkt.induction_max_psi, 0.0)
                sb_on, nm_cnt, threat, pd_cnt = bool(pkt.speedbreaker_on), int(pkt.near_miss_count), bool(pkt.threat_ahead), int(pkt.pursuit_dodge_count)
                cops_dead = int(pkt.cops_destroyed_count) if ver >= 6 else 0
                heat_lvl = int(pkt.pursuit_heat_level) if ver >= 6 else 1

                if not self.in_shop and not nos_engaged and wheels_on_ground >= 3 and max_hp_hint > 20.0:
                    self.hp_cache.record(car_name, new_upgs["engine"], new_upgs["induction"], new_upgs["junkman"], max_hp_hint, self.vlted.mass_kg)
                    if self.locked_blacklist_hp <= 0.0:
                        self.locked_blacklist_hp, self.locked_grip = max_hp_hint, grip_hint
                elif self.in_shop and self.locked_blacklist_hp <= 0.0 and max_hp_hint > 0.0:
                    self.locked_blacklist_hp, self.locked_grip = max_hp_hint, grip_hint
            else:
                mode = f"DEMO:{self.shm.status}"
                self.in_shop = False
                self.demo_phase = (self.demo_phase + 0.02) % 1.0
                rpm = self.vlted.idle + (self.vlted.max_rpm - self.vlted.idle) * self.demo_phase
                spd_mps, gear, throttle, slip_angle, wheels_on_ground = 45.0 + 70.0 * self.demo_phase, 4, 1.0, 0.0, 4
                traction, wheelspin = 0.92, (8.0 if self.demo_phase < 0.25 else 0.0)
                nos_engaged, nos_cap, nos_boost = (self.demo_phase > 0.65), max(0.1, 1.0 - self.demo_phase * 0.6), 1.35
                ind_lvl, ind_max_psi, sb_on, nm_cnt, threat, pd_cnt, cops_dead, heat_lvl = 3, 18.0, False, 0, False, 0, 0, 1
                base_demo = self.vlted.hp_at_rpm(rpm)
                raw_hp = base_demo * (1.35 if nos_engaged else 1.0)
                if self.locked_blacklist_hp <= 0.0:
                    self.locked_blacklist_hp = max((p[2] for p in self.ref_sweep), default=300.0)
                    self.locked_grip = 1.05

            if nos_engaged:
                self.last_nos_time = now
            nos_settled = (not nos_engaged) and (now - self.last_nos_time > 0.6)
            grounded = wheels_on_ground >= 3
            bucket = int(round(rpm / 100.0) * 100)

            if not nos_engaged:
                clean_hp, nos_hp = raw_hp, 0.0
                if nos_settled and grounded and throttle > 0.1 and gear >= 2 and self.vlted.idle * 0.9 <= bucket <= self.vlted.max_rpm and clean_hp > 0.0:
                    self.clean_hp_map[bucket] = clean_hp
            else:
                base_hp = self._lookup_baseline_hp(rpm)
                if base_hp > 5.0 and raw_hp > base_hp:
                    clean_hp, nos_hp = base_hp, raw_hp - base_hp
                elif nos_boost > 1.05:
                    clean_hp = raw_hp / nos_boost
                    nos_hp = raw_hp - clean_hp
                elif 0.05 < nos_boost <= 1.05:
                    clean_hp = raw_hp / (1.0 + nos_boost)
                    nos_hp = raw_hp - clean_hp
                else:
                    clean_hp, nos_hp = raw_hp, 0.0

            tq = ((clean_hp * 5252.0) / rpm) if (clean_hp > 0.0 and rpm > 100.0) else (self.vlted.torque_at_rpm(rpm) if self.vlted.has_curve else 0.0)
            vlted_hp = self.vlted.hp_at_rpm(rpm) if self.vlted.has_curve else 0.0

            if ind_max_psi <= 0.0 and ind_lvl > 0:
                ind_max_psi = {1: 8.0, 2: 13.0, 3: 18.0, 4: 23.0}.get(ind_lvl, 12.0)
            if ind_max_psi > 0.0 and not self.in_shop:
                rpm_frac = max(0.0, min(1.0, (rpm - self.vlted.idle) / max(1.0, self.vlted.max_rpm - self.vlted.idle)))
                if throttle > 0.15:
                    self.smooth_psi += (ind_max_psi * throttle * (0.25 + 0.75 * (rpm_frac ** 0.7)) - self.smooth_psi) * min(1.0, dt * 6.0)
                else:
                    self.smooth_psi += (-4.5 * rpm_frac - self.smooth_psi) * min(1.0, dt * 9.0)
            else:
                self.smooth_psi = 0.0

            self.nos_history.append(nos_hp)
            self.ind_history.append(self.smooth_psi)

            accel = (spd_mps - self.last_speed_mps) / dt
            self.last_speed_mps = spd_mps
            self.smooth_g = self.smooth_g * 0.75 + max(-3.0, min(3.0, accel / 9.80665)) * 0.25
            if grounded:
                self.peak_g_pos = max(self.peak_g_pos, self.smooth_g)
                self.peak_g_neg = min(self.peak_g_neg, self.smooth_g)

            raw_whp = (self.vlted.mass_kg * accel * spd_mps) / 745.7 if (grounded and accel > 0.1 and spd_mps > 2.0 and gear >= 2) else 0.0
            self.smooth_whp = self.smooth_whp * 0.8 + raw_whp * 0.2

            if nos_settled and grounded and throttle > 0.1 and gear >= 2 and rpm <= self.vlted.max_rpm * 1.02:
                if clean_hp > self.peak_hp:
                    self.peak_hp, self.peak_hp_rpm = clean_hp, rpm
                if tq > self.peak_tq:
                    self.peak_tq, self.peak_tq_rpm = tq, rpm
                if max(clean_hp, tq) * 1.1 > self.max_graph_val:
                    self.max_graph_val = max(clean_hp, tq) * 1.15
                if self.vlted.idle * 0.9 <= bucket <= self.vlted.max_rpm and (clean_hp > 0.0 or tq > 0.0):
                    self.recorded_pull[bucket] = (tq, clean_hp, self.smooth_whp)

            self.peak_nos_hp = max(self.peak_nos_hp, nos_hp)
            self.peak_psi = max(self.peak_psi, self.smooth_psi)

            speed_kmh = spd_mps * 3.6
            if not self.in_shop and not self.settings["combo_only_mode"] and self.settings["show_drag_timers"]:
                self.drag.update(now, speed_kmh)
            if not self.in_shop and (self.settings["combo_only_mode"] or self.settings["show_combos"] or self.settings["show_bottom_combo"] or self.settings["vignette_enabled"]):
                self.combo.update(now, dt, speed_kmh, accel, rpm, self.vlted.redline, gear, throttle, slip_angle,
                                  wheels_on_ground, nos_engaged, sb_on, nm_cnt, threat, pd_cnt, cops_dead, heat_lvl)

            _, _, shake, _, pct, rank_col, _, _ = self.combo.rank_state(now)
            self.vignette.update(now, rank_col, speed_kmh, self.combo.score, pct, shake)
            self.bottom_combo.draw(now, self.combo, bool(self.settings["hide_combo_meter"]))

            if not self.settings["combo_only_mode"]:
                if self.settings["mini_mode"]:
                    self._draw_mini(mode, rpm, spd_mps, gear, tq, clean_hp, nos_engaged, nos_hp, nos_cap, self.smooth_psi, ind_max_psi)
                else:
                    self._draw_full(now, mode, rpm, spd_mps, gear, tq, clean_hp, self.smooth_whp, vlted_hp,
                                    nos_engaged, nos_hp, nos_cap, self.smooth_psi, ind_lvl, ind_max_psi, traction, wheelspin)
        except Exception as exc:
            traceback.print_exc()
            self.canvas.delete("all")
            self.canvas.create_text(12, 12, anchor="nw", text=f"HUD Error:\n{exc}", fill="#FF4D6D", font=("Consolas", 9), width=self.width - 24)
        finally:
            self.root.after(self.hud_cfg.get("refresh_ms", 33), self._tick)

    def _draw_btn(self, key, x0, y0, x1, y1, label, active=False):
        self.btn_rects[key] = (x0, y0, x1, y1)
        self.canvas.create_rectangle(x0, y0, x1, y1, fill="#1F2A38" if active else "#151B24", outline="#2E3B4E")
        self.canvas.create_text((x0 + x1) / 2, (y0 + y1) / 2, text=label, fill=self.ACCENT if active else "#8B949E", font=("Consolas", 7, "bold"))

    def _draw_mini(self, mode, rpm, spd_mps, gear, tq, hp, nos_on, nos_hp, nos_cap, psi, ind_max_psi):
        self._set_size(345, 108)
        c = self.canvas
        c.delete("all")
        self.btn_rects.clear()
        c.create_rectangle(2, 2, self.width - 2, self.height - 2, fill=self.BG, outline=self.BORDER, width=2)
        mode_col = "#3CE68A" if mode.startswith("ASI") else ("#38A3FF" if mode == "SHOP" else "#FFB020")
        c.create_text(10, 12, anchor="w", text=f"{self.vlted.car_name[:12]}", fill="#E6EDF3", font=("Consolas", 8, "bold"))
        self._draw_btn("mini", 106, 4, 152, 19, "F7:FULL", True)
        self._draw_btn("cmbo", 155, 4, 195, 19, "F5:CO", False)
        self._draw_btn("set",  198, 4, 238, 19, "F11:ST", False)
        self._draw_btn("rst",  241, 4, 281, 19, "F9:RST", False)
        c.create_text(self.width - 10, 12, anchor="e", text=mode, fill=mode_col, font=("Consolas", 8, "bold"))
        c.create_text(12, 34, anchor="w", text=f"BHP: {hp:6.1f}", fill=self.HP_COLOR, font=("Consolas", 11, "bold"))
        c.create_text(176, 34, anchor="w", text=f"TQ : {tq:5.1f} lb-ft", fill=self.TQ_COLOR, font=("Consolas", 11, "bold"))
        c.create_text(12, 56, anchor="w", text=f"NOS: +{nos_hp:4.0f} ({nos_cap*100:.0f}%)" if nos_on else f"NOS:  IDLE ({nos_cap*100:.0f}%)", fill=self.NOS_COLOR, font=("Consolas", 10, "bold"))
        c.create_text(176, 56, anchor="w", text=f"PSI: {psi:+5.1f}" if ind_max_psi > 0.0 else "PSI:   N/A", fill=self.IND_COLOR, font=("Consolas", 10, "bold"))
        c.create_rectangle(12, 72, self.width - 12, 78, fill="#1B222C", outline="")
        c.create_rectangle(12, 72, 12 + (self.width - 24) * max(0.0, min(1.0, rpm / max(1.0, self.vlted.max_rpm))), 78, fill="#FF4D6D" if rpm >= self.vlted.redline else self.ACCENT, outline="")
        unit = str(self.settings.get("speed_unit", "kmh")).lower()
        spd_val, spd_lbl = spd_mps * (2.23694 if unit == "mph" else 3.6), ("MPH" if unit == "mph" else "KM/H")
        gear_str = {0: "R", 1: "N"}.get(gear, str(max(1, gear - 1)))
        c.create_text(12, 93, anchor="w", text=f"RPM {rpm:4.0f} | G{gear_str}", fill="#9BA7B4", font=("Consolas", 8, "bold"))
        c.create_text(self.width - 12, 93, anchor="e", text=f"{spd_val:5.1f} {spd_lbl}  [F6:DRAG]", fill="#9BA7B4", font=("Consolas", 8, "bold"))

    def _draw_mini_wave(self, x0, y0, x1, y1, data, max_val, min_val, color, title, right_txt):
        c = self.canvas
        c.create_rectangle(x0, y0, x1, y1, fill="#0B0E12", outline="#232B36")
        c.create_text(x0 + 6, y0 + 9, anchor="w", text=title, fill=color, font=("Consolas", 8, "bold"))
        c.create_text(x1 - 6, y0 + 9, anchor="e", text=right_txt, fill="#E6EDF3", font=("Consolas", 8, "bold"))
        gx0, gy0, gx1, gy1 = x0 + 4, y0 + 20, x1 - 4, y1 - 4
        span = max(1.0, max_val - min_val)
        if min_val < 0.0 < max_val:
            zy = gy1 - ((0.0 - min_val) / span) * (gy1 - gy0)
            c.create_line(gx0, zy, gx1, zy, fill="#222B38", dash=(2, 2))
        pts = []
        for i, v in enumerate(data):
            pts.extend((gx0 + (i / max(1, len(data) - 1)) * (gx1 - gx0), gy1 - max(0.0, min(1.0, (v - min_val) / span)) * (gy1 - gy0)))
        if len(pts) >= 4:
            c.create_line(*pts, fill=color, width=2)

    def _draw_full(self, now, mode, rpm, spd_mps, gear, tq, hp, whp, vlted_hp,
                   nos_on, nos_hp, nos_cap, psi, ind_lvl, ind_max_psi, traction, wheelspin):
        s, w = self.settings, 435
        y = 24
        y_bl = y if s["show_blacklist_strip"] else None
        if s["show_blacklist_strip"]: y += 22
        y_rpm = y; y += 32
        y_pwr = y; y += 58
        y_main_g = y if s["show_main_graph"] else None
        if s["show_main_graph"]: y += 110
        has_boost_g = s["show_nos_graph"] or s["show_ind_graph"]
        y_boost_g = y if has_boost_g else None
        if has_boost_g: y += 84
        has_perf = s["show_accel_traction"] or s["show_drag_timers"]
        y_perf = y if has_perf else None
        perf_h = (46 if s["show_accel_traction"] else 0) + (40 if s["show_drag_timers"] else 0) + (4 if has_perf else 0)
        y += perf_h
        y_cmb = y if s["show_combos"] else None
        if s["show_combos"]: y += 130
        total_h = max(130, y + 6)
        self._set_size(w, total_h)

        c = self.canvas
        c.delete("all")
        self.btn_rects.clear()
        c.create_rectangle(2, 2, w - 2, total_h - 2, fill=self.BG, outline=self.BORDER, width=2)

        mode_col = "#3CE68A" if mode.startswith("ASI") else ("#38A3FF" if mode == "SHOP" else "#FFB020")
        c.create_text(10, 13, anchor="w", text=f"{self.vlted.car_name[:12]}", fill="#E6EDF3", font=("Consolas", 9, "bold"))
        self._draw_btn("mini", 104, 5, 144, 20, "F7:MN", False)
        self._draw_btn("cmbo", 147, 5, 187, 20, "F5:CO", False)
        self._draw_btn("shop", 190, 5, 232, 20, "F4:SHP", self.in_shop)
        self._draw_btn("pi",   235, 5, 275, 20, "F12:PI", False)
        self._draw_btn("set",  278, 5, 318, 20, "F11:ST", False)
        self._draw_btn("rst",  321, 5, 363, 20, "F9:RST", False)
        c.create_text(w - 10, 13, anchor="e", text=mode, fill=mode_col, font=("Consolas", 8, "bold"))

        if y_bl is not None:
            pi, _, bl_sub, bl_col, _, _ = compute_blacklist_pi(
                self.locked_blacklist_hp, self.vlted.mass_kg, self.locked_grip, self.upgs["nos"], self.upgs["junkman"]
            )
            vmax = theoretical_vmax_kmh(self.locked_blacklist_hp, self.vlted.mass_kg)
            c.create_rectangle(12, y_bl, w - 12, y_bl + 17, fill="#0B0E12", outline="#232B36")
            c.create_text(18, y_bl + 8, anchor="w", text=f"PI {pi:.0f} | {bl_sub[:26]}", fill=bl_col, font=("Consolas", 8, "bold"))
            c.create_text(w - 18, y_bl + 8, anchor="e", text=f"Vmax ~{vmax:.0f} km/h", fill="#9BA7B4", font=("Consolas", 7, "bold"))

        unit = str(s.get("speed_unit", "kmh")).lower()
        spd_val, spd_lbl = spd_mps * (2.23694 if unit == "mph" else 3.6), ("MPH" if unit == "mph" else "KM/H")
        gear_str = {0: "R", 1: "N"}.get(gear, str(max(1, gear - 1)))
        c.create_text(12, y_rpm + 9, anchor="w", text=f"RPM: {rpm:5.0f}", fill=self.ACCENT, font=("Consolas", 11, "bold"))
        c.create_text(172, y_rpm + 9, anchor="w", text=f"GEAR: {gear_str}", fill="#E6EDF3", font=("Consolas", 11, "bold"))
        c.create_text(w - 12, y_rpm + 9, anchor="e", text=f"{spd_val:5.1f} {spd_lbl}", fill="#E6EDF3", font=("Consolas", 11, "bold"))
        c.create_rectangle(12, y_rpm + 21, w - 12, y_rpm + 28, fill="#1B222C", outline="")
        c.create_rectangle(12, y_rpm + 21, 12 + (w - 24) * max(0.0, min(1.0, rpm / max(1.0, self.vlted.max_rpm))), y_rpm + 28, fill="#FF4D6D" if rpm >= self.vlted.redline else self.ACCENT, outline="")

        c.create_text(12, y_pwr + 10, anchor="w", text=f"Clean HP : {hp:6.1f} hp", fill=self.HP_COLOR, font=("Consolas", 10, "bold"))
        c.create_text(222, y_pwr + 10, anchor="w", text=f"Engine TQ: {tq:5.1f} lb-ft", fill=self.TQ_COLOR, font=("Consolas", 10, "bold"))
        c.create_text(12, y_pwr + 28, anchor="w", text=f"Dyno WHP : {whp:6.1f} whp", fill=self.WHP_COLOR, font=("Consolas", 10, "bold"))
        if vlted_hp > 0.0:
            c.create_text(222, y_pwr + 28, anchor="w", text=f"VltEd Ref: {vlted_hp:5.1f} hp", fill="#9BA7B4", font=("Consolas", 9))
        c.create_text(12, y_pwr + 45, anchor="w", text=f"PEAK: {self.peak_hp:5.1f} hp @ {self.peak_hp_rpm:.0f} | {self.peak_tq:5.1f} lb-ft @ {self.peak_tq_rpm:.0f}", fill="#8B949E", font=("Consolas", 8))

        if y_main_g is not None:
            gx0, gy0, gx1, gy1 = 12, y_main_g, w - 12, y_main_g + 102
            c.create_rectangle(gx0, gy0, gx1, gy1, fill="#0B0E12", outline="#232B36")
            def to_xy(r, val):
                rx = (r - self.vlted.idle) / max(1.0, self.vlted.max_rpm - self.vlted.idle)
                return gx0 + max(0.0, min(1.0, rx)) * (gx1 - gx0), gy1 - max(0.0, min(1.0, val / self.max_graph_val)) * (gy1 - gy0)
            for frac in (0.25, 0.5, 0.75):
                gy = gy1 - frac * (gy1 - gy0)
                c.create_line(gx0, gy, gx1, gy, fill="#181F28", dash=(2, 3))
            rl_x, _ = to_xy(self.vlted.redline, 0)
            c.create_line(rl_x, gy0, rl_x, gy1, fill="#5C202B", dash=(3, 3))
            if self.ref_sweep:
                tq_pts, hp_pts = [], []
                for r, r_tq, r_hp in self.ref_sweep:
                    tq_pts.extend(to_xy(r, r_tq)); hp_pts.extend(to_xy(r, r_hp))
                if len(tq_pts) >= 4:
                    c.create_line(*tq_pts, fill="#6E4E15", width=1.5, smooth=True)
                    c.create_line(*hp_pts, fill="#6E2333", width=1.5, smooth=True)
            buckets = sorted(self.recorded_pull.keys())
            if len(buckets) >= 2:
                rec_tq, rec_hp = [], []
                for b in buckets:
                    b_tq, b_hp, _ = self.recorded_pull[b]
                    rec_tq.extend(to_xy(b, b_tq)); rec_hp.extend(to_xy(b, b_hp))
                c.create_line(*rec_tq, fill=self.TQ_COLOR, width=2)
                c.create_line(*rec_hp, fill=self.HP_COLOR, width=2)
            cx, cy_hp = to_xy(rpm, hp)
            _, cy_tq = to_xy(rpm, tq)
            c.create_line(cx, gy0, cx, gy1, fill="#2E3B4E")
            c.create_oval(cx - 3, cy_hp - 3, cx + 3, cy_hp + 3, fill=self.HP_COLOR, outline="")
            c.create_oval(cx - 3, cy_tq - 3, cx + 3, cy_tq + 3, fill=self.TQ_COLOR, outline="")

        if y_boost_g is not None:
            nos_max = max(50.0, self.peak_nos_hp * 1.2)
            nos_lbl = f"+{nos_hp:.0f} HP ({nos_cap*100:.0f}%)" if nos_on else f"IDLE ({nos_cap*100:.0f}%)"
            ind_ceil, ind_lbl = max(10.0, ind_max_psi * 1.15), (f"{psi:+.1f} PSI (Lv{ind_lvl})" if ind_max_psi > 0.0 else "N/A (0.0)")
            if s["show_nos_graph"] and s["show_ind_graph"]:
                mid_x = w // 2
                self._draw_mini_wave(12, y_boost_g, mid_x - 4, y_boost_g + 76, self.nos_history, nos_max, 0.0, self.NOS_COLOR, "NITROUS", nos_lbl)
                self._draw_mini_wave(mid_x + 4, y_boost_g, w - 12, y_boost_g + 76, self.ind_history, ind_ceil, -5.0, self.IND_COLOR, "INDUCTION", ind_lbl)
            elif s["show_nos_graph"]:
                self._draw_mini_wave(12, y_boost_g, w - 12, y_boost_g + 76, self.nos_history, nos_max, 0.0, self.NOS_COLOR, "NITROUS", nos_lbl)
            else:
                self._draw_mini_wave(12, y_boost_g, w - 12, y_boost_g + 76, self.ind_history, ind_ceil, -5.0, self.IND_COLOR, "INDUCTION", ind_lbl)

        if y_perf is not None:
            c.create_rectangle(12, y_perf, w - 12, y_perf + perf_h - 4, fill="#0B0E12", outline="#232B36")
            cur_y = y_perf
            if s["show_accel_traction"]:
                c.create_text(20, cur_y + 11, anchor="w", text=f"ACCEL: {self.smooth_g:+5.2f}G", fill="#E6EDF3", font=("Consolas", 8, "bold"))
                c.create_text(w - 20, cur_y + 11, anchor="e", text=f"PEAK +{self.peak_g_pos:.2f}G / {self.peak_g_neg:.2f}G", fill="#8B949E", font=("Consolas", 8))
                gx_l, gx_r = 20, w - 20
                gx_mid = (gx_l + gx_r) / 2
                c.create_rectangle(gx_l, cur_y + 20, gx_r, cur_y + 26, fill="#1B222C", outline="")
                g_norm = max(-1.0, min(1.0, self.smooth_g / 1.8))
                g_col = self.WHP_COLOR if g_norm >= 0 else self.HP_COLOR
                c.create_rectangle(gx_mid, cur_y + 20, gx_mid + (gx_r - gx_mid) * g_norm, cur_y + 26, fill=g_col, outline="") if g_norm >= 0 else c.create_rectangle(gx_mid + (gx_mid - gx_l) * g_norm, cur_y + 20, gx_mid, cur_y + 26, fill=g_col, outline="")
                c.create_line(gx_mid, cur_y + 18, gx_mid, cur_y + 28, fill="#6E7681")
                trac_col = "#3CE68A" if traction >= 0.75 else ("#FFB020" if traction >= 0.45 else "#FF4D6D")
                spin_col = "#FF4D6D" if wheelspin > 20.0 else ("#FFB020" if wheelspin > 5.0 else "#8B949E")
                c.create_text(20, cur_y + 38, anchor="w", text=f"TRACTION: {traction*100:3.0f}%", fill=trac_col, font=("Consolas", 8, "bold"))
                c.create_text(160, cur_y + 38, anchor="w", text=f"SPIN: {wheelspin:3.0f}%", fill=spin_col, font=("Consolas", 8, "bold"))
                c.create_rectangle(255, cur_y + 35, w - 20, cur_y + 42, fill="#1B222C", outline="")
                c.create_rectangle(255, cur_y + 35, 255 + (w - 275) * traction, cur_y + 42, fill=trac_col, outline="")
                cur_y += 46
            if s["show_drag_timers"]:
                c.create_text(20, cur_y + 11, anchor="w", text=f"LAUNCH [{self.drag.state}]", fill=self.ACCENT if self.drag.state == "RUNNING" else "#8B949E", font=("Consolas", 8, "bold"))
                if self.drag.state == "RUNNING":
                    c.create_text(w - 20, cur_y + 11, anchor="e", text=f"ELAPSED: {self.drag.elapsed:5.2f}s", fill="#FFD166", font=("Consolas", 8, "bold"))
                col_w = (w - 40) / 4
                for idx, k in enumerate((100, 200, 300, 400)):
                    tx, tval = 20 + idx * col_w, self.drag.times[k]
                    c.create_text(tx, cur_y + 27, anchor="w", text=f"0-{k}:", fill="#9BA7B4", font=("Consolas", 8))
                    c.create_text(tx + 40, cur_y + 27, anchor="w", text=f"{tval:5.2f}s" if tval is not None else " --.--", fill="#3CE68A" if tval is not None else "#6E7681", font=("Consolas", 8, "bold"))

        if y_cmb is not None:
            dy0, dy1 = y_cmb, y_cmb + 124
            c.create_rectangle(12, dy0, w - 12, dy1, fill="#0B0E12", outline="#232B36")
            letter, lyric, shake, switched, pct, rank_col, start_s, next_s = self.combo.rank_state(now)
            c.create_text(74, dy0 + 32, text=letter, fill=rank_col, font=("Impact", 28, "bold"))
            lx, ly = 74.0, float(dy0 + 66)
            if shake > 0.0:
                split, jx, jy = 1.0 + 4.0 * shake, random.uniform(-2.8, 2.8) * shake, random.uniform(-1.5, 1.5) * shake
                c.create_text(lx - split + jx, ly - 1.5, text=lyric, fill="#00E5FF", font=("Consolas", 8, "bold"))
                c.create_text(lx + split + jx, ly + 1.5, text=lyric, fill="#FF4D6D", font=("Consolas", 8, "bold"))
                c.create_text(lx + jx, ly + jy, text=lyric, fill="#FFFFFF", font=("Consolas", 8, "bold"))
                c.create_line(18, ly, 132, ly, fill="#0B0E12", width=max(1, int(1 + shake * 2)))
            elif now < self.combo.smash_flash_until:
                c.create_text(lx, ly, text=lyric, fill="#FFFFFF", font=("Consolas", 9, "bold"))
            else:
                c.create_text(lx, ly, text=lyric, fill="#FFFFFF" if switched else rank_col, font=("Consolas", 8, "bold") if switched else ("Consolas", 8))
            if not s["hide_combo_meter"]:
                c.create_rectangle(20, dy1 - 30, 128, dy1 - 22, fill="#1B222C", outline="")
                c.create_rectangle(20, dy1 - 30, 20 + 108 * pct, dy1 - 22, fill=rank_col, outline="")
                cur_in_level = max(0.0, self.combo.score - start_s)
                span_level = max(1.0, next_s - start_s)
                c.create_text(74, dy1 - 12, text=f"{cur_in_level:.0f} / {span_level:.0f}", fill="#8B949E", font=("Consolas", 7, "bold"))
            else:
                c.create_text(74, dy1 - 16, text="[METER HIDDEN]", fill="#484F58", font=("Consolas", 7, "bold"))
            c.create_line(140, dy0 + 6, 140, dy1 - 6, fill="#232B36")
            if self.combo.paused_sb:
                c.create_text(150, dy0 + 14, anchor="w", text="[SPEEDBREAKER PAUSED]", fill="#00E5FF", font=("Consolas", 8, "bold"))
            elif self.combo.active_drain > 0.0:
                c.create_text(150, dy0 + 14, anchor="w", text=f"DRAIN -{self.combo.active_drain:.0f}/s (NEED {self.combo.min_speed_req:.0f}+!)", fill="#FF4D6D", font=("Consolas", 8, "bold"))
            elif self.combo.mult > 0:
                c.create_text(150, dy0 + 14, anchor="w", text=f"COMBO: {self.combo.mult}x ({self.combo.t_150:4.1f}s)", fill="#FFD166", font=("Consolas", 8, "bold"))
            else:
                c.create_text(150, dy0 + 14, anchor="w", text="HIT 150+ KM/H TO START COMBO", fill="#6E7681", font=("Consolas", 8, "bold"))
            y_msg = dy0 + 34
            for ts, msg, mcol in list(self.combo.feed):
                if now - ts <= 8.5:
                    c.create_text(150, y_msg, anchor="w", text=msg[:34], fill=mcol, font=("Consolas", 8, "bold"))
                    y_msg += 20


if __name__ == "__main__":
    DynoHUD().root.mainloop()