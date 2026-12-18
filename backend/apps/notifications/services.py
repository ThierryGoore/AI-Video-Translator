from .models import Notification


def notify(user, type_: str, payload: dict):
    return Notification.objects.create(user=user, type=type_, payload=payload)
