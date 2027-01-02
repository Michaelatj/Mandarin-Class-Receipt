import os
from flask import Flask, g, request, session
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from flask_wtf.csrf import CSRFProtect
from datetime import datetime, timedelta
from .services.i18n import get_lang, get_translations, get_lang, tr, fmt_date, random_quote, to_wib

db = SQLAlchemy()
login_manager = LoginManager()
csrf = CSRFProtect()

def create_app(config_class=None):
    flask_app = Flask(__name__)

    # Load configuration
    if config_class is None:
        from .config import DevelopmentConfig
        config_class = DevelopmentConfig
    
    flask_app.config.from_object(config_class)

    # Initialize extensions
    db.init_app(flask_app)
    login_manager.init_app(flask_app)
    csrf.init_app(flask_app)

    # Login Manager Setup
    login_manager.login_view = 'auth.login'
    login_manager.login_message = 'Please log in to access this page.'

    @login_manager.user_loader
    def load_user(user_id):
        from .models import User
        return User.query.get(int(user_id))

    # Language Context Processor
    @flask_app.before_request
    def load_language():
        lang = session.get('lang', 'en')
        g.lang = lang
        g.translations = get_translations(lang)

    @flask_app.context_processor
    def inject_globals():
        unread = 0
        uid = session.get('user_id')
        if uid and request.endpoint not in (None, 'static'):
            try:
                unread = __import__('app.services.notify', fromlist=['x']).unread_count(uid)
            except Exception:       # e.g. the table does not exist yet: the bell simply shows nothing
                unread = 0
        return {
            'notif_unread': unread,
            'lang': getattr(g, 'lang', 'en'),
            'id_words': __import__('app.services.ui_id', fromlist=['ID']).ID,
            'i18n_version': __import__('app.services.i18n_live', fromlist=['version']).version(),
            'get_lang': get_lang,
            'tr': lambda key, default=None: get_translations(getattr(g, 'lang', 'en')).get(key, default or key),
            'fmt_date': lambda dt: __import__('app.services.i18n', fromlist=['fmt_date']).fmt_date(dt),
            'fmt_idr': lambda amt: __import__('app.services.i18n', fromlist=['fmt_idr']).fmt_idr(amt),
            'to_wib': lambda dt: to_wib(dt),
            'now_dt': lambda: datetime.utcnow(),
            'random_quote': random_quote,
            'last_month_attendance': lambda r: __import__('app.services.prepaid', fromlist=['x']).last_month_attendance(r),
            'parse_raw_dates': lambda dates: __import__('app.services.i18n', fromlist=['parse_raw_dates']).parse_raw_dates(dates),
            'local_dt': lambda dt: dt - timedelta(minutes=session.get('tz_offset', -420)),
        }

    # Register Blueprints
    from .routes.auth import auth_bp
    from .routes.student import student_bp
    from .routes.teacher import teacher_bp
    from .routes.schedule import schedule_bp
    from .routes.quiz import quiz_bp
    from .routes.pwa import pwa_bp
    from .routes.hsk import hsk_bp
    from .routes.notifications import notif_bp
    from .routes.tts import tts_bp
    from .routes.slides import slides_bp
    from .routes.gamesets import gamesets_bp
    from .routes.reports import reports_bp

    flask_app.register_blueprint(auth_bp)
    flask_app.register_blueprint(student_bp)
    flask_app.register_blueprint(teacher_bp)
    flask_app.register_blueprint(schedule_bp)
    flask_app.register_blueprint(quiz_bp)
    flask_app.register_blueprint(pwa_bp)
    flask_app.register_blueprint(hsk_bp)
    flask_app.register_blueprint(notif_bp)
    flask_app.register_blueprint(tts_bp)
    flask_app.register_blueprint(slides_bp)
    flask_app.register_blueprint(gamesets_bp)
    flask_app.register_blueprint(reports_bp)

    return flask_app
