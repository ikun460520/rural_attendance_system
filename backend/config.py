import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
PROJECT_ROOT = BASE_DIR


class BaseConfig:
    SECRET_KEY = os.environ.get("SECRET_KEY", "rural-welfare-attendance-2026")
    JWT_SECRET_KEY = os.environ.get(
        "JWT_SECRET_KEY", "rural-welfare-attendance-jwt-secret-key-local-demo-2026"
    )
    JWT_ACCESS_TOKEN_EXPIRES = 60 * 60 * 10
    JWT_TOKEN_LOCATION = ["headers"]
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {"pool_pre_ping": True}
    UPLOAD_FOLDER = os.path.join(PROJECT_ROOT, "instance", "uploads")
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024
    JSON_AS_ASCII = False
    # 考勤判定阈值，单位分钟
    LATE_GRACE_MINUTES = 10
    EARLY_GRACE_MINUTES = 10
    # 补贴核算规则
    SUBSIDY_BASE_STATUS = ("normal", "late", "early")
    # 系统当前核算月份使用的时区
    TIMEZONE = "Asia/Shanghai"


class DevelopmentConfig(BaseConfig):
    DEBUG = True
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL",
        "sqlite:///" + os.path.join(PROJECT_ROOT, "instance", "welfare.db"),
    )


class TestingConfig(BaseConfig):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"


class ProductionConfig(BaseConfig):
    DEBUG = False
    SQLALCHEMY_DATABASE_URI = os.environ.get("DATABASE_URL")


CONFIG_MAP = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
    "default": DevelopmentConfig,
}
