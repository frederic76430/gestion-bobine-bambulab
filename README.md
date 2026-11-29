# Gestion bobine Bambu Lab

[![Release](https://img.shields.io/github/v/release/frederic76430/gestion-bobine-bambulab)](https://github.com/frederic76430/gestion-bobine-bambulab/releases/latest)

Un inventaire de filament pour Home Assistant qui **décompte les grammes après chaque impression** sur une imprimante Bambu Lab avec AMS, vous prévient quand une couleur va manquer et remarque quand quelqu'un met une bobine dans l'AMS sans l'ajouter à l'inventaire.

Pas d'entrées auxiliaires, pas d'automatisations, pas de YAML : installez-le depuis HACS, choisissez votre imprimante, ajoutez vos bobines.

**Langues :** English · Deutsch · Français · Español · Slovenčina · Čeština · Polski · Русский · 简体中文 · 日本語. L'intégration, la carte du tableau de bord, le panneau latéral et les notifications suivent la langue de votre profil Home Assistant.

![Carte du tableau de bord sur un grand écran : impression en cours avec coût et grammes par emplacement, emplacements de l'AMS, code de bobine, couleurs bientôt épuisées, impressions du mois et étagère de bobines](https://raw.githubusercontent.com/frederic76430/gestion-bobine-bambulab/main/docs/images/card-wide.png)

## Installation

### Par HACS, depuis ce dépôt GitHub

1. Dans **HACS**, ouvrez le menu **⋮ → Dépôts personnalisés**.
2. Collez l'adresse `https://github.com/frederic76430/gestion-bobine-bambulab`, choisissez le type **Intégration** et cliquez sur **Ajouter**.
3. Cherchez **Gestion bobine Bambu Lab** dans HACS (celui de ce dépôt), cliquez sur **Télécharger** et choisissez la dernière version.
4. Redémarrez Home Assistant.
5. **Paramètres → Appareils et services → Ajouter une intégration → Gestion bobine Bambu Lab.**

Les mises à jour apparaissent dans HACS comme pour toute autre intégration, à chaque nouvelle release de ce dépôt. Vos bobines et vos réglages sont conservés.

> **N'installez qu'une seule version.** Cette version et celle du dépôt d'origine ([spikerHC](https://github.com/spikerHC/bambu-auto-filament-organiser)) portent le même nom interne (`bambu_filament_organiser`) : la dernière installée remplace l'autre.

<details>
<summary>Installation manuelle sans HACS</summary>

Copiez `custom_components/bambu_filament_organiser` de la dernière release dans `config/custom_components/` et redémarrez Home Assistant.
</details>

### Prérequis

- Home Assistant 2025.1 ou plus récent.
- Une imprimante Bambu Lab ajoutée avec l'[intégration Bambu Lab (ha-bambulab)](https://github.com/greghesp/ha-bambulab), elle aussi depuis HACS, en mode cloud ou LAN. Un accès en lecture suffit : rien n'est jamais envoyé à l'imprimante.
- Pour l'import depuis Bambu et l'envoi vers Bambu Studio : l'imprimante connectée **via le cloud Bambu** dans ha-bambulab.

## Mise en route

1. Ajoutez l'intégration. Elle trouve seule l'imprimante et les emplacements de l'AMS et vous montre ce qu'elle a trouvé ; confirmez.
2. Ouvrez **Bobines** dans la barre latérale et ajoutez vos bobines, ou cliquez sur *Nouvelle bobine selon l'AMS* sur un emplacement que l'AMS signale.
3. Choisissez quelle bobine est dans quel emplacement (sur la carte, dans le panneau ou avec les entités `select.filament_slot_N_spool`). Quand l'AMS signale un filament qui correspond clairement à une seule bobine en stock, elle est associée toute seule.
4. Une autre imprimante ? Ajoutez l'intégration une deuxième fois et choisissez-la. Elle a ses propres emplacements et entités (`sensor.filament_p1s_slot_1` …) et utilise les mêmes bobines.
5. **Configurez** l'intégration pour régler le seuil d'alerte, choisir votre téléphone (`mobile_app_…`) pour les notifications, et indiquer le prix de l'électricité par kWh (ou une entité avec le prix du moment), la puissance moyenne de l'imprimante (environ 100 W pour une A1 ou une P1 avec du PLA) et, si l'imprimante est sur une prise connectée, son compteur d'énergie.

## Ce qu'elle fait

- **Trouve votre imprimante toute seule.** Elle lit les entités de ha-bambulab : état de l'impression, poids de l'impression et chaque emplacement de l'AMS. Les noms d'entités dans n'importe quelle langue fonctionnent, car elle les reconnaît par leurs identifiants internes. Si elle ne les trouve pas, vous pouvez choisir les entités à la main.
- **Compte les grammes par emplacement.** À la fin d'une impression, le poids calculé par le trancheur est réparti par emplacement de l'AMS et retiré de la bobine qui s'y trouve. Une impression multicolore décompte chaque bobine utilisée. Les impressions échouées, annulées ou arrêtées ne décomptent que la partie imprimée, selon la progression (40 % d'une impression de 50 g décomptent environ 20 g) ; vous pouvez le désactiver dans les options. Les redémarrages de Home Assistant pendant une impression sont gérés, de même qu'une imprimante éteinte avant la fin de l'impression.
- **Bobine changée pendant une impression ?** Changez la bobine de l'emplacement en cours d'impression et les grammes sont partagés entre l'ancienne et la nouvelle selon la progression.
- **L'inventaire dans Home Assistant.** Un panneau *Bobines* dans la barre latérale liste vos bobines (marque, matériau, couleur, finition, poids net, reste, poids de la bobine vide, prix, emplacement de rangement, note) avec des codes courts comme `A-BLA-BL` (PLA noir Bambu Lab) ou `G-RED-SUN-2` (deuxième bobine pleine de PETG rouge Sunlu). Une cinquantaine de marques connues sont intégrées, et vous pouvez ajouter les vôtres.
- **Tous les matériaux courants.** Matériaux du quotidien, matériaux techniques pour imprimante fermée, haute température et supports, plus vos propres matériaux. L'éditeur de bobine indique quand un matériau demande une imprimante fermée, une buse durcie ou un séchage.
- **Peser une bobine.** Posez-la sur une balance de cuisine et tapez le poids ; le poids de la bobine vide est soustrait (valeurs connues : Bambu Lab 250 g, Sunlu 200 g, Prusament 193 g, eSun 220 g, sinon 200 g ; vous pouvez enregistrer les vôtres par marque).
- **Bobine mise dans l'AMS sans passer par l'inventaire ?** Si l'AMS signale un filament qui ne correspond pas à la bobine de l'inventaire, vous recevez une notification et un capteur de problème s'allume. La carte propose les bobines qui correspondent (« Est-ce … ? »), et quand une seule bobine en stock correspond exactement, elle est associée automatiquement.
- **Elle se souvient de vos bobines.** Quand vous choisissez une bobine à la main pour un emplacement, la couleur signalée par l'AMS (et la puce RFID d'une bobine Bambu Lab) est mémorisée : la prochaine fois, la même bobine est reconnue exactement, même si vous en avez plusieurs de la même couleur. Une bobine ajoutée depuis l'AMS reçoit le nom de couleur Bambu et la marque quand l'AMS les signale.
- **Étiquettes QR et NFC.** Chaque bobine a une étiquette avec un code QR. Imprimez-la, ou écrivez le tag sur un autocollant NFC. Scannez-la avec l'app Home Assistant et votre téléphone vous demande dans quel emplacement vous avez mis la bobine ; un appui et l'inventaire est à jour. Scanner une bobine déjà dans un emplacement propose aussi *Retirée*.
- **Import depuis le Bambu Filament Manager.** Si vous gérez vos bobines dans le Filament Manager de Bambu Handy ou de Bambu Studio, importez-les d'un coup. Un aperçu s'affiche d'abord : nouvelles bobines, bobines que vous avez probablement déjà, et différences de poids. Rien n'est jamais écrasé dans votre inventaire, et le dernier import peut être annulé.
- **Synchronisation avec Bambu Studio.** Un bouton, dans les deux sens : bobines créées, supprimées ou vidées dans Bambu Studio, bobines d'ici envoyées là-bas avec un profil de trancheur, poids tenus à jour, et en option les emplacements de l'AMS (voir [Synchroniser avec Bambu Studio](#synchroniser-avec-bambu-studio)).
- **Vérification avant l'impression.** Quand une impression démarre et qu'une bobine a moins de filament que nécessaire, vous êtes prévenu tout de suite, pas au moment où elle se vide.
- **Coût des impressions.** Chaque impression a son coût : le filament utilisé (prix de la bobine divisé par son poids net) plus l'énergie (puissance de l'imprimante × durée, ou la consommation réelle mesurée par le compteur d'une prise connectée).
- **Tarifs heures creuses et dynamiques.** Au lieu d'un prix fixe, choisissez une entité avec le prix actuel de l'électricité (Tempo, heures pleines/creuses, Tibber, Octopus Agile, Nord Pool, ENTSO-E, un capteur template ou un `input_number`). L'énergie d'une impression est additionnée minute par minute au prix de cette minute : une impression qui traverse un changement de tarif est comptée correctement. Les prix par kWh, MWh, Wh et en centimes fonctionnent. Quand l'entité n'a pas de valeur, le prix fixe est utilisé. L'impression enregistrée indique le prix moyen (`energy_price_avg`) et sa provenance (`energy_price_source` : `entity` ou `fixed`).
- **Rappel de séchage et humidité.** Indiquez la date de séchage d'une bobine dans l'éditeur (bouton *Aujourd'hui*). Avec *Rappel de séchage après (jours)* dans les options, une bobine dans l'AMS séchée depuis plus longtemps reçoit la mention *À sécher* sur la carte et une notification. Choisissez un capteur d'humidité (celui de l'AMS ou d'une boîte de séchage) pour l'afficher sur la carte et être prévenu au-dessus de votre limite.
- **Statistiques.** Filament utilisé et coût des impressions du mois en cours sous forme de capteurs, prêts pour les graphiques de statistiques ; les 12 derniers mois sont dans les attributs. Sur la carte, **Statistiques** répartit les grammes et le coût par matériau, marque ou imprimante, pour un mois, une année ou toute la période.
- **Alertes de filament bas** quand le total d'une couleur (toutes les bobines de même matériau, couleur et finition) descend à 200 g (réglable), par une notification Home Assistant et sur votre téléphone via l'app Home Assistant.
- **Export et import CSV.** Enregistrez tout l'inventaire dans un fichier CSV, ou remplissez-le depuis un fichier CSV (Excel, LibreOffice, Google Sheets). Les bobines dont le code est déjà en stock sont mises à jour.

### Imprimantes prises en charge

Toutes les imprimantes Bambu Lab prises en charge par ha-bambulab, ouvertes ou fermées, avec ou sans AMS :

| Série | Imprimantes |
|---|---|
| A | A1, A1 mini, A2L |
| P | P1P, P1S, P2S, P3C |
| X | X1, X1 Carbon, X1E, X2D |
| H | H2C, H2D, H2D Pro, H2S, H3C |

- **AMS, AMS 2 Pro et AMS Lite** : jusqu'à quatre unités de 4 emplacements (emplacements `1`–`4`, `2-1`–`2-4`, `3-1` …). Chaque unité a son propre cadre sur la carte.
- **AMS HT** : chaque unité est un emplacement à part (`ht1`, `ht2` …).
- **Bobines externes** : le support de bobine externe, et sur les imprimantes à deux buses (H2D, H2C, X2D …) la deuxième bobine externe aussi.
- **AMS 3H (H3C, 9 emplacements) et AMS 3P (P3C, 7 emplacements)** : affichés avec tous leurs emplacements. Le décompte des grammes par emplacement sur ces unités n'est pas encore vérifié sur une vraie imprimante ; si vous en avez une, une capture des attributs du capteur *poids de l'impression* après une impression multicolore aide beaucoup.
- **Plusieurs imprimantes** dans un même Home Assistant : ajoutez l'intégration une fois par imprimante. Toutes partagent le même inventaire de bobines ; emplacements, impressions, coûts et statistiques mensuelles sont tenus par imprimante. Des impressions simultanées sur plusieurs imprimantes sont comptées séparément.

Testée sur une A1 avec AMS Lite ; les retours sur d'autres imprimantes sont bienvenus.

> **Poids de l'impression sur les firmwares récents.** Les grammes viennent du capteur *poids de l'impression* de ha-bambulab. Sur les firmwares récents (H2D, H2S, P2S et modèles suivants), l'imprimante ne le transmet que si une clé USB ou une carte SD est insérée et que *Stocker les fichiers envoyés sur le stockage externe* est activé dans ses réglages. Sans cela, il n'y a rien à compter. Connecter ha-bambulab avec votre compte Bambu (mode cloud) fournit aussi le poids depuis l'historique des impressions.

## Carte du tableau de bord

L'intégration apporte sa propre carte, rien d'autre à installer. **Modifier le tableau de bord → Ajouter une carte → Gestion bobine Bambu Lab**. La carte a un éditeur visuel pour le titre, le thème de couleurs et les sections. En YAML :

```yaml
type: custom:bambu-filament-organiser-card
sections: [printer, ams, code, low, shelf, history]   # choisissez et ordonnez ce que vous voulez
# title: Filament
# history_rows: 10
# scheme: bambu          # default (Home Assistant), bambu (sombre, accent vert) ou bambu_light
# printer: P1S           # avec plusieurs imprimantes : toujours afficher celle-ci (sinon la carte a un sélecteur)
```

- **printer** (Imprimante) : progression en direct, couche, temps restant et heure de fin, coût prévu, grammes de la tâche par emplacement (sur la bobine / encore nécessaires), température de la buse et du plateau, et un avertissement quand une bobine n'aura pas assez de filament.
- **ams** (AMS et bobine externe) : chaque emplacement de l'AMS et la bobine externe, dessinés comme de vraies bobines dont le filament diminue, avec leur finition (voir [Des bobines qui ressemblent aux vôtres](#des-bobines-qui-ressemblent-aux-vôtres)). L'emplacement en cours d'impression est mis en évidence. Avertissements avec suggestions « Est-ce … ? » et *Nouvelle bobine selon l'AMS*.
- **code** (Code de bobine) : tapez le code de l'étiquette (par exemple `A-BLA-BL-2`) pour trouver la bobine et la mettre dans un emplacement d'un appui. Un code inconnu ouvre *Ajouter une bobine* avec le matériau et la finition déduits du code.
- **low** (Bientôt épuisé) : les couleurs au seuil d'alerte ou en dessous.
- **shelf** (Étagère de bobines) : toutes les bobines groupées par matériau ou par marque, les bobines identiques empilées, avec recherche et filtres par matériau et marque ; touchez une bobine pour ses détails, la peser, la modifier ou la mettre dans un emplacement. *Marques* et *Matériaux* modifient les abréviations des codes et les poids de bobine vide, *Exporter en CSV* et *Importer un CSV* sauvegardent et chargent l'inventaire, *Bambu Filament Manager* importe depuis le cloud Bambu et envoie vers Bambu Studio, *Étiquettes* imprime les étiquettes QR de plusieurs bobines à la fois. Dans les détails d'une bobine, *QR / NFC* affiche et imprime son étiquette.
- **history** (Impressions) : grammes et coût du mois, impressions récentes avec les grammes par bobine, le coût et un bouton d'annulation, et le bouton **Statistiques**.

| Statistiques | Rappel de séchage et humidité |
|---|---|
| <img src="https://raw.githubusercontent.com/frederic76430/gestion-bobine-bambulab/main/docs/images/stats.png" alt="Statistiques : grammes et coût par matériau sur un mois" width="380"> | <img src="https://raw.githubusercontent.com/frederic76430/gestion-bobine-bambulab/main/docs/images/ams-dry.png" alt="Emplacements de l'AMS avec la mention À sécher sur une bobine séchée il y a longtemps et l'humidité en rouge" width="420"> |

Le panneau latéral *Bobines* affiche dans son bandeau le stock (« 36 bobines · 22,5 kg »), l'état de la synchronisation avec Bambu Studio et un bouton **Synchroniser**, et, quand l'AMS signale une bobine inconnue, un badge « emplacement à vérifier » qui mène à la partie AMS. Il affiche la même carte avec toutes les sections et propose un choix de thème de couleurs dans son en-tête.

| Téléphone | Code de bobine | Éditeur de bobine avec la balance |
|---|---|---|
| <img src="https://raw.githubusercontent.com/frederic76430/gestion-bobine-bambulab/main/docs/images/card-phone.png" alt="La carte sur un téléphone" width="260"> | <img src="https://raw.githubusercontent.com/frederic76430/gestion-bobine-bambulab/main/docs/images/code.png" alt="Une bobine trouvée par son code, avec des boutons pour la mettre dans un emplacement" width="300"> | <img src="https://raw.githubusercontent.com/frederic76430/gestion-bobine-bambulab/main/docs/images/spool-editor.png" alt="Éditeur de bobine : le poids sur la balance moins la bobine vide donne le filament restant" width="300"> |

Le thème *Bambu sombre* :

![La carte avec le thème Bambu sombre](https://raw.githubusercontent.com/frederic76430/gestion-bobine-bambulab/main/docs/images/card-bambu.png)

### Des bobines qui ressemblent aux vôtres

Chaque bobine est dessinée comme une bobine réutilisable à quatre fenêtres. Le filament enroulé diminue avec les grammes restants, et sa surface montre la finition choisie dans l'éditeur :

- **Mat, soie, bois, marbre, pierre, galaxie, arc-en-ciel, néon, transparent** : chacune avec sa propre texture (mouchetures, brillance, veinage du bois, veines, paillettes …).
- **Bicolore** et **tricolore** : filament soie coextrudé avec deux ou trois couleurs côte à côte le long du fil.
- **Dégradé** : la couleur change sur la longueur, les couches intérieures ont une couleur et les couches extérieures la suivante (deux ou trois couleurs).

Pour les filaments bicolores, tricolores et en dégradé, choisissez la finition et l'éditeur affiche les sélecteurs de deuxième et troisième couleur, avec un petit aperçu. Dans les actions, les couleurs supplémentaires vont dans `colors`, par exemple `colors: "#C8CCD2"` ou `colors: "#FF6A2B,#B0207A"`.

**Piles.** Les bobines non vides de même marque, matériau, finition et couleur forment une pile avec leur nombre (×3), le total de leurs grammes et une barre pour la bobine de devant (celle dans un emplacement, sinon celle qui a le moins de filament ; en rouge sous le seuil d'alerte). Touchez la pile pour l'ouvrir et voir chaque bobine, touchez-la à nouveau pour la refermer.

![L'étagère : piles de bobines identiques, finitions de mat à pierre, filaments bicolores, tricolores et en dégradé](https://raw.githubusercontent.com/frederic76430/gestion-bobine-bambulab/main/docs/images/shelf.png)

| Une pile ouverte | Deuxième et troisième couleur dans l'éditeur |
|---|---|
| <img src="https://raw.githubusercontent.com/frederic76430/gestion-bobine-bambulab/main/docs/images/pile-open.png" alt="Une pile de trois bobines noires ouverte pour montrer chaque bobine" width="520"> | <img src="https://raw.githubusercontent.com/frederic76430/gestion-bobine-bambulab/main/docs/images/multicolour-editor.png" alt="Éditeur d'un filament tricolore avec les couleurs supplémentaires et un aperçu" width="300"> |

Sur un grand écran (carte de plus de 1200 px environ), la carte se divise en deux colonnes, avec l'étagère sur toute la largeur en dessous. Pour donner toute la page à la carte, mettez-la dans sa propre vue de type **Panneau (une seule carte)**. Dans une vue Sections, elle prend toute la largeur de sa section. D'autres exemples sont dans [`examples/dashboard-card.yaml`](examples/dashboard-card.yaml).

## Étiquettes QR et NFC

1. Ouvrez une bobine sur l'étagère et touchez **QR / NFC**. Imprimez l'étiquette (une petite imprimante d'étiquettes ou du papier ordinaire et du scotch conviennent) et collez-la sur la bobine.
2. Ou écrivez le tag affiché sous le code (par exemple `bfo-a1b2c3d4e5f6`) sur un autocollant NFC dans Home Assistant : **Paramètres → Tags → Ajouter un tag**, saisissez le tag comme identifiant, ouvrez-le dans l'app Home Assistant sur votre téléphone et choisissez **Écrire le tag**.
3. Quand vous mettez la bobine dans l'AMS, scannez l'étiquette avec l'app Home Assistant. Une notification sur le téléphone qui a scanné liste les emplacements (d'abord l'emplacement libre qui signale le même matériau). Touchez l'emplacement et la bobine est associée.

**Toutes les étiquettes d'un coup.** Quand vous montez votre stock, touchez **Étiquettes** sur l'étagère. Toutes les bobines en stock sont cochées (décochez celles dont vous n'avez pas besoin) et vous choisissez la mise en page : une **feuille A4** de 3 × 8 étiquettes à découper (ou à imprimer sur du papier autocollant A4), ou une **imprimante d'étiquettes** avec une étiquette de 62 × 29 mm par bobine. Chaque étiquette porte le code QR, le code de la bobine, les couleurs, le nom, la marque et le poids.

![Une feuille A4 d'étiquettes de bobines avec codes QR](https://raw.githubusercontent.com/frederic76430/gestion-bobine-bambulab/main/docs/images/labels-sheet.png)

La notification va au téléphone qui a scanné le tag. Si Home Assistant ne sait pas lequel c'était, elle va aux téléphones choisis dans *Notifications sur le téléphone* dans les options de l'intégration. Le code imprimé sur une ancienne étiquette (par exemple `A-BLA-BL`) fonctionne aussi comme tag.

## Import depuis le Bambu Filament Manager

1. L'imprimante doit être connectée **via le cloud Bambu** dans ha-bambulab (pas en LAN seul). Le Filament Manager est lu directement dans le cloud Bambu, avec le compte de l'imprimante : pas de nouvelle connexion. Sans compte cloud, le capteur *Filament inventory* de ha-bambulab 3.0 ou plus récent est utilisé à la place.
2. Sur l'étagère, touchez **Bambu Filament Manager**. Les bobines créées dans Bambu Studio ou Bambu Handy apparaissent sous *Nouvelles bobines*. Cochez celles à ajouter et cliquez sur **Importer**.

Les bobines vidées ou archivées dans Bambu Studio ne sont pas proposées.

Les bobines qui ressemblent à celles que vous avez déjà (même matériau, couleur et marque) ne sont pas ajoutées, sauf si vous les cochez ; elles sont seulement liées, et le prochain import les ignore. Vos poids ont toujours le dernier mot : quand le Filament Manager a un poids différent, l'aperçu le montre et votre valeur est conservée. **Annuler le dernier import** retire les bobines ajoutées par le dernier import, sauf celles déjà utilisées dans une impression ou mises dans un emplacement. Les actions `filament_manager_preview`, `filament_manager_import` et `filament_manager_undo` font la même chose.

**Vérification quotidienne.** Activez *Vérifier le Bambu Filament Manager chaque jour* dans les options. Une fois par jour (10:00), les nouvelles bobines y sont recherchées. Rien n'est ajouté tout seul : vous recevez une notification avec un bouton **Les ajouter** sur votre téléphone, ou vous les ajoutez sur l'étagère comme ci-dessus. Chaque bobine n'est proposée qu'une fois.

## Synchroniser avec Bambu Studio

Un seul bouton tient l'inventaire et le Bambu Filament Manager (Bambu Studio, Bambu Handy) en accord, **dans les deux sens**.

1. L'imprimante doit être connectée **via le cloud Bambu** dans ha-bambulab (pas en LAN seul). Pas de nouvelle connexion : le compte Bambu de l'imprimante est utilisé.
2. Sur l'étagère, ouvrez **Bambu Filament Manager** et cliquez sur **Synchroniser avec Bambu Studio** (ou **Envoyer N bobines** quand des bobines ne sont pas encore là-bas).

Ce que fait la synchronisation :

- **Bobines créées dans Bambu Studio** : importées ici. Celles qui ressemblent à une bobine que vous avez déjà (même matériau, couleur et marque) sont seulement liées, pas ajoutées une deuxième fois.
- **Bobines de cet inventaire** : créées dans Bambu Studio, chacune avec un profil de trancheur (le profil Bambu Lab de la même gamme, sinon le profil Generic du matériau, par exemple Generic PETG pour un PETG Sunlu). Bambu Studio ne propose que les bobines qui ont un profil quand vous configurez un emplacement de l'AMS.
- **Bobines supprimées dans Bambu Studio** : **archivées** ici (retirées de l'étagère et de leur emplacement, historique conservé). Pour en récupérer une, cochez **archivées** sur l'étagère, ouvrez la bobine et cliquez sur **Restaurer**.
- **Bobines vidées dans Bambu Studio** : marquées **vides** ici, une seule fois (si vous la remettez en service ici, la synchronisation suivante ne la revide pas).
- **Poids** : ceux de Home Assistant sont écrits dans Bambu Studio. Les grammes se gèrent ici ; une modification de poids faite dans Bambu Studio est remplacée.

Chaque bobine est liée à sa copie dans Bambu Studio : elle n'est jamais créée deux fois.

**Options** (dans *Configurer*) :

- **Tenir les poids à jour dans Bambu Studio** : après chaque impression, pesée ou annulation, les grammes restants partent tout de suite dans le Filament Manager. Bambu ne décompte pas lui-même le filament des bobines d'autres marques.
- **Synchroniser avec Bambu Studio toutes les (heures)** : lance la synchronisation automatiquement (0 : seulement avec le bouton). Les problèmes éventuels vont dans le journal de Home Assistant.
- **Afficher les emplacements de l'AMS dans Bambu Studio (expérimental)** : quand vous mettez une bobine dans un emplacement ici, Bambu Studio affiche la même bobine dans cet emplacement de l'AMS. Ça ne touche pas l'imprimante. Cette fonction utilise un appel du cloud Bambu qui n'a pas encore été vérifié sur une vraie imprimante : si Bambu Studio n'affiche rien, désactivez-la.

**Utiliser une bobine dans Bambu Studio.** Dans l'onglet **Appareil**, cliquez sur un emplacement de l'AMS et choisissez la bobine dans la liste. L'association faite là-bas ne remonte pas ici : associez aussi la bobine à l'emplacement dans Home Assistant pour que ses grammes soient décomptés.

Les actions `filament_manager_sync` (tout) et `filament_manager_export` (seulement l'envoi) font la même chose que le bouton.

**Dans le panneau Bobines**, le bandeau affiche l'heure de la dernière synchronisation (ou un avertissement si elle a échoué ; le détail s'affiche en survolant le texte) et un bouton **Synchroniser**.

**Si la synchronisation ne marche plus.** Le capteur `sensor.filament_bambu_studio_sync` montre l'heure et le résultat de la dernière synchronisation. Quand le compte Bambu refuse la connexion (le jeton de l'intégration Bambu Lab a expiré, environ tous les 90 jours), vous recevez une notification : reconfigurez l'imprimante dans l'intégration Bambu Lab (**Paramètres → Appareils et services → Bambu Lab → Reconfigurer**), et la synchronisation reprend.

Ces fonctions utilisent l'API cloud **non officielle** de Bambu et peuvent cesser de fonctionner si Bambu la modifie. Les requêtes reprennent celles de [ha-bambu-filaments](https://github.com/Timmes123/ha-bambu-filaments) de Timmes123 (licence MIT).

## Codes de bobine

`<matériau><variante>-<couleur>-<marque>[-n]`

- **Matériau :** A = PLA, G = PETG, L = PCTG, T = TPU, B = ABS, S = ASA, C = PC, N = PA (N6 = PA6, N12 = PA12, NH = PAHT), Q = PPA, E = PET, F = PPS, Y = PP, M = POM, K = PEEK, J = PEKK, I = PEI, V = PVA, O = BVOH, H = HIPS. Vos propres matériaux utilisent le début de code que vous leur donnez.
- **Variante :** P = PLA+, K = fibre de carbone, F = fibre de verre, B = PC-ABS, H = HF, M = mat, S = soie, W = bois, R = marbre, G = galaxie, D = arc-en-ciel, N = néon, C = transparent. Pierre, bicolore, tricolore et dégradé n'ont pas de lettre.
- **Couleur :** les trois premières lettres du nom de la couleur. Les noms de couleur en chinois, japonais ou russe donnent des lettres anglaises (黑色 → `BLA`, 赤 → `RED`).
- **Marque :** l'abréviation de la marque (BL = Bambu Lab, PRU = Prusament, POL = Polymaker, SUN = Sunlu …), absente pour les bobines sans marque.
- Une deuxième bobine pleine de même couleur et marque reçoit `-2`.

Le code est créé quand vous laissez le champ code vide. Vos propres marques reçoivent une abréviation tirée du nom, que vous pouvez changer dans **Marques** sur l'étagère ou avec l'action `set_brand`. Quand vous choisissez une autre marque pour une bobine à code automatique, le code suit (`A-ORA` devient `A-ORA-ALZ`) ; l'ancien code imprimé sur une étiquette retrouve toujours la bobine.

## Entités

| Entité | Signification |
|---|---|
| `sensor.filament_slot_1` …, `sensor.filament_slot_2_1` …, `sensor.filament_slot_ht1` …, `sensor.filament_slot_ext`, `sensor.filament_slot_ext2` | grammes restants sur la bobine de l'emplacement ; attributs : code, matériau, couleur, marque, signalement de l'AMS |
| `select.filament_slot_N_spool` | quelle bobine de l'inventaire est dans l'emplacement |
| `binary_sensor.filament_slot_N_check` | allumé quand l'AMS signale un autre filament que l'inventaire |
| `sensor.filament_stock` | grammes en stock, toutes les bobines dans les attributs |
| `sensor.filament_low` | nombre de couleurs au seuil ou en dessous, liste dans les attributs |
| `sensor.filament_last_print` | grammes de la dernière impression, répartis par bobine |
| `sensor.filament_print_count`, `sensor.filament_unassigned` | impressions enregistrées, grammes qui n'ont pu être rattachés à aucun emplacement |
| `sensor.filament_print_cost` | coût prévu de l'impression en cours, sinon celui de la dernière (filament, énergie, prix moyen de l'électricité et sa provenance dans les attributs) |
| `sensor.filament_month_usage`, `sensor.filament_month_cost` | grammes et coût des impressions du mois (remis à zéro le 1er, 12 derniers mois dans les attributs) |
| `sensor.filament_bambu_studio_sync` | heure de la dernière synchronisation avec Bambu Studio ; dans les attributs : résultat (`ok` ou `error`), erreur, bobines importées, envoyées, archivées, vidées, poids corrigés, et `login_refused` quand le compte Bambu refuse la connexion |

## Actions

`add_spool`, `update_spool`, `remove_spool`, `assign_slot`, `weigh_spool`, `set_empty_spool_weight`, `set_brand`, `set_material`, `import_spools`, `add_spool_from_slot`, `filament_manager_preview`, `filament_manager_import`, `filament_manager_undo`, `filament_manager_sync`, `filament_manager_export`, `revert_print`, `get_inventory` (toutes sous `bambu_filament_organiser.`). Avec plusieurs imprimantes, les actions sur les emplacements acceptent un `printer` facultatif (son nom ou son numéro de série) ; sans lui, la première imprimante est utilisée. Elles sont décrites dans **Outils de développement → Actions**.

## Événements

- `bambu_filament_organiser_print_recorded` après chaque impression comptée
- `bambu_filament_organiser_low_filament` quand une couleur passe sous le seuil
- `bambu_filament_organiser_not_enough_filament` quand une impression démarre et qu'une bobine a moins de filament que nécessaire (`job`, `slots` avec `slot`, `needed_g`, `left_g`)

## Comment les grammes sont trouvés

1. les poids par emplacement que ha-bambulab publie sur le capteur *poids de l'impression* (calculés par le trancheur),
2. sinon le seul emplacement indiqué dans le mappage AMS de la tâche,
3. sinon le seul emplacement actif pendant l'impression,
4. sinon les grammes sont enregistrés *sans emplacement* et vous recevez une notification.

Les grammes sont une estimation : le poids du trancheur est calculé, pas mesuré, et une impression arrêtée est comptée selon sa progression (le temps, pas le filament). Pour une valeur exacte, posez la bobine sur une balance de cuisine et utilisez **Peser** dans ses détails ; le poids de la bobine vide est soustrait et les grammes restants prennent la valeur réelle. Une impression comptée à tort peut être annulée avec le bouton d'annulation de l'historique des impressions.

## Limites

- Imprimantes Bambu Lab uniquement.
- L'imprimante n'est jamais pilotée. Les réglages des emplacements de l'AMS (type, couleur) se font toujours dans Bambu Studio ou Bambu Handy.

## Aide et retours

Un bug, une fonction qui manque ? Ouvrez une issue sur ce dépôt GitHub. Joignez-y les **diagnostics** : **Paramètres → Appareils et services → Gestion bobine Bambu Lab → ⋮ → Télécharger les diagnostics**. Le fichier ne contient ni votre jeton Bambu, ni les numéros de série, ni vos notes et prix. Les corrections de traduction sont les bienvenues aussi.

## Licence

MIT. Basé sur [Bambu Auto Filament Organiser](https://github.com/spikerHC/bambu-auto-filament-organiser) de spikerHC.

Les codes QR des étiquettes sont générés avec [qrcode-generator](https://github.com/kazuhikoarase/qrcode-generator) de Kazuhiko Arase (MIT). L'envoi vers Bambu Studio reprend les requêtes de [ha-bambu-filaments](https://github.com/Timmes123/ha-bambu-filaments) de Timmes123 (MIT).
