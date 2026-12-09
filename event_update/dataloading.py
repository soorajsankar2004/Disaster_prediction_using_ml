import csv
import os
from datetime import datetime
from app.models.usermodel import Forest, RainfallData, WeatherData

BASE_DIR = os.path.dirname(os.path.abspath(__file__))


def _csv_paths(filename):
    """Return existing CSV path inside event_update."""
    path = os.path.normpath(os.path.join(BASE_DIR, filename))
    return [path] if os.path.isfile(path) else []


def load_rainfall_data():
    inserted = 0
    for path in _csv_paths('FloodData.csv'):
        with open(path, 'r', encoding='utf-8-sig') as file:
            reader = csv.DictReader(file)
            for row in reader:
                location = row['location'].strip()
                date = row['date'].strip()
                RainfallData.objects(location=location, date=date).update_one(
                    set__march_to_may_avg_rainfall=float(row['march_to_may_avg_rainfall']),
                    set__avg_rainfall_lst10=float(row['avg_rainfall_lst10']),
                    set__avg_inc_rain_may_to_june=float(row['avg_inc_rain_may_to_june']),
                    upsert=True,
                )
                inserted += 1
    print(f'Loaded/updated {inserted} RainfallData records.')


def load_weather_data():
    inserted = 0
    float_fields = [
        'PRECTOT', 'PS', 'QV2M', 'T2M', 'T2MDEW', 'T2MWET',
        'T2M_MAX', 'T2M_MIN', 'T2M_RANGE', 'TS',
        'WS10M', 'WS10M_MAX', 'WS10M_MIN', 'WS10M_RANGE',
        'WS50M', 'WS50M_MAX', 'WS50M_MIN', 'WS50M_RANGE',
    ]
    for path in _csv_paths('datasetdate.csv'):
        with open(path, 'r', encoding='utf-8-sig') as file:
            reader = csv.DictReader(file)
            for row in reader:
                location = row['location'].strip()
                date_obj = datetime.strptime(row['date'].strip(), '%d-%m-%Y')
                update_fields = {f'set__{k}': float(row[k]) for k in float_fields}
                WeatherData.objects(location=location, date=date_obj).update_one(
                    upsert=True,
                    **update_fields,
                )
                inserted += 1
    print(f'Loaded/updated {inserted} WeatherData records.')


def load_forest_data():
    inserted = 0
    float_fields = [
        'Temperature', 'RH', 'Ws', 'Rain',
        'FFMC', 'DMC', 'DC', 'ISI', 'BUI', 'FWI',
    ]
    for path in _csv_paths('RANDOMFORESTDATASET.csv'):
        with open(path, 'r', encoding='utf-8-sig') as file:
            reader = csv.DictReader(file)
            for row in reader:
                location = row['location'].strip()
                date_obj = datetime.strptime(row['date'].strip(), '%d-%m-%Y')
                update_fields = {f'set__{k}': float(row[k]) for k in float_fields}
                Forest.objects(location=location, date=date_obj).update_one(
                    upsert=True,
                    **update_fields,
                )
                inserted += 1
    print(f'Loaded/updated {inserted} Forest records.')


def load_all_datasets():
    load_rainfall_data()
    load_weather_data()
    load_forest_data()


if __name__ == '__main__':
    load_all_datasets()
