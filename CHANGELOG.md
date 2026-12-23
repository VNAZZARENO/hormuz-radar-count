# Journal

- 23/12/2026, 10 h 57 : plan écrit (`initial_plan.md`) avant toute image. L'heure « 11 h 10 » inscrite en tête du plan est une
  estimation ; l'heure exacte est celle-ci.
- 11 h 05 : lecture des premières images de calibration (25/05/2024, 22/02/2024, 12/11/2024). Deux constats, faits avant toute image
  postérieure à mai 2025 :
  1. des échos fantômes (ambiguïtés azimutales, décalés de 4,6 km le long de la trace, visibles en VV et presque absents en VH)
     se confondent avec des navires sur VV. La détection s'appuie donc sur VH, avec un filtre géométrique des fantômes ;
  2. une trentaine de navires en attente dérivent dès 2024 au milieu de la bande est (vers 56,9 E ; 25,9 à 26,2 N). Ils changent de
     place entre deux passages : la règle « même endroit à 300 m » ne les retire pas.
- 11 h 32 : zones de comptage déplacées, sur la seule carte de densité des 35 passages de calibration déjà traités (janvier 2024 à
  mai 2025), sans avoir compté ni regardé un passage postérieur à mai 2025. Les bandes du plan (EST 25,75 à 26,35 N ; OUEST 55,55 à
  56,05 E) contiennent des zones d'attente (25,6 à 25,95 N à l'est ; Ras al-Khaimah, 25,9 à 26,1 N à l'ouest) et des routes qui
  divergent. Nouvelles zones, toujours de côte à côte, sans mouillage :
  EST 26,15 à 26,50 N et longitude supérieure à 56,50 E ; OUEST 55,95 à 56,18 E et latitude supérieure à 26,15 N.
  Hors couloirs (pour le fond) : EST à l'est de 57,00 E ; OUEST au nord de 26,72 N ou au sud de 26,22 N.
  Les bandes du plan sont calculées aussi et affichées comme variante.
- 11 h 36 : l'orbite 130 s'arrête entre 56,07 et 56,18 E. Zone OUEST ramenée à 55,82 à 56,06 E, latitude supérieure à 26,12 N, vue en
  entier par les deux orbites ; hors couloirs : au nord de 26,62 N. Toujours sans lecture de l'après-guerre.
- 11 h 52 : débit réseau partagé trop faible et mémoire dépassée. Après 156 passages lus sur toute l'emprise, la lecture est limitée au
  détroit (au nord de 26,0 N à l'est, 26,05 N à l'ouest) et aux mouillages de Fujairah. Contrôle sur deux passages : mêmes navires,
  mêmes mesures au chiffre près. Les bandes du plan initial ne sont donc calculables que sur ces 156 passages, tirés au hasard.
- 12 h 01 : contrôle à l'aveugle. 24 vues radar (6 par zone et par période, tirage à graine fixe) lues à l'oeil sans date, sans AIS et
  sans marque du détecteur, puis figées dans `analysis/eye.json` : 141 grandes coques nettes, 165 petites cibles ou cas douteux.
  Réserve : la densité de navires laisse parfois deviner la période.
- 12 h 06 : longueur calibrée sur 378 navires au mouillage de Fujairah vus le même jour par le radar et par Sentinel-2 (22/02/2024,
  22/04/2024, 17/04/2025) : longueur = 0,986 x étendue radar moins 46 m, corrélation 0,87, écart absolu médian 16 m. Le seuil de
  100 m porte sur cette longueur corrigée.
- 12 h 08 : arrêt brutal du poste, redémarrage. Reprise à 13 h 00. Lecture complète de tous les fichiers : 275 passages intacts, 5 vides
  ou incomplets (E 03/04/2026 ; O 01/08/2024, 28/09/2025, 31/10/2025, 26/11/2026) effacés et refaits. Écritures désormais atomiques.
  Critères, plan, zones et seuils inchangés.
- 13 h 08 (extraction en cours, aucun résultat calculé) : dépouillement du contrôle à l'œil précisé. Un point lu hors du polygone de la
  zone (l'image est un peu plus large) ou posé sur un objet fixe (plateforme retirée exprès) ne compte pas comme navire manqué. Un navire
  lu « grand » et mesuré entre 60 et 100 m par le radar compte comme détecté. Lectures à l'œil inchangées (gelées dans analysis/eye.json).
- 13 h 22 (extraction en cours, aucun résultat calculé) : second chemin déclaré pour le chiffre clé, sans le détecteur : grandes coques comptées
  à l'œil sur les 24 vues aveugles, avant guerre et depuis mars 2026 (`output/by_eye.json`).
- 13 h 51 : extraction terminée, 527 passages sur 527, aucun échec. 13 h 56 : premier calcul des résultats, avec les règles ci-dessus.
  K1 tenu ; K2 manqué (7,0 et 7,9 noeuds) ; K3 manqué (1,19) ; K4 tenu (1,36) ; K5 tenu (2,28). Règle du plan : K5 tenu mais deux
  autres critères manqués, donc **KILL**. Lien avec le Brent non testé (réservé à un GO ; corrélation minimale détectable 0,42).
- 13 h 58, après lecture des résultats : erreur corrigée dans le dépouillement à l'oeil. Cinq détections situées au nord de l'image lue
  (au-delà de 26,78 N) étaient comptées comme fausses alors que l'oeil ne pouvait pas les voir. Précision 0,977 avant correction,
  1,00 après ; le critère était tenu dans les deux cas. Lecture sévère ajoutée : si seules les coques nettes (L) comptent comme vraies,
  la précision est de 0,67, sous le seuil. La règle écrite avant lecture acceptait toute cible marquée par l'oeil ; elle est gardée,
  et la lecture sévère est affichée. Le verdict KILL n'en dépend pas.
- 13 h 58, après lecture : diagnostics ajoutés (`analysis/diag.py`), sans effet sur les critères : zones séparées, satellites, saison,
  comptages extérieurs, puissance, est sans la côte iranienne. Le creux d'hiver de l'AIS, absent du radar, est une observation a posteriori.
- Variantes déclarées et affichées : 13 dans `run.py`, plus la zone est seule et le comptage à l'oeil. Aucune n'a servi à choisir le résultat.
- 14 h 22 : page, clip, affiche et fiche produits. Le contrôle « à l'oeil » a été fait par le modèle d'IA qui a écrit le détecteur ; une
  relecture humaine reste à faire. C'est écrit dans la page. Images du détroit : 61 passages du soir, choisis par règle (proches du 8 et du
  23 de chaque mois) ; les deux images du clip sont celles dont le compte est le plus proche de la médiane de leur période.
- 14 h 23, contrôle externe : recomptage de la zone est par un code séparé depuis `db/ships.parquet`, avec un filtre de navires à l'arrêt plus simple : navires par image -72 % (AIS -92 %), rapport 1,18 avant guerre et 4,1 depuis mars 2026 (projet : 1,16 et 3,5). Fiche orale renommée.
