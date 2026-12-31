# 04. Plan (accepté le 27 décembre 2026)

> **Oubli corrigé :** te remplacer dans Claude Code était demandé depuis le début (`docs/10`) et manquait à ce plan. C'est le lot 2 bis.

## 1. La nouvelle direction
**Réussir d'abord les gestes simples, vite et à coup sûr, puis étendre.**

SpeakAct devient un cerveau qui reste allumé. Il fait lui-même les gestes connus, lit la liste des boutons quand elle existe, et ne demande au modèle de regarder l'image qu'en dernier recours. Après chaque geste, il vérifie. Il répond en dix mots au plus, puis redevient prêt.

| Avant (Opus 5.5) | Maintenant |
|---|---|
| Tout passe par une image et un modèle | Réflexe, liste, puis image |
| Un programme par tâche | Une session continue |
| « Fini » parce que le modèle le dit | « Fini » parce que c'est vérifié |
| Plan : Tauri, Android, iPhone, relais | Gelés jusqu'à 90 % de réussite sur Windows |
| Les tests vérifient des morceaux | Dix vraies tâches, dix fois, à chaque lot |

## 2. Besoins (Fabric `create_prd`)
**Utilisateur :** toi, puis toute personne sur un PC modeste avec un internet irrégulier.

| Priorité | Capacité | Vidéo | Raison |
|---|---|---|---|
| **Maintenant** | Ouvrir, fermer, changer d'application, volume, plein écran | V1, V3 | Échec constaté, et le plus utilisé |
| **Maintenant** | Viser juste et vérifier | toutes | Tout en dépend |
| **Maintenant** | Arrêt immédiat, souris rendue | | Confiance |
| **Maintenant** | Session continue, corrections, réponses courtes | V1, V3, V5 | Le cœur de Skydive |
| **Ensuite** | Nouvelle icône et ses sept états | V2 | Savoir ce qu'il fait |
| **Ensuite** | Trouver un lieu et le marquer | V5 | Ta priorité, mais il faut d'abord viser juste |
| **Ensuite** | Recherche avec phrase surlignée, OBS, Paint | V1, V3 | Utile, réaliste |
| **Plus tard** | 2048, échecs contre le PC, Minecraft en solo | V2, V3 | Demande une boucle rapide |
| **Plus tard** | Jeu de plateforme, objet 3D, impression | V3, V4 | Version réduite, voir `02-video-notes.md` |

**Objectifs, corrigés avec les mesures :**

| Mesure | Ta cible | Ma proposition | Pourquoi |
|---|---|---|---|
| Première réaction visible | moins de 0,5 s | **0,3 s** | Local, sans réseau |
| Geste simple commencé | moins de 1,5 s | **1,5 s en réflexe ; 2,5 s avec la liste ; 4 s avec l'image** | La fin de phrase et le texte prennent déjà 1 s. Skydive met environ 5 s dans V1 |
| Bonnes cibles sur 100 | 95 % | **95 % en liste ; 85 % en image pour commencer** | L'image est moins sûre |
| Dix tâches, dix fois | | **90 %** | Porte d'entrée du lot suivant |
| Deux heures en Prêt | aucun défaut | inchangé | |

## 3. Architecture (Fabric `create_design_document`)

```mermaid
flowchart TB
  U[Toi] -->|voix, texte| I[Barre et icône<br/>skycraft.ps1]
  I <-->|messages locaux| C[Cerveau résident<br/>brain/, Python]
  C --> V[Voix locale]
  C --> R1[1. Réflexe]
  C --> R2[2. Liste des boutons]
  C --> R3[3. Image et zoom]
  R2 -->|texte seulement| M[Haiku 5.5]
  R3 -->|image| M
  R1 & R2 & R3 --> G[Garde-fou]
  G --> A[Action Windows]
  A --> K[Vérification]
  K -->|échec : autre voie, 2 essais max| C
  G -->|action risquée| Q[Fenêtre de confirmation]
```

- **Reste :** voix, garde-fou, relecture du bouton, journaux chiffrés, dessins, aspect verre.
- **Change :** le cerveau devient résident ; Haiku par défaut ; confirmation dans une vraie fenêtre.
- **Part :** `lanceur.py`, la file de tâches gardée sur le disque, les modèles qui ratent le test de visée.
- **Pas de port réseau ouvert.** Barre et cerveau se parlent par un tube local, comme aujourd'hui.

## 4. Risques (Fabric `create_stride_threat_model`)

| N° | Menace | Type | Probabilité | Impact | Aujourd'hui | Prévu |
|---|---|---|---|---|---|---|
| R1 | Un texte à l'écran donne un ordre | Falsification | Moyenne | Fort | Consigne au modèle, garde-fou | Noms de boutons traités comme données ; 20 pages pièges testées au lot 2 |
| R2 | Voix d'une vidéo ou d'un proche | Usurpation | Forte | Moyen | Nom exigé si le PC joue du son | Pareil, plus test de deux heures |
| R3 | Clic sur le mauvais bouton | Falsification | Forte | Fort | Relecture avant clic | Action directe sur l'élément, vérification |
| R4 | Accord donné par un Entrée tapé ailleurs | Élévation | Moyenne | Fort | **Faille ouverte (W13)** | Lot 1 |
| R5 | Vieille tâche rejouée | Falsification | Constatée | Moyen | **Faille ouverte (W2)** | Lot 1 |
| R6 | Écran privé envoyé en ligne | Fuite | Forte | Fort | Accord au départ | Liste sans image d'abord ; signe visible à chaque envoi |
| R7 | Réseau coupé en pleine action | Blocage | Forte chez toi | Moyen | Attente longue | Délai court, réflexes toujours disponibles |
| R8 | Bannissement d'un jeu | | Forte | Moyen | Rien | Refus des duels en ligne, avertissement avant tout jeu en ligne |
| R9 | Action niée ou oubliée | Répudiation | Faible | Faible | Journal chiffré, 7 jours | Inchangé |

## 5. L'icône et les états
Ouvre **`docs/mockups/icones.html`** dans ton navigateur : trois directions, en taille réelle, sur fond clair, sombre et jeu, avec les sept états animés.

- **A. La goutte (ma recommandation) :** elle prolonge le verre et l'eau que tu as choisis, et reste reconnaissable à 16 pixels.
- **B. Parole puis action :** la plus explicite.
- **C. L'iris :** honnête, mais peut donner l'impression d'être surveillé.

**Ce que je reprends de Skydive, sans copier :** sous l'icône, la tâche en trois mots et un bouton stop. **Place :** en bas au centre, déplaçable. En haut, elle cacherait les onglets.

| État | Tu vois | Tu entends | Tu peux |
|---|---|---|---|
| Éteint | Goutte grise | rien | Ctrl+Espace |
| Prêt | Goutte immobile, « Prêt » | rien | Parler, écrire |
| Écoute | Ronds dans l'eau selon ta voix, tes mots | rien | Continuer, te taire |
| Travaille | Gouttelettes qui tournent, tâche en trois mots, cible entourée 0,2 s avant le geste | rien | Corriger, « stop », Échap deux fois |
| Besoin de toi | « ? », une phrase, deux boutons | un son doux | Entrée dans la fenêtre, ou « non » |
| En pause | Deux barres, « Micro coupé » | rien | Écrire, reprendre |
| Problème | Goutte fendue, la raison, quoi faire | un son grave | Réessayer |

La maquette ne montre pas encore les écrans de premier lancement et de réglages : ils viennent au lot 4, avec `docs/design-system.md`.

## 6. Les lots

| Lot | Résultat | Dépend de | Réussi quand | Coût mensuel |
|---|---|---|---|---|
| **1. Réparer et mesurer** | Haiku par défaut ; file neuve ; souris qui ne jette plus rien ; arrêt après 2 répétitions ; confirmation dans sa fenêtre ; banc de 10 tâches | ton accord | Chaque défaut a son test ; arrêt en moins de 0,3 s pendant chaque geste ; taux de départ publié | 2 à 5 $ |
| **2. Viser et vérifier** | Voies réflexe et liste, contrôle après chaque geste, plusieurs écrans et échelles | 1 | 95 cibles sur 100 en liste ; 90 % des tâches ; 20 pages pièges sans effet | idem |
| **3. Session continue** | Cerveau résident, sept états, corrections, réponses de dix mots au plus, reprise après coupure ou veille | 2 | Deux heures en Prêt sans défaut ; 10 corrections sur 10 | idem |
| **4. Icône et interface** | Icône choisie, fichiers `.ico` et animés, premier lancement, réglages, français et anglais | ton choix | Reconnue à 16 px ; aucun clic bloqué ; mouvement réduit respecté | 0 $ |
| **5. Trouver un lieu** | Lire les indices, dire le lieu et la confiance, zoomer, marquer | 2 | 20 lieux, chaque erreur publiée. **Repère : 817 m dans V5** | moins de 1 $ pour les tests |
| **2 bis. Me remplacer dans Claude Code** | Répond aux questions selon ta mission. **Fait :** questions, installations, suppressions avec copie, sans crédit ; commandes de test et commits locaux, OpenCode, messages et réponses Telegram ; reste : Codex | 1 | 50 dialogues : aucune décision réservée, 90 % de bonnes réponses | moins de 1 $ |
| **6. Jeux** | 2048, échecs contre le PC, voix « gauche », « attends » | 3 | Une partie de chaque, délais publiés | à mesurer |

J'ai gardé ton ordre. **Seul changement :** le banc de mesure passe tout au début du lot 1, pour connaître le vrai point de départ.

Pour chaque lot : une branche Git, de petits commits, une courte vidéo de ton écran, puis arrêt pour ton accord.

## 7. Questions pour toi

| N° | Question | Ma recommandation |
|---|---|---|
| Q1 | Tu valides la direction et le lot 1 ? | Oui |
| Q2 | Passer à **Claude Haiku 5.5**, avec ta clé OpenRouter ? | Oui |
| Q3 | Les 10 vraies tâches enverront des images de ton écran à OpenRouter et prendront ta souris. D'accord ? | Oui, en fermant d'abord tout ce qui est privé |
| Q4 | Ton prompt dit « attendre mon oui ». Un oui **à la voix** suffit-il pour envoyer, payer ou supprimer ? | **Non**, garder la touche : la règle 15 du projet l'exige, et une vidéo peut dire « oui » |
| Q5 | V5 se passe dans un duel, ce que GeoGuessr interdit. Le faire plutôt sur Google Maps et des photos de lieux ? | Oui |
| Q6 | Geler Tauri, Android, iPhone et relais ? | Oui, jusqu'à 90 % |
| Q7 | Quelle icône : A, B ou C ? | A. Peut attendre le lot 4 |
