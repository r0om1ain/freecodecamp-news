from pyspark.sql import SparkSession
from pyspark.sql.functions import col, count, avg, round as spark_round, explode, split
from config import PROCESSED_DIR

files = sorted(PROCESSED_DIR.glob("freecodecamp_articles_*.parquet"))
if not files:
    raise FileNotFoundError("Lance d'abord main.py --mode once")

spark = SparkSession.builder.appName("FreeCodeCampAnalysis").getOrCreate()
df = spark.read.parquet(*[str(f) for f in files]).dropDuplicates(["url"])

print("Nombre d'articles :", df.count())

df.groupBy("author").agg(count("*").alias("nb_articles")) \
  .orderBy(col("nb_articles").desc()) \
  .show(10, truncate=False)

df.groupBy("author") \
  .agg(spark_round(avg("word_count"), 2).alias("word_count_moyen")) \
  .orderBy(col("word_count_moyen").desc()) \
  .show(10, truncate=False)

df_tags = df.withColumn("tag", explode(split(col("rss_tags"), ", ")))
df_tags.filter(col("tag") != "") \
  .groupBy("tag").agg(count("*").alias("nb")) \
  .orderBy(col("nb").desc()) \
  .show(20, truncate=False)

spark.stop()
