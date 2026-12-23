# Hormuz Radar Count : plan initial

Écrit le 23/12/2026 vers 11 h 10, avant tout téléchargement d'image et avant tout calcul sur les séries. Déjà connu à cette heure :
les moyennes mensuelles PortWatch données dans la commande (67 à 78 passages par jour avant mars 2026, 3 à 13 ensuite), le catalogue
des images (dates, orbites, emprises) et des articles de presse sur la guerre commencée le 28/02/2026, dont certains annoncent une
part importante de passages sans signal. L'hypothèse a donc un a priori favorable ; les seuils ci-dessous sont fixés en conséquence.

## Question
Combien de grands navires passent à Ormuz quand le comptage public (PortWatch, FMI) repose sur l'AIS, signal émis par les navires ?

## Hypothèse et mécanisme
Depuis le 28/02/2026, un navire qui passe a intérêt à couper son AIS (risque d'attaque, sanctions, blocus), et le brouillage GPS
déplace les positions de ceux qui le gardent. PortWatch sous-estime donc le trafic. Le radar Sentinel-1 voit la coque elle-même.
Hypothèse nulle : le rapport radar sur AIS, étalonné avant guerre, reste égal à 1 après le 01/03/2026 ; la chute publique est réelle
et complète.

## Univers et données
- PortWatch, passages quotidiens du détroit d'Ormuz, 2024-01-01 à 2026-12-20 (n_total, n_tanker, n_cargo).
- Sentinel-1 IW, produit RTC (corrigé du relief, projeté), Planetary Computer, accès anonyme, VV et VH, lecture à 20 m.
- Orbites 57 (montante, 14:17 UTC) et 93 (descendante, 02:07 UTC) : couvrent en entier l'est du détroit. Orbites 130 (montante,
  14:25 UTC) et 166 (descendante, 02:15 UTC) : couvrent en entier l'ouest. Environ 530 passages au total.
- Sentinel-2 L2A pour le contrôle visuel. OpenStreetMap ou masque dérivé des images pour la terre.

## Zones (fixées maintenant)
- Bande EST : de la côte de Musandam et des Émirats à la côte iranienne, latitude 25,75 à 26,35 N.
- Bande OUEST : de la côte des Émirats à l'île de Qeshm, longitude 55,55 à 56,05 E.
Tout navire qui entre dans le Golfe ou en sort traverse les deux. Les deux bandes sont vues par des orbites différentes, donc par des
images différentes : ce sont deux mesures indépendantes du même débit.
- Mouillages de Fujairah et Khor Fakkan (25,05 à 25,50 N ; 56,35 à 56,75 E) : stock de navires en comparaison, sans loi de Little.

## Méthode
1. Terre masquée avec une marge ; objets fixes (plateformes, bouées, îlots) : présence dans plus de 15 % des passages au même endroit.
2. Détection CFAR : statistique locale de la mer sur un anneau, seuil commun VV et VH, réglé seulement sur 2024-01 à 2025-05.
3. Taille : longueur radar d'au moins 100 m (seuil principal). Variantes déclarées : 70 m et 150 m.
4. Navire à l'arrêt : détection à moins de 300 m au même endroit dans un autre passage à 8 jours ou moins. Retiré du stock en transit.
5. Loi de Little : N = débit x temps de traversée. Pour chaque bande, temps effectif T = (N moyen - fond) / débit PortWatch moyen,
   étalonné sur 2024-01-01 à 2025-05-31.
6. Fond b (navires absents de PortWatch : pêche, marine, cabotage, fausses alarmes) : densité hors couloirs avant guerre x surface.
7. Validation hors échantillon avant guerre : 2025-07-01 à 2026-02-27. Juin 2025 (guerre de douze jours, brouillage) est mis à part.
8. Lecture : 2026-03-01 à la dernière image. Débit radar = (N - b) / T. Rapport U = débit radar / débit PortWatch des mêmes jours.
9. Incertitude : bootstrap par blocs de 12 jours (cycle orbital), tirant ensemble étalonnage et lecture.

## Critères, fixés avant les données
| | Critère | Seuil |
|---|---|---|
| K1 | Détecteur, contrôle à la main d'un tirage au hasard, navires de 100 m et plus | précision d'au moins 0,85 et rappel d'au moins 0,80 |
| K2 | Physique : vitesse impliquée par T dans chaque bande | entre 9 et 16 noeuds |
| K3 | Hors échantillon avant guerre : débit radar / PortWatch, deux bandes réunies | entre 0,85 et 1,15 |
| K4 | Cohérence : débits des deux bandes après mars 2026 | rapport inférieur à 1,5 dans les deux sens |
| K5 | Résultat : borne basse à 95 % de U après mars 2026 | supérieure à 1,25 |
Verdict : GO si K1 à K5 passent. CONDITIONNEL si K5 passe et qu'un seul des autres échoue. KILL si K5 échoue, ou si deux autres échouent.

## Lien avec les marchés (seulement si GO, et si la puissance le permet)
Un seul test déclaré : variation hebdomadaire du débit radar contre rendement du Brent de la semaine suivante, avec un délai de 3 jours.
Condition : corrélation minimale détectable (puissance 80 %, 5 % bilatéral) inférieure à 0,30 compte tenu du nombre de semaines
après mars 2026. Sinon, test non fait et raison affichée.

## Facteurs de confusion
- Petits bateaux : seuil de taille, fond estimé. Mélange de tailles différent après mars : variantes 70 et 150 m.
- Navires en attente dans la bande après mars : règle d'arrêt, puis comparaison des deux bandes et d'une ligne plus étroite.
- Dérive lente (ni à l'ancre ni en transit) : gonfle U ; borne donnée par les navires hors des axes et par leur orientation.
- Vitesse changée : un navire plus rapide réduit N, donc U est sous-estimé. Sensibilité de 9 à 16 noeuds.
- Brouillage GPS : fausse PortWatch dans les deux sens, sans effet sur le radar.
- Changement de satellite (1A, puis 1C et 1D) : détection par satellite aux mêmes dates ; K3 couvre l'arrivée de 1C.
- Heure fixe (06 h et 18 h locales) : comparer matin et soir ; un trafic concentré en pleine nuit serait manqué.
- Vent et mer : niveau de mer VV par passage, comptage contre rugosité.
- Navires vers Bandar Abbas : traversent l'est seulement. Navires militaires : comptés, estimés par le fond.

## Anti-biais
- Lookahead : aucun réglage du détecteur sur des images postérieures à mai 2025. Contrôle à la main fait sans voir la date ni l'AIS.
- Sélection : tous les passages complets sont utilisés ; ceux rejetés sont listés avec leur raison.
- Tests multiples : toutes les variantes sont déclarées et affichées. Régimes : résultat par mois.
- Influence : résultat refait sans le mois le plus influent.
- Coûts : sans objet, aucune stratégie.
- Éthique : comptages agrégés, images passées, aucun navire identifié.
