"""Flask 应用工厂。"""

import os
import sys

BASE_DIR = os.path.abspath(os.path.dirname(os.path.dirname(__file__)))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from flask import Flask, jsonify
from flask_cors import CORS

from config import CONFIG_MAP
from .extensions import db, jwt


def create_app(config_name: str = "default") -> Flask:
    app = Flask(__name__)
    app.config.from_object(CONFIG_MAP.get(config_name, CONFIG_MAP["default"]))

    _ensure_dirs(app)

    db.init_app(app)
    jwt.init_app(app)
    CORS(app, resources={r"/api/*": {"origins": "*"}}, supports_credentials=True)

    _register_blueprints(app)
    _register_error_handlers(app)
    _register_cli(app)

    return app


def _ensure_dirs(app):
    os.makedirs(app.instance_path, exist_ok=True)
    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)


def _register_blueprints(app):
    from . import models  # noqa: F401  确保模型在建表前完成注册
    from .blueprints import register_blueprints

    register_blueprints(app)


def _register_error_handlers(app):
    @app.errorhandler(404)
    def _not_found(_):
        return jsonify({"msg": "资源不存在"}), 404

    @app.errorhandler(500)
    def _server_error(_):
        db.session.rollback()
        return jsonify({"msg": "服务器内部错误"}), 500


def _register_cli(app):
    import click

    @app.cli.command("init-db")
    def init_db():
        db.create_all()
        click.echo("数据表已创建")

    @app.cli.command("seed")
    def seed():
        from seed import seed_all

        db.create_all()
        seed_all()
        click.echo("演示数据已写入")
