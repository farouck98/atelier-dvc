# Atelier DVC - Telco Customer Churn

Versionner un dataset et un modèle avec DVC, puis décrire un pipeline
reproductible `prepare → train → evaluate`.

Environnement : **Windows 11, PowerShell**, Python 3.14.11 (le kit a été testé en 3.12, tout fonctionne en 3.14). Toutes les commandes
se lancent depuis la racine du dépôt (`atelier-dvc\`), avec le venv activé.

## 1. Environnement

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Vérifier :

```powershell
dvc version
kaggle --version
```

## 2. Dataset

Dataset public Kaggle `blastchar/telco-customer-churn` : 7 043 clients,
21 colonnes, cible `Churn` (environ 26,5 % de positifs).

```powershell
New-Item -ItemType Directory -Force data\raw
kaggle datasets download -d blastchar/telco-customer-churn -p data/raw --unzip
Move-Item data\raw\WA_Fn-UseC_-Telco-Customer-Churn.csv data\raw\telco_churn.csv
```

Alternative utilisée : copie fournie dans le kit, déplacée au même chemin
`data\raw\telco_churn.csv`.

Vérifier :

```powershell
(Get-Content data\raw\telco_churn.csv).Count      # 7044 = 7043 lignes + en-tête
Get-Content data\raw\telco_churn.csv -TotalCount 5
```

## 3. Exécution sans DVC

```powershell
python src/prepare.py
python src/train.py
python src/evaluate.py
Get-Content metrics.json
```

## 4. Mise sous DVC

Le dépôt a été créé sur GitHub puis cloné : il est déjà un dépôt Git,
`git init` n'est donc pas nécessaire.

### Étape 2 - Initialiser DVC

```powershell
git init                 # inutile ici : dépôt cloné depuis GitHub
dvc init
git add .dvc/ .dvcignore
git commit -m "chore: initialise DVC"
```

### Étape 3 - Configurer le remote

`/tmp` n'existant pas sous Windows, le remote est placé dans `C:\dvc-storage`,
en dehors du dépôt.

```powershell
New-Item -ItemType Directory -Force C:\dvc-storage
dvc remote add -d local C:\dvc-storage
dvc remote list
git add .dvc/config
git commit -m "chore: configure le remote DVC local"
```

### Étape 4 - Versionner le dataset

```powershell
dvc add data/raw/telco_churn.csv
git add data/raw/telco_churn.csv.dvc data/raw/.gitignore
git commit -m "data: versionne le dataset Telco"
dvc push
```

Vérification :

```powershell
dvc status -c
Get-Content data\raw\telco_churn.csv.dvc
git check-ignore -v data/raw/telco_churn.csv
```

### Étape 5 - Versionner le premier modèle

```powershell
python src/prepare.py
python src/train.py
dvc add models/model.pkl
git add models/model.pkl.dvc models/.gitignore
git commit -m "model: versionne le premier modèle"
dvc push
```

### Étape 6 - Passer au pipeline

Avant de déclarer `models/model.pkl` comme sortie de l'étape `train`, retirer
son suivi par `dvc add` (un artefact est suivi soit par `dvc add`, soit comme
sortie d'une étape, jamais les deux) :

```powershell
dvc remove models/model.pkl.dvc
```

Puis créer `dvc.yaml` à partir de l'exemple :

```powershell
Copy-Item dvc.yaml.example dvc.yaml
```

Contenu de `dvc.yaml` :

- prepare : `cmd: python src/prepare.py`,
  `deps: [src/prepare.py, data/raw/telco_churn.csv]`,
  `params: [prepare.test_size, prepare.random_state]`,
  `outs: [data/processed]`
- train : `cmd: python src/train.py`,
  `deps: [src/train.py, data/processed/train.csv]`,
  `params: [train.n_estimators, train.max_depth, train.random_state]`,
  `outs: [models/model.pkl]`
- evaluate : `cmd: python src/evaluate.py`,
  `deps: [src/evaluate.py, models/model.pkl, data/processed/test.csv]`,
  `metrics: [metrics.json]` (avec `cache: false`),
  `plots: [reports/confusion_matrix.png]`

Exécuter le pipeline :

```powershell
dvc repro
dvc metrics show
git add dvc.yaml dvc.lock metrics.json data/.gitignore models/.gitignore reports/.gitignore
git add models/model.pkl.dvc     # enregistre la suppression du .dvc
git commit -m "pipeline: premier run DVC"
dvc push
```

Contrôles :

```powershell
dvc dag
dvc status
dvc status -c
```

### Étape 7 - Démontrer la reproductibilité

Modifier `train.n_estimators` dans `params.yaml` (200 → 400), puis :

```powershell
(Get-Content params.yaml) -replace 'n_estimators: 200', 'n_estimators: 400' | Set-Content params.yaml
dvc params diff
dvc repro
dvc metrics diff
git add params.yaml dvc.lock metrics.json
git commit -m "exp: n_estimators 200 -> 400"
dvc push
```

Observation :

- `prepare` n'est **pas** rejouée : aucune de ses dépendances ni de ses
  paramètres n'a changé par rapport à `dvc.lock`.
- `train` est rejouée : elle déclare `train.n_estimators`, qui a changé.
- `evaluate` est rejouée : sa dépendance `models/model.pkl` a un nouveau hash.
  Le changement se propage en cascade dans le DAG.

## 5. Commandes DVC essentielles

- `dvc init` : initialise DVC dans le dépôt Git (crée `.dvc/` et `.dvcignore`)
- `dvc remote add` : déclare un stockage distant (`-d` le marque par défaut)
- `dvc remote list` : liste les remotes configurés et leur chemin
- `dvc add` : fait suivre un fichier ou dossier par DVC (copie dans le cache, crée le `.dvc` et le `.gitignore`)
- `dvc remove` : retire le suivi DVC d'un fichier (supprime le `.dvc`, garde le fichier)
- `dvc push` : envoie le contenu du cache local vers le remote
- `dvc pull` : récupère depuis le remote les fichiers référencés par les `.dvc` / `dvc.lock`
- `dvc status` : indique si les données et les étapes sont à jour par rapport à `dvc.lock` (`-c` : compare cache et remote)
- `dvc repro` : exécute le pipeline en ne rejouant que les étapes dont une dépendance ou un paramètre a changé
- `dvc dag` : affiche le graphe des étapes et de leurs dépendances
- `dvc metrics show` : affiche les métriques déclarées dans le pipeline
- `dvc metrics diff` : compare les métriques du workspace avec celles d'un commit (par défaut HEAD)

## 6. Dépannage

- Erreur : `dvc remote list` et `dvc config core.remote` ne renvoient rien
  Contexte : étape 3, après la création du dossier `C:\dvc-storage`
  Cause : le dossier a été créé, mais `dvc remote add` n'avait pas été lancé
  Solution : `dvc remote add -d local C:\dvc-storage`, puis commiter `.dvc/config`

- Erreur : remote incomplet (dataset absent de `C:\dvc-storage`)
  Contexte : étape 4, `git push` fait mais `dvc push` oublié
  Cause : Git et DVC se poussent séparément ; GitHub ne contient que le `.dvc` (le hash)
  Solution : lancer `dvc push` (envoie tout ce qui manque), vérifier avec `dvc status -c`

- Erreur : `DVC failed to load some metrics for following revisions: ''`
  Contexte : étape 6, `dvc metrics show`
  Cause : `metrics.json` absent du workspace, l'étape `evaluate` n'avait pas été exécutée
  Solution : relancer `dvc repro` jusqu'à `evaluate`, puis `dvc metrics show`

- Erreur : `/tmp/dvc-storage` introuvable
  Contexte : étape 3 sous Windows
  Cause : `/tmp` n'existe pas sous Windows
  Solution : utiliser un chemin Windows, `C:\dvc-storage`

- Erreur : `WARNING: Unable to find 'less' in the PATH`
  Contexte : `dvc dag` sous Windows
  Cause : pas de pager `less` sous Windows
  Solution : sans effet, le graphe s'affiche directement ; avertissement ignoré

## 7. Journal de bord

- Version de DVC : 3.67.1 (pip), Python 3.14.11, cache en hardlink sur NTFS
- Version du client Kaggle : Kaggle CLI 2.2.5
- Date de récupération du dataset : 17/12/2026 (copie fournie dans le kit)
- Nombre de lignes et de colonnes du CSV : 7 043 lignes, 21 colonnes
- Remote configuré (nom, chemin) : `local`, `C:\dvc-storage` (par défaut)
- Hash DVC du dataset : md5 `3b0bfab28a8101b4e4fdd08025a5c235` (970 457 octets)
- Hash DVC du modèle, ou étape qui le produit : produit par l'étape `train` (hash dans `dvc.lock`)
- Commande unique de reproduction du pipeline : `dvc repro`
- Métrique principale retenue : F1 (classes déséquilibrées, ~26,5 % de churn), ROC AUC en complément
- Paramètre modifié pour la démonstration : `train.n_estimators` (200 → 400)
- Étape rejouée après modification : `train`, puis `evaluate`
- Étape non rejouée après modification : `prepare`