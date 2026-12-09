import argparse
import secrets

from sqlalchemy.orm import Session

from backend.models import User, engine
from backend.security import token_hash


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Provision a local CareerPulse account"
    )
    parser.add_argument(
        "--rotate", type=int, metavar="USER_ID", help="replace this user's token"
    )
    args = parser.parse_args()
    token = secrets.token_urlsafe(32)
    with Session(engine) as db:
        user = User() if args.rotate is None else db.get(User, args.rotate)
        if user is None:
            parser.error("No such user")
        user.token_hash = token_hash(token)
        db.add(user)
        db.flush()
        user_id = user.id
        db.commit()
    print(f"User {user_id}\n{token}")


if __name__ == "__main__":
    main()
