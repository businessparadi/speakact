<p align="center">
  <img src="docs/images/banner.svg" alt="SpeakAct. Vous parlez. Il agit." width="100%">
</p>

<p align="center">
  <b>Appuie sur F8, dis ce que tu veux, et SpeakAct le fait sur ton PC Windows.</b><br>
  Il voit ton écran, clique, écrit, vérifie le résultat, puis écoute la suite.
</p>

<p align="center">
  <a href="#installer">Installer</a> ·
  <a href="#ce-que-tu-peux-dire">Ce que tu peux dire</a> ·
  <a href="#sécurité">Sécurité</a> ·
  <a href="#état-et-suite">État et suite</a> ·
  <a href="README.md">English</a>
</p>

<p align="center">
  <img src="docs/images/demo.gif" alt="Une bulle d'eau s'ouvre, écoute une demande, travaille, dit que c'est fait, puis se referme" width="760">
</p>
<p align="center"><sub>Illustration faite avec la vraie interface de SpeakAct, dessinée sur un fond simple. La durée est raccourcie.</sub></p>

## Pourquoi SpeakAct

- **Il reste dans la conversation.** Une touche l'allume. Tu parles jusqu'à dire « c'est bon ».
- **Il s'efface.** L'interface est en verre transparent. Quand une tâche commence, tout disparaît, sauf une petite goutte.
- **Ta voix reste sur ton PC.** Elle est comprise sur place, en français et en anglais.
- **Tu choisis le cerveau.** Un modèle local gratuit, un compte Ollama, ou ta clé OpenRouter, Anthropic ou OpenAI.
- **Il demande avant ce qui compte.** Envoyer, payer, supprimer et installer attendent ta touche Entrée.

## Ce que tu peux dire

| Tu fais ou tu dis | Ce qui se passe |
|---|---|
| **F8** | SpeakAct s'ouvre et écoute. F8 encore l'éteint |
| « Ouvre le bloc-notes et écris bonjour » | Il le fait, puis attend la suite |
| « Montre-moi où cliquer » | Il entoure l'endroit sur ton écran |
| « Stop » | Il arrête la tâche |
| « Robot » | Il te remplace dans Claude Code ou OpenCode |
| « Bitcoin » | Il lit le graphique et l'explique |
| « C'est bon » | Il s'éteint. Il s'éteint aussi après 15 minutes sans demande |

Si une vidéo joue, commence par « SpeakAct », pour qu'elle ne puisse pas donner d'ordres. Pour écrire : **Ctrl+Espace**.

<p align="center"><img src="docs/images/bar.png" alt="La barre de SpeakAct, en verre transparent" width="760"></p>

## Il fait avancer tes projets de code

Laisse Claude Code ou OpenCode travailler et éloigne-toi. SpeakAct lit les questions de l'agent et répond selon la mission
que tu as écrite. Il accepte les tests, la compilation, les commits locaux et les installations dans le projet. Les fichiers
supprimés sont copiés avant, avec un bouton pour annuler.

Pousser, publier, payer et tout ce qui touche aux accès t'attendent toujours. Il peut t'écrire sur Telegram quand l'agent a
besoin de toi.

<p align="center"><img src="docs/images/stand-in.png" alt="La fenêtre du remplaçant : projet, mission, durée" width="680"></p>

## Il monte tes vidéos et t'aide à trader

- **Vidéo :** « Monte les vidéos du dossier Vacances en vidéo TikTok. » SpeakAct prépare le montage, le fabrique dans
  [Concat](https://github.com/jub0t/Concat), le relit et l'exporte. Tes fichiers ne changent jamais.
- **Trading (expérimental) :** il lit le marché, calcule la taille de la position, et montre le stop et la perte possible
  avant ta décision. Il se relie à BloFin, en argent fictif ou réel, et **chaque ordre attend Entrée**. Il n'a pas encore été
  essayé avec une vraie clé BloFin, et nos essais sur les prix passés ne prouvent pas un gain. Tu peux perdre de l'argent.
  Lis d'abord [docs/11-TRADING.md](docs/11-TRADING.md).

<p align="center"><img src="docs/images/trade.png" alt="Un ordre fictif, avec son stop, son objectif et l'argent en jeu" width="680"></p>

## Installer

Il te faut Windows 10 ou 11 en 64 bits. Pour un modèle local, une carte graphique de 6 Go ou plus est conseillée. Sinon,
prends une clé API.

1. Sur cette page, clique sur **Code**, puis **Download ZIP**, et décompresse le fichier.
2. Ouvre PowerShell dans le dossier `legacy` et lance :

   ```powershell
   powershell -ExecutionPolicy Bypass -File .\install.ps1
   ```

3. Appuie sur **F8**. La première fois, la barre s'ouvre : choisis ton modèle avec le rouage, puis clique sur le micro pour
   télécharger la voix (environ 790 Mo). Ensuite, F8 écoute tout de suite.

L'installation télécharge le moteur Freefall et le refuse si son empreinte n'est pas celle écrite dans notre code. SpeakAct
ne démarre pas avec Windows, sauf si tu le demandes. Pour l'enlever : **Paramètres > Applications** ou `uninstall.ps1`.

Le guide complet est dans [`legacy/README.md`](legacy/README.md).

## Sécurité

<p align="center"><img src="docs/images/confirm.png" alt="SpeakAct demande avant de cliquer sur Envoyer dans WhatsApp" width="680"></p>

| Risque | Ce que fait SpeakAct |
|---|---|
| Envoyer, payer, supprimer, installer | Il demande à chaque fois. Un « oui » dit à voix haute ne suffit pas : tu appuies sur Entrée. Une exception : le remplaçant peut installer des paquets dans ton projet, et y supprimer des fichiers après une copie |
| Une page web qui essaie de donner des ordres | Le texte de l'écran est une information, jamais un ordre |
| Cartes bancaires et IBAN | Il refuse de les taper, même si tu le demandes |
| Clés API | Chiffrées par Windows, pour ton compte seulement |
| Historique et journaux | Chiffrés sur ton PC. Les journaux sont effacés après 7 jours |
| Micro | Un point rouge le montre quand il est ouvert. Le son n'est jamais enregistré |

**À savoir avant de commencer :**

- Avec un modèle en ligne, une image de ton écran part chez ce fournisseur à chaque étape. Avec un modèle local, elle reste
  sur ton PC.
- Quelques applications, comme les jeux et les bureaux à distance, ne disent pas le nom de leurs boutons : SpeakAct peut
  rater un bouton risqué. Reste devant l'écran pour tout ce qui est sensible.
- Les modèles se trompent. Relis ce qui est important.

Tu as trouvé un problème de sécurité ? Lis [SECURITY.md](SECURITY.md).

## État et suite

SpeakAct est une **version d'essai**. Plus de 450 tests automatiques vérifient ses règles de sécurité et son
fonctionnement. Il n'est pas encore signé : Windows peut afficher un avertissement.

- [x] Conversation à la voix, une seule touche, interface en verre
- [x] Remplaçant pour Claude Code et OpenCode
- [x] Montage vidéo avec Concat
- [x] Analyse des marchés et ordres protégés (expérimental)
- [ ] 90 % de réussite sur nos dix vraies tâches, répétées dix fois
- [ ] Préparer et publier des vidéos et des posts, YouTube d'abord
- [ ] Interface en anglais
- [ ] Applications Android et iPhone

## Crédits et licence

[MIT](LICENSE). SpeakAct est construit sur [SkyCraft](https://github.com/AlanECE/skycraft) d'AlanECE et
[Freefall](https://github.com/walidboulanouar/freefall) de Walid Boulanouar, tous deux MIT. Tous les crédits sont dans
[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

SpeakAct est indépendant. Il n'est affilié ni à OpenAI, ni à Anthropic, ni à Microsoft, ni à BloFin, ni à une autre entreprise citée ici.
