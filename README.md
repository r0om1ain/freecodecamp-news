# freecodecamp-news scraper

Projet de scraping automatise de `https://www.freecodecamp.org/news/`.

Le projet fait uniquement ces etapes :

1. Lire la page News avec `BeautifulSoup` pour recuperer les articles visibles.
2. Si necessaire, utiliser `Selenium` sur le bouton `Load More Articles` pour charger plus d'articles.
3. Ouvrir chaque article avec `Selenium` pour extraire :
   - `title`
   - `url`
   - `publication_date`
   - `guid`
   - `source`
   - `author`
   - `content`
   - `tags`
   - `scraped_at`
4. Exporter les resultats dans :
   - `data/processed/freecodecamp_articles_YYYY-MM-DD.csv`
   - `data/processed/freecodecamp_articles_YYYY-MM-DD.xlsx`
5. Lire le `xlsx`, appeler un LLM local via Ollama pour resumer chaque article.
6. Sauvegarder les donnees enrichies (article + resume) dans SQLite :
   - `data/freecodecamp_articles.db`
   - table `articles_summaries`

## Limite par defaut

- `25` articles maximum par execution.

## Planification (CRON applicatif)

Le script est planifie tous les jours a `08:00` (timezone `Europe/Paris`) via APScheduler.

## Installation

```bash
python -m venv .venv
source .venv/bin/activate
# Windows: .venv\Scripts\Activate.ps1

python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

## Ollama local

Le pipeline suppose qu'Ollama est lance localement sur `http://127.0.0.1:11434`.

Exemple :

```bash
ollama serve
ollama pull llama3.1:8b
```

## Lancement

- Mode planifie (par defaut) :

```bash
python main.py
```

- Mode execution immediate :

```bash
python main.py --mode once
```

- Changer la limite d'articles :

```bash
python main.py --mode once --max-articles 25
```

- Changer le modele Ollama :

```bash
python main.py --mode once --ollama-model llama3.1:8b
```

- Lancer seulement le scraping/export (sans resume LLM) :

```bash
python main.py --mode once --skip-llm
```

- Analyser un `xlsx` existant avec Ollama puis inserer en SQL :

```bash
python main.py --mode summarize --xlsx-path data/processed/freecodecamp_articles_2026-04-30.xlsx
```

- Analyser automatiquement le dernier `xlsx` du dossier `data/processed` :

```bash
python main.py --mode summarize
```
