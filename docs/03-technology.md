# 03. Choix technologiques (26 décembre 2026)

## Ton PC
Intel i7-12700H, 15,7 Go de mémoire (souvent moins de 2 Go libres), RTX 3050 avec 4 Go. Écran 1680x1050. Rust n'est pas installé. Connexion internet très irrégulière : 0,5 à 2,3 s pour seulement joindre OpenRouter pendant une panne le 26 décembre.

## Ce que j'ai mesuré
Le même faux bureau, 12 consignes en français, une réponse attendue par consigne. Aucune image de ton écran n'a été envoyée. Coût total : environ 3 centimes de dollar.

| Modèle | Avec l'image | Délai médian | Avec la liste des boutons | Délai médian | Coût par appel (liste / image) |
|---|---|---|---|---|---|
| **Claude Haiku 5.5** | **11/12** | **2,0 s** | **11/12** | **0,8 s** | 0,00004 $ / 0,00015 $ |
| GPT-6 Luna | 14/14 réponses reçues, test incomplet | non fiable (réseau) | 11/12 | 1,8 s | 0,00005 $ / 0,00019 $ |
| Gemini 3.1 Flash Lite | 12/12 après conversion de grille | non fiable (réseau) | 11/12 | 1,9 s | 0,00007 $ / 0,00030 $ |
| DeepSeek V4.1 Flash (actuel) | **4/11, puis 0/12** | non fiable (réseau) | 10/12 | 1,9 s | 0,00002 $ / 0,00006 $ |

**Limites à connaître :**
- Le premier passage utilisait un dessin aux icônes incomplètes. Le 0/12 de DeepSeek vient de là.
- Ce sont 12 visées, **pas dix tâches complètes**. Les dix vraies tâches exigent ton écran et ton accord : elles ouvrent le lot 1.
- L'erreur commune en mode liste (l'onglet « notes.txt ») vient de ma liste, qui ne disait pas à quel onglet appartient chaque croix. La vraie liste devra le dire.
- Mesure indépendante du moteur Freefall : Haiku 5.5 réussit 87 % de 30 tâches simulées et 100 % des contrôles de sécurité ; Gemini 3.1 Flash Lite, 67 % et 67 %.

**La liste des boutons de Windows**, sans aucun modèle : Chrome, 76 éléments en 95 ms ; Explorateur, 105 en 169 ms ; tous nommés. Mais Cursor (3 éléments) et Obsidian (0) ne donnent presque rien.

## Les quatre choix

### 1. Voix
| Option | Délai | Coût pour 1 h par jour | Vie privée | Avis |
|---|---|---|---|---|
| **Parakeet v3, local (actuel)** | 0,2 à 0,45 s | 0 $ | Rien ne sort | **Garder** |
| Gemini Live | non mesuré | environ 13 à 18 $ par mois, d'après des sites tiers | Voix et écran envoyés en continu | Plus tard, en option |
| OpenAI Realtime 2.1 | non mesuré | nettement plus cher : 32 $ par million de jetons audio reçus | Idem | Non |

Les pages de prix officielles de Google et d'OpenAI n'ont pas pu être ouvertes. Ces deux montants sont à revérifier avant toute décision.

**Pour savoir quand tu lui parles :**

| Méthode | Pour | Contre |
|---|---|---|
| Mot d'appel spécialisé | Très léger | Porcupine a fermé son offre gratuite ; les modèles tout faits d'openWakeWord sont non commerciaux |
| Bouton maintenu | Aucune erreur | Une main occupée |
| **Détection de voix, puis le nom « SpeakAct » lu dans le texte** | Déjà en place, gratuit | Un peu plus de calcul |

**Par défaut :** Ctrl+Espace ouvre la session. Pendant la session, une phrase qui ressemble à un ordre suffit. Le nom est exigé quand le PC joue du son ou après 25 s de silence.

### 2. Comprendre l'écran
**Claude Haiku 5.5** : 0,10 $ par million de jetons en entrée et 0,50 $ en sortie ([prix officiels](https://platform.claude.com/docs/en/about-claude/pricing)). Il gère [le contrôle d'ordinateur et le zoom](https://platform.claude.com/docs/en/agents-and-tools/tool-use/computer-use-tool). GPT-6 Luna en secours, avec la même clé OpenRouter. Sonnet 5.6 (2 $ et 10 $) seulement pour les lieux et les longues tâches, si les tests montrent un vrai gain.

### 3. Viser
Trois voies, dans cet ordre :
1. **Réflexe** : aucune IA. Ouvrir, fermer, changer de fenêtre, défiler, volume, raccourcis.
2. **Liste** : les boutons lus par Windows, le modèle choisit un numéro. Aucune image envoyée.
3. **Image** : pour les jeux, les cartes et les applications muettes, avec zoom sur les petites cibles.

Un petit modèle de visée local a été envisagé. Des modèles de 0,5 à 2 milliards de paramètres existent, mais les scores publiés viennent de leurs auteurs et ta mémoire est déjà pleine. À revoir plus tard.

### 4. Agir sur Windows
Garder l'envoi de souris et clavier de Freefall et son garde-fou. Ajouter l'action directe de Windows (« appuyer sur ce bouton », « fermer cette fenêtre »), plus sûre qu'un clic en pixels.

## Recommandation
> **Voix locale + Haiku 5.5 + voies réflexe, liste, puis image, dans un cerveau Python qui reste allumé. La barre actuelle devient une simple interface.**

**Coût estimé :** 2 à 5 $ par mois pour une heure par jour (environ 480 étapes par jour, à 0,0002 à 0,0003 $). C'est un calcul, pas une facture observée.

**Changements dans le code :** un nouveau dossier `brain/` ; `lanceur.py` disparaît à la fin du lot 3 ; `skycraft.ps1` perd la voix et la logique ; Freefall reste figé et sert de bibliothèque. **Aucun langage nouveau, aucun service payant de plus.**
