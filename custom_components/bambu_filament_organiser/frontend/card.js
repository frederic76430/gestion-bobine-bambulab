// Gestion bobine Bambu Lab – dashboard card (also used by the side panel)
// type: custom:bambu-filament-organiser-card
// sections: [printer, ams, code, low, shelf, history]   (default: all)
const DOMAIN = "bambu_filament_organiser";
const TAG = "bambu-filament-organiser-card";
const MATERIALS = ["PLA","PLA+","PLA Matte","PLA Silk","PLA Wood","PLA Marble","PLA-CF","PLA HF","PETG","PETG HF","PETG-CF","PCTG","TPU",
  "ABS","ABS-GF","ASA","ASA-CF","PC","PC-CF","PC-ABS","PA","PA-CF","PA6-CF","PA6-GF","PA12-CF","PAHT-CF","PPA-CF","PET-CF","PPS","PPS-CF","PP","PP-GF","POM",
  "PEEK","PEKK","PEI","PVA","BVOH","HIPS","Other"];
const MAT_GROUPS = ["basic","tech","hot","support","own","other"];
const SCHEMES = ["default","bambu","bambu_light"];
// what a material needs: enclosure, hardened nozzle, drying, a high temperature printer
function matNeeds(m) {
  const n = String(m?.name || "").toUpperCase(), out = [];
  if (m?.group === "hot") out.push("hot"); else if (m?.group === "tech") out.push("enclosure");
  if (/CF|GF/.test(n)) out.push("hardened");
  if (/^(PA|PPA|PC(?!TG)|PVA|BVOH|TPU|PET-CF|PEEK|PEKK|PEI)/.test(n)) out.push("dry");
  return out;
}
const FINISHES = ["","matte","silk","wood","marble","stone","galaxy","rainbow","neon","clear","dual","tri","gradient"];
const ALL_SECTIONS = ["printer","ams","code","low","shelf","history"];
const RUNNING = ["running","pause","prepare","slicing","init"];

const L = {
  en: {title:"Filament Organiser", stats:"Statistics", allTime:"All time", dried:"Dried", driedToday:"Today", dryDue:"Dry it", daysAgo:"{n} days ago", humidity:"Humidity", noData:"No prints in this period", labels:"Labels", labelsT:"Print labels", labelsHint:"Labels with a QR code for the ticked spools. Print them on a sheet and cut them apart, or one by one on a label printer.", sheet:"A4 sheet (3 × 8)", roll:"Label printer (one per label)", selAll:"All", selNone:"None", third:"Third colour", collapse:"Collapse", fmSimilar:"a similar spool is in stock", printersL:"Printers", groupBy:"Group by", byMat:"Material", byBrand:"Brand", allBrands:"All brands", noBrand:"No brand", fm:"Bambu Filament Manager", fmHint:"Spools from the Filament Manager in Bambu Handy or Bambu Studio. Nothing in your stock is overwritten: spools you already have keep their weight. Tick what should be added.", fmNew:"New spools", fmSame:"Probably already in stock", fmSameHint:"Tick to add it anyway as another spool. Unticked, it is only linked to your spool.", fmLinked:"{n} spools were imported before and are skipped.", fmDiff:"Weights differ, your weight is kept", fmDone:"Added {a}, linked {l}.", fmUndo:"Undo last import", fmUndone:"Removed {r} spools, {k} kept because they were used meanwhile.", fmNothing:"Nothing new to import.", fmExport:"Send to Bambu Studio", fmExportHint:"Both ways with the Bambu account of your printer: spools created in Bambu Studio come here, spools of this inventory go there, spools deleted there are archived here, spools emptied there are marked empty here, and the weights of Home Assistant are written there.", fmExportN:"{n} spools are not in Bambu Studio yet.", fmExportDone:"Sent {a} spools to Bambu Studio.", fmExportNone:"Every spool in stock is already in Bambu Studio.", fmExportUnlinked:"Created but not linked (check them in Bambu Studio): {c}", fmExportGo:"Send {n} spools", cardDesc:"Live print, AMS slots, spool codes, colours running low and the spool shelf.", hdrSyncOk:"Bambu Studio synced {t}", hdrSyncNever:"Bambu Studio: never synced", hdrSyncErr:"Bambu Studio sync failed", hdrSyncLogin:"Bambu Studio: login refused", hdrSync:"Sync", hdrSyncing:"Syncing…", hdrLow1:"1 colour running low", hdrLowN:"{n} colours running low", hdrCheck1:"1 slot to check", hdrCheckN:"{n} slots to check", fmExportSync:"Sync with Bambu Studio", fmExportProfiles:"{p} spools linked to a Bambu Studio profile: they can now be picked for an AMS slot.", fmExportWeights:"{w} weights corrected in Bambu Studio.", fmExportUpToDate:"Bambu Studio is up to date.", fmExportArchived:"Deleted in Bambu Studio, archived here: {c}", fmSyncImported:"{n} spools imported from Bambu Studio.", fmSyncEmptied:"Emptied in Bambu Studio, marked empty here: {c}", label:"QR / NFC", labelHint:"Stick the label on the spool. Scan the QR code with the Home Assistant app, or write tag {id} to an NFC sticker. After scanning, your phone asks which slot the spool went into.", print:"Print", copyTag:"Copy tag", copied:"Copied", printer:"Printer", ams:"AMS and external spool", low:"Running low", shelf:"Spool shelf", history:"Prints", code:"Spool code",
    add:"Add spool", edit:"Edit", weigh:"Weigh", save:"Save", cancel:"Cancel", del:"Delete", archive:"Archive", close:"Close", search:"Search colour, brand, code…",
    none:"— no spool —", reports:"In AMS", unknown:"The AMS reports {t}, but the slot has no spool from stock.", changed:"The AMS reports a different colour than {n}. Was the spool swapped?",
    isIt:"Is it {n}?", addAms:"New spool from AMS", empty:"Empty", showEmpty:"empty", showArchived:"archived", restore:"Restore", archivedL:"Archived", gross:"Weight on scale (g)", tare:"Empty spool (g)", remember:"Remember for brand",
    result:"Remaining", revert:"Revert", reverted:"reverted", unassigned:"without slot", printing:"printing", spools:"spools", value:"value",
    noSpools:"No spools yet. Add the first one.", confirmDel:"Delete this spool for good?", estimate:"estimate",
    scaleHint:"Put the spool on the scale and type the weight. The remaining filament is calculated from the empty spool weight.", byScale:"By weight {r} left ({g} − {t} empty spool)",
    cost:"print cost", lastCost:"last print cost", costMat:"filament", costEnergy:"energy", measured:"measured", guessed:"spool without price, average used",
    brands:"Brands", newBrand:"+ New brand…", brandName:"Brand name", abbr:"Code abbreviation", abbrHint:"Added to the spool code, e.g. A-BLA-{a}.", brandsHint:"Tap a brand to change its abbreviation or empty spool weight, or type a new brand.",
    exportCsv:"Export CSV", importCsv:"Import CSV", importTitle:"Import spools from CSV", importHint:"A CSV file with a header row: code, brand, material, finish, color_name, color, net_g, remaining_g, tare_g, price, location, low_g, note. A file from Export CSV fits as it is. Empty cells leave the value as it is.", importFound:"{n} spools in the file: {a} new, {u} already in stock.", updateExisting:"Update spools that are already in stock", doImport:"Import", importDone:"Added {a}, updated {u}, skipped {s}.", importRow:"Row {r}: {e}", importNone:"No spools found in the file.", month:"This month", printsN:"prints",
    tareSrc:{spool:"weighed for this spool", brand:"weighed for the brand", web:"known value for the brand (±10 g)", generic:"generic estimate"},
    all:"All", slot:"Slot", nothing:"Nothing printed yet.", ext:"External",
    st:{running:"Printing", pause:"Paused", prepare:"Preparing", slicing:"Slicing", init:"Starting", finish:"Finished", failed:"Failed", idle:"Idle", offline:"Offline", unknown:"Unknown"},
    left:"left", doneAt:"done at", perJob:"grams for the job", needs:"still needed", nozzle:"nozzle", bed:"bed", target:"target", layer:"layer",
    notEnough:"Not enough: about {g} g missing", feeds:"feeds {s}", materials:"Materials", newMaterial:"+ New material", matName:"Material name", codeStart:"Code start", codeStartHint:"Codes of this material start with {p}, e.g. {p}-BLA-BL", matsHint:"Built-in materials and materials of your own. Click a material of your own to change the start of its code.", removeMat:"Remove", grp:{basic:"Everyday", tech:"Engineering (enclosed printer)", hot:"High temperature", support:"Support", own:"Your own", other:"Other"}, need:{enclosure:"best in an enclosed printer", hardened:"hardened nozzle", dry:"dry before printing", hot:"needs a high-temperature printer"}, scheme:"Colour scheme", schemes:{default:"Home Assistant", bambu:"Bambu dark", bambu_light:"Bambu light"}, sectionsL:"Sections", cardTitle:"Title", bySlot:"By slot · on spool / still needed",
    codePh:"Spool code, e.g. A-BLA-BL-2", codeHint:"Type the code from the spool label to find it and put it into a slot.", notFound:"Spool {c} is not in stock.",
    newWithCode:"Add new spool {c}", toSlot:"Into slot", inSlot:"in {s}", allAbove:"All colours are above {g}.", spool1:"spool", spoolsN:"spools", fromAms:"Load from AMS"},
  sk: {title:"Filament Organiser", stats:"Štatistiky", allTime:"Celé obdobie", dried:"Sušená", driedToday:"Dnes", dryDue:"Vysušiť", daysAgo:"pred {n} dňami", humidity:"Vlhkosť", noData:"V tomto období nie sú žiadne tlače", labels:"Štítky", labelsT:"Tlač štítkov", labelsHint:"Štítky s QR kódom pre označené cievky. Vytlačte ich na hárok a rozstrihajte, alebo po jednom na tlačiarni štítkov.", sheet:"Hárok A4 (3 × 8)", roll:"Tlačiareň štítkov (po jednom)", selAll:"Všetky", selNone:"Žiadne", third:"Tretia farba", collapse:"Zbaliť", fmSimilar:"podobná cievka už je v sklade", printersL:"Tlačiarne", groupBy:"Zoskupiť podľa", byMat:"Materiál", byBrand:"Výrobca", allBrands:"Všetci výrobcovia", noBrand:"Bez výrobcu", fm:"Bambu Filament Manager", fmHint:"Cievky z Filament Managera v Bambu Handy alebo Bambu Studiu. Nič vo vašom sklade sa neprepíše: cievky, ktoré už máte, si nechajú svoje gramy. Zaškrtnite, čo sa má pridať.", fmNew:"Nové cievky", fmSame:"Pravdepodobne už sú v sklade", fmSameHint:"Zaškrtnite, ak ju chcete aj tak pridať ako ďalšiu cievku. Nezaškrtnutá sa len prepojí s vašou cievkou.", fmLinked:"{n} cievok už bolo importovaných a preskočia sa.", fmDiff:"Gramy sa líšia, ostanú vaše", fmDone:"Pridané {a}, prepojené {l}.", fmUndo:"Vrátiť posledný import", fmUndone:"Odstránených {r} cievok, {k} ostalo, lebo sa medzitým použili.", fmNothing:"Nič nové na import.", fmExport:"Poslať do Bambu Studia", fmExportHint:"Oboma smermi s Bambu účtom tlačiarne: cievky vytvorené v Bambu Studiu prídu sem, cievky z tohto skladu sa tam vytvoria, tam zmazané sa tu archivujú, tam vyprázdnené sa tu označia ako prázdne a gramy z Home Assistanta sa tam zapíšu.", fmExportN:"{n} cievok ešte nie je v Bambu Studiu.", fmExportDone:"Do Bambu Studia poslaných {a} cievok.", fmExportNone:"Všetky cievky v sklade už sú v Bambu Studiu.", fmExportUnlinked:"Vytvorené, ale neprepojené (skontrolujte v Bambu Studiu): {c}", fmExportGo:"Poslať {n} cievok", cardDesc:"Prebiehajúca tlač, sloty AMS, kódy cievok, dochádzajúce farby a polica cievok.", hdrSyncOk:"Bambu Studio synchronizované {t}", hdrSyncNever:"Bambu Studio: ešte nesynchronizované", hdrSyncErr:"Synchronizácia s Bambu Studiom zlyhala", hdrSyncLogin:"Bambu Studio: prihlásenie odmietnuté", hdrSync:"Synchronizovať", hdrSyncing:"Synchronizujem…", hdrLow1:"1 farba dochádza", hdrLowN:"{n} farieb dochádza", hdrCheck1:"1 slot na kontrolu", hdrCheckN:"{n} slotov na kontrolu", fmExportSync:"Synchronizovať s Bambu Studiom", fmExportProfiles:"{p} cievok prepojených s profilom Bambu Studia: teraz ich možno vybrať pre slot AMS.", fmExportWeights:"{w} hmotností opravených v Bambu Studiu.", fmExportUpToDate:"Bambu Studio je aktuálne.", fmExportArchived:"Zmazané v Bambu Studiu, tu archivované: {c}", fmSyncImported:"Z Bambu Studia naimportovaných {n} cievok.", fmSyncEmptied:"Vyprázdnené v Bambu Studiu, tu označené ako prázdne: {c}", label:"QR / NFC", labelHint:"Nalepte štítok na cievku. QR kód naskenujte aplikáciou Home Assistant alebo zapíšte tag {id} na NFC nálepku. Po naskenovaní sa vás telefón opýta, do ktorého slotu ste cievku vložili.", print:"Tlačiť", copyTag:"Kopírovať tag", copied:"Skopírované", printer:"Tlačiareň", ams:"AMS a vonkajšia cievka", low:"Dochádza", shelf:"Polica cievok", history:"Tlače", code:"Kód cievky",
    add:"Pridať cievku", edit:"Upraviť", weigh:"Odvážiť", save:"Uložiť", cancel:"Zrušiť", del:"Zmazať", archive:"Archivovať", close:"Zavrieť", search:"Hľadať farbu, výrobcu, kód…",
    none:"— nepriradené —", reports:"V AMS", unknown:"AMS hlási {t}, ale slot nemá cievku zo skladu.", changed:"AMS hlási inú farbu ako {n}. Bola cievka vymenená?",
    isIt:"Je to {n}?", addAms:"Nová cievka podľa AMS", empty:"Prázdna", showEmpty:"prázdne", showArchived:"archivované", restore:"Obnoviť", archivedL:"Archivovaná", gross:"Váha na váhe (g)", tare:"Prázdna cievka (g)", remember:"Zapamätať pre výrobcu",
    result:"Zostatok", revert:"Vrátiť", reverted:"vrátené", unassigned:"bez slotu", printing:"tlačí", spools:"cievok", value:"hodnota",
    noSpools:"Zatiaľ žiadne cievky. Pridaj prvú.", confirmDel:"Natrvalo zmazať túto cievku?", estimate:"odhad",
    scaleHint:"Polož cievku na váhu a zadaj, koľko ukazuje. Zostatok sa vypočíta podľa váhy prázdnej cievky.", byScale:"Podľa váhy zostáva {r} ({g} − {t} prázdna cievka)",
    cost:"cena tlače", lastCost:"cena poslednej tlače", costMat:"filament", costEnergy:"energia", measured:"merané", guessed:"cievka bez ceny, použitý priemer",
    brands:"Výrobcovia", newBrand:"+ Nový výrobca…", brandName:"Názov výrobcu", abbr:"Skratka v kóde", abbrHint:"Pridá sa do kódu cievky, napr. A-CIE-{a}.", brandsHint:"Klikni na výrobcu a zmeň jeho skratku alebo váhu prázdnej cievky, alebo napíš nového.",
    exportCsv:"Export CSV", importCsv:"Import CSV", importTitle:"Import cievok z CSV", importHint:"Súbor CSV s hlavičkou: code, brand, material, finish, color_name, color, net_g, remaining_g, tare_g, price, location, low_g, note. Súbor z Export CSV sedí tak, ako je. Prázdne bunky hodnotu nemenia.", importFound:"V súbore je {n} cievok: {a} nových, {u} už je v sklade.", updateExisting:"Aktualizovať cievky, ktoré už sú v sklade", doImport:"Importovať", importDone:"Pridané {a}, aktualizované {u}, preskočené {s}.", importRow:"Riadok {r}: {e}", importNone:"V súbore sa nenašli žiadne cievky.", month:"Tento mesiac", printsN:"tlačí",
    tareSrc:{spool:"odvážená pri tejto cievke", brand:"odvážená pre výrobcu", web:"známa hodnota výrobcu (±10 g)", generic:"bežný odhad"},
    all:"Všetky", slot:"Slot", nothing:"Zatiaľ žiadna tlač.", ext:"Vonkajšia",
    st:{running:"Tlačí", pause:"Pozastavené", prepare:"Pripravuje", slicing:"Slicuje", init:"Spúšťa", finish:"Dokončené", failed:"Zlyhalo", idle:"Nečinná", offline:"Offline", unknown:"Neznámy"},
    left:"zostáva", doneAt:"hotové o", perJob:"gramov na úlohu", needs:"ešte spotrebuje", nozzle:"tryska", bed:"podložka", target:"cieľ", layer:"vrstva",
    notEnough:"Nevystačí: chýba asi {g} g", feeds:"podáva {s}", materials:"Materiály", newMaterial:"+ Nový materiál", matName:"Názov materiálu", codeStart:"Začiatok kódu", codeStartHint:"Kódy tohto materiálu začínajú {p}, napr. {p}-CIE-BL", matsHint:"Vstavané materiály a tvoje vlastné. Klikni na vlastný materiál a zmeníš začiatok jeho kódu.", removeMat:"Odstrániť", grp:{basic:"Bežné", tech:"Technické (uzavretá tlačiareň)", hot:"Vysokoteplotné", support:"Podporné", own:"Vlastné", other:"Iné"}, need:{enclosure:"najlepšie v uzavretej tlačiarni", hardened:"kalená tryska", dry:"pred tlačou vysušiť", hot:"potrebuje vysokoteplotnú tlačiareň"}, scheme:"Farebná schéma", schemes:{default:"Home Assistant", bambu:"Bambu tmavá", bambu_light:"Bambu svetlá"}, sectionsL:"Sekcie", cardTitle:"Nadpis", bySlot:"Podľa slotov · na cievke / ešte treba",
    codePh:"Kód cievky, napr. A-CIE-BL-2", codeHint:"Zadaj kód zo štítku cievky, nájdeš ju a vložíš do slotu.", notFound:"Cievka {c} nie je v sklade.",
    newWithCode:"Pridať novú cievku {c}", toSlot:"Do slotu", inSlot:"v {s}", allAbove:"Všetky farby sú nad limitom {g}.", spool1:"cievka", spoolsN:"cievok", fromAms:"Načítať z AMS"},
  cs: {title:"Filament Organiser", stats:"Statistiky", allTime:"Celé období", dried:"Sušená", driedToday:"Dnes", dryDue:"Vysušit", daysAgo:"před {n} dny", humidity:"Vlhkost", noData:"V tomto období nejsou žádné tisky", labels:"Štítky", labelsT:"Tisk štítků", labelsHint:"Štítky s QR kódem pro označené cívky. Vytiskněte je na arch a rozstříhejte, nebo po jednom na tiskárně štítků.", sheet:"Arch A4 (3 × 8)", roll:"Tiskárna štítků (po jednom)", selAll:"Všechny", selNone:"Žádné", third:"Třetí barva", collapse:"Sbalit", fmSimilar:"podobná cívka už je na skladě", printersL:"Tiskárny", groupBy:"Seskupit podle", byMat:"Materiál", byBrand:"Výrobce", allBrands:"Všichni výrobci", noBrand:"Bez výrobce", fm:"Bambu Filament Manager", fmHint:"Cívky z Filament Manageru v Bambu Handy nebo Bambu Studiu. Nic ve vašem skladu se nepřepíše: cívky, které už máte, si nechají své gramy. Zaškrtněte, co se má přidat.", fmNew:"Nové cívky", fmSame:"Pravděpodobně už jsou na skladě", fmSameHint:"Zaškrtněte, pokud ji chcete přesto přidat jako další cívku. Nezaškrtnutá se jen propojí s vaší cívkou.", fmLinked:"{n} cívek už bylo importováno a přeskočí se.", fmDiff:"Gramy se liší, zůstanou vaše", fmDone:"Přidáno {a}, propojeno {l}.", fmUndo:"Vrátit poslední import", fmUndone:"Odstraněno {r} cívek, {k} zůstalo, protože se mezitím použily.", fmNothing:"Nic nového k importu.", fmExport:"Poslat do Bambu Studia", fmExportHint:"Oběma směry s Bambu účtem tiskárny: cívky vytvořené v Bambu Studiu přijdou sem, cívky z tohoto skladu se tam vytvoří, tam smazané se zde archivují, tam vyprázdněné se zde označí jako prázdné a gramy z Home Assistantu se tam zapíší.", fmExportN:"{n} cívek ještě není v Bambu Studiu.", fmExportDone:"Do Bambu Studia posláno {a} cívek.", fmExportNone:"Všechny cívky na skladě už jsou v Bambu Studiu.", fmExportUnlinked:"Vytvořené, ale nepropojené (zkontrolujte v Bambu Studiu): {c}", fmExportGo:"Poslat {n} cívek", cardDesc:"Probíhající tisk, sloty AMS, kódy cívek, docházející barvy a police cívek.", hdrSyncOk:"Bambu Studio synchronizováno {t}", hdrSyncNever:"Bambu Studio: zatím nesynchronizováno", hdrSyncErr:"Synchronizace s Bambu Studiem selhala", hdrSyncLogin:"Bambu Studio: přihlášení odmítnuto", hdrSync:"Synchronizovat", hdrSyncing:"Synchronizuji…", hdrLow1:"1 barva dochází", hdrLowN:"{n} barev dochází", hdrCheck1:"1 slot ke kontrole", hdrCheckN:"{n} slotů ke kontrole", fmExportSync:"Synchronizovat s Bambu Studiem", fmExportProfiles:"{p} cívek propojeno s profilem Bambu Studia: nyní je lze vybrat pro slot AMS.", fmExportWeights:"{w} hmotností opraveno v Bambu Studiu.", fmExportUpToDate:"Bambu Studio je aktuální.", fmExportArchived:"Smazané v Bambu Studiu, zde archivované: {c}", fmSyncImported:"Z Bambu Studia naimportováno {n} cívek.", fmSyncEmptied:"Vyprázdněné v Bambu Studiu, zde označené jako prázdné: {c}", label:"QR / NFC", labelHint:"Nalepte štítek na cívku. QR kód naskenujte aplikací Home Assistant nebo zapište tag {id} na NFC samolepku. Po naskenování se vás telefon zeptá, do kterého slotu jste cívku vložili.", print:"Tisknout", copyTag:"Kopírovat tag", copied:"Zkopírováno", printer:"Tiskárna", ams:"AMS a externí cívka", low:"Dochází", shelf:"Police cívek", history:"Tisky", code:"Kód cívky",
    add:"Přidat cívku", edit:"Upravit", weigh:"Zvážit", save:"Uložit", cancel:"Zrušit", del:"Smazat", archive:"Archivovat", close:"Zavřít", search:"Hledat barvu, výrobce, kód…",
    none:"— nepřiřazeno —", reports:"V AMS", unknown:"AMS hlásí {t}, ale slot nemá cívku ze skladu.", changed:"AMS hlásí jinou barvu než {n}. Byla cívka vyměněna?",
    isIt:"Je to {n}?", addAms:"Nová cívka podle AMS", empty:"Prázdná", showEmpty:"prázdné", showArchived:"archivované", restore:"Obnovit", archivedL:"Archivovaná", gross:"Hmotnost na váze (g)", tare:"Prázdná cívka (g)", remember:"Zapamatovat pro výrobce",
    result:"Zbývá", revert:"Vrátit", reverted:"vráceno", unassigned:"bez slotu", printing:"tiskne", spools:"cívek", value:"hodnota",
    noSpools:"Zatím žádné cívky. Přidejte první.", confirmDel:"Trvale smazat tuto cívku?", estimate:"odhad",
    scaleHint:"Polož cívku na váhu a zadej, kolik ukazuje. Zbytek se spočítá podle hmotnosti prázdné cívky.", byScale:"Podle váhy zbývá {r} ({g} − {t} prázdná cívka)",
    cost:"cena tisku", lastCost:"cena posledního tisku", costMat:"filament", costEnergy:"energie", measured:"měřeno", guessed:"cívka bez ceny, použit průměr",
    brands:"Výrobci", newBrand:"+ Nový výrobce…", brandName:"Název výrobce", abbr:"Zkratka v kódu", abbrHint:"Přidá se do kódu cívky, např. A-CER-{a}.", brandsHint:"Klikni na výrobce a změň jeho zkratku nebo hmotnost prázdné cívky, nebo napiš nového.",
    exportCsv:"Export CSV", importCsv:"Import CSV", importTitle:"Import cívek z CSV", importHint:"Soubor CSV s hlavičkou: code, brand, material, finish, color_name, color, net_g, remaining_g, tare_g, price, location, low_g, note. Soubor z Export CSV sedí tak, jak je. Prázdné buňky hodnotu nemění.", importFound:"V souboru je {n} cívek: {a} nových, {u} už je na skladě.", updateExisting:"Aktualizovat cívky, které už jsou na skladě", doImport:"Importovat", importDone:"Přidáno {a}, aktualizováno {u}, přeskočeno {s}.", importRow:"Řádek {r}: {e}", importNone:"V souboru nebyly nalezeny žádné cívky.", month:"Tento měsíc", printsN:"tisků",
    tareSrc:{spool:"zvážená u této cívky", brand:"zvážená pro výrobce", web:"známá hodnota výrobce (±10 g)", generic:"běžný odhad"},
    all:"Všechny", slot:"Slot", nothing:"Zatím žádný tisk.", ext:"Externí",
    st:{running:"Tiskne", pause:"Pozastaveno", prepare:"Připravuje", slicing:"Sliceuje", init:"Spouští", finish:"Dokončeno", failed:"Selhalo", idle:"Nečinná", offline:"Offline", unknown:"Neznámý"},
    left:"zbývá", doneAt:"hotovo v", perJob:"gramů na úlohu", needs:"ještě spotřebuje", nozzle:"tryska", bed:"podložka", target:"cíl", layer:"vrstva",
    notEnough:"Nevystačí: chybí asi {g} g", feeds:"podává {s}", materials:"Materiály", newMaterial:"+ Nový materiál", matName:"Název materiálu", codeStart:"Začátek kódu", codeStartHint:"Kódy tohoto materiálu začínají {p}, např. {p}-CER-BL", matsHint:"Vestavěné materiály a tvoje vlastní. Klikni na vlastní materiál a změníš začátek jeho kódu.", removeMat:"Odstranit", grp:{basic:"Běžné", tech:"Technické (uzavřená tiskárna)", hot:"Vysokoteplotní", support:"Podpůrné", own:"Vlastní", other:"Jiné"}, need:{enclosure:"nejlépe v uzavřené tiskárně", hardened:"kalená tryska", dry:"před tiskem vysušit", hot:"potřebuje vysokoteplotní tiskárnu"}, scheme:"Barevné schéma", schemes:{default:"Home Assistant", bambu:"Bambu tmavé", bambu_light:"Bambu světlé"}, sectionsL:"Sekce", cardTitle:"Nadpis", bySlot:"Podle slotů · na cívce / ještě potřeba",
    codePh:"Kód cívky, např. A-CER-BL-2", codeHint:"Zadejte kód ze štítku cívky, najdete ji a vložíte do slotu.", notFound:"Cívka {c} není na skladě.",
    newWithCode:"Přidat novou cívku {c}", toSlot:"Do slotu", inSlot:"v {s}", allAbove:"Všechny barvy jsou nad limitem {g}.", spool1:"cívka", spoolsN:"cívek", fromAms:"Načíst z AMS"},
  de: {title:"Filament Organiser", stats:"Statistik", allTime:"Gesamter Zeitraum", dried:"Getrocknet", driedToday:"Heute", dryDue:"Trocknen", daysAgo:"vor {n} Tagen", humidity:"Luftfeuchtigkeit", noData:"Keine Drucke in diesem Zeitraum", labels:"Etiketten", labelsT:"Etiketten drucken", labelsHint:"Etiketten mit QR-Code für die markierten Spulen. Auf einem Bogen drucken und ausschneiden, oder einzeln auf einem Etikettendrucker.", sheet:"A4-Bogen (3 × 8)", roll:"Etikettendrucker (einzeln)", selAll:"Alle", selNone:"Keine", third:"Dritte Farbe", collapse:"Einklappen", fmSimilar:"eine ähnliche Spule ist im Lager", printersL:"Drucker", groupBy:"Gruppieren nach", byMat:"Material", byBrand:"Hersteller", allBrands:"Alle Hersteller", noBrand:"Ohne Hersteller", fm:"Bambu Filament Manager", fmHint:"Spulen aus dem Filament Manager in Bambu Handy oder Bambu Studio. In Ihrem Lager wird nichts überschrieben: vorhandene Spulen behalten ihr Gewicht. Haken Sie an, was hinzugefügt werden soll.", fmNew:"Neue Spulen", fmSame:"Wahrscheinlich schon im Lager", fmSameHint:"Anhaken, um sie trotzdem als weitere Spule hinzuzufügen. Ohne Haken wird sie nur mit Ihrer Spule verknüpft.", fmLinked:"{n} Spulen wurden schon importiert und werden übersprungen.", fmDiff:"Gewichte weichen ab, Ihr Gewicht bleibt", fmDone:"Hinzugefügt {a}, verknüpft {l}.", fmUndo:"Letzten Import rückgängig", fmUndone:"{r} Spulen entfernt, {k} behalten, weil sie inzwischen benutzt wurden.", fmNothing:"Nichts Neues zu importieren.", fmExport:"An Bambu Studio senden", fmExportHint:"In beide Richtungen mit dem Bambu-Konto Ihres Druckers: in Bambu Studio angelegte Spulen kommen hierher, Spulen dieses Lagers werden dort angelegt, dort gelöschte hier archiviert, dort geleerte hier als leer markiert, und die Gewichte von Home Assistant dort geschrieben.", fmExportN:"{n} Spulen sind noch nicht in Bambu Studio.", fmExportDone:"{a} Spulen an Bambu Studio gesendet.", fmExportNone:"Alle Spulen im Lager sind schon in Bambu Studio.", fmExportUnlinked:"Angelegt, aber nicht verknüpft (in Bambu Studio prüfen): {c}", fmExportGo:"{n} Spulen senden", cardDesc:"Laufender Druck, AMS-Slots, Spulencodes, knappe Farben und das Spulenregal.", hdrSyncOk:"Bambu Studio abgeglichen {t}", hdrSyncNever:"Bambu Studio: noch nie abgeglichen", hdrSyncErr:"Abgleich mit Bambu Studio fehlgeschlagen", hdrSyncLogin:"Bambu Studio: Anmeldung abgelehnt", hdrSync:"Abgleichen", hdrSyncing:"Abgleich läuft…", hdrLow1:"1 Farbe wird knapp", hdrLowN:"{n} Farben werden knapp", hdrCheck1:"1 Slot prüfen", hdrCheckN:"{n} Slots prüfen", fmExportSync:"Mit Bambu Studio abgleichen", fmExportProfiles:"{p} Spulen mit einem Bambu-Studio-Profil verknüpft: sie können jetzt einem AMS-Slot zugewiesen werden.", fmExportWeights:"{w} Gewichte in Bambu Studio korrigiert.", fmExportUpToDate:"Bambu Studio ist aktuell.", fmExportArchived:"In Bambu Studio gelöscht, hier archiviert: {c}", fmSyncImported:"{n} Spulen aus Bambu Studio importiert.", fmSyncEmptied:"In Bambu Studio geleert, hier als leer markiert: {c}", label:"QR / NFC", labelHint:"Kleben Sie das Etikett auf die Spule. Scannen Sie den QR-Code mit der Home-Assistant-App oder schreiben Sie den Tag {id} auf einen NFC-Aufkleber. Nach dem Scannen fragt Ihr Handy, in welchen Slot die Spule kam.", print:"Drucken", copyTag:"Tag kopieren", copied:"Kopiert", printer:"Drucker", ams:"AMS und externe Spule", low:"Wird knapp", shelf:"Spulenregal", history:"Drucke", code:"Spulencode",
    add:"Spule hinzufügen", edit:"Bearbeiten", weigh:"Wiegen", save:"Speichern", cancel:"Abbrechen", del:"Löschen", archive:"Archivieren", close:"Schließen", search:"Farbe, Hersteller, Code suchen…",
    none:"— nicht zugeordnet —", reports:"Im AMS", unknown:"Das AMS meldet {t}, aber der Slot hat keine Spule aus dem Lager.", changed:"Das AMS meldet eine andere Farbe als {n}. Wurde die Spule gewechselt?",
    isIt:"Ist es {n}?", addAms:"Neue Spule laut AMS", empty:"Leer", showEmpty:"leere", showArchived:"archivierte", restore:"Wiederherstellen", archivedL:"Archiviert", gross:"Gewicht auf der Waage (g)", tare:"Leere Spule (g)", remember:"Für Hersteller merken",
    result:"Rest", revert:"Zurücknehmen", reverted:"zurückgenommen", unassigned:"ohne Slot", printing:"druckt", spools:"Spulen", value:"Wert",
    noSpools:"Noch keine Spulen. Lege die erste an.", confirmDel:"Diese Spule endgültig löschen?", estimate:"Schätzung",
    scaleHint:"Spule auf die Waage legen und das Gewicht eingeben. Der Rest wird mit dem Gewicht der leeren Spule berechnet.", byScale:"Laut Waage noch {r} ({g} − {t} leere Spule)",
    cost:"Druckkosten", lastCost:"Kosten letzter Druck", costMat:"Filament", costEnergy:"Energie", measured:"gemessen", guessed:"Spule ohne Preis, Durchschnitt verwendet",
    brands:"Hersteller", newBrand:"+ Neuer Hersteller…", brandName:"Name des Herstellers", abbr:"Kürzel im Code", abbrHint:"Wird an den Spulencode angehängt, z. B. A-SCH-{a}.", brandsHint:"Tippe auf einen Hersteller, um Kürzel oder Leerspulengewicht zu ändern, oder gib einen neuen ein.",
    exportCsv:"CSV exportieren", importCsv:"CSV importieren", importTitle:"Spulen aus CSV importieren", importHint:"Eine CSV-Datei mit Kopfzeile: code, brand, material, finish, color_name, color, net_g, remaining_g, tare_g, price, location, low_g, note. Eine Datei aus „CSV exportieren“ passt unverändert. Leere Zellen ändern den Wert nicht.", importFound:"{n} Spulen in der Datei: {a} neu, {u} schon im Lager.", updateExisting:"Spulen aktualisieren, die schon im Lager sind", doImport:"Importieren", importDone:"Hinzugefügt {a}, aktualisiert {u}, übersprungen {s}.", importRow:"Zeile {r}: {e}", importNone:"In der Datei wurden keine Spulen gefunden.", month:"Diesen Monat", printsN:"Drucke",
    tareSrc:{spool:"für diese Spule gewogen", brand:"für den Hersteller gewogen", web:"bekannter Herstellerwert (±10 g)", generic:"allgemeine Schätzung"},
    all:"Alle", slot:"Slot", nothing:"Noch nichts gedruckt.", ext:"Extern",
    st:{running:"Druckt", pause:"Pausiert", prepare:"Bereitet vor", slicing:"Slicing", init:"Startet", finish:"Fertig", failed:"Fehlgeschlagen", idle:"Bereit", offline:"Offline", unknown:"Unbekannt"},
    left:"verbleibend", doneAt:"fertig um", perJob:"Gramm für den Auftrag", needs:"noch benötigt", nozzle:"Düse", bed:"Bett", target:"Ziel", layer:"Schicht",
    notEnough:"Reicht nicht: es fehlen etwa {g} g", feeds:"fördert {s}", materials:"Materialien", newMaterial:"+ Neues Material", matName:"Materialname", codeStart:"Codeanfang", codeStartHint:"Codes dieses Materials beginnen mit {p}, z. B. {p}-SCH-BL", matsHint:"Eingebaute und eigene Materialien. Klicke auf ein eigenes Material, um seinen Codeanfang zu ändern.", removeMat:"Entfernen", grp:{basic:"Alltag", tech:"Technisch (geschlossener Drucker)", hot:"Hochtemperatur", support:"Stützmaterial", own:"Eigene", other:"Sonstiges"}, need:{enclosure:"am besten im geschlossenen Drucker", hardened:"gehärtete Düse", dry:"vor dem Druck trocknen", hot:"braucht einen Hochtemperaturdrucker"}, scheme:"Farbschema", schemes:{default:"Home Assistant", bambu:"Bambu dunkel", bambu_light:"Bambu hell"}, sectionsL:"Bereiche", cardTitle:"Titel", bySlot:"Nach Slot · auf der Spule / noch nötig",
    codePh:"Spulencode, z. B. A-SCH-BL-2", codeHint:"Gib den Code vom Spulenetikett ein, um sie zu finden und in einen Slot zu setzen.", notFound:"Spule {c} ist nicht im Lager.",
    newWithCode:"Neue Spule {c} anlegen", toSlot:"In Slot", inSlot:"in {s}", allAbove:"Alle Farben liegen über {g}.", spool1:"Spule", spoolsN:"Spulen", fromAms:"Aus AMS laden"},
  fr: {title:"Filament Organiser", stats:"Statistiques", allTime:"Toute la période", dried:"Séchée", driedToday:"Aujourd'hui", dryDue:"À sécher", daysAgo:"il y a {n} jours", humidity:"Humidité", noData:"Aucune impression sur cette période", labels:"Étiquettes", labelsT:"Imprimer les étiquettes", labelsHint:"Étiquettes avec code QR pour les bobines cochées. Imprimez-les sur une feuille et découpez-les, ou une par une sur une imprimante d'étiquettes.", sheet:"Feuille A4 (3 × 8)", roll:"Imprimante d'étiquettes (une par étiquette)", selAll:"Toutes", selNone:"Aucune", third:"Troisième couleur", collapse:"Replier", fmSimilar:"une bobine similaire est en stock", printersL:"Imprimantes", groupBy:"Grouper par", byMat:"Matériau", byBrand:"Marque", allBrands:"Toutes les marques", noBrand:"Sans marque", fm:"Bambu Filament Manager", fmHint:"Bobines du Filament Manager de Bambu Handy ou Bambu Studio. Rien n'est écrasé dans votre stock : les bobines existantes gardent leur poids. Cochez ce qui doit être ajouté.", fmNew:"Nouvelles bobines", fmSame:"Probablement déjà en stock", fmSameHint:"Cochez pour l'ajouter quand même comme une autre bobine. Non cochée, elle est seulement liée à votre bobine.", fmLinked:"{n} bobines ont déjà été importées et sont ignorées.", fmDiff:"Les poids diffèrent, votre poids est conservé", fmDone:"Ajoutées {a}, liées {l}.", fmUndo:"Annuler le dernier import", fmUndone:"{r} bobines supprimées, {k} conservées car utilisées entre-temps.", fmNothing:"Rien de nouveau à importer.", fmExport:"Envoyer vers Bambu Studio", fmExportHint:"Dans les deux sens, avec le compte Bambu de votre imprimante : les bobines créées dans Bambu Studio arrivent ici, celles de cet inventaire y sont créées, celles supprimées là-bas sont archivées ici, celles vidées là-bas sont marquées vides ici, et les poids de Home Assistant y sont écrits.", fmExportN:"{n} bobines ne sont pas encore dans Bambu Studio.", fmExportDone:"{a} bobines envoyées vers Bambu Studio.", fmExportNone:"Toutes les bobines en stock sont déjà dans Bambu Studio.", fmExportUnlinked:"Créées mais non liées (vérifiez-les dans Bambu Studio) : {c}", fmExportGo:"Envoyer {n} bobines", cardDesc:"Impression en cours, emplacements de l'AMS, codes de bobine, couleurs bientôt épuisées et étagère de bobines.", hdrSyncOk:"Bambu Studio synchronisé {t}", hdrSyncNever:"Bambu Studio : jamais synchronisé", hdrSyncErr:"Synchro Bambu Studio en erreur", hdrSyncLogin:"Bambu Studio : connexion refusée", hdrSync:"Synchroniser", hdrSyncing:"Synchronisation…", hdrLow1:"1 couleur bientôt épuisée", hdrLowN:"{n} couleurs bientôt épuisées", hdrCheck1:"1 emplacement à vérifier", hdrCheckN:"{n} emplacements à vérifier", fmExportSync:"Synchroniser avec Bambu Studio", fmExportProfiles:"{p} bobines liées à un profil Bambu Studio : elles peuvent maintenant être choisies pour un emplacement de l'AMS.", fmExportWeights:"{w} poids corrigés dans Bambu Studio.", fmExportUpToDate:"Bambu Studio est à jour.", fmExportArchived:"Supprimées dans Bambu Studio, archivées ici : {c}", fmSyncImported:"{n} bobines importées depuis Bambu Studio.", fmSyncEmptied:"Vidées dans Bambu Studio, marquées vides ici : {c}", label:"QR / NFC", labelHint:"Collez l'étiquette sur la bobine. Scannez le QR code avec l'app Home Assistant ou écrivez le tag {id} sur un autocollant NFC. Après le scan, votre téléphone demande dans quel emplacement la bobine a été mise.", print:"Imprimer", copyTag:"Copier le tag", copied:"Copié", printer:"Imprimante", ams:"AMS et bobine externe", low:"Bientôt épuisé", shelf:"Étagère de bobines", history:"Impressions", code:"Code de bobine",
    add:"Ajouter une bobine", edit:"Modifier", weigh:"Peser", save:"Enregistrer", cancel:"Annuler", del:"Supprimer", archive:"Archiver", close:"Fermer", search:"Chercher couleur, marque, code…",
    none:"— non associée —", reports:"Dans l'AMS", unknown:"L'AMS signale {t}, mais l'emplacement n'a pas de bobine du stock.", changed:"L'AMS signale une autre couleur que {n}. La bobine a-t-elle été changée ?",
    isIt:"Est-ce {n} ?", addAms:"Nouvelle bobine selon l'AMS", empty:"Vide", showEmpty:"vides", showArchived:"archivées", restore:"Restaurer", archivedL:"Archivée", gross:"Poids sur la balance (g)", tare:"Bobine vide (g)", remember:"Mémoriser pour la marque",
    result:"Reste", revert:"Annuler", reverted:"annulée", unassigned:"sans emplacement", printing:"impression", spools:"bobines", value:"valeur",
    noSpools:"Aucune bobine. Ajoutez la première.", confirmDel:"Supprimer définitivement cette bobine ?", estimate:"estimation",
    scaleHint:"Posez la bobine sur la balance et saisissez le poids. Le reste est calculé avec le poids de la bobine vide.", byScale:"D'après la balance, il reste {r} ({g} − {t} bobine vide)",
    cost:"coût d'impression", lastCost:"coût de la dernière impression", costMat:"filament", costEnergy:"énergie", measured:"mesurée", guessed:"bobine sans prix, moyenne utilisée",
    brands:"Marques", newBrand:"+ Nouvelle marque…", brandName:"Nom de la marque", abbr:"Abréviation dans le code", abbrHint:"Ajoutée au code de la bobine, p. ex. A-NOI-{a}.", brandsHint:"Touchez une marque pour changer son abréviation ou le poids de la bobine vide, ou saisissez une nouvelle marque.",
    exportCsv:"Exporter en CSV", importCsv:"Importer un CSV", importTitle:"Importer des bobines depuis un CSV", importHint:"Un fichier CSV avec une ligne d'en-tête : code, brand, material, finish, color_name, color, net_g, remaining_g, tare_g, price, location, low_g, note. Un fichier issu de « Exporter en CSV » convient tel quel. Les cellules vides ne changent pas la valeur.", importFound:"{n} bobines dans le fichier : {a} nouvelles, {u} déjà en stock.", updateExisting:"Mettre à jour les bobines déjà en stock", doImport:"Importer", importDone:"Ajoutées {a}, mises à jour {u}, ignorées {s}.", importRow:"Ligne {r} : {e}", importNone:"Aucune bobine trouvée dans le fichier.", month:"Ce mois-ci", printsN:"impressions",
    tareSrc:{spool:"pesée pour cette bobine", brand:"pesée pour la marque", web:"valeur connue de la marque (±10 g)", generic:"estimation générale"},
    all:"Toutes", slot:"Emplacement", nothing:"Aucune impression pour l'instant.", ext:"Externe",
    st:{running:"Impression", pause:"En pause", prepare:"Préparation", slicing:"Découpage", init:"Démarrage", finish:"Terminée", failed:"Échec", idle:"Inactive", offline:"Hors ligne", unknown:"Inconnu"},
    left:"restant", doneAt:"fini à", perJob:"grammes pour la tâche", needs:"encore nécessaires", nozzle:"buse", bed:"plateau", target:"cible", layer:"couche",
    notEnough:"Insuffisant : il manque environ {g} g", feeds:"alimente {s}", materials:"Matériaux", newMaterial:"+ Nouveau matériau", matName:"Nom du matériau", codeStart:"Début du code", codeStartHint:"Les codes de ce matériau commencent par {p}, p. ex. {p}-NOI-BL", matsHint:"Matériaux intégrés et matériaux personnalisés. Cliquez sur un matériau personnalisé pour changer le début de son code.", removeMat:"Supprimer", grp:{basic:"Courants", tech:"Techniques (imprimante fermée)", hot:"Haute température", support:"Support", own:"Personnalisés", other:"Autre"}, need:{enclosure:"idéal en imprimante fermée", hardened:"buse trempée", dry:"sécher avant impression", hot:"nécessite une imprimante haute température"}, scheme:"Jeu de couleurs", schemes:{default:"Home Assistant", bambu:"Bambu sombre", bambu_light:"Bambu clair"}, sectionsL:"Sections", cardTitle:"Titre", bySlot:"Par emplacement · sur la bobine / encore nécessaire",
    codePh:"Code de bobine, p. ex. A-NOI-BL-2", codeHint:"Saisissez le code de l'étiquette pour trouver la bobine et la placer dans un emplacement.", notFound:"La bobine {c} n'est pas en stock.",
    newWithCode:"Ajouter la nouvelle bobine {c}", toSlot:"Dans l'emplacement", inSlot:"dans {s}", allAbove:"Toutes les couleurs sont au-dessus de {g}.", spool1:"bobine", spoolsN:"bobines", fromAms:"Charger depuis l'AMS"},
  pl: {title:"Filament Organiser", stats:"Statystyki", allTime:"Cały okres", dried:"Suszona", driedToday:"Dziś", dryDue:"Wysusz", daysAgo:"{n} dni temu", humidity:"Wilgotność", noData:"Brak wydruków w tym okresie", labels:"Etykiety", labelsT:"Drukuj etykiety", labelsHint:"Etykiety z kodem QR dla zaznaczonych szpul. Wydrukuj je na arkuszu i wytnij albo pojedynczo na drukarce etykiet.", sheet:"Arkusz A4 (3 × 8)", roll:"Drukarka etykiet (pojedynczo)", selAll:"Wszystkie", selNone:"Żadne", third:"Trzeci kolor", collapse:"Zwiń", fmSimilar:"podobna szpula jest w magazynie", printersL:"Drukarki", groupBy:"Grupuj wg", byMat:"Materiał", byBrand:"Producent", allBrands:"Wszyscy producenci", noBrand:"Bez producenta", fm:"Bambu Filament Manager", fmHint:"Szpule z Filament Managera w Bambu Handy lub Bambu Studio. Nic w magazynie nie zostanie nadpisane: istniejące szpule zachowują swoje gramy. Zaznacz, co dodać.", fmNew:"Nowe szpule", fmSame:"Prawdopodobnie już w magazynie", fmSameHint:"Zaznacz, aby mimo to dodać ją jako kolejną szpulę. Niezaznaczona zostanie tylko połączona z twoją szpulą.", fmLinked:"{n} szpul zaimportowano wcześniej, zostaną pominięte.", fmDiff:"Gramy się różnią, zostają twoje", fmDone:"Dodano {a}, połączono {l}.", fmUndo:"Cofnij ostatni import", fmUndone:"Usunięto {r} szpul, {k} zostało, bo w międzyczasie ich użyto.", fmNothing:"Nic nowego do importu.", fmExport:"Wyślij do Bambu Studio", fmExportHint:"W obie strony, z kontem Bambu drukarki: szpule utworzone w Bambu Studio trafiają tutaj, szpule z tego magazynu są tam tworzone, usunięte tam są tu archiwizowane, opróżnione tam są tu oznaczane jako puste, a wagi z Home Assistant są tam zapisywane.", fmExportN:"{n} szpul nie ma jeszcze w Bambu Studio.", fmExportDone:"Wysłano {a} szpul do Bambu Studio.", fmExportNone:"Wszystkie szpule z magazynu są już w Bambu Studio.", fmExportUnlinked:"Utworzone, ale niepołączone (sprawdź w Bambu Studio): {c}", fmExportGo:"Wyślij {n} szpul", cardDesc:"Bieżący wydruk, sloty AMS, kody szpul, kończące się kolory i półka ze szpulami.", hdrSyncOk:"Bambu Studio zsynchronizowane {t}", hdrSyncNever:"Bambu Studio: jeszcze nie synchronizowano", hdrSyncErr:"Synchronizacja z Bambu Studio nie powiodła się", hdrSyncLogin:"Bambu Studio: logowanie odrzucone", hdrSync:"Synchronizuj", hdrSyncing:"Synchronizacja…", hdrLow1:"1 kolor się kończy", hdrLowN:"{n} kolorów się kończy", hdrCheck1:"1 slot do sprawdzenia", hdrCheckN:"{n} slotów do sprawdzenia", fmExportSync:"Synchronizuj z Bambu Studio", fmExportProfiles:"{p} szpul połączono z profilem Bambu Studio: można je teraz wybrać dla slotu AMS.", fmExportWeights:"Poprawiono {w} wag w Bambu Studio.", fmExportUpToDate:"Bambu Studio jest aktualne.", fmExportArchived:"Usunięte w Bambu Studio, zarchiwizowane tutaj: {c}", fmSyncImported:"Zaimportowano {n} szpul z Bambu Studio.", fmSyncEmptied:"Opróżnione w Bambu Studio, tu oznaczone jako puste: {c}", label:"QR / NFC", labelHint:"Naklej etykietę na szpulę. Zeskanuj kod QR aplikacją Home Assistant albo zapisz tag {id} na naklejce NFC. Po skanowaniu telefon zapyta, do którego slotu włożono szpulę.", print:"Drukuj", copyTag:"Kopiuj tag", copied:"Skopiowano", printer:"Drukarka", ams:"AMS i szpula zewnętrzna", low:"Kończy się", shelf:"Półka ze szpulami", history:"Wydruki", code:"Kod szpuli",
    add:"Dodaj szpulę", edit:"Edytuj", weigh:"Zważ", save:"Zapisz", cancel:"Anuluj", del:"Usuń", archive:"Archiwizuj", close:"Zamknij", search:"Szukaj koloru, producenta, kodu…",
    none:"— nieprzypisana —", reports:"W AMS", unknown:"AMS zgłasza {t}, ale slot nie ma szpuli z magazynu.", changed:"AMS zgłasza inny kolor niż {n}. Czy szpula została wymieniona?",
    isIt:"Czy to {n}?", addAms:"Nowa szpula według AMS", empty:"Pusta", showEmpty:"puste", showArchived:"zarchiwizowane", restore:"Przywróć", archivedL:"Zarchiwizowana", gross:"Waga na wadze (g)", tare:"Pusta szpula (g)", remember:"Zapamiętaj dla producenta",
    result:"Pozostało", revert:"Cofnij", reverted:"cofnięto", unassigned:"bez slotu", printing:"drukuje", spools:"szpul", value:"wartość",
    noSpools:"Brak szpul. Dodaj pierwszą.", confirmDel:"Usunąć tę szpulę na stałe?", estimate:"szacunek",
    scaleHint:"Połóż szpulę na wadze i wpisz wynik. Pozostała ilość zostanie obliczona z wagi pustej szpuli.", byScale:"Według wagi zostało {r} ({g} − {t} pusta szpula)",
    cost:"koszt wydruku", lastCost:"koszt ostatniego wydruku", costMat:"filament", costEnergy:"energia", measured:"zmierzona", guessed:"szpula bez ceny, użyto średniej",
    brands:"Producenci", newBrand:"+ Nowy producent…", brandName:"Nazwa producenta", abbr:"Skrót w kodzie", abbrHint:"Dodawany do kodu szpuli, np. A-CZA-{a}.", brandsHint:"Kliknij producenta, aby zmienić skrót lub wagę pustej szpuli, albo wpisz nowego.",
    exportCsv:"Eksport CSV", importCsv:"Import CSV", importTitle:"Import szpul z CSV", importHint:"Plik CSV z wierszem nagłówka: code, brand, material, finish, color_name, color, net_g, remaining_g, tare_g, price, location, low_g, note. Plik z „Eksport CSV” pasuje bez zmian. Puste komórki nie zmieniają wartości.", importFound:"W pliku jest {n} szpul: {a} nowych, {u} już w magazynie.", updateExisting:"Aktualizuj szpule, które już są w magazynie", doImport:"Importuj", importDone:"Dodano {a}, zaktualizowano {u}, pominięto {s}.", importRow:"Wiersz {r}: {e}", importNone:"W pliku nie znaleziono szpul.", month:"W tym miesiącu", printsN:"wydruków",
    tareSrc:{spool:"zważona dla tej szpuli", brand:"zważona dla producenta", web:"znana wartość producenta (±10 g)", generic:"ogólny szacunek"},
    all:"Wszystkie", slot:"Slot", nothing:"Jeszcze nic nie wydrukowano.", ext:"Zewnętrzna",
    st:{running:"Drukuje", pause:"Wstrzymano", prepare:"Przygotowuje", slicing:"Slicing", init:"Uruchamia", finish:"Zakończono", failed:"Błąd", idle:"Bezczynna", offline:"Offline", unknown:"Nieznany"},
    left:"zostało", doneAt:"gotowe o", perJob:"gramów na zadanie", needs:"jeszcze zużyje", nozzle:"dysza", bed:"stół", target:"cel", layer:"warstwa",
    notEnough:"Nie wystarczy: brakuje ok. {g} g", feeds:"podaje {s}", materials:"Materiały", newMaterial:"+ Nowy materiał", matName:"Nazwa materiału", codeStart:"Początek kodu", codeStartHint:"Kody tego materiału zaczynają się od {p}, np. {p}-CZA-BL", matsHint:"Materiały wbudowane i własne. Kliknij własny materiał, aby zmienić początek jego kodu.", removeMat:"Usuń", grp:{basic:"Codzienne", tech:"Techniczne (drukarka zamknięta)", hot:"Wysokotemperaturowe", support:"Podporowe", own:"Własne", other:"Inne"}, need:{enclosure:"najlepiej w zamkniętej drukarce", hardened:"hartowana dysza", dry:"wysuszyć przed drukiem", hot:"wymaga drukarki wysokotemperaturowej"}, scheme:"Schemat kolorów", schemes:{default:"Home Assistant", bambu:"Bambu ciemny", bambu_light:"Bambu jasny"}, sectionsL:"Sekcje", cardTitle:"Tytuł", bySlot:"Według slotów · na szpuli / jeszcze potrzeba",
    codePh:"Kod szpuli, np. A-CZA-BL-2", codeHint:"Wpisz kod z etykiety szpuli, aby ją znaleźć i włożyć do slotu.", notFound:"Szpuli {c} nie ma w magazynie.",
    newWithCode:"Dodaj nową szpulę {c}", toSlot:"Do slotu", inSlot:"w {s}", allAbove:"Wszystkie kolory są powyżej {g}.", spool1:"szpula", spoolsN:"szpul", fromAms:"Wczytaj z AMS"},
  ru: {title:"Filament Organiser", stats:"Статистика", allTime:"За всё время", dried:"Просушена", driedToday:"Сегодня", dryDue:"Просушить", daysAgo:"{n} дн. назад", humidity:"Влажность", noData:"Нет печатей за этот период", labels:"Этикетки", labelsT:"Печать этикеток", labelsHint:"Этикетки с QR-кодом для отмеченных катушек. Напечатайте их на листе и разрежьте или по одной на принтере этикеток.", sheet:"Лист A4 (3 × 8)", roll:"Принтер этикеток (по одной)", selAll:"Все", selNone:"Ни одной", third:"Третий цвет", collapse:"Свернуть", fmSimilar:"похожая катушка есть на складе", printersL:"Принтеры", groupBy:"Группировать по", byMat:"Материал", byBrand:"Производитель", allBrands:"Все производители", noBrand:"Без производителя", fm:"Bambu Filament Manager", fmHint:"Катушки из Filament Manager в Bambu Handy или Bambu Studio. На складе ничего не перезаписывается: существующие катушки сохраняют свой вес. Отметьте, что добавить.", fmNew:"Новые катушки", fmSame:"Вероятно, уже на складе", fmSameHint:"Отметьте, чтобы всё равно добавить как ещё одну катушку. Без отметки она только связывается с вашей катушкой.", fmLinked:"{n} катушек уже импортированы и пропускаются.", fmDiff:"Вес отличается, остаётся ваш", fmDone:"Добавлено {a}, связано {l}.", fmUndo:"Отменить последний импорт", fmUndone:"Удалено {r} катушек, {k} оставлено, так как их уже использовали.", fmNothing:"Нечего импортировать.", fmExport:"Отправить в Bambu Studio", fmExportHint:"В обе стороны через аккаунт Bambu принтера: катушки, созданные в Bambu Studio, приходят сюда, катушки этого склада создаются там, удалённые там архивируются здесь, опустошённые там помечаются пустыми здесь, а вес из Home Assistant записывается туда.", fmExportN:"{n} катушек ещё нет в Bambu Studio.", fmExportDone:"Отправлено катушек в Bambu Studio: {a}.", fmExportNone:"Все катушки со склада уже есть в Bambu Studio.", fmExportUnlinked:"Созданы, но не связаны (проверьте в Bambu Studio): {c}", fmExportGo:"Отправить катушки: {n}", cardDesc:"Текущая печать, слоты AMS, коды катушек, заканчивающиеся цвета и полка катушек.", hdrSyncOk:"Bambu Studio синхронизировано {t}", hdrSyncNever:"Bambu Studio: ещё не синхронизировано", hdrSyncErr:"Ошибка синхронизации с Bambu Studio", hdrSyncLogin:"Bambu Studio: вход отклонён", hdrSync:"Синхронизировать", hdrSyncing:"Синхронизация…", hdrLow1:"1 цвет заканчивается", hdrLowN:"Заканчивается цветов: {n}", hdrCheck1:"1 слот проверить", hdrCheckN:"Слотов проверить: {n}", fmExportSync:"Синхронизировать с Bambu Studio", fmExportProfiles:"Катушек связано с профилем Bambu Studio: {p}. Теперь их можно выбрать для слота AMS.", fmExportWeights:"Исправлено весов в Bambu Studio: {w}.", fmExportUpToDate:"Bambu Studio в актуальном состоянии.", fmExportArchived:"Удалены в Bambu Studio, здесь архивированы: {c}", fmSyncImported:"Импортировано катушек из Bambu Studio: {n}.", fmSyncEmptied:"Опустошены в Bambu Studio, здесь помечены пустыми: {c}", label:"QR / NFC", labelHint:"Наклейте этикетку на катушку. Отсканируйте QR-код приложением Home Assistant или запишите метку {id} на NFC-наклейку. После сканирования телефон спросит, в какой слот вставлена катушка.", print:"Печать", copyTag:"Копировать метку", copied:"Скопировано", printer:"Принтер", ams:"AMS и внешняя катушка", low:"Заканчивается", shelf:"Полка катушек", history:"Печати", code:"Код катушки",
    add:"Добавить катушку", edit:"Изменить", weigh:"Взвесить", save:"Сохранить", cancel:"Отмена", del:"Удалить", archive:"В архив", close:"Закрыть", search:"Поиск по цвету, производителю, коду…",
    none:"— не привязана —", reports:"В AMS", unknown:"AMS сообщает {t}, но в слоте нет катушки со склада.", changed:"AMS сообщает другой цвет, чем {n}. Катушку заменили?",
    isIt:"Это {n}?", addAms:"Новая катушка по AMS", empty:"Пустая", showEmpty:"пустые", showArchived:"архивные", restore:"Восстановить", archivedL:"В архиве", gross:"Вес на весах (г)", tare:"Пустая катушка (г)", remember:"Запомнить для производителя",
    result:"Остаток", revert:"Отменить", reverted:"отменено", unassigned:"без слота", printing:"печатает", spools:"катушек", value:"стоимость",
    noSpools:"Катушек пока нет. Добавьте первую.", confirmDel:"Удалить эту катушку навсегда?", estimate:"оценка",
    scaleHint:"Положите катушку на весы и введите вес. Остаток рассчитается по весу пустой катушки.", byScale:"По весам осталось {r} ({g} − {t} пустая катушка)",
    cost:"стоимость печати", lastCost:"стоимость последней печати", costMat:"филамент", costEnergy:"энергия", measured:"измерено", guessed:"катушка без цены, взято среднее",
    brands:"Производители", newBrand:"+ Новый производитель…", brandName:"Название производителя", abbr:"Сокращение в коде", abbrHint:"Добавляется к коду катушки, например A-CHE-{a}.", brandsHint:"Нажмите на производителя, чтобы изменить сокращение или вес пустой катушки, или введите нового.",
    exportCsv:"Экспорт CSV", importCsv:"Импорт CSV", importTitle:"Импорт катушек из CSV", importHint:"Файл CSV со строкой заголовков: code, brand, material, finish, color_name, color, net_g, remaining_g, tare_g, price, location, low_g, note. Файл из «Экспорт CSV» подходит без изменений. Пустые ячейки не меняют значение.", importFound:"В файле {n} катушек: {a} новых, {u} уже на складе.", updateExisting:"Обновлять катушки, которые уже есть на складе", doImport:"Импортировать", importDone:"Добавлено {a}, обновлено {u}, пропущено {s}.", importRow:"Строка {r}: {e}", importNone:"В файле не найдено катушек.", month:"В этом месяце", printsN:"печатей",
    tareSrc:{spool:"взвешена для этой катушки", brand:"взвешена для производителя", web:"известное значение производителя (±10 г)", generic:"общая оценка"},
    all:"Все", slot:"Слот", nothing:"Печатей пока нет.", ext:"Внешняя",
    st:{running:"Печать", pause:"Пауза", prepare:"Подготовка", slicing:"Нарезка", init:"Запуск", finish:"Готово", failed:"Ошибка", idle:"Простой", offline:"Не в сети", unknown:"Неизвестно"},
    left:"осталось", doneAt:"готово в", perJob:"грамм на задание", needs:"ещё потребуется", nozzle:"сопло", bed:"стол", target:"цель", layer:"слой",
    notEnough:"Не хватит: нужно ещё около {g} г", feeds:"подаёт {s}", materials:"Материалы", newMaterial:"+ Новый материал", matName:"Название материала", codeStart:"Начало кода", codeStartHint:"Коды этого материала начинаются с {p}, например {p}-CHE-BL", matsHint:"Встроенные и свои материалы. Нажмите на свой материал, чтобы изменить начало его кода.", removeMat:"Удалить", grp:{basic:"Повседневные", tech:"Инженерные (закрытый принтер)", hot:"Высокотемпературные", support:"Поддержки", own:"Свои", other:"Другое"}, need:{enclosure:"лучше в закрытом принтере", hardened:"закалённое сопло", dry:"высушить перед печатью", hot:"нужен высокотемпературный принтер"}, scheme:"Цветовая схема", schemes:{default:"Home Assistant", bambu:"Bambu тёмная", bambu_light:"Bambu светлая"}, sectionsL:"Разделы", cardTitle:"Заголовок", bySlot:"По слотам · на катушке / ещё нужно",
    codePh:"Код катушки, например A-CHE-BL-2", codeHint:"Введите код с этикетки катушки, чтобы найти её и поставить в слот.", notFound:"Катушки {c} нет на складе.",
    newWithCode:"Добавить новую катушку {c}", toSlot:"В слот", inSlot:"в {s}", allAbove:"Все цвета выше {g}.", spool1:"катушка", spoolsN:"катушек", fromAms:"Загрузить из AMS"},
  es: {title:"Filament Organiser", stats:"Estadísticas", allTime:"Todo el periodo", dried:"Secada", driedToday:"Hoy", dryDue:"Secar", daysAgo:"hace {n} días", humidity:"Humedad", noData:"No hay impresiones en este periodo", labels:"Etiquetas", labelsT:"Imprimir etiquetas", labelsHint:"Etiquetas con código QR para las bobinas marcadas. Imprímelas en una hoja y recórtalas, o de una en una en una impresora de etiquetas.", sheet:"Hoja A4 (3 × 8)", roll:"Impresora de etiquetas (una por etiqueta)", selAll:"Todas", selNone:"Ninguna", third:"Tercer color", collapse:"Contraer", fmSimilar:"hay una bobina parecida en stock", printersL:"Impresoras", groupBy:"Agrupar por", byMat:"Material", byBrand:"Marca", allBrands:"Todas las marcas", noBrand:"Sin marca", fm:"Bambu Filament Manager", fmHint:"Bobinas del Filament Manager de Bambu Handy o Bambu Studio. No se sobrescribe nada en su stock: las bobinas existentes conservan sus gramos. Marque lo que se debe añadir.", fmNew:"Bobinas nuevas", fmSame:"Probablemente ya en stock", fmSameHint:"Márquela para añadirla igualmente como otra bobina. Sin marcar, solo se vincula a su bobina.", fmLinked:"{n} bobinas ya se importaron y se omiten.", fmDiff:"Los gramos difieren, se conservan los suyos", fmDone:"Añadidas {a}, vinculadas {l}.", fmUndo:"Deshacer la última importación", fmUndone:"Quitadas {r} bobinas, {k} se mantienen porque se usaron mientras tanto.", fmNothing:"Nada nuevo que importar.", fmExport:"Enviar a Bambu Studio", fmExportHint:"En ambos sentidos con la cuenta Bambu de su impresora: las bobinas creadas en Bambu Studio llegan aquí, las de este inventario se crean allí, las eliminadas allí se archivan aquí, las vaciadas allí se marcan vacías aquí y los pesos de Home Assistant se escriben allí.", fmExportN:"{n} bobinas aún no están en Bambu Studio.", fmExportDone:"{a} bobinas enviadas a Bambu Studio.", fmExportNone:"Todas las bobinas en stock ya están en Bambu Studio.", fmExportUnlinked:"Creadas pero no vinculadas (revíselas en Bambu Studio): {c}", fmExportGo:"Enviar {n} bobinas", cardDesc:"Impresión en curso, ranuras del AMS, códigos de bobina, colores que se acaban y el estante de bobinas.", hdrSyncOk:"Bambu Studio sincronizado {t}", hdrSyncNever:"Bambu Studio: nunca sincronizado", hdrSyncErr:"Error al sincronizar con Bambu Studio", hdrSyncLogin:"Bambu Studio: inicio de sesión rechazado", hdrSync:"Sincronizar", hdrSyncing:"Sincronizando…", hdrLow1:"1 color se acaba", hdrLowN:"{n} colores se acaban", hdrCheck1:"1 ranura por revisar", hdrCheckN:"{n} ranuras por revisar", fmExportSync:"Sincronizar con Bambu Studio", fmExportProfiles:"{p} bobinas vinculadas a un perfil de Bambu Studio: ya se pueden elegir para una ranura del AMS.", fmExportWeights:"{w} pesos corregidos en Bambu Studio.", fmExportUpToDate:"Bambu Studio está al día.", fmExportArchived:"Eliminadas en Bambu Studio, archivadas aquí: {c}", fmSyncImported:"{n} bobinas importadas desde Bambu Studio.", fmSyncEmptied:"Vaciadas en Bambu Studio, marcadas vacías aquí: {c}", label:"QR / NFC", labelHint:"Pegue la etiqueta en la bobina. Escanee el código QR con la app de Home Assistant o grabe la etiqueta {id} en una pegatina NFC. Tras escanear, el teléfono le pregunta en qué ranura puso la bobina.", print:"Imprimir", copyTag:"Copiar etiqueta", copied:"Copiado", printer:"Impresora", ams:"AMS y bobina externa", low:"Se acaba", shelf:"Estante de bobinas", history:"Impresiones", code:"Código de bobina",
    add:"Añadir bobina", edit:"Editar", weigh:"Pesar", save:"Guardar", cancel:"Cancelar", del:"Borrar", archive:"Archivar", close:"Cerrar", search:"Buscar color, marca, código…",
    none:"— sin asignar —", reports:"En el AMS", unknown:"El AMS indica {t}, pero la ranura no tiene bobina del inventario.", changed:"El AMS indica otro color que {n}. ¿Se cambió la bobina?",
    isIt:"¿Es {n}?", addAms:"Bobina nueva según el AMS", empty:"Vacía", showEmpty:"vacías", showArchived:"archivadas", restore:"Restaurar", archivedL:"Archivada", gross:"Peso en báscula (g)", tare:"Bobina vacía (g)", remember:"Recordar para la marca",
    result:"Restante", revert:"Deshacer", reverted:"deshecha", unassigned:"sin ranura", printing:"imprimiendo", spools:"bobinas", value:"valor",
    noSpools:"Aún no hay bobinas. Añade la primera.", confirmDel:"¿Borrar esta bobina definitivamente?", estimate:"estimación",
    scaleHint:"Pon la bobina en la báscula y escribe el peso. El restante se calcula con el peso de la bobina vacía.", byScale:"Según la báscula quedan {r} ({g} − {t} bobina vacía)",
    cost:"coste de impresión", lastCost:"coste de la última impresión", costMat:"filamento", costEnergy:"energía", measured:"medida", guessed:"bobina sin precio, se usó la media",
    brands:"Marcas", newBrand:"+ Nueva marca…", brandName:"Nombre de la marca", abbr:"Abreviatura en el código", abbrHint:"Se añade al código de la bobina, p. ej. A-NEG-{a}.", brandsHint:"Toca una marca para cambiar su abreviatura o el peso de la bobina vacía, o escribe una nueva.",
    exportCsv:"Exportar CSV", importCsv:"Importar CSV", importTitle:"Importar bobinas desde CSV", importHint:"Un archivo CSV con fila de encabezado: code, brand, material, finish, color_name, color, net_g, remaining_g, tare_g, price, location, low_g, note. Un archivo de «Exportar CSV» sirve tal cual. Las celdas vacías no cambian el valor.", importFound:"{n} bobinas en el archivo: {a} nuevas, {u} ya en stock.", updateExisting:"Actualizar las bobinas que ya están en stock", doImport:"Importar", importDone:"Añadidas {a}, actualizadas {u}, omitidas {s}.", importRow:"Fila {r}: {e}", importNone:"No se encontraron bobinas en el archivo.", month:"Este mes", printsN:"impresiones",
    tareSrc:{spool:"pesada para esta bobina", brand:"pesada para la marca", web:"valor conocido de la marca (±10 g)", generic:"estimación general"},
    all:"Todas", slot:"Ranura", nothing:"Todavía no hay impresiones.", ext:"Externa",
    st:{running:"Imprimiendo", pause:"En pausa", prepare:"Preparando", slicing:"Laminando", init:"Iniciando", finish:"Terminada", failed:"Fallida", idle:"Inactiva", offline:"Sin conexión", unknown:"Desconocido"},
    left:"restante", doneAt:"lista a las", perJob:"gramos para el trabajo", needs:"aún necesita", nozzle:"boquilla", bed:"cama", target:"objetivo", layer:"capa",
    notEnough:"No alcanza: faltan unos {g} g", feeds:"alimenta {s}", materials:"Materiales", newMaterial:"+ Material nuevo", matName:"Nombre del material", codeStart:"Inicio del código", codeStartHint:"Los códigos de este material empiezan por {p}, p. ej. {p}-NEG-BL", matsHint:"Materiales integrados y materiales propios. Pulsa un material propio para cambiar el inicio de su código.", removeMat:"Eliminar", grp:{basic:"Habituales", tech:"Técnicos (impresora cerrada)", hot:"Alta temperatura", support:"Soporte", own:"Propios", other:"Otro"}, need:{enclosure:"mejor en impresora cerrada", hardened:"boquilla endurecida", dry:"secar antes de imprimir", hot:"necesita una impresora de alta temperatura"}, scheme:"Esquema de colores", schemes:{default:"Home Assistant", bambu:"Bambu oscuro", bambu_light:"Bambu claro"}, sectionsL:"Secciones", cardTitle:"Título", bySlot:"Por ranura · en la bobina / aún necesario",
    codePh:"Código de bobina, p. ej. A-NEG-BL-2", codeHint:"Escribe el código de la etiqueta para encontrar la bobina y ponerla en una ranura.", notFound:"La bobina {c} no está en el inventario.",
    newWithCode:"Añadir bobina nueva {c}", toSlot:"A la ranura", inSlot:"en {s}", allAbove:"Todos los colores están por encima de {g}.", spool1:"bobina", spoolsN:"bobinas", fromAms:"Cargar desde el AMS"},
  zh: {title:"Filament Organiser", stats:"统计", allTime:"全部时间", dried:"烘干日期", driedToday:"今天", dryDue:"需烘干", daysAgo:"{n} 天前", humidity:"湿度", noData:"此期间没有打印", labels:"标签", labelsT:"打印标签", labelsHint:"为勾选的料盘生成带二维码的标签。可打印在一张纸上再剪开，或用标签打印机逐张打印。", sheet:"A4 纸（3 × 8）", roll:"标签打印机（逐张）", selAll:"全部", selNone:"全不选", third:"第三种颜色", collapse:"收起", fmSimilar:"库存中有类似料盘", printersL:"打印机", groupBy:"分组方式", byMat:"材料", byBrand:"品牌", allBrands:"所有品牌", noBrand:"无品牌", fm:"Bambu 耗材管理器", fmHint:"来自 Bambu Handy 或 Bambu Studio 耗材管理器的料盘。不会覆盖您库存中的任何内容：已有料盘保留原有重量。勾选要添加的料盘。", fmNew:"新料盘", fmSame:"可能已在库存中", fmSameHint:"勾选则仍作为另一个料盘添加。不勾选则只与您的料盘关联。", fmLinked:"{n} 个料盘之前已导入，将跳过。", fmDiff:"重量不同，保留您的重量", fmDone:"已添加 {a}，已关联 {l}。", fmUndo:"撤销上次导入", fmUndone:"已删除 {r} 个料盘，{k} 个因期间已使用而保留。", fmNothing:"没有新的可导入内容。", fmExport:"发送到 Bambu Studio", fmExportHint:"使用打印机的 Bambu 账户双向同步：在 Bambu Studio 中创建的料盘会来到这里，本库存的料盘会在那里创建，在那里删除的在此归档，在那里用完的在此标记为用完，Home Assistant 的重量会写入那里。", fmExportN:"{n} 个料盘尚未在 Bambu Studio 中。", fmExportDone:"已发送 {a} 个料盘到 Bambu Studio。", fmExportNone:"库存中的所有料盘都已在 Bambu Studio 中。", fmExportUnlinked:"已创建但未关联（请在 Bambu Studio 中检查）：{c}", fmExportGo:"发送 {n} 个料盘", cardDesc:"当前打印、AMS 槽位、料盘代码、即将用完的颜色和料盘架。", hdrSyncOk:"Bambu Studio 已同步 {t}", hdrSyncNever:"Bambu Studio：尚未同步", hdrSyncErr:"Bambu Studio 同步失败", hdrSyncLogin:"Bambu Studio：登录被拒绝", hdrSync:"同步", hdrSyncing:"正在同步…", hdrLow1:"1 种颜色即将用完", hdrLowN:"{n} 种颜色即将用完", hdrCheck1:"1 个槽位需检查", hdrCheckN:"{n} 个槽位需检查", fmExportSync:"与 Bambu Studio 同步", fmExportProfiles:"{p} 个料盘已关联到 Bambu Studio 配置文件：现在可以为 AMS 槽位选择它们。", fmExportWeights:"已在 Bambu Studio 中更正 {w} 个重量。", fmExportUpToDate:"Bambu Studio 已是最新。", fmExportArchived:"已在 Bambu Studio 中删除，此处已归档：{c}", fmSyncImported:"已从 Bambu Studio 导入 {n} 个料盘。", fmSyncEmptied:"已在 Bambu Studio 中用完，此处已标记为用完：{c}", label:"二维码 / NFC", labelHint:"把标签贴在料盘上。用 Home Assistant 应用扫描二维码，或把标签 {id} 写入 NFC 贴纸。扫描后手机会询问料盘放进了哪个槽位。", print:"打印", copyTag:"复制标签", copied:"已复制", printer:"打印机", ams:"AMS 和外挂料盘", low:"即将用完", shelf:"料盘架", history:"打印记录", code:"料盘代码",
    add:"添加料盘", edit:"编辑", weigh:"称重", save:"保存", cancel:"取消", del:"删除", archive:"归档", close:"关闭", search:"搜索颜色、品牌、代码…",
    none:"— 无料盘 —", reports:"AMS 中", unknown:"AMS 报告 {t}，但该槽位没有库存中的料盘。", changed:"AMS 报告的颜色与 {n} 不同。是否换过料盘？",
    isIt:"是 {n} 吗？", addAms:"从 AMS 新建料盘", empty:"已用完", showEmpty:"已用完", showArchived:"已归档", restore:"恢复", archivedL:"已归档", gross:"秤上重量（g）", tare:"空盘（g）", remember:"为品牌记住",
    result:"剩余", revert:"撤销", reverted:"已撤销", unassigned:"未分配槽位", printing:"打印中", spools:"个料盘", value:"价值",
    noSpools:"还没有料盘。添加第一个吧。", confirmDel:"永久删除此料盘？", estimate:"估算",
    scaleHint:"把料盘放到秤上并输入重量。剩余耗材会根据空盘重量计算。", byScale:"按重量剩余 {r}（{g} − {t} 空盘）",
    cost:"打印成本", lastCost:"上次打印成本", costMat:"耗材", costEnergy:"电费", measured:"实测", guessed:"料盘无价格，使用平均值",
    brands:"品牌", newBrand:"+ 新品牌…", brandName:"品牌名称", abbr:"代码缩写", abbrHint:"加在料盘代码中，例如 A-BLA-{a}。", brandsHint:"点击品牌可修改其缩写或空盘重量，也可以输入新品牌。",
    exportCsv:"导出 CSV", importCsv:"导入 CSV", importTitle:"从 CSV 导入料盘", importHint:"带表头行的 CSV 文件：code, brand, material, finish, color_name, color, net_g, remaining_g, tare_g, price, location, low_g, note。“导出 CSV”生成的文件可直接使用。空单元格保持原值不变。", importFound:"文件中有 {n} 个料盘：{a} 个新的，{u} 个已在库存中。", updateExisting:"更新已在库存中的料盘", doImport:"导入", importDone:"已添加 {a}，已更新 {u}，已跳过 {s}。", importRow:"第 {r} 行：{e}", importNone:"文件中没有找到料盘。", month:"本月", printsN:"次打印",
    tareSrc:{spool:"此料盘的称重值", brand:"该品牌的称重值", web:"该品牌的已知值（±10 g）", generic:"通用估算"},
    all:"全部", slot:"槽位", nothing:"还没有打印记录。", ext:"外挂",
    st:{running:"打印中", pause:"已暂停", prepare:"准备中", slicing:"切片中", init:"启动中", finish:"已完成", failed:"失败", idle:"空闲", offline:"离线", unknown:"未知"},
    left:"剩余", doneAt:"完成于", perJob:"本任务克数", needs:"还需要", nozzle:"喷嘴", bed:"热床", target:"目标", layer:"层",
    notEnough:"不够：约缺 {g} g", feeds:"供料 {s}", materials:"材料", newMaterial:"+ 新材料", matName:"材料名称", codeStart:"代码开头", codeStartHint:"此材料的代码以 {p} 开头，例如 {p}-BLA-BL", matsHint:"内置材料和自定义材料。点击自定义材料可修改其代码开头。", removeMat:"移除", grp:{basic:"常用", tech:"工程材料（封闭式打印机）", hot:"高温", support:"支撑", own:"自定义", other:"其他"}, need:{enclosure:"最好使用封闭式打印机", hardened:"需要硬化钢喷嘴", dry:"打印前需烘干", hot:"需要高温打印机"}, scheme:"配色方案", schemes:{default:"Home Assistant", bambu:"Bambu 深色", bambu_light:"Bambu 浅色"}, sectionsL:"板块", cardTitle:"标题", bySlot:"按槽位 · 料盘剩余 / 还需要",
    codePh:"料盘代码，例如 A-BLA-BL-2", codeHint:"输入料盘标签上的代码，即可找到料盘并放入槽位。", notFound:"库存中没有料盘 {c}。",
    newWithCode:"添加新料盘 {c}", toSlot:"放入槽位", inSlot:"在 {s}", allAbove:"所有颜色都高于 {g}。", spool1:"个料盘", spoolsN:"个料盘", fromAms:"从 AMS 读取"},
  ja: {title:"Filament Organiser", stats:"統計", allTime:"全期間", dried:"乾燥日", driedToday:"今日", dryDue:"乾燥が必要", daysAgo:"{n} 日前", humidity:"湿度", noData:"この期間の印刷はありません", labels:"ラベル", labelsT:"ラベルを印刷", labelsHint:"チェックしたスプールの QR コード付きラベルです。用紙に印刷して切り分けるか、ラベルプリンターで 1 枚ずつ印刷します。", sheet:"A4 用紙（3 × 8）", roll:"ラベルプリンター（1 枚ずつ）", selAll:"すべて", selNone:"なし", third:"3番目の色", collapse:"折りたたむ", fmSimilar:"似たスプールが在庫にあります", printersL:"プリンター", groupBy:"グループ化", byMat:"素材", byBrand:"ブランド", allBrands:"すべてのブランド", noBrand:"ブランドなし", fm:"Bambu フィラメントマネージャー", fmHint:"Bambu Handy または Bambu Studio のフィラメントマネージャーのスプールです。在庫は上書きされず、既存のスプールは重さをそのまま保ちます。追加するものにチェックを入れてください。", fmNew:"新しいスプール", fmSame:"すでに在庫にある可能性", fmSameHint:"チェックすると別のスプールとして追加します。チェックなしの場合は、お使いのスプールとリンクするだけです。", fmLinked:"{n} 個のスプールは以前にインポート済みのためスキップします。", fmDiff:"重さが違います。お使いの重さを保持します", fmDone:"追加 {a}、リンク {l}。", fmUndo:"前回のインポートを元に戻す", fmUndone:"{r} 個のスプールを削除し、{k} 個はその間に使われたため残しました。", fmNothing:"新しくインポートするものはありません。", fmExport:"Bambu Studio に送信", fmExportHint:"プリンターの Bambu アカウントで双方向に同期します。Bambu Studio で作成したスプールはここに、この在庫のスプールはそちらに作成され、そちらで削除されたものはここでアーカイブ、そちらで空にされたものはここで空にし、Home Assistant の重さをそちらに書き込みます。", fmExportN:"{n} 個のスプールがまだ Bambu Studio にありません。", fmExportDone:"{a} 個のスプールを Bambu Studio に送信しました。", fmExportNone:"在庫のすべてのスプールは既に Bambu Studio にあります。", fmExportUnlinked:"作成しましたがリンクされていません（Bambu Studio で確認してください）：{c}", fmExportGo:"{n} 個のスプールを送信", cardDesc:"印刷中のジョブ、AMS スロット、スプールコード、残りわずかの色、スプール棚。", hdrSyncOk:"Bambu Studio 同期済み {t}", hdrSyncNever:"Bambu Studio：未同期", hdrSyncErr:"Bambu Studio の同期に失敗", hdrSyncLogin:"Bambu Studio：ログインが拒否されました", hdrSync:"同期", hdrSyncing:"同期中…", hdrLow1:"残りわずかの色 1", hdrLowN:"残りわずかの色 {n}", hdrCheck1:"確認が必要なスロット 1", hdrCheckN:"確認が必要なスロット {n}", fmExportSync:"Bambu Studio と同期", fmExportProfiles:"{p} 個のスプールを Bambu Studio のプロファイルにリンクしました。AMS スロットで選択できるようになりました。", fmExportWeights:"Bambu Studio の重さを {w} 件修正しました。", fmExportUpToDate:"Bambu Studio は最新です。", fmExportArchived:"Bambu Studio で削除済み、ここではアーカイブ：{c}", fmSyncImported:"Bambu Studio から {n} 個のスプールをインポートしました。", fmSyncEmptied:"Bambu Studio で空にされ、ここで空にしました：{c}", label:"QR / NFC", labelHint:"ラベルをスプールに貼ってください。Home Assistant アプリで QR コードを読み取るか、タグ {id} を NFC シールに書き込みます。読み取り後、スプールを入れたスロットをスマホが尋ねます。", print:"印刷", copyTag:"タグをコピー", copied:"コピーしました", printer:"プリンター", ams:"AMS と外部スプール", low:"残りわずか", shelf:"スプール棚", history:"印刷履歴", code:"スプールコード",
    add:"スプールを追加", edit:"編集", weigh:"計量", save:"保存", cancel:"キャンセル", del:"削除", archive:"アーカイブ", close:"閉じる", search:"色、ブランド、コードで検索…",
    none:"— スプールなし —", reports:"AMS 内", unknown:"AMS は {t} を報告していますが、スロットに在庫のスプールがありません。", changed:"AMS が {n} と違う色を報告しています。スプールを交換しましたか？",
    isIt:"{n} ですか？", addAms:"AMS から新しいスプール", empty:"空", showEmpty:"空", showArchived:"アーカイブ済み", restore:"復元", archivedL:"アーカイブ済み", gross:"はかりの重さ（g）", tare:"空スプール（g）", remember:"ブランドに記憶",
    result:"残り", revert:"取り消す", reverted:"取り消し済み", unassigned:"スロットなし", printing:"印刷中", spools:"スプール", value:"金額",
    noSpools:"まだスプールがありません。最初のスプールを追加しましょう。", confirmDel:"このスプールを完全に削除しますか？", estimate:"推定",
    scaleHint:"スプールをはかりに載せて重さを入力してください。残りのフィラメントは空スプールの重さから計算されます。", byScale:"重さから残り {r}（{g} − 空スプール {t}）",
    cost:"印刷コスト", lastCost:"前回の印刷コスト", costMat:"フィラメント", costEnergy:"電気代", measured:"実測", guessed:"価格なしのスプール、平均値を使用",
    brands:"ブランド", newBrand:"+ 新しいブランド…", brandName:"ブランド名", abbr:"コードの略称", abbrHint:"スプールコードに付きます。例：A-BLA-{a}。", brandsHint:"ブランドをタップすると略称や空スプールの重さを変更できます。新しいブランドも入力できます。",
    exportCsv:"CSV をエクスポート", importCsv:"CSV をインポート", importTitle:"CSV からスプールをインポート", importHint:"見出し行のある CSV ファイル：code, brand, material, finish, color_name, color, net_g, remaining_g, tare_g, price, location, low_g, note。「CSV をエクスポート」のファイルはそのまま使えます。空のセルは値を変更しません。", importFound:"ファイル内のスプール {n} 個：新規 {a}、在庫済み {u}。", updateExisting:"在庫にあるスプールを更新する", doImport:"インポート", importDone:"追加 {a}、更新 {u}、スキップ {s}。", importRow:"{r} 行目：{e}", importNone:"ファイルにスプールが見つかりません。", month:"今月", printsN:"回の印刷",
    tareSrc:{spool:"このスプールで計量", brand:"ブランドで計量", web:"ブランドの既知の値（±10 g）", generic:"一般的な推定値"},
    all:"すべて", slot:"スロット", nothing:"まだ印刷がありません。", ext:"外部",
    st:{running:"印刷中", pause:"一時停止", prepare:"準備中", slicing:"スライス中", init:"開始中", finish:"完了", failed:"失敗", idle:"待機中", offline:"オフライン", unknown:"不明"},
    left:"残り", doneAt:"完了予定", perJob:"このジョブのグラム数", needs:"あと必要", nozzle:"ノズル", bed:"ベッド", target:"目標", layer:"レイヤー",
    notEnough:"足りません：約 {g} g 不足", feeds:"{s} に供給", materials:"素材", newMaterial:"+ 新しい素材", matName:"素材名", codeStart:"コードの頭文字", codeStartHint:"この素材のコードは {p} で始まります。例：{p}-BLA-BL", matsHint:"内蔵の素材と独自の素材。独自の素材をクリックするとコードの頭文字を変更できます。", removeMat:"削除", grp:{basic:"一般", tech:"エンジニアリング（密閉型プリンター）", hot:"高温", support:"サポート", own:"独自", other:"その他"}, need:{enclosure:"密閉型プリンター推奨", hardened:"硬化ノズルが必要", dry:"印刷前に乾燥", hot:"高温対応プリンターが必要"}, scheme:"配色", schemes:{default:"Home Assistant", bambu:"Bambu ダーク", bambu_light:"Bambu ライト"}, sectionsL:"セクション", cardTitle:"タイトル", bySlot:"スロット別 · スプール残量 / あと必要",
    codePh:"スプールコード、例：A-BLA-BL-2", codeHint:"スプールのラベルのコードを入力すると、スプールを見つけてスロットに入れられます。", notFound:"スプール {c} は在庫にありません。",
    newWithCode:"新しいスプール {c} を追加", toSlot:"スロットへ", inSlot:"{s} 内", allAbove:"すべての色が {g} を上回っています。", spool1:"スプール", spoolsN:"スプール", fromAms:"AMS から読み込む"},
};

const esc = v => String(v ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const num = v => { const n = Number(v); return Number.isFinite(n) ? n : null; };
const g0 = v => `${Math.round(num(v) || 0).toLocaleString().replace(/,/g, " ")} g`;
const hex = v => /^#[0-9a-f]{6}/i.test(v || "") ? v.slice(0, 7) : "#888888";
const GENERIC_TARE = 200;
const CSV_COLS = ["code","brand","material","finish","color_name","color","colors","net_g","remaining_g","tare_g","price","location","low_g","note","empty","archived","slot"];
const CSV_NUM = ["net_g","remaining_g","tare_g","price","low_g"];
function csvParse(text) {
  text = String(text || "").replace(/^\uFEFF/, "");
  const first = text.split(/\r?\n/, 1)[0] || "";
  const sep = [";", "\t", ","].map(c => [c, first.split(c).length]).sort((a, b) => b[1] - a[1])[0][0];
  const rows = []; let row = [], cell = "", q = false;
  for (let i = 0; i < text.length; i++) {
    const ch = text[i];
    if (q) { if (ch === '"') { if (text[i + 1] === '"') { cell += '"'; i++; } else q = false; } else cell += ch; }
    else if (ch === '"') q = true;
    else if (ch === sep) { row.push(cell); cell = ""; }
    else if (ch === "\n" || ch === "\r") { if (ch === "\r" && text[i + 1] === "\n") i++; row.push(cell); rows.push(row); row = []; cell = ""; }
    else cell += ch;
  }
  if (cell !== "" || row.length) { row.push(cell); rows.push(row); }
  const head = (rows.shift() || []).map(h => h.trim().toLowerCase().replace(/\s+/g, "_"));
  return rows.filter(r => r.some(c => c.trim() !== "")).map(r => {
    const o = {};
    head.forEach((h, i) => {
      const v = (r[i] ?? "").trim();
      if (!h || v === "" || h === "slot") return;
      o[h] = CSV_NUM.includes(h) ? (num(v.replace(/\s/g, "").replace(",", ".")) ?? v) : v;
    });
    return o;
  });
}
const autoAbbr = name => {
  const w = String(name || "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").toUpperCase().match(/[A-Z0-9]+/g) || [];
  return !w.length ? "" : w.length === 1 ? w[0].slice(0, 3) : w.map(x => x[0]).join("").slice(0, 3);
};
// QR codes for spool labels: qrcode-generator by Kazuhiko Arase (MIT), served next to this card
const QR_URL = new URL("./qrcode.js", import.meta.url).href;
let qrLoad = null;
function qrSvg(text) {
  qrLoad = qrLoad || new Promise((res, rej) => {
    if (window.qrcode) return res();
    const sc = document.createElement("script"); sc.src = QR_URL; sc.onload = res; sc.onerror = () => { qrLoad = null; rej(new Error("qr")); };
    document.head.appendChild(sc);
  });
  return qrLoad.then(() => { const q = window.qrcode(0, "M"); q.addData(text); q.make(); return q.createSvgTag({cellSize: 4, margin: 2, scalable: true}); });
}
const tagOf = s => `bfo-${s.id}`;
const tagUrl = s => `https://www.home-assistant.io/tag/${tagOf(s)}`;
// print html in a hidden frame
function printHtml(css, body) {
  const f = document.createElement("iframe"); f.style.cssText = "position:fixed;width:0;height:0;border:0;right:0;bottom:0";
  document.body.appendChild(f);
  const d = f.contentDocument;
  d.open(); d.write(`<!doctype html><html><head><meta charset="utf-8"><style>${css}</style></head><body>${body}</body></html>`); d.close();
  setTimeout(() => { f.contentWindow.focus(); f.contentWindow.print(); setTimeout(() => f.remove(), 1000); }, 300);
}
const LABEL_CSS = `body{margin:0;font-family:sans-serif;color:#111}.qrlabel{display:flex;gap:3mm;align-items:center;box-sizing:border-box;overflow:hidden}.qr{width:24mm;height:24mm;flex:none}.qr svg{width:100%;height:100%;display:block}
  .mono{font-family:monospace;font-size:12pt;white-space:nowrap}.muted{color:#555;font-size:8pt}.qrtxt div{font-size:9pt;line-height:1.25}.sw{display:inline-block;width:3mm;height:3mm;border-radius:50%;border:.2mm solid #999;vertical-align:-.3mm;margin-right:1mm;-webkit-print-color-adjust:exact;print-color-adjust:exact}`;
const stackKey = x => [String(x.brand || "").trim().toLowerCase(), String(x.material || "").toLowerCase(), x.finish || "", hex(x.color), String(x.colors || "").toLowerCase(), String(x.color_name || "").trim().toLowerCase()].join("|");
const PRINTER_SVCS = ["add_spool", "update_spool", "assign_slot", "add_spool_from_slot", "revert_print"];
const extName = (t, slot) => t.ext + (slot === "ext2" ? " 2" : "");
const fmt = (s, o) => s.replace(/\{(\w+)\}/g, (_, k) => o[k] ?? "");
const matBase = m => String(m || "").toUpperCase().split(/[\s+-]/)[0];
const codeKey = v => String(v || "").normalize("NFD").replace(/[̀-ͯ]/g, "").toUpperCase().replace(/[^A-Z0-9]/g, "");
const isActive = s => !s.archived && !s.empty;
const today = () => { const d = new Date(); return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`; };
const daysSince = day => { const m = /^(\d{4})-(\d{2})-(\d{2})/.exec(day || ""); if (!m) return null; const a = new Date(+m[1], m[2] - 1, +m[3]), b = new Date(); b.setHours(0, 0, 0, 0); return Math.round((b - a) / 864e5); };
const light = h => { const x = hex(h); const r = parseInt(x.slice(1,3),16), g = parseInt(x.slice(3,5),16), b = parseInt(x.slice(5,7),16); return (r*299 + g*587 + b*114) / 1000 > 200; };

// material and finish from the first letters of a code (A = PLA, G = PETG, AP = PLA+, AM = PLA matte, …)
function fromCode(code, mats) {
  const head = String(code || "").toUpperCase().split("-")[0];
  const known = (mats || []).filter(m => m.prefix && m.prefix === head).sort((a, b) => (b.group === "own") - (a.group === "own"))[0];
  if (known) return {material: known.name, finish: ""};
  const c = codeKey(code), base = {A:"PLA", G:"PETG", B:"ABS", S:"ASA", T:"TPU", N:"PA", C:"PC", V:"PVA", E:"PET", L:"PCTG", Q:"PPA", F:"PPS", Y:"PP", M:"POM", K:"PEEK", J:"PEKK", I:"PEI", H:"HIPS", O:"BVOH"}[c[0]] || "PLA";
  const v = head.length > 1 ? head[1] : "";
  const out = {material: base, finish: ""};
  if (v === "P") out.material = base + "+";
  else if (v === "K") out.material = base + "-CF";
  else if (v === "H") out.material = base + " HF";
  else {
    const fin = {S:"silk", M:"matte", W:"wood", R:"marble", G:"galaxy", D:"rainbow", N:"neon", C:"clear"}[v];
    if (fin) { out.finish = fin; const m = {silk:"PLA Silk", matte:"PLA Matte", wood:"PLA Wood", marble:"PLA Marble"}[fin]; if (m && base === "PLA") out.material = m; }
  }
  if (!MATERIALS.includes(out.material)) out.material = base;
  return out;
}

// Realistic spool: the wound filament is layered CSS backgrounds (finish texture, winding, depth, gloss) masked to a ring
// that shrinks with the remaining grams; a dark reusable flange with four windows lies on top.
function seeded(str) { let h = 2166136261; for (const c of String(str)) { h ^= c.codePointAt(0); h = Math.imul(h, 16777619); } return () => { h += 0x6D2B79F5; let t = h; t = Math.imul(t ^ t >>> 15, t | 1); t ^= t + Math.imul(t ^ t >>> 7, t | 61); return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
const MAT_FINISH = {"PLA WOOD": "wood", "PLA MARBLE": "marble", "PLA SILK": "silk", "PLA MATTE": "matte", "PLA STONE": "stone", "PLA GALAXY": "galaxy", "PLA GRADIENT": "gradient", "PLA SILK DUAL": "dual", "PLA SILK TRI": "tri"};
const MULTI = {dual: 2, tri: 3, gradient: 3};
const svgURI = s => `url('data:image/svg+xml,${encodeURIComponent(s).replace(/'/g, "%27")}')`;
// speckles and veins from SVG noise, tiled
const noise = (freq, oct, rgb, a, b, seed = 3) => svgURI(`<svg xmlns='http://www.w3.org/2000/svg' width='300' height='300'><filter id='f' x='0' y='0'><feTurbulence type='fractalNoise' baseFrequency='${freq}' numOctaves='${oct}' seed='${seed}'/><feColorMatrix values='0 0 0 0 ${rgb[0]} 0 0 0 0 ${rgb[1]} 0 0 0 0 ${rgb[2]} ${a} 0 0 0 ${b}'/></filter><rect width='300' height='300' filter='url(#f)'/></svg>`);
const NZ = {
  matte: noise(0.9, 2, [0, 0, 0], 0.35, -0.12),
  wood1: noise(0.75, 2, [0.22, 0.12, 0.05], 2.4, -1.25, 7), wood2: noise("0.012 0.09", 3, [0.45, 0.28, 0.12], 1.1, -0.35, 4),
  marble1: noise(0.55, 3, [0.08, 0.08, 0.09], 3.2, -1.75, 11), marble2: noise(0.9, 1, [1, 1, 1], 1.6, -0.9, 5),
  stone1: noise(1.1, 2, [0.12, 0.11, 0.1], 3.4, -1.7, 2), stone2: noise(1.3, 1, [0.62, 0.52, 0.42], 2.6, -1.45, 9), stone3: noise(1.2, 1, [0.95, 0.95, 0.92], 2.6, -1.55, 13),
};
function glitter(n, seed) {
  const rnd = seeded(seed), out = [];
  for (let i = 0; i < n; i++) { const x = (rnd() * 100).toFixed(1), y = (rnd() * 100).toFixed(1), s = (0.4 + rnd() * 0.9).toFixed(2), c = ["#fff", "#ffe9b0", "#bfe3ff"][i % 3];
    out.push(`radial-gradient(circle at ${x}% ${y}%, ${c} 0 ${s}px, transparent ${(+s + 0.8).toFixed(2)}px)`); }
  return out.join(",");
}
const WIND = "repeating-radial-gradient(circle closest-side at 50% 50%, rgba(0,0,0,.16) 0 .8px, rgba(255,255,255,.05) .8px 1.6px, transparent 1.6px 2.6px)";
const DEPTH = "radial-gradient(circle closest-side, rgba(0,0,0,.55) 30%, rgba(0,0,0,.08) 42%, transparent 60%, rgba(0,0,0,.08) 80%, rgba(0,0,0,.45) 93%)";
const GLOSS = a => `linear-gradient(140deg, rgba(255,255,255,${a}), rgba(255,255,255,0) 38%, rgba(0,0,0,0) 62%, rgba(0,0,0,.25))`;
const SILK = "conic-gradient(from 20deg, rgba(255,255,255,.65), rgba(0,0,0,.30) 12%, rgba(255,255,255,.55) 25%, rgba(0,0,0,.30) 37%, rgba(255,255,255,.65) 50%, rgba(0,0,0,.30) 62%, rgba(255,255,255,.55) 75%, rgba(0,0,0,.30) 87%, rgba(255,255,255,.65))";
// coextruded dual and tri colour: the colours lie side by side along the strand, seen as fine alternating bands
function bands(cs) {
  const n = cs.length * 6, seg = 360 / n;
  const conic = `conic-gradient(from 10deg, ${Array.from({length: n}, (_, i) => `${cs[i % cs.length]} ${(i * seg).toFixed(2)}deg ${((i + 1) * seg).toFixed(2)}deg`).join(",")})`;
  const rings = `repeating-radial-gradient(circle closest-side, ${cs.map((x, i) => `${x}aa ${(i * 1.3).toFixed(1)}px ${((i + 1) * 1.3).toFixed(1)}px`).join(",")})`;
  return `${rings}, ${conic}`;
}
const FX = {
  "": c => [WIND, GLOSS(.32), DEPTH, c[0]],
  matte: c => [WIND, DEPTH, NZ.matte, c[0]],
  silk: c => [WIND, SILK, DEPTH, c[0]],
  wood: c => [WIND, NZ.wood1, NZ.wood2, GLOSS(.12), DEPTH, c[0]],
  marble: c => [WIND, NZ.marble1, NZ.marble2, GLOSS(.18), DEPTH, c[0]],
  stone: c => [WIND, NZ.stone1, NZ.stone2, NZ.stone3, DEPTH, c[0]],
  galaxy: (c, id) => [WIND, glitter(60, id), GLOSS(.32), DEPTH, c[0]],
  rainbow: () => [WIND, SILK, DEPTH, "conic-gradient(#ff3b30,#ff9500,#ffcc00,#34c759,#0a84ff,#5e5ce6,#bf5af2,#ff3b30)"],
  clear: c => [WIND, GLOSS(.32), "radial-gradient(circle closest-side, rgba(255,255,255,0) 40%, rgba(255,255,255,.25) 92%)", c[0]],
  neon: c => [WIND, GLOSS(.32), DEPTH, c[0]],
  dual: c => [WIND, SILK, DEPTH, bands(c)],
  tri: c => [WIND, SILK, DEPTH, bands(c)],
  // the colour changes along the length: inner layers one colour, outer layers the next
  gradient: c => [WIND, GLOSS(.32), DEPTH, `radial-gradient(circle closest-side, ${c.map((x, i, a) => `${x} ${(30 + i * 58 / (a.length - 1)).toFixed(1)}%`).join(",")})`],
};
// all colours of a spool: the main colour, then the extra ones of dual, tri-colour and gradient filament
function spoolColors(s, fin) {
  const extra = String(s?.colors || "").split(",").map(x => x.trim()).filter(x => /^#?[0-9a-f]{6}$/i.test(x)).map(hex);
  return [hex(s?.color), ...extra].slice(0, MULTI[fin] || 1);
}
function flangeSvg() {
  const R = 75, ri = 25, ro = 68, w = 72, p = (r, a) => `${(R + r * Math.cos(a)).toFixed(2)} ${(R + r * Math.sin(a)).toFixed(2)}`;
  let win = "";
  for (let k = 0; k < 4; k++) {
    const a0 = (k * 90 - w / 2 - 45) * Math.PI / 180, a1 = (k * 90 + w / 2 - 45) * Math.PI / 180;
    win += `M${p(ri, a0)} L${p(ro, a0)} A${ro} ${ro} 0 0 1 ${p(ro, a1)} L${p(ri, a1)} A${ri} ${ri} 0 0 0 ${p(ri, a0)} Z `;
  }
  return svgURI(`<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 150 150'><defs><radialGradient id='m' cx='.45' cy='.4'><stop offset='0' stop-color='#3d3d43'/><stop offset='1' stop-color='#17171a'/></radialGradient></defs>
    <path fill='url(#m)' fill-opacity='.92' fill-rule='evenodd' d='M${R} 0 a${R} ${R} 0 1 0 .01 0 Z ${win}'/>
    <circle cx='75' cy='75' r='73.5' fill='none' stroke='#5a5a62' stroke-width='1.5'/><circle cx='75' cy='75' r='67' fill='none' stroke='#000' stroke-opacity='.5'/>
    <circle cx='75' cy='75' r='27' fill='#232327' stroke='#4a4a52'/><circle cx='75' cy='75' r='15' fill='#0b0b0c' stroke='#666' stroke-width='1.2'/>
    <circle cx='75' cy='57' r='2.2' fill='#0b0b0c'/><circle cx='75' cy='93' r='2.2' fill='#0b0b0c'/><circle cx='57' cy='75' r='2.2' fill='#0b0b0c'/><circle cx='93' cy='75' r='2.2' fill='#0b0b0c'/>
    <path d='M30 40 A55 55 0 0 1 75 18' fill='none' stroke='#fff' stroke-opacity='.18' stroke-width='3' stroke-linecap='round'/></svg>`);
}
const FLANGE = flangeSvg();
const finishOf = (s, opts = {}) => s ? (opts.finish || s.finish || MAT_FINISH[String(s.material || "").toUpperCase()] || "") : "";

// one spool: the filament shrinks with the remaining grams; an unknown spool in the AMS shows its colour faintly
function reel(s, size = 96, opts = {}) {
  const pct = s ? Math.max(0, Math.min(1, (num(s.remaining_g) || 0) / (num(s.net_g) || 1000))) : (opts.ams ? 1 : 0);
  let fin = finishOf(s, opts);
  let cs = s ? spoolColors(s, fin) : (opts.ams ? [hex(opts.ams)] : []);
  if (MULTI[fin] && cs.length < 2) fin = fin === "gradient" ? "" : "silk";
  let fil = "";
  if (cs.length && pct > 0) {
    const hub = 30, wound = hub + 58 * Math.max(0.06, pct);
    const mask = `radial-gradient(circle closest-side, transparent ${hub}%, #000 ${hub + .6}%, #000 ${wound.toFixed(1)}%, transparent ${(wound + .8).toFixed(1)}%)`;
    const st = [!s ? "opacity:.38" : fin === "clear" ? "opacity:.72" : "", fin === "neon" ? `filter:drop-shadow(0 0 ${Math.max(2, size / 25).toFixed(0)}px ${cs[0]})` : ""].filter(Boolean).join(";");
    // a thin rim on the outermost layer shows how much is left, also for black filament on the black spool
    const rim = `radial-gradient(circle closest-side, transparent ${(wound - 2.2).toFixed(1)}%, ${light(cs[0]) ? "rgba(0,0,0,.28)" : "rgba(255,255,255,.3)"} ${(wound - .6).toFixed(1)}%, transparent ${(wound + .2).toFixed(1)}%)`;
    fil = `<div class="fil" style="${st};background:${[rim, ...(FX[fin] || FX[""])(cs, s?.id || "x")].join(",")};-webkit-mask:${mask};mask:${mask}"></div>`;
  }
  return `<div class="reel ${opts.spin ? "spin" : ""} ${opts.cls || ""}" style="width:${size}px;height:${size}px;${opts.style || ""}" aria-hidden="true"><div class="rot">${fil}<div class="fl"></div></div></div>`;
}

// identical spools on one pile: the current one in front, up to two behind it, slightly darker
function pile(items, size, cur) {
  const back = Math.min(items.length - 1, 2), dx = Math.round(size * .08), dy = Math.round(size * .04);
  let out = "";
  for (let k = back; k >= 1; k--) out += reel({...cur, remaining_g: cur.net_g || 1000}, size, {cls: "back", style: `left:${k * dx}px;top:${(back - k) * dy}px`});
  out += reel(cur, size, {style: `left:0;top:${back * dy}px`});
  return `<div class="pile" style="width:${size + back * dx}px;height:${size + back * dy}px">${out}</div>`;
}

const STYLE = `
  :host{--bfo-flange:var(--secondary-background-color,#f3f3f3);--bfo-hub:#e8e8e8;--bfo-hole:#9a9a9a;--bfo-accent:#d9541e;display:block}
  ha-card{display:block;padding:16px;overflow:hidden;container-type:inline-size}
  @media (prefers-reduced-motion:no-preference){.reel.spin .rot{animation:bfo-spin 7s linear infinite}@keyframes bfo-spin{to{transform:rotate(360deg)}}}
  /* colour schemes in the style of Bambu Studio: green accent, dark or light */
  :host([scheme=bambu]){--bfo-accent:#00ae42;--primary-color:#00ae42;--card-background-color:#242428;--ha-card-background:#242428;--secondary-background-color:#2f2f35;
    --primary-text-color:#efeff0;--secondary-text-color:#a3a3ab;--divider-color:#3e3e45;--bfo-flange:#2f2f35;--bfo-hub:#45454c;--bfo-hole:#77777f;color-scheme:dark}
  :host([scheme=bambu_light]){--bfo-accent:#00ae42;--primary-color:#00ae42;--card-background-color:#ffffff;--ha-card-background:#ffffff;--secondary-background-color:#f2f3f5;
    --primary-text-color:#262e30;--secondary-text-color:#6b7075;--divider-color:#dcdee2;--bfo-flange:#eef0f2;--bfo-hub:#e2e4e8;--bfo-hole:#9a9ea4;color-scheme:light}
  :host([scheme]) ha-card{background:var(--card-background-color);color:var(--primary-text-color)}
  :host([scheme=bambu]) .badge{filter:brightness(1.7) saturate(.9)}
  .reel{position:relative;display:inline-block;flex:none;vertical-align:middle}.reel .rot,.reel .fil,.reel .fl{position:absolute;inset:0}
  .reel .fil{border-radius:50%}.reel .fl{background:${FLANGE} center/100% 100% no-repeat}
  .pile{position:relative;flex:none}.pile .reel{position:absolute}.reel.back{filter:brightness(.55) saturate(.8)}
  .sp-item .cnt{display:inline-block;background:var(--bfo-accent);color:#fff;border-radius:9px;padding:0 6px;font-size:10.5px;font-weight:700;margin-left:4px;vertical-align:1px}
  .sp-item .bar{width:70%;height:4px;border-radius:2px;background:var(--divider-color);overflow:hidden;margin-top:2px}.sp-item .bar i{display:block;height:100%;border-radius:2px}
  .sp-item.stk.on{background:var(--secondary-background-color)}
  .xc{display:flex;gap:10px;align-items:center;flex-wrap:wrap}.xc input[type=color]{width:56px;height:34px;padding:2px}.xc .ck{display:flex;gap:6px;align-items:center}.xc[hidden],.xc [hidden]{display:none!important}
  .sec{margin-bottom:22px}.sec:last-child{margin-bottom:0}
  .lay{display:flex;flex-direction:column;gap:22px}.lay .sec{margin:0}.lay .col{display:contents}
  @container (min-width:1200px){
    .lay:not(.one){display:grid;grid-template-columns:minmax(0,2fr) minmax(300px,1fr);gap:26px 28px;align-items:start}
    .lay:not(.one) .ams .slots{grid-template-columns:repeat(auto-fit,minmax(130px,1fr))}
    .lay:not(.one) .col{display:flex;flex-direction:column;gap:22px;min-width:0}
    .lay:not(.one) .side{border-left:1px solid var(--divider-color);padding-left:28px}
    .lay:not(.one) .full{grid-column:1/-1}
  }
  h2{font-size:16px;font-weight:600;margin:0 0 12px;display:flex;align-items:center;gap:8px}
  h2 .n{font-weight:400;color:var(--secondary-text-color);font-size:13px}
  h2 .sp{flex:1}
  .muted{color:var(--secondary-text-color);font-size:13px}
  .mono{font-family:var(--code-font-family,ui-monospace,Menlo,monospace);font-variant-numeric:tabular-nums}
  .pill{display:inline-flex;align-items:center;gap:6px;font-size:12px;padding:3px 10px;border-radius:12px;background:var(--secondary-background-color)}
  .pill.run{background:color-mix(in srgb,var(--bfo-accent) 14%,transparent);color:var(--bfo-accent)} .pill.run:before{content:"";width:7px;height:7px;border-radius:50%;background:currentColor}
  .badge{font-size:11px;padding:1px 6px;border-radius:6px;background:rgba(76,175,80,.16);color:#2e7d32;font-weight:600}
  .badge.PA,.badge.PA6,.badge.PA12,.badge.PAHT,.badge.PPA,.badge.PC,.badge.PET,.badge.PPS,.badge.PP,.badge.POM,.badge.PCTG{background:rgba(96,125,139,.2);color:#37474f}
  .badge.PEEK,.badge.PEKK,.badge.PEI{background:rgba(121,85,72,.2);color:#5d4037}.badge.PVA,.badge.BVOH,.badge.HIPS{background:rgba(158,158,158,.22);color:#424242}
  .needs{font-size:12px;margin-top:-4px}.needs:empty{display:none}
  .mgrp{font-size:12px;font-weight:600;color:var(--secondary-text-color);margin:10px 0 4px;text-transform:uppercase;letter-spacing:.04em}
  .brow.ro{cursor:default}
  .brow.mrow{grid-template-columns:minmax(90px,130px) 52px 1fr 40px}
  .badge.PETG{background:rgba(33,150,243,.16);color:#1565c0}.badge.ASA,.badge.ABS{background:rgba(156,39,176,.14);color:#7b1fa2}.badge.TPU{background:rgba(255,152,0,.18);color:#e65100}
  button.b{border:0;border-radius:8px;padding:8px 12px;cursor:pointer;font:inherit;font-size:13px;background:var(--bfo-accent);color:#fff}
  button.s{background:var(--card-background-color);color:var(--primary-text-color);border:1px solid var(--divider-color)}
  button.d{background:var(--error-color,#db4437)}
  button.chip{border:1px solid var(--divider-color);background:var(--card-background-color);color:var(--primary-text-color);border-radius:16px;padding:5px 12px;cursor:pointer;font:inherit;font-size:13px}
  button.chip.on{background:var(--primary-text-color);color:var(--card-background-color)}
  select,input,textarea{font:inherit;font-size:14px;color:var(--primary-text-color);background:var(--card-background-color);border:1px solid var(--divider-color);border-radius:8px;padding:7px 8px;box-sizing:border-box;width:100%}
  .err{margin-bottom:12px;padding:10px;border-radius:8px;background:rgba(219,68,55,.14);color:var(--error-color)}
  /* printer */
  .live{display:flex;gap:20px;align-items:center;flex-wrap:wrap}
  .ring{position:relative;width:128px;height:128px;flex:none}
  .ring svg{transform:rotate(-90deg)}
  .ring .t{position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center}
  .ring .t b{font-size:28px;font-weight:500}
  .ring .t .muted{font-size:11px;text-align:center;line-height:1.2;max-width:88%}
  .stats{display:grid;grid-template-columns:repeat(auto-fill,minmax(110px,1fr));gap:12px 18px;flex:1;min-width:240px}
  .stats b{display:block;font-size:19px;font-weight:500;white-space:nowrap}
  .costline{font-size:12px;margin-top:10px}
  .monthline{display:flex;gap:14px;flex-wrap:wrap;align-items:baseline;font-size:13px;padding:8px 10px;border-radius:8px;background:var(--secondary-background-color);margin-bottom:8px}
  .job{font-size:17px;font-weight:600;margin:6px 0 10px;word-break:break-word}
  .feed{margin-top:14px;padding:10px 12px;border-radius:10px;background:var(--secondary-background-color);border-left:3px solid var(--divider-color)}
  .feed.bad{border-left-color:var(--error-color,#db4437)}
  .feed.now{border-left-color:var(--bfo-accent)}
  .feed .on{color:var(--bfo-accent);font-weight:600;font-size:12px;margin-left:4px}
  .feedh{margin-top:14px;font-size:12px}
  .feedh + .feed{margin-top:6px}
  .feed + .feed{margin-top:8px}
  .feed .row{display:flex;gap:8px;align-items:center;justify-content:space-between;flex-wrap:wrap}
  .bar{height:6px;border-radius:3px;background:var(--divider-color);overflow:hidden;margin-top:8px}
  .bar i{display:block;height:100%;background:var(--c,#333)}
  .bad-t{color:var(--error-color,#db4437);font-size:12px}
  /* ams */
  .amswrap{display:flex;gap:12px;flex-wrap:wrap}
  .ams{flex:4 1 480px;background:var(--secondary-background-color);border-radius:14px;padding:10px}
  .ams.ht{flex:1 1 170px}
  .ams .slots{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px}
  .amswrap.many .ams:not(.ht){flex:1 1 100%}
  .amswrap.many .extbox,.amswrap.many .ams.ht{flex:0 1 200px}
  .fmrow{display:flex;gap:8px;align-items:center;margin:4px 0;flex-wrap:wrap}
  .psw{display:flex;gap:6px;flex-wrap:wrap;margin:0 0 10px}
  .drychip{display:inline-block;margin-top:4px;font-size:11px;font-weight:600;color:#b45309;background:rgba(245,158,11,.15);border-radius:8px;padding:1px 7px}
  .hum{font-size:12px;font-weight:500;color:var(--secondary-text-color)}.hum.hi{color:#e5484d;font-weight:700}
  .drow{display:flex;gap:6px}.drow input{flex:1;min-width:0}
  .statl{display:flex;flex-direction:column;gap:6px;margin:10px 0}.statl .st{display:grid;grid-template-columns:minmax(80px,1.2fr) 2fr 64px 64px;gap:10px;align-items:center;font-size:13px}
  .statl .st .mono{text-align:right}.statl .nm{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}.statl .bar{height:8px;border-radius:4px;background:var(--divider-color);overflow:hidden}.statl .bar i{display:block;height:100%;background:var(--bfo-accent);border-radius:4px}
  .lbl-list{max-height:46vh;overflow:auto;display:flex;flex-direction:column;gap:2px;margin:8px 0;border:1px solid var(--divider-color);border-radius:8px;padding:6px 8px}
  .lbl-list .ck{display:flex;gap:8px;align-items:center;font-size:13px;padding:3px 0}.lbl-list .dot{width:12px;height:12px;border-radius:50%;flex:none;border:1px solid var(--divider-color)}
  .qrlabel .sw{display:inline-block;width:10px;height:10px;border-radius:50%;border:1px solid #999;margin-right:4px;vertical-align:-1px}
  .qrlabel{display:flex;gap:14px;align-items:center;background:#fff;color:#111;border-radius:10px;padding:10px;margin:8px 0}
  .qrlabel .qr{width:120px;height:120px;flex:none}.qrlabel .qr svg{width:100%;height:100%}.qrlabel .muted{color:#555}
  .extbox{flex:1 1 170px;background:var(--secondary-background-color);border-radius:14px;padding:10px;display:flex}
  .extbox .slot{flex:1}
  .slot{background:var(--card-background-color);border-radius:12px;padding:10px;display:flex;flex-direction:column;align-items:center;text-align:center;gap:4px;border:2px solid transparent;min-width:0}
  .slot.on{border-color:var(--bfo-accent)}
  .slot .hd{align-self:stretch;display:flex;justify-content:space-between;align-items:center;font-size:11px;letter-spacing:.06em;text-transform:uppercase;color:var(--secondary-text-color)}
  .slot .hd .on{color:var(--bfo-accent);font-weight:600}
  .dot{width:12px;height:12px;border-radius:50%;border:1px solid rgba(0,0,0,.25);display:inline-block;flex:none}
  .slot .g{font-size:15px;font-weight:600}
  .slot select{margin-top:auto}
  .warn{align-self:stretch;text-align:left;font-size:12px;padding:8px;border-radius:8px;background:rgba(255,152,0,.14);border-left:3px solid #f0a020;display:flex;flex-direction:column;gap:6px}
  .warn.info{background:rgba(3,169,244,.10);border-left-color:#03a9f4}
  .amsfoot{display:flex;justify-content:space-between;font-size:11px;letter-spacing:.06em;text-transform:uppercase;color:var(--secondary-text-color);padding:8px 4px 0}
  /* code */
  .codebar{display:flex;gap:8px}
  .codebar input{font-family:var(--code-font-family,ui-monospace,monospace);text-transform:uppercase;font-size:16px}
  .found{margin-top:10px;padding:12px;border-radius:12px;background:var(--secondary-background-color);display:flex;gap:12px;align-items:center;flex-wrap:wrap}
  .found .acts{display:flex;gap:6px;flex-wrap:wrap}
  /* low */
  .lowrow{display:flex;align-items:center;gap:10px;padding:10px 12px;border-radius:10px;background:var(--secondary-background-color);border-left:3px solid #f0a020;margin-bottom:6px}
  .lowrow .sp{flex:1}
  /* shelf */
  .tools{display:flex;gap:8px;flex-wrap:wrap;align-items:center;margin-bottom:12px}
  .tools input[type=search]{flex:1 1 180px;width:auto}
  .group{margin-bottom:14px}
  .group .gh{display:flex;gap:8px;align-items:center;margin-bottom:6px}
  .shelf{display:grid;grid-template-columns:repeat(auto-fill,minmax(104px,1fr));gap:8px 6px;padding:8px 4px 10px;border-bottom:6px solid var(--divider-color);border-radius:0 0 4px 4px}
  .sp-item{display:flex;flex-direction:column;align-items:center;text-align:center;gap:2px;cursor:pointer;border:0;background:none;color:inherit;font:inherit;padding:4px;border-radius:10px}
  .sp-item:hover{background:var(--secondary-background-color)}
  .sp-item .nm{font-size:12px;line-height:1.2}
  .sp-item .cd{font-size:10px;color:var(--secondary-text-color)}
  .sp-item .gg{font-size:12px;font-weight:600}
  .sp-item .lo{color:#e08a00}
  .sp-item .sl{font-size:11px;color:var(--bfo-accent);font-weight:600}
  .sp-item.off{opacity:.45}
  /* history */
  table{width:100%;border-collapse:collapse;font-size:13px}
  td{padding:7px 4px;border-bottom:1px solid var(--divider-color);vertical-align:top}
  tr.off{opacity:.5}
  td.nw{white-space:nowrap}
  td.pn{overflow-wrap:anywhere;width:100%}td.pn .parts{display:flex;flex-wrap:wrap;gap:0 10px;font-size:12px;margin-top:2px}td.pn .parts span{white-space:nowrap}
  @container (max-width:520px){td.nw{white-space:normal}table{font-size:12px}td{padding:6px 2px}}
  /* dialog */
  dialog{border:0;border-radius:14px;padding:0;max-width:540px;width:calc(100% - 24px);background:var(--card-background-color);color:var(--primary-text-color)}
  dialog::backdrop{background:rgba(0,0,0,.45)}
  .dlg{padding:18px}
  .dlg h3{margin:0 0 14px;font-size:18px;font-weight:600}
  .form{display:grid;grid-template-columns:1fr 1fr;gap:10px}
  .form label{font-size:12px;color:var(--secondary-text-color);display:flex;flex-direction:column;gap:4px}
  .form .full{grid-column:1/-1}
  .form3{display:grid;grid-template-columns:2fr 1fr 1fr;gap:10px}
  .form3 label{font-size:12px;color:var(--secondary-text-color);display:flex;flex-direction:column;gap:4px}
  .nb{padding:10px;border-radius:10px;background:var(--secondary-background-color)}
  .blist{max-height:300px;overflow:auto;border:1px solid var(--divider-color);border-radius:10px}
  .brow{display:grid;grid-template-columns:1fr 56px 64px 44px;gap:8px;width:100%;text-align:left;padding:8px 10px;border:0;border-bottom:1px solid var(--divider-color);background:none;color:inherit;font:inherit;font-size:13px;cursor:pointer}
  .brow:hover{background:var(--secondary-background-color)}
  .scale{font-size:12px;padding:8px 10px;border-radius:8px;background:var(--secondary-background-color)}
  .scale.on{color:var(--primary-text-color);border-left:3px solid var(--bfo-accent);font-weight:500}
  .form label.ck{flex-direction:row;align-items:center;gap:8px;font-size:14px;color:var(--primary-text-color)}
  .form label.ck input{width:auto}
  .dacts{display:flex;gap:8px;justify-content:flex-end;margin-top:16px;flex-wrap:wrap}
  .dacts .left{margin-right:auto;display:flex;gap:8px;flex-wrap:wrap}
  .detail{display:flex;gap:16px;align-items:center;margin-bottom:12px;flex-wrap:wrap}
  .kv{display:grid;grid-template-columns:auto 1fr;gap:4px 12px;font-size:13px}
  @media (max-width:600px){.form{grid-template-columns:1fr}.ring{width:104px;height:104px}.ring svg{width:104px;height:104px}.ams{flex-basis:100%}.ams .slots{grid-template-columns:repeat(2,1fr)}.form3{grid-template-columns:1fr 1fr}.form3 label:first-child{grid-column:1/-1}}
`;

class FilamentOrganiserCard extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({mode: "open"});
    this._data = null; this._q = ""; this._mat = ""; this._brand = ""; this._by = (() => { try { return localStorage.getItem("bfo-group-by") || "mat"; } catch (e) { return "mat"; } })(); this._showEmpty = false; this._showArch = false; this._open = new Set(); this._dlg = null; this._err = ""; this._code = ""; this._codeRes = null;
  }
  static getStubConfig() { return {sections: [...ALL_SECTIONS]}; }
  static getConfigElement() { return document.createElement(TAG + "-editor"); }
  static schemeNames(lang) { return (L[(lang || "en").split("-")[0]] || L.en).schemes; }
  setConfig(config) {
    this._config = {sections: ALL_SECTIONS, ...(config || {})};
    const want = this._config.printer || (() => { try { return localStorage.getItem("bfo-printer") || ""; } catch (e) { return ""; } })();
    if (want !== this._printer) { this._printer = want; this._resubscribe(); }
    this._sections = (this._config.sections || ALL_SECTIONS).filter(s => ALL_SECTIONS.includes(s));
    this._scheme = SCHEMES.includes(this._config.scheme) && this._config.scheme !== "default" ? this._config.scheme : "";
    if (this._scheme) this.setAttribute("scheme", this._scheme); else this.removeAttribute("scheme");
    this.render();
  }
  getCardSize() { return 4 + 3 * (this._sections || ALL_SECTIONS).length; }
  getGridOptions() { return {columns: "full", min_columns: 6}; }
  set hass(hass) {
    const first = !this._hass;
    this._hass = hass;
    if (first) {
      this._subscribe();
      Promise.all([hass.loadBackendTranslation?.("services", DOMAIN), hass.loadBackendTranslation?.("selector", DOMAIN)])
        .then(() => this.render()).catch(() => {});
    } else if (this._sections?.includes("printer")) {
      this._renderLive();
    }
  }
  get t() { const l = (this._hass?.language || "en").split("-")[0]; return L[l] || L.en; }
  field(name) { const k = `component.${DOMAIN}.services.add_spool.fields.${name}.name`; const v = this._hass?.localize?.(k); return v && v !== k ? v : name.replace(/_g$/, "").replace(/_/g, " "); }
  finishName(f) { if (!f) return "—"; const k = `component.${DOMAIN}.selector.finish.options.${f}`; const v = this._hass?.localize?.(k); return v && v !== k ? v : f; }
  async _subscribe() {
    if (this._unsub || !this._hass) return;
    const msg = {type: `${DOMAIN}/subscribe`}; if (this._printer) msg.printer = this._printer;
    try { this._unsub = await this._hass.connection.subscribeMessage(d => { this._data = d; this.render(); }, msg); }
    catch (e) { this._err = e.message || String(e); this.render(); }
  }
  connectedCallback() { if (this._hass) this._subscribe(); }
  _resubscribe() {
    if (!this._unsub) return;
    const u = this._unsub; this._unsub = null; Promise.resolve(u).then(f => f && f()).catch(() => {});
    this._data = null; this._subscribe();
  }
  pickPrinter(id) {
    this._printer = id;
    try { localStorage.setItem("bfo-printer", id); } catch (e) { /* private mode */ }
    this._resubscribe(); this.render();
  }
  disconnectedCallback() { if (this._unsub) { const u = this._unsub; this._unsub = null; Promise.resolve(u).then(f => f && f()); } }
  async call(service, data, ret = false) {
    if (PRINTER_SVCS.includes(service) && (this._data?.printers || []).length > 1 && this._data.entry_id) data = {...data, printer: this._data.entry_id};
    try {
      this._err = "";
      if (ret) { const r = await this._hass.callService(DOMAIN, service, data, undefined, false, true); return r?.response || true; }
      await this._hass.callService(DOMAIN, service, data); return true;
    } catch (e) { this._err = e.message || String(e); this.render(); return false; }
  }
  spool(id) { return (this._data?.spools || []).find(s => s.id === id); }
  mats() { return this._data?.materials || MATERIALS.map(name => ({name, prefix: "", group: name === "Other" ? "other" : "basic"})); }
  matInfo(name) { const n = String(name || "").trim().toLowerCase(); return this.mats().find(m => m.name.toLowerCase() === n); }
  needsText(name) { const m = this.matInfo(name); return m ? matNeeds(m).map(k => this.t.need[k]).join(" · ") : ""; }
  matOptions(cur) {
    const t = this.t, list = this.mats().slice();
    if (cur && !this.matInfo(cur)) list.push({name: cur, prefix: "", group: "own"});
    return MAT_GROUPS.map(g => { const ms = list.filter(m => m.group === g); return ms.length ? `<optgroup label="${esc(t.grp[g])}">${ms.map(m => `<option value="${esc(m.name)}" ${m.name === cur ? "selected" : ""}>${esc(m.name)}</option>`).join("")}</optgroup>` : ""; }).join("")
      + `<option value="__newmat">${esc(t.newMaterial)}</option>`;
  }
  name(s) { return [s.color_name, s.material].filter(Boolean).join(" "); }
  label(s) { return [s.code, this.name(s), s.brand].filter(Boolean).join(" · "); }
  slotName(slot) { return (this._data?.slots?.[slot] || {}).label || slot; }
  st(e) { const id = this._data?.printer?.entities?.[e]; return id ? this._hass?.states?.[id] : undefined; }
  money(v) {
    const cur = this._data?.currency || "EUR", n = num(v) || 0;
    try { return new Intl.NumberFormat(this._hass?.language || "en", {style: "currency", currency: cur, minimumFractionDigits: 2, maximumFractionDigits: 2}).format(n); }
    catch (e) { return `${n.toFixed(2)} ${cur}`; }
  }
  costText(c) {
    const t = this.t;
    return `${t.costMat} ${this.money(c.material)} · ${t.costEnergy} ${this.money(c.energy)} (${(num(c.kwh) || 0).toFixed(2)} kWh${c.energy_price_avg != null ? ` × ${num(c.energy_price_avg).toFixed(3)} ${esc(c.currency || this._data?.currency || "")}/kWh` : ""}, ${c.energy_source === "meter" ? t.measured : t.estimate})${c.price_guessed ? ` · ${t.guessed}` : ""}`;
  }
  tareFor(brand, own, brandTare) {
    if (own !== "" && own != null && num(own) != null) return [num(own), "spool"];
    if (brandTare !== "" && brandTare != null && num(brandTare) != null) return [num(brandTare), "brand"];
    const b = this.brand(brand);
    return b ? [num(b.tare) ?? GENERIC_TARE, b.tare_src || "generic"] : [GENERIC_TARE, "generic"];
  }
  brand(name) { const n = String(name || "").trim().toLowerCase(); return n ? (this._data?.brands || []).find(b => b.name.toLowerCase() === n) : undefined; }
  brandFromCode(code) {
    const seg = String(code || "").toUpperCase().split("-"), a = seg[2] && /[A-Z]/.test(seg[2]) ? seg[2] : null;
    const b = a && (this._data?.brands || []).find(x => x.abbr === a);
    return b ? {brand: b.name} : {};
  }

  // ---------------------------------------------------------------- render
  render() {
    if (!this._config || this._dlg) return;
    const t = this.t, d = this._data, r = this.shadowRoot;
    const title = this._config.title;
    let head = "", cells = [], one = false;
    if (this._err) head += `<div class="err">${esc(this._err)}</div>`;
    if (!d) head += `<div class="muted">…</div>`;
    if (d && (d.printers || []).length > 1 && !this._config.printer)
      head += `<div class="psw" role="tablist" aria-label="${esc(t.printersL)}">${d.printers.map(p => `<button class="chip ${p.entry_id === d.entry_id ? "on" : ""}" data-printer="${esc(p.entry_id)}" role="tab" aria-selected="${p.entry_id === d.entry_id}">${esc(p.name)}</button>`).join("")}</div>`;
    if (d) {
      // Narrow: one column in the configured order. Wide: printer and AMS on the left,
      // code, low colours and prints on the right, the shelf across the whole width below.
      const pick = (group, col, cls = "") => this._sections.filter(s => group.includes(s)).map(s => ({s, col, cls, html: this["sec_" + s]()}));
      cells = [...pick(["printer", "ams"], "main"), ...pick(["code", "low", "history"], "side"), ...pick(["shelf"], "full", "full")];
      one = !(cells.some(c => c.col === "main") && cells.some(c => c.col === "side"));
    }
    // Only the sections whose content changed are replaced, so the page does not jump
    // while a print updates the printer and AMS every few seconds.
    const skel = JSON.stringify([title, head, one, cells.map(c => c.s), this._scheme]);
    const card = r.querySelector("ha-card");
    // a drop-down or field the user is using is not redrawn under the hand; it is done when the focus leaves
    const busy = r.activeElement && ["SELECT", "TEXTAREA"].includes(r.activeElement.tagName) ? r.activeElement : null;
    if (!this._focusHook) { this._focusHook = true; r.addEventListener("focusout", () => setTimeout(() => { if (this._later) { this._later = false; this.render(); } }, 0)); }
    if (card && skel === this._skel) {
      this._keepScroll(() => {
        for (const c of cells) {
          const el = r.querySelector(`.cell[data-s="${c.s}"]`);
          if (!el || el._html === c.html) continue;
          if (busy && el.contains(busy)) { this._later = true; continue; }
          el.innerHTML = c.html; el._html = c.html;
        }
      });
    } else {
      const h = card?.offsetHeight;
      if (h) { this.style.minHeight = `${h}px`; requestAnimationFrame(() => { this.style.minHeight = ""; }); }
      const cell = c => `<div class="cell ${c.cls}" data-s="${c.s}" style="order:${this._sections.indexOf(c.s)}">${c.html}</div>`;
      const col = k => cells.filter(c => c.col === k).map(cell).join("");
      const body = d ? `<div class="lay${one ? " one" : ""}"><div class="col">${col("main")}</div><div class="col side">${col("side")}</div>${col("full")}</div>` : "";
      this._keepScroll(() => r.innerHTML = `<style>${STYLE}</style><ha-card>${title ? `<h2 style="font-size:20px">${esc(title)}</h2>` : ""}${head}${body}</ha-card><dialog id="dlg"></dialog>`);
      for (const c of cells) { const el = r.querySelector(`.cell[data-s="${c.s}"]`); if (el) el._html = c.html; }
      this._skel = skel;
    }
    const lv = r.getElementById("live"); if (lv && !lv._html && d) lv._html = this.liveHtml();
    this.bind();
  }
  _renderLive() {
    // Home Assistant sends new states many times a second: redraw only when the text changed
    const box = this.shadowRoot.getElementById("live");
    if (!box || this._dlg) return;
    const html = this.liveHtml();
    if (box._html === html) return;
    this._keepScroll(() => {
      const tmp = document.createElement("div"); tmp.innerHTML = html;
      const fresh = tmp.firstElementChild; fresh._html = html; box.replaceWith(fresh);
    });
    const pc = this.shadowRoot.querySelector('.cell[data-s="printer"]'); if (pc) pc._html = undefined;
  }
  // The page must not move when parts of the card are redrawn (Safari has no scroll anchoring):
  // remember the scroll position of every scrolling ancestor and put it back after the change.
  _keepScroll(fn) {
    const keep = [];
    let n = this;
    while (n) {
      if (n.nodeType === 1 && n.scrollHeight > n.clientHeight && n.scrollTop > 0) keep.push([n, n.scrollTop]);
      n = n.parentNode || n.host;
    }
    const se = document.scrollingElement;
    if (se && !keep.some(([e]) => e === se)) keep.push([se, se.scrollTop]);
    fn();
    for (const [e, top] of keep) if (Math.abs(e.scrollTop - top) > 1) e.scrollTop = top;
  }

  sec_printer() { return `<div class="sec"><h2>${esc(this._data.printer?.name || this.t.printer)}</h2>${this.liveHtml()}</div>`; }
  liveHtml() {
    const t = this.t, d = this._data, S = k => this.st(k);
    const status = (S("print_status")?.state || "unknown").toLowerCase();
    const running = RUNNING.includes(status);
    const p = num(S("print_progress")?.state) ?? (d.job?.progress || 0);
    const weight = num(S("print_weight")?.state) || d.job?.total || 0;
    const task = S("subtask_name")?.state;
    const remain = num(S("remaining_time")?.state);
    const unit = S("remaining_time")?.attributes?.unit_of_measurement;
    const remMin = remain == null ? null : unit === "h" ? remain * 60 : unit === "s" ? remain / 60 : remain;
    const end = S("end_time")?.state;
    const endTxt = end && !["unknown","unavailable"].includes(end) ? new Date(end).toLocaleTimeString(this._hass?.language, {hour: "2-digit", minute: "2-digit"}) : "–";
    const temp = a => { const x = num(S(a)?.state); return x == null ? "–" : `${Math.round(x)} °C`; };
    const tgt = (label, b) => { const y = num(S(b)?.state); return y ? `${label} · ${t.target} ${Math.round(y)}` : label; };
    const layer = num(S("current_layer")?.state), layers = num(S("total_layers")?.state);
    const C = 2 * Math.PI * 54, off = C * (1 - Math.max(0, Math.min(100, p)) / 100);
    const hm = m => m == null ? "–" : (m >= 60 ? `${Math.floor(m / 60)} h ${Math.round(m % 60)} min` : `${Math.round(m)} min`);
    const needs = running ? weight * (1 - p / 100) : 0;
    // cost: expected for the running print, otherwise the last recorded one
    const jc = running ? d.job_cost : null, cc = jc || (d.prints || []).find(x => !x.reverted && x.cost)?.cost;
    // filament feeding now
    let feed = "";
    const per = {};
    const wa = S("print_weight")?.attributes || {};
    for (const [k, v] of Object.entries(wa)) { const m = k.match(/^AMS (\d+) Tray (\d+)$/i); const g = num(v); if (!g) continue; const sl = m ? (m[1] === "1" ? m[2] : `${m[1]}-${m[2]}`) : /^external/i.test(k) ? "ext" : null; if (sl) per[sl] = (per[sl] || 0) + g; }
    if (running) {
      // every slot the print uses (slicer split per slot), plus the one feeding now
      const active = Object.entries(d.slots || {}).filter(([, v]) => v.tray?.active).map(([k]) => k);
      if (!Object.keys(per).length) for (const [k, v] of Object.entries(d.job?.weights || {})) { const g = num(v); if (g) per[k] = g; }
      const order = Object.keys(d.slots || {});
      const used = [...new Set([...Object.keys(per), ...active])].sort((a, b) => order.indexOf(a) - order.indexOf(b));
      for (const sl of used) {
        const slot = d.slots?.[sl] || {};
        const sp = this.spool(slot.spool_id), on = active.includes(sl);
        const need = (per[sl] ?? (used.length === 1 ? weight : 0)) * (1 - p / 100);
        const rem = sp ? num(sp.remaining_g) || 0 : null;
        const bad = rem != null && rem < need;
        feed += `<div class="feed ${bad ? "bad" : ""} ${on ? "now" : ""}"><div class="row"><span><span class="dot" style="background:${hex(sp?.color || slot.tray?.color)}"></span> <b>${esc(this.slotName(sl))}</b>${sp ? ` · ${esc(this.name(sp))}` : ""}${on && used.length > 1 ? ` <span class="on">${t.printing}</span>` : ""}</span>
          <span class="mono">${sp ? `${g0(rem)} / ${g0(need)}` : g0(need)}</span></div>
          ${sp ? `<div class="bar" style="--c:${hex(sp.color)}"><i style="width:${Math.min(100, rem / Math.max(1, num(sp.net_g) || 1000) * 100)}%"></i></div>` : ""}
          ${bad ? `<div class="bad-t">${esc(fmt(t.notEnough, {g: Math.ceil(need - rem)}))}</div>` : ""}</div>`;
      }
      if (used.length > 1) feed = `<div class="feedh muted">${esc(t.bySlot)}</div>` + feed;
    }
    return `<div id="live"><div class="live">
      <div class="ring"><svg width="128" height="128" viewBox="0 0 128 128"><circle cx="64" cy="64" r="54" fill="none" stroke="var(--divider-color)" stroke-width="10"/>
        <circle cx="64" cy="64" r="54" fill="none" stroke="var(--bfo-accent)" stroke-width="10" stroke-linecap="round" stroke-dasharray="${C.toFixed(1)}" stroke-dashoffset="${off.toFixed(1)}"/></svg>
        <div class="t"><b>${Math.round(p)} %</b>${layers ? `<span class="muted">${t.layer} ${layer ?? "–"} / ${layers}</span>` : ""}</div></div>
      <div style="flex:1;min-width:240px">
        <span class="pill ${running ? "run" : ""}">${esc(t.st[status] || status)}</span>
        <div class="job">${esc(task && !["unknown","unavailable"].includes(task) ? task : "–")}</div>
        <div class="stats">
          <div><b class="mono">${running ? hm(remMin) : "–"}</b><span class="muted">${t.left}</span></div>
          <div><b class="mono">${running ? endTxt : "–"}</b><span class="muted">${t.doneAt}</span></div>
          <div><b class="mono">${g0(weight)}</b><span class="muted">${t.perJob}</span></div>
          <div><b class="mono">${running ? g0(needs) : "–"}</b><span class="muted">${t.needs}</span></div>
          <div><b class="mono">${temp("nozzle_temp")}</b><span class="muted">${esc(tgt(t.nozzle, "target_nozzle_temp"))}</span></div>
          <div><b class="mono">${temp("bed_temp")}</b><span class="muted">${esc(tgt(t.bed, "target_bed_temp"))}</span></div>
          <div><b class="mono">${cc ? `${jc ? "≈ " : ""}${this.money(cc.total)}` : "–"}</b><span class="muted">${running ? t.cost : t.lastCost}</span></div>
        </div>
        ${cc ? `<div class="costline muted">${esc(this.costText(cc))}</div>` : ""}
      </div></div>${feed}</div>`;
  }

  dryDue(s) { const n = num(this._data?.dry_days) || 0, a = daysSince(s?.dried); return n > 0 && a !== null && a >= n; }

  slotHtml(slot, info) {
    const t = this.t, d = this._data, sp = this.spool(info.spool_id), tray = info.tray || {}, mm = info.mismatch;
    const active = (d.spools || []).filter(isActive);
    const opts = `<option value="">${t.none}</option>` + active.concat(sp && !active.includes(sp) ? [sp] : [])
      .map(x => `<option value="${esc(x.id)}" ${sp && x.id === sp.id ? "selected" : ""}>${esc(this.label(x))} · ${g0(x.remaining_g)}</option>`).join("");
    const cands = (mm?.candidates || []).map(code => (d.spools || []).find(x => x.code === code)).filter(Boolean).slice(0, 2);
    const ext = slot.startsWith("ext");
    return `<div class="slot ${tray.active ? "on" : ""}">
      <div class="hd"><span>${esc(ext ? extName(t, slot) : info.label)}</span>${tray.active ? `<span class="on">${t.printing}</span>` : `<span class="dot" style="background:${tray.empty ? "transparent" : hex(tray.color)}"></span>`}</div>
      <div data-open="${esc(sp?.id || "")}" style="cursor:${sp ? "pointer" : "default"}">${reel(sp, 92, {ams: tray.empty ? null : tray.color, finish: sp?.finish, spin: tray.active})}</div>
      ${sp ? `<div class="g mono">${g0(sp.remaining_g)}</div><div style="font-size:13px">${esc(sp.color_name || "")} <span class="badge ${esc(matBase(sp.material))}">${esc(sp.material)}</span></div><div class="muted mono" style="font-size:11px">${esc(sp.code || "")}</div>${this.dryDue(sp) ? `<div class="drychip" title="${esc(t.dried)}: ${esc(sp.dried)}, ${esc(fmt(t.daysAgo, {n: daysSince(sp.dried)}))}">${t.dryDue}</div>` : ""}`
           : `<div class="muted" style="font-size:12px">${t.reports}: ${tray.empty ? t.empty : esc(tray.type || "–")}</div>`}
      ${mm ? `<div class="warn ${mm.problem ? "" : "info"}"><b>${esc(sp ? fmt(t.changed, {n: sp.color_name || sp.code}) : fmt(t.unknown, {t: mm.type || ""}))}</b>
          ${cands.map(c => `<button class="b s" data-pick="${esc(slot)}" data-id="${esc(c.id)}">${esc(fmt(t.isIt, {n: `${c.code} ${this.name(c)}`}))}</button>`).join("")}
          <button class="b" data-fromams="${esc(slot)}">${t.addAms}</button></div>` : ""}
      <select data-assign="${esc(slot)}">${opts}</select>
    </div>`;
  }
  sec_ams() {
    const t = this.t, slots = Object.entries(this._data.slots || {});
    const ams = slots.filter(([k]) => !k.startsWith("ext")), ext = slots.filter(([k]) => k.startsWith("ext"));
    // one box per AMS unit: '1'..'9' = AMS 1, '2-1' = AMS 2, 'ht1' = AMS HT 1
    const units = [];
    for (const e of ams) {
      const k = e[0], u = k.startsWith("ht") ? "HT " + k.slice(2) : k.includes("-") ? k.split("-")[0] : "1";
      let box = units.find(b => b.u === u);
      if (!box) units.push(box = {u, slots: []});
      box.slots.push(e);
    }
    const many = units.length > 1;
    const unitBox = box => {
      const feeding = box.slots.find(([, v]) => v.tray?.active);
      return `<div class="ams${box.u.startsWith("HT") ? " ht" : ""}"><div class="slots">${box.slots.map(([k, v]) => this.slotHtml(k, v)).join("")}</div>
        <div class="amsfoot"><span>${many ? "AMS " + esc(box.u) : "AMS"}</span><span>${feeding ? esc(fmt(t.feeds, {s: feeding[1].label})) : ""}</span></div></div>`;
    };
    const hum = this._data.humidity;
    return `<div class="sec" data-sec="ams"><h2>${t.ams}${hum ? `<span class="sp"></span><span class="hum ${hum.high ? "hi" : ""}" title="max ${esc(hum.max)} %">${t.humidity} ${esc(Math.round(hum.value))} %</span>` : ""}</h2><div class="amswrap ${many || ext.length > 1 ? "many" : ""}">
      ${units.map(unitBox).join("")}
      ${ext.map(([k, v]) => `<div class="extbox">${this.slotHtml(k, v)}</div>`).join("")}
    </div>${this._data.unassigned_g > 0 ? `<p class="muted">${g0(this._data.unassigned_g)} ${t.unassigned}</p>` : ""}</div>`;
  }

  sec_code() {
    const t = this.t, r = this._codeRes;
    let res = "";
    if (r && r.spool) {
      const s = r.spool;
      res = `<div class="found">${reel(s, 64, {finish: s.finish})}<div style="flex:1;min-width:160px"><b class="mono">${esc(s.code)}</b> · ${esc(this.name(s))}<div class="muted">${esc([s.brand, g0(s.remaining_g), s.slot ? fmt(t.inSlot, {s: this.slotName(s.slot)}) : ""].filter(Boolean).join(" · "))}</div></div>
        <div class="acts"><span class="muted" style="align-self:center">${t.toSlot}:</span>${Object.entries(this._data.slots || {}).map(([k, v]) => `<button class="b ${s.slot === k ? "" : "s"}" data-codeslot="${esc(k)}">${esc(k.startsWith("ext") ? extName(t, k) : k)}</button>`).join("")}
        <button class="b s" data-weigh="${esc(s.id)}">${t.weigh}</button><button class="b s" data-edit="${esc(s.id)}">${t.edit}</button></div></div>`;
    } else if (r && r.code) {
      res = `<div class="found"><span>${esc(fmt(t.notFound, {c: r.code}))}</span><button class="b" data-newcode="${esc(r.code)}">${esc(fmt(t.newWithCode, {c: r.code}))}</button></div>`;
    }
    return `<div class="sec"><h2>${t.code}</h2><form class="codebar" id="codef"><input id="code" autocomplete="off" placeholder="${esc(t.codePh)}" value="${esc(this._code)}"><button class="b" type="submit">OK</button></form>
      ${res || `<div class="muted" style="margin-top:6px">${t.codeHint}</div>`}</div>`;
  }
  findCode(c) {
    const k = codeKey(c); if (!k) return null;
    const hit = (this._data.spools || []).filter(s => codeKey(s.code) === k || (s.old_codes || []).some(c => codeKey(c) === k));
    return hit.find(isActive) || hit.find(s => !s.archived) || hit[0] || null;
  }

  sec_low() {
    const t = this.t, low = this._data.low || [];
    return `<div class="sec" data-sec="low"><h2>${t.low} <span class="n">· ${low.length}</span><span class="sp"></span>${this._sections.includes("shelf") ? "" : `<button class="b s" data-add="1">+ ${t.add}</button>`}</h2>
      ${low.length ? low.map(g => `<div class="lowrow"><span class="dot" style="background:${hex(g.color)}"></span><span class="sp"><b>${esc([g.color_name, g.material].filter(Boolean).join(" "))}</b> <span class="muted">· ${g.spools} ${g.spools === 1 ? t.spool1 : t.spoolsN} · ${esc((g.codes || [g.code]).filter(Boolean).join(", "))}</span></span><span class="mono">${g0(g.total_g)}</span></div>`).join("")
        : `<div class="muted">${esc(fmt(t.allAbove, {g: g0(this._data.threshold)}))}</div>`}</div>`;
  }

  // identical spools (brand, material, finish, colours) in stock lie on one pile; empty ones stay single
  piles(items) {
    const out = [], at = {};
    for (const x of items) {
      if (!isActive(x)) { out.push([x]); continue; }
      const k = stackKey(x);
      if (at[k] == null) { at[k] = out.length; out.push([]); }
      out[at[k]].push(x);
    }
    return out;
  }

  pileTile(b, low, byBrand, open = false) {
    const t = this.t, x = b[0], total = b.reduce((a, y) => a + (num(y.remaining_g) || 0), 0);
    // in front: the spool in a slot, else the open one with the least left
    const cur = b.find(y => y.slot) || b.slice().sort((p, q) => (num(p.remaining_g) || 0) - (num(q.remaining_g) || 0))[0];
    const pct = Math.max(0, Math.min(100, (num(cur.remaining_g) || 0) / (num(cur.net_g) || 1000) * 100));
    const isLow = (num(cur.remaining_g) || 0) <= (num(cur.low_g) ?? num(this._data.threshold) ?? 0);
    return `<button class="sp-item stk ${open ? "on" : ""}" data-stack="${esc(stackKey(x))}" title="${esc(open ? t.collapse : b.map(y => `${y.code} · ${g0(y.remaining_g)}`).join("\n"))}">${pile(b, 72, cur)}
      <span class="nm">${esc(x.color_name || x.material)}<span class="cnt">${open ? "▴ " : ""}×${b.length}</span></span><span class="cd mono">${esc(byBrand ? x.material || "" : x.brand || x.material || "")}</span>
      <span class="gg mono ${low.has(x.line) ? "lo" : ""}">${g0(total)}</span><span class="bar"><i style="width:${pct.toFixed(0)}%;background:${isLow ? "#e5484d" : "#30a46c"}"></i></span>${cur.slot ? `<span class="sl">${esc(this.slotName(cur.slot))}</span>` : ""}</button>`;
  }

  sec_shelf() {
    const t = this.t, d = this._data, q = this._q.trim().toLowerCase(), s = d.summary || {};
    const all = (d.spools || []).filter(x => this._showArch || !x.archived);
    const mats = [...new Set(all.filter(isActive).map(x => matBase(x.material)))].sort();
    let list = all.filter(x => isActive(x) || (this._showEmpty && x.empty && !x.archived) || (this._showArch && x.archived));
    if (this._mat) list = list.filter(x => matBase(x.material) === this._mat);
    const brandOf = x => String(x.brand || "").trim();
    const brands = [...new Set(all.map(brandOf).filter(Boolean))].sort((a, b) => a.localeCompare(b));
    if (this._brand) list = list.filter(x => brandOf(x) === this._brand);
    const byBrand = this._by === "brand";
    if (q) list = list.filter(x => [x.code, x.color_name, x.material, x.brand, x.location, x.note].join(" ").toLowerCase().includes(q));
    const groups = {};
    for (const x of list) (groups[(byBrand ? brandOf(x) || "\uffff" : matBase(x.material)) || "?"] ||= []).push(x);
    const low = new Set((d.low || []).map(g => g.key));
    const tile = x => `<button class="sp-item ${isActive(x) ? "" : "off"}" data-open="${esc(x.id)}">${reel(x, 72)}
          <span class="nm">${esc(x.color_name || x.material)}</span><span class="cd mono">${esc(x.code || "")}${byBrand ? ` · ${esc(x.material || "")}` : x.brand ? ` · ${esc(x.brand)}` : ""}</span>
          <span class="gg mono ${low.has(x.line) ? "lo" : ""}">${g0(x.remaining_g)}</span>${x.slot ? `<span class="sl">${esc(this.slotName(x.slot))}</span>` : x.elsewhere ? `<span class="sl muted">${esc(x.elsewhere)}</span>` : ""}</button>`;
    const html = Object.keys(groups).sort().map(m => {
      const items = groups[m].sort((a, b) => (byBrand ? String(a.material).localeCompare(String(b.material)) : 0) || String(a.color_name).localeCompare(String(b.color_name)) || String(a.code).localeCompare(String(b.code)));
      const total = items.filter(isActive).reduce((a, x) => a + (num(x.remaining_g) || 0), 0);
      return `<div class="group"><div class="gh">${byBrand ? `<b>${esc(m === "\uffff" ? t.noBrand : m)}</b>` : `<span class="badge ${esc(m)}">${esc(m)}</span>`}<span class="muted mono">${items.length} · ${g0(total)}</span></div>
        <div class="shelf">${this.piles(items).map(b => b.length === 1 || this._open.has(stackKey(b[0])) ? (b.length > 1 ? this.pileTile(b, low, byBrand, true) : "") + b.map(tile).join("") : this.pileTile(b, low, byBrand)).join("")}</div></div>`;
    }).join("");
    return `<div class="sec"><h2>${t.shelf} <span class="n mono">· ${s.spools ?? 0} ${t.spools} · ${g0(s.total_g)}${s.value ? ` · ${this.money(s.value)}` : ""}</span></h2>
      <div class="tools"><input type="search" id="q" placeholder="${esc(t.search)}" value="${esc(this._q)}">
        <button class="chip ${this._mat ? "" : "on"}" data-mat="">${t.all}</button>${mats.map(m => `<button class="chip ${this._mat === m ? "on" : ""}" data-mat="${esc(m)}">${esc(m)}</button>`).join("")}
        ${brands.length ? `<select id="brand" class="chip" style="width:auto">${[["", t.allBrands], ...brands.map(b => [b, b])].map(([v, l]) => `<option value="${esc(v)}" ${this._brand === v ? "selected" : ""}>${esc(l)}</option>`).join("")}</select>` : ""}
        <label class="muted" style="display:flex;gap:6px;align-items:center">${t.groupBy} <select id="by" class="chip" style="width:auto"><option value="mat" ${byBrand ? "" : "selected"}>${t.byMat}</option><option value="brand" ${byBrand ? "selected" : ""}>${t.byBrand}</option></select></label>
        <label class="muted" style="display:flex;gap:6px;align-items:center"><input type="checkbox" id="emp" style="width:auto" ${this._showEmpty ? "checked" : ""}>${t.showEmpty}</label>
        <label class="muted" style="display:flex;gap:6px;align-items:center"><input type="checkbox" id="arc" style="width:auto" ${this._showArch ? "checked" : ""}>${t.showArchived}</label>
        <button class="b s" data-brands="1">${t.brands}</button><button class="b s" data-mats="1">${t.materials}</button><button class="b s" data-export="1">${t.exportCsv}</button><button class="b s" data-import="1">${t.importCsv}</button><button class="b s" data-fm="1">${t.fm}</button><button class="b s" data-labels="1">${t.labels}</button><button class="b" data-add="1">${t.add}</button></div>
      ${html || `<p class="muted">${t.noSpools}</p>`}</div>`;
  }

  sec_history() {
    const t = this.t, d = this._data, lang = this._hass?.language;
    const when = ts => { if (!ts) return ""; const x = new Date(ts * 1000); return `${x.toLocaleDateString(lang, {day: "numeric", month: "numeric"})}<br>${x.toLocaleTimeString(lang, {hour: "2-digit", minute: "2-digit"})}`; };
    const rows = (d.prints || []).slice(0, this._config.history_rows || 10).map(p => `<tr class="${p.reverted ? "off" : ""}">
      <td class="mono nw">${when(p.ended)}</td><td class="pn">${esc(p.name || "—")}<div class="muted">${esc(t.st[p.state] || p.state)}${p.factor < 1 ? ` · ${Math.round(p.factor * 100)} %` : ""}</div>
        <div class="parts mono">${(p.parts || []).map(x => `<span>${esc(x.code || "?")} ${x.grams.toFixed(1)} g</span>`).join("")}${p.unassigned_g > 0 ? `<span class="muted">${p.unassigned_g.toFixed(1)} g ${t.unassigned}</span>` : ""}</div></td>
      <td class="mono nw" style="text-align:right"><b>${p.total_g.toFixed(1)} g</b>${p.cost ? `<div title="${esc(this.costText(p.cost))}">${this.money(p.cost.total)}</div>` : ""}</td>
      <td style="text-align:right">${p.reverted ? `<span class="muted">${t.reverted}</span>` : `<button class="b s" data-revert="${esc(p.id)}">${t.revert}</button>`}</td></tr>`).join("");
    const m = (d.months || [])[0];
    const month = m ? `<div class="monthline"><b>${t.month}</b><span class="mono">${g0(m.grams)}</span><span class="mono">${this.money(m.cost)}</span><span class="muted">${m.prints} ${t.printsN}</span></div>` : "";
    return `<div class="sec"><h2>${t.history} <span class="n">· ${d.print_count || 0}</span><span class="sp"></span>${(d.stats || []).length ? `<button class="b s" data-stats="1">${t.stats}</button>` : ""}</h2>${month}${rows ? `<table>${rows}</table>` : `<p class="muted">${t.nothing}</p>`}</div>`;
  }

  // ---------------------------------------------------------------- events
  bind() {
    const r = this.shadowRoot, $ = s => r.querySelector(s), $$ = s => r.querySelectorAll(s);
    $$("[data-assign]").forEach(el => el.onchange = () => this.call("assign_slot", {slot: el.dataset.assign, spool: el.value || null}));
    $$("[data-pick]").forEach(el => el.onclick = () => this.call("assign_slot", {slot: el.dataset.pick, spool: el.dataset.id}));
    $$("[data-fromams]").forEach(el => el.onclick = () => this.call("add_spool_from_slot", {slot: el.dataset.fromams}));
    $$("[data-open]").forEach(el => el.onclick = () => el.dataset.open && this.openSpool(el.dataset.open));
    $$("[data-edit]").forEach(el => el.onclick = () => this.openEdit(el.dataset.edit));
    $$("[data-weigh]").forEach(el => el.onclick = () => this.openWeigh(el.dataset.weigh));
    $$("[data-add]").forEach(el => el.onclick = () => this.openEdit(null));
    $$("[data-brands]").forEach(el => el.onclick = () => this.openBrands());
    $$("[data-mats]").forEach(el => el.onclick = () => this.openMaterials());
    $$("[data-export]").forEach(el => el.onclick = () => this.exportCsv());
    $$("[data-import]").forEach(el => el.onclick = () => this.openImport());
    $$("[data-fm]").forEach(el => el.onclick = () => this.openFm());
    $$("[data-labels]").forEach(el => el.onclick = () => this.openLabels());
    $$("[data-stats]").forEach(el => el.onclick = () => this.openStats());
    $$("[data-revert]").forEach(el => el.onclick = () => this.call("revert_print", {print_id: el.dataset.revert}));
    $$("[data-mat]").forEach(el => el.onclick = () => { this._mat = el.dataset.mat; this.render(); });
    $$("[data-stack]").forEach(el => el.onclick = () => { const k = el.dataset.stack; this._open.has(k) ? this._open.delete(k) : this._open.add(k); this.render(); });
    $$("[data-printer]").forEach(el => el.onclick = () => this.pickPrinter(el.dataset.printer));
    const br = $("#brand"); if (br) br.onchange = () => { this._brand = br.value; this.render(); };
    const by = $("#by"); if (by) by.onchange = () => { this._by = by.value; try { localStorage.setItem("bfo-group-by", by.value); } catch (e) { /* private mode */ } this.render(); };
    const q = $("#q"); if (q) q.oninput = () => { this._q = q.value; const pos = q.selectionStart; this.render(); const n = r.getElementById("q"); n.focus(); n.setSelectionRange(pos, pos); };
    const emp = $("#emp"); if (emp) emp.onchange = () => { this._showEmpty = emp.checked; this.render(); };
    const arc = $("#arc"); if (arc) arc.onchange = () => { this._showArch = arc.checked; this.render(); };
    const cf = $("#codef");
    if (cf) {
      const ci = $("#code"); ci.oninput = () => { this._code = ci.value; };
      cf.onsubmit = ev => { ev.preventDefault(); const c = ci.value.trim(); if (!c) { this._codeRes = null; this.render(); return; } const s = this.findCode(c); this._codeRes = s ? {spool: s} : {code: c.toUpperCase()}; this.render(); };
    }
    $$("[data-codeslot]").forEach(el => el.onclick = async () => { const s = this._codeRes?.spool; if (s && await this.call("assign_slot", {slot: el.dataset.codeslot, spool: s.id})) { this._codeRes = null; this._code = ""; } });
    $$("[data-newcode]").forEach(el => el.onclick = () => this.openEdit(null, {code: el.dataset.newcode, ...fromCode(el.dataset.newcode, this._data?.materials), ...this.brandFromCode(el.dataset.newcode)}));
  }
  refreshCode() { if (this._codeRes?.spool) this._codeRes.spool = this.spool(this._codeRes.spool.id) || this._codeRes.spool; }

  dialog(html, onReady) {
    const dlg = this.shadowRoot.getElementById("dlg");
    dlg.innerHTML = `<div class="dlg">${html}</div>`;
    this._dlg = dlg;
    const seq = this._seq = (this._seq || 0) + 1;
    dlg.onclose = () => { if (this._seq !== seq) return; this._dlg = null; this.refreshCode(); this.render(); };
    dlg.showModal();
    onReady(dlg);
  }

  openSpool(id) {
    const t = this.t, s = this.spool(id); if (!s) return;
    const row = (k, v) => v || v === 0 ? `<span class="muted">${esc(k)}</span><span>${esc(v)}</span>` : "";
    this.dialog(`<h3>${esc(s.code)} · ${esc(this.name(s))}${s.archived ? ` <span class="muted">(${esc(t.archivedL)})</span>` : ""}</h3>
      <div class="detail">${reel(s, 110, {finish: s.finish})}<div class="kv">
        ${row(this.field("remaining_g"), `${g0(s.remaining_g)} / ${g0(s.net_g)}${s.estimate ? ` (${t.estimate})` : ""}`)}${row(this.field("brand"), s.brand)}${row(this.field("finish"), s.finish ? this.finishName(s.finish) : "")}${row(t.dried, s.dried ? `${s.dried} (${fmt(t.daysAgo, {n: daysSince(s.dried)})})` : "")}
        ${row(this.field("slot"), s.slot ? this.slotName(s.slot) : "")}${row(this.field("tare_g"), `${g0(s.tare_eff)} · ${t.tareSrc[s.tare_src] || ""}`)}${row(this.field("price"), s.price != null ? `${s.price} €` : "")}
        ${row(this.field("location"), s.location)}${row(this.field("note"), s.note)}</div></div>
      <div class="form"><label class="full">${t.toSlot}<select id="slot"><option value="">${t.none}</option>${Object.entries(this._data.slots || {}).map(([k, v]) => `<option value="${esc(k)}" ${s.slot === k ? "selected" : ""}>${esc(v.label)}</option>`).join("")}</select></label></div>
      <div class="dacts"><span class="left"><button class="b s" id="w">${t.weigh}</button><button class="b s" id="e">${t.edit}</button><button class="b s" id="q">${t.label}</button>${s.archived ? `<button class="b" id="rs">${esc(t.restore)}</button>` : ""}</span><button class="b s" id="c">${t.close}</button></div>`, dlg => {
      dlg.querySelector("#c").onclick = () => dlg.close();
      const rs = dlg.querySelector("#rs");
      if (rs) rs.onclick = async () => { if (await this.call("update_spool", {spool: id, archived: false})) dlg.close(); };
      dlg.querySelector("#q").onclick = () => { this._seq++; this.openLabel(id); };
      dlg.querySelector("#slot").onchange = async ev => { const v = ev.target.value; if (v) await this.call("assign_slot", {slot: v, spool: id}); else if (s.slot) await this.call("assign_slot", {slot: s.slot, spool: null}); dlg.close(); };
      dlg.querySelector("#w").onclick = () => { this._seq++; this.openWeigh(id); };
      dlg.querySelector("#e").onclick = () => { this._seq++; this.openEdit(id); };
    });
  }

  labelHtml(s, svg) {
    const sw = spoolColors(s, finishOf(s)).map(c => `<span class="sw" style="background:${c}"></span>`).join("");
    return `<div class="qrlabel"><div class="qr">${svg}</div><div class="qrtxt"><b class="mono">${esc(s.code)}</b><div>${sw}${esc(this.name(s))}</div><div class="muted">${esc([s.brand, s.net_g ? g0(s.net_g) : ""].filter(Boolean).join(" · "))}</div></div></div>`;
  }

  async openLabel(id) {
    const t = this.t, s = this.spool(id); if (!s) return;
    const tag = tagOf(s);
    let svg = "";
    try { svg = await qrSvg(tagUrl(s)); } catch (e) { svg = ""; }
    const label = this.labelHtml(s, svg);
    this.dialog(`<h3>${t.label}</h3>${label}
      <p class="muted">${esc(fmt(t.labelHint, {id: tag}))}</p>
      <div class="dacts"><span class="left"><button class="b" id="p">${t.print}</button><button class="b s" id="cp">${t.copyTag}</button></span><button class="b s" id="c">${t.close}</button></div>`, dlg => {
      dlg.querySelector("#c").onclick = () => dlg.close();
      dlg.querySelector("#cp").onclick = async ev => { try { await navigator.clipboard.writeText(tag); ev.target.textContent = t.copied; } catch (e) { ev.target.textContent = tag; } };
      dlg.querySelector("#p").onclick = () => printHtml(`@page{margin:6mm}${LABEL_CSS}.qrlabel{width:62mm}`, label);
    });
  }

  statRows(period, dim) {
    const rows = {}, tot = {g: 0, c: 0, n: 0};
    for (const p of this._data.stats || []) {
      for (const [k, m] of Object.entries(p.months || {})) {
        if (period !== "all" && !(k === period || (period.length === 4 && k.startsWith(period + "-")))) continue;
        tot.g += num(m.grams) || 0; tot.c += num(m.cost) || 0; tot.n += num(m.prints) || 0;
        const add = (name, g, c) => { const r = rows[name] ||= [0, 0]; r[0] += g; r[1] += c; };
        if (dim === "printer") add(p.printer, num(m.grams) || 0, num(m.cost) || 0);
        else for (const [name, [g, c]] of Object.entries(m[dim] || {})) add(name, num(g) || 0, num(c) || 0);
      }
    }
    return {tot, rows: Object.entries(rows).filter(([, [g]]) => g > 0).sort((a, b) => b[1][0] - a[1][0])};
  }

  openStats() {
    const t = this.t, lang = this._hass?.language;
    const keys = [...new Set((this._data.stats || []).flatMap(p => Object.keys(p.months || {})))].sort().reverse();
    const years = [...new Set(keys.map(k => k.slice(0, 4)))];
    const mname = k => { const [y, m] = k.split("-"); return new Date(+y, m - 1, 1).toLocaleDateString(lang, {month: "long", year: "numeric"}); };
    let period = keys[0] || "all", dim = "mat";
    const many = (this._data.stats || []).length > 1;
    const body = () => {
      const {tot, rows} = this.statRows(period, dim), top = rows.length ? rows[0][1][0] : 1;
      return `<div class="monthline"><b>${esc(period === "all" ? t.allTime : period.length === 4 ? period : mname(period))}</b><span class="mono">${g0(tot.g)}</span><span class="mono">${this.money(tot.c)}</span><span class="muted">${tot.n} ${t.printsN}</span></div>
        ${rows.length ? `<div class="statl">${rows.map(([name, [g, c]]) => `<div class="st"><span class="nm">${esc(name === "?" ? "—" : name)}</span><span class="bar"><i style="width:${(g / top * 100).toFixed(1)}%"></i></span><span class="mono">${g0(g)}</span><span class="mono">${this.money(c)}</span></div>`).join("")}</div>` : `<p class="muted">${t.noData}</p>`}`;
    };
    this.dialog(`<h3>${t.stats}</h3>
      <div class="tools"><select id="per" class="chip" style="width:auto">${keys.map(k => `<option value="${k}">${esc(mname(k))}</option>`).join("")}${years.map(y => `<option value="${y}">${y}</option>`).join("")}<option value="all">${esc(t.allTime)}</option></select>
        <label class="muted" style="display:flex;gap:6px;align-items:center">${t.groupBy} <select id="dim" class="chip" style="width:auto"><option value="mat">${t.byMat}</option><option value="brand">${t.byBrand}</option>${many ? `<option value="printer">${t.printer}</option>` : ""}</select></label></div>
      <div id="sb">${body()}</div>
      <div class="dacts"><button class="b s" id="c">${t.close}</button></div>`, dlg => {
      const sb = dlg.querySelector("#sb");
      dlg.querySelector("#per").onchange = e => { period = e.target.value; sb.innerHTML = body(); };
      dlg.querySelector("#dim").onchange = e => { dim = e.target.value; sb.innerHTML = body(); };
      dlg.querySelector("#c").onclick = () => dlg.close();
    });
  }

  // labels of many spools at once, e.g. when setting up the stock: an A4 sheet to cut apart or a label printer roll
  openLabels() {
    const t = this.t, list = (this._data.spools || []).filter(isActive).sort((a, b) => String(a.code).localeCompare(String(b.code)));
    const layout = (() => { try { return localStorage.getItem("bfo-label-layout") || "sheet"; } catch (e) { return "sheet"; } })();
    this.dialog(`<h3>${t.labelsT}</h3><p class="muted">${esc(t.labelsHint)}</p>
      <div class="tools"><select id="lay" class="chip" style="width:auto">${[["sheet", t.sheet], ["roll", t.roll]].map(([v, l]) => `<option value="${v}" ${v === layout ? "selected" : ""}>${esc(l)}</option>`).join("")}</select>
        <button class="b s" id="all">${t.selAll}</button><button class="b s" id="none">${t.selNone}</button><span class="muted mono" id="cnt"></span></div>
      <div class="lbl-list">${list.map(s => `<label class="ck"><input type="checkbox" value="${esc(s.id)}" checked style="width:auto"><span class="dot" style="background:${hex(s.color)}"></span><b class="mono">${esc(s.code)}</b> <span class="muted">${esc(this.name(s))}${s.brand ? ` · ${esc(s.brand)}` : ""}</span></label>`).join("") || `<p class="muted">${t.noSpools}</p>`}</div>
      <div class="dacts"><span class="left"><button class="b" id="p">${t.print}</button></span><button class="b s" id="c">${t.close}</button></div>`, dlg => {
      const boxes = [...dlg.querySelectorAll(".lbl-list input")], cnt = dlg.querySelector("#cnt"), pb = dlg.querySelector("#p");
      const upd = () => { const n = boxes.filter(b => b.checked).length; cnt.textContent = `${n} / ${boxes.length}`; pb.disabled = !n; };
      boxes.forEach(b => b.onchange = upd);
      dlg.querySelector("#all").onclick = () => { boxes.forEach(b => b.checked = true); upd(); };
      dlg.querySelector("#none").onclick = () => { boxes.forEach(b => b.checked = false); upd(); };
      dlg.querySelector("#c").onclick = () => dlg.close();
      upd();
      pb.onclick = async () => {
        const lay = dlg.querySelector("#lay").value;
        try { localStorage.setItem("bfo-label-layout", lay); } catch (e) { /* private mode */ }
        const pick = boxes.filter(b => b.checked).map(b => this.spool(b.value)).filter(Boolean);
        let labels;
        try { labels = await Promise.all(pick.map(async s => this.labelHtml(s, await qrSvg(tagUrl(s))))); } catch (e) { labels = pick.map(s => this.labelHtml(s, "")); }
        if (lay === "roll") printHtml(`@page{size:62mm 29mm;margin:0}${LABEL_CSS}.qrlabel{width:62mm;height:29mm;padding:2mm 3mm;break-after:page}.mono{font-size:10pt}.qrlabel:last-child{break-after:auto}`, labels.join(""));
        else printHtml(`@page{size:A4;margin:8mm}${LABEL_CSS}.sheet{display:grid;grid-template-columns:repeat(3,1fr);grid-auto-rows:35mm}
          .qrlabel{border:.2mm dashed #bbb;padding:2mm 3mm;break-inside:avoid}.qrtxt{min-width:0}.qrtxt div{overflow-wrap:anywhere;display:-webkit-box;-webkit-box-orient:vertical;-webkit-line-clamp:2;overflow:hidden}`, `<div class="sheet">${labels.join("")}</div>`);
      };
    });
  }

  openEdit(id, preset = {}) {
    const t = this.t, s = id ? this.spool(id) : {material: "PLA", net_g: 1000, remaining_g: 1000, color: "#000000", ...preset};
    const f = (k, type = "text", extra = "", cls = "") => `<label class="${cls}">${esc(this.field(k))}<input name="${k}" type="${type}" value="${esc(s[k] ?? "")}" ${extra}></label>`;
    const brands = (this._data.brands || []).slice();
    if (s.brand && !this.brand(s.brand)) brands.push({name: s.brand, abbr: autoAbbr(s.brand)});
    const cur = this.brand(s.brand)?.name || s.brand || "";
    const slots = Object.entries(this._data.slots || {});
    const xs = String(s.colors || "").split(",").map(x => x.trim()).filter(Boolean);
    this.dialog(`<h3>${id ? `${t.edit}: ${esc(s.code)}` : t.add}</h3>
      <form class="form" id="f">
        ${f("code", "text", `placeholder="auto" style="text-transform:uppercase"`)}
        <label>${esc(this.field("brand"))}<select name="brand"><option value="">—</option>${brands.map(b => `<option value="${esc(b.name)}" ${b.name === cur ? "selected" : ""}>${esc(b.name)}${b.abbr ? ` (${esc(b.abbr)})` : ""}</option>`).join("")}<option value="__new">${esc(t.newBrand)}</option></select></label>
        <label>${esc(this.field("material"))}<select name="material">${this.matOptions(s.material)}</select></label>
        <label>${esc(this.field("finish"))}<select name="finish">${FINISHES.map(x => `<option value="${x}" ${x === (s.finish || "") ? "selected" : ""}>${esc(this.finishName(x))}</option>`).join("")}</select></label>
        <div class="full nb" id="nb" hidden><div class="form3">
          <label>${esc(t.brandName)}<input name="nb_name" autocomplete="off"></label>
          <label>${esc(t.abbr)}<input name="nb_abbr" maxlength="4" style="text-transform:uppercase"></label>
          <label>${esc(t.tare)}<input name="nb_tare" type="number" min="0" step="1" placeholder="${GENERIC_TARE}"></label></div>
          <div class="muted" id="nbh"></div></div>
        <div class="full nb" id="nm" hidden><div class="form3">
          <label>${esc(t.matName)}<input name="nm_name" autocomplete="off"></label>
          <label>${esc(t.codeStart)}<input name="nm_prefix" maxlength="4" style="text-transform:uppercase"></label></div>
          <div class="muted" id="nmh"></div></div>
        <div class="full muted needs" id="mh"></div>
        ${f("color_name")}
        <label>${esc(this.field("color"))}<input name="color" type="color" value="${hex(s.color)}" style="height:38px;padding:2px"></label>
        <div class="full xc" id="xc" hidden><span>${esc(this.field("colors"))}</span><input name="c2" type="color" value="${hex(xs[0] || "#ffffff")}">
          <label class="ck" id="c3w"><input type="checkbox" name="use3" style="width:auto" ${xs[1] ? "checked" : ""}>${esc(t.third)}</label><input name="c3" type="color" value="${hex(xs[1] || "#ffffff")}">${reel({...s, remaining_g: 1000, net_g: 1000}, 44, {cls: "xprev"})}</div>
        ${f("net_g", "number", `min="0" step="1"`)}${f("remaining_g", "number", `min="0" step="0.1"`)}
        <label>${esc(t.gross)}<input name="gross_g" type="number" min="0" step="1" inputmode="decimal"></label>
        ${f("tare_g", "number", `min="0" step="1" placeholder="${esc(s.tare_eff ?? "")}"`)}
        <div class="scale full" id="wres"></div>
        ${f("price", "number", `min="0" step="0.01"`)}${f("low_g", "number", `min="0" step="10" placeholder="${esc(this._data.threshold)}"`)}
        ${f("location", "text", "")}
        <label>${esc(t.dried)}<span class="drow"><input name="dried" type="date" value="${esc(s.dried || "")}"><button type="button" class="b s" id="dtoday">${esc(t.driedToday)}</button></span></label>
        <label class="full">${esc(this.field("slot"))}<select name="slot"><option value="">${t.none}</option>${slots.map(([k, v]) => `<option value="${esc(k)}" ${s.slot === k ? "selected" : ""}>${esc(v.label)}</option>`).join("")}</select></label>
        <label class="full">${esc(this.field("note"))}<textarea name="note" rows="2">${esc(s.note || "")}</textarea></label>
        ${id ? `<label class="ck"><input type="checkbox" name="empty" ${s.empty ? "checked" : ""}>${t.empty}</label>` : ""}
      </form>
      <div class="dacts">${id ? `<span class="left"><button class="b s" id="arch">${t.archive}</button><button class="b d" id="del">${t.del}</button></span>` : ""}
        <button class="b s" id="cancel">${t.cancel}</button><button class="b" id="save">${t.save}</button></div>`, dlg => {
      const form = dlg.querySelector("#f");
      const E = form.elements, wres = dlg.querySelector("#wres"), nb = dlg.querySelector("#nb"), nbh = dlg.querySelector("#nbh");
      const isNew = () => E.brand.value === "__new";
      const isNewMat = () => E.material.value === "__newmat";
      const nm = dlg.querySelector("#nm"), nmh = dlg.querySelector("#nmh"), mh = dlg.querySelector("#mh");
      const matUi = () => {
        nm.hidden = !isNewMat();
        const p = codeKey(E.nm_prefix.value) || codeKey(E.nm_name.value).slice(0, 3);
        nmh.textContent = isNewMat() && p ? fmt(t.codeStartHint, {p}) : "";
        mh.textContent = isNewMat() ? "" : this.needsText(E.material.value);
      };
      E.material.onchange = () => { matUi(); if (isNewMat()) E.nm_name.focus(); };
      dlg.querySelector("#dtoday").onclick = () => { E.dried.value = today(); };
      const xc = dlg.querySelector("#xc"), c3w = dlg.querySelector("#c3w");
      const extra = () => { const f = E.finish.value, three = f === "tri" || (f === "gradient" && E.use3.checked); return MULTI[f] ? [E.c2.value, ...(three ? [E.c3.value] : [])].join(",") : ""; };
      const xcUi = () => {
        const f = E.finish.value;
        xc.hidden = !MULTI[f]; c3w.hidden = f !== "gradient"; E.c3.hidden = f === "dual" || (f === "gradient" && !E.use3.checked);
        if (MULTI[f]) xc.querySelector(".reel").outerHTML = reel({...s, color: E.color.value, colors: extra(), finish: f, remaining_g: 1000, net_g: 1000}, 44, {cls: "xprev"});
      };
      E.finish.onchange = E.use3.onchange = E.c2.oninput = E.c3.oninput = E.color.oninput = xcUi;
      xcUi();
      E.nm_name.oninput = E.nm_prefix.oninput = matUi;
      matUi();
      let abbrTouched = false;
      const brandUi = () => {
        nb.hidden = !isNew();
        if (isNew() && !abbrTouched) E.nb_abbr.value = autoAbbr(E.nb_name.value);
        nbh.textContent = E.nb_abbr.value ? fmt(t.abbrHint, {a: codeKey(E.nb_abbr.value)}) : "";
        scale();
      };
      E.brand.onchange = () => { brandUi(); if (isNew()) E.nb_name.focus(); };
      E.nb_name.oninput = brandUi;
      E.nb_abbr.oninput = () => { abbrTouched = !!E.nb_abbr.value; brandUi(); };
      E.nb_tare.oninput = () => scale();
      const scale = () => {
        const [tv, src] = isNew() ? this.tareFor(null, E.tare_g.value, E.nb_tare.value) : this.tareFor(E.brand.value, E.tare_g.value);
        E.tare_g.placeholder = String(tv);
        if (E.gross_g.value === "") { wres.className = "scale full muted"; wres.textContent = t.scaleHint; return; }
        const r = Math.max(0, Math.round((Number(E.gross_g.value) - tv) * 10) / 10);
        E.remaining_g.value = r;
        wres.className = "scale full on";
        wres.innerHTML = `<div>${esc(fmt(t.byScale, {r: g0(r), g: g0(E.gross_g.value), t: g0(tv)}))}</div>
          <div class="muted">${esc(t.tare.replace(/\s*\(.*\)$/, ""))}: ${esc(g0(tv))} · ${esc(t.tareSrc[src] || "")}</div>`;
      };
      E.gross_g.oninput = E.tare_g.oninput = scale;
      E.remaining_g.oninput = () => { if (E.gross_g.value !== "") { E.gross_g.value = ""; scale(); } };
      scale();
      dlg.querySelector("#cancel").onclick = () => dlg.close();
      dlg.querySelector("#save").onclick = async () => {
        const fd = new FormData(form), data = {};
        for (const k of ["code","brand","material","finish","color_name","location","note","dried"]) data[k] = (fd.get(k) || "").toString().trim();
        data.colors = extra();
        if (isNew()) {
          data.brand = (fd.get("nb_name") || "").toString().trim();
          const nbt = fd.get("nb_tare");
          const made = data.brand && await this.call("set_brand", {brand: data.brand, ...(E.nb_abbr.value ? {abbreviation: E.nb_abbr.value} : {}), ...(nbt !== "" && nbt != null ? {tare_g: Number(nbt)} : {})}, true);
          if (!made) { dlg.querySelector(".dacts").insertAdjacentHTML("beforebegin", `<div class="err">${esc(this._err || t.brandName)}</div>`); return; }
        }
        if (isNewMat()) {
          const name = (fd.get("nm_name") || "").toString().trim();
          if (!name) { E.nm_name.focus(); return; }
          const pre = (fd.get("nm_prefix") || "").toString().trim();
          const made = this.matInfo(name) || await this.call("set_material", {material: name, ...(pre ? {code_prefix: pre} : {})}, true);
          if (!made) { dlg.querySelector(".err")?.remove(); dlg.querySelector(".dacts").insertAdjacentHTML("beforebegin", `<div class="err">${esc(this._err)}</div>`); return; }
          data.material = this.matInfo(name)?.name || name;
        }
        data.code = data.code.toUpperCase();
        for (const k of ["net_g","remaining_g","tare_g","price","low_g"]) { const v = fd.get(k); data[k] = v === "" || v == null ? null : Number(v); }
        const c = fd.get("color"); data.color = [1, 3, 5].map(i => parseInt(c.slice(i, i + 2), 16));
        data.slot = fd.get("slot") || null;
        if (id) data.empty = !!fd.get("empty");
        else for (const k of Object.keys(data)) if (data[k] === null || data[k] === "") delete data[k];
        if (data.net_g == null) delete data.net_g; if (data.remaining_g == null) delete data.remaining_g;
        const gross = fd.get("gross_g");
        if (gross !== "" && gross != null) { data.gross_g = Number(gross); delete data.remaining_g; }
        const ok = id ? await this.call("update_spool", {spool: id, ...data}) : await this.call("add_spool", data, true);
        if (ok) { if (!id && ok.spool) { this._codeRes = {spool: ok.spool}; this._code = ok.spool.code; } dlg.close(); }
        else dlg.querySelector(".dacts").insertAdjacentHTML("beforebegin", `<div class="err">${esc(this._err)}</div>`);
      };
      if (id) {
        dlg.querySelector("#arch").onclick = async () => { if (await this.call("remove_spool", {spool: id})) dlg.close(); };
        dlg.querySelector("#del").onclick = async () => { if (confirm(t.confirmDel) && await this.call("remove_spool", {spool: id, delete: true})) { this._codeRes = null; dlg.close(); } };
      }
    });
  }

  openBrands() {
    const t = this.t, list = this._data.brands || [];
    this.dialog(`<h3>${t.brands}</h3><div class="muted" style="margin-bottom:10px">${esc(t.brandsHint)}</div>
      <div class="blist">${list.map(b => `<button class="brow" data-b="${esc(b.name)}"><span>${esc(b.name)}</span><span class="mono">${esc(b.abbr)}</span>
        <span class="muted mono">${g0(b.tare)}${b.tare_src === "generic" ? " ?" : ""}</span><span class="muted mono">${b.spools ? `${b.spools} ×` : ""}</span></button>`).join("")}</div>
      <div class="form3" style="margin-top:12px"><label>${esc(t.brandName)}<input id="bn" autocomplete="off"></label>
        <label>${esc(t.abbr)}<input id="ba" maxlength="4" style="text-transform:uppercase"></label>
        <label>${esc(t.tare)}<input id="bt" type="number" min="0" step="1" placeholder="${GENERIC_TARE}"></label></div>
      <div class="muted" id="bh" style="margin-top:6px"></div>
      <div class="dacts"><button class="b s" id="cancel">${t.close}</button><button class="b" id="save">${t.save}</button></div>`, dlg => {
      const bn = dlg.querySelector("#bn"), ba = dlg.querySelector("#ba"), bt = dlg.querySelector("#bt"), bh = dlg.querySelector("#bh");
      let touched = false;
      const hint = () => { bh.textContent = ba.value ? fmt(t.abbrHint, {a: codeKey(ba.value)}) : ""; };
      bn.oninput = () => { const b = this.brand(bn.value); if (!touched) ba.value = b ? b.abbr : autoAbbr(bn.value); hint(); };
      ba.oninput = () => { touched = !!ba.value; hint(); };
      dlg.querySelectorAll("[data-b]").forEach(el => el.onclick = () => {
        const b = this.brand(el.dataset.b); if (!b) return;
        bn.value = b.name; ba.value = b.abbr; touched = true;
        bt.value = b.tare_src === "brand" ? b.tare : ""; bt.placeholder = String(b.tare); hint(); ba.focus();
      });
      dlg.querySelector("#cancel").onclick = () => dlg.close();
      dlg.querySelector("#save").onclick = async () => {
        if (!bn.value.trim()) { bn.focus(); return; }
        const ok = await this.call("set_brand", {brand: bn.value.trim(), ...(ba.value ? {abbreviation: ba.value} : {}), ...(bt.value !== "" ? {tare_g: Number(bt.value)} : {})}, true);
        if (ok) dlg.close();
        else { dlg.querySelector(".err")?.remove(); dlg.querySelector(".dacts").insertAdjacentHTML("beforebegin", `<div class="err">${esc(this._err)}</div>`); }
      };
    });
  }

  openMaterials() {
    const t = this.t, list = this.mats();
    const used = {};
    for (const sp of this._data?.spools || []) if (isActive(sp)) used[String(sp.material || "").toLowerCase()] = (used[String(sp.material || "").toLowerCase()] || 0) + 1;
    const rows = MAT_GROUPS.map(g => { const ms = list.filter(m => m.group === g); return ms.length ? `<div class="mgrp">${esc(t.grp[g])}</div>` + ms.map(m => `<button class="brow mrow ${m.group === "own" ? "" : "ro"}" ${m.group === "own" ? `data-m="${esc(m.name)}"` : ""}><span>${esc(m.name)}</span><span class="mono">${esc(m.prefix)}</span>
        <span class="muted">${esc(matNeeds(m).map(k => t.need[k]).join(" · "))}</span><span class="muted mono">${used[m.name.toLowerCase()] ? `${used[m.name.toLowerCase()]} ×` : ""}</span></button>`).join("") : ""; }).join("");
    this.dialog(`<h3>${t.materials}</h3><div class="muted" style="margin-bottom:10px">${esc(t.matsHint)}</div>
      <div class="blist">${rows}</div>
      <div class="form3" style="margin-top:12px"><label>${esc(t.matName)}<input id="mn" autocomplete="off"></label>
        <label>${esc(t.codeStart)}<input id="mp" maxlength="4" style="text-transform:uppercase"></label></div>
      <div class="muted" id="mph" style="margin-top:6px"></div>
      <div class="dacts"><span class="left"><button class="b d" id="mdel" hidden>${t.removeMat}</button></span><button class="b s" id="cancel">${t.close}</button><button class="b" id="save">${t.save}</button></div>`, dlg => {
      const mn = dlg.querySelector("#mn"), mp = dlg.querySelector("#mp"), mph = dlg.querySelector("#mph"), del = dlg.querySelector("#mdel");
      const own = () => { const m = this.matInfo(mn.value); return m && m.group === "own" ? m : null; };
      const hint = () => { const p = codeKey(mp.value) || codeKey(mn.value).slice(0, 3); mph.textContent = mn.value.trim() && p ? fmt(t.codeStartHint, {p}) : ""; del.hidden = !own(); };
      mn.oninput = mp.oninput = hint;
      dlg.querySelectorAll("[data-m]").forEach(el => el.onclick = () => { const m = this.matInfo(el.dataset.m); if (!m) return; mn.value = m.name; mp.value = m.prefix; hint(); mp.focus(); });
      const fail = () => { dlg.querySelector(".err")?.remove(); dlg.querySelector(".dacts").insertAdjacentHTML("beforebegin", `<div class="err">${esc(this._err)}</div>`); };
      dlg.querySelector("#cancel").onclick = () => dlg.close();
      del.onclick = async () => { const m = own(); if (m && await this.call("set_material", {material: m.name, remove: true}, true)) dlg.close(); else fail(); };
      dlg.querySelector("#save").onclick = async () => {
        if (!mn.value.trim()) { mn.focus(); return; }
        if (await this.call("set_material", {material: mn.value.trim(), ...(mp.value ? {code_prefix: mp.value} : {})}, true)) dlg.close(); else fail();
      };
    });
  }

  exportCsv() {
    const comma = (1.5).toLocaleString(this._hass?.language || "en").includes(","), sep = comma ? ";" : ",";
    const cell = (k, v) => {
      if (v == null) return "";
      if (typeof v === "boolean") return v ? "1" : "";
      let x = String(v);
      if (comma && CSV_NUM.includes(k)) x = x.replace(".", ",");
      return x.includes(sep) || /["\n\r]/.test(x) ? `"${x.replace(/"/g, '""')}"` : x;
    };
    const lines = [CSV_COLS.join(sep)].concat((this._data.spools || []).map(sp => CSV_COLS.map(k => cell(k, sp[k])).join(sep)));
    const blob = new Blob(["\uFEFF" + lines.join("\r\n") + "\r\n"], {type: "text/csv;charset=utf-8"});
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = `filament-${new Date().toISOString().slice(0, 10)}.csv`;
    this.shadowRoot.appendChild(a); a.click(); a.remove();
    setTimeout(() => URL.revokeObjectURL(a.href), 5000);
  }

  openImport() {
    const t = this.t;
    this.dialog(`<h3>${t.importTitle}</h3><div class="muted" style="margin-bottom:12px">${esc(t.importHint)}</div>
      <input type="file" id="file" accept=".csv,text/csv,text/plain">
      <div id="prev" style="margin:12px 0"></div>
      <label class="ck" style="display:flex;gap:8px;align-items:center"><input type="checkbox" id="upd" checked style="width:auto">${t.updateExisting}</label>
      <div class="dacts"><button class="b s" id="cancel">${t.close}</button><button class="b" id="go" disabled>${t.doImport}</button></div>`, dlg => {
      let items = [];
      const prev = dlg.querySelector("#prev"), go = dlg.querySelector("#go");
      dlg.querySelector("#cancel").onclick = () => dlg.close();
      dlg.querySelector("#file").onchange = async ev => {
        const f = ev.target.files?.[0]; if (!f) return;
        items = csvParse(await f.text());
        const known = items.filter(x => x.code && this.findCode(x.code)).length;
        prev.innerHTML = items.length ? `<b>${esc(fmt(t.importFound, {n: items.length, a: items.length - known, u: known}))}</b>` : `<span class="err">${esc(t.importNone)}</span>`;
        go.disabled = !items.length;
      };
      go.onclick = async () => {
        go.disabled = true;
        const r = await this.call("import_spools", {spools: items, update_existing: dlg.querySelector("#upd").checked}, true);
        if (!r) { prev.innerHTML = `<div class="err">${esc(this._err)}</div>`; go.disabled = false; return; }
        prev.innerHTML = `<b>${esc(fmt(t.importDone, {a: r.added ?? 0, u: r.updated ?? 0, s: r.skipped ?? 0}))}</b>` +
          (r.errors || []).map(e => `<div class="err" style="margin:6px 0 0">${esc(fmt(t.importRow, {r: e.row, e: e.error}))}</div>`).join("");
      };
    });
  }

  fmTodo() { return (this._data?.spools || []).filter(s => !s.archived && !s.empty && !s.fm_id); }
  fmExportHtml() {
    const t = this.t, n = this.fmTodo().length;
    return `<h4>${esc(t.fmExport)}</h4><div class="muted">${esc(t.fmExportHint)}</div>
      <p id="xcount">${esc(n ? fmt(t.fmExportN, {n}) : t.fmExportNone)}</p><div id="xres"></div>
      <div class="dacts"><button class="b s" id="xgo">${esc(n ? fmt(t.fmExportGo, {n}) : t.fmExportSync)}</button></div>`;
  }
  fmExportBind(dlg) {
    const t = this.t, go = dlg.querySelector("#xgo"), res = dlg.querySelector("#xres");
    if (!go) return;
    go.onclick = async () => {
      go.disabled = true;
      const r = await this.call("filament_manager_sync", {}, true);
      if (!r) { res.innerHTML = `<div class="err">${esc(this._err)}</div>`; go.disabled = false; return; }
      // what is left once the cloud is done: the count and the button follow
      const left = r.left ?? 0, count = dlg.querySelector("#xcount");
      if (count) count.textContent = left ? fmt(t.fmExportN, {n: left}) : t.fmExportNone;
      go.textContent = left ? fmt(t.fmExportGo, {n: left}) : t.fmExportSync; go.disabled = false;
      const parts = [];
      if (r.imported) parts.push(fmt(t.fmSyncImported, {n: r.imported}));
      if (r.linked) parts.push(fmt(t.fmExportDone, {a: r.linked}));
      if (r.profiles) parts.push(fmt(t.fmExportProfiles, {p: r.profiles}));
      if (r.weights) parts.push(fmt(t.fmExportWeights, {w: r.weights}));
      if ((r.archived || []).length) parts.push(fmt(t.fmExportArchived, {c: r.archived.join(", ")}));
      if ((r.emptied || []).length) parts.push(fmt(t.fmSyncEmptied, {c: r.emptied.join(", ")}));
      if (!parts.length && !(r.unlinked || []).length && !r.error) parts.push(t.fmExportUpToDate);
      res.innerHTML = parts.map(x => `<div><b>${esc(x)}</b></div>`).join("")
        + ((r.unlinked || []).length ? `<div class="muted">${esc(fmt(t.fmExportUnlinked, {c: r.unlinked.join(", ")}))}</div>` : "")
        + (r.error ? `<div class="err">${esc(r.error)}</div>` : "");
    };
  }

  async openFm() {
    const t = this.t;
    const plan = await this.call("filament_manager_preview", {}, true);
    if (!plan || plan === true) {
      // the import needs the Filament inventory sensor of ha-bambulab, the export does not
      this.dialog(`<h3>${t.fm}</h3><p class="err">${esc(this._err)}</p>${this.fmExportHtml()}<div class="dacts"><button class="b s" id="c">${t.close}</button></div>`, dlg => { dlg.querySelector("#c").onclick = () => dlg.close(); this.fmExportBind(dlg); });
      return;
    }
    const row = (r, on, extra = "") => `<label class="ck fmrow"><input type="checkbox" data-fid="${esc(r.fm_id)}" ${on ? "checked" : ""} style="width:auto">
      <span class="dot" style="background:${esc(r.color)}"></span><span>${esc([r.brand, r.name || r.material].filter(Boolean).join(" "))}</span><span class="muted">${g0(r.remaining_g)}</span>${extra}</label>`;
    const same = plan.same.map(r => row(r, false, `<span class="muted">= <b class="mono">${esc(r.code || "")}</b> (${g0(r.ours_g)})</span>`)).join("");
    const diff = plan.diff.map(r => `<div class="muted"><b class="mono">${esc(r.code || "")}</b>: ${g0(r.ours_g)} · Filament Manager ${g0(r.remaining_g)}</div>`).join("");
    const nothing = !plan.add.length && !plan.same.length;
    this.dialog(`<h3>${t.fm}</h3><div class="muted" style="margin-bottom:10px">${esc(t.fmHint)}</div>
      ${plan.add.length ? `<h4>${t.fmNew}</h4>${plan.add.map(r => row(r, !r.similar, r.similar ? `<span class="muted">· ${esc(t.fmSimilar)}</span>` : "")).join("")}` : ""}
      ${plan.same.length ? `<h4>${t.fmSame}</h4><div class="muted">${esc(t.fmSameHint)}</div>${same}` : ""}
      ${plan.linked.length ? `<p class="muted">${esc(fmt(t.fmLinked, {n: plan.linked.length}))}</p>` : ""}
      ${diff ? `<h4>${t.fmDiff}</h4>${diff}` : ""}
      ${nothing ? `<p><b>${esc(t.fmNothing)}</b></p>` : ""}
      <div id="res" style="margin:10px 0"></div>${this.fmExportHtml()}
      <div class="dacts"><span class="left">${plan.can_undo ? `<button class="b s" id="undo">${t.fmUndo}</button>` : ""}</span><button class="b s" id="c">${t.close}</button>${nothing ? "" : `<button class="b" id="go">${t.doImport}</button>`}</div>`, dlg => {
      const res = dlg.querySelector("#res");
      dlg.querySelector("#c").onclick = () => dlg.close();
      this.fmExportBind(dlg);
      const go = dlg.querySelector("#go");
      if (go) go.onclick = async () => {
        go.disabled = true;
        const ticked = new Set([...dlg.querySelectorAll("[data-fid]")].filter(x => x.checked).map(x => x.dataset.fid));
        const add = [...plan.add, ...plan.same].filter(r => ticked.has(r.fm_id)).map(r => r.fm_id);
        const link = Object.fromEntries(plan.same.filter(r => !ticked.has(r.fm_id)).map(r => [r.fm_id, r.spool_id]));
        const r = await this.call("filament_manager_import", {add, link}, true);
        if (!r) { res.innerHTML = `<div class="err">${esc(this._err)}</div>`; go.disabled = false; return; }
        res.innerHTML = `<b>${esc(fmt(t.fmDone, {a: r.added ?? 0, l: r.linked ?? 0}))}</b>`;
      };
      const undo = dlg.querySelector("#undo");
      if (undo) undo.onclick = async () => {
        undo.disabled = true;
        const r = await this.call("filament_manager_undo", {}, true);
        res.innerHTML = r ? `<b>${esc(fmt(t.fmUndone, {r: r.removed ?? 0, k: r.kept ?? 0}))}</b>` : `<div class="err">${esc(this._err)}</div>`;
      };
    });
  }

  openWeigh(id) {
    const t = this.t, s = this.spool(id); if (!s) return;
    this.dialog(`<h3>${t.weigh}: ${esc(s.code)} · ${esc(this.name(s))}</h3>
      <div class="detail">${reel(s, 72, {finish: s.finish})}<div class="muted">${esc(s.brand || "")}<br>${g0(s.remaining_g)}${s.estimate ? ` (${t.estimate})` : ""}</div></div>
      <div class="form">
        <label>${t.gross}<input id="gross" type="number" min="0" step="1" autofocus></label>
        <label>${t.tare}<input id="tare" type="number" min="0" step="1" value="${esc(s.tare_eff)}"></label>
        <div class="muted full">${esc(t.tareSrc[s.tare_src] || "")}</div>
        <label class="ck full"><input type="checkbox" id="rem">${t.remember}${s.brand ? ` (${esc(s.brand)})` : ""}</label>
        <div class="full">${t.result}: <b id="res" class="mono">—</b></div>
      </div>
      <div class="dacts"><button class="b s" id="cancel">${t.cancel}</button><button class="b" id="save">${t.save}</button></div>`, dlg => {
      const gross = dlg.querySelector("#gross"), tare = dlg.querySelector("#tare"), res = dlg.querySelector("#res");
      const upd = () => { res.textContent = gross.value === "" ? "—" : g0(Math.max(0, Number(gross.value) - (Number(tare.value) || 0))); };
      gross.oninput = upd; tare.oninput = upd;
      dlg.querySelector("#cancel").onclick = () => dlg.close();
      dlg.querySelector("#save").onclick = async () => {
        if (gross.value === "") return;
        if (await this.call("weigh_spool", {spool: id, gross_g: Number(gross.value), tare_g: tare.value === "" ? null : Number(tare.value), remember_tare: dlg.querySelector("#rem").checked})) dlg.close();
      };
    });
  }
}

// visual editor of the card: title, colour scheme and sections
class FilamentOrganiserCardEditor extends HTMLElement {
  setConfig(config) { this._config = {...(config || {})}; this.render(); }
  set hass(hass) { this._hass = hass; this.render(); }
  render() {
    if (!this._hass || !this._config) return;
    const t = L[(this._hass.language || "en").split("-")[0]] || L.en;
    if (!this._form) { this._form = document.createElement("ha-form"); this._form.addEventListener("value-changed", e => this._changed(e.detail.value)); this.appendChild(this._form); }
    this._form.hass = this._hass;
    this._form.schema = [
      {name: "title", selector: {text: {}}},
      {name: "scheme", selector: {select: {mode: "dropdown", options: SCHEMES.map(v => ({value: v, label: t.schemes[v]}))}}},
      {name: "sections", selector: {select: {multiple: true, mode: "list", options: ALL_SECTIONS.map(v => ({value: v, label: t[v] || v}))}}},
    ];
    this._form.data = {scheme: "default", sections: [...ALL_SECTIONS], ...this._config};
    this._form.computeLabel = s => ({title: t.cardTitle, scheme: t.scheme, sections: t.sectionsL})[s.name] || s.name;
  }
  _changed(value) {
    const config = {...this._config, ...value};
    if (!config.title) delete config.title;
    if (!config.scheme || config.scheme === "default") delete config.scheme;
    if (Array.isArray(config.sections)) config.sections = ALL_SECTIONS.filter(x => config.sections.includes(x));
    this._config = config;
    this.dispatchEvent(new CustomEvent("config-changed", {detail: {config}, bubbles: true, composed: true}));
  }
}

if (!customElements.get(TAG)) {
  customElements.define(TAG, FilamentOrganiserCard);
  customElements.define(TAG + "-editor", FilamentOrganiserCardEditor);
  window.customCards = window.customCards || [];
  const pickLang = (() => { try { return (document.querySelector("home-assistant")?.hass?.language || JSON.parse(localStorage.getItem("selectedLanguage") || "null") || navigator.language || "en").split("-")[0]; } catch (e) { return "en"; } })();
  window.customCards.push({type: TAG, name: "Gestion bobine Bambu Lab", description: (L[pickLang] || L.en).cardDesc, preview: false, documentationURL: "https://github.com/frederic76430/gestion-bobine-bambulab"});
}
