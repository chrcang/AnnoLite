import argparse
import getpass
import re
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from app.db.session import SessionLocal
from app.db.base import Base
from app.db.session import engine
from app.core.security import get_password_hash
from app.repositories import user_repo


def _validate_password(password: str) -> str | None:
    if len(password) < 8:
        return "密码长度不能少于8位"
    if not re.search(r"[A-Z]", password):
        return "密码必须包含至少一个大写字母"
    if not re.search(r"[a-z]", password):
        return "密码必须包含至少一个小写字母"
    if not re.search(r"\d", password):
        return "密码必须包含至少一个数字"
    return None


def main():
    parser = argparse.ArgumentParser(description="创建管理员账号")
    parser.add_argument("--username", required=True, help="管理员用户名")
    parser.add_argument("--password", default=None, help="管理员密码（不提供则交互输入）")
    parser.add_argument("--display-name", default="管理员", help="显示名称")
    args = parser.parse_args()

    password = args.password
    if not password:
        password = getpass.getpass("请输入管理员密码: ")
        if not password:
            print("密码不能为空")
            return

    err = _validate_password(password)
    if err:
        print(f"密码不符合要求: {err}")
        return

    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        existing = user_repo.get_by_username(db, args.username)
        if existing:
            print(f"用户 {args.username} 已存在")
            return

        password_hash = get_password_hash(password)
        user = user_repo.create(
            db,
            username=args.username,
            password_hash=password_hash,
            display_name=args.display_name,
            role="admin",
        )
        db.commit()
        print(f"管理员创建成功: {user.username} (ID: {user.id})")
    finally:
        db.close()


if __name__ == "__main__":
    main()
