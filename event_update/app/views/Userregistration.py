import bz2
import os
import pickle
import random
from datetime import datetime

import joblib
import numpy as np
import pandas as pd
from flask import abort, flash, jsonify, redirect, render_template, request, url_for
from flask_login import current_user, login_required, login_user, logout_user
from mongoengine.errors import NotUniqueError
from sklearn.preprocessing import StandardScaler
from werkzeug.utils import secure_filename

from app.app import app, socketio
from app.models.usermodel import Forest, Post, RainfallData, User, WeatherData
from app.models.usermodel import Message as Messagetext

VIEWS_DIR = os.path.dirname(os.path.abspath(__file__))

DROUGHT_FEATURE_COLS = [
    'PRECTOT', 'PS', 'QV2M', 'T2M', 'T2MDEW', 'T2MWET',
    'T2M_MAX', 'T2M_MIN', 'T2M_RANGE', 'TS',
    'WS10M', 'WS10M_MAX', 'WS10M_MIN', 'WS10M_RANGE',
    'WS50M', 'WS50M_MAX', 'WS50M_MIN', 'WS50M_RANGE',
    'year', 'month', 'day',
]
DROUGHT_WEATHER_FIELDS = DROUGHT_FEATURE_COLS[:18]

DROUGHT_LABELS = {
    0: '0 - No Drought',
    1: '1 - Abnormally Dry',
    2: '2 - Moderate Drought',
    3: '3 - Severe Drought',
    4: '4 - Extreme Drought',
    5: '5 - Exceptional Drought',
}

FIRE_FEATURE_COLS = [
    'day', 'month', 'year', 'Temperature', 'RH', 'Ws',
    'Rain', 'FFMC', 'DMC', 'DC', 'ISI', 'BUI', 'FWI',
]

flood_model = joblib.load(os.path.join(VIEWS_DIR, 'logistic_regression_model.joblib'))
RF_classifier = joblib.load(os.path.join(VIEWS_DIR, 'RF_classifier_drought.joblib'))
sc = joblib.load(os.path.join(VIEWS_DIR, 'scaler_drought.joblib'))

with bz2.BZ2File(os.path.join(VIEWS_DIR, 'Classification.pkl'), 'rb') as _fire_file:
    rf_classifier = pickle.load(_fire_file)

_fire_scaler = None
_fire_scaler_count = 0


def _get_fire_scaler():
    """Fit StandardScaler on Forest records so single-row inference scales properly."""
    global _fire_scaler, _fire_scaler_count
    records = list(Forest.objects.all())
    if not records:
        return None
    if _fire_scaler is not None and _fire_scaler_count == len(records):
        return _fire_scaler

    rows = []
    for rec in records:
        if not rec.date:
            continue
        rows.append([
            rec.date.day, rec.date.month, rec.date.year,
            rec.Temperature, rec.RH, rec.Ws, rec.Rain,
            rec.FFMC, rec.DMC, rec.DC, rec.ISI, rec.BUI, rec.FWI,
        ])
    if not rows:
        return None
    df = pd.DataFrame(rows, columns=FIRE_FEATURE_COLS)
    scaler = StandardScaler()
    scaler.fit(df)
    _fire_scaler = scaler
    _fire_scaler_count = len(records)
    return _fire_scaler


def send_msg(msg_no, to_phone):
    """Send verification OTP via Twilio only when configured in environment."""
    account_sid = os.environ.get('TWILIO_ACCOUNT_SID')
    auth_token = os.environ.get('TWILIO_AUTH_TOKEN')
    from_phone = os.environ.get('TWILIO_FROM_NUMBER')
    if not (account_sid and auth_token and from_phone and to_phone):
        print(f'[Local OTP] Verification code: {msg_no}')
        return False

    try:
        from twilio.rest import Client
        client = Client(account_sid, auth_token)
        message = client.messages.create(
            from_=from_phone,
            body=f'Your verification code is {msg_no}',
            to=to_phone,
        )
        print(f'Twilio message sent: {message.sid}')
        return True
    except Exception as exc:
        print(f'Twilio SMS failed ({exc}); [Local OTP] Verification code: {msg_no}')
        return False


def generate_verification_code():
    return str(random.randint(100000, 999999))


def userlogin():
    if request.method == 'POST':
        email = request.form.get('usermailid', '').strip()
        password = request.form.get('password', '')
        user = User.objects(usermailid=email).first()
        if not user:
            return render_template('login.html', error='Invalid email or password. Please try again.')
        if user.userpassword != password:
            return render_template('login.html', error='Invalid email or password. Please try again.')
        if not user.verify_status:
            return render_template('login.html', error='Account is not verified yet. Please verify using the link below.')
        login_user(user)
        flash('You were successfully logged in')
        return redirect(url_for('index'))
    return render_template('login.html')


def verify():
    if request.method == 'POST':
        identifier = request.form.get('username', '').strip()
        otp = request.form.get('random_nos', '').strip()
        user = User.objects(username=identifier).first() or User.objects(usermailid=identifier).first()
        if not user:
            return render_template('verify.html', error='User not found. Check your username or email.')
        if user.random_nos == otp:
            user.verify_status = True
            user.save()
            return render_template('verify.html', error1='Account is verified! You can now log in.')
        return render_template('verify.html', error='OTP is not valid.')
    return render_template('verify.html', error=None)


@login_required
def index():
    user_location = current_user.userlocation
    all_posts = []
    if user_location:
        all_posts.extend(Post.objects(location=user_location))
        all_posts.extend(Post.objects(location__ne=user_location))
    else:
        all_posts.extend(Post.objects.all())
    return render_template('index.html', posts=all_posts, user=current_user)


def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in app.config['ALLOWED_EXTENSIONS']


@login_required
def add_post():
    if request.method == 'GET':
        return render_template('addpost.html', user=current_user)

    title = request.form.get('title', '').strip()
    content = request.form.get('content', '').strip()
    location = request.form.get('location', '').strip()
    filename = None

    image = request.files.get('image')
    if image and image.filename:
        if allowed_file(image.filename):
            filename = secure_filename(image.filename)
            image_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            image.save(image_path)
        else:
            flash('Invalid file type. Allowed types are png, jpg, jpeg, gif.')
            return redirect(url_for('add_post'))

    post = Post(
        title=title,
        content=content,
        image_url=filename,
        location=location,
        postedby=current_user.id,
    )
    post.save()
    return redirect(url_for('index'))


def userregister():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        userpassword = request.form.get('userpassword', '')
        usermailid = request.form.get('usermailid', '').strip()
        userphoneno = request.form.get('userphoneno', '').strip()
        userlocation = request.form.get('userlocation', '').strip()

        if not all([username, userpassword, usermailid, userphoneno, userlocation]):
            return render_template('register.html', error='Please fill in all fields.')

        if User.objects(usermailid=usermailid).first():
            return render_template('register.html', error='An account with this email already exists.')

        random_nos = generate_verification_code()
        sms_sent = send_msg(random_nos, userphoneno)

        try:
            User.objects.create(
                username=username,
                userpassword=userpassword,
                usermailid=usermailid,
                userphoneno=userphoneno,
                userlocation=userlocation,
                random_nos=random_nos,
            )
        except NotUniqueError:
            return render_template('register.html', error='An account with this email already exists.')

        if sms_sent:
            flash('Registration successful! Check your phone for the OTP and verify your account.')
        else:
            flash(f'Registration successful! Your verification OTP is {random_nos}. Enter it below to verify.')
        return redirect(url_for('verify'))

    return render_template('register.html')


def logout():
    logout_user()
    return redirect(url_for('userlogin'))


@app.route('/profile/<user_id>')
@login_required
def profile(user_id):
    user = User.objects(id=user_id).first()
    if user:
        return render_template('profile.html', user=user)
    return 'User not found', 404


@app.route('/username')
@login_required
def get_username():
    return jsonify({'username': current_user.username})


@app.route('/available_users')
@login_required
def available_users():
    users = User.objects(username__ne=current_user.username)
    return jsonify([user.username for user in users])


@app.route('/chat')
@login_required
def chat():
    return render_template('chat.html', user=current_user)


@app.route('/chats/<other_username>')
@login_required
def get_chats(other_username):
    other_user = User.objects(username=other_username).first()
    if not other_user:
        return jsonify(error='User not found'), 404

    msgs = Messagetext.objects.all()
    chats = []
    current_username = current_user.username
    for msg in msgs:
        if not msg.sender_id or not msg.receiver_id:
            continue
        sender_name = msg.sender_id.username
        receiver_name = msg.receiver_id.username
        if (sender_name == current_username and receiver_name == other_username) or (
            sender_name == other_username and receiver_name == current_username
        ):
            chats.append({
                'sender': sender_name,
                'receiver': receiver_name,
                'content': msg.content,
            })
    return jsonify(chats=chats)


@socketio.on('message')
def handle_message(data):
    if not current_user.is_authenticated:
        return
    receiver_username = (data or {}).get('receiver_username', '').strip()
    content = (data or {}).get('content', '').strip()
    if not receiver_username or not content:
        return
    receiver = User.objects(username=receiver_username).first()
    if not receiver:
        return

    message = Messagetext(
        sender_id=current_user.id,
        receiver_id=receiver.id,
        content=content,
    )
    message.save()
    socketio.emit(
        'message',
        {
            'sender': current_user.username,
            'sender_username': current_user.username,
            'receiver_username': receiver.username,
            'content': content,
        },
    )


@app.route('/user_posts', methods=['GET'])
@login_required
def user_posts():
    posts = Post.objects(postedby=current_user.id)
    return render_template('user_posts.html', posts=posts, current_user=current_user, user=current_user)


@app.route('/save_edited_post', methods=['POST'])
@login_required
def save_edited_post():
    post_id = request.form.get('editPostId')
    title = request.form.get('editTitle', '').strip()
    content = request.form.get('editContent', '').strip()
    event_location = request.form.get('editEventLocation', '').strip()

    post = Post.objects(id=post_id, postedby=current_user.id).first()
    if not post:
        return jsonify({'error': 'Post not found or unauthorized access'}), 404

    image = request.files.get('editImage')
    if image and image.filename:
        if not allowed_file(image.filename):
            return jsonify({'error': 'Invalid file type'}), 400
        filename = secure_filename(image.filename)
        image_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        image.save(image_path)
        post.image_url = filename

    post.title = title
    post.content = content
    post.location = event_location
    post.save()

    return redirect(url_for('user_posts'))


@app.route('/delete_post/<post_id>', methods=['DELETE'])
@login_required
def delete_post(post_id):
    post = Post.objects(id=post_id, postedby=current_user.id).first()
    if post:
        post.delete()
        return jsonify({'message': 'Post deleted successfully'})
    return jsonify({'error': 'Post not found or unauthorized access'}), 404


@app.route('/get_post_details/<post_id>', methods=['GET'])
@login_required
def get_post_details(post_id):
    post = Post.objects(id=post_id, postedby=current_user.id).first()
    if post:
        return jsonify({
            'id': str(post.id),
            'title': post.title,
            'content': post.content,
            'image_url': post.image_url,
            'location': post.location,
        })
    return jsonify({'error': 'Post not found or unauthorized access'}), 404


@app.route('/viewpost/<postid>')
@login_required
def postdetail(postid):
    post = Post.objects(id=postid).first()
    if post:
        return render_template('showdetails.html', posts=post)
    return 'Post may be removed', 404


def _get_flood_options():
    locations = sorted(RainfallData.objects.distinct('location'))
    raw_dates = RainfallData.objects.distinct('date')

    def _parse_date(val):
        try:
            return datetime.strptime(val, '%d/%m/%Y')
        except ValueError:
            return datetime.max

    dates = sorted(raw_dates, key=_parse_date)
    return locations, dates


@login_required
def predict():
    locations, dates = _get_flood_options()
    if request.method == 'POST':
        location = request.form.get('location', '').strip()
        date = request.form.get('date', '').strip()
        record = RainfallData.objects(location=location, date=date).first()
        if not record:
            return render_template(
                'floodprediction.html',
                user=current_user,
                locations=locations,
                dates=dates,
                error=f'No rainfall data found for {location} on {date}.',
            )

        input_features = [[
            float(record.march_to_may_avg_rainfall),
            float(record.avg_rainfall_lst10),
            float(record.avg_inc_rain_may_to_june),
        ]]
        prediction = flood_model.predict(input_features)
        if str(prediction[0]) == '1':
            pred = 'Chance for flood'
        else:
            pred = 'No chance For flood'
        return render_template('floodresult.html', prediction=pred, user=current_user)

    return render_template(
        'floodprediction.html',
        user=current_user,
        locations=locations,
        dates=dates,
    )


@app.route('/verify_post', methods=['POST'])
@login_required
def verify_post():
    post_id = request.form.get('post_id')
    post = Post.objects(id=post_id).first()
    if not post:
        abort(404)

    if current_user.id in post.verified_users:
        return redirect(url_for('index'))

    if current_user.userlocation == post.location:
        post.verification_count += 1
        post.verified_users.append(current_user.id)
        if post.verification_count >= 5:
            post.verified = True
        post.save()
    return redirect(url_for('index'))


@app.route('/drought')
@login_required
def drought():
    locations = sorted(WeatherData.objects.distinct('location'))
    dates = sorted(d.strftime('%Y-%m-%d') for d in WeatherData.objects.distinct('date') if d)
    return render_template('drought.html', user=current_user, locations=locations, dates=dates)


@app.route('/predictdrought', methods=['POST'])
def predictdrought():
    data = request.get_json(silent=True) or {}
    location = data.get('location', '').strip()
    date_str = data.get('date', '').strip()
    if not location or not date_str:
        return jsonify({'message': 'Please select both location and date.'}), 400

    try:
        date_obj = datetime.strptime(date_str, '%Y-%m-%d')
    except ValueError:
        return jsonify({'message': 'Invalid date format. Expected YYYY-MM-DD.'}), 400

    weather_data = WeatherData.objects(location=location, date=date_obj).first()
    if not weather_data:
        return jsonify({'message': f'No weather data found for {location} on {date_str}.'}), 404

    row_values = [float(getattr(weather_data, field)) for field in DROUGHT_WEATHER_FIELDS]
    row_values.extend([date_obj.year, date_obj.month, date_obj.day])
    sample_df = pd.DataFrame([row_values], columns=DROUGHT_FEATURE_COLS)
    sample_scaled = sc.transform(sample_df)
    pred_class = int(RF_classifier.predict(sample_scaled)[0])
    return jsonify({
        'predicted_class': DROUGHT_LABELS.get(pred_class, str(pred_class)),
        'raw_class': pred_class,
    })


@app.route('/forest')
@login_required
def forest():
    locations = sorted(Forest.objects.distinct('location'))
    dates = sorted(d.strftime('%Y-%m-%d') for d in Forest.objects.distinct('date') if d)
    return render_template('forest.html', user=current_user, locations=locations, dates=dates)


@app.route('/predictfire', methods=['POST'])
def predictfire():
    data = request.get_json(silent=True) or {}
    location = data.get('location', '').strip()
    date_str = data.get('date', '').strip()
    if not location or not date_str:
        return jsonify({'message': 'Please select both location and date.'}), 400

    try:
        date_obj = datetime.strptime(date_str, '%Y-%m-%d')
    except ValueError:
        return jsonify({'message': 'Invalid date format. Expected YYYY-MM-DD.'}), 400

    forest_data = Forest.objects(location=location, date=date_obj).first()
    if not forest_data:
        return jsonify({'message': f'No forest fire data found for {location} on {date_str}.'}), 404

    row = [[
        forest_data.date.day,
        forest_data.date.month,
        forest_data.date.year,
        forest_data.Temperature,
        forest_data.RH,
        forest_data.Ws,
        forest_data.Rain,
        forest_data.FFMC,
        forest_data.DMC,
        forest_data.DC,
        forest_data.ISI,
        forest_data.BUI,
        forest_data.FWI,
    ]]
    sample_data = pd.DataFrame(row, columns=FIRE_FEATURE_COLS)
    scaler = _get_fire_scaler()
    if scaler is None:
        return jsonify({'message': 'Forest fire dataset is not loaded.'}), 500

    sample_data_scaled = scaler.transform(sample_data)
    rf_predictions = rf_classifier.predict(sample_data_scaled)
    out = 'Chance for fire' if int(rf_predictions[0]) == 1 else 'No chance for fire'
    return jsonify({'predicted_class': out})
