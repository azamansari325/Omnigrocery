"""
app/services/notification_service.py

Sends push notifications via Firebase Cloud Messaging (FCM). Requires
firebase-service-account.json (downloaded from Firebase Console ->
Project Settings -> Service Accounts) to exist at the path set in
FIREBASE_CREDENTIALS_PATH in .env.
"""

import os
import logging
import firebase_admin
from firebase_admin import credentials, messaging

from ..config import settings

logger = logging.getLogger(__name__)

_firebase_app = None


def _get_firebase_app():
    global _firebase_app
    if _firebase_app is None:
        cred_path = os.path.join(
            os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
            settings.FIREBASE_CREDENTIALS_PATH,
        )
        if not os.path.exists(cred_path):
            raise FileNotFoundError(
                f"Firebase credentials not found at {cred_path}. "
                f"Download it from Firebase Console -> Project Settings -> Service Accounts."
            )
        cred = credentials.Certificate(cred_path)
        _firebase_app = firebase_admin.initialize_app(cred)
    return _firebase_app


def send_push_notification(fcm_token: str, title: str, body: str) -> bool:
    """Returns True if sent successfully, False otherwise (never raises --
    a failed notification shouldn't crash whatever triggered it)."""
    try:
        _get_firebase_app()
        message = messaging.Message(
            notification=messaging.Notification(title=title, body=body),
            token=fcm_token,
        )
        messaging.send(message)
        return True
    except Exception as e:
        logger.error(f"Failed to send push notification: {e}")
        return False


def send_to_user(db, user_id: int, title: str, body: str) -> int:
    """Sends to every registered device for a user. Returns how many succeeded."""
    from .. import models  # local import to avoid circular import at module load time

    tokens = db.query(models.DeviceToken).filter(models.DeviceToken.user_id == user_id).all()
    sent = 0
    for token_row in tokens:
        if send_push_notification(token_row.fcm_token, title, body):
            sent += 1
    return sent