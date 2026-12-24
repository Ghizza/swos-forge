#!/usr/bin/env python3
import contextlib
import copy
import ctypes
import hashlib
import json
import os
import re
import shutil
import sys
import zlib

try:
    import tkinter as tk
    import tkinter.font as tkfont
    from tkinter import filedialog, messagebox, ttk
except ImportError:
    sys.exit("SWOSForge needs Tk to run (on Linux install the python3-tk package).")

SUPPORTED_SCHEMA = 3

ROLE_MASK = 0xE0
SKIN_MASK = 0x18
HEALTH_MASK = 0xE0


BALANCE_MAX = 100_000_000

BALANCE_PRESETS = (
    100_000,
    250_000,
    500_000,
    1_000_000,
    2_500_000,
    5_000_000,
    10_000_000,
    25_000_000,
    50_000_000,
    100_000_000,
)

BIN_KIT_OFFSET = 0xDB9A
BIN_KIT_SIZE = 10
BIN_TEAM_NAME_OFFSET = BIN_KIT_OFFSET - 21
BIN_TEAM_NAME_LEN = 19
BIN_TACTICS_OFFSET = 0xDB98
BIN_VALUES_DIRTY_OFFSET = (BIN_KIT_OFFSET - 26) + 59
BIN_BALANCE_OFFSET = 0xD5DC
BIN_OLD_BALANCE_OFFSET = BIN_BALANCE_OFFSET + 4
BIN_STARTING_BALANCE_OFFSET = BIN_BALANCE_OFFSET + 28
BIN_COUNTERS = (
    ("player_purchases", 0xD880),
    ("player_sales", 0xD882),
    ("transfer_pool_slots_used", 0xD876),
)
BIN_SQUAD_LIST_OFFSET = 0xDB60
BIN_SQUAD_LIST_SIZE = 32
BIN_PLAYERS_START = 0xDBCC
BIN_PLAYER_SIZE = 38
BIN_MAX_PLAYERS = 40
BIN_NATION_OFF, BIN_NUMBER_OFF, BIN_NAME_OFF, BIN_NAME_LEN = 0, 2, 3, 23
BIN_ROLE_OFF, BIN_HEALTH_OFF, BIN_SKILLS_OFF, BIN_VALUE_OFF, BIN_FORM_OFF = 26, 27, 28, 32, 37

JSON_TRANSFER_KEYS = (
    ("player_purchases", "Spent on buys:"),
    ("player_sales", "Collected from sales:"),
    ("transfer_pool_slots_used", "Transfer slots used:"),
)

STYLES = {
    0: "Plain",
    1: "Colored sleeves",
    2: "Vertical strips",
    3: "Horizontal strips",
}

COLORS = {
    0: ("Grey", "#B6B6B6"),
    1: ("White", "#FFFFFF"),
    2: ("Black", "#000000"),
    3: ("Orange", "#FF6D00"),
    4: ("Red", "#FF0000"),
    5: ("Blue", "#0000FF"),
    6: ("Maroon", "#6D0024"),
    7: ("Light blue", "#9292FF"),
    8: ("Green", "#00DF00"),
    9: ("Yellow", "#FFFF00"),
}

KIT_FIELDS = ["Style", "Primary color", "Secondary color", "Shorts", "Socks"]

TACTICS_POSITIONS_TABLE = {
    0:  (1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11),
    1:  (1, 2, 3, 4, 7, 5, 6, 8, 10, 9, 11),
    2:  (1, 2, 3, 4, 5, 6, 7, 8, 10, 9, 11),
    3:  (1, 2, 3, 4, 7, 5, 6, 8, 9, 10, 11),
    4:  (1, 2, 3, 5, 6, 4, 7, 8, 9, 10, 11),
    5:  (1, 2, 3, 4, 5, 6, 7, 9, 8, 10, 11),
    6:  (1, 2, 3, 4, 5, 7, 8, 6, 10, 11, 9),
    7:  (1, 2, 3, 5, 6, 4, 7, 9, 8, 10, 11),
    8:  (1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11),
    9:  (1, 2, 3, 4, 7, 5, 8, 10, 6, 11, 9),
    10: (1, 2, 3, 5, 4, 7, 6, 8, 10, 11, 9),
    11: (1, 6, 2, 3, 4, 5, 9, 7, 8, 10, 11),
}

DOMESTIC_DISCIPLINE = {
    0: "Clean",
    1: "1 match ban",
    2: "2 matches ban",
}

CONTINENTAL_DISCIPLINE = {
    0: "Clean",
    1: "1 Yellow card",
    2: "1 match ban",
    3: "2 matches ban",
}

POSITIONS = {
    0: "G", 1: "RB", 2: "LB", 3: "D",
    4: "RW", 5: "LW", 6: "M", 7: "A",
}

ROLE_ORDER = ("G", "RB", "D", "LB", "RW", "M", "LW", "A")

ROLE_RANK = {code: ROLE_ORDER.index(label) for code, label in POSITIONS.items()}

SKINS = {
    0x00: "Dark hair",
    0x08: "Blonde hair",
    0x10: "Black",
    0x18: "Unknown (18)",
}

HEALTH = {
    0x00: "Fit",
    0x20: "Minor injury",
    0x40: "1 match out",
    0x60: "2 matches out",
    0x80: "3 matches out",
    0xA0: "4 matches out",
    0xC0: "Severe injury",
    0xE0: "Season over",
}

SKILL_NAMES = ["PA", "VE", "HE", "TA", "CO", "SP", "FI"]

JSON_SKILL_KEYS = ["passing", "velocity", "heading", "tackling", "control", "speed", "finishing"]

AVG_TEAM_VALUES = [
    5, 5, 6, 8, 10, 13, 15, 17, 20, 21,
    23, 25, 26, 28, 30, 32, 34, 35, 37, 38,
    39, 40, 41, 42, 43, 44, 45, 47, 48, 49,
    51, 53, 54, 56, 57, 58, 59, 61, 62, 63,
    65, 66, 67, 68, 69, 70, 71, 73, 76, 76,
]

AVG_TEAM_VALUE_BASES = [
    0,
    5, 10, 15, 20, 25, 30, 35, 40, 45, 50,
    55, 60, 65, 70, 75, 80, 85, 90, 95, 100,
    110, 120, 130, 140, 150, 160, 170, 180, 190, 200,
    225, 250, 275, 300, 350, 400, 450, 500, 550, 600,
    650, 700, 750, 800, 850, 900, 950, 1000, 1100, 1200,
    1300, 1400, 1500, 1600, 1700, 1800, 1900, 2000, 2250, 2500,
    2750, 3000, 3500, 4000, 4500, 5000, 6000, 7000, 8000, 9000,
    10000, 11000, 12000, 13000, 14000, 15000, 16000, 17000, 18000, 19000,
]

FORM_DIVISORS = (
    [4] * 12 + [5] * 6 + [6] * 2 + [7] * 9 +
    [8] * 6 + [9] * 3 + [10] * 2 + [12] * 3 + [15] * 7
)


def format_eur_k(val_k):
    if val_k >= 1000:
        return f"€{val_k / 1000:.2f}M".rstrip("0").rstrip(".")
    return f"€{val_k}K"


VALUES = [
    format_eur_k(AVG_TEAM_VALUE_BASES[AVG_TEAM_VALUES[i]]) if i < 49 else "€15M+"
    for i in range(50)
]

OUTFIELD_STAR_THRESHOLDS = (
    (3, 1),
    (6, 2),
    (10, 3),
    (15, 4),
    (21, 5),
    (28, 6),
    (33, 7),
    (39, 8),
    (46, 9),
    (49, 10),
)

NATIONS_TABLE = [
    (0x00, "ALB", "Albania"), (0x01, "AUT", "Austria"), (0x02, "BEL", "Belgium"),
    (0x03, "BUL", "Bulgaria"), (0x04, "CRO", "Croatia"), (0x05, "CYP", "Cyprus"),
    (0x06, "TCH", "Czech Republic"), (0x07, "DEN", "Denmark"), (0x08, "ENG", "England"),
    (0x09, "EST", "Estonia"), (0x0A, "FAR", "Faroe Islands"), (0x0B, "FIN", "Finland"),
    (0x0C, "FRA", "France"), (0x0D, "GER", "Germany"), (0x0E, "GRE", "Greece"),
    (0x0F, "HUN", "Hungary"), (0x10, "ISL", "Iceland"), (0x11, "ISR", "Israel"),
    (0x12, "ITA", "Italy"), (0x13, "LAT", "Latvia"), (0x14, "LIT", "Lithuania"),
    (0x15, "LUX", "Luxembourg"), (0x16, "MLT", "Malta"), (0x17, "HOL", "Holland"),
    (0x18, "NIR", "Northern Ireland"), (0x19, "NOR", "Norway"), (0x1A, "POL", "Poland"),
    (0x1B, "POR", "Portugal"), (0x1C, "ROM", "Romania"), (0x1D, "RUS", "Russia"),
    (0x1E, "SMR", "San Marino"), (0x1F, "SCO", "Scotland"), (0x20, "SLO", "Slovenia"),
    (0x21, "SWE", "Sweden"), (0x22, "TUR", "Turkey"), (0x23, "UKR", "Ukraine"),
    (0x24, "WAL", "Wales"), (0x25, "YUG", "Yugoslavia"), (0x26, "BLS", "Belarus"),
    (0x27, "SVK", "Slovakia"), (0x28, "ESP", "Spain"), (0x29, "ARM", "Armenia"),
    (0x2A, "BOS", "Bosnia Herzegovina"), (0x2B, "AZB", "Azerbaijan"), (0x2C, "GEO", "Georgia"),
    (0x2D, "SWI", "Switzerland"), (0x2E, "IRL", "Rep. of Ireland"), (0x2F, "MAC", "FYR Macedonia"),
    (0x30, "TRK", "Turkmenistan"), (0x31, "LIE", "Liechtenstein"), (0x32, "MOL", "Moldova"),
    (0x33, "CRC", "Costa Rica"), (0x34, "SAL", "El Salvador"), (0x35, "GUA", "Guatemala"),
    (0x36, "HON", "Honduras / Hong Kong"), (0x37, "BHM", "Bahamas"), (0x38, "MEX", "Mexico"),
    (0x39, "PAN", "Panama"), (0x3A, "USA", "USA"), (0x3B, "BAH", "Bahrain"),
    (0x3C, "NIC", "Nicaragua"), (0x3D, "BER", "Bermuda"), (0x3E, "JAM", "Jamaica"),
    (0x3F, "TRI", "Trinidad Tobago"), (0x40, "CAN", "Canada"), (0x41, "BAR", "Barbados"),
    (0x42, "ELS", "El Salvador (alt.)"), (0x43, "SVC", "St. Vincent/Grenadines"), (0x44, "ARG", "Argentina"),
    (0x45, "BOL", "Bolivia"), (0x46, "BRA", "Brazil"), (0x47, "CHL", "Chile"),
    (0x48, "COL", "Colombia"), (0x49, "ECU", "Ecuador"), (0x4A, "PAR", "Paraguay"),
    (0x4B, "SUR", "Surinam"), (0x4C, "URU", "Uruguay"), (0x4D, "VEN", "Venezuela"),
    (0x4E, "GUY", "Guyana"), (0x4F, "PER", "Peru"), (0x50, "ALG", "Algeria"),
    (0x51, "SAF", "South Africa"), (0x52, "BOT", "Botswana"), (0x53, "BFS", "Burkina Faso"),
    (0x54, "BUR", "Burundi"), (0x55, "LES", "Lesotho"), (0x56, "ZAI", "DR Congo (Zaire)"),
    (0x57, "ZAM", "Zambia"), (0x58, "GHA", "Ghana"), (0x59, "SEN", "Senegal"),
    (0x5A, "CIV", "Ivory Coast"), (0x5B, "TUN", "Tunisia"), (0x5C, "MLI", "Mali"),
    (0x5D, "MDG", "Madagascar"), (0x5E, "CMR", "Cameroon"), (0x5F, "CHD", "Chad"),
    (0x60, "UGA", "Uganda"), (0x61, "LIB", "Liberia"), (0x62, "MOZ", "Mozambique"),
    (0x63, "KEN", "Kenya"), (0x64, "SUD", "Sudan"), (0x65, "SWA", "Swaziland"),
    (0x66, "ANG", "Angola"), (0x67, "TOG", "Togo"), (0x68, "ZIM", "Zimbabwe"),
    (0x69, "EGY", "Egypt"), (0x6A, "TAN", "Tanzania"), (0x6B, "NIG", "Nigeria / Niger"),
    (0x6C, "ETH", "Ethiopia"), (0x6D, "GAB", "Gabon"), (0x6E, "SIE", "Sierra Leone"),
    (0x6F, "BEN", "Benin"), (0x70, "CON", "Congo"), (0x71, "GUI", "Guinea"),
    (0x72, "SRL", "Sri Lanka (alt.)"), (0x73, "MAR", "Morocco"), (0x74, "GAM", "Gambia"),
    (0x75, "MLW", "Malawi"), (0x76, "JAP", "Japan"), (0x77, "TAI", "Taiwan"),
    (0x78, "IND", "India / Indonesia"), (0x79, "BAN", "Bangladesh"), (0x7A, "BRU", "Brunei"),
    (0x7B, "IRA", "Iraq / Iran"), (0x7C, "JOR", "Jordan"), (0x7D, "SRI", "Sri Lanka"),
    (0x7E, "SYR", "Syria"), (0x7F, "KOR", "South Korea"), (0x80, "IRN", "Iran"),
    (0x81, "VIE", "Vietnam"), (0x82, "MLY", "Malaysia"), (0x83, "SAU", "Saudi Arabia"),
    (0x84, "YEM", "Yemen"), (0x85, "KUW", "Kuwait"), (0x86, "LAO", "Laos"),
    (0x87, "NKR", "North Korea"), (0x88, "OMA", "Oman"), (0x89, "PAK", "Pakistan"),
    (0x8A, "PHI", "Philippines"), (0x8B, "CHN", "China"), (0x8C, "SGP", "Singapore"),
    (0x8D, "MAU", "Mauritius"), (0x8E, "MYA", "Myanmar"), (0x8F, "PAP", "Papua New Guinea"),
    (0x90, "TAD", "Thailand"), (0x91, "UZB", "Uzbekistan"), (0x92, "QAT", "Qatar"),
    (0x93, "UAE", "United Arab Emirates"), (0x94, "AUS", "Australia"), (0x95, "NZL", "New Zealand"),
    (0x96, "FIJ", "Fiji"), (0x97, "SOL", "Solomon Islands"), (0x98, "CUS", "Custom"),
]

NATIONS = {code: (abbr, name) for code, abbr, name in NATIONS_TABLE}


def calc_std_eur_k(p):
    price = max(0, min(49, int(p.get("price", 0))))
    return AVG_TEAM_VALUE_BASES[AVG_TEAM_VALUES[price]]


def calc_actual_eur_k(p):
    price = max(0, min(49, int(p.get("price", 0))))
    form_raw = int(p.get("form", 0))
    form_u8 = form_raw & 0xFF
    flags = int(p.get("flags", 0))
    if form_u8 == 0x9A:
        return -1
    if form_u8 == 0x9B:
        return -2
    if flags & 0x02:
        return -3
    eff_form = form_raw * 2 if (flags & 0x01) else form_raw
    form_factor = int(eff_form / FORM_DIVISORS[price])
    disp_tier = max(1, min(80, AVG_TEAM_VALUES[price] + form_factor))
    return AVG_TEAM_VALUE_BASES[disp_tier]


def format_actual_eur_value(p):
    val_k = calc_actual_eur_k(p)
    if val_k == -1:
        return "RES  "
    if val_k == -2:
        return "TRIAL  "
    if val_k == -3:
        return "LOAN  "
    std_k = calc_std_eur_k(p)
    arrow = " ▲" if val_k > std_k else (" ▼" if val_k < std_k else " =")
    return f"{format_eur_k(val_k)}{arrow}"


def nation_label(code):
    code = code & 0xFF
    if code in NATIONS:
        abbr, name = NATIONS[code]
        return f"{abbr} - {name}"
    return f"Unknown ({code:02X})"


def nation_abbr(code):
    code = code & 0xFF
    return NATIONS[code][0] if code in NATIONS else f"{code:02X}?"


def role_labels(byte):
    return (
        POSITIONS[(byte & ROLE_MASK) >> 5],
        SKINS.get(byte & SKIN_MASK, f"Unknown ({byte & SKIN_MASK:02X})"),
    )


def health_label(byte):
    return HEALTH[byte & HEALTH_MASK]


def plain_money(text):
    text = text.replace("€", "")
    return re.sub(r"(\d+)\.(\d*?)0*M", lambda m: m.group(1) + ("." + m.group(2) if m.group(2) else "") + "M", text)


def value_label(code):
    return VALUES[code] if 0 <= code < len(VALUES) else "unknown"


def skill_real(nibble):
    return nibble & 0x07


def skill_flag(nibble):
    return bool(nibble & 0x08)


def skill_rating(skill_sum, role, value_code=0):
    if role == "G":
        if not (0 <= value_code < len(VALUES)):
            return -1.0, "-"
        half_steps = min(10, (value_code // 4) + 1)
    else:
        half_steps = 10
        for max_sum, steps in OUTFIELD_STAR_THRESHOLDS:
            if skill_sum <= max_sum:
                half_steps = steps
                break

    rating = half_steps * 0.5
    full, half = divmod(half_steps, 2)
    text = ("★" * full) + ("½" if half else "")
    return rating, text


def resolve_price(label, current_code):
    if label == value_label(current_code):
        return current_code
    for code in range(len(VALUES)):
        if VALUES[code] == label:
            return code
    raise ValueError(label)


KIT_VARIANTS = [(0, 1, 'Silver', '#CCCCDD'),
    (0, 2, 'Dark grey', '#666666'),
    (1, 1, 'Cream', '#EEEECC'),
    (2, 1, 'Anthracite', '#223333'),
    (2, 2, 'Graphite', '#333344'),
    (3, 1, 'Neon orange', '#FF4400'),
    (3, 2, 'Copper', '#BB6622'),
    (3, 3, 'Light orange', '#EE8800'),
    (3, 4, 'Apricot', '#FFBB77'),
    (4, 1, 'Coral', '#EE7755'),
    (4, 2, 'Salmon', '#FF9988'),
    (4, 3, 'Carmine', '#CC2244'),
    (4, 4, 'Dark red', '#990011'),
    (5, 1, 'Royal blue', '#3344BB'),
    (5, 2, 'Steel blue', '#114477'),
    (5, 3, 'Teal', '#006677'),
    (5, 4, 'Azure', '#0077CC'),
    (5, 5, 'Navy', '#000055'),
    (6, 1, 'Chocolate', '#442211'),
    (6, 2, 'Brown', '#664400'),
    (6, 3, 'Fuchsia', '#DD0088'),
    (6, 4, 'Purple', '#9955BB'),
    (6, 5, 'Violet', '#770088'),
    (6, 6, 'Neon pink', '#FF44FF'),
    (6, 7, 'Lilac', '#BB99CC'),
    (6, 8, 'Pink', '#FF99BB'),
    (7, 1, 'Sky blue', '#66BBFF'),
    (7, 2, 'Cyan', '#00DDFF'),
    (8, 1, 'Neon green', '#77FF00'),
    (8, 2, 'Lime', '#99DD55'),
    (8, 3, 'Mint', '#88FFCC'),
    (8, 4, 'Turquoise', '#00AAAA'),
    (8, 5, 'Emerald', '#229944'),
    (8, 6, 'Dark green', '#006633'),
    (9, 1, 'Neon yellow', '#CCFF22'),
    (9, 2, 'Lemon', '#FFFF99'),
    (9, 3, 'Beige', '#CCBB88'),
    (9, 4, 'Mustard', '#BB9933'),
    (9, 5, 'Gold', '#EEBB22'),
    (9, 6, 'Olive', '#667700')]

KIT_PATTERNS_EXT = [(1, 0, 'Chest band'), (2, 1, 'Centre stripe'), (3, 1, 'Shoulders'), (4, 0, 'Sash'), (5, 1, 'Halves'), (6, 3, 'Checks')]

KIT_COLOURS = {}
for _b in sorted(COLORS):
    KIT_COLOURS[(_b, 0)] = COLORS[_b]
    for _base, _var, _name, _rgb in KIT_VARIANTS:
        if _base == _b:
            KIT_COLOURS[(_b, _var)] = (_name, _rgb)

KIT_STYLES = {(t, 0): STYLES[t] for t in sorted(STYLES)}
for _p, _fb, _name in KIT_PATTERNS_EXT:
    KIT_STYLES[(_fb, _p)] = _name + " (new)"


def kit_field_label(index, pair):
    pair = (int(pair[0]), int(pair[1]))
    if index == 0:
        return KIT_STYLES.get(pair, f"Style {pair[0]}/{pair[1]}")
    if pair in KIT_COLOURS:
        return KIT_COLOURS[pair][0]
    return f"Colour {pair[0]}/{pair[1]}"


def kit_colour_hex(pair):
    return KIT_COLOURS.get((int(pair[0]), int(pair[1])), ("", "#808080"))[1]


KIT_KEYS_1 = (
    "primary_shirt_type", "primary_stripes_color", "primary_basic_color",
    "primary_shorts_color", "primary_socks_color",
)
KIT_KEYS_2 = (
    "secondary_shirt_type", "secondary_stripes_color", "secondary_basic_color",
    "secondary_shorts_color", "secondary_socks_color",
)
KIT_VAR_KEYS_1 = (
    "primary_shirt_pattern", "primary_stripes_variant", "primary_basic_variant",
    "primary_shorts_variant", "primary_socks_variant",
)
KIT_VAR_KEYS_2 = (
    "secondary_shirt_pattern", "secondary_stripes_variant", "secondary_basic_variant",
    "secondary_shorts_variant", "secondary_socks_variant",
)
SPACED_KEYS = frozenset(
    {"schema_version", "file_kind", "world", "num_selected_teams",
     "national_files", "club_ranges", "season"}
)
CONTINENTAL_TAGS = ("UEFA", "EURO", "CHAMPIONS", "LIBERTADORES", "WORLD", "CUP WINNERS")


class SaveError(Exception):
    pass


def abbreviate_comp(name):
    name = name.strip().upper()
    if not name:
        return ""
    known = {
        "UEFA CHAMPIONS LEAGUE": "UCL",
        "UEFA EUROPA LEAGUE": "UEL",
        "UEFA CONFERENCE LEAGUE": "UEC",
        "PREMIER LEAGUE": "EPL",
        "FA CUP": "FAC",
        "EFL CUP": "EFL",
    }
    if name in known:
        return known[name]
    words = [w for w in name.replace("-", " ").split() if w not in ("THE", "OF", "CUP")]
    if len(words) >= 3:
        return "".join(w[0] for w in words[:3])
    if len(words) == 2:
        return (words[0][:2] + words[1][0])[:3]
    return name[:3]


def _diff(a, b, path, out):
    if isinstance(a, dict) and isinstance(b, dict):
        for k in a.keys() | b.keys():
            if k not in a:
                out.append((f"{path}/{k}", None, b[k]))
            elif k not in b:
                out.append((f"{path}/{k}", a[k], None))
            else:
                _diff(a[k], b[k], f"{path}/{k}", out)
    elif isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        for i, (x, y) in enumerate(zip(a, b)):
            _diff(x, y, f"{path}[{i}]", out)
    elif a != b:
        out.append((path, a, b))


class CarSave:
    is_binary = False
    supports_variants = True
    format_name = "JSON"
    origin = "SWOS United"

    def __init__(self, data, line_ending="\n", path=None, size=0):
        self.data = data
        self.line_ending = line_ending
        self.path = path
        self.size = size
        self._original = copy.deepcopy(data)
        self._undo = []
        self._redo = []
        self._clean = self._digest()

    @classmethod
    def parse(cls, raw, path=None):
        if not raw.lstrip().startswith(b"{"):
            return BinarySave.from_bytes(raw, path)
        try:
            parsed = json.loads(raw.decode("latin-1"), strict=False)
        except ValueError as e:
            raise SaveError(f"Unable to parse the JSON .CAR file: {e}") from e
        ct = parsed.get("career_team") if isinstance(parsed, dict) else None
        if not isinstance(ct, dict) or not isinstance(ct.get("team"), dict):
            raise SaveError("The file does not contain a valid 'career_team' object.")
        save = cls(parsed, "\r\n" if b"\r\n" in raw else "\n", path, len(raw))
        k1, k2 = save.kits()
        block = k1 + k2
        bad = [
            i for i, (lo, _hi) in enumerate(block)
            if (lo not in STYLES if i % 5 == 0 else (lo not in COLORS and lo != 10))
        ]
        if bad:
            raise SaveError(f"Unexpected kit values in the file: {block}")
        return save

    @classmethod
    def load(cls, path):
        try:
            with open(path, "rb") as f:
                raw = f.read()
        except OSError as e:
            raise SaveError(f"Unable to read the file: {e}") from e
        return cls.parse(raw, path)

    @property
    def schema_version(self):
        return self.data.get("schema_version")

    @property
    def schema_ok(self):
        return self.schema_version == SUPPORTED_SCHEMA

    def to_bytes(self):
        items = list(self.data.items())
        nl = self.line_ending
        lines = []
        i = 0
        while i < len(items):
            k, v = items[i]
            sep = ": " if k in SPACED_KEYS else ":"
            entry = (
                f"  {json.dumps(k, ensure_ascii=False)}{sep}"
                f"{json.dumps(v, separators=(',', ':'), ensure_ascii=False)}"
            )
            if i + 1 < len(items) and (
                (k == "cache_strides" and items[i + 1][0] == "cache_scores")
                or items[i + 1][0] == k + "_cupfull"
            ):
                k2, v2 = items[i + 1]
                entry += (
                    f",{json.dumps(k2, ensure_ascii=False)}:"
                    f"{json.dumps(v2, separators=(',', ':'), ensure_ascii=False)}"
                )
                i += 1
            lines.append(entry)
            i += 1
        text = f"{{{nl}" + f",{nl}".join(lines) + f"{nl}}}{nl}"
        text = re.sub(r"(?<!\\)\\u00([01][0-9a-f])", lambda m: chr(int(m.group(1), 16)), text)
        return text.encode("latin-1", errors="replace")

    def write(self, path=None, keep=3):
        path = path or self.path
        if not path:
            raise SaveError("No file name.")
        payload = self.to_bytes()
        stem = os.path.splitext(path)[0]
        tmp = path + ".tmp"
        try:
            if os.path.exists(path):
                if not os.path.exists(stem + ".bak"):
                    shutil.copy2(path, stem + ".bak")
                for n in range(keep, 1, -1):
                    older = f"{stem}.prev{n - 1}.bak"
                    if os.path.exists(older):
                        os.replace(older, f"{stem}.prev{n}.bak")
                shutil.copy2(path, f"{stem}.prev1.bak")
            with open(tmp, "wb") as f:
                f.write(payload)
            os.replace(tmp, path)
        except OSError as e:
            try:
                os.remove(tmp)
            except OSError:
                pass
            raise SaveError(f"Unable to save the file: {e}") from e
        self.path = path
        self.size = len(payload)
        self._clean = hashlib.sha1(payload).digest()

    UNDO_LIMIT = 80

    def _digest(self):
        return hashlib.sha1(self.to_bytes()).digest()

    def is_modified(self):
        return self._digest() != self._clean

    def _snapshot(self):
        return zlib.compress(self.to_bytes(), 1)

    def _restore(self, blob):
        self.data = self.parse(zlib.decompress(blob)).data

    @contextlib.contextmanager
    def edit(self):
        before = self._snapshot()
        try:
            yield self
        except BaseException:
            self._restore(before)
            raise
        if self._snapshot() != before:
            self._undo.append(before)
            del self._undo[:-self.UNDO_LIMIT]
            self._redo.clear()

    def can_undo(self):
        return bool(self._undo)

    def can_redo(self):
        return bool(self._redo)

    def undo(self):
        if not self._undo:
            return False
        self._redo.append(self._snapshot())
        self._restore(self._undo.pop())
        return True

    def redo(self):
        if not self._redo:
            return False
        self._undo.append(self._snapshot())
        self._restore(self._redo.pop())
        return True

    def _original_view(self):
        view = CarSave(copy.deepcopy(self._original), self.line_ending, self.path, self.size)
        return view

    def describe_changes(self):
        old = self._original_view()
        out = []
        for key, label in (("new_balance", "Balance"),):
            a, b = int(old.scalars.get(key, 0)), int(self.scalars.get(key, 0))
            if a != b:
                out.append(("Bank", f"{label}: {a:,} -> {b:,}"))
        for key, _ in JSON_TRANSFER_KEYS:
            label = self.TRANSFER_LABELS[key]
            a, b = int(old.scalars.get(key, 0)), int(self.scalars.get(key, 0))
            if a != b:
                money = key != "transfer_pool_slots_used" and not self.is_binary
                out.append(("Transfers", f"{label.rstrip(':')}: "
                            + (f"{a:,} -> {b:,}" if money else f"{a} -> {b}")))
        fields = ("Shirt", "Shirt colour", "Stripes / sleeves colour", "Shorts", "Socks")
        for n, (ka, kb) in enumerate(zip(old.kits(), self.kits())):
            for i, (a, b) in enumerate(zip(ka, kb)):
                if a != b:
                    name = kit_field_label(i, a) + " -> " + kit_field_label(i, b)
                    out.append(("Kits", f"{'First' if n == 0 else 'Second'} kit, {fields[i]}: {name}"))
        n_slots = len(list(self._all_slots()))
        for slot in range(n_slots):
            if self.player_ref(slot) is None or old.player_ref(slot) is None:
                continue
            fa, fb = old.player_fields(slot), self.player_fields(slot)
            diffs = []
            for k in ("position", "skin", "health", "nation", "cards", "injury", "price", "form",
                      "inform", "number"):
                if fa[k] != fb[k]:
                    diffs.append(f"{k} {_fmt_field(k, fa[k])} -> {_fmt_field(k, fb[k])}")
            for k, (x, y) in zip(JSON_SKILL_KEYS, zip(fa["skills"], fb["skills"])):
                if x != y:
                    diffs.append(f"{k} {x & 7}{'*' if x & 8 else ''} -> {y & 7}{'*' if y & 8 else ''}")
            if diffs:
                out.append(("Players", f"{fb['name'] or '(slot %d)' % slot}: " + "; ".join(diffs)))
        return out, len(self.changes())

    def warnings(self):
        out = []
        bal = self.balance
        if bal > BALANCE_MAX:
            out.append(f"Balance {bal:,} is above {BALANCE_MAX:,}; the game clamps it.")
        elif bal < 0:
            out.append(f"Balance {bal:,} is an overdraft: the game counts overdraft weeks and the "
                       "chairman warns (and can sack you) until it is back above 0.")
        seen = {}
        for slot in self._all_slots():
            p = self.player_ref(slot)
            if p is None or not str(p.get("player_name", "")).strip():
                continue
            f = self.player_fields(slot)
            nm = f["name"] or f"slot {slot}"
            if not 0 <= f["price"] <= 49:
                out.append(f"{nm}: price code {f['price']} is outside 0..49 (value tables end at 49).")
            if not -102 <= f["form"] <= 100:
                out.append(f"{nm}: form {f['form']} is outside -102..100.")
        rows, _ = self.roster()
        for slot, name, num, _pos in rows:
            if num == self.NO_SHIRT_NUMBER:
                continue
            seen.setdefault(num, []).append(name)
        for num, names in sorted(seen.items()):
            if num and len(names) > 1:
                out.append(f"Shirt number {num} is used by {len(names)} players: " + ", ".join(names[:4]))
        k1, k2 = self.kits()
        if k1[:4] == k2[:4]:
            out.append("Both kits have the same shirt, colours and shorts; the game will not tell them apart.")
        return out

    def changes(self):
        out = []
        _diff(self._original, self.data, "", out)
        return out

    def missing_fields(self):
        need_scalars = ["new_balance", "old_balance", "starting_balance", "career_num_players",
                        "current_match_players"] + [k for k, _ in JSON_TRANSFER_KEYS]
        need_team = list(KIT_KEYS_1 + KIT_KEYS_2) + ["team_name", "global_team_number",
                                                     "tactics", "player_values_dirty"]
        need_player = ["player_name", "shirt_number", "nationality", "position", "face", "flags",
                       "cards", "injury", "status_bucket", "price", "form"] + list(JSON_SKILL_KEYS)
        out = []
        out += [f"career_scalars.{k}" for k in need_scalars if k not in self.scalars]
        out += [f"career_team.team.{k}" for k in need_team if k not in self.team]
        players = self.data["career_team"].get("players", [])
        if not players:
            out.append("career_team.players")
        for k in need_player:
            if players and any(k not in p for p in players):
                out.append(f"career_team.players[].{k}")
        for k in ("selected_teams", "career_team_reserves", "season_informations"):
            if k not in self.data:
                out.append(k)
        return [f"missing field: {m}" for m in out]

    @property
    def team(self):
        return self.data["career_team"]["team"]

    @property
    def team_name(self):
        return str(self.team.get("team_name", "")).strip()

    @property
    def scalars(self):
        return self.data.setdefault("career_scalars", {})

    @staticmethod
    def _decode_kit(team, base_keys, var_keys):
        out = []
        for i, (bk, vk) in enumerate(zip(base_keys, var_keys)):
            lo = int(team.get(bk, 0)) & 0x0F
            hi = int(team.get(vk, 0)) & 0x0F
            if i > 0 and lo == 10 and hi == 0:
                lo, hi = 6, 5
            out.append((lo, hi))
        return out

    def kits(self):
        t = self.team
        return (
            self._decode_kit(t, KIT_KEYS_1, KIT_VAR_KEYS_1),
            self._decode_kit(t, KIT_KEYS_2, KIT_VAR_KEYS_2),
        )

    def set_kits(self, k1, k2):
        t = self.team
        changed = False
        cur1, cur2 = self.kits()
        for bkeys, vkeys, vals, cur in ((KIT_KEYS_1, KIT_VAR_KEYS_1, k1, cur1),
                                        (KIT_KEYS_2, KIT_VAR_KEYS_2, k2, cur2)):
            for bk, vk, v, c in zip(bkeys, vkeys, vals, cur):
                v = (int(v[0]), int(v[1]))
                if v == tuple(c):
                    continue
                t[bk] = v[0]
                self._put_after(t, bk, vk, v[1])
                changed = True
        if changed:
            self._copy_kits_to_other_copies()

    @staticmethod
    def _put_after(d, after_key, key, value):
        if value == 0:
            d.pop(key, None)
            return
        if key in d:
            d[key] = value
            return
        items = list(d.items())
        d.clear()
        for k, v in items:
            d[k] = v
            if k == after_key:
                d[key] = value

    def _copy_kits_to_other_copies(self):
        t = self.team
        gtn = t.get("global_team_number")
        targets = [e.get("team", {}) for e in self.data.get("selected_teams", [])
                   if e.get("team", {}).get("global_team_number") == gtn][:1]
        cur = self.data.get("current_team")
        if isinstance(cur, dict) and cur.get("team", {}).get("global_team_number") == gtn:
            targets.append(cur["team"])
        for dest in targets:
            for bk, vk in zip(KIT_KEYS_1 + KIT_KEYS_2, KIT_VAR_KEYS_1 + KIT_VAR_KEYS_2):
                if bk in t:
                    dest[bk] = t[bk]
                    self._put_after(dest, bk, vk, int(t.get(vk, 0)))

    @property
    def balance(self):
        return int(self.scalars.get("new_balance", 0))

    def set_balance(self, value):
        value = int(value)
        if not 0 <= value <= BALANCE_MAX:
            raise ValueError(f"balance must be between 0 and {BALANCE_MAX:,}")
        sc = self.scalars
        sc["new_balance"] = value
        sc["old_balance"] = value
        sc["starting_balance"] = value

    TRANSFER_LABELS = {k: lab for k, lab in JSON_TRANSFER_KEYS}
    NO_SHIRT_NUMBER = None
    MAX_SHIRT_NUMBER = 99

    def transfer_counters(self):
        return [(self.TRANSFER_LABELS[k], int(self.scalars.get(k, 0))) for k, _ in JSON_TRANSFER_KEYS]

    def reset_transfer_counters(self):
        for k, _ in JSON_TRANSFER_KEYS:
            self.scalars[k] = 0

    def _season_info(self):
        si = self.data.get("season_informations")
        return si[0] if isinstance(si, list) and si and isinstance(si[0], dict) else {}

    def competitions(self):
        s = self._season_info()
        names = [s.get("league_str", ""), s.get("str_1", ""), s.get("str_2", ""), s.get("str_3", "")]
        comps = [(i, a) for i, n in enumerate(names) if (a := abbreviate_comp(str(n)))]
        return comps or [(0, "LGE")]

    def is_continental(self, comp_idx):
        if comp_idx == 3:
            return True
        keys = ("league_str", "str_1", "str_2", "str_3")
        if 0 <= comp_idx < len(keys):
            name = str(self._season_info().get(keys[comp_idx], "")).upper()
            return any(tag in name for tag in CONTINENTAL_TAGS)
        return False

    def player_ref(self, slot):
        main = self.data["career_team"].get("players", [])
        if 0 <= slot < len(main):
            return main[slot]
        reserves = self.data.get("career_team_reserves", [])
        i = slot - len(main)
        return reserves[i] if 0 <= i < len(reserves) else None

    def player_fields(self, slot):
        p = self.player_ref(slot)
        face = int(p.get("face", 0)) & 0x03
        return {
            "name": str(p.get("player_name", "")).strip(),
            "number": int(p.get("shirt_number", 0)),
            "nation": int(p.get("nationality", 0)) & 0xFF,
            "position": int(p.get("position", 0)) & 0x07,
            "skin": face << 3,
            "health": (int(p.get("status_bucket", 0)) & 0x07) << 5,
            "cards": int(p.get("cards", 0)) & 0x03,
            "injury": int(p.get("injury", 0)) & 0x07,
            "price": int(p.get("price", 0)),
            "form": int(p.get("form", 0)),
            "inform": bool(int(p.get("flags", 0)) & 0x01),
            "skills": [int(p.get(k, 0)) & 0x0F for k in JSON_SKILL_KEYS],
        }

    def apply_player(self, slot, *, position, skin, health, price, skills, form, inform,
                     nation=None, cards=None, injury=None, shirt_number=None):
        p = self.player_ref(slot)
        p["position"] = position
        p["face"] = (skin >> 3) & 0x03
        p["status_bucket"] = (health >> 5) & 0x07
        if shirt_number is not None:
            p["shirt_number"] = int(shirt_number)
        if cards is not None:
            p["cards"] = cards
        if injury is not None:
            p["injury"] = injury
        for k, v in zip(JSON_SKILL_KEYS, skills):
            p[k] = (int(p.get(k, 0)) & ~0x07) | (v & 0x07)
        p["price"] = price
        p["form"] = form
        p["flags"] = (int(p.get("flags", 0)) & ~0x01) | (0x01 if inform else 0x00)
        if nation is not None:
            p["nationality"] = nation - 256 if nation >= 128 else nation
        self.mark_players_dirty()

    def fix_duplicate_numbers(self, slots=None):
        target_slots = list(self._all_slots() if slots is None else slots)
        used = set()
        to_fix = []
        for s in target_slots:
            p = self.player_ref(s)
            if p is None or not str(p.get("player_name", "")).strip():
                continue
            num = int(p.get("shirt_number", 0))
            if num == self.NO_SHIRT_NUMBER:
                continue
            if 1 <= num <= self.MAX_SHIRT_NUMBER and num not in used:
                used.add(num)
            else:
                to_fix.append(p)
        fixed = 0
        next_num = 1
        for p in to_fix:
            while next_num in used:
                next_num += 1
            if next_num > self.MAX_SHIRT_NUMBER:
                break
            p["shirt_number"] = next_num
            used.add(next_num)
            fixed += 1
        if fixed:
            self.mark_players_dirty()
        return fixed

    def mark_players_dirty(self):
        t = self.team
        t["player_values_dirty"] = 1
        gtn = t.get("global_team_number")
        for e in self.data.get("selected_teams", []):
            if e.get("team", {}).get("global_team_number") == gtn:
                e["team"]["player_values_dirty"] = 1
                break
        cur = self.data.get("current_team")
        if isinstance(cur, dict) and cur.get("team", {}).get("global_team_number") == gtn:
            cur["team"]["player_values_dirty"] = 1

    def _all_slots(self):
        n = len(self.data["career_team"].get("players", [])) + len(
            self.data.get("career_team_reserves", []))
        return range(n)

    def set_all_fit(self, slots=None):
        n = 0
        for s in (self._all_slots() if slots is None else slots):
            p = self.player_ref(s)
            if p is not None and (int(p.get("status_bucket", 0)) & 0x07) != 0:
                p["status_bucket"] = 0
                n += 1
        if n:
            self.mark_players_dirty()
        return n

    def clear_cards(self, slots=None):
        n = 0
        for s in (self._all_slots() if slots is None else slots):
            p = self.player_ref(s)
            if p is not None and (
                (int(p.get("cards", 0)) & 0x1F) != 0 or (int(p.get("injury", 0)) & 0x1F) != 0
            ):
                p["cards"] = 0
                p["injury"] = 0
                n += 1
        if n:
            self.mark_players_dirty()
        return n

    def comp_discipline(self, slot, comp_idx, overrides=None):
        p = self.player_ref(slot)
        cards = int(p.get("cards", 0)) & 0x03
        injury = int(p.get("injury", 0)) & 0x07
        if self.is_continental(comp_idx):
            return (3 + injury) if 1 <= injury <= 3 else 0
        if overrides and (slot, comp_idx) in overrides:
            return overrides[(slot, comp_idx)]
        return cards if comp_idx == 0 else 0

    @staticmethod
    def _tactics_order(raw_slots, form_idx, user_redirect):
        if len(raw_slots) < 11:
            return raw_slots
        if 12 <= form_idx <= 17 and user_redirect is not None:
            form_idx = user_redirect
        perm = TACTICS_POSITIONS_TABLE.get(form_idx, TACTICS_POSITIONS_TABLE[0])
        return [raw_slots[p - 1] for p in perm] + raw_slots[11:]

    def lineup_positions(self):
        sc = self.scalars
        team = self.team
        tactics_idx = int(team.get("tactics", sc.get("current_tactics", 0)))
        redirect = None
        if 12 <= tactics_idx <= 17:
            arr = sc.get("team_tactics_user_" + "abcdef"[tactics_idx - 12])
            if isinstance(arr, list) and len(arr) > 369:
                redirect = int(arr[369])
        raw_slots = None
        for key in ("current_match_players", "last_match_players", "training_match_saved_players"):
            arr = sc.get(key)
            if not isinstance(arr, list):
                continue
            sub = [int(v) for v in arr if int(v) != 255]
            if len(sub) >= 11 and len(set(sub[:11])) == 11:
                raw_slots = sub
                break
        if raw_slots is None:
            nums = team.get("player_numbers", [])
            if isinstance(nums, list):
                raw_slots = [int(v) for v in nums if int(v) != 255]
        if not raw_slots:
            return {}
        positions = {}
        for rank, slot in enumerate(self._tactics_order(raw_slots, tactics_idx, redirect)):
            positions.setdefault(slot, rank + 1)
        return positions

    def roster(self):
        ct = self.data["career_team"]
        main = ct.get("players", [])
        reserves = self.data.get("career_team_reserves", [])
        num_players = int(self.scalars.get("career_num_players", 0))
        lineup = self.lineup_positions()
        active = set(lineup)
        combined = list(enumerate(main)) + [(len(main) + i, p) for i, p in enumerate(reserves)]
        rows, hidden = [], 0
        fallback = max(lineup.values(), default=16) + 1
        for slot, p in combined:
            name = str(p.get("player_name", "")).strip()
            if not name:
                continue
            if name.startswith("*ERR*"):
                hidden += 1
                continue
            if active:
                if slot not in active:
                    hidden += 1
                    continue
            elif 0 < num_players <= 32 and len(rows) >= num_players:
                hidden += 1
                continue
            pos = lineup.get(slot)
            if pos is None:
                pos = fallback
                fallback += 1
            rows.append((slot, name, int(p.get("shirt_number", 0)), pos))
        return rows, hidden


def detect_binary_origin(path):
    if path:
        stem = os.path.splitext(path)[0]
        for ext in (".DB", ".db", ".Db"):
            try:
                with open(stem + ext, "rb") as f:
                    if f.read(6) == b"7z\xbc\xaf\x27\x1c":
                        return "SWOS 2020", "binary career file, with its " + os.path.basename(stem + ext)
            except OSError:
                pass
    return "SWOS '96/97", ("original binary career file (no .DB beside it; "
                           "a SWOS 2020 save copied without its .DB looks the same)")


class BinarySave(CarSave):
    is_binary = True
    supports_variants = False
    format_name = "binary"
    origin = "SWOS '96/97"
    NO_SHIRT_NUMBER = 16
    MAX_SHIRT_NUMBER = 16
    TRANSFER_LABELS = {"player_purchases": "Players bought:", "player_sales": "Players sold:",
                       "transfer_pool_slots_used": "Transfer slots used:"}

    @property
    def schema_version(self):
        return "binary"

    @property
    def schema_ok(self):
        return True

    def missing_fields(self):
        return []

    def roster(self):
        if any(v != 0xFF for v in self.scalars.get("current_match_players", [])):
            return super().roster()
        rows, hidden = [], 0
        for slot, p in enumerate(self.data["career_team"]["players"]):
            if str(p.get("player_name", "")).strip().startswith("*ERR*"):
                hidden += 1
            else:
                rows.append((slot, str(p["player_name"]).strip(), int(p.get("shirt_number", 0)), slot + 1))
        return rows, hidden

    @classmethod
    def from_bytes(cls, raw, path=None):
        raw = bytes(raw)
        if len(raw) < BIN_KIT_OFFSET + BIN_KIT_SIZE:
            raise SaveError(
                f"This is not a SWOS career save: it is {len(raw)} bytes, too short to hold the "
                f"kits at offset 0x{BIN_KIT_OFFSET:X}.  (Current SWOS United saves are JSON "
                "and start with '{'.)")
        block = raw[BIN_KIT_OFFSET:BIN_KIT_OFFSET + BIN_KIT_SIZE]
        bad = [i for i, b in enumerate(block)
               if (b not in STYLES if i % 5 == 0 else b not in COLORS)]
        if bad:
            raise SaveError("Unexpected kit bytes in the file (" + block.hex(" ").upper() +
                            "): it does not look like a SWOS career save.")
        obj = cls.__new__(cls)
        obj._raw = raw
        CarSave.__init__(obj, cls._decode(raw), "\n", path, len(raw))
        named = [p for p in obj.data["career_team"]["players"] if str(p.get("player_name", "")).strip()]
        if len(named) < 11:
            raise SaveError(f"This does not look like a SWOS career save: only {len(named)} player "
                            "name(s) found where a squad of 11 or more should be.")
        obj.origin = detect_binary_origin(path)[0]
        return obj

    @staticmethod
    def _decode(raw):
        players = []
        for i in range(BIN_MAX_PLAYERS):
            b = BIN_PLAYERS_START + i * BIN_PLAYER_SIZE
            if b + BIN_PLAYER_SIZE > len(raw):
                break
            nm = raw[b + BIN_NAME_OFF:b + BIN_NAME_OFF + BIN_NAME_LEN].split(b"\x00")[0]
            if not nm or not all(32 <= c < 127 for c in nm):
                break
            role, hp, sk = raw[b + BIN_ROLE_OFF], raw[b + BIN_HEALTH_OFF], raw[b + BIN_SKILLS_OFF:b + BIN_SKILLS_OFF + 4]
            form = raw[b + BIN_FORM_OFF]
            players.append(dict(
                player_name=nm.decode("ascii"), nationality=raw[b + BIN_NATION_OFF],
                shirt_number=raw[b + BIN_NUMBER_OFF], position=role >> 5, face=(role >> 3) & 3,
                flags=role & 7, status_bucket=hp >> 5, injury=(hp >> 2) & 7, cards=hp & 3,
                passing=sk[0], velocity=sk[1] >> 4, heading=sk[1] & 15, tackling=sk[2] >> 4,
                control=sk[2] & 15, speed=sk[3] >> 4, finishing=sk[3] & 15,
                price=raw[b + BIN_VALUE_OFF], form=form - 256 if form >= 128 else form))
        squad = []
        for v in raw[BIN_SQUAD_LIST_OFFSET:BIN_SQUAD_LIST_OFFSET + BIN_SQUAD_LIST_SIZE]:
            if v == 0xFF or v in squad or v >= len(players):
                break
            squad.append(v)
        if len(squad) < 11:
            squad = []
        squad += [0xFF] * (BIN_SQUAD_LIST_SIZE - len(squad))
        team = {k: raw[BIN_KIT_OFFSET + i] for i, k in enumerate(KIT_KEYS_1 + KIT_KEYS_2)}
        team["team_name"] = "".join(
            chr(c) if 32 <= c < 127 else "?"
            for c in raw[BIN_TEAM_NAME_OFFSET:BIN_TEAM_NAME_OFFSET + BIN_TEAM_NAME_LEN].split(b"\x00")[0]
        ).strip()
        team["tactics"] = raw[BIN_TACTICS_OFFSET]
        team["player_values_dirty"] = raw[BIN_VALUES_DIRTY_OFFSET]
        i32 = lambda off: int.from_bytes(raw[off:off + 4], "little", signed=True)
        scalars = dict(new_balance=i32(BIN_BALANCE_OFFSET), old_balance=i32(BIN_OLD_BALANCE_OFFSET),
                       starting_balance=i32(BIN_STARTING_BALANCE_OFFSET),
                       career_num_players=BIN_MAX_PLAYERS, current_match_players=squad)
        for key, off in BIN_COUNTERS:
            scalars[key] = int.from_bytes(raw[off:off + 2], "little")
        return dict(schema_version="binary", file_kind="career", career_scalars=scalars,
                    career_team=dict(team=team, players=players), career_team_reserves=[],
                    selected_teams=[],
                    season_informations=[dict(league_str="LGE", str_1="CP1", str_2="CP2",
                                              str_3="EUROPEAN CUP")])

    def to_bytes(self):
        buf = bytearray(self._raw)
        t = self.team
        if any(t.get(k) for k in KIT_VAR_KEYS_1 + KIT_VAR_KEYS_2):
            raise SaveError("This file format has no kit colour variants or new patterns.")
        for i, k in enumerate(KIT_KEYS_1 + KIT_KEYS_2):
            buf[BIN_KIT_OFFSET + i] = int(t.get(k, 0)) & 0xFF
        buf[BIN_TACTICS_OFFSET] = int(t.get("tactics", 0)) & 0xFF
        buf[BIN_VALUES_DIRTY_OFFSET] = int(t.get("player_values_dirty", 0)) & 0xFF
        sc = self.scalars
        for off, key in ((BIN_BALANCE_OFFSET, "new_balance"), (BIN_OLD_BALANCE_OFFSET, "old_balance"),
                         (BIN_STARTING_BALANCE_OFFSET, "starting_balance")):
            buf[off:off + 4] = (int(sc.get(key, 0)) & 0xFFFFFFFF).to_bytes(4, "little")
        for key, off in BIN_COUNTERS:
            buf[off:off + 2] = (int(sc.get(key, 0)) & 0xFFFF).to_bytes(2, "little")
        for i, p in enumerate(self.data["career_team"]["players"]):
            b = BIN_PLAYERS_START + i * BIN_PLAYER_SIZE
            buf[b + BIN_NATION_OFF] = int(p.get("nationality", 0)) & 0xFF
            buf[b + BIN_NUMBER_OFF] = int(p.get("shirt_number", 0)) & 0xFF
            buf[b + BIN_ROLE_OFF] = (((int(p.get("position", 0)) & 7) << 5)
                                     | ((int(p.get("face", 0)) & 3) << 3) | (int(p.get("flags", 0)) & 7))
            buf[b + BIN_HEALTH_OFF] = (((int(p.get("status_bucket", 0)) & 7) << 5)
                                       | ((int(p.get("injury", 0)) & 7) << 2) | (int(p.get("cards", 0)) & 3))
            g = lambda k: int(p.get(k, 0)) & 0x0F
            so = b + BIN_SKILLS_OFF
            buf[so] = int(p.get("passing", 0)) & 0xFF
            buf[so + 1] = (g("velocity") << 4) | g("heading")
            buf[so + 2] = (g("tackling") << 4) | g("control")
            buf[so + 3] = (g("speed") << 4) | g("finishing")
            buf[b + BIN_VALUE_OFF] = int(p.get("price", 0)) & 0xFF
            buf[b + BIN_FORM_OFF] = int(p.get("form", 0)) & 0xFF
        return bytes(buf)


def player_matches(fields, number, crit):
    text = (crit.get("text") or "").strip().lower()
    if text and text not in fields["name"].lower() and text != str(number) \
            and not (text.isdigit() and str(number).startswith(text)):
        return False
    pos = crit.get("position")
    if pos is not None and fields["position"] != pos:
        return False
    status = crit.get("status")
    if status == "fit" and fields["health"] != 0:
        return False
    if status == "hurt" and fields["health"] == 0:
        return False
    if status == "banned" and not (fields["cards"] or fields["injury"]):
        return False
    nation = crit.get("nation")
    if nation is not None and fields["nation"] != nation:
        return False
    if crit.get("inform") and not fields["inform"]:
        return False
    if sum(v & 7 for v in fields["skills"]) < int(crit.get("min_skill") or 0):
        return False
    return True


def _fmt_field(key, value):
    if key == "position":
        return POSITIONS.get(value, str(value))
    if key == "skin":
        return SKINS.get(value, str(value))
    if key == "health":
        return HEALTH.get(value, str(value))
    if key == "nation":
        return nation_label(value)
    if key == "price":
        return value_label(value)
    if key == "inform":
        return "in form" if value else "normal"
    return str(value)


def candidate_save_dirs(environ=None, home=None, platform=None):
    environ = os.environ if environ is None else environ
    home = os.path.expanduser("~") if home is None else home
    platform = sys.platform if platform is None else platform
    out = []
    if environ.get("SWOS_SAVE_DIR"):
        out.append(environ["SWOS_SAVE_DIR"])
    names = ("SWOSU", "SWOSUnited")
    if platform.startswith("win"):
        docs = [os.path.join(environ.get("USERPROFILE", home), "Documents"),
                os.path.join(environ.get("OneDrive", os.path.join(home, "OneDrive")), "Documents"),
                os.path.join(home, "Documents")]
        out += [os.path.join(d, n, "save") for n in names for d in docs]
    elif platform == "darwin":
        base = os.path.join(home, "Library", "Application Support")
        out += [os.path.join(base, n, "save") for n in names]
    else:
        xdg = environ.get("XDG_DATA_HOME", os.path.join(home, ".local", "share"))
        out += [os.path.join(home, ".swosunited", "save"),
                os.path.join(xdg, "SWOSU", "save"),
                os.path.join(home, "SWOSU", "save")]
    seen, uniq = set(), []
    for d in out:
        if d not in seen:
            seen.add(d)
            uniq.append(d)
    return uniq


def find_save_dir(**kw):
    for d in candidate_save_dirs(**kw):
        if os.path.isdir(d):
            return d
    return None


def config_path():
    if sys.platform.startswith("win"):
        base = os.environ.get("APPDATA") or os.path.expanduser("~")
    else:
        base = os.environ.get("XDG_CONFIG_HOME") or os.path.join(os.path.expanduser("~"), ".config")
    return os.path.join(base, "SWOSForge", "settings.json")


def load_settings(path=None):
    if path is None:
        path = config_path()
        old = os.path.join(os.path.dirname(os.path.dirname(path)), "gce4swos", "settings.json")
        if not os.path.exists(path) and os.path.exists(old):
            path = old
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def save_settings(settings, path=None):
    path = path or config_path()
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(settings, f, indent=1)
        return True
    except OSError:
        return False


def remember_file(settings, path, limit=8):
    path = os.path.abspath(path)
    settings["last_dir"] = os.path.dirname(path)
    recent = [p for p in settings.get("recent", []) if p != path]
    settings["recent"] = ([path] + recent)[:limit]
    return settings


def start_dir(settings):
    last = settings.get("last_dir")
    if last and os.path.isdir(last):
        return last
    return find_save_dir() or os.path.expanduser("~")


def parse_dropped_files(data):
    out, cur, brace = [], "", False
    for ch in data:
        if ch == "{":
            brace = True
        elif ch == "}":
            brace = False
            out.append(cur)
            cur = ""
        elif ch == " " and not brace:
            if cur:
                out.append(cur)
            cur = ""
        else:
            cur += ch
    if cur:
        out.append(cur)
    return out


MONOSPACE_FONTS = (
    "Consolas", "Cascadia Mono", "DejaVu Sans Mono",
    "Liberation Mono", "Menlo", "Monaco", "Noto Sans Mono", "Ubuntu Mono", "Lucida Console",
)
SANS_FONTS = (
    "Segoe UI", "SF Pro Text", "Helvetica Neue", "Noto Sans", "DejaVu Sans",
    "Liberation Sans", "Arial",
)
FONT_SIZE = 9

APP_BG = "#FFFCF0"
APP_FG = "#100F0F"
APP_FG_MUTED = "#6F6E69"
APP_FG_DISABLED = "#B7B5AC"
BORDER = "#DAD8CE"
EDGE_LIGHT = "#FFFCF0"
EDGE_DARK = "#DAD8CE"
FIELD_BG = "#FFFCF0"
FIELD_FG = "#100F0F"
FIELD_BG_DISABLED = "#F2F0E5"
SELECT_BG = "#CECDC3"
SELECT_FG = "#100F0F"
BUTTON_BG = "#205EA6"
BUTTON_BORDER = "#205EA6"
BUTTON_FG = "#FFFCF0"
BUTTON_HOVER_BG = "#3171B2"
BUTTON_PRESS_BG = "#1A4F8C"
BUTTON_DISABLED_BG = "#E6E4D9"
BUTTON_DISABLED_FG = "#9F9D96"
BUTTON_DISABLED_BORDER = "#DAD8CE"
HEADING_BG = "#E6E4D9"
HEADING_FG = "#403E3C"
HEADING_HOVER_BG = "#DAD8CE"
ARROW_BG = "#F2F0E5"
ARROW_BG_HOVER = "#E6E4D9"
ARROW_FG = "#575653"
SCROLL_TROUGH = "#F2F0E5"
SCROLL_THUMB = "#CECDC3"
SCROLL_THUMB_HOVER = "#B7B5AC"
SCROLL_ARROW = "#6F6E69"
PREVIEW_BG = "#F2F0E5"
PREVIEW_BORDER = "#DAD8CE"
PREVIEW_OUTLINE = "#100F0F"
ROW_ALT_BG = "#F2F0E5"
DANGER_FG = "#AF3029"
SAVE_BTN_BG = "#A02F6F"
SAVE_BTN_HOVER_BG = "#B74583"
SAVE_BTN_PRESS_BG = "#87285E"
SIDEBAR_BG = "#F2F0E5"
SIDEBAR_FG = "#575653"
SIDEBAR_HOVER_BG = "#E6E4D9"
NAV_ON_BG = "#DAD8CE"
LINK_FG = "#24837B"

HEAT = ["#F89A8A", "#FDB2A2", "#FFCABB", "#F6E2A0", "#F1D67E", "#DDE2B2", "#CDD597", "#BEC97E"]
STAR_COLOURS = ["#575653", "#942822", "#AF3029", "#C03E35", "#D14D41"]
LINE_GK, LINE_START = ("#66800B", "#FFFCF0"), ("#CDD597", "#100F0F")
LINE_BENCH, LINE_RESERVE = ("#F1D67E", "#100F0F"), ("#FDB2A2", "#100F0F")
ACT_UP = "#66800B"

KIT_SCALE = 1.15

APP_TITLE = "SWOS Forge - Career Editor"
REPO_URL = "https://github.com/Ghizza/swos-forge"


class PairTree(ttk.Treeview):
    FROZEN = 3

    def __init__(self, master, **kw):
        super().__init__(master, **kw)
        self.holder = ttk.Frame(master, width=10)
        self.holder.pack_propagate(False)
        self.frozen = ttk.Treeview(self.holder, **kw)
        self.frozen.pack(fill="both", expand=True)
        self.frozen.bind("<<TreeviewSelect>>", self._frozen_selected)
        for seq in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
            self.frozen.bind(seq, self._frozen_wheel)
        for table in (self, self.frozen):
            for seq in ("<Button-1>", "<B1-Motion>", "<Motion>", "<Double-Button-1>"):
                table.bind(seq, lambda e, t=table: self._block_resize(t, e), add="+")

    @staticmethod
    def _block_resize(table, event):
        if table.identify_region(event.x, event.y) == "separator":
            return "break"
        return None

    def __setitem__(self, key, value):
        if key == "columns":
            self.configure(displaycolumns="#all")
            self.frozen.configure(displaycolumns="#all")
        super().__setitem__(key, value)
        if key == "columns":
            self.frozen["columns"] = value
            cols = list(self["columns"])
            self.configure(displaycolumns=cols[self.FROZEN:])
            self.frozen.configure(displaycolumns=cols[:self.FROZEN])
            self.fit_frozen()

    def fit_frozen(self):
        cols = list(self["columns"])[:self.FROZEN]
        self.holder.configure(width=sum(int(ttk.Treeview.column(self, c, "width")) for c in cols) + 1)

    def insert(self, parent, index, iid=None, **kw):
        new = super().insert(parent, index, iid=iid, **kw)
        self.frozen.insert(parent, index, iid=new, **kw)
        return new

    def delete(self, *items):
        super().delete(*items)
        self.frozen.delete(*items)

    def item(self, item, option=None, **kw):
        if kw:
            self.frozen.item(item, **kw)
        return super().item(item, option, **kw)

    def heading(self, column, option=None, **kw):
        if kw:
            self.frozen.heading(column, **kw)
        return super().heading(column, option, **kw)

    def column(self, column, option=None, **kw):
        if kw:
            self.frozen.column(column, **kw)
        result = super().column(column, option, **kw)
        if "width" in kw:
            self.fit_frozen()
        return result

    def tag_configure(self, tagname, option=None, **kw):
        if kw:
            self.frozen.tag_configure(tagname, **kw)
        return super().tag_configure(tagname, option, **kw)

    def sync_frozen(self):
        sel = tuple(self.selection())
        if tuple(self.frozen.selection()) != sel:
            self.frozen.selection_set(sel)
        first = self.yview()[0]
        if abs(self.frozen.yview()[0] - first) > 1e-9:
            self.frozen.yview_moveto(first)

    def _frozen_selected(self, _event=None):
        sel = tuple(self.frozen.selection())
        if sel and tuple(self.selection()) != sel:
            self.selection_set(sel)
            self.see(sel[0])

    def _frozen_wheel(self, event):
        if event.num == 4 or getattr(event, "delta", 0) > 0:
            self.yview_scroll(-3, "units")
        else:
            self.yview_scroll(3, "units")
        return "break"

class KitPanel(ttk.LabelFrame):
    def __init__(self, master, title, on_change=None):
        super().__init__(master, text=title, padding=(10, 6))
        self.on_change = on_change
        self._loading = False
        self._tables = [{KIT_STYLES[p]: p for p in KIT_STYLES}]
        self._tables += [{KIT_COLOURS[p][0]: p for p in KIT_COLOURS} for _ in range(4)]
        self._labels = [list(self._tables[0])] + [list(self._tables[1])] * 4
        self.vars = []
        self.boxes = []
        self.chips = []
        self.columnconfigure(0, weight=1)
        self.columnconfigure(5, weight=1)
        self.canvas = tk.Canvas(self, width=int(220 * KIT_SCALE), height=int(290 * KIT_SCALE),
                                bg=PREVIEW_BG, highlightthickness=1,
                                highlightbackground=PREVIEW_BORDER)
        self.canvas.grid(row=0, column=1, rowspan=len(KIT_FIELDS) + 2, padx=(0, 16))
        self.rowconfigure(0, weight=1)
        self.rowconfigure(len(KIT_FIELDS) + 1, weight=1)
        for row, field in enumerate(KIT_FIELDS):
            ttk.Label(self, text=field.replace(" color", "") + ":").grid(row=row + 1, column=2, sticky="w", pady=7)
            var = tk.StringVar()
            cb = ttk.Combobox(self, textvariable=var, values=self._labels[row], state="readonly",
                              width=18, height=20)
            cb.grid(row=row + 1, column=4, sticky="w", padx=(8, 0), pady=7)
            cb.bind("<<ComboboxSelected>>", lambda _e: self._changed())
            self.vars.append(var)
            self.boxes.append(cb)
            if row > 0:
                chip = tk.Canvas(self, width=14, height=14, highlightthickness=1,
                                 highlightbackground=BORDER)
                chip.grid(row=row + 1, column=3, padx=(10, 0), pady=7)
                self.chips.append(chip)
            else:
                self.chips.append(None)

    def restrict(self, base_only):
        for i, box in enumerate(self.boxes):
            labels = [lab for lab, pair in self._tables[i].items()
                      if not base_only or pair[1] == 0]
            box.config(values=labels)

    def _changed(self):
        self.redraw()
        if self.on_change and not self._loading:
            self.on_change()

    def _label(self, index, pair):
        pair = (int(pair[0]), int(pair[1]))
        label = kit_field_label(index, pair)
        if label not in self._tables[index]:
            self._tables[index][label] = pair
        return label

    def set_values(self, pairs):
        self._loading = True
        try:
            for i, pair in enumerate(pairs):
                self.vars[i].set(self._label(i, pair))
        finally:
            self._loading = False
        self.redraw()

    def get_values(self):
        out = []
        for i, var in enumerate(self.vars):
            out.append(self._tables[i][var.get()])
        return out

    def _chips(self, vals):
        for i in range(1, 5):
            chip = self.chips[i]
            chip.delete("all")
            chip.create_rectangle(0, 0, 14, 14, fill=kit_colour_hex(vals[i]), outline="")

    def redraw(self):
        c = self.canvas
        c.delete("all")
        try:
            vals = self.get_values()
        except (KeyError, ValueError):
            return
        self._chips(vals)
        (stype, spat), prim, sec, shorts, socks = vals
        col = kit_colour_hex
        pc, sc = col(prim), col(sec)
        shc, skc = col(shorts), col(socks)
        outline = PREVIEW_OUTLINE
        x0, y0, x1, y1 = body = (55, 22, 165, 146)
        c.create_rectangle(*body, fill=pc, outline=outline, width=1)
        sleeves = pc
        if spat == 0:
            if stype == 1:
                sleeves = sc
            elif stype == 2:
                w = (x1 - x0) / 5
                for i in range(5):
                    c.create_rectangle(x0 + i * w, y0, x0 + (i + 1) * w, y1,
                                       fill=pc if i % 2 == 0 else sc, outline="")
            elif stype == 3:
                h = (y1 - y0) / 6
                for i in range(6):
                    c.create_rectangle(x0, y0 + i * h, x1, y0 + (i + 1) * h,
                                       fill=pc if i % 2 == 0 else sc, outline="")
        elif spat == 1:
            c.create_rectangle(x0, y0 + 34, x1, y0 + 66, fill=sc, outline="")
        elif spat == 2:
            c.create_rectangle(x0 + 42, y0, x0 + 68, y1, fill=sc, outline="")
        elif spat == 3:
            sleeves = sc
            c.create_rectangle(x0, y0, x1, y0 + 30, fill=sc, outline="")
        elif spat == 4:
            c.create_polygon(x0, y0, x0 + 34, y0, x1, y1 - 34, x1, y1, x1 - 34, y1, x0, y0 + 34,
                             fill=sc, outline="")
        elif spat == 5:
            sleeves = sc
            c.create_rectangle(x0, y0, (x0 + x1) / 2, y1, fill=sc, outline="")
        elif spat == 6:
            n, m = 5, 5
            w, h = (x1 - x0) / n, (y1 - y0) / m
            for r in range(m):
                for k in range(n):
                    if (r + k) % 2:
                        c.create_rectangle(x0 + k * w, y0 + r * h, x0 + (k + 1) * w,
                                           y0 + (r + 1) * h, fill=sc, outline="")
        c.create_polygon(55, 22, 18, 56, 34, 94, 55, 76,
                         fill=sleeves if spat != 5 else pc, outline=outline, width=1)
        c.create_polygon(165, 22, 202, 56, 186, 94, 165, 76,
                         fill=sleeves, outline=outline, width=1)
        c.create_rectangle(*body, fill="", outline=outline, width=1)
        c.create_polygon(94, 22, 110, 36, 126, 22, fill=PREVIEW_BG, outline=outline, width=1)
        c.create_rectangle(62, 152, 158, 210, fill=shc, outline=outline, width=1)
        c.create_line(110, 184, 110, 210, fill=outline, width=1)
        c.create_rectangle(70, 216, 100, 276, fill=skc, outline=outline, width=1)
        c.create_rectangle(120, 216, 150, 276, fill=skc, outline=outline, width=1)
        c.scale("all", 0, 0, KIT_SCALE, KIT_SCALE)

def cards_or_injury_changed(cur, dom_cards, cont_inj):
    return (dom_cards is not None and dom_cards != cur["cards"]) or (
        cont_inj is not None and cont_inj != cur["injury"])

class SwosEditor(tk.Tk):
    def __init__(self):
        super().__init__()
        self.settings = load_settings()
        self._apply_ui_font()
        self._use_theme()
        self._style_tabs()
        self._style_widgets()
        self._style_nav()
        self.title(APP_TITLE)
        self.resizable(True, True)
        self.file_path = None
        self.save = None
        self.players = []
        self._current_base = None
        self._sort_col = None
        self._sort_desc = False
        self._col_headers = {}
        self._active_comps = [(0, "LGE")]
        self._comp_disc_map = {}
        self._dirty = False
        self._file_size = 0
        self._team_text = ""
        self._build_header()
        self._build_notebook()
        w = h = 0
        for _key, _t in self.PAGES:
            self._show_page(_key)
            self.update_idletasks()
            w, h = max(w, self.winfo_reqwidth()), max(h, self.winfo_reqheight())
        self._show_page("players")
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        w, h = min(w, sw - 16), min(h, sh - 80)
        self.minsize(min(w, 900), min(h, 520))
        self.geometry(f"{w}x{h}")
        self._size = (w, h)
        self._fit_window()
        self.protocol("WM_DELETE_WINDOW", self._on_close)
        for seq, fn in (("<Control-z>", self.undo), ("<Control-y>", self.redo),
                        ("<Control-Shift-Z>", self.redo), ("<Control-s>", self.save_file),
                        ("<Control-o>", self.open_file)):
            self.bind(seq, lambda _e, fn=fn: fn() if self._text_focus_ok() else None)
        self._enable_drop()

    def _use_theme(self):
        style = ttk.Style(self)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        self.configure(background=APP_BG)
        style.configure(
            ".",
            background=APP_BG,
            foreground=APP_FG,
            bordercolor=BORDER,
            darkcolor=EDGE_DARK,
            lightcolor=EDGE_LIGHT,
            troughcolor=SCROLL_TROUGH,
            selectbackground=SELECT_BG,
            selectforeground=SELECT_FG,
            focuscolor=APP_FG,
            insertcolor=APP_FG,
        )
        style.map(
            ".",
            background=[("disabled", APP_BG), ("active", EDGE_LIGHT)],
            foreground=[("disabled", APP_FG_DISABLED)],
            selectbackground=[("!focus", SELECT_BG)],
            selectforeground=[("!focus", SELECT_FG)],
        )
        style.configure(
            "TLabelframe",
            background=APP_BG,
            bordercolor=BORDER,
            lightcolor=BORDER,
            darkcolor=BORDER,
            borderwidth=1,
        )
        style.configure(
            "TLabelframe.Label",
            background=APP_BG,
            foreground=APP_FG,
            font=self._heading_font,
        )

    def _style_tabs(self):
        self._tab_font = tkfont.nametofont("TkDefaultFont").copy()
        self._tab_font.configure(weight="bold")

    def _style_widgets(self):
        style = ttk.Style(self)
        style.configure(
            "TButton",
            font=self._tab_font,
            padding=(10, 3),
            background=BUTTON_BG,
            foreground=BUTTON_FG,
            bordercolor=BUTTON_BORDER,
            lightcolor=BUTTON_BG,
            darkcolor=BUTTON_BG,
            focuscolor=BUTTON_FG,
        )
        style.configure("Apply.TButton", padding=(18, 3))
        style.configure("Flat.TMenubutton", font=self._tab_font, padding=(10, 3), background=BUTTON_BG,
                        foreground=BUTTON_FG, bordercolor=BUTTON_BG, arrowcolor=BUTTON_FG,
                        lightcolor=BUTTON_BG, darkcolor=BUTTON_BG)
        style.map("Flat.TMenubutton", background=[("pressed", BUTTON_PRESS_BG), ("active", BUTTON_HOVER_BG)])
        states = [
            ("disabled", BUTTON_DISABLED_BG),
            ("pressed", BUTTON_PRESS_BG),
            ("active", BUTTON_HOVER_BG),
        ]
        style.map(
            "TButton",
            background=states,
            lightcolor=states,
            darkcolor=states,
            foreground=[("disabled", BUTTON_DISABLED_FG)],
            bordercolor=[("disabled", BUTTON_DISABLED_BORDER)],
        )
        style.configure(
            "Save.TButton",
            font=self._tab_font,
            padding=(10, 3),
            background=SAVE_BTN_BG,
            foreground=BUTTON_FG,
            bordercolor=SAVE_BTN_BG,
            lightcolor=SAVE_BTN_BG,
            darkcolor=SAVE_BTN_BG,
            focuscolor=BUTTON_FG,
        )
        save_states = [
            ("disabled", BUTTON_DISABLED_BG),
            ("pressed", SAVE_BTN_PRESS_BG),
            ("active", SAVE_BTN_HOVER_BG),
        ]
        style.map(
            "Save.TButton",
            background=save_states,
            lightcolor=save_states,
            darkcolor=save_states,
            foreground=[("disabled", BUTTON_DISABLED_FG)],
            bordercolor=[("disabled", BUTTON_DISABLED_BORDER)],
        )
        style.configure(
            "TCombobox",
            fieldbackground=FIELD_BG,
            background=ARROW_BG,
            foreground=FIELD_FG,
            arrowcolor=ARROW_FG,
            bordercolor=BORDER,
            lightcolor=EDGE_LIGHT,
            darkcolor=EDGE_DARK,
            insertcolor=FIELD_FG,
        )
        style.map(
            "TCombobox",
            fieldbackground=[("readonly", FIELD_BG), ("disabled", FIELD_BG_DISABLED)],
            background=[("disabled", ARROW_BG), ("pressed", ARROW_BG_HOVER), ("active", ARROW_BG_HOVER)],
            foreground=[("disabled", APP_FG_DISABLED)],
            arrowcolor=[("disabled", APP_FG_DISABLED)],
            bordercolor=[("focus", APP_FG_MUTED)],
            lightcolor=[("focus", APP_FG_MUTED)],
            darkcolor=[("focus", APP_FG_MUTED)],
            selectbackground=[("readonly", SELECT_BG)],
            selectforeground=[("readonly", SELECT_FG)],
        )
        self.option_add("*TCombobox*Listbox.background", FIELD_BG)
        self.option_add("*TCombobox*Listbox.foreground", FIELD_FG)
        self.option_add("*TCombobox*Listbox.selectBackground", SELECT_BG)
        self.option_add("*TCombobox*Listbox.selectForeground", SELECT_FG)
        style.configure(
            "Treeview",
            background=FIELD_BG,
            fieldbackground=FIELD_BG,
            foreground=FIELD_FG,
            bordercolor=BORDER,
            lightcolor=EDGE_LIGHT,
            darkcolor=EDGE_DARK,
        )
        style.map(
            "Treeview",
            background=[("disabled", APP_BG), ("selected", SELECT_BG)],
            foreground=[("disabled", APP_FG_DISABLED), ("selected", SELECT_FG)],
        )
        style.configure(
            "Treeview.Heading",
            background=HEADING_BG,
            foreground=HEADING_FG,
            bordercolor=BORDER,
            lightcolor=EDGE_LIGHT,
            darkcolor=EDGE_DARK,
        )
        style.map("Treeview.Heading", background=[("active", HEADING_HOVER_BG)])
        style.configure(
            "TScrollbar",
            background=SCROLL_THUMB,
            troughcolor=SCROLL_TROUGH,
            bordercolor=BORDER,
            lightcolor=EDGE_LIGHT,
            darkcolor=EDGE_DARK,
            arrowcolor=SCROLL_ARROW,
        )
        style.map(
            "TScrollbar",
            background=[("disabled", APP_BG), ("active", SCROLL_THUMB_HOVER)],
            arrowcolor=[("disabled", APP_FG_DISABLED)],
        )
        style.configure(
            "TSpinbox",
            fieldbackground=FIELD_BG,
            background=ARROW_BG,
            foreground=FIELD_FG,
            arrowcolor=ARROW_FG,
            bordercolor=BORDER,
            lightcolor=EDGE_LIGHT,
            darkcolor=EDGE_DARK,
            insertcolor=FIELD_FG,
        )
        style.map(
            "TSpinbox",
            fieldbackground=[("disabled", FIELD_BG_DISABLED)],
            background=[("disabled", ARROW_BG), ("active", ARROW_BG_HOVER)],
            foreground=[("disabled", APP_FG_DISABLED)],
            arrowcolor=[("disabled", APP_FG_DISABLED)],
        )
        style.configure(
            "TCheckbutton",
            background=APP_BG,
            foreground=APP_FG,
            indicatorcolor=FIELD_BG,
            indicatorbackground=FIELD_BG,
            indicatorforeground=FIELD_BG,
        )
        style.map(
            "TCheckbutton",
            background=[("active", APP_BG)],
            foreground=[("disabled", APP_FG_DISABLED)],
            indicatorcolor=[("selected", APP_FG), ("disabled", FIELD_BG_DISABLED)],
            indicatorbackground=[("selected", APP_FG), ("disabled", FIELD_BG_DISABLED)],
        )
        style.configure("TEntry", fieldbackground=FIELD_BG, foreground=FIELD_FG, insertcolor=FIELD_FG,
                        bordercolor=BORDER, lightcolor=BORDER, darkcolor=BORDER)
        style.map("TEntry", fieldbackground=[("disabled", FIELD_BG_DISABLED)])
        for pattern in ("*TCombobox.font", "*TCombobox*Listbox.font", "*TSpinbox.font", "*TEntry.font"):
            self.option_add(pattern, str(self._mono_font))
        style.configure("Treeview", font=self._mono_font, rowheight=self._mono_font.metrics("linespace") + 8)
        style.configure("Treeview.Heading", font=self._mono_font)
        style.configure("TSeparator", background=BORDER)
        style.configure("Title.TLabel", font=self._title_font, background=APP_BG, foreground=APP_FG)
        style.configure("Subtitle.TLabel", font=self._subtitle_font, background=APP_BG, foreground=APP_FG_MUTED)
        style.configure("StatusBar.TFrame", background=HEADING_BG)
        style.configure("Status.TLabel", font=self._status_font, background=HEADING_BG, foreground=APP_FG_MUTED)
        style.configure("Dirty.TLabel", font=self._heading_font, background=HEADING_BG, foreground=DANGER_FG)
        style.configure("Hint.TLabel", font=self._subtitle_font, background=APP_BG, foreground=APP_FG_MUTED)
        style.configure("Value.TLabel", font=self._tab_font, background=APP_BG, foreground=APP_FG)

    def _apply_ui_font(self):
        available = {f.lower(): f for f in tkfont.families(self)}
        family = next(
            (available[n.lower()] for n in SANS_FONTS if n.lower() in available),
            tkfont.nametofont("TkDefaultFont").actual("family"),
        )
        for name in (
            "TkDefaultFont", "TkTextFont", "TkMenuFont", "TkHeadingFont",
            "TkCaptionFont", "TkSmallCaptionFont", "TkIconFont", "TkTooltipFont",
        ):
            try:
                tkfont.nametofont(name).configure(family=family, size=FONT_SIZE)
            except tk.TclError:
                pass
        self._title_font = tkfont.nametofont("TkDefaultFont").copy()
        self._title_font.configure(size=FONT_SIZE + 4, weight="bold")
        self._subtitle_font = tkfont.nametofont("TkDefaultFont").copy()
        self._subtitle_font.configure(size=FONT_SIZE - 1)
        self._status_font = tkfont.nametofont("TkDefaultFont").copy()
        self._status_font.configure(size=FONT_SIZE - 1)
        mono = next((available[n.lower()] for n in MONOSPACE_FONTS if n.lower() in available), family)
        self._mono_font = tkfont.Font(self, family=mono, size=FONT_SIZE)
        self._heading_font = tkfont.nametofont("TkDefaultFont").copy()
        self._heading_font.configure(weight="bold")
        self._badge_font = tkfont.nametofont("TkDefaultFont").copy()
        self._badge_font.configure(size=FONT_SIZE - 1, weight="bold")

    PAGES = (("players", "Players"), ("club", "Club"))
    SIDEBAR_CHARS = 14

    def _style_nav(self):
        style = ttk.Style(self)
        style.configure("Side.TFrame", background=SIDEBAR_BG)
        style.configure("Brand.TLabel", font=self._title_font, background=SIDEBAR_BG, foreground=APP_FG)
        style.configure("Nav.TButton", font=self._tab_font, background=SIDEBAR_BG, foreground=SIDEBAR_FG,
                        bordercolor=SIDEBAR_BG, lightcolor=SIDEBAR_BG, darkcolor=SIDEBAR_BG,
                        focuscolor=SIDEBAR_BG, anchor="w", padding=(14, 7), relief="flat")
        style.map("Nav.TButton", background=[("active", SIDEBAR_HOVER_BG)],
                  foreground=[("active", APP_FG)],
                  bordercolor=[("active", SIDEBAR_HOVER_BG)], lightcolor=[("active", SIDEBAR_HOVER_BG)],
                  darkcolor=[("active", SIDEBAR_HOVER_BG)])
        style.configure("NavOn.TButton", font=self._tab_font, background=NAV_ON_BG,
                        foreground=APP_FG, bordercolor=NAV_ON_BG, lightcolor=NAV_ON_BG,
                        darkcolor=NAV_ON_BG, focuscolor=NAV_ON_BG, anchor="w",
                        padding=(14, 7), relief="flat")
        style.map("NavOn.TButton", background=[("active", NAV_ON_BG)], bordercolor=[("active", NAV_ON_BG)],
                  lightcolor=[("active", NAV_ON_BG)], darkcolor=[("active", NAV_ON_BG)],
                  foreground=[("active", APP_FG)])
        style.configure("Page.TFrame", background=APP_BG)
        style.configure("Link.TLabel", font=self._tab_font, background=SIDEBAR_BG, foreground=LINK_FG)
        for opt, val in (("background", FIELD_BG), ("foreground", FIELD_FG),
                         ("activeBackground", SELECT_BG), ("activeForeground", SELECT_FG)):
            self.option_add("*Menu." + opt, val)

    def _build_header(self):
        status_bar = ttk.Frame(self, style="StatusBar.TFrame", padding=(12, 3))
        status_bar.pack(side="bottom", fill="x")
        self.status = ttk.Label(
            status_bar,
            text="No file loaded  -  click 'Open' or drop a .CAR file onto this window",
            anchor="w",
            style="Status.TLabel",
        )
        self.status.pack(side="left", fill="x", expand=True)
        self.dirty_label = ttk.Label(status_bar, text="", style="Dirty.TLabel")
        self.dirty_label.pack(side="right", padx=(12, 0))

        side = self.side = ttk.Frame(self, style="Side.TFrame", padding=(0, 14, 0, 12))
        side.pack(side="left", fill="y")
        ttk.Label(side, text="SWOS Forge", style="Brand.TLabel", padding=(14, 0, 14, 0)).pack(anchor="w")
        self.origin_label = tk.Label(side, text="", font=self._badge_font, padx=0, pady=1,
                                       bg=SIDEBAR_BG, bd=0, highlightthickness=0)
        self.origin_label.pack(anchor="w", padx=14, pady=(8, 14))
        self.nav_buttons = {}
        for key, text in self.PAGES:
            btn = ttk.Button(side, text=text, style="Nav.TButton", width=self.SIDEBAR_CHARS,
                             command=lambda k=key: self._show_page(k), takefocus=False)
            btn.pack(fill="x")
            self.nav_buttons[key] = btn
        link = ttk.Label(side, text="GitHub \u2197", style="Link.TLabel", cursor="hand2", padding=(14, 4))
        link.pack(side="bottom", anchor="w")
        link.bind("<Button-1>", lambda _e: self._open_repo())

        header = ttk.Frame(self, padding=(14, 10, 12, 2))
        header.pack(side="top", fill="x")
        self.title_label = ttk.Label(header, text="", style="Title.TLabel")
        self.title_label.pack(side="left", anchor="w")
        btn_row = ttk.Frame(header)
        btn_row.pack(side="right", anchor="e")
        ttk.Button(btn_row, text="Open", command=self.open_file).pack(side="left")
        self.recent_btn = ttk.Menubutton(btn_row, text="Recent", style="Flat.TMenubutton")
        self.recent_menu = tk.Menu(self.recent_btn, tearoff=False, postcommand=self._fill_recent_menu)
        self.recent_btn.config(menu=self.recent_menu)
        self.recent_btn.pack(side="left", padx=(4, 0))
        ttk.Separator(btn_row, orient="vertical").pack(side="left", fill="y", padx=8, pady=2)
        self.undo_btn = ttk.Button(btn_row, text="Undo", command=self.undo,
                                   state="disabled")
        self.undo_btn.pack(side="left")
        self.redo_btn = ttk.Button(btn_row, text="Redo", command=self.redo,
                                   state="disabled")
        self.redo_btn.pack(side="left", padx=(4, 0))
        self.reload_btn = ttk.Button(btn_row, text="Reload",
                                     command=self.reload_file, state="disabled")
        self.reload_btn.pack(side="left", padx=(4, 0))
        ttk.Separator(btn_row, orient="vertical").pack(side="left", fill="y", padx=8, pady=2)
        self.save_btn = ttk.Button(btn_row, text="Save", style="Save.TButton", command=self.save_file,
                                   state="disabled")
        self.save_btn.pack(side="left")
        self.save_as_btn = ttk.Button(btn_row, text="Save as", style="Save.TButton",
                                      command=self.save_file_as, state="disabled")
        self.save_as_btn.pack(side="left", padx=(4, 0))
        for _w in btn_row.winfo_children():
            if isinstance(_w, (ttk.Button, ttk.Menubutton)):
                _w.configure(width=7)

    @staticmethod
    def _open_repo():
        import webbrowser
        webbrowser.open(REPO_URL)

    def _fit_window(self):
        self.update_idletasks()
        table = sum(int(self.tree.column(c, "width")) for c in self.tree["columns"])
        need = table + self.side.winfo_reqwidth() + 56
        sw = self.winfo_screenwidth()
        width, height = self._size
        if need > width:
            self._size = (min(need, sw - 16), height)
            self.geometry("%dx%d" % self._size)

    class _PageSwitch:
        def __init__(self, owner):
            self._owner = owner

        def select(self, index):
            self._owner._show_page(self._owner.PAGES[int(index)][0])

        def winfo_width(self):
            return self._owner.content.winfo_width()

    def _build_notebook(self):
        self.content = ttk.Frame(self)
        self.content.pack(side="top", fill="both", expand=True, padx=(14, 12), pady=(4, 8))
        self.pages = {}
        for key, _text in self.PAGES:
            self.pages[key] = ttk.Frame(self.content)
        self.notebook = self._PageSwitch(self)
        self._build_club_tab(self.pages["club"], self.pages["club"])
        self._build_players_tab(self.pages["players"])
        self._show_page("players")

    def _show_page(self, key):
        for k, frame in self.pages.items():
            frame.pack_forget()
        self.pages[key].pack(fill="both", expand=True)
        self._page = key
        for k, btn in self.nav_buttons.items():
            btn.configure(style="NavOn.TButton" if k == key else "Nav.TButton")

    def _heat_schedule(self):
        if getattr(self, "_heat_job", None) is None and hasattr(self, "tree"):
            self._heat_job = self.after_idle(self._heat_draw)

    def _heat_toggled(self):
        self.settings["heat"] = bool(self._heat_on.get())
        save_settings(self.settings)
        self._heat_schedule()

    _SKILL_IDS = tuple(n.lower() for n in SKILL_NAMES)
    _SUM_BANDS = (0, 1, 2, 4, 5, 6, 7)

    def _heat_draw(self):
        self._heat_job = None
        labels = getattr(self, "_heat_labels", None)
        if labels is None:
            labels = self._heat_labels = {}
        tree = self.tree
        wanted = set()
        if self.save is not None:
            shown = list(tree["displaycolumns"])
            heat_on = self._heat_on.get()
            selected = set(tree.selection())
            for item in tree.get_children():
                tags = tree.item(item, "tags")
                row_bg = SELECT_BG if item in selected else (FIELD_BG if "even" in tags else ROW_ALT_BG)
                row_fg = SELECT_FG if item in selected else (DANGER_FG if "injured" in tags else FIELD_FG)
                self._draw_line_cell(item, selected, labels, wanted)
                for col in shown:
                    kind = ("text" if col in ("stars", "val_act")
                            else "heat" if heat_on and (col in self._SKILL_IDS or col == "sum") else None)
                    if kind is None:
                        continue
                    box = tree.bbox(item, col)
                    if not box:
                        continue
                    text = str(tree.set(item, col))
                    if kind == "heat" and not text[:1].isdigit():
                        continue
                    key = (item, col)
                    wanted.add(key)
                    lbl = labels.get(key)
                    if lbl is None:
                        if kind == "text":
                            lbl = tk.Text(tree, height=1, width=1, bd=0, highlightthickness=0, wrap="none",
                                          cursor="arrow", takefocus=0, padx=5, pady=0)
                            lbl.bindtags((str(lbl),))
                        else:
                            lbl = tk.Label(tree, bd=0, anchor="center", padx=0, pady=0, font=self._mono_font)
                        labels[key] = lbl
                        lbl.bind("<Button-1>", lambda _e, it=item: self._heat_click(it))
                        for seq in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
                            lbl.bind(seq, self.tree._frozen_wheel)
                    if kind == "text":
                        lbl.place(x=box[0], y=box[1], width=max(1, box[2] - 1), height=max(1, box[3] - 1))
                        if col == "stars":
                            self._fill_stars(lbl, text, box[3], row_bg)
                        else:
                            self._fill_act(lbl, text, box[3], row_bg, row_fg)
                        continue
                    if col == "sum":
                        level = self._SUM_BANDS[min(6, max(0, (int(text) - 1) // 7))]
                    else:
                        level = int(text[0])
                    colour = HEAT[level]
                    lbl.configure(text=text, bg=colour, fg=FIELD_FG)
                    lbl.place(x=box[0], y=box[1], width=max(1, box[2] - 1), height=max(1, box[3] - 1))
        for key in list(labels):
            if key not in wanted:
                labels.pop(key).destroy()

    def _draw_line_cell(self, item, selected, labels, wanted):
        frozen = self.tree.frozen
        box = frozen.bbox(item, "n")
        if not box:
            return
        try:
            place = int(self.tree.set(item, "n"))
        except ValueError:
            return
        bg, fg = (LINE_GK if place == 1 else LINE_START if place <= 11
                  else LINE_BENCH if place <= 16 else LINE_RESERVE)
        key = (item, "n")
        wanted.add(key)
        lbl = labels.get(key)
        if lbl is None:
            lbl = labels[key] = tk.Label(frozen, bd=0, anchor="center", padx=0, pady=0,
                                         font=self._mono_font)
            lbl.bind("<Button-1>", lambda _e, it=item: self._heat_click(it))
            for seq in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
                lbl.bind(seq, self.tree._frozen_wheel)
        lbl.configure(text=str(place), bg=bg, fg=fg)
        lbl.place(x=box[0], y=box[1], width=max(1, box[2] - 1), height=max(1, box[3] - 1))

    def _text_cell(self, txt, bg, scale):
        base = self._mono_font
        sign = 1 if base.cget("size") > 0 else -1
        big = base.copy()
        big.configure(size=max(5, int(abs(base.cget("size")) * scale)) * sign)
        txt._fonts = (base, big)
        txt.configure(state="normal", bg=bg, font=big)
        txt.delete("1.0", "end")
        return big, base

    def _fill_stars(self, txt, text, height, row_bg):
        colours = STAR_COLOURS
        sig = (text, height, row_bg)
        if getattr(txt, "_sig", None) == sig:
            return
        txt._sig = sig
        full = text.count("\u2605")
        half = "\u00bd" in text
        big, base = self._text_cell(txt, row_bg, 1.35)
        small = base.copy()
        small.configure(size=max(5, int(abs(base.cget("size")) * 0.85)) * (1 if base.cget("size") > 0 else -1))
        txt._fonts += (small,)
        for i in range(full):
            txt.insert("end", "\u2605", f"s{i}")
            txt.tag_configure(f"s{i}", foreground=colours[min(i, 4)])
        if half:
            txt.insert("end", "\u2605", "half")
            txt.tag_configure("half", foreground=colours[min(full, 4)], font=small)
        txt.configure(state="disabled", pady=max(0, (height - big.metrics("linespace")) // 2 - 1))

    def _fill_act(self, txt, text, height, row_bg, row_fg):
        sig = (text, height, row_bg, row_fg)
        if getattr(txt, "_sig", None) == sig:
            return
        txt._sig = sig
        big, _base = self._text_cell(txt, row_bg, 1.0)
        txt.tag_configure("r", justify="right", foreground=row_fg)
        body, arrow = text.rstrip(), ""
        if body[-1:] in ("\u25b2", "\u25bc", "="):
            body, arrow = body[:-1].rstrip(), body[-1]
        txt.insert("end", body + (" " if arrow else ""), "r")
        if arrow:
            colour = {"\u25b2": ACT_UP, "\u25bc": DANGER_FG}.get(arrow, row_fg)
            txt.tag_configure("arrow", justify="right", foreground=colour)
            txt.insert("end", arrow, "arrow")
        txt.configure(state="disabled", pady=max(0, (height - big.metrics("linespace")) // 2 - 1))

    def _heat_click(self, item):
        if self.tree.exists(item):
            self.tree.selection_set(item)
            self.tree.focus(item)

    def _apply_tree_tags(self):
        self.tree.tag_configure("even", background=FIELD_BG)
        self.tree.tag_configure("odd", background=ROW_ALT_BG)
        self.tree.tag_configure("injured", foreground=DANGER_FG)

    def _build_club_tab(self, club, kits):
        club.configure(padding=(0, 6))
        top = ttk.Frame(club)
        top.pack(fill="x", pady=(0, 8))
        top.columnconfigure(0, weight=1, uniform="money")
        top.columnconfigure(1, weight=1, uniform="money")
        bank = ttk.LabelFrame(top, text="Bank balance", padding=(12, 8))
        bank.grid(row=0, column=0, sticky="nsew", padx=(0, 4))
        self.balance_label = ttk.Label(bank, text="-", style="Value.TLabel")
        self.balance_label.pack(side="left")
        self.balance_var = tk.StringVar(value=self._fmt_money(BALANCE_MAX))
        self.balance_combo = ttk.Combobox(
            bank,
            textvariable=self.balance_var,
            values=[self._fmt_money(v) for v in BALANCE_PRESETS],
            state="disabled",
            width=15,
        )
        self.balance_combo.pack(side="right", padx=(0, 6))
        self.balance_combo.bind("<Return>", lambda _e: self.set_balance())

        transfers = ttk.LabelFrame(top, text="Transfers", padding=(12, 8))
        transfers.grid(row=0, column=1, sticky="nsew", padx=(4, 0))
        self.transfer_label = ttk.Label(transfers, text="-", style="Value.TLabel", justify="left")
        self.transfer_label.pack(side="left")
        self.transfer_btn = ttk.Button(
            transfers,
            text="Reset totals",
            
            command=self.reset_transfer_counters,
            state="disabled",
        )
        self.transfer_btn.pack(side="right")

        kit_bar = ttk.Frame(kits)
        kit_bar.pack(fill="x", pady=(0, 6))
        ttk.Label(kit_bar, text="Team kits", style="Value.TLabel").pack(side="left")
        ttk.Label(kit_bar, text="New patterns need the game's extra sprites; without them it draws a "
                  "plain fallback.", style="Subtitle.TLabel").pack(side="left", padx=(12, 0))
        self.swap_kits_btn = ttk.Button(
            kit_bar,
            text="Swap home / away",
            
            command=self.swap_kits,
            state="disabled",
        )
        self.swap_kits_btn.pack(side="right")

        kit_row = ttk.Frame(kits)
        kit_row.pack(fill="x", anchor="n")
        kit_row.columnconfigure(0, weight=1, uniform="kits")
        kit_row.columnconfigure(1, weight=1, uniform="kits")
        self.kit1 = KitPanel(kit_row, "First kit (Home)", on_change=self._kits_changed)
        self.kit1.grid(row=0, column=0, sticky="nsew", padx=(0, 4))
        self.kit2 = KitPanel(kit_row, "Second kit (Away)", on_change=self._kits_changed)
        self.kit2.grid(row=0, column=1, sticky="nsew", padx=(4, 0))

        club_row = ttk.Frame(kits)
        club_row.pack(fill="x", pady=(10, 0))
        self.balance_btn = ttk.Button(
            club_row, text="Apply", style="Apply.TButton", command=self.set_balance,
            state="disabled", width=7,
        )
        self.balance_btn.pack(side="right")
        self.club_msg = ttk.Label(club_row, text="", style="Hint.TLabel")
        self.club_msg.pack(side="left", anchor="w")
        self._set_kit_panels_enabled(False)

    def _build_filter_bar(self, tab, before):
        bar = ttk.Frame(tab)
        bar.pack(fill="x", pady=(4, 10), before=before)
        self.f_text = tk.StringVar()
        self.f_pos = tk.StringVar(value="Any position")
        self.f_status = tk.StringVar(value="Any status")
        self.f_nation = tk.StringVar(value="Any nation")
        self.f_inform = tk.BooleanVar(value=False)
        self.f_skill = tk.StringVar(value="0")
        ttk.Label(bar, text="Search:").grid(row=0, column=0)
        bar.columnconfigure(1, weight=1)
        ent = ttk.Entry(bar, textvariable=self.f_text, width=14)
        ent.grid(row=0, column=1, sticky="ew", padx=(6, 14))
        ent.bind("<Escape>", lambda _e: self.f_text.set(""))
        self.f_pos_box = ttk.Combobox(
            bar, textvariable=self.f_pos, state="readonly", width=14,
            values=["Any position"] + [POSITIONS[k] for k in sorted(POSITIONS)])
        self.f_pos_box.grid(row=0, column=2, padx=(0, 14))
        self.f_status_box = ttk.Combobox(
            bar, textvariable=self.f_status, state="readonly", width=14,
            values=["Any status", "Fit only", "Injured / ill", "Cards or ban"])
        self.f_status_box.grid(row=0, column=3, padx=(0, 14))
        self.f_nation_box = ttk.Combobox(
            bar, textvariable=self.f_nation, state="readonly", width=18,
            values=["Any nation"])
        self.f_nation_box.grid(row=0, column=4, padx=(0, 14))
        ttk.Checkbutton(bar, text="In form", variable=self.f_inform).grid(row=0, column=5, padx=(0, 14))
        ttk.Label(bar, text="Skills \u2265").grid(row=0, column=6)
        ttk.Spinbox(bar, from_=0, to=49, width=3, textvariable=self.f_skill,
                    command=self._filter_changed).grid(row=0, column=7, padx=(6, 14))
        ttk.Button(bar, text="Clear", width=5, command=self._clear_filters).grid(row=0, column=8, padx=(0, 20))
        self.filter_count = ttk.Label(bar, text="", style="Subtitle.TLabel")
        self.filter_count.grid(row=0, column=10, padx=(14, 0))
        self._heat_on = tk.BooleanVar(value=self.settings.get("heat", True) is not False)
        self.heat_chk = ttk.Checkbutton(bar, text="Skill colours", variable=self._heat_on,
                                        command=self._heat_toggled)
        self.heat_chk.grid(row=0, column=9)
        for v in (self.f_text, self.f_pos, self.f_status, self.f_nation, self.f_inform,
                  self.f_skill):
            v.trace_add("write", lambda *_a: self._filter_changed())
        self._filter_job = None

    def _filter_criteria(self):
        if not hasattr(self, "f_text"):
            return {}
        crit = {}
        if self.f_text.get().strip():
            crit["text"] = self.f_text.get()
        pos = self.f_pos.get()
        names = [POSITIONS[k] for k in sorted(POSITIONS)]
        if pos in names:
            crit["position"] = sorted(POSITIONS)[names.index(pos)]
        crit["status"] = {"Fit only": "fit", "Injured / ill": "hurt",
                          "Cards or ban": "banned"}.get(self.f_status.get())
        nat = {nation_label(c): c for c in NATIONS}.get(self.f_nation.get())
        if nat is not None:
            crit["nation"] = nat
        if self.f_inform.get():
            crit["inform"] = True
        try:
            crit["min_skill"] = max(0, int(self.f_skill.get()))
        except ValueError:
            pass
        if not crit.get("min_skill"):
            crit.pop("min_skill", None)
        return {k: v for k, v in crit.items() if v is not None and v != ""}

    def _filter_changed(self):
        if self.save is None:
            return
        if self._filter_job is not None:
            self.after_cancel(self._filter_job)
        self._filter_job = self.after(120, self._apply_filter)

    def _apply_filter(self):
        self._filter_job = None
        if self.save is not None:
            self._apply_current_sort(preserve_selection=True)

    def _clear_filters(self):
        self.f_text.set("")
        self.f_pos.set("Any position")
        self.f_status.set("Any status")
        self.f_nation.set("Any nation")
        self.f_inform.set(False)
        self.f_skill.set("0")

    def _fill_nation_filter(self):
        codes = sorted({self.save.player_fields(r[0])["nation"] for r in self.players})
        self.f_nation_box.config(values=["Any nation"] + [nation_label(c) for c in codes])

    def _build_players_tab(self, tab):
        frame = ttk.Frame(tab)
        frame.pack(fill="both", expand=True)
        self._build_filter_bar(tab, before=frame)
        self.tree = PairTree(frame, show="headings", height=17, selectmode="browse")
        self._apply_tree_tags()
        self._configure_table_columns()

        sb = ttk.Scrollbar(frame, orient="vertical", command=self.tree.yview)
        xsb = ttk.Scrollbar(frame, orient="horizontal", command=self.tree.xview)

        def _yscroll(first, last):
            sb.set(first, last)
            self.tree.sync_frozen()
            self._heat_schedule()

        def _xscroll(first, last):
            xsb.set(first, last)
            self._heat_schedule()
        self.tree.configure(yscrollcommand=_yscroll, xscrollcommand=_xscroll)
        self.tree.bind("<Configure>", lambda _e: self._heat_schedule(), add="+")
        self.tree.holder.grid(row=0, column=0, sticky="ns")
        self.tree.grid(row=0, column=1, sticky="nsew")
        sb.grid(row=0, column=2, sticky="ns")
        xsb.grid(row=1, column=1, sticky="ew")
        frame.rowconfigure(0, weight=1)
        frame.columnconfigure(1, weight=1)
        self.tree.bind("<<TreeviewSelect>>", self._on_player_select)
        hint_row = ttk.Frame(tab)
        hint_row.pack(fill="x", pady=(4, 0))
        ttk.Label(
            hint_row,
            text="# 1-11 start, 12-16 bench, 17+ reserve  ·  * = high bit  ·  click a header to sort",
            style="Hint.TLabel",
        ).pack(side="left", anchor="w")
        self.fix_nums_btn = ttk.Button(
            hint_row,
            text="Fix duplicate #",
            
            command=self.fix_duplicate_numbers,
            state="disabled",
        )
        self.fix_nums_btn.pack(side="right", padx=(4, 0))
        self.clear_cards_btn = ttk.Button(
            hint_row,
            text="Clear all cards",
            
            command=self.remove_all_cards,
            state="disabled",
        )
        self.clear_cards_btn.pack(side="right", padx=(4, 0))
        self.all_fit_btn = ttk.Button(
            hint_row,
            text="Set all fit",
            
            command=self.set_all_fit,
            state="disabled",
        )
        self.all_fit_btn.pack(side="right")
        edit = ttk.LabelFrame(tab, text="Selected player", padding=(16, 8, 16, 12))
        edit.pack(fill="x", pady=(10, 0))
        for block in (frame, hint_row, edit):
            block.pack_forget()
        edit.pack(side="bottom", fill="x", pady=(10, 0))
        hint_row.pack(side="bottom", fill="x", pady=(8, 0))
        frame.pack(fill="both", expand=True)
        self.edit_frame = edit
        self.number_var = tk.StringVar(value="1")
        self.role_var = tk.StringVar()
        self.skin_var = tk.StringVar()
        self.health_var = tk.StringVar()
        self.value_var = tk.StringVar()
        self.nation_var = tk.StringVar()
        self.skill_vars = {n: tk.StringVar() for n in SKILL_NAMES}
        self.edit_widgets = []
        self.comp_disc_vars = {}
        self.comp_disc_combos = {}

        def field(parent, label, make):
            col = parent.grid_size()[0]
            box = ttk.Frame(parent)
            box.grid(row=0, column=col, sticky="ew", padx=(0 if col == 0 else 18, 0))
            ttk.Label(box, text=label, style="Hint.TLabel").pack(anchor="w", pady=(0, 3))
            w = make(box)
            w.pack(fill="x")
            parent.columnconfigure(col, weight=1 if col else 0)
            return w

        def combo(parent, label, var, values, width):
            cb = field(parent, label, lambda p: ttk.Combobox(
                p, textvariable=var, values=values, state="disabled", width=width))
            self.edit_widgets.append(cb)
            return cb

        row_a = ttk.Frame(edit)
        row_a.pack(fill="x")
        self.number_spin = field(row_a, "Shirt #", lambda p: ttk.Spinbox(
            p, from_=1, to=99, textvariable=self.number_var, width=4, state="disabled"))
        combo(row_a, "Role", self.role_var, [POSITIONS[i] for i in sorted(POSITIONS)], 5)
        combo(row_a, "Skin & hair", self.skin_var, [SKINS[k] for k in sorted(SKINS)], 11)
        combo(row_a, "Health", self.health_var, [health_label(k) for k in sorted(HEALTH)], 13)
        cb_val = combo(row_a, "Value", self.value_var,
                       [value_label(c) for c in range(len(VALUES))], 8)
        cb_val.bind("<<ComboboxSelected>>", lambda _e: self._update_live_act_preview())
        nation_values = [nation_label(c) for c in sorted(NATIONS, key=lambda c: NATIONS[c][1])]
        combo(row_a, "Country", self.nation_var, nation_values, 22)

        row_b = ttk.Frame(edit)
        row_b.pack(fill="x", pady=(14, 0))
        disc_wrap = ttk.Frame(row_b)
        disc_wrap.pack(side="left")
        ttk.Label(disc_wrap, text="Discipline", style="Hint.TLabel").pack(anchor="w")
        self.disc_box = ttk.Frame(disc_wrap)
        self.disc_box.pack(anchor="w")
        self._rebuild_comp_disc_widgets(enabled=False)
        skills = ttk.Frame(row_b)
        skills.pack(side="left", expand=True, padx=18)
        ttk.Label(skills, text="Skills (0-7)", style="Hint.TLabel").pack(anchor="w")
        skill_row = ttk.Frame(skills)
        skill_row.pack(anchor="w")
        for n in SKILL_NAMES:
            cell = ttk.Frame(skill_row)
            cell.pack(side="left", padx=3)
            ttk.Label(cell, text=n, style="Hint.TLabel").pack()
            cb = ttk.Combobox(cell, textvariable=self.skill_vars[n], state="disabled",
                              values=[str(v) for v in range(8)], width=2)
            cb.pack()
            self.edit_widgets.append(cb)
        self.form_var = tk.StringVar(value="0")
        self.inform_var = tk.BooleanVar(value=False)
        form_box = ttk.Frame(row_b)
        form_box.pack(side="right")
        ttk.Label(form_box, text="Form (-102..100)", style="Hint.TLabel").pack(anchor="w")
        form_row = ttk.Frame(form_box)
        form_row.pack(anchor="w")
        self.form_spin = ttk.Spinbox(
            form_row, from_=-102, to=100, textvariable=self.form_var, width=5, state="disabled",
            command=self._update_live_act_preview,
        )
        self.form_spin.pack(side="left")
        self.form_spin.bind("<KeyRelease>", lambda _e: self._update_live_act_preview())
        self.inform_chk = ttk.Checkbutton(
            form_row, text="In form", variable=self.inform_var, state="disabled",
            command=self._update_live_act_preview,
        )
        self.inform_chk.pack(side="left", padx=14)
        self.act_preview_lbl = ttk.Label(form_row, text="Act.: -", style="Value.TLabel")
        self.act_preview_lbl.pack(side="left")
        msg_row = ttk.Frame(edit)
        msg_row.pack(fill="x", pady=(12, 0))
        self.apply_btn = ttk.Button(
            msg_row, text="Apply", style="Apply.TButton", command=self.apply_player, state="disabled", width=7,
        )
        self.apply_btn.pack(side="right")
        self.player_msg = ttk.Label(msg_row, text="", style="Hint.TLabel")
        self.player_msg.pack(side="left", anchor="w")

    @staticmethod
    def _fmt_money(value):
        return "€ " + f"{value:,}".replace(",", ".")

    def _get_team_competitions(self):
        return self.save.competitions() if self.save else [(0, "LGE")]

    def _rebuild_comp_disc_widgets(self, enabled=False):
        if not hasattr(self, "disc_box"):
            return
        for child in self.disc_box.winfo_children():
            child.destroy()
        self.comp_disc_vars = {}
        self.comp_disc_combos = {}
        state = "readonly" if enabled else "disabled"
        for col, (comp_idx, abbr) in enumerate(self._active_comps):
            cell = ttk.Frame(self.disc_box)
            cell.pack(side="left", padx=(0, 8))
            ttk.Label(cell, text=abbr, style="Hint.TLabel").pack(anchor="w")
            var = tk.StringVar()
            mapping = (
                CONTINENTAL_DISCIPLINE
                if self._is_continental_comp_idx(comp_idx)
                else DOMESTIC_DISCIPLINE
            )
            values = [mapping[k] for k in sorted(mapping)]
            cb = ttk.Combobox(cell, textvariable=var, values=values, state=state, width=9)
            cb.pack()
            self.comp_disc_vars[comp_idx] = var
            self.comp_disc_combos[comp_idx] = cb

    @staticmethod
    def _short_disc_text(disc_code):
        if disc_code == 0:
            return "-"
        if 1 <= disc_code <= 3:
            return f"{disc_code}R"
        if disc_code == 4:
            return "1Y"
        if 5 <= disc_code <= 7:
            return f"{disc_code - 4}R"
        return f"{disc_code:02X}"

    def _is_continental_comp_idx(self, comp_idx):
        return self.save.is_continental(comp_idx) if self.save else comp_idx == 3

    def _get_player_comp_disc(self, slot, comp_idx):
        return self.save.comp_discipline(slot, comp_idx, self._comp_disc_map)

    def _read_balance(self):
        return self.save.balance

    def _refresh_balance(self):
        self.balance_label.config(text=self._fmt_money(self._read_balance()))
        if hasattr(self, "club_msg"):
            self.club_msg.config(text="")

    def _refresh_transfers(self):
        sc = self.save.scalars
        if self.save.is_binary:
            self.transfer_label.config(text=(
                f"Buys: {int(sc.get('player_purchases', 0))}  •  "
                f"Sales: {int(sc.get('player_sales', 0))}  •  "
                f"Season total: {int(sc.get('transfer_pool_slots_used', 0))}"))
            return
        spent = int(sc.get("player_purchases", 0))
        got = int(sc.get("player_sales", 0))
        slots = int(sc.get("transfer_pool_slots_used", 0))
        net = got - spent
        sign = "+" if net >= 0 else "-"
        self.transfer_label.config(text=(
            f"Transfer slots used this season: {slots}\n"
            f"Spent: {self._fmt_money(spent)}  •  Collected: {self._fmt_money(got)}  •  "
            f"Net: {sign}{self._fmt_money(abs(net))}"))

    def _set_kit_panels_enabled(self, enabled):
        state = "readonly" if enabled else "disabled"
        for panel in (self.kit1, self.kit2):
            for child in panel.winfo_children():
                if isinstance(child, ttk.Combobox):
                    child.config(state=state)

    def _configure_table_columns(self):
        cw = self._mono_font.measure("0")
        px = lambda chars: chars * cw + 10
        self._active_comps = self._get_team_competitions()
        base_left = [
            ("n", "#", px(3), "center"),
            ("num", "N.", px(3), "center"),
            ("name", "Name", px(20), "w"),
            ("nat", "Nat.", px(5), "center"),
            ("skin", "Skin", px(13), "center"),
            ("role", "Role", px(5), "center"),
            ("form", "Form", px(6), "center"),
            ("health", "Health", px(13), "center"),
        ]
        disc_cols = [(f"disc_{idx}", abbr, px(4), "center") for idx, abbr in self._active_comps]
        skill_cols = [(n.lower(), n, px(2), "center") for n in SKILL_NAMES]
        tot_cols = [
            ("sum", "Sum", px(4), "center"),
            ("stars", "Stars", px(8), "w"),
        ]
        value_cols = [
            ("std", "Std.", px(7), "e"),
            ("val_act", "Act.", px(7), "e"),
        ]
        allcols = base_left + disc_cols + skill_cols + tot_cols + value_cols
        self.tree["columns"] = [c[0] for c in allcols]
        self._col_headers = {}
        self._col_widest = {}
        for cid, head, width, anchor in allcols:
            self._col_headers[cid] = head
            self.tree.heading(
                cid,
                text=head,
                anchor=anchor,
                command=lambda c=cid: self._sort_by_column(c),
            )
            self.tree.column(cid, width=width, minwidth=width, anchor=anchor, stretch=False)

    def _load_players(self):
        self._comp_disc_map = {}
        self.players = []
        if hasattr(self, "f_text"):
            self._filter_job = None
            for v, d in ((self.f_text, ""), (self.f_pos, "Any position"),
                         (self.f_status, "Any status"), (self.f_nation, "Any nation"),
                         (self.f_inform, False), (self.f_skill, "0")):
                v.set(d)
        self._current_base = None
        self._sort_col = None
        self._sort_desc = False
        self._update_heading_indicators()
        self._configure_table_columns()
        self._rebuild_comp_disc_widgets(enabled=False)
        rows, hidden = self.save.roster()
        self.players = rows
        self._fill_nation_filter()
        note = f"{self.save.format_name} squad ({len(rows)} active"
        if hidden:
            note += f", {hidden} inactive/*ERR* hidden"
        note += ")"
        self._sort_players()
        self._fill_table()
        for w in self.edit_widgets:
            w.config(state="disabled")
        self.number_spin.config(state="disabled")
        self.form_spin.config(state="disabled")
        self.inform_chk.config(state="disabled")
        self.act_preview_lbl.config(text="Act.: -")
        self.apply_btn.config(state="disabled")
        self._fit_window()
        self.edit_frame.config(text="Selected player")
        self.player_msg.config(text=f"{len(self.players)} players ({note}).")

    def _update_heading_indicators(self):
        for cid, base_text in self._col_headers.items():
            if cid == self._sort_col:
                arrow = "▼" if self._sort_desc else "▲"
                self.tree.heading(cid, text=f"{base_text} {arrow}")
            else:
                self.tree.heading(cid, text=base_text)

    def _player_sort_value(self, player_tuple, col):
        base, name, number, line_pos = player_tuple
        if col == "n":
            return line_pos
        if col == "num":
            return number
        if col == "name":
            return name.lower()
        f = self.save.player_fields(base)
        p = self.save.player_ref(base)
        role, skin = role_labels((f["position"] << 5) | f["skin"])
        price = f["price"]
        skills = f["skills"]
        if col == "nat":
            return nation_abbr(f["nation"])
        if col == "role":
            return ROLE_RANK.get(f["position"], 99)
        if col == "skin":
            return skin.lower()
        if col == "form":
            return f["form"]
        if col == "health":
            return f["health"] & HEALTH_MASK
        if col.startswith("disc_"):
            comp_idx = int(col.split("_")[1])
            return self._get_player_comp_disc(base, comp_idx)
        if col == "std":
            return calc_std_eur_k({"price": price})
        if col == "val_act":
            return calc_actual_eur_k(p)
        if col == "sum":
            return sum(skill_real(v) for v in skills)
        if col == "stars":
            return skill_rating(sum(skill_real(v) for v in skills), role, price)[0]
        skill_ids = [s.lower() for s in SKILL_NAMES]
        if col in skill_ids:
            return skill_real(skills[skill_ids.index(col)])
        return 0

    def _sort_by_column(self, col):
        if not self.players:
            return
        if self._sort_col == col:
            self._sort_desc = not self._sort_desc
        else:
            self._sort_col = col
            self._sort_desc = False
        self._apply_current_sort(preserve_selection=True)

    def _apply_current_sort(self, preserve_selection=True, keep_base=None):
        selected_base = keep_base
        if preserve_selection and selected_base is None:
            sel = self.tree.selection()
            if sel:
                selected_base = self.players[int(sel[0])][0]
        if self._sort_col is None:
            self.players.sort(key=lambda p: (p[3], p[0]))
        else:
            col = self._sort_col
            self.players.sort(
                key=lambda p: (self._player_sort_value(p, col), p[3], p[0]),
                reverse=self._sort_desc,
            )
        self._update_heading_indicators()
        self._fill_table()
        if selected_base is not None:
            for idx, pl in enumerate(self.players):
                if pl[0] == selected_base and self.tree.exists(str(idx)):
                    self.tree.selection_set(str(idx))
                    self.tree.see(str(idx))
                    break

    def _sort_players(self):
        self._apply_current_sort(preserve_selection=False)

    def _fill_table(self):
        self.tree.delete(*self.tree.get_children())
        crit = self._filter_criteria()
        shown = 0
        for i, row in enumerate(self.players):
            if crit and not player_matches(self.save.player_fields(row[0]), row[2], crit):
                continue
            self._refresh_player_row(i, insert=True)
            shown += 1
        self._autofit_columns()
        if hasattr(self, "filter_count"):
            total = len(self.players)
            self.filter_count.config(
                text=f"Showing {shown} of {total}" if shown != total else f"{total} players")

    def _autofit_columns(self):
        font = tkfont.nametofont("TkDefaultFont")
        head_font = tkfont.nametofont("TkHeadingFont")
        padding = 18
        for col_id in self.tree["columns"]:
            header_text = self._col_headers.get(col_id, "") + " ▲"
            max_w = head_font.measure(header_text)
            for item_id in self.tree.get_children():
                w = font.measure(str(self.tree.set(item_id, col_id)))
                if w > max_w:
                    max_w = w
            final_w = max_w + padding
            if col_id == "stars":
                final_w += 34
            final_w = max(final_w, self._col_widest.get(col_id, 0))
            self._col_widest[col_id] = final_w
            self.tree.column(col_id, width=final_w, minwidth=final_w, stretch=False)
        self._heat_schedule()

    def _refresh_player_row(self, i, insert=False):
        base, name, number, line_pos = self.players[i]
        disc_values = tuple(
            self._short_disc_text(self._get_player_comp_disc(base, idx))
            for idx, _ in self._active_comps
        )
        f = self.save.player_fields(base)
        role, skin = role_labels((f["position"] << 5) | f["skin"])
        health = health_label(f["health"])
        skills = f["skills"]
        price = f["price"]
        form_val = f["form"]
        inform_star = "*" if f["inform"] else ""
        act_val = format_actual_eur_value(self.save.player_ref(base))
        form_str = f"{form_val:+d}{inform_star}" if form_val != 0 else f"0{inform_star}"
        skill_sum = sum(skill_real(v) for v in skills)
        _, stars = skill_rating(skill_sum, role, price)
        values = (
            (line_pos, number, name, nation_abbr(f["nation"]), skin, role, form_str, health)
            + disc_values
            + tuple(f"{skill_real(v)}{'*' if skill_flag(v) else ''}" for v in skills)
            + (skill_sum, stars, plain_money(value_label(price)), plain_money(act_val))
        )
        tags = ["odd" if len(self.tree.get_children()) % 2 else "even"]
        if f["health"] != 0:
            tags.append("injured")
        if insert:
            self.tree.insert("", "end", iid=str(i), values=values, tags=tuple(tags))
        elif self.tree.exists(str(i)):
            cur_tags = [t for t in self.tree.item(str(i), "tags") if t in ("even", "odd")]
            if f["health"] != 0:
                cur_tags.append("injured")
            self.tree.item(str(i), values=values, tags=tuple(cur_tags))
            self._autofit_columns()

    def _update_live_act_preview(self):
        if self.save is None:
            return
        cur_price = 0
        flags = 0x01 if self.inform_var.get() else 0x00
        if self._current_base is not None:
            ref = self.save.player_ref(self._current_base)
            cur_price = int(ref.get("price", 0))
            flags = (int(ref.get("flags", 0)) & ~0x01) | flags
        try:
            price = resolve_price(self.value_var.get(), cur_price)
        except ValueError:
            price = 0
        try:
            form_val = max(-102, min(100, int(self.form_var.get())))
        except ValueError:
            form_val = 0
        preview = format_actual_eur_value({"price": price, "form": form_val, "flags": flags}).strip()
        self.act_preview_lbl.config(text=f"Act.: {preview}")

    def _on_player_select(self, _event=None):
        self.tree.sync_frozen()
        self._heat_schedule()
        sel = self.tree.selection()
        if not sel or self.save is None:
            return
        idx = int(sel[0])
        base, player_name = self.players[idx][0], self.players[idx][1]
        self.edit_frame.config(text=f"Selected player: {player_name}")
        f = self.save.player_fields(base)
        role, skin = role_labels((f["position"] << 5) | f["skin"])
        self.number_var.set(str(f["number"]))
        self.role_var.set(role)
        self.skin_var.set(skin if skin in SKINS.values() else "")
        self.health_var.set(health_label(f["health"]))
        dom_cards = f["cards"]
        cont_inj = f["injury"]
        self.value_var.set(value_label(f["price"]))
        self.nation_var.set(nation_label(f["nation"]))
        self.form_var.set(str(f["form"]))
        self.inform_var.set(f["inform"])
        skills = f["skills"]
        for comp_idx, var in self.comp_disc_vars.items():
            if self._is_continental_comp_idx(comp_idx):
                var.set(CONTINENTAL_DISCIPLINE.get(cont_inj, f"{cont_inj:02X} (unknown)"))
            else:
                val = self._comp_disc_map.get((base, comp_idx), dom_cards if comp_idx == 0 else 0)
                var.set(DOMESTIC_DISCIPLINE.get(val, f"{val:02X} (unknown)"))
        for cb in self.comp_disc_combos.values():
            cb.config(state="readonly")
        for n, v in zip(SKILL_NAMES, skills):
            self.skill_vars[n].set(str(skill_real(v)))
        for w in self.edit_widgets:
            w.config(state="readonly")
        self.number_spin.config(state="normal")
        self.form_spin.config(state="normal")
        self.inform_chk.config(state="normal")
        self.apply_btn.config(state="normal")
        if base != self._current_base:
            self.player_msg.config(text="")
        self._current_base = base
        self._update_live_act_preview()

    def apply_player(self):
        sel = self.tree.selection()
        if not sel or self.save is None:
            return
        i = int(sel[0])
        base, name = self.players[i][0], self.players[i][1]
        role_names = [POSITIONS[k] for k in sorted(POSITIONS)]
        skin_by_label = {v: k for k, v in SKINS.items()}
        health_by_label = {health_label(k): k for k in HEALTH}
        dom_by_label = {v: k for k, v in DOMESTIC_DISCIPLINE.items()}
        cont_by_label = {v: k for k, v in CONTINENTAL_DISCIPLINE.items()}
        nation_by_label = {nation_label(c): c for c in NATIONS}
        cur = self.save.player_fields(base)
        try:
            num_val = int(self.number_var.get())
            if not (1 <= num_val <= self.save.MAX_SHIRT_NUMBER):
                raise ValueError("shirt number out of range")
        except ValueError:
            messagebox.showerror(
                "Invalid shirt number",
                f"Shirt # must be a number between 1 and {self.save.MAX_SHIRT_NUMBER}.")
            return
        used_nums = {}
        for p_slot, p_name, _p_num, _p_pos in self.players:
            if p_slot == base:
                continue
            other_num = self.save.player_fields(p_slot)["number"]
            if other_num == self.save.NO_SHIRT_NUMBER:
                continue
            used_nums.setdefault(other_num, p_name)
        if num_val in used_nums:
            free_num = next((n for n in range(1, self.save.MAX_SHIRT_NUMBER + 1)
                             if n not in used_nums and n != num_val), "?")
            messagebox.showerror(
                "Duplicate shirt number",
                f"Shirt #{num_val} is already used by {used_nums[num_val]}.\n\n"
                f"Choose another number (e.g. #{free_num}).",
            )
            return
        try:
            pos = role_names.index(self.role_var.get())
            skin = skin_by_label[self.skin_var.get()]
            health = health_by_label[self.health_var.get()]
            dom_cards = None
            cont_inj = None
            for comp_idx, var in self.comp_disc_vars.items():
                txt = var.get()
                if self._is_continental_comp_idx(comp_idx):
                    if txt in cont_by_label:
                        cont_inj = cont_by_label[txt]
                    elif not txt.endswith("(unknown)"):
                        raise ValueError(txt)
                else:
                    if txt in dom_by_label:
                        val = dom_by_label[txt]
                        self._comp_disc_map[(base, comp_idx)] = val
                        if dom_cards is None or val > dom_cards:
                            dom_cards = val
                    elif not txt.endswith("(unknown)"):
                        raise ValueError(txt)
            value_text_sel = self.value_var.get()
            if value_text_sel == "unknown":
                value = cur["price"]
            else:
                value = resolve_price(value_text_sel, cur["price"])
            nation_text = self.nation_var.get()
            if nation_text in nation_by_label:
                nation = nation_by_label[nation_text]
            elif nation_text.startswith("Unknown"):
                nation = None
            else:
                raise ValueError(nation_text)
            skills = [int(self.skill_vars[n].get()) for n in SKILL_NAMES]
            if not all(0 <= v <= 7 for v in skills):
                raise ValueError("skill out of range")
            form_val = int(self.form_var.get())
            if not (-102 <= form_val <= 100):
                raise ValueError("form out of range")
            inform = bool(self.inform_var.get())
        except (ValueError, KeyError):
            messagebox.showerror("Error", "Fill in all the player's fields (Form: -102..100).")
            return
        with self.save.edit():
            self.save.apply_player(
                base, position=pos, skin=skin, health=health, price=value, skills=skills,
                form=form_val, inform=inform, nation=nation, cards=dom_cards, injury=cont_inj,
                shirt_number=num_val,
            )
        self.players = self.save.roster()[0]
        self._sync_dirty()
        self._apply_current_sort(preserve_selection=True, keep_base=base)
        note = ""
        if form_val != cur["form"] or cards_or_injury_changed(cur, dom_cards, cont_inj):
            note = "  (the game resets form, cards and injuries when a new season starts)"
        self.player_msg.config(text=f"{name}: changes applied (not saved yet).{note}")

    def set_all_fit(self):
        if not self._has_file() or not self.players:
            return
        with self.save.edit():
            healed = self.save.set_all_fit([p[0] for p in self.players])
        if healed == 0:
            self.player_msg.config(text="All players are already fit.")
            return
        self._sync_dirty()
        self._apply_current_sort(preserve_selection=True)
        if self.tree.selection():
            self._on_player_select()
        self.player_msg.config(text=f"{healed} player(s) set to Fit (not saved yet).")

    def remove_all_cards(self):
        if not self._has_file() or not self.players:
            return
        had_map_cards = any(v != 0 for v in self._comp_disc_map.values())
        self._comp_disc_map.clear()
        with self.save.edit():
            cleared = self.save.clear_cards([p[0] for p in self.players])
            if cleared == 0 and had_map_cards:
                self.save.mark_players_dirty()
        if cleared == 0 and not had_map_cards:
            self.player_msg.config(text="All players are already clean.")
            return
        self._sync_dirty()
        self._apply_current_sort(preserve_selection=True)
        if self.tree.selection():
            self._on_player_select()
        msg = (
            f"{cleared} player(s) cleared of cards/bans (not saved yet)."
            if cleared > 0
            else "All players cleared of cards/bans (not saved yet)."
        )
        self.player_msg.config(text=msg)

    def fix_duplicate_numbers(self):
        if not self._has_file() or not self.players:
            return
        sel = self.tree.selection()
        keep = self.players[int(sel[0])][0] if sel else None
        with self.save.edit():
            fixed = self.save.fix_duplicate_numbers([p[0] for p in self.players])
        if fixed == 0:
            self.player_msg.config(text="No duplicate shirt numbers to fix.")
            return
        self.players = self.save.roster()[0]
        self._sync_dirty()
        self._apply_current_sort(preserve_selection=True, keep_base=keep)
        if self.tree.selection():
            self._on_player_select()
        self.player_msg.config(
            text=f"Reassigned duplicate shirt numbers for {fixed} player(s) (not saved yet)."
        )

    def open_file(self):
        path = filedialog.askopenfilename(
            title="Select a .car file",
            initialdir=start_dir(self.settings),
            filetypes=[("SWOS Career", "*.car *.CAR *.Car *.cAR"), ("All files", "*.*")],
        )
        if not path:
            return
        if os.path.splitext(path)[1].lower() != ".car":
            if not messagebox.askyesno(
                "Non-standard extension",
                f"The selected file is not a .car file:\n\n{path}\n\nContinue anyway?",
            ):
                return
        if not self._confirm_discard():
            return
        self._load_from_path(path)

    def open_path(self, path):
        path = os.path.abspath(path)
        if not os.path.isfile(path):
            messagebox.showerror("Error", f"File not found:\n{path}")
            return
        if not self._confirm_discard():
            return
        self._load_from_path(path)

    def _on_drop(self, event):
        files = parse_dropped_files(event.data)
        if files:
            self.open_path(files[0])

    def _enable_drop(self):
        try:
            from tkinterdnd2 import DND_FILES, TkinterDnD
            TkinterDnD._require(self)
            self.drop_target_register(DND_FILES)
            self.dnd_bind("<<Drop>>", self._on_drop)
            self._drop_ok = True
        except Exception:
            self._drop_ok = False

    def _fill_recent_menu(self):
        self.recent_menu.delete(0, "end")
        recent = [p for p in self.settings.get("recent", []) if os.path.isfile(p)]
        if not recent:
            self.recent_menu.add_command(label="(none yet)", state="disabled")
        for p in recent:
            self.recent_menu.add_command(label=p, command=lambda p=p: self.open_path(p))

    def reload_file(self):
        if not self.file_path or not os.path.exists(self.file_path):
            return
        if not self._confirm_discard():
            return
        self._load_from_path(self.file_path)
        self.tree.yview_moveto(0.0)

    def _confirm_discard(self):
        if not self._dirty:
            return True
        return messagebox.askyesno(
            "Unsaved changes",
            "You have unsaved changes that will be lost.\n\nContinue?",
            icon="warning",
        )

    def _load_from_path(self, path):
        try:
            save = CarSave.load(path)
        except SaveError as e:
            messagebox.showerror("Error", str(e))
            return
        if not save.schema_ok and not messagebox.askyesno(
            "Unknown save version",
            f"This save has schema_version {save.schema_version}; this editor was written "
            f"for {SUPPORTED_SCHEMA}.\n\nField names may have changed, so edits could be "
            "lost or wrong.\n\nOpen it anyway?",
            icon="warning",
        ):
            return
        k1, k2 = save.kits()
        self.kit1.restrict(not save.supports_variants)
        self.kit2.restrict(not save.supports_variants)
        self.save = save
        remember_file(self.settings, path)
        save_settings(self.settings)
        self.file_path = path
        self._file_size = save.size
        self._team_text = save.team_name
        self.kit1.set_values(k1)
        self.kit2.set_values(k2)
        self._enable_loaded_ui()
        self._finish_load()

    def _finish_load(self):
        self.title_label.config(text=self._team_text or "")
        self._set_dirty(False)
        self._update_undo_buttons()
        self.notebook.select(0)
        self.tree.yview_moveto(0.0)

    def _enable_loaded_ui(self):
        self._set_kit_panels_enabled(True)
        self.balance_combo.config(state="normal")
        for btn in (self.save_btn, self.save_as_btn, self.reload_btn,
                    self.balance_btn, self.transfer_btn, self.swap_kits_btn,
                    self.all_fit_btn, self.clear_cards_btn, self.fix_nums_btn):
            btn.config(state="normal")
        self._refresh_balance()
        self._refresh_transfers()
        self._load_players()

    def _has_file(self):
        return self.save is not None

    def _text_focus_ok(self):
        return not isinstance(self.focus_get(), (tk.Entry, tk.Spinbox))

    def _kits_changed(self):
        if self.save is None:
            return
        if not self._commit_kits():
            return
        self._sync_dirty()

    def _sync_dirty(self):
        self._set_dirty(self.save is not None and self.save.is_modified())
        self._update_undo_buttons()

    def _update_undo_buttons(self):
        have = self.save is not None
        self.undo_btn.config(state="normal" if have and self.save.can_undo() else "disabled")
        self.redo_btn.config(state="normal" if have and self.save.can_redo() else "disabled")

    def undo(self):
        if self.save is not None and self.save.undo():
            self._refresh_all("Undone.")

    def redo(self):
        if self.save is not None and self.save.redo():
            self._refresh_all("Redone.")

    def _refresh_all(self, message=""):
        sel = self.tree.selection()
        keep = self.players[int(sel[0])][0] if sel else None
        self._comp_disc_map = {}
        k1, k2 = self.save.kits()
        self.kit1.set_values(k1)
        self.kit2.set_values(k2)
        self._refresh_balance()
        self._refresh_transfers()
        rows, _hidden = self.save.roster()
        self.players = rows
        self._apply_current_sort(preserve_selection=False)
        if keep is not None:
            for idx, pl in enumerate(self.players):
                if pl[0] == keep and self.tree.exists(str(idx)):
                    self.tree.selection_set(str(idx))
                    self.tree.see(str(idx))
                    self._on_player_select()
                    break
        self._sync_dirty()
        if message:
            self.player_msg.config(text=message)

    def _set_dirty(self, flag):
        self._dirty = bool(flag)
        self._update_status()

    def _show_origin(self):
        if self.save is None:
            self.origin_label.config(text="", padx=0, bg=SIDEBAR_BG)
            return
        bg, fg = "#403E3C", "#FFFCF0"
        self.origin_label.config(text=f"  {self.save.origin}  ", bg=bg, fg=fg, padx=8)

    def _update_status(self):
        self.title(APP_TITLE + (" *" if self._dirty else ""))
        if not self.file_path:
            self.dirty_label.config(text="")
            return
        self._show_origin()
        text = (
            f"File: {os.path.basename(self.file_path)}   ·   "
            f"Version: {self.save.origin} ({self.save.format_name}, {self._file_size:,} bytes)   ·   "
            f"Team: {self._team_text or '(unreadable name)'}"
        )
        if self.save.origin == "SWOS '96/97":
            text += "   ·   no .DB beside it, so not SWOS 2020"
        self.status.config(text=text)
        self.dirty_label.config(text="● Unsaved changes" if self._dirty else "")

    def _on_close(self):
        if self._dirty:
            answer = messagebox.askyesnocancel(
                "Unsaved changes", "Save changes before exiting?", icon="warning"
            )
            if answer is None:
                return
            if answer:
                self.save_file()
                if self._dirty:
                    return
        self.destroy()

    def _commit_kits(self):
        try:
            k1 = self.kit1.get_values()
            k2 = self.kit2.get_values()
        except (KeyError, ValueError):
            messagebox.showerror("Error", "Fill in all the kit fields.")
            return False
        with self.save.edit():
            self.save.set_kits(k1, k2)
        return True

    def swap_kits(self):
        if not self._has_file():
            return
        try:
            k1 = self.kit1.get_values()
            k2 = self.kit2.get_values()
        except (KeyError, ValueError):
            return
        with self.save.edit():
            self.save.set_kits(k2, k1)
        self.kit1.set_values(k2)
        self.kit2.set_values(k1)
        self._sync_dirty()

    def _write_to(self, path):
        try:
            self.save.write(path)
        except SaveError as e:
            messagebox.showerror("Error", str(e))
            return False
        self._file_size = self.save.size
        return True

    def _confirm_save(self, target):
        if self.save is None:
            return False
        items, raw = self.save.describe_changes()
        warns = self.save.warnings() + self.save.missing_fields()
        win = tk.Toplevel(self)
        win.title("Save: what will change")
        win.transient(self)
        win.configure(bg=APP_BG)
        ttk.Label(win, text=f"Writing to {target}", style="Subtitle.TLabel",
                  padding=(14, 12, 14, 4)).pack(anchor="w")
        frame = ttk.Frame(win, padding=(14, 0, 14, 0))
        frame.pack(fill="both", expand=True)
        text = tk.Text(frame, width=100, height=22, wrap="word", bg=FIELD_BG, fg=FIELD_FG,
                       relief="flat", highlightthickness=1, highlightbackground=BORDER)
        sb = ttk.Scrollbar(frame, orient="vertical", command=text.yview)
        text.config(yscrollcommand=sb.set)
        text.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        heading = self._mono_font.copy()
        heading.configure(weight="bold")
        text.config(font=self._mono_font)
        text._fonts = (heading,)
        text.tag_configure("h", font=heading, spacing1=8)
        text.tag_configure("w", foreground=DANGER_FG)
        if not items:
            text.insert("end", "No editable field changed.\n")
        group = None
        for g_name, line in items:
            if g_name != group:
                text.insert("end", g_name + "\n", "h")
                group = g_name
            text.insert("end", "  " + line + "\n")
        text.insert("end", f"\n{raw} field(s) change in the file in total (some are mirrored copies "
                           "of the same value).\n")
        if any(g_name == "Players" for g_name, _ in items):
            text.insert("end", "Form, cards and injuries are reset by the game when a new season "
                               "starts.\n")
        if warns:
            text.insert("end", "\nWarnings\n", "h")
            for w in warns:
                text.insert("end", "  ! " + w + "\n", "w")
        text.config(state="disabled")
        ok = {"v": False}
        row = ttk.Frame(win, padding=14)
        row.pack(fill="x")

        def done(v):
            ok["v"] = v
            win.destroy()

        ttk.Button(row, text="Cancel", command=lambda: done(False)).pack(side="right")
        save_btn = ttk.Button(row, text="Save", style="Save.TButton", command=lambda: done(True))
        save_btn.pack(side="right", padx=(0, 8))
        win.bind("<Escape>", lambda _e: done(False))
        win.protocol("WM_DELETE_WINDOW", lambda: done(False))
        win.grab_set()
        save_btn.focus_set()
        self.wait_window(win)
        return ok["v"]

    def save_file(self):
        if not self._has_file():
            return
        if not self._confirm_save(self.file_path):
            return
        n = len(self.save.changes())
        if not self._write_to(self.file_path):
            return
        self._set_dirty(False)
        msg = f"All changes saved in:\n{self.file_path}\n\n{n} field(s) changed."
        bak = os.path.splitext(self.file_path)[0] + ".bak"
        if os.path.exists(bak):
            msg += f"\n\nCopy of the original: {os.path.basename(bak)} (earlier versions: .prev1.bak ...)"
        messagebox.showinfo("Saved", msg)

    def save_file_as(self):
        if not self._has_file():
            return
        path = filedialog.asksaveasfilename(
            title="Save as",
            initialdir=os.path.dirname(self.file_path),
            initialfile=os.path.basename(self.file_path),
            defaultextension=".car",
            filetypes=[("SWOS Career", "*.car *.CAR *.Car *.cAR"), ("All files", "*.*")],
        )
        if not path:
            return
        if not self._confirm_save(path):
            return
        if not self._write_to(path):
            return
        self.file_path = path
        remember_file(self.settings, path)
        save_settings(self.settings)
        self._set_dirty(False)
        messagebox.showinfo("Saved", f"All changes saved in:\n{path}")

    def set_balance(self):
        if not self._has_file():
            return
        raw_text = re.sub(r"[^0-9-]", "", self.balance_var.get())
        try:
            target = int(raw_text)
        except ValueError:
            messagebox.showerror("Invalid amount", "Enter a bank balance as a whole number.")
            return
        if target > BALANCE_MAX:
            if not messagebox.askyesno(
                "Above the game's limit",
                f"{target:,} is more than the game allows: it caps the bank balance at "
                f"{BALANCE_MAX:,}.\n\nSet it to {BALANCE_MAX:,} instead?",
                icon="warning",
            ):
                return
            target = BALANCE_MAX
        if target < 0:
            messagebox.showerror("Invalid amount", "The balance cannot be negative.")
            return
        with self.save.edit():
            self.save.set_balance(target)
        self.balance_var.set(self._fmt_money(target))
        self._refresh_balance()
        self._sync_dirty()
        self.club_msg.config(text=f"Bank balance set to {self._fmt_money(target)} (not saved yet).")

    def reset_transfer_counters(self):
        if not self._has_file():
            return
        with self.save.edit():
            self.save.reset_transfer_counters()
        self._refresh_transfers()
        self._sync_dirty()

def _hide_own_console():
    try:
        kernel32 = ctypes.windll.kernel32
        hwnd = kernel32.GetConsoleWindow()
        if not hwnd:
            return
        pids = (ctypes.c_uint * 8)()
        attached = kernel32.GetConsoleProcessList(pids, 8)
        if 0 < attached <= 2:
            ctypes.windll.user32.ShowWindow(hwnd, 0)
    except Exception:
        pass

def enable_hidpi():
    if sys.platform != "win32":
        return
    _hide_own_console()
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass

def main():
    enable_hidpi()
    SwosEditor().mainloop()


if __name__ == "__main__":
    main()
