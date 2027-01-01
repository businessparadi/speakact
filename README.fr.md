<p align="center">
  <img src="docs/images/banner.svg" alt="SpeakAct. Tu parles. Il agit." width="100%">
</p>

<p align="center">
  <b>Dis ce que tu veux. SpeakAct le fait sur ton PC Windows, puis écoute la suite.</b>
</p>

<p align="center">
  <img alt="Windows 10 et 11" src="https://img.shields.io/badge/Windows-10%20%7C%2011-0868D8">
  <img alt="Licence MIT" src="https://img.shields.io/badge/licence-MIT-19C8D6">
  <img alt="État : aperçu" src="https://img.shields.io/badge/état-aperçu-E08A1E">
  <img alt="Voix en français et en anglais" src="https://img.shields.io/badge/voix-français%20%7C%20anglais-114F86">
</p>

<p align="center">
  <a href="#installer"><b>Installer</b></a> ·
  <a href="#ce-que-tu-peux-dire">Ce que tu peux dire</a> ·
  <a href="#claude-continue-pendant-ton-absence">Claude</a> ·
  <a href="#monter-une-vidéo-en-le-demandant">Vidéo</a> ·
  <a href="#trading">Trading</a> ·
  <a href="#sécurité">Sécurité</a> ·
  <a href="README.md">English</a>
</p>

<p align="center">
  <img src="docs/images/demo.webp" alt="SpeakAct ouvre la calculatrice et les réglages du son, crée et renomme des fichiers, monte une vidéo et explique le graphique du Bitcoin" width="100%">
</p>
<p align="center"><sub>De vrais enregistrements sur un vrai PC. Les phrases viennent d'un script, les attentes sont coupées, et le plan de coupe de la vidéo a été écrit pour la démo.</sub></p>

## Pourquoi SpeakAct

| | |
|---|---|
| **Parle, c'est tout** | Une touche l'allume. Il écoute jusqu'à « c'est bon ». |
| **Rapide** | Les gestes courants se font tout de suite, sans IA. |
| **Discret** | Du verre transparent. Pendant une tâche, il ne reste qu'une petite goutte. |
| **Voix privée** | Ta parole devient du texte sur ton PC. |
| **Tu décides** | Envoyer, payer, supprimer et installer attendent ta touche Entrée. |

## Ce que tu peux dire

<img src="docs/images/everyday.webp" alt="Quatre demandes parlées, exécutées l'une après l'autre" width="100%">

| Dis | SpeakAct |
|---|---|
| « Ouvre la calculatrice » | L'ouvre et vérifie qu'elle est là |
| « Ouvre les réglages du son » | Va directement à la bonne page |
| « Crée un dossier Photos » | Le crée dans le dossier affiché |
| « Montre-moi où cliquer » | Entoure l'endroit sur ton écran |
| « Stop » | Arrête la tâche |
| « C'est bon » | S'éteint |

**Touches**

| Touche | Ce qu'elle lance |
|---|---|
| <kbd>Ctrl</kbd> <kbd>Alt</kbd> | SpeakAct écoute. Encore une fois, il s'éteint |
| <kbd>Ctrl</kbd> <kbd>Espace</kbd> | La barre, pour écrire au lieu de parler |
| <kbd>Ctrl</kbd> <kbd>1</kbd> | Montage vidéo |
| <kbd>Ctrl</kbd> <kbd>2</kbd> | Trading |
| <kbd>Ctrl</kbd> <kbd>3</kbd> | Me remplacer dans Claude Code |
| <kbd>Ctrl</kbd> <kbd>4</kbd> | Explique mon écran |
| <kbd>Ctrl</kbd> <kbd>5</kbd> | Mon téléphone |

<p align="center"><img src="docs/images/shortcuts.png" alt="La fenêtre des raccourcis" width="520"></p>

Pour changer une touche : le rouage, puis « Raccourcis ». Si une vidéo joue, commence par « SpeakAct ».

## Claude continue pendant ton absence

Écris la mission et pars. Quand Claude Code ou OpenCode pose une question, SpeakAct répond d'après ta note.

<img src="docs/images/stand-in.webp" alt="Claude Code demande comment afficher les horaires, SpeakAct répond, Claude termine la page" width="100%">
<p align="center"><sub>Vrai enregistrement. Les attentes sont accélérées.</sub></p>

| Il peut accepter | Il t'attend toujours |
|---|---|
| Tests, compilations et commits locaux | Envoyer, publier, déployer |
| Paquets dans le projet | Payer ou acheter |
| Suppressions dans le projet, après une sauvegarde | Mots de passe, clés et autorisations |

S'il a un doute, il te demande, sur le PC ou sur Telegram.

## Monter une vidéo en le demandant

<img src="docs/images/editing.webp" alt="Un film construit par SpeakAct, lu dans Concat" width="100%">

« Monte les vidéos du dossier Vacances pour TikTok. » SpeakAct regarde tes rushes, prépare les coupes, monte dans
[Concat](https://github.com/jub0t/Concat), vérifie le résultat et l'exporte. Tes fichiers d'origine ne changent jamais, et tu peux encore tout modifier.

## Trading

<img src="docs/images/trading.webp" alt="SpeakAct trace le graphique du Bitcoin en direct et l'explique" width="100%">

Dis « Bitcoin ». SpeakAct lit le marché en direct, trace le graphique et l'explique simplement, même quand la réponse est « pas de trade maintenant ».
Pour passer un ordre, il se relie à BloFin, montre le stop et la perte possible, et **attend ta touche Entrée à chaque fois**.

<p align="center"><img src="docs/images/trading-window.png" alt="La fenêtre de trading" width="560"></p>

> [!WARNING]
> Expérimental. Les ordres n'ont pas encore été essayés avec une vraie clé BloFin, et nos tests sur les prix passés ne prouvent aucun gain. Tu peux perdre de l'argent. Lis d'abord [docs/11-TRADING.md](docs/11-TRADING.md).

## Installer

Il te faut Windows 10 ou 11 (64 bits), un micro et Internet.

### 1. Mets SpeakAct sur ton PC

1. **[Télécharge SpeakAct](https://github.com/businessparadi/speakact/archive/refs/heads/main.zip)**.
2. Clic droit sur le fichier, puis **Extraire tout**.
3. Ouvre le nouveau dossier et double-clique sur **Install SpeakAct**.

Windows peut montrer un avertissement bleu, car SpeakAct n'est pas encore signé : clique sur **Informations complémentaires**, puis **Exécuter quand même**. Il demande ensuite l'accord pour installer le moteur : clique sur **Oui**.

### 2. Dis tes premiers mots

1. Appuie sur <kbd>Ctrl</kbd> <kbd>Espace</kbd>. Une barre de verre apparaît.
2. Clique sur le **rouage** et choisis ton modèle d'IA. Les gestes simples n'en ont pas besoin, mais SpeakAct en demande un pour commencer.
3. Clique sur le **micro** et accepte le téléchargement de la voix (environ 790 Mo, une seule fois).
4. Appuie sur <kbd>Ctrl</kbd> <kbd>Alt</kbd> et dis : **« Ouvre la calculatrice »**.

### 3. Relie ton téléphone (si tu veux)

Il te faut l'application gratuite Telegram sur ton téléphone et sur ton PC.

<p align="center"><img src="docs/images/phone.png" alt="La fenêtre du téléphone : relier Telegram, puis choisir un code" width="520"></p>

1. Sur le PC : le **rouage**, puis **Mon téléphone**.
2. Clique sur **Ouvrir BotFather**. Envoie-lui `/newbot`, choisis un nom, puis un deuxième nom qui finit par `bot`.
3. Il te donne une longue clé. Copie-la dans la fenêtre de SpeakAct et clique sur **Relier**. Dans Telegram, clique sur **Démarrer**.
4. Choisis un code secret de 4 à 8 chiffres et clique sur **Écouter mon téléphone**.
5. Sur le téléphone, envoie le code à ton bot, puis un message vocal : **« Ouvre la calculatrice »**.

La prochaine fois, appuie sur <kbd>Ctrl</kbd> <kbd>5</kbd>. Laisse le PC allumé et déverrouillé. Ne donne jamais la clé ni le code à quelqu'un.

<details>
<summary>Ce que fait l'installateur, et comment enlever SpeakAct</summary>

L'installateur télécharge un moteur open source et le refuse si son empreinte n'est pas celle écrite dans notre code. SpeakAct ne démarre pas avec Windows, sauf si tu le demandes. Pour l'enlever : **Paramètres > Applications**, ou `legacy/uninstall.ps1`.

Un modèle local demande de préférence une carte graphique de 6 Go de mémoire ou plus. En dessous, utilise un modèle en ligne.

</details>

## Sécurité

<p align="center"><img src="docs/images/confirm.png" alt="SpeakAct demande avant de cliquer sur Envoyer dans WhatsApp" width="680"></p>

| | Quoi | Comment SpeakAct le protège |
|:-:|---|---|
| ✋ | **Actions graves** | Envoyer, payer, supprimer et installer attendent Entrée. Un oui parlé ne suffit pas. Une exception : le remplaçant, dans ton projet, comme indiqué plus haut |
| 🌐 | **Pages web piégées** | Le texte à l'écran est une information, jamais un ordre |
| 💳 | **Cartes et IBAN** | Jamais tapés, même si tu le demandes |
| 🔑 | **Clés d'API** | Chiffrées par Windows, pour ton compte seulement |
| 🎙️ | **Micro** | Un point rouge quand il est ouvert. Le son n'est jamais enregistré |
| 📱 | **Téléphone** | Ton code l'ouvre. Il ne peut jamais accepter une action grave |
| 🗒️ | **Historique** | Chiffré sur ton PC. Les journaux sont effacés après 7 jours |

> [!IMPORTANT]
> **À savoir avant de commencer**
> - **Modèle d'IA en ligne :** une image de ton écran part chez ce fournisseur à chaque étape. Avec un modèle local, elle reste sur ton PC.
> - **Téléphone :** tes messages passent par Telegram, qui peut les lire.
> - **Jeux et bureaux à distance** ne nomment pas leurs boutons : un bouton grave peut être manqué. Reste devant l'écran.
> - **L'IA se trompe parfois.** Vérifie ce qui est important.

Tu as trouvé un problème de sécurité ? Lis [SECURITY.md](SECURITY.md).

## Comment ça marche

```mermaid
flowchart LR
  A(["Tu parles ou écris"]) --> B{"Geste connu ?"}
  B -->|"oui, tout de suite"| E["Agit sur Windows"]
  B -->|"non"| C["L'IA regarde l'écran"]
  C --> D{"Grave ?"}
  D -->|"non"| E
  D -->|"oui"| F["Tu appuies sur Entrée"]
  F --> E
  E --> G(["Vérifie, puis écoute"])
  classDef eau fill:#0868D8,stroke:#0868D8,color:#fff
  classDef toi fill:#E08A1E,stroke:#E08A1E,color:#fff
  class A,G eau
  class F toi
```

Quand il faut une IA, le travail passe par un [moteur open source](THIRD_PARTY_NOTICES.md) qui voit l'écran et agit dessus.

## État et suite

SpeakAct est un **aperçu**. Plus de 450 tests automatiques vérifient ses règles de sécurité et son fonctionnement. Ses fenêtres existent en anglais et en français : la langue se change dans les réglages.

| Prêt à essayer | En cours | Plus tard |
|---|---|---|
| Conversation à la voix | 90 % de réussite sur dix vraies tâches, dix fois chacune | Applications Android et iPhone |
| Une touche par fonction | Publication de vidéos, YouTube d'abord | Installateur signé |
| Remplaçant, montage vidéo | | |
| Téléphone et trading (expérimental) | | |

## Aller plus loin

| | |
|---|---|
| [`legacy/`](legacy/README.fr.md) | L'application Windows et son guide complet |
| [`docs/`](docs) | Architecture, menaces étudiées et décisions |
| [`tests/`](tests) | Tests de sécurité et de fonctionnement |
| [CONTRIBUTING.md](CONTRIBUTING.md) | Comment travailler sur le code |

Si SpeakAct te plaît, une étoile aide les autres à le trouver.

## Licence

[MIT](LICENSE).

SpeakAct est indépendant. Il n'est affilié ni à OpenAI, ni à Anthropic, ni à Microsoft, ni à BloFin, ni à Telegram, ni à une autre entreprise citée ici.
