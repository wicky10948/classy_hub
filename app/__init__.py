from flask import Flask
import os


def create_app():
    app = Flask(__name__, template_folder='templates', static_folder='static')
    # session signing key - set ADMIN_PASS and SECRET_KEY in the environment for production
    app.secret_key = os.environ.get('SECRET_KEY', 'dev-secret-key')
    from . import routes
    app.register_blueprint(routes.bp)
    return app
