from .models import ActivityLog


def log_activity(
    user,
    action,
    description,
    project=None,
    request=None
):
    ip_address = None

    if request:

        forwarded_for = request.META.get(
            'HTTP_X_FORWARDED_FOR'
        )

        if forwarded_for:

            ip_address = (
                forwarded_for.split(',')[0].strip()
            )

        else:

            ip_address = request.META.get(
                'REMOTE_ADDR'
            )

    ActivityLog.objects.create(
        user=user,
        action=action,
        description=description,
        project=project,
        ip_address=ip_address,
    )