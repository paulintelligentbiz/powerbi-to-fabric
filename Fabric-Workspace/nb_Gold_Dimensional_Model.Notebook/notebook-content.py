# Fabric notebook source

# METADATA ********************

# META {
# META   "kernel_info": {
# META     "name": "synapse_pyspark"
# META   }
# META }

# CELL ********************

# Fabric notebook: nb_Gold_Dimensional_Model
# 05 Transform Gold - lh_Silver -> lh_Gold star schema, one Gold table per model table, with the semantic model's
# column names. Table names use underscores for spaces (the Direct Lake model maps them back to the model names).
# Airports is a role-playing dimension: Origin_Airport and Destination_Airport.

import json
from pyspark.sql import functions as F

WS = "a909d72c-b4bd-4397-beec-c93281c799b2"
# a909d72c-b4bd-4397-beec-c93281c799b2, 8e760719-e147-40c8-b51f-a5729ee75f4c / fbe5e34a-cf62-40ac-bb3b-8e575782d516 / 3daf9b30-e634-42a9-b3eb-806ad0cf73cc are replaced with the lakehouse ids by Fabric/deploy_notebook.py at deploy time
SILVER = f"abfss://{WS}@onelake.dfs.fabric.microsoft.com/fbe5e34a-cf62-40ac-bb3b-8e575782d516/Tables"
GOLD = f"abfss://{WS}@onelake.dfs.fabric.microsoft.com/3daf9b30-e634-42a9-b3eb-806ad0cf73cc/Tables"

spark.conf.set("spark.sql.parquet.datetimeRebaseModeInWrite", "CORRECTED")
spark.conf.set("spark.sql.parquet.int96RebaseModeInWrite", "CORRECTED")
# Column mapping lets Delta column names contain spaces (model names such as 'Flight Num')
spark.conf.set("spark.databricks.delta.properties.defaults.columnMapping.mode", "name")
spark.conf.set("spark.databricks.delta.properties.defaults.minReaderVersion", "2")
spark.conf.set("spark.databricks.delta.properties.defaults.minWriterVersion", "5")

def silver(t):
    return spark.read.format("delta").load(f"{SILVER}/{t}")

def write_gold(df, table):
    (df.write.format("delta").mode("overwrite").option("overwriteSchema", "true")
       .save(f"{GOLD}/{table}"))

def project(df, mapping):
    return df.select([F.col(s).alias(t) for s, t in mapping])

# Fact
fact = project(silver("airline_performance"), [
    ("carrier_code", "Carrier"), ("flight_number", "Flight Num"), ("origin_airport_code", "Origin"),
    ("destination_airport_code", "Dest"), ("flight_date", "Flight Date"),
    ("scheduled_dep_time", "Scheduled Dep Time"), ("actual_dep_time", "Actual Dep Time"),
    ("scheduled_arr_time", "Scheduled Arr Time"), ("actual_arr_time", "Actual Arr Time"),
    ("scheduled_elapsed_minutes", "Scheduled Elapse Time"), ("gate_to_gate_minutes", "Gate to Gate Time"),
    ("dep_delay_minutes", "Dep Delay"), ("arr_delay_minutes", "Arr Delay"), ("elapsed_minutes", "Elapsed Time"),
    ("wheels_off_time", "Wheels Off Time"), ("wheels_on_time", "Wheels On Time"), ("tail_number", "Tail Num"),
    ("taxi_out_minutes", "Taxi Out"), ("taxi_in_minutes", "Taxi In"), ("air_minutes", "Air Time"),
    ("cancellation_code", "Cancellation Code"), ("carrier_delay_minutes", "Carrier Delay"),
    ("weather_delay_minutes", "Weather Delay"), ("nas_delay_minutes", "NAS Delay"),
    ("security_delay_minutes", "Security Delay"), ("late_arriving_delay_minutes", "Late Arriving Delay"),
    ("time_of_day", "Time of Day"), ("time_of_day_order", "Time of Day Order"),
])
write_gold(fact, "Airline_Performance")

write_gold(project(silver("flight_date"), [
    ("flight_date", "Flight Date"), ("year", "Year"), ("month", "Month"), ("month_name", "Month name"),
    ("month_short", "Month short"), ("day_of_week", "Day of week"), ("day_name", "Day name"), ("day_type", "Day Type"),
]), "Flight_Date")

write_gold(project(silver("carriers"), [("carrier_code", "Carrier Code"), ("carrier_name", "Carrier Name")]),
           "Airline_Carriers")

write_gold(project(silver("cancellation_reasons"),
                   [("cancellation_code", "Cancellation Code"), ("cancellation_reason", "Cancellation Reason")]),
           "Cancellation_Reason")

airport_common = [("city", "City"), ("state", "State"), ("latitude", "Latitude"), ("longitude", "Longitude"),
                  ("hub_size", "Hub Size"), ("metro_area", "Metro Area")]
airports = silver("airports")
write_gold(project(airports, [("airport_code", "Origin Airport Code"), ("airport_name", "Origin Airport")] + airport_common),
           "Origin_Airport")
write_gold(project(airports, [("airport_code", "Destination Airport Code"), ("airport_name", "Destination Airport")] + airport_common),
           "Destination_Airport")

write_gold(project(silver("aircraft"), [
    ("tail_number", "Tail Number"), ("manufacturer", "Manufacturer"), ("model", "Model"),
    ("manufacture_year", "Year Built"), ("number_of_seats", "Seats"), ("capacity_lbs", "Capacity (lbs)"),
    ("carrier_name", "Operator"), ("carrier_code", "Carrier Code"), ("aircraft_status", "Ownership"),
    ("operation_status", "Operating Status"), ("acquisition_date", "Acquisition Date"), ("as_of_year", "Inventory Year"),
]), "Aircraft")

# Delay Cause: the five BTS arrival-delay causes (a DATATABLE in the local model)
write_gold(spark.createDataFrame([("Carrier", 1), ("Weather", 2), ("NAS", 3), ("Security", 4), ("Late Aircraft", 5)],
                                 "`Delay Cause` string, `Sort Order` bigint"), "Delay_Cause")

write_gold(spark.createDataFrame([(1,)], "Column1 int"), "_Measures")

# Checks: every fact key resolves to its dimension
def g(t): return spark.read.format("delta").load(f"{GOLD}/{t}")
f = g("Airline_Performance")
def orphans(fk, dim, pk):
    return (f.select(F.col(f"`{fk}`").alias("k")).where(F.col("k").isNotNull()).distinct()
             .join(g(dim).select(F.col(f"`{pk}`").alias("k")), "k", "left_anti"))
checks = {"fact_rows": f.count()}
for fk, dim, pk in [("Carrier", "Airline_Carriers", "Carrier Code"), ("Origin", "Origin_Airport", "Origin Airport Code"),
                    ("Dest", "Destination_Airport", "Destination Airport Code"), ("Flight Date", "Flight_Date", "Flight Date"),
                    ("Cancellation Code", "Cancellation_Reason", "Cancellation Code"), ("Tail Num", "Aircraft", "Tail Number")]:
    o = orphans(fk, dim, pk)
    checks[f"orphan_{fk}"] = o.count()
    checks[f"orphan_{fk}_sample"] = [str(r[0]) for r in o.limit(5).collect()]
checks["tables"] = {t: g(t).count() for t in ["Flight_Date", "Airline_Carriers", "Cancellation_Reason",
                                              "Origin_Airport", "Destination_Airport", "Aircraft", "Delay_Cause", "_Measures"]}
print(checks)
mssparkutils.fs.put(f"abfss://{WS}@onelake.dfs.fabric.microsoft.com/3daf9b30-e634-42a9-b3eb-806ad0cf73cc/Files/_checks/nb_Gold_Dimensional_Model.json",
                    json.dumps(checks), True)

