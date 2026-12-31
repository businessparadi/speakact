# 01. Audit de SpeakAct (26 décembre 2026)

Méthodes : Fabric `review_code`, `review_design`, `ask_secure_by_design_questions`.

**Limites de cet audit.** Les parcours viennent des journaux de tes trois vraies tâches du 23 décembre et de mes essais du même jour. Je n'ai pas relancé toutes les fonctions aujourd'hui : cela enverrait ton écran à un service en ligne ou prendrait ta souris. Non testés : plusieurs écrans, échelles 125 et 150 %, sortie de veille, session de deux heures, Ollama, LM Studio de bout en bout. La suite complète du moteur Freefall n'a jamais été entièrement verte sur ce PC.

## 1. L'histoire en une page

1. **18 déc. : SkyCraft.** Une barre PowerShell (Ctrl+Espace) qui lance Freefall, un moteur libre, en ligne de commande.
2. **20 au 22 déc. : la sécurité.** Un audit trouve 13 failles. La plupart sont corrigées : confirmations obligatoires, journaux chiffrés, fichiers vérifiés. Presque tout l'effort va aux garde-fous, pas à l'usage.
3. **23 déc. : l'expérience.** Nom SpeakAct, verre transparent, voix locale, dessins, vitesses. La voix est livrée cassée, car testée avec des fichiers et non dans la vraie barre. Trois pannes sont corrigées le jour même.
4. **23 déc., 4 h 15 : tes vrais essais.** La voix arrive enfin, mais les trois tâches échouent.
5. **Direction prévue :** réécriture en Tauri/Rust, applications Android et iPhone, relais, facturation. C'est énorme pour une personne, alors que « ferme le Bloc-notes » ne marche pas encore.

**Verdict : bon niveau de protection, mais un produit qui n'agit pas de façon fiable.** La suite doit d'abord réussir les gestes simples.

## 2. Comment ça marche aujourd'hui

```mermaid
flowchart LR
  M[Micro] --> V[ecoute.py<br/>fin de phrase 0,65 s + texte 0,35 s]
  V --> B[skycraft.ps1<br/>barre et tri des phrases]
  B --> L[lanceur.py<br/>un programme par tâche]
  L --> C[Capture 1280x800<br/>57 à 199 Ko]
  C --> R[Modèle en ligne<br/>médiane 4,5 s, max 8,0 s]
  R --> G[Garde-fou<br/>2 à 16 ms]
  G --> S[Souris et clavier<br/>pauses fixes de 0,5 à 1,5 s]
  S --> C
```

| Étape | Mesure | Source |
|---|---|---|
| Fin de phrase détectée | 0,65 s | réglage, `legacy/ecoute.py` |
| Parole en texte | 0,2 à 0,45 s (phrase courte) | essais du 23 déc. |
| Premier chargement de la voix | environ 5 s seule, plus si la mémoire est pleine | essais |
| **Premier mot du modèle** | **médiane 4,5 s, de 1,9 à 8,0 s** | 24 tours réels |
| Garde-fou local | 2 à 16 ms | journaux réels |
| **Premier geste après la tâche** | **6,1 s ; 6,9 s ; 10,2 s** | trois tâches réelles |

La lenteur vient du modèle et du réseau, pas du garde-fou. **La sécurité ne coûte presque rien.**

## 3. Ce qui s'est passé dans tes trois tâches

| Tâche | Ce qu'il a fait | Pourquoi |
|---|---|---|
| « block notes. » | Tape « notepad », puis « bonjour » que tu n'avais pas demandé, puis recommence | Une vieille tâche du 22 déc. était restée dans la file (W2) |
| « ferme le bloc note… » | 10 clics, dont 6 au même endroit, puis Alt+F4, question restée sans réponse | Mauvais pointage (W1), aucun contrôle du résultat (W3) |
| « ferment la page bloc note » | Un clic, puis Alt+Tab 8 fois en presque deux minutes | Il ignore quelles fenêtres sont ouvertes (W4) |

## 4. Ce qui est bon et doit rester

- **La voix locale** (Parakeet v3) : français et anglais, rapide, rien ne sort du PC.
- **Le garde-fou** : règles fixes, relecture du bouton avant le clic, refus des mots de passe, cartes et IBAN.
- **L'arrêt** : il tue le programme, donc il marche sans réseau (`legacy/skycraft.ps1:2411`).
- **La voix ne peut pas approuver** une action risquée.
- **Le calque de dessins**, invisible pour le modèle et traversé par les clics.
- **Les journaux chiffrés** : sans eux, cet audit serait impossible.
- **301 tests de sécurité**, tous verts le 23 déc.

## 5. Faiblesses

Gravité : 1 = bloque l'usage, 2 = gêne forte, 3 = à prévoir.

| N° | Problème | Preuve | Conséquence | Grav. | Correction | Effort |
|---|---|---|---|---|---|---|
| W1 | **Modèle actuel incapable de viser** | DeepSeek : 0/12 puis 4/11 cibles ; Haiku 5.5 : 11/12 | Clique à côté | 1 | Changer de modèle | 1 h |
| W2 | **Les vieilles tâches reviennent** | `engine/.../cli.py:986` garde `tasks.sqlite` ; journal : « #1 [queued] ouvre le block note et ecrit bonjour » | Fait ce que tu n'as pas demandé. **C'est aussi un risque** | 1 | File neuve à chaque tâche | 1 h |
| W3 | **Aucune vraie vérification** | `engine/.../decide/local.py:243` renvoie toujours 0,5 ; seuil 0,5 dans `loop.py:183` | « Fini » sans preuve, répétitions | 1 | Contrôle local : fenêtre fermée ? texte présent ? | 2 j |
| W4 | **Ne connaît ni fenêtres ni boutons** | Le contexte envoyé n'a que l'image et la souris. Pourtant Windows liste 76 éléments de Chrome en 95 ms | Devine au lieu de savoir | 1 | Donner la liste des fenêtres et boutons | 3 j |
| W5 | **Bouger la souris jette la réponse** | `interrupt_win.py:37` compte chaque mouvement : 1 757 en trois tâches. **10 réponses sur 24 jetées** ; attente de 1,5 s (`loop.py:2384`) | Ça tourne sans fin si tu touches la souris | 1 | Suspendre les gestes, garder la réflexion | 1 j |
| W6 | **Tout passe par le modèle** | « Ferme le Bloc-notes » demande une image et des secondes | Lent, et inutilisable si le réseau est mauvais | 1 | Voie réflexe locale, sans modèle | 3 j |
| W7 | **Un programme neuf par tâche** | `skycraft.ps1:2210`, `run --live` | Pas de vraie session, contexte perdu | 2 | Un cerveau qui reste allumé | 4 j |
| W8 | **Répète la même action** | 6 clics en (1064,110), 8 Alt+Tab | Peut fermer autre chose | 1 | Arrêt après 2 essais sans effet, puis autre méthode | 0,5 j |
| W9 | **Question sans réponse visible** | Alt+F4 demandé, tâche arrêtée ensuite | Tu ne sais pas qu'il t'attend | 2 | État « Besoin de toi » net, avec un son | 1 j |
| W10 | **Écran 1 seulement** | `skycraft.ps1:2210`, `--display 1` | Aveugle sur le deuxième écran | 2 | Suivre la fenêtre active | 1 j |
| W11 | **Échelle 125/150 % non gérée par la barre** | Aucun réglage DPI dans `skycraft.ps1` | Dessins peut-être décalés | 3 | Déclarer et tester | 1 j |
| W12 | **2 440 lignes et 37 classes dans un fichier** | `legacy/skycraft.ps1` | Dur à corriger ; les pannes de voix s'y cachaient | 2 | Sortir le cerveau et la voix de la barre | avec W7 |
| W13 | **Entrée approuve depuis n'importe quelle fenêtre** | raccourci global, `skycraft.ps1:2396` | Un Entrée tapé ailleurs peut dire oui | 1 | Fenêtre de confirmation dédiée | 1 j |
| W14 | **Mémoire** | Voix 0,75 Go ; PC descendu à 0,7 Go libre | Lenteurs | 2 | Décharger la voix au repos, alerter | 1 j |
| W15 | **Pas de test de bout en bout** | Les tests vérifient des morceaux | Tout est vert, et rien ne marche | 1 | Banc de 10 tâches réelles, 10 fois | 2 j |

### Interface (revue de conception)
- **Bien :** discrète, lisible sur tous les fonds, mouvements réduits respectés.
- **À corriger :** le rouge veut dire « micro ouvert » et « erreur » ; la goutte ne dit pas quelle tâche est en cours ; les états « prêt » et « écoute » se ressemblent ; textes seulement en français, alors que la règle 18 demande FR et EN.

### Sécurité : les questions qui comptent
1. Une page web peut-elle donner un ordre ? *Non par conception, mais aucun essai avec un vrai modèle.*
2. Une vieille tâche peut-elle être rejouée ? ***Oui, W2.***
3. Peut-on approuver par accident ? ***Oui, W13.***
4. Une vidéo peut-elle commander ? *Non, sauf si elle dit « SpeakAct ».*
5. Que voit le service en ligne ? *Tout l'écran 1. La liste de boutons enverrait beaucoup moins.*
6. L'arrêt marche-t-il sans réseau ? *Oui.*
7. Le presse-papiers est-il contrôlé pour les cartes et IBAN ? *Non, limite connue.*

## 6. Cinq décisions que j'aurais prises autrement

| Décision passée (la mienne comprise) | Aujourd'hui |
|---|---|
| Sécuriser longuement avant de vérifier une tâche réelle | Dix tâches réelles d'abord, et à chaque lot |
| Lancer Freefall en ligne de commande, sa voie la plus lente | Un cerveau résident qui utilise Freefall comme bibliothèque |
| Tout faire à partir de l'image | Réflexe local, puis liste des boutons, puis image |
| Laisser choisir n'importe quel modèle | Seulement des modèles qui passent notre test de visée |
| Viser Tauri, Android, iPhone et relais | Gelés jusqu'à 90 % de réussite sur Windows |
