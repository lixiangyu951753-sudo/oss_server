from flask import Flask
from config import MAX_CONTENT_LENGTH
from routes.file_routes import file_bp


def create_app():
    app = Flask(__name__)
    app.config['MAX_CONTENT_LENGTH'] = MAX_CONTENT_LENGTH

    app.register_blueprint(file_bp)

    return app


if __name__ == '__main__':
    app = create_app()
    app.run(host='0.0.0.0', port=3200, debug=True)
