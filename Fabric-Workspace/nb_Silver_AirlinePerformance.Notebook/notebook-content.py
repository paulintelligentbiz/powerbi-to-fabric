# Fabric notebook source

# METADATA ********************

# META {
# META   "kernel_info": {
# META     "name": "synapse_pyspark"
# META   }
# META }

# CELL ********************

# Fabric notebook: nb_Silver_AirlinePerformance
# 04 Transform Silver - lh_Bronze.airline_performance -> lh_Silver.airline_performance, and generate lh_Silver.flight_date.
# Reproduces the Power Query logic of the local-files model ('Airline Performance' partition, 'Flight Date' partition,
# and the DAX calculated columns Time of Day / Time of Day Order / Month short, materialized because Direct Lake
# cannot use calculated columns).

from pyspark.sql import functions as F

WS = "a909d72c-b4bd-4397-beec-c93281c799b2"
# a909d72c-b4bd-4397-beec-c93281c799b2, 8e760719-e147-40c8-b51f-a5729ee75f4c / fbe5e34a-cf62-40ac-bb3b-8e575782d516 / 3daf9b30-e634-42a9-b3eb-806ad0cf73cc are replaced with the lakehouse ids by Fabric/deploy_notebook.py at deploy time
BRONZE = f"abfss://{WS}@onelake.dfs.fabric.microsoft.com/8e760719-e147-40c8-b51f-a5729ee75f4c/Tables"
SILVER = f"abfss://{WS}@onelake.dfs.fabric.microsoft.com/fbe5e34a-cf62-40ac-bb3b-8e575782d516/Tables"

# Timestamps on the Power BI base date 1899-12-30 predate the Gregorian switch handling in Parquet; write them as-is.
spark.conf.set("spark.sql.parquet.datetimeRebaseModeInWrite", "CORRECTED")
spark.conf.set("spark.sql.parquet.int96RebaseModeInWrite", "CORRECTED")

src = spark.read.format("delta").load(f"{BRONZE}/airline_performance")

def hhmm_to_timestamp(col_name):
    """Power Query steps: Fix Midnight (2400 -> 0000), Pad Time Values (4 chars), Convert Time Values,
    then datetime on base date 1899-12-30 (the model stores these columns as dateTime)."""
    v = F.trim(F.col(col_name))
    v = F.when((v.isNull()) | (v == ""), None).otherwise(v)
    v = F.regexp_replace(v, "^2400$", "0000")
    v = F.lpad(v, 4, "0")
    return F.to_timestamp(F.concat(F.lit("1899-12-30 "), v), "yyyy-MM-dd HHmm")

def to_int(col_name):
    v = F.trim(F.col(col_name))
    return F.when((v.isNull()) | (v == ""), None).otherwise(v.cast("int"))

def to_text(col_name):
    v = F.trim(F.col(col_name))
    return F.when((v.isNull()) | (v == ""), None).otherwise(v)

silver = src.select(
    to_text("Carrier").alias("carrier_code"),
    to_int("Flight Num").alias("flight_number"),
    to_text("Origin").alias("origin_airport_code"),
    to_text("Dest").alias("destination_airport_code"),
    F.to_date(F.trim(F.col("Flight Date")), "yyyyMMdd").alias("flight_date"),
    hhmm_to_timestamp("Scheduled Dep Time").alias("scheduled_dep_time"),
    hhmm_to_timestamp("Actual Dep Time").alias("actual_dep_time"),
    hhmm_to_timestamp("Scheduled Arr Time").alias("scheduled_arr_time"),
    hhmm_to_timestamp("Actual Arr Time").alias("actual_arr_time"),
    to_int("Scheduled Elapse Time").alias("scheduled_elapsed_minutes"),
    to_int("Gate to Gate Time").alias("gate_to_gate_minutes"),
    to_int("Dep Delay").alias("dep_delay_minutes"),
    to_int("Arr Delay").alias("arr_delay_minutes"),
    to_int("Elapsed Time").alias("elapsed_minutes"),
    hhmm_to_timestamp("Wheels Off Time").alias("wheels_off_time"),
    hhmm_to_timestamp("Wheels On Time").alias("wheels_on_time"),
    to_text("Tail Num").alias("tail_number"),
    to_int("Taxi Out").alias("taxi_out_minutes"),
    to_int("Taxi In").alias("taxi_in_minutes"),
    to_int("Air Time").alias("air_minutes"),
    to_text("Cancellation Code").alias("cancellation_code"),
    to_int("Carrier Delay").alias("carrier_delay_minutes"),
    to_int("Weather Delay").alias("weather_delay_minutes"),
    to_int("NAS Delay").alias("nas_delay_minutes"),
    to_int("Security Delay").alias("security_delay_minutes"),
    to_int("Late Arriving Delay").alias("late_arriving_delay_minutes"),
)

# Derived columns (were DAX calculated columns 'Time of Day' and 'Time of Day Order')
dep_hour = F.hour("scheduled_dep_time")
silver = (silver
    .withColumn("time_of_day_order", F.floor(dep_hour / 6).cast("int"))
    .withColumn("time_of_day",
        F.when(dep_hour < 6, "Night").when(dep_hour < 12, "Morning")
         .when(dep_hour < 18, "Afternoon").otherwise("Evening")))

(silver.write.format("delta").mode("overwrite").option("overwriteSchema", "true")
    .save(f"{SILVER}/airline_performance"))

# Flight date table: StartDate..EndDate parameters of the local model
dates = spark.sql("SELECT explode(sequence(DATE'2024-01-01', DATE'2025-12-31', INTERVAL 1 DAY)) AS flight_date")
flight_date = dates.select(
    "flight_date",
    F.year("flight_date").alias("year"),
    F.month("flight_date").alias("month"),
    F.date_format("flight_date", "MMMM").alias("month_name"),
    F.date_format("flight_date", "MMM").alias("month_short"),
    (F.dayofweek("flight_date") - 1).alias("day_of_week"),          # Sunday = 0, like Date.DayOfWeek
    F.date_format("flight_date", "EEEE").alias("day_name"),
    F.when(F.dayofweek("flight_date").isin(1, 7), "Weekend").otherwise("Weekday").alias("day_type"),
)
(flight_date.write.format("delta").mode("overwrite").option("overwriteSchema", "true")
    .save(f"{SILVER}/flight_date"))

# Checks
ap = spark.read.format("delta").load(f"{SILVER}/airline_performance")
fd = spark.read.format("delta").load(f"{SILVER}/flight_date")
checks = {
    "bronze_rows": src.count(),
    "silver_rows": ap.count(),
    "flight_date_rows": fd.count(),
    "null_flight_dates": ap.filter(F.col("flight_date").isNull()).count(),
    "flight_dates_missing_from_dim": ap.select("flight_date").distinct().join(fd, "flight_date", "left_anti").count(),
    "time_of_day_values": sorted(r[0] for r in ap.select("time_of_day").distinct().collect() if r[0] is not None),
    "bad_sched_dep_times": ap.filter(F.col("scheduled_dep_time").isNull()).count(),
}
import json
print(checks)
mssparkutils.fs.put(f"abfss://{WS}@onelake.dfs.fabric.microsoft.com/fbe5e34a-cf62-40ac-bb3b-8e575782d516/Files/_checks/nb_Silver_AirlinePerformance.json",
                    json.dumps(checks), True)

