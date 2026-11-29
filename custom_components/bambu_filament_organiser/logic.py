"""Pure logic without Home Assistant imports, so it can be unit tested on its own."""

from __future__ import annotations

import math
import re
import unicodedata
from typing import Any

from .const import BRANDS, COLOR_MATCH, DEFAULT_TARES, EXT, GENERIC_TARE, UNASSIGNED

# ---------------------------------------------------------------- numbers / colours


def num(value: Any) -> float | None:
    """Float or None for anything that is not a finite number."""
    try:
        out = float(value)
    except (TypeError, ValueError):
        return None
    return out if math.isfinite(out) else None


def extra_colors(value: Any, limit: int = 2) -> str:
    """Extra colours of a dual, tri-colour or gradient spool as '#RRGGBB,#RRGGBB' (from a list or a comma separated text)."""
    items = value if isinstance(value, (list, tuple)) else re.split(r"[,;\s]+", str(value or ""))
    out = [c for c in (hex_color(x) for x in items) if c]
    return ",".join(out[:limit])


def hex_color(value: Any) -> str | None:
    """'#RRGGBB' from '#RRGGBBAA', 'RRGGBB' and similar, else None."""
    if not isinstance(value, str):
        return None
    v = value.strip().lstrip("#")
    if len(v) >= 6 and re.fullmatch(r"[0-9a-fA-F]{6,8}", v):
        return "#" + v[:6].upper()
    return None


def _rgb(h: str) -> tuple[int, int, int]:
    h = h.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def color_distance(a: Any, b: Any) -> float:
    """Weighted RGB distance (same formula as the web app). 999 when a colour is unknown."""
    ha, hb = hex_color(a), hex_color(b)
    if not ha or not hb:
        return 999.0
    x, y = _rgb(ha), _rgb(hb)
    return math.sqrt((x[0] - y[0]) ** 2 * 0.3 + (x[1] - y[1]) ** 2 * 0.59 + (x[2] - y[2]) ** 2 * 0.11)


def mat_base(material: Any) -> str:
    """'PLA Matte' -> 'PLA', 'PETG-CF' -> 'PETG', 'PLA+' -> 'PLA'."""
    return re.split(r"[\s+\-]", str(material or "").upper().strip())[0] if material else ""


def deacc(value: Any) -> str:
    """Upper case without diacritics."""
    text = unicodedata.normalize("NFD", str(value or ""))
    return "".join(c for c in text if unicodedata.category(c) != "Mn").upper()


def code_key(value: Any) -> str:
    return re.sub(r"[^A-Z0-9]", "", deacc(value))


# ---------------------------------------------------------------- slots


def slot_from_weight_key(key: str) -> str | None:
    """Slot id from a key of the print_weight attributes of the Bambu Lab integration.

    'AMS 1 Tray 3' -> '3', 'AMS 2 Tray 1' -> '2-1', 'External Spool' -> 'ext',
    'External Spool 2' -> 'ext2', 'AMS HT 1' -> 'ht1'. Other keys return None.
    """
    k = str(key).strip()
    low = k.lower()
    if low.startswith("external spool"):
        return EXT + ("2" if low.rstrip().endswith("2") else "")
    m = re.fullmatch(r"ams\s+ht\s+(\d+)", low)
    if m:
        return f"ht{m.group(1)}"
    m = re.fullmatch(r"ams\s+(\d+)\s+tray\s+(\d+)", low)
    if m:
        return slot_id(int(m.group(1)), int(m.group(2)))
    return None


def slot_id(ams_number: int, tray_number: int) -> str:
    """1-based AMS and tray numbers to a slot id. AMS 1 uses plain '1'..'4'."""
    return str(tray_number) if ams_number == 1 else f"{ams_number}-{tray_number}"


def slot_from_unit(ams: Any, tray: Any, slots: Any = None, rack: int | None = None) -> str | None:
    """Slot id from a 0-based unit and tray as ha-bambulab reports them (active tray, AMS mapping).

    Units 0-3 are the AMS units, 128-135 the AMS HT units, 255 the external spool and 254 the
    second external spool of printers with two nozzles (on single nozzle printers 254 is the only
    external spool). Any other unit is a rack AMS (AMS 3H, AMS 3P); it gets the AMS number `rack`.
    """
    ams, tray = num(ams), num(tray)
    if ams is None:
        return None
    ams = int(ams)
    if ams == 255:
        return EXT
    if ams == 254:
        return EXT + "2" if slots is not None and EXT + "2" in slots else EXT
    if 128 <= ams < 136:
        return f"ht{ams - 127}"
    if tray is None or tray < 0 or tray > 30:
        return None
    if 0 <= ams < 4:
        return slot_id(ams + 1, int(tray) + 1)
    return slot_id(rack, int(tray) + 1) if rack else None


def slot_from_mapping(entry: Any, slots: Any = None, rack: int | None = None) -> str | None:
    """Slot id from one ams_mapping entry (dict {'ams':0,'tray':2} or a flat slot index).

    Flat indexes: 0-15 = AMS unit * 4 + tray, 16-23 = AMS HT units, 247-253 = rack AMS slots
    reported as 255 - tray (H3C, P3C), 254/255 = external spools.
    """
    if isinstance(entry, dict):
        return slot_from_unit(entry.get("ams"), entry.get("tray"), slots, rack)
    value = num(entry)
    if value is None or value < 0:
        return None
    value = int(value)
    if value in (254, 255):
        return slot_from_unit(value, 0, slots, rack)
    if 247 <= value <= 253:
        return slot_id(rack, 255 - value + 1) if rack else None
    if 16 <= value < 24:
        return f"ht{value - 15}"
    if value >= 24:
        return None
    return slot_id(value // 4 + 1, value % 4 + 1)


def weights_by_slot(attributes: dict | None) -> dict[str, float]:
    """Grams per slot from the print_weight attributes."""
    out: dict[str, float] = {}
    for key, value in (attributes or {}).items():
        grams = num(value)
        if grams is None or grams <= 0:
            continue
        slot = slot_from_weight_key(key)
        if slot is None:
            continue
        out[slot] = out.get(slot, 0.0) + grams
    return out


def split_print(
    total: float | None,
    breakdown: dict[str, float],
    mapping: list | None,
    active_slots: list[str] | None,
    factor: float,
    slots: Any = None,
    rack: int | None = None,
) -> dict[str, float]:
    """Decide how many grams each slot used.

    1. per slot breakdown from the slicer (print_weight attributes),
    2. the only slot named in ams_mapping,
    3. the only slot that was active during the print,
    4. otherwise everything goes to 'unassigned'.
    """
    if breakdown:
        return {s: round(g * factor, 2) for s, g in breakdown.items() if g * factor > 0}
    total = num(total) or 0.0
    if total <= 0:
        return {}
    used = {s for s in (slot_from_mapping(m, slots, rack) for m in (mapping or [])) if s}
    if len(used) == 1:
        return {used.pop(): round(total * factor, 2)}
    active = {s for s in (active_slots or []) if s}
    if len(active) == 1:
        return {active.pop(): round(total * factor, 2)}
    return {UNASSIGNED: round(total * factor, 2)}


def split_by_swaps(grams: float, swaps: list[dict], end_spool: str | None) -> list[tuple[str | None, float]]:
    """Split one slot's grams between spools that were swapped during the print.

    swaps: [{'progress': 40, 'old': id, 'new': id}, ...] in time order. Grams are
    shared in proportion to print progress, the slicer weight is spread evenly.
    """
    if not swaps:
        return [(end_spool, grams)]
    parts: list[tuple[str | None, float]] = []
    last = 0.0
    for sw in sorted(swaps, key=lambda s: num(s.get("progress")) or 0):
        p = max(last, min(100.0, num(sw.get("progress")) or 0.0))
        if p > last:
            parts.append((sw.get("old"), grams * (p - last) / 100))
        last = p
    if last < 100:
        parts.append((end_spool, grams * (100 - last) / 100))
    merged: dict[Any, float] = {}
    for sp, g in parts:
        merged[sp] = merged.get(sp, 0.0) + g
    return [(sp, round(g, 2)) for sp, g in merged.items() if g > 0]


# ---------------------------------------------------------------- spools


def is_active(spool: dict) -> bool:
    return not spool.get("archived") and not spool.get("empty")


def line_key(spool: dict) -> str:
    """Same material, colour name and finish = the same filament line (colour group)."""
    return "|".join([deacc(spool.get("material")), deacc(spool.get("color_name")).strip(), spool.get("finish") or ""])


CODE_LETTER = {
    "PLA": "A", "PETG": "G", "ABS": "B", "ASA": "S", "TPU": "T", "PA": "N", "PC": "C", "PVA": "V",
    # technical and support materials
    "PA6": "N6", "PA11": "N11", "PA12": "N12", "PAHT": "NH", "NYLON": "N", "PET": "E", "PCTG": "L", "PPA": "Q",
    "PPS": "F", "PP": "Y", "POM": "M", "PEEK": "K", "PEKK": "J", "PEI": "I", "HIPS": "H", "BVOH": "O",
}
FIN_LETTER = {"silk": "S", "matte": "M", "wood": "W", "marble": "R", "galaxy": "G", "rainbow": "D", "neon": "N", "clear": "C"}
MAT_FINISH = {"PLA WOOD": "wood", "PLA MARBLE": "marble", "PLA SILK": "silk", "PLA MATTE": "matte"}
_SHADE = re.compile(r"^(TMAVO|SVETLO|TMAVA|SVETLA|TMAVY|SVETLY|DARK|LIGHT|DUNKEL|HELL)\s*(.*)$")
_FIN_WORDS = re.compile(
    r"\b(GALAXY|MARBLE|MATNA|MATNY|MATTE|MATT|SILK|LESKLA|LESKLY|NEON|RAINBOW)\b"
)


def code_prefix(material: Any, finish: Any, mats: dict[str, str] | None = None) -> str:
    """First part of the spool code: material letter and variant, e.g. A, AP (PLA+), NK (PA-CF).

    Materials of your own use the prefix set for them.
    """
    own = own_material_prefix(material, mats)
    if own:
        return own
    u = str(material or "").upper()
    if "+" in u:
        variant = "P"
    elif "CF" in u:
        variant = "K"
    elif re.search(r"\bGF\b", u):
        variant = "F"
    elif re.search(r"\bHF\b", u):
        variant = "H"
    elif mat_base(u) == "PC" and re.search(r"-ABS\b", u):
        variant = "B"
    else:
        variant = FIN_LETTER.get(finish or "") or FIN_LETTER.get(MAT_FINISH.get(u.strip(), ""), "")
    return CODE_LETTER.get(mat_base(material), "X") + variant


def own_material_prefix(material: Any, mats: dict[str, str] | None) -> str:
    low = str(material or "").strip().lower()
    if not low:
        return ""
    for name, prefix in (mats or {}).items():
        if name.lower() == low and prefix:
            return str(prefix)
    return ""


def builtin_prefixes() -> set[str]:
    """Code prefixes the built-in materials use, also with a finish letter (AG = PLA galaxy)."""
    from .const import MATERIALS

    out = {code_prefix(m, "") for m in MATERIALS}
    out |= {letter + v for letter in set(CODE_LETTER.values()) for v in [*FIN_LETTER.values(), "P", "K", "F", "H", "B"]}
    return out | set(CODE_LETTER.values()) | {"X"}


def material_prefix_auto(name: Any, taken: set[str]) -> str:
    """Prefix for a material of your own: first letters of the name, made unique."""
    key = code_key(name)
    if not re.search(r"[A-Z]", key):
        key = "M" + key
    for cand in (key[:3], key[:4], key[:2]):
        if cand and cand not in taken:
            return cand
    for n in range(2, 100):
        cand = f"{key[:3 if n < 10 else 2]}{n}"
        if cand not in taken:
            return cand
    return key[:4]


# colour words of scripts without Latin letters, so their spool codes get letters too
_CJK_COLORS = [
    ("ターコイズ", "Turquoise"), ("オレンジ", "Orange"), ("ピンク", "Pink"), ("グレー", "Grey"), ("ブラック", "Black"),
    ("ホワイト", "White"), ("レッド", "Red"), ("ブルー", "Blue"), ("グリーン", "Green"), ("イエロー", "Yellow"),
    ("パープル", "Purple"), ("ブラウン", "Brown"), ("ゴールド", "Gold"), ("シルバー", "Silver"), ("ベージュ", "Beige"),
    ("透明", "Clear"), ("クリア", "Clear"), ("咖啡", "Brown"), ("米色", "Beige"),
    ("白", "White"), ("黑", "Black"), ("黒", "Black"), ("灰", "Grey"), ("红", "Red"), ("紅", "Red"), ("赤", "Red"),
    ("橙", "Orange"), ("黄", "Yellow"), ("黃", "Yellow"), ("绿", "Green"), ("綠", "Green"), ("緑", "Green"),
    ("蓝", "Blue"), ("藍", "Blue"), ("青", "Blue"), ("紫", "Purple"), ("粉", "Pink"), ("棕", "Brown"), ("茶", "Brown"),
    ("褐", "Brown"), ("金", "Gold"), ("银", "Silver"), ("銀", "Silver"),
]
_CJK_SHADE = [("浅", "Light"), ("淡", "Light"), ("明るい", "Light"), ("ライト", "Light"), ("薄", "Light"),
              ("深", "Dark"), ("暗", "Dark"), ("ダーク", "Dark"), ("濃", "Dark")]


def _latin_color(name: Any) -> str:
    """English colour name for a name written without Latin letters (Russian, Chinese, Japanese)."""
    text = str(name or "").strip()
    low = text.lower()
    en = _COLOR_NAMES["en"]
    for names in _COLOR_NAMES.values():
        for i, word in enumerate(names[:12]):
            if low == word.lower():
                return en[i]
        light = names[12].lower()
        if low.startswith(light):
            rest = low[len(light):].strip()
            for i, word in enumerate(names[:12]):
                if rest == word.lower():
                    return f"Light {en[i]}"
    shade = next((v for k, v in _CJK_SHADE if text.startswith(k)), "")
    base = next((v for k, v in _CJK_COLORS if k in text), "")
    return f"{shade} {base}".strip() if base else ""


def color_abbr(name: Any) -> str:
    if not re.search(r"[A-Z]", deacc(name)):
        name = _latin_color(name) or name
    t = re.sub(r"[^A-Z ]", "", deacc(name))
    t = re.sub(r"\s+", " ", _FIN_WORDS.sub("", t)).strip()
    m = _SHADE.match(t)
    if m and m.group(2):
        return m.group(1)[0] + m.group(2).replace(" ", "")[:2]
    return (t.replace(" ", "") + "XXX")[:3]


def code_base(code: Any) -> str:
    return re.sub(r"-\d+$", "", str(code or ""))


def is_auto_code(code: Any, spool: dict, abbr: str, mats: dict[str, str] | None = None) -> bool:
    """True when the code is the one made automatically for this spool and brand abbreviation.

    'A-ORA' (no brand), 'A-ORA2-ALZ' or 'A-ORA-ALZ-2' are automatic, 'MOJA-ORANZ' is hand made.
    """
    core = code_prefix(spool.get("material"), spool.get("finish"), mats) + "-" + color_abbr(spool.get("color_name"))
    tail = f"-{abbr}" if abbr else ""
    return bool(re.fullmatch(re.escape(core) + r"\d*" + re.escape(tail), code_base(code), re.I))


_BRANDS_LOWER = {name.lower(): abbr for name, (abbr, _tare) in BRANDS.items()}


def auto_abbr(brand: Any) -> str:
    """Abbreviation for a brand that is not in the list: initials of several words, else 3 letters."""
    words = re.findall(r"[A-Z0-9]+", deacc(brand))
    if not words:
        return ""
    if len(words) == 1:
        return words[0][:3]
    return "".join(w[0] for w in words)[:3]


def brand_abbr(brand: Any, custom: dict[str, str] | None = None) -> str:
    """Brand part of the spool code: own abbreviation, the known one, or made from the name."""
    name = str(brand or "").strip()
    if not name:
        return ""
    low = name.lower()
    for k, v in (custom or {}).items():
        if k.lower() == low and v:
            return str(v)
    return _BRANDS_LOWER.get(low) or auto_abbr(name)


def valid_abbr(value: Any) -> str | None:
    """Upper case letters and digits, 1 to 4 characters, at least one letter."""
    v = code_key(value)
    return v if 0 < len(v) <= 4 and re.search(r"[A-Z]", v) else None


def code_line(spool: dict, abbr: str) -> str:
    return f"{line_key(spool)}|{abbr}"


def next_code(
    spool: dict,
    spools: list[dict],
    self_id: str | None = None,
    custom: dict[str, str] | None = None,
    mats: dict[str, str] | None = None,
) -> str:
    """Spool code: PLA black from Bambu Lab = 'A-CIE-BL', a second full spool 'A-CIE-BL-2'.

    Without a brand the brand part is left out ('A-CIE').
    """
    abbr = brand_abbr(spool.get("brand"), custom)
    lk = code_line(spool, abbr)
    others = [o for o in spools if o.get("id") != self_id and o.get("code")]
    base = next((code_base(o["code"]) for o in others if code_line(o, brand_abbr(o.get("brand"), custom)) == lk), None)
    if not base:
        core = code_prefix(spool.get("material"), spool.get("finish"), mats) + "-" + color_abbr(spool.get("color_name"))
        tail = f"-{abbr}" if abbr else ""
        base, n = core + tail, 2
        while any(
            code_key(code_base(o["code"])) == code_key(base) and code_line(o, brand_abbr(o.get("brand"), custom)) != lk
            for o in others
        ):
            base, n = f"{core}{n}{tail}", n + 1
    if not is_active(spool):
        return base
    taken = {code_key(o["code"]) for o in others if is_active(o)}
    if code_key(base) not in taken:
        return base
    for n in range(2, 100):
        cand = f"{base}-{n}"
        if code_key(cand) not in taken:
            return cand
    return base


def tare_for(spool: dict, tares: dict[str, float]) -> tuple[float, str]:
    """Empty spool weight and where it came from: spool, brand, web or generic."""
    own = num(spool.get("tare_g"))
    if own is not None:
        return own, "spool"
    brand = str(spool.get("brand") or "").strip().lower()
    for k, v in (tares or {}).items():
        if brand and k.lower() == brand and num(v) is not None:
            return float(v), "brand"
    if brand in DEFAULT_TARES:
        return float(DEFAULT_TARES[brand]), "web"
    return float(GENERIC_TARE), "generic"


def low_groups(spools: list[dict], threshold: float) -> list[dict]:
    """Colour groups whose total remaining grams are at or under the limit."""
    groups: dict[str, dict] = {}
    for sp in spools:
        if not is_active(sp):
            continue
        g = groups.setdefault(
            line_key(sp),
            {
                "key": line_key(sp),
                "material": sp.get("material"),
                "color_name": sp.get("color_name"),
                "color": sp.get("color"),
                "finish": sp.get("finish") or "",
                "code": code_base(sp.get("code")),
                "total_g": 0.0,
                "limit_g": None,
                "spools": 0,
            },
        )
        g["total_g"] += max(0.0, num(sp.get("remaining_g")) or 0.0)
        g["spools"] += 1
        g.setdefault("codes", [])
        if code_base(sp.get("code")) and code_base(sp.get("code")) not in g["codes"]:
            g["codes"].append(code_base(sp.get("code")))
        own = num(sp.get("low_g"))
        if own is not None:
            g["limit_g"] = own if g["limit_g"] is None else min(g["limit_g"], own)
    out = []
    for g in groups.values():
        limit = g["limit_g"] if g["limit_g"] is not None else threshold
        g["limit_g"] = limit
        g["total_g"] = round(g["total_g"], 1)
        if g["total_g"] <= limit:
            out.append(g)
    return sorted(out, key=lambda g: g["total_g"])


def tray_matches(spool: dict | None, tray_type: Any, tray_color: Any) -> bool:
    """Does the spool in the inventory look like what the AMS reports?"""
    if not spool:
        return False
    if tray_type and spool.get("material") and mat_base(spool["material"]) != mat_base(tray_type):
        return False
    if hex_color(tray_color) and hex_color(spool.get("color")):
        return color_distance(tray_color, spool.get("color")) <= COLOR_MATCH
    return True


def candidates(spools: list[dict], tray_type: Any, tray_color: Any, exclude: set[str]) -> list[dict]:
    """Inventory spools that could be the one the AMS reports, best first."""
    out = []
    for sp in spools:
        if not is_active(sp) or sp.get("id") in exclude:
            continue
        if tray_type and mat_base(sp.get("material")) != mat_base(tray_type):
            continue
        d = color_distance(tray_color, sp.get("color"))
        if hex_color(tray_color) and d > COLOR_MATCH:
            continue
        out.append((d, -(num(sp.get("remaining_g")) or 0), sp))
    out.sort(key=lambda x: (x[0], x[1]))
    return [x[2] for x in out]


def pick_auto(cands: list[dict], tray_color: Any) -> dict | None:
    """Pick a candidate only when it is clearly the one: a single colour line, closest first.

    Several spools of the same line (same code base) are fine, the open one with less
    filament is taken first (people finish an open spool before opening a new one).
    """
    if not cands:
        return None
    best_line = line_key(cands[0])
    same = [c for c in cands if line_key(c) == best_line]
    if len(same) != len(cands):
        d0 = color_distance(tray_color, cands[0].get("color"))
        other = next(c for c in cands if line_key(c) != best_line)
        if color_distance(tray_color, other.get("color")) - d0 < 20:
            return None
    same.sort(key=lambda c: num(c.get("remaining_g")) or 0)
    return same[0]


def rfid_id(*values: Any) -> str | None:
    """First real RFID id (tray_uuid or tag_uid of a Bambu spool); empty or all zero ids are none."""
    for v in values:
        t = str(v or "").strip().upper()
        if t and t.strip("0") and t not in ("NONE", "UNKNOWN"):
            return t
    return None


def exact_matches(spools: list[dict], tray_type: Any, tray_color: Any, tag: str | None, exclude: set[str]) -> list[dict]:
    """Spools remembered for exactly this AMS report: same RFID chip, otherwise same reported colour and material.

    The AMS colour and the RFID id are remembered when a spool is put into a slot by hand or added from the AMS.
    """
    out = []
    color = hex_color(tray_color)
    base = mat_base(tray_type)
    for sp in spools:
        if not is_active(sp) or sp.get("id") in exclude:
            continue
        if tag and sp.get("ams_tag") == tag:
            return [sp]
        if not tag and color and sp.get("ams_color") == color and mat_base(sp.get("material")) == base:
            out.append(sp)
    out.sort(key=lambda c: num(c.get("remaining_g")) or 0)
    return out


def bambu_brand(tray_name: Any) -> str:
    """'Bambu PLA Basic' reported by the AMS for a Bambu Lab spool with RFID -> 'Bambu Lab'."""
    return "Bambu Lab" if str(tray_name or "").strip().lower().startswith("bambu") else ""


FM_GRAMS_DIFF = 20  # g; a smaller difference between our weight and the Filament Manager is not worth a mention


def _same_brand(a: Any, b: Any) -> bool:
    x, y = deacc(a).lower().strip(), deacc(b).lower().strip()
    if not x or not y:
        return True
    return x == y or (x.startswith("bambu") and y.startswith("bambu"))


def fm_spool(item: dict) -> dict:
    """A Filament Manager spool (ha-bambulab 'Filament inventory' sensor) as fields for a new spool."""
    from .const import FINISHES, MATERIALS

    name = str(item.get("name") or "").strip()
    known = {m.upper(): m for m in MATERIALS}
    material = known.get(name.upper()) or material_from_tray(item.get("type") or "PLA")
    words = [w.strip("+").lower() for w in re.split(r"[\s\-]+", name)]
    words = ["clear" if w in ("translucent", "transparent") else w for w in words]
    finish = next((w for w in words if w and w in FINISHES and w not in material.lower()), "")
    total = num(item.get("total_g"))
    remaining = num(item.get("remaining_g"))
    return {
        "brand": "" if _generic(item.get("vendor")) else str(item.get("vendor") or "").strip(),
        "material": material,
        "finish": finish,
        "color": hex_color(item.get("color")) or "#888888",
        "net_g": total if total and total > 0 else 1000.0,
        "remaining_g": remaining if remaining is not None else (total if total and total > 0 else 1000.0),
        "note": str(item.get("note") or "").strip(),
    }


def _generic(brand: Any) -> bool:
    return deacc(brand).lower().strip() in ("", "generic", "unknown", "other", "-")


def fm_plan(items: list[dict], spools: list[dict]) -> dict[str, list[dict]]:
    """What an import from the Filament Manager would do. Nothing in our inventory is ever changed.

    linked: imported before (same Filament Manager id or the same RFID chip) -> skipped
    same:   probably the same spool already in our inventory (material, colour, brand) -> skipped unless chosen
    add:    new spools; "similar" when a spool like it is in stock, so it is not ticked by default
    diff:   linked or same spools whose weight differs; our weight is kept
    """
    plan: dict[str, list[dict]] = {"add": [], "same": [], "linked": [], "diff": []}
    ours = [sp for sp in spools if not sp.get("archived")]
    by_fm = {str(sp["fm_id"]): sp for sp in spools if sp.get("fm_id")}
    by_tag = {sp["ams_tag"]: sp for sp in ours if sp.get("ams_tag")}
    rows: list[dict] = []
    hits: dict[int, tuple[str, dict]] = {}
    used: set[str] = set()
    for item in items:
        if not isinstance(item, dict) or item.get("id") in (None, ""):
            continue
        fid = str(item["id"])
        fields = fm_spool(item)
        rows.append({"fm_id": fid, "name": str(item.get("name") or ""), **fields})
        tag = rfid_id(item.get("rfid"))
        hit = by_fm.get(fid) or (by_tag.get(tag) if tag else None)
        if hit is not None and hit["id"] not in used:
            hits[len(rows) - 1] = ("linked", hit)
            used.add(hit["id"])

    def alike(sp: dict, row: dict) -> bool:
        return (
            mat_base(sp.get("material")) == mat_base(row["material"])
            and color_distance(sp.get("color"), row["color"]) <= COLOR_MATCH
            and (_generic(row["brand"]) or _same_brand(sp.get("brand"), row["brand"]))
        )

    # pair the rest with spools in stock, the closest colour and weight first (all pairs at once,
    # so a full Filament Manager spool does not take the nearly empty one of ours)
    pairs = []
    for i, row in enumerate(rows):
        if i in hits:
            continue
        for sp in ours:
            if sp["id"] in used or sp.get("fm_id") or not alike(sp, row):
                continue
            d = color_distance(sp.get("color"), row["color"])
            dg = abs((num(sp.get("remaining_g")) or 0) - row["remaining_g"])
            pairs.append((round(d / 15), dg, d, i, sp))
    pairs.sort(key=lambda x: x[:4])
    for _b, _dg, _d, i, sp in pairs:
        if i in hits or sp["id"] in used:
            continue
        hits[i] = ("same", sp)
        used.add(sp["id"])
    for i, row in enumerate(rows):
        if i not in hits:
            row["similar"] = any(alike(sp, row) for sp in ours)
            plan["add"].append(row)
            continue
        kind, hit = hits[i]
        row.update(spool_id=hit["id"], code=hit.get("code"), ours_g=num(hit.get("remaining_g")))
        plan[kind].append(row)
        if row["ours_g"] is not None and abs(row["ours_g"] - row["remaining_g"]) >= FM_GRAMS_DIFF:
            plan["diff"].append(row)
    return plan


_COLOR_NAMES = {
    # (white, black, grey light, grey, hue names...) per language, used for spools added from the AMS
    "en": ["White", "Black", "Light grey", "Grey", "Red", "Orange", "Yellow", "Green", "Turquoise", "Blue", "Purple", "Pink", "Light"],
    "sk": ["Biela", "Čierna", "Svetlosivá", "Sivá", "Červená", "Oranžová", "Žltá", "Zelená", "Tyrkysová", "Modrá", "Fialová", "Ružová", "Svetlá"],
    "cs": ["Bílá", "Černá", "Světle šedá", "Šedá", "Červená", "Oranžová", "Žlutá", "Zelená", "Tyrkysová", "Modrá", "Fialová", "Růžová", "Světlá"],
    "de": ["Weiß", "Schwarz", "Hellgrau", "Grau", "Rot", "Orange", "Gelb", "Grün", "Türkis", "Blau", "Lila", "Rosa", "Hell"],
    "fr": ["Blanc", "Noir", "Gris clair", "Gris", "Rouge", "Orange", "Jaune", "Vert", "Turquoise", "Bleu", "Violet", "Rose", "Clair"],
    "pl": ["Biały", "Czarny", "Jasnoszary", "Szary", "Czerwony", "Pomarańczowy", "Żółty", "Zielony", "Turkusowy", "Niebieski", "Fioletowy", "Różowy", "Jasny"],
    "ru": ["Белый", "Чёрный", "Светло-серый", "Серый", "Красный", "Оранжевый", "Жёлтый", "Зелёный", "Бирюзовый", "Синий", "Фиолетовый", "Розовый", "Светлый"],
    "es": ["Blanco", "Negro", "Gris claro", "Gris", "Rojo", "Naranja", "Amarillo", "Verde", "Turquesa", "Azul", "Morado", "Rosa", "Claro"],
    "zh": ["白色", "黑色", "浅灰色", "灰色", "红色", "橙色", "黄色", "绿色", "青色", "蓝色", "紫色", "粉色", "浅"],
    "ja": ["白", "黒", "ライトグレー", "グレー", "赤", "オレンジ", "黄", "緑", "ターコイズ", "青", "紫", "ピンク", "明るい"],
}
_NO_SPACE = {"zh", "ja"}


def guess_color_name(hex_value: Any, language: str = "en") -> str:
    lang = (language or "en").split("-")[0].lower()
    names = _COLOR_NAMES.get(lang, _COLOR_NAMES["en"])
    h = hex_color(hex_value)
    if not h:
        return "?"
    r, g, b = _rgb(h)
    mx, mn = max(r, g, b), min(r, g, b)
    light = (mx + mn) / 510
    sat = 0 if mx == mn else (mx - mn) / (255 - abs(mx + mn - 255))
    if light > 0.9:
        return names[0]
    if light < 0.12:
        return names[1]
    if sat < 0.15:
        return names[2] if light > 0.5 else names[3]
    d = mx - mn
    if mx == r:
        hue = ((g - b) / d) % 6
    elif mx == g:
        hue = (b - r) / d + 2
    else:
        hue = (r - g) / d + 4
    hue = (hue * 60 + 360) % 360
    bounds = [(15, 4), (40, 5), (65, 6), (160, 7), (200, 8), (255, 9), (290, 10), (335, 11), (360, 4)]
    idx = next(i for limit, i in bounds if hue < limit)
    name = names[idx]
    if light > 0.65 and idx != 6:
        name = f"{names[12]}{name}" if lang in _NO_SPACE else f"{names[12]} {name[0].lower()}{name[1:]}"
    return name


def material_from_tray(tray_type: Any) -> str:
    from .const import MATERIALS

    t = str(tray_type or "PLA").upper().strip()
    for m in MATERIALS:
        if m.upper() == t:
            return m
    for m in MATERIALS:
        if mat_base(m) == mat_base(t):
            return m
    return "Other"


# ---------------------------------------------------------------- print cost


def price_per_gram(spool: dict | None) -> float | None:
    """Spool price divided by its net filament weight."""
    if not spool:
        return None
    price, net = num(spool.get("price")), num(spool.get("net_g"))
    if price is None or price <= 0 or not net or net <= 0:
        return None
    return price / net


def average_price_per_gram(spools: list[dict], material: str | None = None) -> float | None:
    """Average price per gram of the spools with a price, optionally of one base material."""
    rates = [
        r
        for sp in spools
        if (material is None or mat_base(sp.get("material")) == material) and (r := price_per_gram(sp)) is not None
    ]
    return sum(rates) / len(rates) if rates else None


def material_cost(parts: list[tuple[dict | None, float]], spools: list[dict]) -> tuple[float, bool, list[float | None]]:
    """Cost of the grams taken from each spool.

    A spool without a price uses the average of the spools of the same material,
    grams without a spool the average of all spools. Returns the total, whether
    any price had to be guessed, and the cost of each part.
    """
    total, guessed, each = 0.0, False, []
    overall = average_price_per_gram(spools)
    for spool, grams in parts:
        rate = price_per_gram(spool)
        if rate is None:
            guessed = True
            rate = (average_price_per_gram(spools, mat_base(spool.get("material"))) if spool else None) or overall
        cost = (num(grams) or 0.0) * rate if rate is not None else None
        each.append(round(cost, 4) if cost is not None else None)
        total += cost or 0.0
    return total, guessed, each


def to_kwh(value: Any, unit: Any) -> float | None:
    """Energy sensor reading in kWh."""
    v = num(value)
    factor = {"wh": 0.001, "kwh": 1.0, "mwh": 1000.0}.get(str(unit or "kWh").strip().lower())
    return v * factor if v is not None and factor else None


def to_per_kwh(value: Any, unit: Any) -> float | None:
    """Electricity price per kWh from a price sensor: EUR/kWh as is, /MWh and /Wh converted, cents to the currency."""
    v = num(value)
    if v is None:
        return None
    u = str(unit or "").strip().lower().replace(" ", "")
    if u.endswith("/mwh"):
        v /= 1000
    elif u.endswith("/wh"):
        v *= 1000
    if u.startswith(("ct/", "c/", "cent", "¢", "p/", "pence")):
        v /= 100
    return v


def price_slice(kwh: float, price: float, acc: dict) -> None:
    """Add the energy of one time slice at the price of that moment to the running totals of a print."""
    if kwh <= 0:
        return
    acc["e_kwh"] = round((num(acc.get("e_kwh")) or 0.0) + kwh, 6)
    acc["e_cost"] = round((num(acc.get("e_cost")) or 0.0) + kwh * price, 6)


def energy_cost(used: float, total: float, acc: dict, price_now: float) -> tuple[float, float]:
    """Energy cost of a print: the slices summed so far, the rest at the current price. Returns (cost, average price)."""
    acc_kwh, acc_cost = num(acc.get("e_kwh")) or 0.0, num(acc.get("e_cost")) or 0.0
    if acc_kwh <= 0:
        return total * price_now, price_now
    avg = acc_cost / acc_kwh
    # what was measured but not yet summed (a restart, the last minute) goes at the average price so far
    cost = acc_cost + max(0.0, used - acc_kwh) * avg + max(0.0, total - max(used, acc_kwh)) * price_now
    return cost, (cost / total if total > 0 else avg)


def days_since(day: Any, today: Any) -> int | None:
    """Whole days from a YYYY-MM-DD date to today (a date)."""
    from datetime import date
    try:
        d = date.fromisoformat(str(day)[:10])
    except ValueError:
        return None
    return (today - d).days


def to_hours(value: Any, unit: Any) -> float | None:
    """Duration sensor reading in hours (the Bambu Lab remaining time is in minutes)."""
    v = num(value)
    factor = {"s": 1 / 3600, "min": 1 / 60, "h": 1.0, "d": 24.0}.get(str(unit or "min").strip().lower())
    return v * factor if v is not None and v >= 0 and factor else None


def energy_use(
    started: float,
    now: float,
    power_w: float,
    meter_start: float | None,
    meter_now: float | None,
    remaining_h: float | None = None,
) -> tuple[float, float, str]:
    """kWh used so far, kWh expected for the whole print, and the source (meter or estimate)."""
    elapsed_h = max(0.0, now - (now if started is None else started)) / 3600
    nominal = max(0.0, num(power_w) or 0.0) / 1000
    if meter_start is not None and meter_now is not None and meter_now >= meter_start:
        used = meter_now - meter_start
        rate = used / elapsed_h if elapsed_h >= 0.25 else nominal
        source = "meter"
    else:
        used, rate, source = nominal * elapsed_h, nominal, "estimate"
    return used, used + rate * (remaining_h or 0.0), source


def migrate_codes(spools: list[dict], custom: dict[str, str] | None = None) -> list[tuple[dict, str]]:
    """Add the brand to codes made before brands were part of them.

    'A-CIE' (Alzament) -> 'A-CIE-ALZ'. A colour number that was only needed because another
    brand had the same colour is dropped ('A-OLI2' Sunlu -> 'A-OLI-SUN'). Hand made codes keep
    their text and get the brand added. Returns (spool, new code) for every code that changes.
    """
    def order(sp: dict) -> tuple:
        code = str(sp.get("code") or "")
        m = re.search(r"-(\d+)$", code)
        return (code_base(code), int(m.group(1)) if m else 1, not is_active(sp))

    lines: dict[str, list[dict]] = {}
    for sp in sorted((s for s in spools if s.get("code")), key=order):
        abbr = brand_abbr(sp.get("brand"), custom)
        if abbr:
            lines.setdefault(code_line(sp, abbr), []).append(sp)
    used = {code_key(code_base(s["code"])) for s in spools if s.get("code") and not brand_abbr(s.get("brand"), custom)}
    out = []
    for members in lines.values():
        first = members[0]
        abbr = brand_abbr(first.get("brand"), custom)
        old_base = code_base(first["code"])
        core = code_prefix(first.get("material"), first.get("finish")) + "-" + color_abbr(first.get("color_name"))
        stem = core if re.fullmatch(re.escape(core) + r"\d*", old_base) else old_base
        base, n = f"{stem}-{abbr}", 2
        while code_key(base) in used:
            base, n = f"{stem}{n}-{abbr}", n + 1
        used.add(code_key(base))
        count = 0
        for sp in members:
            if is_active(sp):
                count += 1
                code = base if count == 1 else f"{base}-{count}"
            else:
                code = base
            if code != sp["code"]:
                out.append((sp, code))
    return out


_TRUE = {"1", "true", "yes", "y", "x", "ano", "áno", "ja", "oui", "si", "sí", "tak", "да", "on", "是", "はい"}


def truthy(value: Any) -> bool:
    """Yes/no from a CSV cell in any of the supported languages."""
    if isinstance(value, bool):
        return value
    return str(value or "").strip().lower() in _TRUE


def add_to_month(months: dict[str, dict], key: str, record: dict, sign: int = 1) -> None:
    """Add (or with sign -1 take away) one print in the monthly totals, also per material and per brand."""
    m = months.setdefault(key, {"grams": 0.0, "prints": 0, "cost": 0.0, "material": 0.0, "energy": 0.0, "kwh": 0.0, "mat": {}, "brand": {}})
    cost = record.get("cost") or {}
    m["grams"] = round(max(0.0, m["grams"] + sign * (num(record.get("total_g")) or 0.0)), 2)
    m["prints"] = max(0, m["prints"] + sign)
    for k, src in (("cost", "total"), ("material", "material"), ("energy", "energy"), ("kwh", "kwh")):
        m[k] = round(max(0.0, m[k] + sign * (num(cost.get(src)) or 0.0)), 3)
    add_breakdown(m, record, sign)


def add_breakdown(m: dict, record: dict, sign: int = 1) -> None:
    """Grams and filament cost of one print per material and per brand: {name: [grams, cost]}."""
    for dim, field in (("mat", "material"), ("brand", "brand")):
        out = m.setdefault(dim, {})
        for part in record.get("parts") or []:
            name = str(part.get(field) or "").strip() or "?"
            row = out.setdefault(name, [0.0, 0.0])
            row[0] = round(max(0.0, row[0] + sign * (num(part.get("grams")) or 0.0)), 2)
            row[1] = round(max(0.0, row[1] + sign * (num(part.get("cost")) or 0.0)), 3)
            if row[0] <= 0 and row[1] <= 0:
                out.pop(name)


def backfill_breakdown(months: dict[str, dict], prints: list[dict], spools: dict[str, dict], month_of) -> None:
    """Months recorded before 0.9 get the split per material and brand from the prints still in the history."""
    todo = {k for k, m in months.items() if "mat" not in m}
    for k in todo:
        months[k]["mat"], months[k]["brand"] = {}, {}
    for rec in prints:
        key = month_of(rec.get("ended") or 0)
        if key not in todo:
            continue
        for part in rec.get("parts") or []:
            sp = spools.get(part.get("spool_id") or "") or {}
            part.setdefault("material", sp.get("material") or "")
            part.setdefault("brand", sp.get("brand") or "")
        add_breakdown(months[key], rec)


def shortfalls(split: dict[str, float], remaining: dict[str, float | None]) -> list[tuple[str, float, float]]:
    """Slots whose spool has less filament than the print needs: (slot, needed, left)."""
    out = []
    for slot, need in split.items():
        left = remaining.get(slot)
        if slot != UNASSIGNED and left is not None and need > 0 and left < need:
            out.append((slot, round(need, 1), round(left, 1)))
    return out


# ---------------------------------------------------------------- export to the Bambu cloud (Bambu Studio)

_SUPPORT = {"PVA", "BVOH", "HIPS"}


def cloud_payload(spool: dict) -> dict[str, Any]:
    """A spool of ours as a new spool of the Bambu Filament Manager.

    filamentId stays empty: that is how Bambu Studio keeps spools without an official
    Bambu slicer profile (the cloud refuses the request when the field is missing).
    """
    material = str(spool.get("material") or "PLA").strip() or "PLA"
    kind = material.split(" ")[0].rstrip("+") or "PLA"
    name = material
    finish = str(spool.get("finish") or "")
    if finish and finish not in material.lower():
        name = f"{material} {finish.capitalize()}"
    net = num(spool.get("net_g")) or 1000.0
    left = num(spool.get("remaining_g"))
    label = " ".join(x for x in (str(spool.get("code") or "").strip(), str(spool.get("color_name") or "").strip()) if x)
    payload: dict[str, Any] = {
        "createType": "manual",
        "filamentVendor": str(spool.get("brand") or "").strip() or "Generic",
        "filamentType": kind,
        "filamentName": name,
        "color": hex_color(spool.get("color")) or "#888888",
        "colorType": 2,
        "isSupport": mat_base(material) in _SUPPORT,
        "netWeight": max(0, round(left if left is not None else net)),
        "totalNetWeight": max(1, round(net)),
        "filamentId": "",
    }
    if label:
        payload["displayName"] = label
    return payload


def cloud_pick(new_hits: list[dict], payload: dict[str, Any]) -> dict | None:
    """The spool the cloud just created for payload, among the spools that were not there before."""
    def same(h: dict) -> bool:
        return (
            str(h.get("filamentVendor") or "") == payload["filamentVendor"]
            and str(h.get("filamentName") or "") == payload["filamentName"]
            and hex_color(h.get("color")) == hex_color(payload["color"])
        )

    hits = [h for h in new_hits if h.get("id") not in (None, "")]
    return next((h for h in hits if same(h)), None) or (hits[0] if len(hits) == 1 else None)


def cloud_id(value: Any) -> Any:
    """Cloud spool ids are numbers; we keep them as text (fm_id)."""
    text = str(value or "").strip()
    return int(text) if text.isdigit() else text


def cloud_profile(catalog: list[dict], payload: dict[str, Any]) -> str:
    """The Bambu Studio slicer profile (filamentId) for a spool: Bambu Studio only offers spools
    with a profile in its AMS slot picker.

    Same brand and name first, then same brand and type, then the Generic profile of the type
    (a Sunlu PETG gets Generic PETG), then a Generic profile of the same base material.
    """
    def low(e: dict, key: str) -> str:
        return str(e.get(key) or "").strip().lower()

    vendor, name, kind = low(payload, "filamentVendor"), low(payload, "filamentName"), low(payload, "filamentType")

    def pick(test) -> str:
        # the plain line of a brand first: "PLA Basic" before "PLA Matte" or "PLA Silk+"
        hits = sorted(
            (e for e in catalog if test(low(e, "filamentVendor"), low(e, "filamentType"), low(e, "filamentName"))),
            key=lambda e: (low(e, "filamentName") not in (low(e, "filamentType"), low(e, "filamentType") + " basic"), len(low(e, "filamentName"))),
        )
        return str(hits[0]["filamentId"]) if hits else ""

    return (
        pick(lambda v, t, n: v == vendor and n == name)
        or pick(lambda v, t, n: v == vendor and t == kind)
        or pick(lambda v, t, n: v == "generic" and t == kind)
        or pick(lambda v, t, n: v == "generic" and mat_base(t) == mat_base(kind))
    )


def cloud_active(hit: dict) -> bool:
    """A spool in use in the Filament Manager (status 0); emptied or archived spools are left out."""
    return str(hit.get("status") if hit.get("status") is not None else 0) == "0"


def fm_item_from_cloud(hit: dict) -> dict[str, Any]:
    """A spool as the Bambu cloud sends it, in the shape of the ha-bambulab 'Filament inventory' sensor."""
    return {
        "id": str(hit.get("id") or ""),
        "vendor": hit.get("filamentVendor") or "",
        "name": hit.get("filamentName") or "",
        "type": hit.get("filamentType") or "",
        "color": hit.get("color") or "",
        "remaining_g": hit.get("netWeight"),
        "total_g": hit.get("totalNetWeight"),
        "note": hit.get("note") or "",
        "rfid": hit.get("RFID") or "",
    }
