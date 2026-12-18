
import sys

from awsglue.utils import getResolvedOptions
from awsglue.context import GlueContext
from awsglue.job import Job

from pyspark.context import SparkContext
from pyspark.sql import functions as F
from pyspark.sql.window import Window
from pyspark.sql.types import (
    DecimalType,
    IntegerType,
    TimestampType
)

# --------------------------------------------------
# 1. Job parameters
# --------------------------------------------------

args = getResolvedOptions(
    sys.argv,
    [
        "JOB_NAME",
        "INPUT_PATH",
        "CONNECTION_NAME",
        "TARGET_TABLE"
    ]
)

input_path = args["INPUT_PATH"]
connection_name = args["CONNECTION_NAME"]
target_table = args["TARGET_TABLE"]

# --------------------------------------------------
# 2. Initialize Glue and Spark
# --------------------------------------------------

sc = SparkContext()
glueContext = GlueContext(sc)
spark = glueContext.spark_session

job = Job(glueContext)
job.init(args["JOB_NAME"], args)

# --------------------------------------------------
# 3. Read all CSV files from S3
# --------------------------------------------------

df = (
    spark.read
    .option("header", "true")
    .option("recursiveFileLookup", "true")
    .csv(input_path)
)

print("Total input records:", df.count())

# --------------------------------------------------
# 4. Data type conversions
# --------------------------------------------------

df = (
    df
    .withColumn("order_date", F.to_date("order_date"))
    .withColumn(
        "updated_at",
        F.to_timestamp("updated_at")
    )
    .withColumn(
        "quantity",
        F.col("quantity").cast(IntegerType())
    )
    .withColumn(
        "unit_price",
        F.col("unit_price").cast(DecimalType(18, 2))
    )
    .withColumn(
        "discount_pct",
        F.col("discount_pct").cast(DecimalType(5, 2))
    )
)

# --------------------------------------------------
# 5. Remove invalid records
# --------------------------------------------------

df_clean = df.filter(
    F.col("sales_id").isNotNull() &
    F.col("order_id").isNotNull() &
    F.col("order_date").isNotNull() &
    F.col("quantity").isNotNull() &
    F.col("unit_price").isNotNull() &
    F.col("discount_pct").isNotNull() &
    (F.col("quantity") > 0) &
    (F.col("unit_price") >= 0) &
    (F.col("discount_pct") >= 0) &
    (F.col("discount_pct") <= 1)
)

print("Records after validation:", df_clean.count())

# --------------------------------------------------
# 6. Deduplicate using sales_id
# Keep latest updated_at record
# --------------------------------------------------

window_spec = (
    Window
    .partitionBy("sales_id")
    .orderBy(
        F.col("updated_at").desc_nulls_last()
    )
)

df_dedup = (
    df_clean
    .withColumn(
        "row_num",
        F.row_number().over(window_spec)
    )
    .filter(F.col("row_num") == 1)
    .drop("row_num")
)

print("Records after deduplication:", df_dedup.count())

# --------------------------------------------------
# 7. Calculate sales metrics
# --------------------------------------------------

df_sales = (
    df_dedup
    .withColumn(
        "gross_sales",
        F.col("quantity") * F.col("unit_price")
    )
    .withColumn(
        "total_discount",
        F.col("gross_sales") * F.col("discount_pct")
    )
    .withColumn(
        "net_sales",
        F.col("gross_sales") - F.col("total_discount")
    )
)

# --------------------------------------------------
# 8. Aggregate sales by month, region, category
# --------------------------------------------------

df_summary = (
    df_sales
    .withColumn(
        "sales_month",
        F.trunc(F.col("order_date"), "month")
    )
    .groupBy(
        "sales_month",
        "region",
        "product_category"
    )
    .agg(
        F.countDistinct("sales_id")
            .alias("total_sales_records"),

        F.countDistinct("order_id")
            .alias("total_orders"),

        F.sum("quantity")
            .alias("total_quantity"),

        F.sum("gross_sales")
            .cast(DecimalType(18, 2))
            .alias("gross_sales"),

        F.sum("total_discount")
            .cast(DecimalType(18, 2))
            .alias("total_discount"),

        F.sum("net_sales")
            .cast(DecimalType(18, 2))
            .alias("net_sales")
    )
)

print("Aggregated records:", df_summary.count())

df_summary.show(20, truncate=False)

# --------------------------------------------------
# 9. Get PostgreSQL credentials from Glue connection
# --------------------------------------------------

jdbc_conf = glueContext.extract_jdbc_conf(
    connection_name
)

jdbc_url = jdbc_conf["url"]
db_user = jdbc_conf["user"]
db_password = jdbc_conf["password"]

# --------------------------------------------------
# 10. Truncate target table before full refresh
# --------------------------------------------------

jvm = spark._sc._gateway.jvm

db_connection = jvm.java.sql.DriverManager.getConnection(
    jdbc_url,
    db_user,
    db_password
)

statement = db_connection.createStatement()

try:
    statement.execute(
        f"TRUNCATE TABLE {target_table}"
    )
finally:
    statement.close()
    db_connection.close()

# --------------------------------------------------
# 11. Write aggregated output to PostgreSQL
# --------------------------------------------------

(
    df_summary.write
    .format("jdbc")
    .option("url", jdbc_url)
    .option("dbtable", target_table)
    .option("user", db_user)
    .option("password", db_password)
    .option("driver", "org.postgresql.Driver")
    .option("batchsize", "1000")
    .mode("append")
    .save()
)

print("Sales summary successfully loaded into PostgreSQL!")

job.commit()