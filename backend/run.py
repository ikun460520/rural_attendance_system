"""后端启动入口。"""

import argparse
import os
import sys

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
VENDOR_DIR = os.path.join(BASE_DIR, "vendor")
if os.path.isdir(VENDOR_DIR) and VENDOR_DIR not in sys.path:
    sys.path.insert(0, VENDOR_DIR)
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from app import create_app
from app.extensions import db

app = create_app()


def init_database():
    from seed import seed_all

    db.create_all()
    summary = seed_all()
    print("=" * 52)
    print("演示数据初始化完成")
    print("=" * 52)
    for key, value in summary.items():
        print(f"  {key:<10}{value}")
    print("-" * 52)
    print("  乡镇管理员   admin / admin123")
    print("  村级专干     supervisor1 / sup123")
    print("  公益岗人员   zhangsan / 123456")
    print("=" * 52)


def main():
    parser = argparse.ArgumentParser(description="农村公益岗位考勤与补贴管理系统")
    parser.add_argument("--init", action="store_true", help="创建数据表并写入演示数据")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=5000)
    parser.add_argument("--debug", action="store_true")
    args = parser.parse_args()

    if args.init:
        with app.app_context():
            init_database()
        return 0

    with app.app_context():
        db.create_all()

    app.run(host=args.host, port=args.port, debug=args.debug)
    return 0


if __name__ == "__main__":
    sys.exit(main())
