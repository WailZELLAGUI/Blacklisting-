# Notes pour la rédaction du chapitre 5 (Fraudster +1)

Rédigées le 18 novembre 2026, pour garder ce que la session de travail a établi et qui n'est écrit nulle part
ailleurs. À lire avec `research/HANDOFF.md` (dépôt `WailZELLAGUI/Blacklisting-`). Chapitre en **anglais**, format
**LaTeX** (un fichier par section, un `.bib`).

Règle absolue : **aucun chiffre de mémoire.** Chaque chiffre du chapitre est relu dans le fichier indiqué ici.

---

## 1. Formulations convenues

| Dire | Ne pas dire | Pourquoi |
|---|---|---|
| « our first threshold » (≥ 10 000 €), issu de nos travaux précédents | « the current rule », « today's rule » | ce n'est pas une règle appliquée par les exchanges, c'est notre point de départ |
| « the seed » (adresse blacklistée), « the blacklist shared by a central authority » | — | la liste noire partagée est notre méthode de départ |
| Fraudster +1 = le fraudeur potentiel, un compte de plus derrière une fraude déjà connue | — | sens du titre, donné par l'auteur |
| « accounts found » ou « recall », toujours avec la précision à côté | le rappel seul | sans la précision, la méthode paraît bien pire qu'elle n'est |
| P2P buyers flagged by G2 = « cases to check » (définition complémentaire) | « correct alerts » | G2 = un analyste ouvre un dossier ; G3 garde la définition stricte |
| « breaking points, not predictions » | « G2 fails when… » | les points de rupture ne disent pas la fréquence réelle |
| « a consistency check » (courbe de temps simulée contre réelle) | « a validation » | le simulateur tire ses délais des mêmes adresses ScamSniffer |
| « a hint, not a result » (G3 repayé par une autre arnaque) | « G3 is confirmed on real data » | 8 comptes, intervalle 7-75 % |
| « we » | « you » | règle de l'auteur |

Sur le site seulement : la règle s'appelle « Revision 2 » (interne `rev5`). Dans la thèse, on peut écrire « the
grading rule », sans numéro de révision, ou expliquer l'historique si utile.

## 2. Définitions exactes des mesures (vérifiées dans le code)

- **Paires candidates** : (graine, compte) avec au moins un paiement tracé depuis la graine, et X ≥ 100 € pour entrer
  dans G1.
- **Involved (positifs)** : rôles SELF (compte du fraudeur), MULE, FACILITATOR (`py/sim.py`, `POSITIVE_ROLES`).
  **Innocents (négatifs)** : SERVICE, P2P, VICTIM, DUST, FRAMED, BAIT, LANDLORD. Les complices payés (ACCOMPLICE) ne
  sont ni positifs ni négatifs. CORRIGÉ le 30 novembre : ils sont payés DIRECTEMENT par la seed pour un service
  (sim.py l. 582, 0 à 3 par fraude, 1 à 4 % de F, au moins 200 €), donc ce sont des paires candidates, exclues des
  mesures et rapportées à part (accomplice_rate). Dans la thèse : « paid helpers », y = ⊥.
- **Rappel (found)** : sur les comptes impliqués qui reçoivent au moins un paiement tracé. Les comptes derrière un
  collecteur non tracé sont exclus. Monde 1 du test final : 2 474 comptes (`data/thesis.json`, `option_b.settings[0].n_pos`).
- **Précision** : définition principale, tout innocent signalé est une fausse alerte.
- **Précision « P2P à vérifier »** (`precision_c`) : un acheteur P2P signalé par G2 n'est compté ni juste ni faux.
  Définie le 16 novembre, avant tout résultat (`research/preregistration_p2p.md`). Utilisée pour la contrainte de G2
  dans l'option B ; G3 et le premier seuil gardent la définition principale.
- **Fausses alertes par fraude** : nombre d'innocents signalés divisé par le nombre de fraudes du monde (800 fraudes
  par réglage dans le test final : 20 mondes × 40 fraudes).
- **Argent couvert** (`value_recall`) : part de l'argent versé aux comptes impliqués qui est arrivée sur des comptes
  signalés.
- **Intervalles** : bootstrap sur les mondes (pas sur les comptes), 4 000 tirages ; intervalle à 95 % ; borne basse =
  quantile à 5 %.
- **Jugement** : chaque fraude est notée à τ + 90 jours (τ = date de mise en liste), avec les dates d'alerte ScamSniffer.

## 3. Variables (`py/features.py`, `py/detectors2.py`, `py/rules.json`)

- **X** : argent tracé de la graine vers le compte jusqu'à la date de jugement. Avec le protocole (vue V3), sommé sur
  les comptes de la même personne dans plusieurs exchanges.
- **Traçage** : dépôts directs depuis une adresse du groupe de la graine (graine et portefeuille collecteur) ; dans le
  compte, l'argent suit la règle FIFO (l'argent arrivé en premier part en premier).
- **Dénominateur de la part** : σ = X / max(argent envoyé par la graine jusqu'à la date de jugement, montant connu
  de la fraude F_known). Dans nos mondes, F_known = F (l'autorité connaît tout le montant) ; balayé à 50 % et 25 % :
  0,2 point d'effet au plus.
- **κ (concentration)** : X divisé par tout ce que le compte reçoit dans une fenêtre de ± 15 jours autour du premier
  paiement de la fraude (fenêtre posée à la main, JAMAIS testée : constante KAPPA_HALF_WINDOW ; c'est la fenêtre de π qui a été calibrée sur 1 h, 24 h, 7, 14, 30 j ; corrigé le 1er décembre).
- **π_δ** : part de X repassée dans les δ heures (FIFO) ; δ = 24 h (source : RUSI, 85 % de l'argent quitte les comptes
  de mules en 24 h).
- **v (victime)** : le compte a payé la graine avant d'en recevoir de l'argent.
- **c (destination commune)** : le compte envoie vers une même destination crypto non étiquetée qu'un autre compte payé
  par la même graine (les destinations étiquetées, plateformes et services connus, ne comptent pas).
- **P (même personne)** : la même identité a des comptes payés par la graine dans au moins 2 exchanges. Identité
  rapprochée par document OU seconde clé (union-find), vue V3.
- **s₂ (seconde fraude)** : une deuxième graine, sans lien, paie au moins 5 % (et au moins 100 €) au compte.
- **Seuils (`rules.json`, `rev5`, V3)** : x_min 100 € ; σ₁ (G1) 1 % ; σ₂ (G2) 20 % ; κ 50 % ; π 90 % en 24 h ; lien OU ;
  sigma_dom 0,1 ; route du montant désactivée ; seuil de seconde fraude 5 % ; `whole_fraud = False` (branche du montant
  = X ≥ 10 000 € seulement).
- **Vues** : V1 = un exchange seul ; V3 = avec le protocole ; V4 = identité exacte (oracle, non publié).
- **Variante fan-out (révision 3)** : ajoute une route « plusieurs comptes payés en moins de 6 h ». Test final : trouve
  58,9 % des comptes, mais 0,14 fausse alerte par fraude ; sur données réelles, deux comptes d'un même fraudeur sont
  payés à une médiane de 25 jours d'écart, la route ne se déclencherait que pour 6 fraudeurs sur 198.

## 4. Le simulateur : ce qui est mesuré, sourcé, ou posé à la main

Réglages des mondes de test (`py/configs.py`, `TEST3_CFG`, plus `budget_cap="all"`) :

| Réglage | Valeur | Statut |
|---|---|---|
| Schémas de fraude | T1 un compte du fraudeur, T2 compte du fraudeur avec plusieurs paiements, T3 comptes du fraudeur dans plusieurs plateformes, T4 mules dans une plateforme, T5 mules dans plusieurs plateformes, T7 mules actives qui attendent, T8 blanchisseur professionnel, T9 petits paiements mensuels | posé à la main (mélange tiré au hasard) |
| Date de mise en liste | délais de vraies adresses ScamSniffer (médiane 6,1 j) ; variante gel Tether (26,2 j) | mesuré |
| Vitesse des mules | 28 % en 15 min, 85 % en 24 h | source RUSI 2025 |
| Victimes remboursées | comme dans les vraies arnaques | source Griffin & Mei ; BLTE 17 % des arnaques |
| Portefeuille collecteur | 26,7 à 71,2 % des fraudes ; trace perdue 8,9 % | mesuré (BigQuery, 1 448 graines) |
| Argent vers les exchanges | 50 % (testé à 30 et 86 %) | source Chainalysis 2024 (presse) |
| Comptes de mules récents | 25 à 50 % par monde | source RUSI 2025, FCA 2026 |
| Taille des fraudes | médiane 30 000 €, log-normale σ 1,2 | **posé à la main** ; échantillon réel : médiane 1 874 € |
| Comptes et innocents par fraude | 2 à 10 paiements aux relais | **posé à la main**, balayé |
| Part reçue par les relais | 80 à 95 % du butin | **posé à la main** |
| Acheteurs P2P de base | la moitié des fraudes (`p_p2p` 0,5), 2 à 10 acheteurs, 300 à 3 000 € chacun, la moitié revend vite | **posé à la main** |
| Clients piégés | 30 % des fraudes, 5 à 15 % de la fraude | **posé à la main** |
| Autres innocents | appâts 20 %, propriétaires 20 %, salaires 30 %, revendeurs rapides 35 % des clients | **posé à la main** |
| Activité des clients ordinaires | environ un dépôt tous les 1 à 2 jours, médiane ≈ 450 € (300 € × 1,5) | **posé à la main** ; le × 1,5 rend les clients plus actifs |
| Destination commune | la moitié des mules renvoient vers une même adresse | **posé à la main** ; non mesurable sur la chaîne |

Nuance à écrire : le × 1,5 sur l'activité rend le rappel plus difficile (mules anciennes moins concentrées) mais la
précision plus facile (innocents moins concentrés). Les clients ordinaires reçoivent et renvoient de l'argent vers
l'extérieur du monde simulé ; seuls les flux de la fraude relient les comptes (option `user_transfers` testée : 30 %
des dépôts venant d'autres clients donnent G2 93,9 % au lieu de 94,2 % sur l'ancien générateur).

**Question de l'encadrant à anticiper** : qu'est-ce qui a été posé avec l'aide d'un assistant ? Réponse honnête : les
réglages marqués « posé à la main » ont été proposés lors de la construction du simulateur, puis soit sourcés, soit
déclarés comme hypothèses et balayés. Vérifier les règles de l'Université de Lorraine et de l'école doctorale sur la
déclaration de l'usage d'outils d'IA.

## 5. Protocole d'évaluation et mondes utilisés

- Calibration puis test unique ; règle gelée entre les deux.
- **Option B** (`research/preregistration_optionB.md`, écrit avant le calcul) : générateur corrigé ; 12 réglages
  (fraudes de 30 000 € ou de l'échantillon ; 30, 50, 86 % vers les exchanges ; P2P 10 % ; innocents proportionnels ;
  activité ÷ 2 et × 2 ; paiements entre clients 30 % ; un monde qui cumule échantillon, 30 %, P2P et activité ÷ 2) ;
  grille de 30 720 combinaisons ; contraintes : borne basse de précision de G2 ≥ 90 % (P2P à vérifier) dans chaque
  réglage, rappel ≥ 2 × premier seuil dans chaque réglage, pas plus d'acheteurs P2P signalés que la règle actuelle ;
  règle de repli (meilleur pire monde, rappel moyen au plus 3 points sous la règle actuelle) ; si rien ne passe, la
  règle actuelle est gardée.
- **Résultat de la calibration** (`research/optionB/results18/calibration_scan.csv`) : 1 070 combinaisons tiennent
  90 % partout mais trouvent 2 à 11 % des comptes ; aucune ne respecte à la fois le plancher et la limite P2P ; la
  règle actuelle manque le plancher dans un monde (1,94 au lieu de 2). Règle gardée.
- **Constat descriptif, fait après coup** sur les mondes de calibration : 377 réglages sont à moins de 2 points de
  rappel et 1 point de pire borne basse de la règle actuelle, sur presque toute la grille ; avec le même rappel, la
  meilleure pire borne est 84,4 % contre 82,9 %. Message : les résultats ne dépendent pas du réglage exact ; la limite
  vient des mondes (hypothèses). À présenter comme description, pas comme décision.
- **Appariement** : les 12 réglages du test final ne sont pas tirés sur les mêmes fraudes ; les calculs suivants
  (points de rupture 43000, balayages 44000) utilisent `streams="paired"`.
- **Mondes déjà utilisés** (ne plus s'en servir pour choisir une valeur) : 14000 (calibration difficile), 15000, 16000,
  17000 (calibration option B), 18000 (test final), 19000 (balayage de l'activité), blocs 20000+ et 30000+ (anciens
  balayages), 41000 (arrêté avant lecture), 42000 (diagnostic du monde 12), 43000, 44000, 99000-99199 et 99500 (essais).

## 6. Résultats à citer (fichiers)

- Test final, tableau principal et 12 mondes : `data/thesis.json` (`main_E`, `main_E_sample`, `option_b.settings`,
  `curve`) ; source `research/optionB/results18/optionB_test.csv`.
- Points de rupture : `data/stress.json` ; sources `research/results/`.
- Monde 4 dans le temps : `research/optionB/results19/s4/site_curve.csv`.
- Chiffres clés : voir `research/HANDOFF.md`, section 4. Le pire monde est le 5 (échantillon, 30 %) : 80,5 %, borne
  basse 77,4 %. Le monde 12 fait mieux (86,6 %) parce qu'il contient d'autres fraudes (diagnostic sur 42000 : écart
  ramené de 6 à 2,7 points).
- Effet de chaque hypothèse sur précision ET rappel : innocents → précision ; comportement des mules → rappel (précision
  ≥ 92 %) ; taille des fraudes → les deux (fausses alertes ≤ 0,10 par fraude). Chiffres sur la page Résultats du site.
- Écart tableau 6 (90,6 %) / monde 4 (84,7 %) : le monde 4 garde les acheteurs P2P de base ; comptés « à vérifier »,
  il est à 92,6 %.

## 7. Journal des erreurs et corrections (pour la section sur la validité)

1. **Calibration sur des mondes faciles** (avant novembre) : la recherche supprimait le test de comportement ; la
   précision tombait à 88 % sur des mondes difficiles. Corrigé : calibration sur des mondes aussi durs que le test.
2. **Biais de date** : un ancien chiffre « 92,6 % à τ + 7 » prenait le total de la graine à la fin ; corrigé (88,6 %).
3. **Comparaison de concentration on-chain** : la concentration mesurée sur la chaîne n'est pas comparable à celle d'un
   compte d'exchange (seuls les dépôts crypto sont visibles) ; conclusion retirée.
4. **Générateur** : 83 % des fraudes envoyaient plus qu'elles n'avaient volé (médiane 1,23 fois). Corrigé
   (`budget_cap="all"`). L'erreur jouait contre la précision (corrigé : +1 à +5 points) et pour le rappel (−2 à −3).
5. **Première correction ratée** : elle ne réduisait pas la liste datée des envois de la graine (dénominateur gonflé) ;
   chiffres 96,0 % / 36,8 % jamais publiés ; corrigée, test `tests/test_budget.py`.
6. **Anciens balayages écrasés**, réparés depuis le cache (selon l'autre session).
7. **12 mondes non appariés** : diagnostic, puis mode `paired` pour la suite (`tests/test_paired.py`).
8. **Note « 40 % des fraudes »** : c'est la moitié (`p_p2p` 0,5) ; corrigé le 18 novembre.
9. **Règle de référence** : `min(10 000 €, F)` dans l'article précédent ; remplacée par X ≥ 10 000 € ; avec le
   générateur corrigé, les deux donnent le même résultat (aucun compte ne reçoit une fraude entière sous 10 000 €).

## 8. Données réelles

- Transactions : jeu public Ethereum de Google BigQuery. Période juillet 2022 à février 2023.
- Adresses de phishing : étiquettes Etherscan (jeux Forta) et liste ScamSniffer ; 1 448 envoient de l'argent ; 551
  ont une date de mise en liste ScamSniffer ; 422 atteignent une adresse de dépôt.
- Adresses de dépôt : une adresse qui transfère vers un portefeuille d'exchange étiqueté (étiquettes Etherscan 2023).
- Prix : Coin Metrics (ETH par jour) ; taux EUR/USD de la Réserve fédérale (H.10).
- Traçage en deux étapes ; 87,2 M€ envoyés ; 8,2 M€ (9,4 %) vers 1 011 adresses de dépôt ; 428 G1, 98 G2, 14 G3 avec
  ce qui se voit sur la chaîne.
- 66 % **des euros envoyés par les 551 adresses** partent après la mise en liste (tous les envois, pas seulement vers
  les exchanges) : `research/realdata/measure_tau.py`. Tether : 26,2 jours, 84 % déjà parti.
- Bornes réelles : 40,3 % des fraudeurs ont un compte à ≥ 20 % ; au plus 4,3 % ont deux comptes ≥ 10 % sur deux
  plateformes (`research/results_v16nov/share_bounds.json`).
- Écarts non expliqués : 1 011 contre 1 034 adresses de dépôt ; 798 contre 690 comptes dans le contrôle à 90 jours.

## 9. État des sources

| Source | Statut |
|---|---|
| Chainalysis 2026 (14 Md$, 12 Md$, 17 Md$, +1 400 %) et 2025 (exchanges premier canal) | presse seulement |
| Chainalysis 2024, « plus de 50 % » vers les exchanges | rapport complet cité par la presse |
| Griffin & Mei, SSRN 4742235, v1 février 2024 (4,3 Md$ sur plus de 5 Md$) | lue (selon l'autre session) |
| RUSI 2025 (28 % / 85 %) | partiellement vérifiée (sources secondaires) |
| FCA septembre 2026 (47,1 % des comptes dont la durée est connue) | sources secondaires |
| Tsuchiya et al., USENIX Security 2025 | existence vérifiée |
| Anderson, Shumailov, Ahmed, Rietmann, « Bitcoin Redux », WEIS 2018 ; arrêt Clayton (Devaynes v Noble, 1816) | vérifiés par recherche |
| TRM Labs, Beacon Network (20 août 2025) | presse spécialisée |
| GAFI, recommandation 16 (« travel rule ») | de mémoire, à vérifier |
| RFC 9497 ; AMLR (UE) 2024/1624, art. 22 et 75 | à vérifier dans l'original |
| Notre article précédent | référence complète manquante |
| « Jusqu'à 11 étapes, affaire du DOJ 2025 » ; « seuil KYC de 10 000 $ (Chainalysis 2024) » | sources à retrouver |
| État de l'art (traçage, mules, partage préservant la vie privée) | à faire ; ne citer que des articles vérifiés |

## 10. Questions ouvertes

- Cible de 90 % de précision, ou nombre de fausses alertes par fraude (stable quand la taille des fraudes change) ?
- Parade pour G3 : confirmer la même personne sans additionner les montants (à chercher sur de nouveaux mondes).
- Plateforme partenaire pour mesurer les six hypothèses (cadre AMLR, art. 75).
- Variante fan-out : dans la thèse ou en annexe ?

## 11. Figures

- Introduction : `figures/fig_threshold.tex` (`fig:bl-threshold`) : (a) exemple où le seuil de 10 000 € rate tout
  (montants illustratifs), (b) grades imbriqués G3 ⊆ G2 ⊆ G1 et ensemble du seuil (inclus dans G1, en partie dans G2).
- Section 3 (Framework), à dessiner : vue d'ensemble. Autorité (AMLA + FIU) avec la blacklist (s, τ) en haut ;
  à gauche la partie publique (victimes → seed → collecteur) ; ligne « the trail stops here » ; à droite deux
  exchanges avec fraudeur (G3, même personne chez A et B, relié par le protocole OPRF), victime remboursée, acheteur
  P2P (G1), mule (G2). Niveaux de gris, rouge pour la seed. τ + 90 jours dans une autre figure.

## 12. Section 2 (Related work), décisions du 24 novembre

- Plan : 2.1 traçage ; 2.2 blanchiment et mules (pas le déroulement des fraudes : chapitre 2) ; 2.3 données
  synthétiques pour l'AML (courte, renvoie à la section 6 qui détaille notre génération) ; 2.4 partage d'information ;
  2.5 tableau de positionnement, rédigé en dernier.
- Chapitre 2 (pas encore écrit) : étapes de toutes les fraudes crypto ; blanchiment peut-être. Renvoyer vers lui pour
  le déroulement des fraudes ; label à demander.
- Introduction : 10 000 € présenté comme « rules on large cash amounts » (AMLR art. 19(1)(b), 80(1) ; US CTR) ; ne pas
  citer le seuil CASP de 1 000 € (réponse orale prête : seuil d'identification des clients occasionnels, pas de
  soupçon ; G1 descend déjà à 100 €).

## 13. Jeux de données publics d'exchanges (écartés, 25 novembre)

Phrase à réutiliser (section 6 ou 10, pour justifier la simulation) :
« Public exchange datasets contain market data (prices, order books), not account-level deposits and withdrawals, so
they cannot be used to evaluate our grades. »

Jeux regardés par l'auteur (données de marché seulement : prix, carnets d'ordres, bid/ask) :
- https://www.kaggle.com/datasets/ilyazawilsiv/cryptocurrency-order-book-data-asks-and-bids
- https://www.cryptodatadownload.com/data/cexio/
- https://www.cryptohftdata.com/datasets/crypto-orderbook-data
Vérification du 25 novembre (pages bloquées, recherche web seulement) : CryptoHFTData = carnets d'ordres L2
agrégés par niveau de prix, commercial, historique depuis 2025-06-28 ; CryptoDataDownload = OHLCV (quotidien, horaire,
minute), CEX.io listé ; Kaggle (ilyazawilsiv) introuvable par recherche, le titre indique un carnet d'ordres.
Aucun ne contient de dépôts, retraits ou identifiants de compte. Conclusion : inutiles pour évaluer les grades.

## 14. Exemple de la vérification sur données réelles (pour la section 9)

seed 0xAAA (ScamSniffer) → 0xBBB → 0xDDD ; 0xDDD transfère vers un portefeuille étiqueté « exchange » (Etherscan 2023)
→ 0xDDD = adresse de dépôt d'un client. De l'extérieur on ne voit ni le client, ni la vente, ni le retrait, ni la
vitesse de sortie en 24 h, ni la destination commune (`research/realdata/share_bounds.py`, l. 8 et 39). Un exchange
connaît ses propres adresses de dépôt : l'heuristique ne sert qu'aux données réelles. Requêtes BigQuery absentes du
dépôt : vérifier le délai exact réception → transfert avant d'écrire la section 9.

## 15. Sources des réglages du simulateur, revérifiées le 25 novembre (pour la section 6)

- Vitesse des mules (RUSI, Westmore & Owen 2025, données Lloyds 17 juin-11 août 2024) : près de 28 % en 15 min,
  25 % de plus dans l'heure, moins de 15 % restent après 24 h. Écrire « moins de 15 % restent », pas « 85 % partent ».
- Âge des comptes de mules (RUSI) : environ 60 % ont plus d'un an, 20 % plus de cinq ans ; donc au plus environ 40 %
  ont moins d'un an : cohérent avec notre plage « comptes récents 25 à 50 % ». FCA 47,1 % : sens différent (fermés
  moins d'un an après ouverture), source secondaire seulement : ne pas l'utiliser comme source de ce réglage.
- Victimes remboursées : Griffin & Mei documentent des « inducement payments » (petits paiements pour gagner la
  confiance) ; les chiffres changent selon la version SSRN : fixer la version citée.
- FCA 2026 : l'encaissement se fait du 2e au 5e compte de mule ; limite à écrire en section 10 (les comptes plus loin
  dans la chaîne sont hors du « +1 »).

## 16. Srivasthav P & Apte (arXiv 2501.00757), lu en entier le 25 novembre

- Comportements tirés de comptes OFAC/DOJ et d'études de cas (p. 7-8) ; 29 modules, 15 entités, 12 types de
  transactions ; exchange = ensemble d'adresses on-chain (« service addresses », p. 11), pas de comptes clients.
- Licites recevant de petits montants illicites (layering, « dusting », p. 9 et tableau 1 p. 21) ; mules « considérées
  licites ». Pas de victimes remboursées ni d'acheteurs P2P recevant une grosse part.
- Aucune valeur numérique réutilisable pour nos réglages : paramètres propres à Bitcoin (frais, seuil de poussière
  5 460 sats, horodatage uniforme ou gaussien), proportions d'entités = composition de LEUR jeu (fig. 6), données non
  publiées, pas d'analyse de sensibilité.
- Appui qualitatif seulement pour : rôle DUST (licites recevant de la poussière), dépôts dans plusieurs exchanges
  (placement) et « exchange hops » (layering) = nos schémas T3/T5, mules impliquées sciemment ou non.
- Évaluation réelle : 116 comptes Lazarus (OFAC), uniquement illicites ; 6 modèles sur 9 les trouvent tous ; rien sur
  les fausses alertes. Variables × 1,12 et bruit ± 10 % « pour compenser l'écart avec le réel » (p. 27).

## 17. Expérience « un seul exchange » (30 novembre, mondes 45000-45019, descriptif, règle gelée rev5)

Script et résultats : scratchpad/onecex/experiments30.py, onecex/results30/onecex.json (pas encore dans le dépôt).
Schémas à un seul exchange : T1, T2, T4, T8, T9 ; multi-exchanges : T3 (même personne), T5, T7 (mules au hasard)
= 3/8 = 37,5 % des fraudes dans les mondes mélangés (et non 25 %). Réel : au plus 4,3 % (share_bounds).
Règle V1 = rev5 V1 (kappa 0,7) ; V3 = rev5 V3 (kappa 0,5) : deux règles calibrées séparément.

| Monde | Règle | Précision | Trouvés | FA/fraude |
| un seul exchange, F médiane 30 k€ | 10 k€ | 72,7 % | 16,8 % | 0,13 |
| | G2 sans protocole (V1) | 94,0 % | 44,3 % | 0,06 |
| | G3 sans protocole | 100 % | 29,6 % | 0 |
| | G2 avec protocole (V3) | 91,9 % | 45,4 % | 0,08 |
| un seul exchange, F échantillon | 10 k€ | 68,1 % | 8,6 % | 0,08 |
| | G2 V1 | 80,3 % (91,2 % P2P à vérifier) | 21,0 % | 0,10 |
| | G3 V1 | 100 % | 11,8 % | 0 |
| mélangé, F médiane | 10 k€ | 77,9 % | 12,8 % | |
| | G2 V1 / V3 | 94,6 % / 94,7 % | 25,9 % / 38,2 % | |
| mélangé, F échantillon | G2 V1 / V3 | 80,8 % / 83,8 % | 11,1 % / 16,3 % | |
Canaux de G3 sans protocole : destination commune (365 comptes) et seconde seed (119) ; « même personne » = 0.
Attention : G3 repose surtout sur la destination commune, réglage posé à la main (non mesurable on-chain).
Gain du protocole dans les mondes mélangés : surtout T3 (G2 14 % -> 71 %) et T5 (31 % -> 49 %).

## 18. Les seeds sont des adresses on-chain (question de l'encadrant, 30 novembre)

À dire clairement dans le chapitre (intro + section 3 périmètre + section 9 + section 10 limites).
- Les listes (ScamSniffer, OFAC, gels Tether) contiennent des adresses de blockchain. Cas courant : la victime paie
  une adresse contrôlée par le fraudeur, l'argent atteint un exchange un ou plusieurs pas plus loin (méthode de
  Griffin & Mei aussi).
- Deux façons d'être payé « directement dans un exchange » :
  1. la seed est elle-même une adresse de dépôt d'exchange : pas de « +1 », l'exchange connaît déjà le titulaire ;
     cas direct, l'exchange peut agir sans nous ;
  2. paiement interne hors blockchain (transfert par identifiant de compte, ex. Binance Pay) : invisible pour toute
     liste d'adresses ; hors périmètre, à mettre dans les limites.
- Vérifié sur nos données réelles (autre session ; script realdata/bq/seeds_as_deposit.py, résultat
  realdata/bq/results/seeds_as_deposit.csv, PAS encore dans le dépôt) : sur 1 448 seeds qui envoient de l'argent,
  aucune n'est un portefeuille chaud étiqueté ; 21 (1,5 %) se comportent comme une adresse de dépôt (≥ 50 % des
  euros envoyés vers les portefeuilles chauds d'un même exchange) ; 639 317 €, soit 0,73 % des 87,2 M€ ;
  FTX 456 013 €, Binance 158 606 €, Remitano 19 586 €, Huobi 5 087 €, KuCoin 25 € ; 19 sur 21 viennent des
  étiquettes Etherscan, 1 de ScamSniffer. Minimum (étiquettes Etherscan 2023) ; paiements internes invisibles.
- Phrase proposée : « In our Ethereum phishing sample, 21 of the 1,448 seeds that sent money (1.5 %, 0.73 % of the
  euros) behave as exchange deposit addresses themselves; in all other cases the money reaches an exchange only
  after the seed. »
- Sources citées par l'autre session (ICIJ « Coin Laundry », page Binance Square P2P scam) : NON vérifiées par notre
  agent ; à vérifier avant d'être citées.

## 19. Paiement interne signalé par la victime (30 novembre)

- Le paragraphe de périmètre du framework est supprimé (doublon de l'intro). La phrase « +2 » va en 3.2.
- Si la victime signale un transfert interne (Binance Pay…), elle connaît l'identifiant du compte destinataire :
  l'autorité peut le transmettre à l'exchange concerné (entrée « identifiant de compte », propre à cet exchange) ;
  l'exchange trouve le compte dans ses registres, sans traçage. Notre méthode reprend ensuite à partir des adresses
  vers lesquelles ce compte a retiré l'argent (nouvelles seeds). Même situation que la seed = adresse de dépôt.
- À écrire en 7.5 (invisible dans nos données) et en 8 (extension : blacklist qui accepte des identifiants de compte
  + réinjection des adresses de retrait). Proposition, pas pratique établie (aucune source vérifiée).
- Intro, option : « …beyond the reach of any list of addresses, although a report by the victim can still point the
  exchange to the receiving account. »

## 20. Courbe d'arrivée (justifie τ + 90), vérifiée dans data/thesis.json le 30 novembre

- Réel (real.timing.scamsniffer.reached, 574 paires adresse listée × adresse de dépôt) : 34,8 % des adresses de dépôt
  atteintes le sont à la mise en liste, 47,9 % à +7 j, 73,7 % à +30 j. Ce sont des ADRESSES DE DÉPÔT, pas des
  « comptes impliqués » (pas d'étiquettes sur le réel).
- Simulateur (sim_reached.alert) : 34,6 / 52,5 / 78,7 %. Monde 1 à τ+90 : 91,5 % des comptes impliqués payés
  (headline.accounts_reached).
- Rappel : le dénominateur compte les comptes impliqués payés sur tout l'horizon (365 j) ; un compte pas encore payé
  à la date de notation compte comme raté. À écrire en 3.4.
- Tether : gone_before = 0,8437 (médiane par adresse ? l'autre session dit médiane 84 %, pondéré 84,4 % : vérifier
  dans measure_tether.py lequel est 0,8437 avant de citer).

## 21. Notation (30 novembre)

- 3.3 ne définit que la notation commune à la méthode : s, τ(s), F̂(s) (montant déclaré), e(a), h(a), t(s)=τ(s)+Δ
  (Δ = 90 j par défaut), X(s,a) en euros, 𝒞, y ∈ {1, 0, ⊥}, g, G_k.
- F(s) (vrai montant) est introduit en section 6 : « each fraud steals F(s); in our worlds F̂(s) = F(s), except in
  Section 7.4 (F̂ = 50 % / 25 % of F, effet ≤ 0,2 point) ». On garde le chapeau sur F̂.
- Signaux (σ, κ, π, v, c, seconde seed) définis en section 4 ; tableau récapitulatif de toute la notation à la fin de
  la section 4 (ou en annexe).
- Formules toujours suivies d'une phrase en mots.
- Dans la route « dominance » (sigma_dom), la condition est absorbée par « κ ou π » en mode OR : vérifier par calcul
  avant d'écrire la section 4, puis ne pas la présenter.

## 22. Définitions exactes pour la section 4 (vérifiées dans le code le 30 novembre)

- κ (kappa2) = argent de la seed reçu dans ±15 j autour du premier paiement / tout ce que le compte a reçu dans
  cette fenêtre (features.py l. 92-109, KAPPA_HALF_WINDOW = 15 j). Un paiement de la seed hors fenêtre ne compte pas.
- π = part de X repartie dans Δ = 24 h (FIFO ; DELTAS = 1, 24, 168 h).
- v = le compte a payé la seed avant son premier paiement reçu de la seed.
- Seconde seed : ms_5 = nombre de seeds qui ont chacune payé au compte ≥ 5 % de leur argent (σ, même dénominateur)
  et ≥ 100 € ; G3 exige ms_5 ≥ 2 (la seed notée doit elle-même passer ces seuils). Le code ne vérifie PAS que les
  seeds sont « sans lien » : ne pas l'écrire.
- c (conv) : le compte envoie, en crypto et en FIFO, l'argent de la seed vers une destination NON étiquetée vers
  laquelle un autre compte (X ≥ 100 €) payé par la même seed envoie aussi ; V1 : autre compte dans le même exchange ;
  V3 : n'importe quel exchange (section 5).
- G3 par c : common_dest = conv ∧ g1a (σ ≥ 1 % ou X ≥ 10 k€). Donc
  G3 = G2 ∧ (ms_5 ≥ 2 ∨ (c ∧ (σ ≥ 1 % ∨ X ≥ 10 000 €))).
- Route de dominance : contenue dans « κ ou π » en mode OR, aucun effet ; idem amount_route, rep_route, g3_rep
  désactivés. g3_rep (payé deux mois différents) écarté : 9,5 % de précision sur les mondes C (selon l'autre session,
  experiments3.py, hors dépôt).
- Origine des seuils V1 : révision 2, experiments3.py étape D, calibration 7000-7019 (T1-T5 + propriétaires 20 %),
  test D 8000-8019, cible précision G2 ≥ 90 % ponctuelle (sans bootstrap). κ = 70 % = BORD de la grille
  {5,10,20,30,50,70 %} : à écrire en 7.1. Option B n'a recalibré que V3 ; V1 inchangé depuis la révision 2.
- Valeurs rev5 (rules.json) : V1 et V3 identiques sauf κ* (70 % / 50 %) : σ1 1 %, σ2 20 %, π* 90 %, Δ 24 h, X_min
  100 €, seconde seed 5 % et 100 €, branche montant X ≥ 10 000 €.
- Écrire les grades avec des symboles, valeurs dans un tableau à deux colonnes (un exchange seul / avec protocole).
- Exemple 4.4 : la figure A n'a PAS de victime remboursée (12 000 € = acheteur P2P). Calculer les grades de ses comptes
  pour l'exemple ; l'acheteur P2P peut monter en G2 si κ est haut, d'où « P2P à vérifier ».

## 23. Corrections du 1er décembre

- Fenêtre de κ (±15 j) : jamais testée. Ne pas écrire « 7 et 30 jours donnent des résultats proches ». Soit choix de
  conception non testé, soit test à faire (κ à ±7/±15/±30 j, règle gelée, nouveaux mondes, plan écrit avant).
- X_min = 100 € : posé à la main ; raisons : au-dessus de la poussière (1-20 € simulateur, address poisoning
  Tsuchiya et al.), assez bas pour une mule payée peu. Même seuil sur les données réelles = cohérence, pas raison.
- Données réelles (realdata/bq/analyse_hop1.py l. 20) : règle de la révision 2 d'origine (σ2 = 15 %, branche
  montant X ≥ min(10 k€, F)), pas la règle finale. 428 / 98 / 14 et « repayé 36 % » à recalculer avec rev5 :
  l'autre session relance l'analyse. Mettre à jour site et présentation si les chiffres changent.

- Fenêtre ±15 j : l'auteur garde le choix de conception, pas de test (1er décembre). À mentionner dans les menaces à la validité (section 8).

## 24. Données réelles : fausse alerte levée (1er décembre, autre session)

- Les chiffres publiés (site, passation) viennent de realdata/analysis/grades_real.py, lancé le 14 novembre avec
  FP1_RULE=results9/rule_rev5.json = RÈGLE FINALE. Relancé : fichiers identiques à l'octet. analyse_hop1.py (ancienne
  règle) est un script exploratoire non utilisé (note ajoutée en tête). La section 23 (point « données réelles ») est
  donc caduque.
- 1 011 adresses de dépôt : 428 G1, 98 G2, 14 G3 (471 sans grade) ; 83 signalées par le seuil de 10 k€.
- Repayé par une autre adresse blacklistée : 8 comptes G3, 36,4 % (IC 6,7-75 %) contre 11,8 % pour les sans grade.
- À écrire en 7.5 : sur la chaîne, règle réduite (pas de sortie 24 h, pas de victime, pas de même personne, pas de
  destination commune) : G2 réel = G1 ∧ (σ ≥ 20 % ∨ X ≥ 10 k€) ∧ κ ≥ 50 % ; G3 réel = seconde seed seulement.

## 25. Tableau des seuils (1er décembre)
- Section 4 : une seule colonne (un exchange seul, κ* = 70 %). Section 5 : dire que seul κ* change avec le protocole
  (50 %), et que dans les mondes « un seul exchange » les seuils avec protocole donnent presque la même chose
  (G2 91,9 % / 45,4 % contre 94,0 % / 44,3 %).
- Phrase « calibrated values are not critical » en 4.3 : preuve en 7.1 = plateau de l'option B (377 combinaisons à moins
  de 2 points de rappel et 1 point de pire borne basse, réparties sur la grille ; meilleure pire borne 84,4 % contre
  82,9 %) + le résultat κ 50/70 ci-dessus. VÉRIFIÉ le 1er décembre : 377 = rappel moyen ≥ règle −2 pts ET pire borne basse ≥ règle −1 pt (règle : rappel moyen 21,6 %, pire borne 82,9 %) ; σ de 10 à 40 %, κ de 5 à 90 %, π de 30 à 90 %, Δ de 1 h à 14 j, ET/OU. Meilleure pire borne avec rappel ≥ règle −2 pts : 84,4 %. Plateau mesuré avec protocole (V3), mondes 17000.

## 26. Corrections du 1er décembre (plateau, fausses alertes, σ₁)
- Plateau : les 377 lignes contiennent des doublons (`sigma_dom` et `amount_route` sans effet en mode « ou »). Combinaisons distinctes des 5 vrais réglages : 34 sur 2 560 (1,3 %). « ou » 31, « et » 3 (κ*=5 %). Délai : 24 h 27, 1 h 4, 7 j 2, 14 j 1. σ₂ 15/20 % dans 30 cas sur 34. Mesuré avec le protocole (règle V3, κ* 50 %). Pour 7.1.
- Fausses alertes de G2 (nombres) : un exchange (45000) = piégés 26, victimes 10, P2P 5, commerces 3, propriétaires 2 (46). Test final monde 1 (site_main.csv, Rev5 V1 G2+) = 19, 10, 9, 1, 1 (40). Victimes = payé la seed depuis l'extérieur (v aveugle).
- σ₁ = 1 % : vérification de cohérence, pas une calibration. Script `realdata/blte_firsthop.py`, résultat `realdata/out/blte_recipients.csv`, dans le dossier de recherche (pas ce dépôt ; recalculé par l'autre session, non revérifié ici). 737 destinataires au premier pas, 617 non-victimes ; 50,9 % passent 1 % ; ils reçoivent 98,93 % de l'argent envoyé aux non-victimes. Adresses on-chain, 2017–2019.
- `handoff.md` (dossier de recherche, ligne 71) ne doit plus servir de source : 98,9 % sans fichier, et « ±15 d tested at ±7/±30 d » est faux.
- BLTE : 169 adresses étiquetées arnaque dans le jeu publié ; 129 = celles qui ont reçu ET envoyé de l'argent (valeur > 0), recalculé depuis Dataset.csv (Scamming 81, Phishing 48). Référence : chapitre CCIS 1347 (ACeS 2020, Springer 2021), DOI 10.1007/978-981-33-6835-4_5.

## 27. GAFI et valeurs du pilote (1er décembre)
- GAFI, Virtual Assets Red Flag Indicators (sept. 2020) : PDF non lu (fatf-gafi.org et miroirs bloqués par le proxy). Seuls titre, date et « 100+ case studies » confirmés par des résumés secondaires. En attente du PDF fourni par l'utilisateur. Ne pas écrire « each signal matches » : correspondance probable pour liste noire, π, fractionnement ; faible pour κ ; probablement aucune pour c et m ; v à vérifier.
- Valeurs du pilote (rapportées par l'autre session, À SOURCER) : σ 5 %, κ 30 %, π 50 %, mode « et », posées à la main. Récit possible en 7.1 : le plateau montre que le « et » marche mal (3/34).
- Tableau 4.3 : colonne « Origin » (logique + façon de choisir) ; à renommer « Logic » après lecture du GAFI.
- 2 déc. : GAFI lu en entier (PDF fourni). Ajouts en 4.1 (paragraphe GAFI + phrase victimes/mules après v), 4.2 (indicateur « même compte, plusieurs personnes » pour c), tableau 4.3 colonne Origin. Le GAFI ne donne aucun seuil chiffré. Le « 24-hour period » du GAFI concerne des transactions de forte valeur rapprochées, pas la sortie rapide : ne pas l'utiliser pour π. Fractionnement (p.5) : possible en intro.
- 2 déc. : 4.4 renommée « An example, and the limits of a single exchange » ; paragraphe sur la répartition entre exchanges sourcé par le GAFI (p.5, p.6, étude de cas 2 p.7). Sources DOJ (Bitfinex 2022, Tian/Li 2020, 280 comptes 2020), police coréenne (Upbit, 51 exchanges), ONU S/2019/691 : snippets seulement, NON ajoutées. Aucune source primaire trouvée sur le motif « éviter un gel » : formulé comme conséquence, pas comme intention.
- 2 déc. : 4.4 réécrite avec la figure fig_exampleA (remplace le tableau). Phrase sur la fréquence (7.5) retirée à la demande. Bitfinex (statement of facts, p.3 §8) vérifié et ajouté.
- 2 déc. : 4.4 refaite avec un nouvel exemple centré sur les grades (fig_example : 6 comptes, colonnes = conditions). Plus de comparaison au seuil de 10 k€. fig_exampleA abandonnée.
- Section 5 : réutiliser fig_example ; avec protocole, X additionné 22 k ≥ X_big + même personne → fraudeur B G1→G2→G3, fraudeur A G2→G3. Variante G1/G1 (2 × 7 k) possible en 5.
- 2 déc. (suite) : exemple 4.4 à 8 comptes (F̂ 100 k, envoyé 71 k) : victime 4k G1, P2P 12k G1, fraudeur A 25k G2, mules 1-2 6k/4k G3 (c), mule 3 6k+6k G1/G1, fraudeur B 8k G1. Protocole (section 5) : fraudeur 33k et mule 3 12k ≥ X_big → G2 puis G3 (même personne).
- Section 5 (rappel) : mule 3 retire en euros dans la journée (π = 100 %) → avec protocole 12k ≥ X_big + comportement → G2, puis G3 par « même personne ». Fraudeur 25 % + 8 % = 33 %. Reprendre la même figure.

## 28. Faille du signal v (2 déc.)
- Code : v = 1 dès qu'un paiement vers la seed précède la première réception, quel que soit le montant (features.py l.116). Pas de plancher, pas de comparaison payé / reçu.
- Cas 1 : victime qui paie depuis ailleurs → v = 0 → fausse alerte (déjà dans 4.1 et 4.3 ; 10/46 fausses alertes, monde 45000).
- Cas 2 : fraudeur ou complice qui paie la seed (exprès, ou pour les frais de gas) → v = 1 → bloqué en G1. Non modélisé dans le simulateur.
- Protocole : v reste local (non partagé). X_V3 est additionné sur tous les comptes de la personne, y compris celui avec v = 1 → les autres comptes en profitent. La faille protège un compte, pas la personne.
- 4.1 : phrase proposée (« The signal can also be turned against the method… »). Section 5 : phrase « v stays local ». Section 8 : compromis avec les victimes d'un Ponzi ; variantes futures (paiement ≥ X_min ; payé ≥ une part du reçu) ; non testables sans changer une règle figée.
- Mesure possible sur données réelles (comptes de dépôt ayant payé la seed avant) : demande une requête BigQuery → seulement avec l'accord de l'utilisateur.
- 2 déc. : brouillon section 8 sur v dans sections/08_discussion_draft_v.tex.
- 2 déc. : la version de la section 4 collée par l'utilisateur (titres « Signals that link the account with other accounts », « The three blacklist grades », « The limits of a single exchange » ; FATF déplacé en fin de 4.1 ; tableau [H] avec colonne Origin ; EUR partout) est la version maître. Tous les month du .bib mis entre accolades.
- Section 5 : protocole décrit pour les paires en G1 (choix de l'utilisateur) ; le code regroupe tous les candidats (X > 0). Vérification de l'effet à faire plus tard (relancer 18000-18019 avec regroupement G1 seulement). Correspondance : document OU nom + date de naissance (union, transitive) ; p_doc 0,2 et p_second_key_match 0,95 posés à la main (sim.py l.56-57). 2.4 : remplacer « and nothing else » par « and nothing about who the others' customers are ».
- Section 8 : m (second seed) seulement local (par compte, code ms_count) ; pseudonyme par affaire = choix de vie privée ; travaux futurs : m entre exchanges calculé par l'autorité avec un pseudonyme global (coût : profil pseudonyme chez l'autorité). Non mesuré.
- 5.2 : POPRF (RFC 9497) avec la seed comme entrée publique → l'autorité connaît l'affaire de chaque évaluation : règles = seulement seeds de la liste, quota par exchange et par affaire, journal pour audit (notre règle, pas celle de la RFC). Tableau commun sans signature. Vérifier l'implémentation : le code ne simule pas l'OPRF (seulement le regroupement).
- 5.3 : code (detectors2._parts, vue V3) calcule aussi G1 avec les valeurs additionnées (Xv) ; le texte dit « G1 ne change pas » (design : seuls les comptes déjà G1 participent). Même vérification que le partage G1 seulement (à faire plus tard). P2P vendeur innocent sur deux plateformes peut déclencher ρ → section 8 (HANDOFF : « l'indice même personne de G3 peut être déclenché par un vendeur P2P innocent présent sur deux plateformes »).
- CORRECTION 2 déc. (autre session, results2/D/rules.pkl) : V1 et V3 viennent de la MÊME calibration, révision 2 (experiments3.py étape D, mondes 7000-7019), faite séparément par vue : V1 σ₂ 20 %, κ* 70 % ; V3 σ₂ 15 %, κ* 50 %. Zone robuste du 14 nov. (experiments17c.py) : seul σ₂ de V3 → 20 %. L'option B n'a choisi AUCUNE valeur (règle gardée). La note « Option B n'a recalibré que V3 » (section 22) est FAUSSE. Cohérent avec rules.json (rev2 V3 : 0,15 / 0,5 ; rev5 V3 : 0,2 / 0,5).

## 29. Section 6 : plan validé et vérifications (3 déc.)
- Plan : ouverture ; 6.1 monde ; 6.2 seed → exchanges ; 6.3 impliqués ; 6.4 innocents ; 6.5 tableau des statuts (dans le texte) + ce que le simulateur ne fait pas + renvoi 7.1 pour les 12 réglages ; phrase sur l'assistant IA (proposée par l'autre session).
- Ajouts : budget_cap="all" (sim.py l.147, cap_budget l.667 : une fraude n'envoie jamais plus que F ; HANDOFF l.64 : 83 % des fraudes payaient les innocents en plus, corrigé le 17 nov. avant le test final) ; p_self_busy = 0,5 (configs.py REAL, posé à la main ; balayage 0-100 % NON retrouvé dans ce dépôt) ; T6 = mêmes schémas T1-T5 en passant par un portefeuille collecteur (sim.py l.385-388) → remplacé par le réglage collecteur appliqué à tous les schémas (p_collector_range).
- Vérifié : plusieurs exchanges = T3 (comptes du fraudeur répartis), T5 et T7 (mules tirées au hasard parmi 5 exchanges, peuvent tomber dans le même) → 3/8. P2P de base : 2-10 acheteurs, 300-3 000 € × échelle, compte « ramp » (revente rapide) avec probabilité 0,5 (sim.py l.593-599). F : log-normale médiane 30 000 €, σ 1,2, bornée à 500 € - 2 M€ (sim.py l.520). 5 exchanges, 40 fraudes par monde, horizon 365 j (experiments26 BASE).
- RUSI « 60 % > 1 an » : noté le 25 nov. (section 15) mais pas retrouvé dans les fichiers ; configs.py cite RUSI sans % et FCA 2026 (47,1 % fermés la 1re année). Ne pas écrire 60 % sans relire le rapport.
- OPRF non simulé : écrire « the simulator links the accounts whose keys would give the same pseudonym, which is what the protocol computes ».
- Chainalysis 50 % : connu par la presse seulement (rapport non lu).
- 3 déc. : RUSI lu en entier (PDF fourni). p.7 imprimée : ~60 % des comptes de mules connus ont plus d'un an, ~20 % plus de cinq ans ; 28 % en 15 min, +25 % dans l'heure, moins de 15 % restent après 24 h. p.6 : données Lloyds 17 juin-11 août 2024. Date : juillet 2025. Le « 60 % » de la section 15 est donc VÉRIFIÉ (la remarque de la section 29 est levée).
- 6.1 : tailles d'un monde de référence (20 mondes, TEST3_CFG + alert + 365 j + budget all + paired, graines 18000-18019 tirées directement, pas forcément identiques aux mondes du test final) : comptes 1 754 en moyenne (1 238-2 228), événements 1,50 M (1,12-1,87 M ; surtout commerces/services), paiements des seeds 1 991, paires 1 771, impliquées 132, innocentes 1 558 (dont DUST la majorité), ACCOMPLICE 82. Script scratchpad/count_world.py. Site : webapi.new_world permet n_seeds, k, cex_share, p_collector, p_cluster_miss, p_framing, p_p2p, p_landlord, typologies, blacklist, split.
- 6.2 vérifié : timing alert (sim.py l.538-552 : délai et décalages d'une vraie seed ScamSniffer) ; collecteur +24-72 h ; trace perdue → argent reçu mais non tagué (features.py l.34-37), compté dans O(s) via add_lump ; handler_share 0,80-0,95 ; cex 0,5 (lump hors T9) ; cap_budget l.667. « 26 of 293 » : configs.py, experiments6.py (hors dépôt) — dire « examined for this purpose ».
- 6.3 vérifié dans sim.py : schémas (distribute l.382-470), tirage uniforme des schémas, mule_delay RUSI + queue ≤168 h, p_mule_crypto_exit 0,5 vers col{s}, nouveaux comptes de mules (ouverts 0-20 j avant, quiet_profile), self_delay BLTE ×U(0,8;1,25), sortie fraudeur 95 % : crypto own{s} 1 fois sur 5, sinon euros, p_self_busy 0,5 par compte, T7 cover attend ~48 h, T8 facilitateur partagé (3 par monde) sort tout toutes les 6 h, T9 400 €/mois 3-6 mois, ACCOMPLICE 0-3 (max(200, 1-4 % F)) + salaires p_salary 0,3, plus2 p_plus2 0,5.

## 30. Balayage des quatre hypothèses (autre session, 3 déc.) — pour 7.4
experiments31.py, results21/, mondes 46000-46019, réglage 1, paired, τ+90, règles rev5 gelées. Vérifications OK (budget, appariement : 800 fraudes et 2 568 comptes impliqués identiques ; témoin V1 identique pour p_doc et p_second_key_match).
Précision / trouvés (%) — G2 un exchange | G2 protocole | G3 protocole :
- référence : 94,5/25,2 | 94,5/37,5 | 98,7/28,7
- p_self_busy 0 : 94,4/26,9 | 95,2/40,5 | 99,6/30,6 ; 1 : 93,8/23,7 | 94,3/34,5 | 99,0/26,7
- p_doc 0 : = | 94,5/37,6 | 98,7/28,8 ; 0,5 : = | 94,5/37,6 | 98,7/28,7
- p_second_key_match 0,5 : = | 94,4/37,0 | 98,6/28,1 ; 0,8 : = | 94,5/37,4 | 98,7/28,5
- p_victim_pays_from_account 0,3 : 92,5/25,4 | 92,9/37,7 | 98,5/28,6 ; 1 : 96,1/25,2 | 96,0/37,5 | 98,9/28,7 (victimes signalées en G2 : 34 / 15 / 0)
- Premier seuil : 81-82 % / ~12 % partout. Écarts d'un ou deux points : bruit possible (20 mondes) ; intervalles dans les fichiers.
- 3 déc. : relecture de l'autre session appliquée à 6.1-6.3 (199 adresses, 10,5 j ; temps continu ; 3/4 des mouvements chez les clients ordinaires (vérifié : 75,5 % legit, 18,7 % service) ; clé nom+date 95 % par compte → ~90 % par paire ; fenêtre ×[1/24,7] pour mules, T2, T3 ; T7 hors courbe RUSI ; valeurs à la main déclarées ; Chainalysis = borne haute ; balayage destination commune sur 43000-43019 (stress.json, générateur corrigé, apparié)). Ancienne version : 06_simulation.before_review.tex.
- 6.2 : 86 % = Griffin & Mei v1 (fév. 2024, 4,3 Md$ sur >5 Md$, README l.84) ; nous citons la version du 12 sept. 2025 : vérifier le montant (4,3 ou 4,4) et le nombre de sauts avant d'écrire les chiffres (TODO dans le .tex).
- 6.4 vérifié (sim.py l.583-660) : remboursements BLTE (17 % = 22/129 ; nb médian 1, max 55 ; part médiane 0,11 % de F) ; Ponzi p_ponzi 0,15 (défaut Config), 3-8 victimes, paient 2-10 % F, reçoivent ×0,5-1,5 ; victime paie depuis son compte 0,7 ; P2P ramp = ramp existant OU 0,5 → ≈ 0,675 (pas « la moitié ») ; services 1-3 × 0,5-3 % F ; piégés 0,3 × 5-15 % F ; poussière 0,3 × 20-200 × 1-20 € ; appâts 0,2 × 1-3 × 100-300 €/mois ; propriétaire 0,2 × 500-1 500 €/mois (ramp forcé à faux) ; p_ramp 0,35 (sortie moyenne 6 h).
- 6.5 : tableau des statuts (5 M, 2 S, reste H). Colonne « Varied » : 7.1 = 12 réglages (taille F, part exchanges 30/86, P2P, activité ÷2 ×2) ; 7.4 = stress.json (destination commune 43000, size_p2p, F̂ 50/25 %, innocents), sweep_k et sweep_speed (thesis.json, 44000-44009, fenêtre de paiement et nombre de mules), experiments31 (4 hypothèses, 46000). Variante Tether : « 7 » (à préciser quand on écrira la section 7). user_transfers : ancien générateur, G2 93,9 contre 94,2.
- 6.5 corrigé : virements entre clients = réglage 11 du test final (results18/optionB_test.json : G2 84,7 → 82,7 % à τ+90 vs réglage 4 ; G3 99,1 → 98,2 % ; un seul flux aléatoire → part de bruit) ; « moins d'un point » = experiments22 (ancien générateur). Réglage 8 = montants des innocents proportionnels. 7.4 pour innocents = seulement cas plantés (experiments19). k et découpage : experiments28 (results19/sweeps.csv). F̂ : experiments25. Désaccord à régler : l'autre session dit destination commune sur ancien générateur ; stress.json meta = 43000-43019 paired et HANDOFF §3.8 dit points de rupture refaits sur générateur corrigé (43000).
- RÉGLÉ 3 déc. : le balayage de la destination commune dans stress.json vient de research/results/exp19_summary.csv (mondes 43000-43019, appariés, plafond de budget, relancé le 18 nov. ; tools/build_stress.py). La remarque « ancien générateur » est levée. L'ancienne version (15000, results20/) n'est pas utilisée.

## 31. Après la perte du dossier (3 déc.)
- Poussé : claude/peaceful-babbage-waj0ze (68d9470 onecex, 9b00c2e archive 15 nov., fc75853 dossier du chapitre). sweeps-rev2 poussée par l'autre session (ae085a3 : research/hypotheses4/, plan d'origine + résultats datés, experiments31.py autonome, test_paired étendu, mondes 46000-46019). Pas de fusion sans accord ; conflit attendu : liste des mondes de research/README.md (garder 45000 et 46000).
- Tests après archivage : test_paired OK, test_budget OK (5/5).
- 7.2 : préciser que les mondes 45000 n'utilisent que T1, T2, T4, T8, T9 ; donner aussi les tailles réelles : G2 V1 80,3 % / 21,1 % contre seuil 68,1 % / 8,6 % (onecex.json, single-real).
- 7.3 : argent couvert = value_recall 75,3 % (site_main.csv, table de fin d'année, cohérent avec le dénominateur des comptes trouvés) ; 26,1 % (V1) et 41,5 % (V3) dans results19/site_main.csv, mondes 18000-18019.

## 32. Section 7 commencée (3 déc.)
- Plan validé : 7.1 cadre + plateau (sec:bl-eval-protocol) ; 7.2 un exchange (sec:bl-eval-one) ; 7.3 plusieurs exchanges (sec:bl-eval-several) ; 7.4 points de rupture (sec:bl-eval-stress) ; 7.5 données réelles (sec:bl-real).
- Figure du plateau : figures/plateau/make_plateau.py (calibration_scan.csv, une règle par 5-uplet avec sigma_dom 0,1 et amount_route faux = 2 560 points). Plateau = 31 règles, TOUTES en « ou » (les 3 « et » de l'ancien décompte 34 n'existaient qu'avec une autre route de dominance). Délai : 24 h 27, 1 h 4. κ* 20-90 %, π* 30-90 %, σ₂ 15/20 % (28 sur 31).
- CORRECTION : « none does better on both counts » est FAUX : une règle (σ₂ 20 %, κ* 80 %, π* 50 %, 24 h, ou) fait mieux de 0,1 point (comptes trouvés) et 0,3 point (précision pire cas). Écrire « none does clearly better ».
- 4 déc. : figure du plateau : axe vertical = précision « complémentaire » (P2P non comptés), critère du plan de l'option B (dit dans la légende et sur l'axe) ; flèche « better » ajoutée. 31 règles (définition : notre famille de règles, sigma_dom 0,1, amount_route faux) ; l'autre session disait 34 = 31 « ou » + 3 « et » qui n'existent qu'avec une autre route de dominance.
- 7.2 écrite : onecex.json single-ref / single-real ; intervalles = precision_ci [2,5 %, 97,5 %] ; real : 47/77 fausses alertes G2 = P2P ; précision sans P2P 91,25 % ; G3 canaux single-ref : destination commune 365, seconde seed 119.
- 4 déc. : plateau = 31 (même forme que notre règle) ; les 3 « et » n'apparaissent qu'avec sigma_dom 0,5 ou 1,01 (route de dominance) ; avec sigma_dom 0,1 ils tombent à 72-76 % de précision pire cas → note de bas de page. 12 réglages vérifiés dans experiments26.SETTINGS et listés en 7.1 (7 = p2p_volume 0,10, pas « avec/sans P2P »).
- 4 déc. : note du plateau corrigée (les 3 « et » AFFAIBLISSENT ou RETIRENT la route de dominance, sigma_dom 0,5 ou 1,01 ; 5 lignes, 3 combinaisons, κ* 5 %, fenêtre 168/336 h). Dénominateur des comptes trouvés = paires impliquées avec au moins un paiement tracé (n_traced, experiments26 l.62).
- 7.2 : deux derniers paragraphes retirés à la demande ; tailles réelles résumées en une phrase ; la transition 44,3 % / 26,1 % (demandée par l'autre session) va au début de 7.3.
- 7.3 écrite : site_main.csv (results19, setting 1) ; site_by_role, site_by_pattern (T3 64,0 vs 14,2 ; T7 4,8 ; T9 0) ; site_curve (16,3/22,8/34,9/41,5 ; précision 95,1-95,3) ; FA V3 G2 = 51 : piégés 24, victimes 13, P2P 12, propriétaire 1, commerce 1 (fpr × effectifs) ; optionB_test.json tau+90 pour les 12 réglages ; G3 réglage 1 = 99,8 % (optionB_test) / 99,75 % (site_main).
- 4 déc. : 7.4 « Breaking points » écrite. Figure fig_stress (figures/eval/make_stress_fig.py, lit stress.json 43000,
  sweeps.csv 44000, hypotheses4.json 46000, fhat.json 47000, optionB_test.json réglages 1 et 4 pour la taille).
  F̂ relancé (experiments25 perdu) : research/fhat/ (plan écrit avant, mondes 47000-47019) : V3 G2 95,0/39,6 → 94,3/40,0
  à F/4 (et non « 0,2 point au plus »). Ligne « taille » : test final (95,3/41,5 → 84,7/15,8) et non sample_fixed de
  stress.json, qui n'a pas de P2P (v = 0) ; 90,6 % cité comme « sans P2P ». Libellés de section dans l'intro
  (sec:bl-exp, sec:bl-stress) à aligner sur sec:bl-eval / sec:bl-eval-stress.
