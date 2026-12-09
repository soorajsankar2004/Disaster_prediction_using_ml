from app.app import app, socketio
from app.models.usermodel import Forest, RainfallData, WeatherData
from dataloading import load_all_datasets


def ensure_datasets_loaded():
    """Populate MongoDB collections from CSVs if any dataset collection is empty."""
    if (
        RainfallData.objects.count() == 0
        or WeatherData.objects.count() == 0
        or Forest.objects.count() == 0
    ):
        print('One or more datasets missing in MongoDB; loading from CSVs...')
        load_all_datasets()


if __name__ == '__main__':
    ensure_datasets_loaded()
    socketio.run(app, host='127.0.0.1', port=5000, debug=True, allow_unsafe_werkzeug=True)
