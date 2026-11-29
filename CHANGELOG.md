# Journal des versions

## 0.11.4

- Le bandeau ne montre plus le badge « couleurs bientôt épuisées » ni le mois en cours : ils sont déjà sur la page. Il garde le stock, la synchronisation avec Bambu Studio et le badge « emplacements à vérifier ».

## 0.11.3

- Le badge « couleurs bientôt épuisées » du bandeau ouvre une fenêtre avec chaque couleur, son poids, son seuil et ses bobines ; un clic sur une bobine ouvre sa fiche (peser, modifier, marquer vide). Le badge « emplacements à vérifier » centre la partie AMS à l'écran.

## 0.11.2

- Bandeau du panneau **Bobines** : badges d'alerte cliquables (« ⚠ 1 emplacement à vérifier », « ⚠ 4 couleurs bientôt épuisées ») qui mènent à la section concernée, rien quand tout va bien ; et le mois en cours (« Ce mois-ci : 1,2 kg · 18,40 € »).

## 0.11.1

- Le bandeau du panneau **Bobines** affiche l'état de la synchronisation avec Bambu Studio (« ✓ Bambu Studio synchronisé il y a 12 minutes », ou un avertissement en cas d'erreur ou de connexion refusée) et un bouton **Synchroniser**.

## 0.11.0

- Nouveau capteur **Synchronisation Bambu Studio** (`sensor.filament_bambu_studio_sync`) : heure et résultat de la dernière synchronisation, avec ce qu'elle a fait.
- **Notification quand le compte Bambu refuse la connexion** (jeton expiré), avec ce qu'il faut faire ; elle disparaît à la synchronisation suivante réussie.
- **Diagnostics téléchargeables** (Appareils et services → ⋮ → Télécharger les diagnostics), sans jeton, numéros de série, notes ni prix.
- Le panneau s'appelle **Bobines** dans la barre latérale (selon la langue de Home Assistant).
- Description de la carte traduite dans le choix des cartes du tableau de bord.

## 0.10.2

- L'intégration s'appelle **Gestion bobine Bambu Lab** partout : Appareils et services, HACS, nom de l'appareil et des entités, choix des cartes. Les identifiants des entités (`sensor.filament_slot_1` …) ne changent pas.
- Le titre d'une entrée créée sous l'ancien nom est renommé au démarrage, avec le nom de l'imprimante au lieu de son numéro de série.

## 0.10.1

- Le panneau latéral s'appelle **Gestion bobine Bambu Lab** et affiche à droite du titre le nombre de bobines en stock et leur poids total (par exemple « 36 bobines · 22,5 kg »).

## 0.10.0

- **Synchronisation dans les deux sens avec Bambu Studio** en un seul bouton : import des bobines créées dans Bambu Studio (les bobines probablement déjà présentes sont seulement liées), envoi des bobines d'ici, archivage des bobines supprimées là-bas, poids de Home Assistant écrits là-bas.
- Les bobines **vidées dans Bambu Studio** sont marquées vides ici (une seule fois).
- Nouvelle option : **synchronisation automatique** toutes les N heures.
- Nouvelle option expérimentale : **afficher les emplacements de l'AMS dans Bambu Studio** quand une bobine est mise dans un emplacement ici.
- Nouvelle action `filament_manager_sync`.
- La carte reçoit l'inventaire au plus une fois par seconde (moins de charge pendant une impression).
- Après un scan NFC, la notification arrive aussi sur un téléphone renommé dans Home Assistant.
- Code réorganisé : `inventory.py` (inventaire partagé), `bambu_sync.py` (échanges avec Bambu Studio).

## 0.9.7

- Case **archivées** sur l'étagère et bouton **Restaurer** dans la fiche d'une bobine archivée.

## 0.9.6

- Une bobine supprimée dans Bambu Studio est archivée ici au lieu d'être recréée.

## 0.9.5

- Le Filament Manager est lu directement dans le cloud Bambu : les bobines créées dans Bambu Studio remontent à l'import.

## 0.9.4

- Synchroniser avec Bambu Studio : bobines supprimées recréées, poids corrigés.
- Auteur et liens vers le dépôt frederic76430/gestion-bobine-bambulab.

## 0.9.3

- Chaque bobine envoyée reçoit un profil de trancheur Bambu Studio, pour pouvoir la choisir dans un emplacement de l'AMS.
- README en français.

## 0.9.2

- Envoi des bobines vers Bambu Studio (Bambu Filament Manager) et option pour y tenir les poids à jour.
- Correctif : une impression dont la fin n'a pas été vue (imprimante éteinte, Home Assistant arrêté) était laissée ouverte, sans décompter les grammes et en comptant de l'énergie indéfiniment.
