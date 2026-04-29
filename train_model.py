import pandas as pd
from config import PROCESSED_DIR
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report, accuracy_score

def infer_topic(title, tags):
    text = f"{title or ''} {tags or ''}".lower()
    rules = {
        "python": ["python", "django", "flask", "pandas", "numpy"],
        "javascript": ["javascript", "typescript", "react", "node", "vue"],
        "web": ["html", "css", "frontend", "web", "tailwind"],
        "data": ["data", "sql", "machine learning", "ai", "deep learning"],
        "devops": ["docker", "kubernetes", "linux", "aws", "cloud"],
    }
    for topic, words in rules.items():
        if any(w in text for w in words):
            return topic
    return "other"

files = sorted(PROCESSED_DIR.glob("freecodecamp_articles_*.csv"))
if not files:
    raise FileNotFoundError("Lance d'abord main.py --mode once")

df = pd.concat([pd.read_csv(f) for f in files], ignore_index=True).drop_duplicates(subset=["url"])
df["topic"] = df.apply(lambda r: infer_topic(r.get("title"), r.get("rss_tags")), axis=1)
df["text_features"] = df["title"].fillna("") + " " + df["rss_tags"].fillna("") + " " + df["content"].fillna("")

if len(df) < 10 or df["topic"].nunique() < 2:
    print("Pas assez de données variées pour un modèle fiable.")
    print(df["topic"].value_counts())
else:
    class_counts = df["topic"].value_counts()
    n_classes = df["topic"].nunique()
    test_size = max(0.3, n_classes / len(df))

    can_stratify = (
        len(df) >= n_classes * 2
        and class_counts.min() >= 2
    )

    X_train, X_test, y_train, y_test = train_test_split(
        df["text_features"],
        df["topic"],
        test_size=test_size,
        random_state=42,
        stratify=df["topic"] if can_stratify else None
    )

    model = Pipeline([
        ("tfidf", TfidfVectorizer(max_features=2000, stop_words="english")),
        ("clf", LogisticRegression(max_iter=1000))
    ])

    model.fit(X_train, y_train)
    pred = model.predict(X_test)

    print("Accuracy :", accuracy_score(y_test, pred))
    print(classification_report(y_test, pred))
