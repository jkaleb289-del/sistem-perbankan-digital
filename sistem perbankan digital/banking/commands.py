import click
from werkzeug.security import generate_password_hash

from banking.audit import record_audit
from banking.database import get_db


@click.command("reset-password")
def reset_password():
    """Set a password for an existing account without placing it in shell history."""
    username = click.prompt("Username akun").strip()
    if not username:
        raise click.ClickException("Username wajib diisi.")

    password = click.prompt("Kata sandi baru", hide_input=True, confirmation_prompt=True)
    if len(password) < 10:
        raise click.ClickException("Kata sandi minimal 10 karakter.")

    database = get_db()
    cursor = database.cursor()
    try:
        cursor.execute(
            "SELECT id_akun FROM akun_login WHERE username = %s",
            (username,),
        )
        account = cursor.fetchone()
        if not account:
            database.rollback()
            raise click.ClickException("Akun tidak ditemukan.")
        cursor.execute(
            """
            UPDATE akun_login
            SET password_hash = %s, wajib_ganti_password = 1
            WHERE id_akun = %s
            """,
            (generate_password_hash(password), account[0]),
        )
        if cursor.rowcount != 1:
            database.rollback()
            raise click.ClickException("Akun tidak ditemukan.")
        record_audit(
            "password_reset_cli",
            "akun",
            account[0],
            "password_change_required",
        )
        database.commit()
    finally:
        cursor.close()
    click.echo(f"Kata sandi akun {username} berhasil diperbarui.")
