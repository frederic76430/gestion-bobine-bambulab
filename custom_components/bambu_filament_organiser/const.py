"""Constants for Gestion bobine Bambu Lab."""

from __future__ import annotations

DOMAIN = "bambu_filament_organiser"
NAME = "Gestion bobine Bambu Lab"
OLD_NAME = "Bambu Auto Filament Organiser"  # name of 0.10.1 and older, still in the title of their entries
BAMBU_DOMAIN = "bambu_lab"

STORAGE_KEY = DOMAIN
STORAGE_VERSION = 1

PLATFORMS = ["sensor", "select", "binary_sensor"]

# config entry data
CONF_BAMBU_ENTRY = "bambu_entry_id"
CONF_PRINTER_NAME = "printer_name"
CONF_ENTITIES = "entities"

# entity roles found on the Bambu Lab integration
ROLE_STATUS = "print_status"
ROLE_WEIGHT = "print_weight"
ROLE_PROGRESS = "print_progress"
ROLE_TASK = "subtask_name"
ROLE_ACTIVE_TRAY = "active_tray"
PRINTER_ROLES = (ROLE_STATUS, ROLE_WEIGHT, ROLE_PROGRESS, ROLE_TASK, ROLE_ACTIVE_TRAY)
# shown on the dashboard card only, read straight from Home Assistant by the card
DISPLAY_ROLES = (
    "remaining_time", "end_time", "nozzle_temp", "target_nozzle_temp", "bed_temp",
    "target_bed_temp", "current_layer", "total_layers",
)
REQUIRED_ROLES = (ROLE_STATUS, ROLE_WEIGHT)
# tray roles are "tray:<slot>", e.g. "tray:1", "tray:2-3", "tray:ext"
TRAY_PREFIX = "tray:"

# options
CONF_LOW_THRESHOLD = "low_threshold"
CONF_NOTIFY_TARGETS = "notify_targets"
CONF_PERSISTENT = "persistent_notification"
CONF_AUTO_ASSIGN = "auto_assign"
CONF_COUNT_FAILED = "count_failed"
DEFAULT_LOW_THRESHOLD = 200
DEFAULT_PERSISTENT = True
DEFAULT_AUTO_ASSIGN = True
DEFAULT_COUNT_FAILED = True
CONF_CHECK_PRINT = "check_before_print"
DEFAULT_CHECK_PRINT = True
CONF_ENERGY_PRICE = "energy_price"
CONF_PRINTER_POWER = "printer_power"
CONF_ENERGY_SENSOR = "energy_sensor"
CONF_ENERGY_PRICE_ENTITY = "energy_price_entity"  # sensor with the current price (time-of-use and dynamic tariffs)
CONF_FM_DAILY = "fm_daily"  # look for new spools in the Bambu Filament Manager once a day
CONF_FM_SYNC = "fm_sync"  # send the remaining grams of exported spools to Bambu Studio after every change
DEFAULT_FM_SYNC = False
CONF_FM_SLOTS = "fm_slots"  # show in Bambu Studio which spool is in which AMS slot (experimental)
DEFAULT_FM_SLOTS = False
CONF_FM_AUTO = "fm_auto_hours"  # two-way sync with Bambu Studio every N hours, 0 = only by hand
DEFAULT_FM_AUTO = 0
CONF_DRY_DAYS = "dry_days"  # remind to dry a spool in the AMS this many days after it was dried (0 = off)
CONF_HUMIDITY_SENSOR = "humidity_sensor"
CONF_HUMIDITY_MAX = "humidity_max"
DEFAULT_FM_DAILY = False
DEFAULT_DRY_DAYS = 0
DEFAULT_HUMIDITY_MAX = 40
FM_DAILY_HOUR = 10
DEFAULT_ENERGY_PRICE = 0.20  # per kWh, in the Home Assistant currency
DEFAULT_PRINTER_POWER = 100  # W, average draw of a Bambu Lab A1 / P1 while printing PLA

# printer states (lower case, from the Bambu Lab integration)
RUNNING_STATES = ("running", "pause", "prepare", "slicing", "init")
DONE_STATES = ("finish", "failed")

UNASSIGNED = "unassigned"
EXT = "ext"

# spool data
# materials by group: everyday, engineering (best in an enclosed printer), high temperature
# (needs a printer for 350 °C and more), support
MATERIAL_GROUPS: dict[str, list[str]] = {
    "basic": [
        "PLA", "PLA+", "PLA Matte", "PLA Silk", "PLA Wood", "PLA Marble", "PLA-CF", "PLA HF",
        "PETG", "PETG HF", "PETG-CF", "PCTG", "TPU",
    ],
    "tech": [
        "ABS", "ABS-GF", "ASA", "ASA-CF", "PC", "PC-CF", "PC-ABS",
        "PA", "PA-CF", "PA6-CF", "PA6-GF", "PA12-CF", "PAHT-CF", "PPA-CF",
        "PET-CF", "PPS", "PPS-CF", "PP", "PP-GF", "POM",
    ],
    "hot": ["PEEK", "PEKK", "PEI"],
    "support": ["PVA", "BVOH", "HIPS"],
}
MATERIALS = [m for group in MATERIAL_GROUPS.values() for m in group] + ["Other"]
FINISHES = ["", "matte", "silk", "wood", "marble", "stone", "galaxy", "rainbow", "neon", "clear", "dual", "tri", "gradient"]
# finishes with more than one colour: how many colours they hold
MULTI_COLOR = {"dual": 2, "tri": 3, "gradient": 3}

# well known filament brands: abbreviation used in spool codes, empty spool weight in g when known
# (measured by users on forums; everything else uses GENERIC_TARE until the user weighs one)
BRANDS: dict[str, tuple[str, float | None]] = {
    "3DJake": ("3DJ", None),
    "add:north": ("ADN", None),
    "Alzament": ("ALZ", None),
    "AmazonBasics": ("AMB", None),
    "Amolen": ("AMO", None),
    "Anycubic": ("ANY", None),
    "Atomic Filament": ("ATO", None),
    "Azurefilm": ("AZU", None),
    "Bambu Lab": ("BL", 250),
    "ColorFabb": ("CFB", None),
    "Creality": ("CRE", None),
    "Das Filament": ("DAS", None),
    "Devil Design": ("DD", None),
    "Elegoo": ("ELE", None),
    "Eryone": ("ERY", None),
    "eSun": ("ESU", 220),
    "Extrudr": ("EXR", None),
    "Fiberlogy": ("FBL", None),
    "Filament PM": ("FPM", None),
    "Fillamentum": ("FLM", None),
    "Flashforge": ("FF", None),
    "Formfutura": ("FFU", None),
    "Geeetech": ("GEE", None),
    "Gembird": ("GEM", None),
    "Hatchbox": ("HAT", None),
    "Inland": ("INL", None),
    "Jayo": ("JAY", None),
    "Kexcelled": ("KEX", None),
    "Kingroon": ("KIN", None),
    "MatterHackers": ("MH", None),
    "Overture": ("OVE", None),
    "Plastspaw": ("PSP", None),
    "Plasty Mladeč": ("PLM", None),
    "Polymaker": ("POL", None),
    "Professional LAB": ("PLB", None),
    "Proto-pasta": ("PRP", None),
    "Prusament": ("PRU", 193),
    "Qidi Tech": ("QID", None),
    "Rosa3D": ("ROS", None),
    "Siraya Tech": ("SIR", None),
    "Snapmaker": ("SNA", None),
    "Sovol": ("SOV", None),
    "Spectrum": ("SPE", None),
    "Sunlu": ("SUN", 200),
    "Tinmorry": ("TIN", None),
    "Verbatim": ("VER", None),
    "Voxelab": ("VOX", None),
    "Ziro": ("ZIR", None),
}
DEFAULT_TARES = {name.lower(): tare for name, (_abbr, tare) in BRANDS.items() if tare} | {"bambu": 250}
GENERIC_TARE = 200

# colour distance (weighted RGB) under which two colours count as the same filament
COLOR_MATCH = 60

SIGNAL_UPDATE = f"{DOMAIN}_update"
PANEL_URL = "filament-organiser"
STATIC_URL = f"/{DOMAIN}_static"
