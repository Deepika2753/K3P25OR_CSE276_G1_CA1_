"""OPTIONAL manual step - NOT run/verified in the build sandbox (its network blocked this host).
Downloads hourly precipitation for central Delhi from the Open-Meteo Historical Weather API.
NOTE: this is a model REANALYSIS product (HISTORICAL DATA), not a rain-gauge OBSERVATION.
Check Open-Meteo's current terms/licence before using or redistributing. Output: data/raw/real_delhi_hourly_precip_openmeteo.csv"""
import json, urllib.request
from config import DATA_RAW
URL = ("https://archive-api.open-meteo.com/v1/archive?latitude=28.61&longitude=77.21"
       "&start_date=2019-06-15&end_date=2022-09-30&hourly=precipitation&timezone=Asia%2FKolkata")
d = json.load(urllib.request.urlopen(URL, timeout=60))["hourly"]
import pandas as pd
pd.DataFrame({"timestamp": d["time"], "station": "OpenMeteo_Delhi", "rain_mm": d["precipitation"]}).to_csv(
    DATA_RAW / "real_delhi_hourly_precip_openmeteo.csv", index=False)
print("saved", len(d["time"]), "rows")
