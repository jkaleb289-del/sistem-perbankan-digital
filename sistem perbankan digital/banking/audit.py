from flask import has_request_context, session

from banking.database import get_db


def record_audit(
    action,
    target_type=None,
    target_id=None,
    details=None,
    actor_id=None,
    actor_username=None,
    actor_role=None,
):
    """Record an auditable action without storing credentials or customer values."""
    request_actor = has_request_context()
    if request_actor:
        resolved_actor_id = actor_id if actor_id is not None else session.get("id_akun")
        resolved_username = actor_username or session.get("username", "public")
        resolved_role = actor_role or session.get("role", "public")
    else:
        resolved_actor_id = actor_id
        resolved_username = actor_username or "cli"
        resolved_role = actor_role or "system"
    cursor = get_db().cursor()
    try:
        cursor.execute(
            """
            INSERT INTO audit_log
                (actor_id, actor_username, actor_role, aksi, target_type,
                 target_id, details)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            """,
            (
                resolved_actor_id,
                resolved_username,
                resolved_role,
                action,
                target_type,
                target_id,
                details[:500] if details else None,
            ),
        )
    finally:
        cursor.close()
