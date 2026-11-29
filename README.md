# Bambu Auto Filament Organiser

**English** · [Français](README.fr.md)

[![hacs_badge](https://img.shields.io/badge/HACS-Default-41BDF5.svg)](https://github.com/hacs/integration)
[![Validate](https://github.com/spikerHC/bambu-auto-filament-organiser/actions/workflows/validate.yml/badge.svg)](https://github.com/spikerHC/bambu-auto-filament-organiser/actions/workflows/validate.yml)
[![Release](https://img.shields.io/github/v/release/spikerHC/bambu-auto-filament-organiser)](https://github.com/spikerHC/bambu-auto-filament-organiser/releases/latest)

A filament inventory for Home Assistant that **counts down the grams after every print** on a Bambu Lab printer with AMS, warns you when a colour is running low and notices when somebody puts a spool into the AMS without adding it to the inventory.

No helpers, no automations, no YAML: install it from HACS, pick your printer, add your spools.

**Languages:** English · Deutsch · Français · Español · Slovenčina · Čeština · Polski · Русский · 简体中文 · 日本語. The integration, the dashboard card, the side panel and the notifications follow the language of your Home Assistant profile.

![Dashboard card on a wide screen: live print with cost and grams per slot, AMS slots, spool code, colours running low, prints of the month and the spool shelf](https://raw.githubusercontent.com/spikerHC/bambu-auto-filament-organiser/main/docs/images/card-wide.png)

## Installation

Bambu Auto Filament Organiser is in the default HACS store.

[![Open your Home Assistant instance and open this repository in HACS.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=spikerHC&repository=bambu-auto-filament-organiser&category=integration)

1. Open **HACS**, search for **Bambu Auto Filament Organiser** (or use the button above) and press **Download**.
2. Restart Home Assistant.
3. **Settings → Devices & services → Add integration → Bambu Auto Filament Organiser.**

Updates show up in HACS like for any other integration. If you added this repository as a custom repository before it was in the store, you can remove it from **HACS → ⋮ → Custom repositories**; your spools and settings stay.

<details>
<summary>Manual installation without HACS</summary>

Copy `custom_components/bambu_filament_organiser` from the [latest release](https://github.com/spikerHC/bambu-auto-filament-organiser/releases/latest) into `config/custom_components/` and restart Home Assistant.
</details>

### Requirements

- Home Assistant 2025.1 or newer.
- A Bambu Lab printer added with the [Bambu Lab integration (ha-bambulab)](https://github.com/greghesp/ha-bambulab), also from HACS, in cloud or LAN mode. Read-only access is enough: nothing is ever sent to the printer.

## Setup

1. Add the integration. It finds the printer and the AMS slots by itself and shows what it found; confirm.
2. Open **Filament** in the sidebar and add your spools, or press *New spool from AMS* on a slot the AMS reports.
3. Choose which spool is in which slot (on the card, in the panel or with the `select.filament_slot_N_spool` entities). When the AMS reports a filament that clearly matches one spool in stock, it is assigned by itself.
4. Another printer? Add the integration again and pick it. It gets its own slots and entities (`sensor.filament_p1s_slot_1` …) and uses the same spools.
5. **Configure** the integration to set the warning limit, pick your phone (`mobile_app_…`) for notifications, and set the electricity price per kWh (or an entity with the current price), the average printer power (about 100 W for an A1 or P1 with PLA) and, if the printer is on a smart plug, its energy sensor.

## What it does

- **Finds your printer by itself.** It reads the entities of ha-bambulab: print status, print weight and every AMS slot. Entity names in any language work, because it matches them by their internal ids. If it cannot find them, you can pick the entities by hand.
- **Counts the grams per slot.** When a print finishes, the weight from the slicer is split per AMS slot and subtracted from the spool in that slot. A multicolour print subtracts from every spool it used. Failed, cancelled or stopped prints subtract only the part that was printed, by the print progress (40 % of a 50 g print subtracts about 20 g); you can turn this off in the options. Home Assistant restarts during a print are handled.
- **Spool swapped during a print?** Change the spool of the slot while printing and the grams are split between the old and the new spool by print progress.
- **Inventory in Home Assistant.** A *Filament* panel in the sidebar lists your spools (brand, material, colour, finish, net weight, remaining, empty spool weight, price, location, note) with short codes like `A-BLA-BL` (black PLA from Bambu Lab) or `G-RED-SUN-2` (second full spool of red PETG from Sunlu). About 50 well known brands are built in, and you can add your own.
- **Every common material.** Everyday materials, engineering materials for enclosed printers, high-temperature and support materials, plus materials of your own. The spool editor tells you when a material needs an enclosed printer, a hardened nozzle or drying.
- **Weigh a spool.** Put it on a kitchen scale and type the weight; the empty spool weight is subtracted (known values for Bambu Lab 250 g, Sunlu 200 g, Prusament 193 g, eSun 220 g, otherwise 200 g; you can save your own per brand).
- **Spool put into the AMS without the inventory?** If the AMS reports a filament that does not match the spool in the inventory, you get a notification and a problem sensor turns on. The card suggests matching spools ("Is it …?"), and when exactly one spool in stock matches, it is assigned automatically.
- **It remembers your spools.** When you pick a spool for a slot by hand, the colour the AMS reports (and the RFID chip of a Bambu Lab spool) is remembered, so next time the same spool is recognised exactly, even when you have several of the same colour. A spool added from the AMS gets the Bambu colour name and brand when the AMS reports them.
- **QR and NFC spool labels.** Every spool has a label with a QR code. Print it, or write the tag to an NFC sticker. Scan it with the Home Assistant app and your phone asks which slot you put the spool into; one tap and the inventory is right. Scanning a spool that is already in a slot also offers *Took it out*.
- **Import from the Bambu Filament Manager.** If you keep your spools in the Filament Manager of Bambu Handy or Bambu Studio, import them in one go. You see a preview first: new spools, spools you probably already have, and where the weights differ. Nothing in your inventory is ever overwritten, and the last import can be undone.
- **Check before a print.** When a print starts and a spool has less filament than the print needs, you get a notification right away, not when it runs out.
- **Print cost.** Every print gets its cost: the filament it used (spool price divided by its net weight) plus the energy (printer power × print time, or the real use measured by the energy sensor of a smart plug).
- **Time-of-use and dynamic tariffs.** Instead of one fixed price, pick an entity with the current electricity price (Tempo, peak/off-peak, Tibber, Octopus Agile, Nord Pool, ENTSO-E, a template sensor or an `input_number`). The energy of a print is added up minute by minute at the price of that minute, so a print that runs through a tariff change is counted right. Prices per kWh, MWh, Wh and in cents work. When the entity has no number, the fixed price is used. The print record shows the average price (`energy_price_avg`) and where it came from (`energy_price_source`: `entity` or `fixed`).
- **Drying reminder and humidity.** Set the date a spool was dried in the spool editor (*Today* button). With *Drying reminder after (days)* in the options, a spool in the AMS dried longer ago gets a *Dry it* mark on the card and one notification. Pick a humidity sensor (the AMS humidity or a sensor in your dry box) to see it on the card and get a notification above your limit.
- **Statistics.** Filament used and print costs of the current month as sensors, ready for statistics graphs; the last 12 months are in the attributes. On the card, **Statistics** splits the grams and the cost by material, brand or printer, for a month, a year or all time.
- **Low filament warnings** when the total of one colour (all spools of the same material, colour and finish) drops to 200 g (configurable), as a Home Assistant notification and on your phone through the Home Assistant app.
- **Export and import.** Save the whole inventory as a CSV file, or fill it from a CSV file (Excel, LibreOffice, Google Sheets). Spools whose code is already in stock are updated.

### Supported printers

Every Bambu Lab printer that ha-bambulab supports, open or enclosed, with or without AMS:

| Series | Printers |
|---|---|
| A | A1, A1 mini, A2L |
| P | P1P, P1S, P2S, P3C |
| X | X1, X1 Carbon, X1E, X2D |
| H | H2C, H2D, H2D Pro, H2S, H3C |

- **AMS, AMS 2 Pro and AMS Lite**: up to four units with 4 slots each (slots `1`–`4`, `2-1`–`2-4`, `3-1` …). Each unit gets its own box on the card.
- **AMS HT**: every unit is a slot of its own (`ht1`, `ht2` …).
- **External spools**: the external spool holder, and on printers with two nozzles (H2D, H2C, X2D …) the second external spool too.
- **AMS 3H (H3C, 9 slots) and AMS 3P (P3C, 7 slots)**: shown with all their slots. Counting the grams per slot on these units is not verified on a real printer yet; if you have one, a screenshot of the attributes of the *print weight* sensor after a multicolour print helps a lot ([open an issue](https://github.com/spikerHC/bambu-auto-filament-organiser/issues)).
- **Several printers** in one Home Assistant: add the integration once per printer. All printers share one spool inventory; slots, prints, costs and monthly statistics are kept per printer. Prints running on several printers at the same time are counted separately.

It is tested on an A1 with AMS Lite; reports from other printers are welcome.

> **Print weight on newer firmware.** The grams come from the *print weight* sensor of ha-bambulab. On newer firmware (H2D, H2S, P2S and later models) the printer only reports it when a USB drive or SD card is inserted and *Store Sent Files on External Storage* is turned on in the printer settings. Without it there is nothing to count. Logging in to ha-bambulab with your Bambu account (cloud mode) also gives the print weight from your print history.

## Dashboard card

The integration brings its own card, nothing else to install. **Edit dashboard → Add card → Bambu Auto Filament Organiser**. The card has a visual editor for the title, the colour scheme and the sections. In YAML:

```yaml
type: custom:bambu-filament-organiser-card
sections: [printer, ams, code, low, shelf, history]   # pick and order what you want
# title: Filament
# history_rows: 10
# scheme: bambu          # default (Home Assistant), bambu (dark, green accent) or bambu_light
# printer: P1S           # with several printers: always show this one (otherwise the card has a printer switch)
```

- **printer**: live progress, layer, time left and finish time, expected cost, the grams of the job per slot (on the spool / still needed), nozzle and bed temperature, and a warning when a spool will not have enough filament.
- **ams**: every AMS slot and the external spool, drawn as real spools whose filament winds down as it runs out, with their finish (see [Spools that look like yours](#spools-that-look-like-yours)). The slot that is printing is highlighted. Warnings with "Is it …?" suggestions and *New spool from AMS*.
- **code**: type the code from the spool label (for example `A-BLA-BL-2`) to find the spool and put it into a slot with one tap. An unknown code opens *Add spool* with material and finish filled in from the code.
- **low**: colours at or under the warning limit.
- **shelf**: all spools grouped by material or by brand, identical spools on one pile, with search and filters by material and brand; tap a spool for details, weighing, editing and moving it to a slot. *Brands* and *Materials* edit code abbreviations and empty spool weights, *Export CSV* and *Import CSV* save and load the inventory, *Bambu Filament Manager* imports from the Bambu cloud, *Labels* prints the QR labels of many spools at once. In the spool details, *QR / NFC* shows and prints the label of one spool.
- **history**: grams and cost of this month, recent prints with the grams per spool, the cost and an undo button, and the **Statistics** button.

| Statistics | Drying reminder and humidity |
|---|---|
| <img src="https://raw.githubusercontent.com/spikerHC/bambu-auto-filament-organiser/main/docs/images/stats.png" alt="Statistics: grams and cost per material for one month" width="380"> | <img src="https://raw.githubusercontent.com/spikerHC/bambu-auto-filament-organiser/main/docs/images/ams-dry.png" alt="AMS slots with a Dry it mark on a spool dried long ago and the humidity in red" width="420"> |

The *Filament* side panel shows the same card with every section and has a colour scheme picker in its header.

| Phone | Spool code | Spool editor with the scale |
|---|---|---|
| <img src="https://raw.githubusercontent.com/spikerHC/bambu-auto-filament-organiser/main/docs/images/card-phone.png" alt="The card on a phone" width="260"> | <img src="https://raw.githubusercontent.com/spikerHC/bambu-auto-filament-organiser/main/docs/images/code.png" alt="A spool found by its code, with buttons to put it into a slot" width="300"> | <img src="https://raw.githubusercontent.com/spikerHC/bambu-auto-filament-organiser/main/docs/images/spool-editor.png" alt="Spool editor: the weight on the scale minus the empty spool gives the remaining filament" width="300"> |

The *Bambu dark* colour scheme:

![The card in the Bambu dark colour scheme](https://raw.githubusercontent.com/spikerHC/bambu-auto-filament-organiser/main/docs/images/card-bambu.png)

### Spools that look like yours

Every spool is drawn as a reusable spool with four windows. The wound filament shrinks with the grams that are left, and its surface shows the finish you set in the spool editor:

- **Matte, Silk, Wood, Marble, Stone, Galaxy, Rainbow, Neon, Clear**: each with its own texture (speckles, sheen, wood grain, veins, glitter …).
- **Dual colour** and **Tri-colour**: coextruded silk filament with two or three colours side by side along the strand.
- **Gradient**: the colour changes along the length, so the inner layers have one colour and the outer layers the next (two or three colours).

For dual, tri-colour and gradient filament, choose the finish and the editor shows pickers for the second and third colour, with a small preview. In actions the extra colours go in `colors`, for example `colors: "#C8CCD2"` or `colors: "#FF6A2B,#B0207A"`.

**Piles.** Spools of the same brand, material, finish and colour that are not empty lie on one pile with their count (×3), the grams of all of them together and a bar for the spool in front (the one in a slot, otherwise the one with the least left; red under the warning limit). Tap the pile to open it and see every spool, tap it again to close it.

![The spool shelf: piles of identical spools, finishes from matte to stone, dual, tri-colour and gradient filament](https://raw.githubusercontent.com/spikerHC/bambu-auto-filament-organiser/main/docs/images/shelf.png)

| An open pile | Second and third colour in the spool editor |
|---|---|
| <img src="https://raw.githubusercontent.com/spikerHC/bambu-auto-filament-organiser/main/docs/images/pile-open.png" alt="A pile of three black spools opened to show each spool" width="520"> | <img src="https://raw.githubusercontent.com/spikerHC/bambu-auto-filament-organiser/main/docs/images/multicolour-editor.png" alt="Spool editor of a tri-colour filament with the extra colours and a preview" width="300"> |

On a wide screen (card wider than about 1200 px) the card splits into two columns, with the shelf across the whole width below. To give the card the whole page, put it in its own view with the view type **Panel (single card)**. In a Sections view it takes the full width of its section. More examples are in [`examples/dashboard-card.yaml`](examples/dashboard-card.yaml).

## QR and NFC labels

1. Open a spool on the shelf and tap **QR / NFC**. Print the label (a small label printer or plain paper and tape both work) and stick it on the spool.
2. Or write the tag shown under the code (for example `bfo-a1b2c3d4e5f6`) to an NFC sticker in Home Assistant: **Settings → Tags → Add tag**, enter the tag as its id, open it in the Home Assistant app on your phone and choose **Write tag**.
3. When you put the spool into the AMS, scan the label with the Home Assistant app. A notification on the phone that scanned it lists the slots (the free slot that reports the same material first). Tap the slot and the spool is assigned.

**All labels at once.** When you set up your stock, tap **Labels** on the shelf. All spools in stock are ticked (untick the ones you do not need) and you choose the layout: an **A4 sheet** with 3 × 8 labels to cut apart (or to print on A4 sticker paper), or a **label printer** with one 62 × 29 mm label per spool. Each label has the QR code, the spool code, the colours, the name, the brand and the weight.

![An A4 sheet of spool labels with QR codes](https://raw.githubusercontent.com/spikerHC/bambu-auto-filament-organiser/main/docs/images/labels-sheet.png)

The notification goes to the phone that scanned the tag. If Home Assistant cannot tell which phone it was, it goes to the phones chosen under *Mobile notifications* in the integration options. The code printed on an older label (for example `A-BLA-BL`) works as a tag too.

## Import from the Bambu Filament Manager

1. Install **ha-bambulab 3.0** or newer (at the time of writing a beta: in HACS open *Bambu Lab*, ⋮ → *Redownload* and turn on *Show beta versions*). The printer has to be connected through the Bambu cloud.
2. **Settings → Devices & services → Add integration → Bambu Lab** and choose **Filament Inventory**. It uses the Bambu account of your printer; no extra login. A *Filament inventory* sensor appears.
3. On the shelf tap **Bambu Filament Manager**. Tick the spools to add and press **Import**.

Spools that look like ones you already have (same material, colour and brand) are not added unless you tick them; they are only linked, so the next import skips them. Your weights always win: where the Filament Manager has a different weight, the preview shows it and your value is kept. **Undo last import** removes the spools the last import added, except the ones you already used in a print or put into a slot. The same is available as the actions `filament_manager_preview`, `filament_manager_import` and `filament_manager_undo`.

**Daily check.** Turn on *Check the Bambu Filament Manager every day* in the options. Once a day (10:00) new spools there are looked for. Nothing is added on its own: you get a notification with an **Add them** button on your phone, or you add them on the shelf as above. Each spool is offered only once.

## Send spools to Bambu Studio

The other way round: spools of this inventory that the Bambu Filament Manager does not have yet are created there, so **Bambu Studio and Bambu Handy show them**.

1. The printer has to be connected through the **Bambu cloud** in ha-bambulab (not LAN only). No extra login: the Bambu account of the printer is used.
2. Open **Bambu Filament Manager** on the shelf. **Import first**: spools that are already in the Filament Manager are then only linked, not created twice.
3. Press **Send N spools** under *Send to Bambu Studio*.

Every spool sent is linked: it is never sent twice and the import skips it. Each spool gets a Bambu Studio slicer profile (the Bambu Lab profile of the same line, else the Generic profile of the material, e.g. Generic PETG for a Sunlu PETG): Bambu Studio only offers spools with a profile when you set up an AMS slot. With everything sent, the button becomes *Sync with Bambu Studio* and adds the profile to spools sent without one. With *Keep the weights in Bambu Studio up to date* in the options, the remaining grams of sent spools are written to the Filament Manager after every print, weighing and undo. The same is available as the action `filament_manager_export`.

This uses the **unofficial** Bambu cloud API and may stop working when Bambu changes it. The requests follow [ha-bambu-filaments](https://github.com/Timmes123/ha-bambu-filaments) by Timmes123 (MIT licence).

## Spool codes

`<material><variant>-<colour>-<brand>[-n]`

- **Material:** A = PLA, G = PETG, L = PCTG, T = TPU, B = ABS, S = ASA, C = PC, N = PA (N6 = PA6, N12 = PA12, NH = PAHT), Q = PPA, E = PET, F = PPS, Y = PP, M = POM, K = PEEK, J = PEKK, I = PEI, V = PVA, O = BVOH, H = HIPS. Materials of your own use the code start you give them.
- **Variant:** P = PLA+, K = carbon fibre, F = glass fibre, B = PC-ABS, H = HF, M = matte, S = silk, W = wood, R = marble, G = galaxy, D = rainbow, N = neon, C = clear. Stone, dual, tri-colour and gradient have no letter of their own.
- **Colour:** the first three letters of the colour name. Colour names in Chinese, Japanese or Russian get English letters (黑色 → `BLA`, 赤 → `RED`).
- **Brand:** the brand abbreviation (BL = Bambu Lab, PRU = Prusament, POL = Polymaker, SUN = Sunlu …), left out for spools without a brand.
- A second full spool of the same colour and brand gets `-2`.

The code is created when you leave the code field empty. Brands of your own get an abbreviation made from the name, which you can change under **Brands** on the shelf or with the `set_brand` action. When you pick another brand for a spool with an automatic code, the code follows (`A-ORA` becomes `A-ORA-ALZ`); the old code printed on a label still finds the spool.

## Entities

| Entity | Meaning |
|---|---|
| `sensor.filament_slot_1` …, `sensor.filament_slot_2_1` …, `sensor.filament_slot_ht1` …, `sensor.filament_slot_ext`, `sensor.filament_slot_ext2` | grams left on the spool in the slot, attributes: code, material, colour, brand, AMS report |
| `select.filament_slot_N_spool` | which spool from the inventory is in the slot |
| `binary_sensor.filament_slot_N_check` | on when the AMS reports a different filament than the inventory |
| `sensor.filament_stock` | grams in stock, all spools in the attributes |
| `sensor.filament_low` | number of colours at or under the limit, list in the attributes |
| `sensor.filament_last_print` | grams of the last print, split per spool |
| `sensor.filament_print_count`, `sensor.filament_unassigned` | recorded prints, grams that could not be matched to a slot |
| `sensor.filament_print_cost` | expected cost of the running print, otherwise the cost of the last one (filament, energy, average electricity price and its source in the attributes) |
| `sensor.filament_month_usage`, `sensor.filament_month_cost` | grams and cost of the prints this month (reset on the 1st, last 12 months in the attributes) |

## Actions

`add_spool`, `update_spool`, `remove_spool`, `assign_slot`, `weigh_spool`, `set_empty_spool_weight`, `set_brand`, `set_material`, `import_spools`, `add_spool_from_slot`, `filament_manager_preview`, `filament_manager_import`, `filament_manager_undo`, `filament_manager_export`, `revert_print`, `get_inventory` (all under `bambu_filament_organiser.`). With several printers, the slot actions take an optional `printer` (its name or serial number); without it the first printer is used. They are described in **Developer tools → Actions**.

## Events

- `bambu_filament_organiser_print_recorded` after every counted print
- `bambu_filament_organiser_low_filament` when a colour drops under the limit
- `bambu_filament_organiser_not_enough_filament` when a print starts and a spool has less filament than it needs (`job`, `slots` with `slot`, `needed_g`, `left_g`)

## How the grams are found

1. the per-slot weights ha-bambulab publishes on the *print weight* sensor (from the slicer),
2. otherwise the single slot in the AMS mapping of the job,
3. otherwise the single slot that was active during the print,
4. otherwise the grams are recorded as *without slot* and you get a notification.

The grams are an estimate: the slicer weight is calculated, not measured, and a stopped print is counted by its progress (time, not filament). For an exact check, put the spool on a kitchen scale and use **Weigh** in the spool details; the empty spool weight is subtracted and the remaining grams are set to the real value. A wrong print can be taken back with the undo button in the print history.

## Limitations

- Bambu Lab printers only.
- The printer is never controlled. AMS slot settings (type, colour) are still set in Bambu Studio or Bambu Handy.

## Help and feedback

Found a bug or missing a feature? Open an [issue](https://github.com/spikerHC/bambu-auto-filament-organiser/issues). Corrections to the translations are welcome too.

## License

MIT

QR codes on spool labels are made with [qrcode-generator](https://github.com/kazuhikoarase/qrcode-generator) by Kazuhiko Arase (MIT).
