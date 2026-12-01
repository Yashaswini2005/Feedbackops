import getpass
import sqlite3
from backend.auth import create_customer
from backend.database import init_database


if __name__ == "__main__":
    init_database()
    print("Create a local demo customer. Password input is hidden; no password is saved in source code.")
    customer_id = input("Customer ID [DEMO001]: ").strip() or "DEMO001"
    name = input("Name [Demo Customer]: ").strip() or "Demo Customer"
    email = input("Email [demo@example.com]: ").strip() or "demo@example.com"
    password = getpass.getpass("Password (at least 10 characters): ")
    try:
        create_customer(customer_id, name, email, password)
        print("Demo customer created. Sign in with the email and password you entered.")
    except sqlite3.IntegrityError:
        raise SystemExit("Account was not created: that account reference or email is already in use. Sign in with your existing account or choose different demo details.")
    except ValueError as error:
        raise SystemExit(f"Account was not created: {error}")
