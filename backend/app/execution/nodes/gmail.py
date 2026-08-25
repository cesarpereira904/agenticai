from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.services.gmail import get_emails


def execute_gmail_node(
    configuration: dict,
    db: Session,
) -> dict:
    connection_id = configuration.get("connection_id")

    if not connection_id:
        raise ValueError("Gmail account is required")

    try:
        connection_id = int(connection_id)
    except (TypeError, ValueError):
        raise ValueError("Invalid Gmail connection")

    time_range = configuration.get("time_range", "today")
    max_emails = int(configuration.get("max_emails", 20))

    if time_range == "today":
        now = datetime.now(timezone.utc)
        start = now.replace(
            hour=0,
            minute=0,
            second=0,
            microsecond=0,
        )

    elif time_range == "last_24_hours":
        start = datetime.now(timezone.utc) - timedelta(hours=24)

    else:
        raise ValueError(
            f"Unsupported Gmail time range: {time_range}"
        )

    # Gmail's `after:` search operator expects Unix time in seconds.
    after_timestamp = int(start.timestamp())

    return get_emails(
        db=db,
        connection_id=connection_id,
        max_emails=max_emails,
        after_timestamp=after_timestamp,
    )
