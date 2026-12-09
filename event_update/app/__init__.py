from app.app import app, login_manager
from app.models.usermodel import User
from app.views.Userregistration import (
    add_post,
    index,
    logout,
    predict,
    userlogin,
    userregister,
    verify,
)

login_manager.init_app(app)


@login_manager.user_loader
def load_user(user_id):
    """Load current user from MongoDB by document id."""
    try:
        return User.objects(id=user_id).first()
    except Exception:
        return None


app.add_url_rule('/', view_func=userlogin, methods=['GET', 'POST'])
app.add_url_rule('/predict', view_func=predict, methods=['GET', 'POST'])
app.add_url_rule('/register', view_func=userregister, methods=['GET', 'POST'])
app.add_url_rule('/add_post', view_func=add_post, methods=['GET', 'POST'])
app.add_url_rule('/index', view_func=index, methods=['GET', 'POST'])
app.add_url_rule('/logout', view_func=logout)
app.add_url_rule('/verify', view_func=verify, methods=['GET', 'POST'])
