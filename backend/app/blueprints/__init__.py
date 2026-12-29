"""蓝图注册。"""


def register_blueprints(app):
    from .auth import auth_bp
    from .notices import notices_bp
    from .positions import positions_bp
    from .workers import workers_bp
    from .attendance import attendance_bp
    from .leave import leave_bp
    from .subsidy import subsidy_bp
    from .reports import reports_bp
    from .overview import overview_bp

    app.register_blueprint(auth_bp, url_prefix="/api/auth")
    app.register_blueprint(overview_bp, url_prefix="/api/overview")
    app.register_blueprint(positions_bp, url_prefix="/api/positions")
    app.register_blueprint(workers_bp, url_prefix="/api/workers")
    app.register_blueprint(attendance_bp, url_prefix="/api/attendance")
    app.register_blueprint(leave_bp, url_prefix="/api/leave")
    app.register_blueprint(subsidy_bp, url_prefix="/api/subsidy")
    app.register_blueprint(notices_bp, url_prefix="/api/notices")
    app.register_blueprint(reports_bp, url_prefix="/api/reports")
