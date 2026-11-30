"""Admin commands for the Spotter prototype: create a user, reset a password.

Usage:
    uv run python -m scripts.manage create-user --email someone@example.com
    uv run python -m scripts.manage reset-password --email someone@example.com

Passwords are asked for interactively and never echoed or logged.
"""

import argparse
import getpass
import sys
from collections.abc import Callable, Sequence

from pydantic import ValidationError

from app.config import get_settings
from app.db import create_db_engine, init_db
from app.exceptions import AccountNotFound, EmailAlreadyRegistered
from app.main import build_account_service
from app.schemas.account import Credentials

PasswordPrompt = Callable[[str], str]


def _ask_password(prompt: PasswordPrompt) -> str | None:
    first = prompt("New password: ")
    if first != prompt("Repeat password: "):
        print("Passwords don't match.", file=sys.stderr)
        return None
    return first


def main(argv: Sequence[str] | None = None, prompt: PasswordPrompt = getpass.getpass) -> int:
    """Run an admin command.

    Args:
        argv: Command-line arguments (defaults to sys.argv[1:]).
        prompt: Function used to read passwords without echoing them.

    Returns:
        Process exit code: 0 on success, 1 on failure.
    """
    parser = argparse.ArgumentParser(prog="manage", description=__doc__.splitlines()[0])
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("create-user", "reset-password"):
        commands.add_parser(name).add_argument("--email", required=True)
    args = parser.parse_args(argv)

    settings = get_settings()
    engine = create_db_engine(settings)
    init_db(engine)
    accounts = build_account_service(settings, engine)

    password = _ask_password(prompt)
    if password is None:
        return 1
    try:
        if args.command == "create-user":
            accounts.sign_up(Credentials(email=args.email, password=password))
            print(f"Created account for {args.email}.")
        else:
            accounts.reset_password(args.email, password)
            print(f"Password reset for {args.email}; all their sessions were logged out.")
    except ValidationError as error:
        for item in error.errors():
            print(str(item["msg"]).removeprefix("Value error, "), file=sys.stderr)
        return 1
    except EmailAlreadyRegistered:
        print("An account with this email already exists.", file=sys.stderr)
        return 1
    except AccountNotFound:
        print("No account has that email.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
