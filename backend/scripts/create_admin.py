import argparse
import sys
from pathlib import Path

from sqlalchemy import select

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.core.config import get_settings
from app.core.security import PasswordPolicyError, hash_password, validate_password_strength
from app.db.session import SessionLocal
from app.modules.users.models import User, UserRole
from app.modules.users.rbac import seed_rbac_catalog


def parse_args() -> argparse.Namespace:
    settings = get_settings()
    parser = argparse.ArgumentParser(description="Create or update the platform admin user.")
    parser.add_argument("--email", default=settings.seed_admin_email, help="Admin email address.")
    parser.add_argument("--full-name", default=settings.seed_admin_full_name, help="Admin full name.")
    parser.add_argument(
        "--password",
        default=settings.seed_admin_password,
        help="Admin password. Prefer passing via environment variable or secure shell history practices.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    if not args.password:
        raise SystemExit("A password is required. Pass --password or set SEED_ADMIN_PASSWORD.")

    try:
        validate_password_strength(args.password)
    except PasswordPolicyError as exc:
        raise SystemExit(f"Refusing to create admin user: {exc}") from exc

    normalized_email = args.email.lower().strip()
    with SessionLocal() as session:
        role_index = seed_rbac_catalog(session)
        user = session.scalar(select(User).where(User.email == normalized_email))
        if user is None:
            user = User(
                email=normalized_email,
                full_name=args.full_name.strip(),
                role=UserRole.ADMIN.value,
                hashed_password=hash_password(args.password),
            )
            session.add(user)
            session.flush()
            print(f"Created admin user {normalized_email}")
        else:
            user.full_name = args.full_name.strip()
            user.role = UserRole.ADMIN.value
            user.hashed_password = hash_password(args.password)
            print(f"Updated admin user {normalized_email}")

        admin_role = role_index[UserRole.ADMIN]
        if all(role.code != admin_role.code for role in user.roles):
            user.roles.append(admin_role)

        session.commit()
        print(f"Admin user ready with role {UserRole.ADMIN.value}")


if __name__ == "__main__":
    main()
