# Mettre le site en ligne

Sur un ordinateur, sans écrire de code. Les parties A et B suffisent pour avoir un site. La partie C ajoute la veille automatique.

## A. Préparer GitHub

1. Créez un compte gratuit sur github.com. Le nom du compte apparaîtra dans l'adresse du site.
2. En haut à droite : « + », puis « New repository ».
3. Nom : `dendrite`. Choisissez **Public**. Cochez l'ajout d'un fichier README. Validez avec « Create repository ».
4. Dans le dépôt : Settings, puis Pages. Sous « Source », choisissez **GitHub Actions**.

## B. Déposer le site

1. Décompressez `site-tnd.zip` et ouvrez le dossier `site-tnd`.
2. Sur Mac, appuyez sur Cmd + Maj + point pour voir le dossier caché `.github`.
3. Dans le dépôt : « Add file », puis « Upload files ». Glissez **tout le contenu** du dossier `site-tnd`, pas le dossier lui-même.
4. Cliquez sur « Commit changes ».
5. Ouvrez l'onglet Actions. Quand la ligne en cours devient verte, le site est en ligne à `https://VOTRE-COMPTE.github.io/dendrite/`.

Si l'onglet Actions reste vide, le dossier `.github` manque : « Add file », « Create new file », nom `.github/workflows/site.yml`, puis collez le contenu du fichier `site.yml` de l'archive.

## C. Activer la veille automatique

1. Sur platform.claude.com, créez un compte, ajoutez du crédit (5 $ minimum), fixez une limite de dépense mensuelle et créez une clé API. Ce compte est distinct de l'abonnement Claude.
2. Dans le dépôt : Settings, « Secrets and variables », Actions, « New repository secret ». Nom : `ANTHROPIC_API_KEY`. Valeur : la clé.
3. Ajoutez de même `NCBI_EMAIL`, avec votre adresse e-mail (PubMed s'en sert en cas de problème).
4. Onglet Actions, « Site », « Run workflow », « Chercher de nouvelles études ». Le week-end, choisissez aussi un trouble dans la liste.

Ne mettez jamais la clé dans un fichier du dépôt : il est public.

# Modifier votre page ou les réglages

Dans le dépôt, ouvrez `config.json`, cliquez sur le crayon, modifiez entre les guillemets, puis « Commit changes ». Un champ vide n'apparaît pas sur le site. Pour fermer la liste d'attente, remplacez `"ouverte": true` par `"ouverte": false`.

# Relire un article

Le numéro d'un article est à la fin de son adresse (`#a-42940735` donne `42940735`).

Actions, « Site », **Run workflow**, puis choisissez :

- **Marquer comme relu** : la mention « Relu » s'affiche. Une note visible est possible.
- **Retirer du site** : l'article disparaît.

Les sujets sensibles (médicaments, suicide, vaccins…) ne paraissent pas avant votre accord. Leur texte est en bas de la page de l'exécution du jour, dans l'onglet Actions. Le dépôt étant public, ces brouillons y restent consultables.

`lye2025` (TDI, avec un volet médicaments) est livré en attente : ce sera votre première relecture.

Pour corriger un texte : ouvrez `articles/NUMERO.json`, cliquez sur le crayon, enregistrez. Le site se met à jour.

# Réglages utiles (config.json)

| Réglage | Effet |
|---|---|
| `calendrier` | Le trouble de chaque jour. `""` : pas d'article ce jour-là |
| `jours_a_explorer` | Ancienneté maximale des études cherchées (30 jours) |
| `note_minimale` | Plus haut : plus sélectif. À baisser si une rubrique reste vide |
| `retenir_les_sujets_sensibles` | `false` pour tout publier sans attendre |
| `modele_claude` | Modèle utilisé pour rédiger |

# Ce qui reste à surveiller

- Les contrôles repèrent un chiffre inventé, pas une phrase fausse. Seule la relecture le fait.
- La note de tri sert à choisir, elle ne mesure pas la qualité d'une étude.
- Le robot ne lit que le résumé. Lisez l'article complet avant de marquer « Relu ».
- Ne recopiez pas les résumés d'origine sur le site : ils peuvent être protégés.
