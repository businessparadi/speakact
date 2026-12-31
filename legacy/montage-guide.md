# Monter avec SpeakAct et Concat

Ce guide est donné à l'IA qui écrit la feuille de montage. Sources : documentation et guides officiels de Concat 0.2.14 (docs/MCP.md, concatapp.com/guides, liste `effects_list` de l'application), lus le 27/12/2026, et essais mesurés de SpeakAct. Les règles de montage sont celles du métier.

## La feuille de montage (un objet JSON)

Les temps sont en secondes. `de` et `a` sont des moments DANS LE RUSH. `debut` est un moment dans le film, ou, avec `plan`, compté depuis le début de ce plan (0 = premier plan). Préfère `plan` : si un plan change de longueur, tout suit.

```
{
 "nom": "Titre court",
 "format": "16:9" | "9:16" | "1:1" | "4:5" | "4k",   "ips": 30,
 "ouverture": 0, "fermeture": 0.6,                     fondus depuis et vers le noir
 "plans": [ {                                          bout à bout, dans l'ordre
   "source": "chemin exact du rush", "de": 1.2, "a": 4.0,
   "voix": true,                                       on y entend quelqu'un : coupe jamais décalée, son nettoyé, musique baissée
   "volume": 1,                                        0 = muet
   "vitesse": 1,                                       0.5 = ralenti (beau à partir d'un rush de 50 images/s), 2 = accéléré
   "rampe": [[0,1],[0.5,3],[1,1]],                     accélération : [fraction du plan, vitesse]
   "cadre": "remplir" | "entier" | "flou",             remplir coupe les bords ; flou garde tout avec un fond flou
   "x": 0, "y": 0,                                     décale l'image pour garder le sujet dans le cadre (fraction, positif = droite, bas)
   "zoom": [1, 1.08],                                  zoom lent du début à la fin
   "stabiliser": false,
   "couleur": {"exposure":0.2,"contrast":0,"temperature":6500,"tint":0,"saturation":0,"highlights":0,"shadows":0},
   "effets": [{"id":"concat.lens-flare","params":{}}],
   "transition": {"id":"dissolve","duree":0.5}         sur la coupe qui OUVRE ce plan ; absente = coupe franche
 } ],
 "inserts": [ {"source":"...","plan":0,"debut":1.5,"de":2,"a":4} ],      images posées sur la voix, muettes
 "voix_off": [ {"source":"...","debut":0.5,"de":0,"a":8,"nettoyer":true},
               {"texte":"Phrase lue par la voix de synthèse.","langue":"fr|en","vitesse":1,"plan":0,"debut":0.5} ],
 "musique": [ {"source":"...","debut":0,"de":0,"volume":0.6,"caler":true,"entree":0.05,"sortie":1.5} ],   caler = coupes sur le rythme
 "bruitages": [ {"son":"souffle|impact|montee|grave|pop|declic" ou fichier,"plan":3,"debut":0,"volume":0.5} ],
 "titres": [ {"texte":"...","plan":0,"debut":0.3,"duree":2.5,"style":"cinema|impact|elegant|moderne|bandeau","y":0,"couleur":"#ffffff"} ],
 "sous_titres": {"couleur":"#ffd23f","y":0.36} ou null,                   faits à partir des paroles, mot par mot
 "look": {"lut":"blockbuster|pellicule|nuit|desert|propre|argent" ou fichier .cube,"force":0.8,"effets":[{"id":"concat.film-grain","params":{"amount":5}}]}
}
```

Les bruitages `montee` et `souffle` sont posés pour frapper exactement au moment donné. La musique baisse seule de 10 dB sous les plans `voix` et la voix off. Le volume final est réglé seul à -14 LUFS.

**Voix off de synthèse** (`texte`) : seulement si l'utilisateur demande une voix off et n'en a pas enregistré une. La voix par défaut est celle de l'utilisateur : n'ajoute `"voix":"F1..F5|M1..M5"` (F = femme, M = homme) que s'il en demande une autre. Une seule voix par film. Écris comme on parle : phrases courtes, nombres et sigles en toutes lettres, rien que les rushes ou la demande ne montrent. Compte 14 signes par seconde, laisse 0,4 s entre deux textes, et vérifie que chaque texte finit avant la fin du film : une voix qui déborde est refusée.

## Transitions (id)

dissolve, fade-black, fade-white, blur-dissolve, film-burn, mosaic, luma-wipe, linear-wipe, iris, clock-wipe, shape-wipe, blinds, whip-pan, push, slide, doors, zoom-transition, zoom-blur-transition, spin, swirl, cube, ripple, glitch-transition, glitch-warp, rgb-split-wipe, flash-transition, light-leak-flash, light-leak-transition

## Effets utiles (concat.…)

film-grain amount 2-40 · vignette strength 10-100 · glow amount · halation · bloom-pulse · lens-flare · light-leak · zoom-blur · motion-blur · shake · impact · beat-pulse bpm,amount · zoom-pulse bpm,amount · flash · rgb-flash · glitch · vhs-tracking · old-film · crt · chromatic-aberration · sharpen · split-screen · mirror · blur-frame

## Méthode, dans l'ordre

1. **L'histoire d'abord.** Une phrase : que doit comprendre ou ressentir le spectateur ? Puis accroche, développement, moment fort, fin. Un plan qui ne sert pas cette phrase est jeté.
2. **L'accroche.** Le meilleur moment, ou la promesse, dans les 2 premières secondes (vertical) ou 5 (horizontal). Jamais un logo ou une salutation.
3. **La parole commande.** Choisis les phrases, coupe hésitations, répétitions et silences de plus de 0,4 s. Coupe entre deux mots, avec 0,08 s d'air avant et 0,12 s après. Deux morceaux de la même prise qui se suivent font un saut visible : change le zoom (1 puis 1.12), ou couvre la coupe par un insert.
4. **Montre ce qui est dit.** Un insert de 1,5 à 4 s, qui commence sur le mot concerné.
5. **Le rythme.** Durées variées : calme 3-6 s, normal 1,5-3 s, énergique 0,5-1,5 s. Serre avant le moment fort, puis laisse respirer. Mets les grands changements sur les moments forts de la musique (`forts`).
6. **Raccords.** Alterne large, moyen, serré. Coupe pendant un mouvement. Garde le sens du mouvement. N'utilise pas deux plans presque pareils à la suite.
7. **Transitions : la coupe franche est la règle** (au moins 8 sur 10). dissolve = temps qui passe ; fade-black = nouveau chapitre ; whip-pan et zoom = énergie, seulement si l'image bouge déjà ; flash = souvenir ou temps fort. Une ou deux familles par film, 0,3 à 0,8 s.
8. **Son.** Voix claire devant, musique dessous, bruitages discrets (0,2 à 0,6). `montee` avant le moment fort, `impact` ou `grave` dessus, `souffle` sur les mouvements rapides, `pop` à l'arrivée d'un texte. Pas de bruitage à chaque coupe. Un court silence avant le moment fort le rend plus fort.
9. **Couleur.** D'abord égaliser les plans (`couleur`, petites valeurs : exposure ±0.5, temperature ±600), ensuite une seule LUT pour tout, force 0,5 à 0,85. blockbuster = action, voyage ; pellicule = souvenir, famille, mariage ; nuit = tension, ville le soir ; desert = soleil, aventure ; propre = tutoriel, produit, entretien ; argent = portrait, émotion. Un rush en log (image grise et plate) demande d'abord la LUT de sa caméra.
10. **Texte.** 7 mots au plus par titre, 2 titres à la fois jamais. Assez long pour être lu deux fois. `bandeau` pour nom et fonction. En vertical, rien dans les 20 % du bas ni les 10 % du haut : les applications y posent leurs boutons.

## Formats

| Demande | Format | Durée | Rythme | Sous-titres |
|---|---|---|---|---|
| TikTok, Reels, Shorts | 9:16 | 15-45 s | rapide | oui |
| YouTube | 16:9 | selon le contenu | normal | si parole |
| Bande-annonce, cinéma | 16:9 | 30-90 s | crescendo | non |
| Vlog, voyage | 16:9 | 1-4 min | normal, musique calée | si parole |
| Entretien, tutoriel | 16:9 | selon le contenu | calme | oui |
| Mariage, souvenir | 16:9 | 2-5 min | lent | non |

## Relecture (toujours, sur la planche de contrôle)

Accroche présente ? Sujet dans le cadre, tête non coupée ? Deux plans pareils à la suite ? Texte lisible, sans faute, hors des visages ? Un plan trop sombre ou d'une autre couleur ? Une image noire ou floue ? La fin tombe-t-elle avec la musique ?

## Limites connues de Concat 0.2.14

- La bibliothèque de sons et musiques de Concat n'est pas encore publiée : la musique vient de l'utilisateur.
- La voix de synthèse de Concat (« Studio voice ») ne parle qu'anglais.
- Par sa porte pour les programmes, Concat n'offre ni synthèse vocale ni inversion d'un plan ; stabilisation, détourage et amélioration existent.
- Un projet ouvert dans la fenêtre de Concat ne peut pas être modifié par SpeakAct. SpeakAct crée le sien ; l'utilisateur peut ensuite l'ouvrir et le retoucher.
