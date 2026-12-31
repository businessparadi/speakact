# 02. Étude des cinq vidéos

Les cinq vidéos ont été téléchargées et étudiées image par image, avec transcription locale du son. Les paroles viennent d'une reconnaissance automatique : quelques mots peuvent être faux. Les fichiers sont dans `docs/sources/videos/` et ne doivent pas être publiés (ils appartiennent à leurs auteurs).

## V1. Contrôler un direct (53 s)
| Temps | Ce qui se passe |
|---|---|
| 0:00 à 0:11 | « Okay Skydive, I'm about to run into Clix's bedroom. Can you please pull up Clix's Twitch stream, max the volume and full screen it for my chat. I'm leaving. » |
| 0:16 | Premier geste visible : nouvel onglet. **Environ 5 s de délai** |
| 0:21 | La vidéo Twitch s'affiche |
| 0:31 | Le volume affiche 100 % ; plein écran vers 0:33 |
| 0:36 | « Now remove my camera from OBS! » La caméra disparaît vers 0:41 |
| 0:42 | « Put my camera back on! » Elle revient vers 0:45 |

- Trois consignes dans une phrase, faites dans l'ordre, l'utilisateur ayant quitté le bureau.
- OBS est piloté **sans quitter le plein écran**. Je ne vois pas comment (raccourci ou autre fenêtre).
- Aucune réponse parlée entendue. Pas de coupure évidente dans l'action.

## V2. Maison Minecraft (28 s)
- La consigne d'origine n'est pas dans l'extrait. L'étiquette sous l'icône dit **« Build a house »**, puis « Listening ».
- Sol à 0:02,5, murs à 0:05,5, porte et fenêtres de 0:07 à 0:09, maison finie ensuite.
- **Les blocs apparaissent par dizaines d'un coup.** Cela ressemble à des commandes de construction Minecraft (`/fill`), pas à des clics. C'est ma déduction, le texte tapé est illisible.
- Leçon : la bonne méthode n'est pas toujours la souris.

## V3. Assistant à tout faire (1 min 50)
| Temps | Paroles | Action | Réponse |
|---|---|---|---|
| 0:00 | « Jarvis, open Marvel Rivals! » | Menu Démarrer à 0:02, recherche, jeu lancé à 0:04 | aucune |
| 0:06 | « Am I gonna get banned? » | Cherche les règles, surligne la phrase utile, ouvre la page officielle | « Possibly — I'll check the rules » (texte) |
| 0:12 | « Close out Marvel Rivals! Get on Unfair Mario right now and play a level like a speedrunner! » | Trouve le jeu, joue, **meurt au moins 2 fois** | aucune |
| 0:28 | « Look up everything you need to know about this level » | Cherche et regarde une solution sur YouTube | « Yes — watching the route » |
| 0:44 | | Rejoue et va plus loin. La fin du niveau n'est pas montrée | |
| 0:48 | « Open up Paint, draw Silky, YourRAGE and Max » | Cherche des photos, dessine et colorie trois portraits | « Checked references… », puis « Thanks! » |
| 1:12 | « I wanna talk to you with your voice, use a website » | Ouvre Google Traduction, tape sa réponse, clique sur le haut-parleur | la voix de Google |

- **Il répond par 1 à 6 mots écrits**, dans une pastille noire.
- Montage serré : plusieurs coupures, le dessin est accéléré. Les délais ne sont pas tous fiables.

## V4. Coque de téléphone (36 s)
- « Can you create me a phone case for my iPhone 18 Pro Max and print it in black. »
- Plans de l'appareil, logiciel de CAO, modèle 3D, puis logiciel d'impression.
- **Vidéo très coupée ou accélérée.** Le résultat imprimé n'est pas montré. La dernière image est l'écran de l'imprimante.

## V5. Jarvis trouve un lieu sur une carte (1 min 16)

**Confirmé : c'est un duel GeoGuessr**, manche 2, à Manille.

| Temps | Paroles | Ce qui se passe |
|---|---|---|
| 0:00 | « Jarvis, we need you to be more precise. Find the exact town, figure out the road. » | Fin de la manche 1 : 207 miles d'erreur |
| 0:07 | « Look at the signs, zoom in, figure out the exact street you're on and pinpoint on the map » | La manche 2 commence ; il avance dans la rue vers un panneau |
| 0:13 | | Il tourne la vue vers un bâtiment et ses inscriptions |
| 0:16 | | Carte du monde, puis Asie, Philippines, Manille : **6 s** |
| 0:24 | « Take your time, Jarvis. When you think you have it, lock it in. » | Il compare les quartiers du port |
| 0:38 | « They need to be identical! » | Il longe la route du port, puis la rivière |
| 0:48 | | Il valide |
| 1:03 | « Exact street! » | **Le jeu affiche 893 yards, soit 817 m, et 4 998 points** |

- **Ce n'est pas la rue exacte**, malgré les cris. C'est un quartier juste, à 817 m, en environ 40 s.
- Il pointe avec le vrai curseur, zoome avec la molette et pose le repère. Aucune réponse visible à l'écran.
- **Interdit en duel.** Les [règles de GeoGuessr](https://www.geoguessr.com/community-rules) défendent d'« use Google, external maps, AI or other outside assistance to solve live rounds », avec bannissement possible. SpeakAct doit donc refuser les duels et proposer Google Maps, tes photos de paysages ou un entraînement permis.

## L'icône (image `ssp` et V2)
- Une pastille ronde à bord ondulé, bleu clair vers bleu vif, contour blanc, flèche de curseur au centre.
- Environ 60 px, en haut au centre, avec dessous une pastille : **la tâche en trois mots et un bouton stop**.
- Elle marche car elle est petite, contrastée sur tout fond, et dit toujours quoi et comment arrêter.

## Tableau des capacités

Difficulté : ● facile, ●● moyenne, ●●● dure.

| Capacité | Vidéo | SpeakAct aujourd'hui | Ce qui manque | Diff. | Test |
|---|---|---|---|---|---|
| Ouvrir une application | V3 0:00 | En partie | Voie réflexe | ● | 10 applications, moins de 1,5 s |
| Fermer une application | V3 0:12 | **Non**, échec réel | Fermeture de la bonne fenêtre | ● | 10 fermetures sur 10 |
| Plusieurs consignes en une phrase | V1 0:00 | En partie | Découpage et contrôle de chaque étape | ●● | « Ouvre X, monte le son, plein écran » |
| Volume et plein écran | V1 0:31 | Non fiable | Commandes système | ● | Volume lu = 100 % |
| Piloter une application cachée | V1 0:36 | Non | Raccourcis ou API par application (OBS) | ●● | Caméra masquée puis remise |
| Continuer sans l'utilisateur | V1 | En partie | Vérification | ●● | Tâche de 5 étapes sans toucher |
| Correction en pleine action | V3, V5 | En partie | Garder le plan en cours | ●● | « Non, l'autre » appliqué en 2 s |
| Rechercher et montrer la phrase utile | V3 0:06 | Non testé | Lecture de page, surlignage | ●● | 5 questions, source montrée |
| Répondre en peu de mots écrits | V3 | Non | Style court, pastille | ● | 10 mots au plus |
| Répondre à voix haute | V3 1:20 | Non | Voix de Windows, locale et gratuite | ● | Dit « fini » ; ne s'entend pas lui-même |
| Étiquette de tâche et stop | V2 | Non | Nouvelle icône | ● | Visible dans chaque état |
| Jeu lent | V2, V3 | Non | Boucle de jeu | ●● | 2048, échecs contre le PC |
| Jeu de plateforme rapide | V3 0:18 | Non | Réaction trop lente. **Version proche : raccourcis vocaux « saute », « droite » joués localement** | ●●● | Niveau 1, taux affiché |
| Apprendre puis réessayer | V3 0:28 | Non | Mémoire du plan | ●●● | Deuxième essai meilleur |
| Construire dans Minecraft | V2 | Non | Commandes, monde personnel | ●● | Petite maison en solo |
| Dessiner dans Paint | V3 0:48 | En partie | Suite de traits, couleurs | ●● | Personnage simple reconnaissable |
| Créer un objet 3D | V4 | Non | Longue tâche. **Version proche : modèle paramétré par script, dans un logiciel gratuit** | ●●● | Coque aux bonnes cotes |
| Lancer une impression | V4 | Non | **Version proche : prépare tout, tu appuies** | ●● | Fichier prêt, accord demandé |
| **Lire les indices d'un lieu** | **V5 0:07** | Non testé | Consigne et zoom | ●● | 20 lieux connus |
| **Zoomer jusqu'au point sur une carte** | **V5 0:16** | Non | Pointage juste, molette contrôlée | ●● | Erreur en mètres |
| **Placer le repère** | **V5 0:48** | Non | Recherche de l'adresse en plus de la vue | ●●● | Médiane des 20 lieux |
