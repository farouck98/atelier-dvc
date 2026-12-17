# Atelier DVC — README à trous

Compléter les commandes au fur et à mesure de l’atelier. Une commande
correctement complétée doit s’exécuter sans erreur dans le terminal.

## 1. Environnement

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r ____________
```

Vérifier :

```bash
____ version
kaggle ____
```

## 2. Dataset

```bash
mkdir -p data/____
kaggle datasets download -d ______________________________ -p data/raw --unzip
mv data/raw/WA_Fn-UseC_-Telco-Customer-Churn.csv data/raw/____________.csv
```

Vérifier :

```bash
wc -____ data/raw/telco_churn.csv
head -n ____ data/raw/telco_churn.csv
```

## 3. Exécution sans DVC

```bash
python src/________.py
python src/________.py
python src/________.py
cat ________.json
```

## 4. Mise sous DVC

### Étape 2 — Initialiser DVC

```bash
git ____
dvc ____
git add .____/ .dvcignore
git commit -m "chore: initialise DVC"
```

### Étape 3 — Configurer le remote

```bash
mkdir -p /tmp/____________
dvc remote ____ -d local /tmp/____________
dvc remote ____
```

### Étape 4 — Versionner le dataset

```bash
dvc ____ data/raw/telco_churn.csv
git add data/raw/telco_churn.csv.____ data/raw/.gitignore
git commit -m "data: versionne le dataset Telco"
dvc ____
```

Vérification :

```bash
dvc ________
cat data/raw/telco_churn.csv.____
```

### Étape 5 — Versionner le premier modèle

```bash
python src/________.py
python src/________.py
dvc ____ models/model.pkl
git add models/model.pkl.____ models/.gitignore
git commit -m "model: versionne le premier modèle"
dvc ____
```

### Étape 6 — Passer au pipeline

Avant de déclarer models/model.pkl comme sortie de l’étape train, retirer son
suivi par dvc add :

```bash
dvc ________ models/model.pkl.dvc
```

Puis créer dvc.yaml à partir de l’exemple :

```bash
cp dvc.yaml.________ dvc.yaml
```

Dans dvc.yaml, compléter les trois étapes. Pour chaque étape, indiquer :

- la commande : cmd: python src/________.py
- les dépendances : deps: [src/________.py, ________]
- les paramètres utilisés : params: [________.________, …]
- les sorties : outs: [________] ou metrics: [________]

Exécuter le pipeline :

```bash
dvc ________
dvc metrics ________
git add dvc.yaml dvc.________ metrics.json data/.gitignore models/.gitignore reports/.gitignore
git commit -m "pipeline: premier run DVC"
```

### Étape 7 — Démontrer la reproductibilité

Modifier train.n_estimators dans params.yaml, par exemple 200 → 400, puis :

```bash
dvc ________
dvc metrics ________
```

Observer : quelle étape est rejouée ? laquelle ne l’est pas ? pourquoi ?

## 5. Commandes DVC essentielles

Compléter la description de chaque commande :

- dvc init : ________________________________________________
- dvc remote add : ________________________________________________
- dvc remote list : ________________________________________________
- dvc add : ________________________________________________
- dvc remove : ________________________________________________
- dvc push : ________________________________________________
- dvc pull : ________________________________________________
- dvc status : ________________________________________________
- dvc repro : ________________________________________________
- dvc dag : ________________________________________________
- dvc metrics show : ________________________________________________
- dvc metrics diff : ________________________________________________

## 6. Dépannage — à compléter quand l’erreur survient

Noter ici les erreurs rencontrées et la solution appliquée. Ne pas anticiper :
les erreurs font partie de l’apprentissage.

- Erreur : ________________________________________________
  Contexte : ________________________________________________
  Cause : ________________________________________________
  Solution : ________________________________________________

- Erreur : ________________________________________________
  Contexte : ________________________________________________
  Cause : ________________________________________________
  Solution : ________________________________________________

## 7. Journal de bord

- Version de DVC :
- Version du client Kaggle :
- Date de téléchargement du dataset :
- Nombre de lignes et de colonnes du CSV :
- Remote configuré (nom, chemin) :
- Hash DVC du dataset :
- Hash DVC du modèle, ou étape qui le produit :
- Commande unique de reproduction du pipeline :
- Métrique principale retenue :
- Paramètre modifié pour la démonstration :
- Étape rejouée après modification :
- Étape non rejouée après modification :