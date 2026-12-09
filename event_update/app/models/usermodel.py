from flask_login import UserMixin
from app.app import db


class User(UserMixin, db.Document):
    username = db.StringField(required=True)
    usermailid = db.StringField(required=True, unique=True)
    userpassword = db.StringField(required=True)
    userphoneno = db.StringField(required=True)
    userlocation = db.StringField(required=True)
    verify_status = db.BooleanField(default=False)
    random_nos = db.StringField()

    def get_id(self):
        return str(self.id)


class Post(db.Document):
    title = db.StringField(required=True, max_length=100)
    content = db.StringField(required=True)
    image_url = db.StringField()
    postedby = db.ReferenceField(User)
    location = db.StringField()
    verification_count = db.IntField(default=0)
    verified = db.BooleanField(default=False)
    verified_users = db.ListField()


class Message(db.Document):
    sender_id = db.ReferenceField(User, required=True)
    receiver_id = db.ReferenceField(User, required=True)
    content = db.StringField(required=True)


class RainfallData(db.Document):
    date = db.StringField()
    location = db.StringField()
    march_to_may_avg_rainfall = db.FloatField()
    avg_rainfall_lst10 = db.FloatField()
    avg_inc_rain_may_to_june = db.FloatField()


class WeatherData(db.Document):
    location = db.StringField(required=True)
    date = db.DateTimeField(required=True)
    PRECTOT = db.FloatField(required=True)
    PS = db.FloatField(required=True)
    QV2M = db.FloatField(required=True)
    T2M = db.FloatField(required=True)
    T2MDEW = db.FloatField(required=True)
    T2MWET = db.FloatField(required=True)
    T2M_MAX = db.FloatField(required=True)
    T2M_MIN = db.FloatField(required=True)
    T2M_RANGE = db.FloatField(required=True)
    TS = db.FloatField(required=True)
    WS10M = db.FloatField(required=True)
    WS10M_MAX = db.FloatField(required=True)
    WS10M_MIN = db.FloatField(required=True)
    WS10M_RANGE = db.FloatField(required=True)
    WS50M = db.FloatField(required=True)
    WS50M_MAX = db.FloatField(required=True)
    WS50M_MIN = db.FloatField(required=True)
    WS50M_RANGE = db.FloatField(required=True)


class Forest(db.Document):
    location = db.StringField(required=True)
    date = db.DateTimeField()
    Temperature = db.FloatField(required=True)
    RH = db.FloatField(required=True)
    Ws = db.FloatField(required=True)
    Rain = db.FloatField(required=True)
    FFMC = db.FloatField(required=True)
    DMC = db.FloatField(required=True)
    DC = db.FloatField(required=True)
    ISI = db.FloatField(required=True)
    BUI = db.FloatField(required=True)
    FWI = db.FloatField(required=True)
