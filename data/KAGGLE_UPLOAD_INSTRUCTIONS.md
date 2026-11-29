# Kaggle manual upload (nothing is published automatically)

Upload exactly these 4 files from `data/kaggle_upload/` as a NEW Kaggle dataset (you choose title, visibility and licence):

1. `synthetic_flood_zone_hourly.csv`   (124,332 zone-hours, SYNTHETIC EDUCATIONAL DATA)
2. `synthetic_rainfall_hourly.csv`     (51,840 station-hours, SYNTHETIC EDUCATIONAL DATA)
3. `data_dictionary.csv`
4. `README.md`                          (dataset description; states the data is synthetic)

Do NOT upload `models/`, `results/`, the report or the app.
The dataset description must keep: "Synthetic educational data - not real Delhi flood observations."

After uploading, copy the dataset URL and run (Windows):
```
python src\set_kaggle_url.py <paste the full Kaggle URL>
```
This writes `data/KAGGLE_URL.txt` and regenerates README.md, the dataset README, the report (.docx; re-export the PDF) and the slides.
Until then every file shows: ADD_AFTER_KAGGLE_UPLOAD
