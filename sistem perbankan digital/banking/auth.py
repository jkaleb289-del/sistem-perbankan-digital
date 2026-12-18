import re
import secrets
from datetime import date
from decimal import Decimal
from functools import wraps

from flask import Blueprint, abort, flash, redirect, render_template, request, session, url_for
from mysql.connector import errorcode
from mysql.connector.errors import IntegrityError
from werkzeug.security import check_password_hash, generate_password_hash

from banking.audit import record_audit
from banking.database import get_db, query_one


auth_bp = Blueprint("auth", __name__)
INITIAL_BALANCE = Decimal("50000.00")
DOCUMENT_TYPES = (
    "KTP",
    "Kartu Keluarga",
    "Bukti alamat",
    "Bukti penghasilan",
    "Dokumen pendukung lainnya",
)


def login_required(role=None):
    """Require a signed-in user and, optionally, a specific role."""
    def decorator(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if "id_akun" not in session:
                return redirect(url_for("auth.login"))
            if role and session.get("role") != role:
                abort(403)
            return view(*args, **kwargs)

        return wrapped

    return decorator


@auth_bp.get("/")
def index():
    if session.get("role") == "staff":
        return redirect(url_for("admin.admin_dashboard"))
    if session.get("role") == "nasabah":
        return redirect(url_for("customers.customer_dashboard"))
    return redirect(url_for("auth.login"))


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if session.get("id_akun"):
        return redirect(url_for("auth.index"))
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        account = query_one(
            """
            SELECT a.id_akun, a.username, a.password_hash, a.role,
                   a.id_nasabah, a.id_staff, a.status_akun,
                   a.wajib_ganti_password, n.status_verifikasi,
                   COALESCE(n.nama, s.nama, a.username) AS nama_tampil
            FROM akun_login AS a
            LEFT JOIN nasabah AS n ON n.id_nasabah = a.id_nasabah
            LEFT JOIN staff AS s ON s.id_staff = a.id_staff
            WHERE a.username = %s
            """,
            (username,),
        )
        if account and check_password_hash(account["password_hash"], password):
            if account["status_verifikasi"] == "menunggu":
                record_audit("login_blocked_pending", "akun", account["id_akun"])
                get_db().commit()
                flash("Pendaftaran Anda sedang menunggu pemeriksaan admin.", "error")
                return render_template("login.html")
            if account["status_verifikasi"] == "ditolak":
                record_audit("login_blocked_rejected", "akun", account["id_akun"])
                get_db().commit()
                flash("Pendaftaran belum disetujui. Silakan hubungi administrator.", "error")
                return render_template("login.html")
            if account["status_akun"] != "aktif":
                record_audit("login_blocked_inactive", "akun", account["id_akun"])
                get_db().commit()
                flash("Akun tidak aktif. Silakan hubungi administrator.", "error")
                return render_template("login.html")

            session.clear()
            session.update(
                id_akun=account["id_akun"],
                username=account["username"],
                nama=account["nama_tampil"],
                role=account["role"],
                id_nasabah=account["id_nasabah"],
                must_change_password=bool(account["wajib_ganti_password"]),
            )
            cursor = get_db().cursor()
            try:
                cursor.execute(
                    "UPDATE akun_login SET terakhir_login = NOW() WHERE id_akun = %s",
                    (account["id_akun"],),
                )
                record_audit("login_success", "akun", account["id_akun"])
                get_db().commit()
            finally:
                cursor.close()
            if session["must_change_password"]:
                return redirect(url_for("auth.change_password"))
            return redirect(url_for("auth.index"))
        record_audit("login_failed", "auth")
        get_db().commit()
        flash("Username atau kata sandi tidak valid, atau akun tidak aktif.", "error")
    return render_template("login.html")


@auth_bp.route("/daftar", methods=["GET", "POST"])
def register():
    if session.get("id_akun"):
        return redirect(url_for("auth.index"))

    if request.method == "POST":
        data = {
            "nama": request.form.get("nama", "").strip(),
            "nik": request.form.get("nik", "").strip(),
            "alamat": request.form.get("alamat", "").strip(),
            "no_telepon": request.form.get("no_telepon", "").strip(),
            "email": request.form.get("email", "").strip().lower(),
            "tanggal_lahir": request.form.get("tanggal_lahir", "").strip(),
            "username": request.form.get("username", "").strip(),
        }
        password = request.form.get("password", "")
        password_confirmation = request.form.get("password_confirmation", "")
        submitted_documents = set(request.form.getlist("dokumen"))
        other_document = request.form.get("dokumen_lainnya", "").strip()
        if other_document:
            if len(other_document) > 100:
                flash("Nama dokumen pendukung maksimal 100 karakter.", "error")
                return render_template("register.html")
            submitted_documents.add(f"Lainnya: {other_document}")
        allowed_documents = set(DOCUMENT_TYPES)
        if not submitted_documents.issubset(allowed_documents | {
            f"Lainnya: {other_document}" if other_document else ""
        }):
            flash("Jenis dokumen tidak valid.", "error")
            return render_template("register.html")
        if "KTP" not in submitted_documents:
            flash("Dokumen KTP wajib dicatat untuk proses verifikasi.", "error")
            return render_template("register.html")

        validation_error = validate_registration(data, password, password_confirmation)
        if validation_error:
            flash(validation_error, "error")
            return render_template("register.html")

        database = get_db()
        cursor = database.cursor()
        try:
            database.start_transaction()
            cursor.execute(
                "SELECT id_akun FROM akun_login WHERE username = %s",
                (data["username"],),
            )
            if cursor.fetchone():
                database.rollback()
                flash("Username sudah digunakan. Silakan pilih username lain.", "error")
                return render_template("register.html")

            cursor.execute(
                "SELECT id_nasabah FROM nasabah WHERE nik = %s OR email = %s",
                (data["nik"], data["email"]),
            )
            if cursor.fetchone():
                database.rollback()
                flash("NIK atau email sudah terdaftar.", "error")
                return render_template("register.html")

            cursor.execute(
                """
                INSERT INTO nasabah
                    (nama, nik, alamat, no_telepon, email, tanggal_lahir,
                     status_verifikasi)
                VALUES (%s, %s, %s, %s, %s, %s, 'menunggu')
                """,
                (
                    data["nama"],
                    data["nik"],
                    data["alamat"],
                    data["no_telepon"],
                    data["email"],
                    data["tanggal_lahir"],
                ),
            )
            customer_id = cursor.lastrowid
            cursor.execute(
                """
                INSERT INTO akun_login
                    (username, password_hash, role, id_nasabah, status_akun,
                     wajib_ganti_password)
                VALUES (%s, %s, 'nasabah', %s, 'nonaktif', 0)
                """,
                (
                    data["username"],
                    generate_password_hash(password),
                    customer_id,
                ),
            )

            for document_type in sorted(submitted_documents):
                cursor.execute(
                    """
                    INSERT INTO dokumen_verifikasi (id_nasabah, jenis_dokumen)
                    VALUES (%s, %s)
                    """,
                    (customer_id, document_type),
                )
            record_audit(
                "registration_submitted",
                "nasabah",
                customer_id,
                f"documents={','.join(sorted(submitted_documents))}",
                actor_username=data["username"],
                actor_role="nasabah",
            )
            database.commit()
        except IntegrityError as error:
            database.rollback()
            if error.errno == errorcode.ER_DUP_ENTRY:
                flash("Username, NIK, atau email sudah digunakan.", "error")
                return render_template("register.html")
            raise
        except Exception:
            database.rollback()
            raise
        finally:
            cursor.close()

        flash(
            "Pendaftaran diterima. Setelah admin memeriksa dokumen dan menyetujui rekening, Anda dapat masuk.",
            "success",
        )
        return redirect(url_for("auth.login"))

    return render_template("register.html")


def validate_registration(data, password, password_confirmation):
    """Validate registration fields against the database column sizes."""
    if not all(data.values()) or not password or not password_confirmation:
        return "Semua kolom wajib diisi."
    if len(data["nama"]) > 100 or len(data["alamat"]) > 5000:
        return "Nama atau alamat melebihi batas panjang yang diizinkan."
    if not re.fullmatch(r"[0-9]{16}", data["nik"]):
        return "NIK harus terdiri dari 16 angka."
    if not re.fullmatch(r"[0-9]{8,15}", data["no_telepon"]):
        return "Nomor telepon harus berisi 8 sampai 15 angka."
    if len(data["email"]) > 100 or not re.fullmatch(
        r"[^@\s]+@[^@\s]+\.[^@\s]+", data["email"]
    ):
        return "Format email tidak valid."
    try:
        birth_date = date.fromisoformat(data["tanggal_lahir"])
    except ValueError:
        return "Tanggal lahir tidak valid."
    if birth_date >= date.today():
        return "Tanggal lahir harus sebelum hari ini."
    if not re.fullmatch(r"[A-Za-z0-9_.-]{3,50}", data["username"]):
        return "Username harus 3–50 karakter: huruf, angka, titik, garis bawah, atau tanda hubung."
    if len(password) < 10:
        return "Kata sandi minimal 10 karakter."
    if password != password_confirmation:
        return "Konfirmasi kata sandi tidak cocok."
    return None


@auth_bp.route("/ganti-kata-sandi", methods=["GET", "POST"])
@login_required()
def change_password():
    if request.method == "POST":
        current_password = request.form.get("current_password", "")
        new_password = request.form.get("new_password", "")
        confirmation = request.form.get("password_confirmation", "")
        account = query_one(
            "SELECT password_hash FROM akun_login WHERE id_akun = %s",
            (session["id_akun"],),
        )
        if not account or not check_password_hash(
            account["password_hash"], current_password
        ):
            flash("Kata sandi saat ini tidak sesuai.", "error")
        elif len(new_password) < 10:
            flash("Kata sandi baru minimal 10 karakter.", "error")
        elif new_password != confirmation:
            flash("Konfirmasi kata sandi baru tidak cocok.", "error")
        elif check_password_hash(account["password_hash"], new_password):
            flash("Kata sandi baru harus berbeda dari kata sandi saat ini.", "error")
        else:
            database = get_db()
            cursor = database.cursor()
            try:
                cursor.execute(
                    """
                    UPDATE akun_login
                    SET password_hash = %s, wajib_ganti_password = 0
                    WHERE id_akun = %s
                    """,
                    (generate_password_hash(new_password), session["id_akun"]),
                )
                record_audit("password_changed", "akun", session["id_akun"])
                database.commit()
            except Exception:
                database.rollback()
                raise
            finally:
                cursor.close()
            session.pop("must_change_password", None)
            flash("Kata sandi berhasil diperbarui.", "success")
            return redirect(url_for("auth.index"))
    return render_template("change_password.html")


def create_account_number(cursor):
    """Generate an unused 16-digit account number."""
    for _ in range(10):
        number = str(secrets.randbelow(10**16)).zfill(16)
        cursor.execute(
            "SELECT id_rekening FROM rekening WHERE nomer_rekening = %s",
            (number,),
        )
        if cursor.fetchone() is None:
            return number
    raise RuntimeError("Tidak dapat membuat nomor rekening unik setelah beberapa percobaan.")


@auth_bp.post("/logout")
@login_required()
def logout():
    record_audit("logout", "akun", session["id_akun"])
    get_db().commit()
    session.clear()
    flash("Anda telah keluar dari akun.", "success")
    return redirect(url_for("auth.login"))
