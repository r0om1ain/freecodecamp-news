import pandas as pd
from config import PROCESSED_DIR

files = sorted(PROCESSED_DIR.glob("freecodecamp_articles_*.csv"))
if not files:
    raise FileNotFoundError("Lance d'abord main.py --mode once")

df = pd.concat([pd.read_csv(f) for f in files], ignore_index=True).drop_duplicates(subset=["url"])

print("Nombre d'articles :", len(df))
print("\nTop auteurs :")
print(df["author"].fillna("Auteur inconnu").value_counts().head(10))

print("\nStatistiques word_count :")
print(df["word_count"].describe())

print("\nTags les plus fréquents :")
tags = df["rss_tags"].fillna("").str.split(", ").explode()
print(tags[tags != ""].value_counts().head(15))

print("\nArticles les plus longs :")
print(df.sort_values("word_count", ascending=False)[["title", "author", "word_count", "url"]].head(10))
