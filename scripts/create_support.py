"""Run locally to create a support account with a password chosen by you."""
import getpass
import sqlite3
from backend.auth import create_account
from backend.database import init_database


if __name__ == "__main__":
    init_database()
    print("Create a local demo support account. Password input is hidden.")
    account_id = input("Support ID [SUPPORT001]: ").strip() or "SUPPORT001"
    name = input("Name [Demo Support]: ").strip() or "Demo Support"
    email = input("Email [support@example.com]: ").strip() or "support@example.com"
    password = getpass.getpass("Password (at least 10 characters): ")
    try:
        create_account(account_id, name, email, password, "support")
        print("Support account created. Sign in through the same FeedbackOps login page.")
    except sqlite3.IntegrityError:
        raise SystemExit("Account was not created: that account reference or email is already in use. Choose a unique support ID and a separate support email.")
    except ValueError as error:
        raise SystemExit(f"Account was not created: {error}")
