import os

import firebase_admin
from firebase_admin import auth, credentials
from fastapi import Header, HTTPException

PROJECT_ID = os.getenv("GOOGLE_CLOUD_PROJECT", "mysmartaiworkspace")

if not firebase_admin._apps:
    firebase_admin.initialize_app(
        credentials.ApplicationDefault(),
        {"projectId": PROJECT_ID}
    )


def verify_firebase_token(authorization: str | None = Header(default=None)):
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=401,
            detail="Authentication required."
        )

    token = authorization.split(" ", 1)[1]

    try:
        decoded_token = auth.verify_id_token(token)

        # Get verified email from Firebase token
        user_email = decoded_token.get("email", "").lower()
        email_verified = decoded_token.get("email_verified", False)

        # Read approved email from environment
        allowed_email = os.getenv("ALLOWED_USER_EMAIL", "").strip().lower()

        # Reject users who are not approved
        if (
            not allowed_email
            or not email_verified
            or user_email != allowed_email
        ):
            raise HTTPException(
                status_code=403,
                detail="You are not authorized to access this application."
            )

        return decoded_token

    except HTTPException:
        raise

    except Exception:
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired authentication token."
        )