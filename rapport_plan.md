# Plan de rapport

## 1. Introduction
Pipeline de veille automatisee des articles freeCodeCamp News.

## 2. Architecture retenue
News page -> BS4 (articles visibles) -> Selenium (navigation article + load more si besoin) -> DataFrame -> CSV/XLSX -> Ollama local (resume) -> SQLite (table exploitable).

## 3. Donnees collectees
title, url, publication_date, guid, source, author, content, tags, scraped_at + summary, summary_model, summary_created_at, summary_status.

## 4. Automatisation
Execution quotidienne a 08:00 (Europe/Paris) avec APScheduler.

## 5. Limites
Le champ guid n'est plus fourni par RSS; il est genere a partir de l'URL (hash SHA1). La qualite du resume depend du modele Ollama local.
