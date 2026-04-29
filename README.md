# Projet Web Scraping — freeCodeCamp

Sujet : veille automatisée des articles freeCodeCamp News.

## Objectif métier

Collecter quotidiennement les articles freeCodeCamp pour analyser :
- les sujets tech les plus fréquents ;
- les auteurs les plus actifs ;
- la longueur moyenne des articles ;
- les tendances par tags ;
- une classification thématique simple des articles.

## Missions couvertes

### Mission 1 — Collecte
- BeautifulSoup : parsing du flux RSS et des pages articles.
- Selenium : récupération complémentaire des liens visibles sur la page News.
- Threading : scraping parallèle des articles.

### Mission 2 — Automatisation et stockage
- APScheduler : exécution quotidienne à 08:00.
- Dédoublonnage par URL.
- Stockage CSV, Excel, SQLite et Parquet.
- Transfert HDFS si Hadoop est disponible.

### Mission 3 — Analyse et prédiction
- Analyse Pandas.
- Analyse Spark sur fichiers Parquet.
- Modèle de classification : TF-IDF + Logistic Regression.

## Installation

```bash
python -m venv .venv
source .venv/bin/activate
# Windows : .venv\Scripts\Activate.ps1

python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

## Lancer le scraping

```bash
python main.py --mode once
```

## Lancer la collecte quotidienne

```bash
python main.py --mode schedule
```

## Analyse

```bash
python analysis_pandas.py
python analysis_spark.py
python train_model.py
```

## Fichiers générés

```text
data/processed/freecodecamp_articles_YYYY-MM-DD.csv
data/processed/freecodecamp_articles_YYYY-MM-DD.xlsx
data/processed/freecodecamp_articles_YYYY-MM-DD.parquet
data/freecodecamp.db
logs/anomalies.log
```

## Questions métiers proposées

1. Quels tags reviennent le plus souvent ?
2. Quels auteurs publient le plus ?
3. Quelle est la longueur moyenne des articles ?
4. Quels articles sont les plus longs ?
5. Peut-on prédire une thématique à partir du titre, des tags et du contenu ?
