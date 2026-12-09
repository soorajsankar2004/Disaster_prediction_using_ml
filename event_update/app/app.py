import os
import mongoengine as db
from flask import Flask, send_from_directory
from flask_login import LoginManager
from flask_socketio import SocketIO

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))

app = Flask(
    __name__,
    template_folder=os.path.join(BASE_DIR, 'templates'),
    static_folder=os.path.join(BASE_DIR, 'static'),
    instance_relative_config=True,
)
app.config['UPLOAD_FOLDER'] = os.path.join(BASE_DIR, 'static', 'images')
app.config['ALLOWED_EXTENSIONS'] = {'png', 'jpg', 'jpeg', 'gif'}
app.config['MONGODB_SETTINGS'] = {
    'db': os.environ.get('MONGO_DB', 'disasterss'),
    'host': os.environ.get('MONGO_HOST', 'localhost'),
    'port': int(os.environ.get('MONGO_PORT', 27017)),
}
app.secret_key = os.environ.get('SECRET_KEY', 'disaster-management-secret-key')

os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

mongo_cfg = app.config['MONGODB_SETTINGS']
db.connect(
    db=mongo_cfg['db'],
    host=mongo_cfg['host'],
    port=mongo_cfg['port'],
)

login_manager = LoginManager()
login_manager.login_view = 'userlogin'
socketio = SocketIO(app, cors_allowed_origins='*')


@app.route('/uploads/<filename>')
def uploaded_file(filename):
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)
