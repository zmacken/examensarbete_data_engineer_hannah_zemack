import sys
from pathlib import Path
import dagster as dg
import dlt
from dagster_dlt import DagsterDltResource, dlt_assets
from dagster_dbt import DbtCliResource, DbtProject, dbt_assets

ROOT = Path(__file__).resolve().parent.parent # absolut sökvög till projektets root-mapp
sys.path.insert(0, str(ROOT / "data_extract_load")) # lägger till sökvägen för att kunna importera load_data.py
from load_data import flights_source #lägger till sökvägen för att kunna importera load_data.py

DB_PATH = ROOT / "data" / "swedavia_pappadator.duckdb" # absolut sökväg till databasen


# ============================================================
# STEG 1: dlt – hämtar data från Swedavias API till raw-schemat
# ============================================================

dlt_resource = DagsterDltResource()

@dlt_assets(
    dlt_source=flights_source(),
    dlt_pipeline=dlt.pipeline(
        pipeline_name="flight_data",
        dataset_name="raw",
        destination=dlt.destinations.duckdb(str(DB_PATH)),
    ),
)
def dlt_load(context: dg.AssetExecutionContext, dlt: DagsterDltResource):
    yield from dlt.run(context=context)


# ============================================================
# STEG 2: dbt – omvandlar rådatat till staging, intermediate och marts
# ============================================================

# Var dbt-projektet ligger. profiles.yml ligger i samma mapp.
DBT_PROJECT_DIR = ROOT / "data_transformation" / "flight_data_dbt"

dbt_project = DbtProject(
    project_dir=DBT_PROJECT_DIR,
    profiles_dir=DBT_PROJECT_DIR,
)

# När man kör `dagster dev` kör den här raden `dbt parse` automatiskt,
# så att Dagster alltid ser de senaste dbt-modellerna.
dbt_project.prepare_if_dev()

# Varje dbt-modell, seed och test blir en asset i Dagster.
# Dagster läser in dem från filen manifest.json som dbt skapar.
@dbt_assets(manifest=dbt_project.manifest_path)
def dbt_models(context: dg.AssetExecutionContext, dbt: DbtCliResource):
    # Samma sak som att köra `dbt build` i terminalen
    yield from dbt.cli(["build"], context=context).stream()


# ============================================================
# Jobb och schema
# ============================================================

# Jobbet kör dlt-steget OCH allt som ligger efter det (dbt).
# .downstream() betyder "och allt som beror på den här".
job_dlt = dg.define_asset_job(
    "job_dlt",
    selection=dg.AssetSelection.keys("dlt_flights_source_flights_resource").downstream(),
)

schedule_dlt = dg.ScheduleDefinition(
    job=job_dlt,
    cron_schedule="0 10,22 * * *", # körs varje dag kl 10 och kl 22
    execution_timezone="Europe/Stockholm"
    )

defs = dg.Definitions(
    assets=[dlt_load, dbt_models],
    resources={
        "dlt": dlt_resource,
        "dbt": DbtCliResource(project_dir=dbt_project),
    },
    jobs=[job_dlt],
    schedules=[schedule_dlt],
)
