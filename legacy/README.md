<p align="center">
  <img src="assets/skycraft-256.png" width="128" height="128" alt="Icône de la barre">
</p>

<h1 align="center">SpeakAct</h1>

<p align="center">
  <b>Vous parlez. Il agit. Une IA qui voit ton écran, clique et tape à ta place, sur Windows. Gratuite et open source.</b><br>
  Tu appuies sur <b>Ctrl+Alt</b> et tu dis ce que tu veux (ou <b>Ctrl+Espace</b> pour écrire), et l'agent le fait sur ton PC avec la vraie souris et le vrai clavier.<br>
  Avec un <b>modèle local 100 % gratuit</b>, hébergé automatiquement sur ta machine, ou avec ta clé API.
</p>

<p align="center">
  <a href="#installer">Installer</a> · <a href="#choisir-son-modèle">Choisir son modèle</a> · <a href="#utiliser">Utiliser</a> · <a href="#le-bouton-">Le bouton ?</a> · <a href="#sécurité--à-lire">Sécurité</a> · <a href="#english">English</a>
</p>

Cette barre est construite sur **SkyCraft 1.1** (AlanECE, MIT). N'installe pas `SkyCraft-Setup.exe` depuis la page de SkyCraft : il n'a pas nos corrections de sécurité. Les images plus bas montrent encore l'ancienne apparence.

## Ce que tu vois

- **La barre** est en verre : elle laisse voir l'écran derrière elle et choisit une écriture claire ou sombre pour rester lisible.
- **Quand tu lances une tâche, tout disparaît**, sauf une petite goutte en bas de l'écran. Elle dit que l'IA regarde ton écran. Les clics passent à travers.
- **La goutte s'ouvre** pour te demander ton accord, ou pour te donner le résultat. Si ça n'a pas marché, elle dit pourquoi et quoi faire.
- La barre et la goutte n'apparaissent pas dans tes captures d'écran ni dans un partage d'écran, et le modèle ne les voit pas.

SpeakAct s'appuie sur le moteur open source [Freefall](https://github.com/walidboulanouar/freefall) (MIT).

## Installer

### Avec PowerShell, depuis le zip d'une version

Sur la page d'une version (un tag), clique **Code > Download ZIP**, décompresse le zip, ouvre **PowerShell** dans le dossier `legacy` et lance :

```powershell
powershell -ExecutionPolicy Bypass -File .\install.ps1
```

SpeakAct ne démarre pas avec Windows, sauf si tu le demandes : ajoute `-AvecWindows` à la fin de la commande. Sans cette option, un ancien raccourci de démarrage SpeakAct est retiré.

Ne colle jamais une commande qui télécharge un script et l'exécute d'un coup : elle lancerait ce qui se trouve sur le serveur à ce moment-là, sans aucune vérification. `install.ps1` n'installe que les fichiers posés à côté de lui.

L'installation ferme l'ancienne barre et la remplace : c'est aussi comme ça qu'on **met à jour** SpeakAct. Elle ne ferme que cette barre, jamais un autre programme. Une barre d'une version d'avant 1.2 ne peut pas être reconnue : l'installation te demande alors de la fermer (ou de fermer ta session Windows), puis de relancer.

Ce qu'il te faut : Windows 10 ou 11 en 64 bits. Pour un modèle local, une carte graphique avec 6 Go de mémoire ou plus est conseillée (ça marche sans, en beaucoup plus lent). Sinon, une clé API.

### L'installeur à partir des sources

```powershell
powershell -ExecutionPolicy Bypass -File installer\build.ps1
```

Il compile `dist\SpeakAct-Setup.exe` avec le compilateur C# fourni dans Windows (.NET Framework 4) et écrit son empreinte dans `dist\SHA256SUMS.txt`.

## Choisir son modèle

**Ctrl+Espace** → clique sur le **rouage**. Sept choix :

| Choix | Ce qu'il faut | Prix |
|---|---|---|
| **Modèle local · 100 % gratuit** | une carte graphique, c'est mieux | **0 €**, tout reste sur ton PC |
| **LM Studio** · gratuit | LM Studio avec un modèle « Vision » déjà téléchargé | **0 €**, tout reste sur ton PC |
| **LFM3-Omni 2B** · gratuit, à l'essai | [llama.cpp](https://github.com/ggml-org/llama.cpp) et le modèle `IndrasMirror/LFM3-Omni-2B-XQ-Uncensored` (Q8_0, 2,4 Go) | **0 €**, tout reste sur ton PC. Il a été modifié pour ne presque rien refuser ; les demandes d'accord de SpeakAct restent |
| **Compte Ollama** · modèles cloud | un compte gratuit sur [ollama.com](https://ollama.com) | gratuit dans leurs limites |
| **OpenRouter** · clé API | une clé sur [openrouter.ai](https://openrouter.ai) | quelques centimes par tâche, ou 0 € avec un modèle `:free` |
| **Anthropic** · clé API | une clé sur la console Anthropic | au token |
| **OpenAI** · clé API | une clé sur la plateforme OpenAI | au token |

### Modèle local, 100 % gratuit

Choisis **Modèle local**. SpeakAct affiche ta carte graphique, sa mémoire et ta mémoire vive, puis la liste des modèles avec, pour chacun, ce que ta machine en pense. Clique sur **Télécharger** : une fenêtre te dit ce qui va se passer (« cela va installer un modèle sur ta carte graphique pour utiliser l'outil »), sa taille et s'il tournera bien. Tu confirmes, la progression s'affiche, et le modèle est choisi.

![Le choix d'un modèle local](docs/modeles-locaux.png)

| Modèle | Taille | Pour qui |
|---|---|---|
| Gemma 4 E4B (Google) | 6,6 Go | léger et rapide |
| Gemma 4 12B (Google) | 7,7 Go | le bon équilibre |
| Qwen3-VL 8B (Alibaba) | 6,2 Go | très bon pour lire l'écran |
| Qwen 3.5 9B (Alibaba) | 6,6 Go | récent et polyvalent |
| Qwen3-VL 4B (Alibaba) | 3,3 Go | petites cartes graphiques |
| Gemma 4 26B (Google) | 16 Go | plus précis, grosse carte |
| Qwen 3.5 27B (Alibaba) | 17 Go | plus précis, grosse carte |
| Qwen3-VL 32B (Alibaba) | 21 Go | le plus précis en local |
| GPT-OSS 20B (OpenAI) | 14 Go | texte seul : **il ne voit pas l'écran**, déconseillé pour cliquer |

Le verdict compare la taille du modèle à ta machine : **Recommandé** s'il tient dans la mémoire de ta carte graphique, **Possible, lent** s'il déborde sur la mémoire vive, **Trop lourd** sinon. Avec une carte de 12 Go, les modèles de 6 à 8 Go sont le bon choix.

La première fois, SpeakAct installe aussi le moteur qui fait tourner les modèles sur ton PC ([Ollama](https://ollama.com), open source, depuis sa source officielle). Les modèles sont rangés dans `%USERPROFILE%\.ollama\models`.

Un modèle local est plus lent et moins précis qu'un gros modèle en ligne : pour les tâches longues, prends le plus gros que ta machine supporte, ou un modèle par clé API.

### Compte Ollama, modèles cloud

Choisis **Compte Ollama**, clique sur **Se connecter à mon compte Ollama** (le navigateur s'ouvre), puis télécharge un modèle de la liste. Ces modèles tournent sur les serveurs d'Ollama : ta carte graphique ne fait rien, mais **les captures d'écran partent chez eux**.

![Le compte Ollama](docs/compte-ollama.png)

### Clé API (OpenRouter, Anthropic, OpenAI)

Choisis le fournisseur, colle ta **clé API**, choisis le **modèle**, puis **Enregistrer**. La clé est chiffrée par Windows (DPAPI, liée à ton compte).

Modèles conseillés (OpenRouter) :

| Modèle | Nom à coller | Pour quoi |
|---|---|---|
| DeepSeek V4.1 Flash 1214 | `deepseek/deepseek-v4.1-flash-1214` | rapide et très peu cher |
| Claude Sonnet 5.5 | `anthropic/claude-sonnet-5.5` | le plus fiable sur les longues tâches |
| Gemma 4 31B (gratuit) | `google/gemma-4-31b-it:free` | 100 % gratuit, voit l'écran |
| Nemotron 3.5 Super VL (gratuit) | `nvidia/nemotron-3.5-super-vl:free` | 100 % gratuit, voit l'écran |

Le modèle doit **voir les images** (l'écran lui est envoyé en capture). Sur [openrouter.ai/models](https://openrouter.ai/models), le bouton à côté du nom d'un modèle copie son nom exact.

![Copier le nom du modèle sur OpenRouter](docs/openrouter-modele.png)

### Et mon abonnement ChatGPT ou Claude ?

Pas pour l'instant, et ce n'est pas un oubli :

- **ChatGPT (Plus, Pro)** : le moteur Freefall passe par l'outil Codex d'OpenAI pour utiliser un abonnement, mais il refuse de le faire sur Windows (il ne peut pas y vérifier qui possède ses fichiers de connexion). SpeakAct ne contourne pas cette protection.
- **Claude (Pro, Max)** : Anthropic n'autorise pas les applications tierces à utiliser un abonnement Claude. Il faut une clé API Anthropic (ou passer par OpenRouter).

Le modèle local reste la solution à 0 €.

## Utiliser

- **Trading** : dis « trading » pour relier BloFin (argent fictif ou vrai argent), puis « Bitcoin », « trade », « surveille » ou « bilan ». Chaque ordre attend la touche Entrée. Détails et résultats sur le passé : `docs/11-TRADING.md`.
- **Me remplacer dans Claude Code** : l'icône robot de la barre, ou dis « remplace-moi ». Choisis le projet (les derniers ouverts dans Claude Code sont en boutons), garde la mission type ou écris la tienne, active. Si Claude attendait ta réponse, il continue tout seul dans une nouvelle fenêtre ; s'il travaille déjà, SpeakAct répond à ses prochaines questions. Il décide avec ton abonnement Claude. Il accepte d'installer des paquets dans le projet et de supprimer des fichiers après une copie (gardée 7 jours, bouton « Annuler la suppression »). Il accepte aussi les tests, la compilation, la lecture de git et les commits locaux. Pousser, publier, payer, les accès et les autres commandes t'attendent. OpenCode 2 marche de la même façon ; clique sur « Arrêter » à ton retour pour lui rendre ses réglages. « Me prévenir sur Telegram… » t'écrit quand l'agent t'attend ou a fini. Quand il te pose une question que ta mission ne couvre pas, réponds sur Telegram ou sur le PC : la première réponse compte. Pousser, payer ou supprimer se décide toujours sur le PC.
- **Ctrl+Alt** (l'Alt de gauche) allume SpeakAct, qui t'écoute aussitôt. Encore une fois l'éteint : le micro est fermé, et seul un petit programme attend la touche.
- **Ctrl+1** montage vidéo, **Ctrl+2** trading, **Ctrl+3** me remplacer, **Ctrl+4** explique mon écran. Après 1, 2 ou 3, quelques mots suffisent. La même touche encore, ou « mode normal », revient à la normale.
- **Depuis ton téléphone** : rouage, « Mon téléphone », relie Telegram et choisis un code. Ensuite **Ctrl+5** et ton PC écoute : envoie le code, puis un message vocal ou du texte. « Stop » arrête tout. Envoyer, payer ou supprimer attend la touche Entrée du PC. Le PC doit rester allumé et déverrouillé.
- **Changer les touches** : le rouage, puis « Raccourcis », ou dis « raccourcis ».
- **Parle normalement** : il reste dans la conversation. « Stop » arrête la tâche, « c'est bon » ou « ferme » l'éteint. Sans demande pendant 15 minutes, il s'éteint seul ; s'il te remplace ou suit un trade, il coupe seulement le micro.
- **Ctrl+Espace** pour écrire ta tâche, puis **Entrée**. Lâche la souris : il travaille.
- **Ctrl+Espace** pendant une tâche, ou **Échap deux fois** = tout s'arrête.
- **Voix** : appuie sur **Ctrl+Espace** et parle tout de suite, en français ou en anglais. Le micro rouge veut dire qu'il écoute ; clique dessus pour l'éteindre. Sur le bureau ou la barre ouverte, **Windows+H** fait pareil. Ailleurs, Windows+H reste la dictée de Microsoft, que SpeakAct n'entend pas. Ta voix est comprise sur ton PC et n'est envoyée nulle part. La première fois, il faut télécharger environ 790 Mo.
  - Le micro reste ouvert pendant la tâche. Un anneau rouge le montre. Tu peux corriger en route : « non, plutôt Firefox ».
  - « Stop » arrête la tâche. « Raccroche », ou Ctrl+Espace ferment le micro.
  - Si une vidéo ou un appel joue sur le PC, commence par « SpeakAct ». Sinon la vidéo pourrait donner des ordres.
  - Il pose ses questions **à voix haute**, avec ta voix si tu l'as ajoutée. Réponds « oui » ou « non », et ajoute ce que tu veux : « oui, et ferme la fenêtre après », « non, écris plutôt à Paul ». « Oui, mais… » ne valide pas : il corrige d'abord.
  - Envoyer, payer, supprimer, installer, se connecter : la question est dite à voix haute, mais seule la touche **Entrée** l'accepte. Une vidéo ou une autre personne pourrait dire « oui » à ta place.
  - Il ne redemande pas ce que tu viens de dicter mot pour mot dans le terminal ou le Bloc-notes.
  - « **Continue le projet mon-site** » reprend Claude Code dans ce projet et active le remplaçant pendant 2 heures. Ce que tu ajoutes est transmis à Claude.
- **Dessins** : demande « montre-moi où cliquer » ou pose une question. SpeakAct entoure, montre d’une flèche ou écrit la réponse par-dessus l'écran. Tes clics passent à travers.
- **Vitesse** : dans les réglages, prudente, équilibrée ou rapide. Les contrôles de sécurité sont les mêmes aux trois.

Exemple :

> Va sur github.com/trending et lis les 10 dépôts du jour. Crée un nouveau Google Doc appelé « Idées » et écris les 5 plus intéressants, un par ligne. Arrête-toi quand c'est écrit.

Ce qu'il y a dans la barre :

- **La mémoire des conversations** : la tâche suivante sait ce que l'agent vient de faire. « + Nouvelle » repart de zéro, « Historique » rouvre une ancienne conversation.
- **Déplacer** : tire la barre par son bord. La position est retenue.
- **Confirmations toujours actives** : avant un envoi, un paiement ou une suppression qu'il reconnaît, il te demande (Entrée = oui, N = non). Rien ne permet de les couper.
- **Avant chaque clic, SpeakAct lit le nom du bouton.** « Envoyer », « Supprimer », « Payer » ou « Installer » demandent toujours ton accord. Limite : quelques applications (jeux, bureaux à distance) ne disent pas le nom de leurs boutons. Il demande alors si ta tâche parle d'un message ; sinon, reste devant l'écran.
- **Cartes bancaires et IBAN** : il refuse de les taper, même si tu le demandes.
- **Consentement** : avant la première tâche, et à chaque changement de fournisseur, un écran dit qui reçoit les images de ton écran.
- **Le prix** approximatif de la tâche avec le résultat ; le détail des tokens quand tu passes la souris sur le nom du modèle.
- **Des consignes permanentes** ajoutées à chaque tâche (`consignes.txt`, modifiable).

## Monter une vidéo

Mets tes vidéos, ta musique et ta voix off dans un dossier, puis dis ou écris : « **Monte les vidéos du dossier Vacances
en vidéo TikTok, ambiance cinéma** ». SpeakAct regarde et écoute tout sur ce PC, une IA forte écrit le montage, Concat
le fabrique, SpeakAct le relit et exporte. Le film arrive dans `Vidéos\SpeakAct`, avec le projet Concat pour retoucher.

- Il faut : [Concat](https://github.com/jub0t/Concat), FFmpeg, le mode voix installé et une clé OpenRouter.
- Partent chez OpenRouter : de petites images des vidéos, les paroles écrites et ta demande. Jamais les vidéos.
- Tes fichiers ne sont jamais modifiés. 40 fichiers au plus par film.
- Une LUT à toi : pose le fichier `.cube` dans le dossier et cite-la.
- **Voix off de synthèse**, en français ou en anglais : ajoute à ta demande « avec une voix off » (« voix d'homme » ou « voix de femme »).
  À installer une fois : `powershell -ExecutionPolicy Bypass -File .\install-voix.ps1 -VoixOff` (environ 400 Mo). Elle parle sur ce PC,
  rien n'est envoyé. Sa licence demande d'écrire dans la description de la vidéo que la voix est générée par ordinateur,
  et interdit d'imiter quelqu'un sans son accord.
- Pas encore : la musique (à toi de la fournir).

## La mémoire des conversations

Chaque tâche rejoint la conversation en cours : ta demande et un statut (terminé, à vérifier, arrêté, pas abouti). Ce que le modèle écrit n'est pas gardé, car une page piégée pourrait s'en servir pour influencer les tâches suivantes. Quand tu lances la tâche suivante, SpeakAct la donne à l'agent avec ce qui a déjà été fait : tu peux enchaîner « Ajoute une colonne Likes », « Refais le titre en plus court »… sans tout réexpliquer.

- **+ Nouvelle** (ou **Ctrl+N** dans la barre) : nouvelle conversation, sans mémoire.
- **Historique** : la liste des 10 dernières conversations ; un clic pour la reprendre. « Tout effacer » supprime toutes les conversations et les journaux, après confirmation.
- Les conversations sont enregistrées sur ton PC, dans `%LOCALAPPDATA%\SkyCraft\conversations\`.

## Le bouton ?

Le **?** de la barre ouvre l'aide : ce que fait l'outil, comment s'en servir, quel modèle choisir, pourquoi pas d'abonnement ChatGPT ou Claude, et **la liste de tes modèles locaux installés**, avec leur taille et un bouton **Supprimer**. Un modèle supprimé libère tout de suite sa place sur le disque ; tu pourras le retélécharger plus tard.

![L'aide et la liste des modèles installés](docs/aide.png)

## Sécurité : à lire

- **Avec une clé API ou un compte Ollama, une capture de ton écran part chez le fournisseur du modèle** à chaque étape. Ferme ce qui ne doit pas être vu. **Avec un modèle local, rien ne quitte ton PC.**
- Il clique et tape **pour de vrai** sur ton écran principal. Ne touche pas la souris pendant une tâche (ça le met en pause).
- Pour tout ce qui est sensible (banque, e-mails importants, paiements, comptes pro) : reste devant l'écran et lis chaque demande avant d'accepter.
- Donne une **limite de crédit** à ta clé API.
- Les modèles se trompent, les petits modèles locaux plus souvent : relis ce qu'il a fait.

## Fichiers

| Où | Quoi |
|---|---|
| `%LOCALAPPDATA%\SkyCraft\` | la barre, ses polices, `modele.txt`, `consentement.txt`, `consignes.txt`, `tokens.txt`, `conversations\`, `runs\` (journal des tâches, gardé 7 jours). Conversations et journaux sont chiffrés par Windows (DPAPI) : seul ton compte peut les lire |
| `%APPDATA%\SkyCraft\` | les clés API, chiffrées pour ton compte Windows |
| `%USERPROFILE%\.config\freefall\config.toml` | réglages du moteur (écrit seulement s'il n'existe pas) |
| `%USERPROFILE%\.ollama\models\` | les modèles locaux téléchargés |

## Dépannage

- **Rien ne se passe avec Ctrl+Espace** : un autre logiciel prend déjà ce raccourci (changement de langue, lanceur…). Libère-le, puis relance « SpeakAct » depuis le menu Démarrer.
- **Il clique à côté** : avec deux écrans, il travaille sur l'écran **principal** seulement. Mets la fenêtre dessus.
- **Il ne voit pas ma fenêtre Chrome** : ouvre Chrome avant (les consignes lui disent d'utiliser la fenêtre déjà ouverte avec Ctrl+T).
- **Le modèle local est très lent** : il est trop gros pour ta carte graphique (« Possible, lent »). Prends un modèle « Recommandé », et ferme les jeux ou logiciels qui utilisent la carte.
- **Le téléchargement d'un modèle s'arrête** : relance-le, il reprend où il en était.

## Désinstaller

**Paramètres > Applications > SpeakAct > Désinstaller**, ou, depuis le dossier `legacy` du zip :

```powershell
powershell -ExecutionPolicy Bypass -File .\uninstall.ps1
```

Les modèles locaux ne sont pas supprimés avec SpeakAct : retire-les avant avec le bouton **?**, puis désinstalle **Ollama** dans Paramètres > Applications si tu ne t'en sers pas ailleurs.

## Développer SpeakAct

Ce dépôt devient **SpeakAct** (« You speak. It acts. ») : un agent vocal qui pilote Windows, construit sur SkyCraft et Freefall. Le plan est dans [docs/04-plan.md](../docs/04-plan.md).

```powershell
git submodule update --init                          # récupère Freefall
powershell -ExecutionPolicy Bypass -File verify.ps1  # vérifie le dépôt
powershell -ExecutionPolicy Bypass -File legacy\skycraft.ps1  # lance la barre (moteur Freefall installé requis)
```

## English

**SpeakAct** is a free, open-source alternative to OpenAI Skydive for Windows, built on SkyCraft 1.1: press **Ctrl+Alt** and say a task, or **Ctrl+Space** to type it (English or French, understood on your PC), and an AI agent sees your screen and clicks and types for you. It runs the open-source [Freefall](https://github.com/walidboulanouar/freefall) engine in live mode behind a launcher bar.

It has a **100 % free local model** option: SpeakAct checks your GPU and memory, tells you which models fit (Gemma 4, Qwen3-VL, Qwen 3.5, GPT-OSS) and installs them in one click, so screenshots never leave your PC. It also supports an Ollama account (cloud models), API keys (OpenRouter, Anthropic, OpenAI), a **?** help panel that lists installed models with a Delete button, and a graphical installer. ChatGPT and Claude subscriptions are not supported: the engine refuses Codex sign-in on Windows, and Anthropic does not allow third-party apps to use Claude plans.

Install: do not use SkyCraft's own `SkyCraft-Setup.exe`, which lacks our security fixes. Download a release's source zip, unzip it, and run from the `legacy` folder:

```powershell
powershell -ExecutionPolicy Bypass -File .\install.ps1
```

SpeakAct does not start with Windows unless you ask: add `-AvecWindows` to the end of that command (or tick the box in the installer).

Never paste a command that downloads a script and runs it at once: it runs whatever the server holds at that moment, unchecked.

With an API key or an Ollama account, your screen is sent to the model provider at every step; close anything private first. It asks before the sending, paying or deleting it recognizes. It reads each button's name before clicking, so Send, Delete, Pay and Install always ask. Known limit: a few apps (games, remote desktops) do not name their buttons.

## Licence

MIT. SpeakAct est construit sur [SkyCraft](https://github.com/AlanECE/skycraft) (MIT, © AlanECE). SkyCraft est construit sur [Freefall](https://github.com/walidboulanouar/freefall) (MIT, © Freefall contributors). Les modèles locaux tournent avec [Ollama](https://github.com/ollama/ollama) (MIT), installé depuis sa source officielle. La police [Figtree](https://github.com/erikdkennedy/figtree) est sous licence SIL Open Font License 1.1 (`assets/fonts/OFL.txt`). Ni SkyCraft ni ce dépôt ne sont affiliés à OpenAI, Anthropic, Google, Alibaba, Ollama ou Freefall.
