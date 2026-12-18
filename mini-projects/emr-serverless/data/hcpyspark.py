
from pyspark.sql import SparkSession
from pyspark.sql.functions import (
    col, count, sum, avg, when,
    round, year, month, desc
)
from pyspark.sql.types import DecimalType, IntegerType

# ------------------------------------------------
# 1. Initialize Spark
# ------------------------------------------------

spark = SparkSession.builder \
    .appName("HealthcareClaimsProcessing") \
    .getOrCreate()

# ------------------------------------------------
# 2. Define S3 paths
# ------------------------------------------------

input_path = "s3://my-emr-hc-data/healthcare_claims_1000.csv"

output_path = "s3://my-emr-hc-data/processed/"

# ------------------------------------------------
# 3. Read healthcare data
# ------------------------------------------------

df = spark.read \
    .option("header", "true") \
    .option("inferSchema", "true") \
    .csv(input_path)

print("Total input records:", df.count())

# ------------------------------------------------
# 4. Data cleaning and type conversion
# ------------------------------------------------

df = df.withColumn(
    "claim_amount_inr",
    col("claim_amount_inr").cast(DecimalType(14, 2))
).withColumn(
    "approved_amount_inr",
    col("approved_amount_inr").cast(DecimalType(14, 2))
).withColumn(
    "age",
    col("age").cast(IntegerType())
).withColumn(
    "length_of_stay_days",
    col("length_of_stay_days").cast(IntegerType())
).withColumn(
    "admission_date",
    col("admission_date").cast("date")
).withColumn(
    "discharge_date",
    col("discharge_date").cast("date")
)

# Remove invalid records
df = df.filter(
    col("claim_id").isNotNull() &
    col("patient_id").isNotNull() &
    col("hospital_name").isNotNull() &
    col("claim_amount_inr").isNotNull() &
    (col("claim_amount_inr") >= 0) &
    col("age").between(0, 120) &
    col("admission_date").isNotNull() &
    col("discharge_date").isNotNull() &
    (col("discharge_date") >= col("admission_date"))
)

# Remove duplicate claims
df = df.dropDuplicates(["claim_id"])

print("Clean records:", df.count())

# ------------------------------------------------
# 5. Add derived columns
# ------------------------------------------------

df = df.withColumn(
    "claim_year", year(col("admission_date"))
).withColumn(
    "claim_month", month(col("admission_date"))
)

# ------------------------------------------------
# 6. Save cleaned data in Parquet
# ------------------------------------------------

df.write \
    .mode("overwrite") \
    .partitionBy("claim_year", "claim_month") \
    .parquet(output_path + "cleaned_claims/")

print("Cleaned data saved successfully!")

# ------------------------------------------------
# 7. Hospital-wise claim analysis
# ------------------------------------------------

hospital_summary = df.groupBy("hospital_name", "city") \
    .agg(
        count("claim_id").alias("total_claims"),
        round(sum("claim_amount_inr"), 2).alias("total_claim_amount"),
        round(avg("claim_amount_inr"), 2).alias("average_claim_amount"),
        round(avg("length_of_stay_days"), 2).alias("average_stay_days")
    ) \
    .orderBy(desc("total_claim_amount"))

hospital_summary.show(20, truncate=False)

hospital_summary.write \
    .mode("overwrite") \
    .parquet(output_path + "hospital_summary/")

# ------------------------------------------------
# 8. Insurance provider analysis
# ------------------------------------------------

insurance_summary = df.groupBy("insurance_provider") \
    .agg(
        count("claim_id").alias("total_claims"),
        round(sum("claim_amount_inr"), 2).alias("total_claim_amount"),
        round(sum("approved_amount_inr"), 2).alias("total_approved_amount"),
        round(avg("approved_amount_inr"), 2).alias("average_approved_amount")
    )

insurance_summary.show(truncate=False)

insurance_summary.write \
    .mode("overwrite") \
    .parquet(output_path + "insurance_summary/")

# ------------------------------------------------
# 9. Identify rejected claims
# ------------------------------------------------

rejected_claims = df.filter(
    col("claim_status") == "Rejected"
)

print("Rejected claims:", rejected_claims.count())

rejected_claims.write \
    .mode("overwrite") \
    .parquet(output_path + "rejected_claims/")

# ------------------------------------------------
# 10. Identify high-value claims
# ------------------------------------------------

high_value_claims = df.filter(
    col("claim_amount_inr") > 100000
)

print("High-value claims:", high_value_claims.count())

high_value_claims.write \
    .mode("overwrite") \
    .parquet(output_path + "high_value_claims/")

# ------------------------------------------------
# 11. Display top five hospitals
# ------------------------------------------------

print("Top 5 Hospitals by Claim Amount")

hospital_summary.orderBy(
    desc("total_claim_amount")
).show(5, truncate=False)

# ------------------------------------------------
# 12. Stop Spark
# ------------------------------------------------

spark.stop()

print("Healthcare ETL Job Completed Successfully!")
