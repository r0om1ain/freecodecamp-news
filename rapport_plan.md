# Plan de rapport

## 1. Introduction
Projet de veille automatisée sur freeCodeCamp News.

## 2. Architecture
RSS -> BeautifulSoup -> Threading -> DataFrame -> CSV/Excel/SQLite/Parquet -> HDFS optionnel -> Spark/Pandas -> Modèle IA.

## 3. Technologies
Python, BeautifulSoup, Selenium, Threading, Pandas, PySpark, APScheduler, SQLite, HDFS, Scikit-learn.

## 4. Modèle
Classification thématique des articles : python, javascript, web, data, devops, other.

## 5. Limites
Volume de données limité au début ; HDFS dépend de l'environnement local ; les tags RSS peuvent être incomplets.
