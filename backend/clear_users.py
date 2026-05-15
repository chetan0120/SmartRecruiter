"""
Utility script to clear all user-related data from the MongoDB database.

WARNING: This is destructive. It removes:
- candidates
- recruiters
- otp_verifications
- assessments
- applications
- job_descriptions

Run with (from backend/):
    python clear_users.py
"""
import os
import django

# Ensure Django settings are configured
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "smartrecruit.settings")
django.setup()

from api.db import get_db  # noqa: E402


def main():
    db = get_db()

    collections = [
        "candidates",
        "recruiters",
        "otp_verifications",
        "assessments",
        "applications",
        "job_descriptions",
    ]

    for coll in collections:
        result = db[coll].delete_many({})
        print(f"Cleared {result.deleted_count} documents from '{coll}'")


if __name__ == "__main__":
    main()

