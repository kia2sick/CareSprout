"""Provision a provider account locally while the server is stopped."""
import argparse
from getpass import getpass
from pathlib import Path
from uuid import uuid4

from werkzeug.security import generate_password_hash

from accounts import valid_email, valid_password
from booking import PROVIDERS
from storage import load_data, save_data


def create_doctor_account(filename, provider_id, email, password):
    email = email.strip().lower()
    if provider_id not in PROVIDERS:
        raise ValueError("Choose a provider from the schedule.")
    if not valid_email(email):
        raise ValueError("Enter an email address such as doctor@example.com.")
    if not valid_password(password):
        raise ValueError("Use 8 to 128 characters, with an uppercase letter, a number, and a symbol.")

    data = load_data(filename)
    if any(user["email"] == email for user in data["users"]):
        raise ValueError("That email already belongs to an account. Choose a separate provider email.")
    if any(user.get("provider_id") == provider_id for user in data["users"]):
        raise ValueError("That provider already has an account.")

    data["users"].append({
        "id": uuid4().hex,
        "name": PROVIDERS[provider_id],
        "email": email,
        "password_hash": generate_password_hash(password),
        "provider_id": provider_id,
    })
    save_data(filename, data)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Create a CareSprout provider account. Stop the web server before running.")
    parser.add_argument("provider", choices=PROVIDERS, help="Provider ID (patricia is Dr. Avery Holloway)")
    parser.add_argument("email", help="Email for the new provider account")
    args = parser.parse_args()
    password = getpass("New doctor password: ")
    if password != getpass("Confirm password: "):
        parser.exit(1, "The passwords did not match.\n")
    try:
        create_doctor_account(Path(__file__).resolve().parent / "instance" / "data.json",
                              args.provider, args.email, password)
    except (OSError, ValueError) as error:
        parser.exit(1, f"Could not create account: {error}\n")
    print(f"Account created for {PROVIDERS[args.provider]}. Sign in under Care Teams.")
