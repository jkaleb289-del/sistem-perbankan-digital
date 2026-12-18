import re
import secrets

from flask import Blueprint, flash, make_response, redirect, render_template, request, session, url_for
from mysql.connector.errors import IntegrityError
from werkzeug.security import generate_password_hash

from banking.audit import record_audit
from banking.auth import INITIAL_BALANCE, create_account_number, login_required, validate_registration
from banking.database import get_db, query_all, query_one


admin_bp = Blueprint("admin", __name__)
ACCOUNT_STATUSES = {"aktif", "suspend", "blokir"}


@admin_bp.get("/admin")
@login_required("staff")
def admin_dashboard():
    stats = query_one(
        """
        SELECT
            (SELECT COUNT(*) FROM nasabah) AS total_nasabah,
            (SELECT COUNT(*) FROM rekening WHERE status = 'aktif') AS rekening_aktif,
            (SELECT COALESCE(SUM(saldo), 0) FROM rekening WHERE status = 'aktif') AS total_saldo,
            (SELECT COUNT(*) FROM pinjaman WHERE status_pinjaman = 'menunggu') AS pinjaman_menunggu,
            (SELECT COUNT(*) FROM nasabah WHERE status_verifikasi = 'menunggu') AS pendaftaran_menunggu
        """
    )
    customers = query_all(
        """
        SELECT n.id_nasabah, n.nama, n.email, n.no_telepon,
               COUNT(r.id_rekening) AS jumlah_rekening,
               COALESCE(SUM(CASE WHEN r.status = 'aktif' THEN r.saldo ELSE 0 END), 0) AS total_saldo
        FROM nasabah AS n
        LEFT JOIN rekening AS r ON r.id_nasabah = n.id_nasabah
        GROUP BY n.id_nasabah, n.nama, n.email, n.no_telepon
        ORDER BY n.nama
        """
    )
    recent = query_all(
        """
        SELECT t.id_transaksi, t.jenis_transaksi, t.jumlah, t.tanggal_transaksi,
               t.keterangan, r.nomer_rekening, n.nama
        FROM transaksi AS t
        JOIN rekening AS r ON r.id_rekening = t.id_rekening
        JOIN nasabah AS n ON n.id_nasabah = r.id_nasabah
        ORDER BY t.tanggal_transaksi DESC, t.id_transaksi DESC
        LIMIT 8
        """
    )
    loans = query_all(
        """
        SELECT p.id_pinjaman, n.nama, p.jumlah_pinjaman, p.bunga,
               p.tenor, p.tanggal_pinjaman, p.status_pinjaman
        FROM pinjaman AS p
        JOIN nasabah AS n ON n.id_nasabah = p.id_nasabah
        ORDER BY p.tanggal_pinjaman DESC
        LIMIT 8
        """
    )
    return render_template(
        "admin_dashboard.html",
        stats=stats,
        customers=customers,
        recent=recent,
        loans=loans,
    )


def render_management(temporary_password=None):
    applications = query_all(
        """
        SELECT n.id_nasabah, n.nama, n.nik, n.alamat, n.no_telepon, n.email,
               n.tanggal_lahir, n.status_verifikasi, a.username
        FROM nasabah AS n
        JOIN akun_login AS a ON a.id_nasabah = n.id_nasabah
        WHERE n.status_verifikasi = 'menunggu'
        ORDER BY n.id_nasabah
        """
    )
    documents = query_all(
        """
        SELECT d.id_dokumen, d.id_nasabah, d.jenis_dokumen, d.status,
               d.catatan, d.diajukan_pada, d.diperiksa_pada
        FROM dokumen_verifikasi AS d
        JOIN nasabah AS n ON n.id_nasabah = d.id_nasabah
        WHERE n.status_verifikasi = 'menunggu'
        ORDER BY d.id_nasabah, d.id_dokumen
        """
    )
    customers = query_all(
        """
        SELECT n.id_nasabah, n.nama, n.nik, n.alamat, n.no_telepon, n.email,
               n.status_verifikasi, a.username
        FROM nasabah AS n
        LEFT JOIN akun_login AS a ON a.id_nasabah = n.id_nasabah
        ORDER BY n.nama
        """
    )
    accounts = query_all(
        """
        SELECT r.id_rekening, r.id_nasabah, r.nomer_rekening, r.saldo, r.status,
               n.nama, n.status_verifikasi, j.nama_jenis
        FROM rekening AS r
        JOIN nasabah AS n ON n.id_nasabah = r.id_nasabah
        JOIN jenis_rekening AS j ON j.id_jenis = r.id_jenis
        ORDER BY r.id_rekening DESC
        """
    )
    account_types = query_all(
        "SELECT id_jenis, nama_jenis FROM jenis_rekening ORDER BY nama_jenis"
    )
    response = make_response(
        render_template(
            "admin_manage.html",
            applications=applications,
            documents=documents,
            customers=customers,
            accounts=accounts,
            account_types=account_types,
            temporary_password=temporary_password,
        )
    )
    response.headers["Cache-Control"] = "no-store"
    return response


@admin_bp.get("/admin/pengelolaan")
@login_required("staff")
def admin_manage():
    return render_management()


@admin_bp.post("/admin/nasabah/tambah")
@login_required("staff")
def add_customer():
    data = {
        "nama": request.form.get("nama", "").strip(),
        "nik": request.form.get("nik", "").strip(),
        "alamat": request.form.get("alamat", "").strip(),
        "no_telepon": request.form.get("no_telepon", "").strip(),
        "email": request.form.get("email", "").strip().lower(),
        "tanggal_lahir": request.form.get("tanggal_lahir", "").strip(),
        "username": request.form.get("username", "").strip(),
    }
    password = request.form.get("temporary_password", "")
    verified = request.form.get("identity_verified") == "yes"
    reason = request.form.get("verification_note", "").strip()
    error = validate_registration(data, password, password)
    if error or not verified or len(reason) < 10:
        flash(
            error or "Verifikasi identitas dan alasan (minimal 10 karakter) wajib diisi.",
            "error",
        )
        return redirect(url_for("admin.admin_manage") + "#tambah-nasabah")

    database = get_db()
    cursor = database.cursor()
    try:
        database.start_transaction()
        cursor.execute(
            """
            INSERT INTO nasabah
                (nama, nik, alamat, no_telepon, email, tanggal_lahir, status_verifikasi)
            VALUES (%s, %s, %s, %s, %s, %s, 'disetujui')
            """,
            (
                data["nama"], data["nik"], data["alamat"], data["no_telepon"],
                data["email"], data["tanggal_lahir"],
            ),
        )
        customer_id = cursor.lastrowid
        cursor.execute(
            """
            INSERT INTO akun_login
                (username, password_hash, role, id_nasabah, status_akun,
                 wajib_ganti_password)
            VALUES (%s, %s, 'nasabah', %s, 'aktif', 1)
            """,
            (data["username"], generate_password_hash(password), customer_id),
        )
        record_audit(
            "customer_created",
            "nasabah",
            customer_id,
            f"identity_verified;account_password_change_required;note={reason}",
        )
        database.commit()
    except IntegrityError:
        database.rollback()
        flash("NIK, email, atau username sudah digunakan.", "error")
        return redirect(url_for("admin.admin_manage") + "#tambah-nasabah")
    except Exception:
        database.rollback()
        raise
    finally:
        cursor.close()
    flash("Nasabah dan akun login berhasil dibuat. Belum ada rekening.", "success")
    return redirect(url_for("admin.admin_manage") + "#buka-rekening")


@admin_bp.post("/admin/rekening/buka")
@login_required("staff")
def open_account():
    try:
        customer_id = int(request.form.get("id_nasabah", ""))
        account_type_id = int(request.form.get("id_jenis", ""))
    except ValueError:
        flash("Pilih nasabah dan jenis rekening yang valid.", "error")
        return redirect(url_for("admin.admin_manage") + "#buka-rekening")

    database = get_db()
    cursor = database.cursor(dictionary=True)
    try:
        database.start_transaction()
        cursor.execute(
            """
            SELECT n.id_nasabah
            FROM nasabah AS n
            WHERE n.id_nasabah = %s AND n.status_verifikasi = 'disetujui'
            FOR UPDATE
            """,
            (customer_id,),
        )
        customer = cursor.fetchone()
        cursor.execute(
            "SELECT id_jenis FROM jenis_rekening WHERE id_jenis = %s",
            (account_type_id,),
        )
        account_type = cursor.fetchone()
        if not customer or not account_type:
            database.rollback()
            flash("Nasabah belum disetujui atau jenis rekening tidak tersedia.", "error")
            return redirect(url_for("admin.admin_manage") + "#buka-rekening")

        number = create_account_number(cursor)
        cursor.execute(
            """
            INSERT INTO rekening (id_nasabah, id_jenis, nomer_rekening, saldo, status)
            VALUES (%s, %s, %s, 0, 'aktif')
            """,
            (customer_id, account_type_id, number),
        )
        account_id = cursor.lastrowid
        cursor.execute(
            """
            INSERT INTO transaksi
                (id_rekening, jenis_transaksi, jumlah, keterangan)
            VALUES (%s, 'buka_rekening', 0, 'Pembukaan rekening; saldo awal Rp0')
            """,
            (account_id,),
        )
        transaction_id = cursor.lastrowid
        cursor.execute(
            """
            INSERT INTO mutasi_saldo
                (id_rekening, id_transaksi, jenis_mutasi, saldo_awal, saldo_akhir)
            VALUES (%s, %s, 'kredit', 0, 0)
            """,
            (account_id, transaction_id),
        )
        record_audit(
            "account_opened", "rekening", account_id,
            f"customer_id={customer_id};initial_balance=0",
        )
        database.commit()
    except Exception:
        database.rollback()
        raise
    finally:
        cursor.close()
    flash(f"Rekening {number} berhasil dibuka dengan saldo awal Rp0.", "success")
    return redirect(url_for("admin.admin_manage") + "#rekening")


@admin_bp.post("/admin/pendaftaran/<int:customer_id>/dokumen/<int:document_id>")
@login_required("staff")
def review_document(customer_id, document_id):
    status = request.form.get("status", "")
    note = request.form.get("catatan", "").strip()
    if (
        status not in {"valid", "ditolak"}
        or len(note) > 500
        or (status == "ditolak" and not note)
    ):
        flash("Status dokumen tidak valid; alasan wajib diisi untuk penolakan.", "error")
        return redirect(url_for("admin.admin_manage") + "#pendaftaran")

    database = get_db()
    cursor = database.cursor(dictionary=True)
    try:
        cursor.execute(
            """
            SELECT jenis_dokumen
            FROM dokumen_verifikasi
            WHERE id_dokumen = %s AND id_nasabah = %s
            """,
            (document_id, customer_id),
        )
        document = cursor.fetchone()
        cursor.execute(
            "SELECT status_verifikasi FROM nasabah WHERE id_nasabah = %s",
            (customer_id,),
        )
        applicant = cursor.fetchone()
        if not document or not applicant or applicant["status_verifikasi"] != "menunggu":
            database.rollback()
            flash("Pengajuan atau dokumen tidak ditemukan atau sudah diproses.", "error")
            return redirect(url_for("admin.admin_manage") + "#pendaftaran")
        cursor.execute(
            """
            UPDATE dokumen_verifikasi
            SET status = %s, catatan = %s, diperiksa_oleh = %s, diperiksa_pada = NOW()
            WHERE id_dokumen = %s
            """,
            (status, note or None, session["id_akun"], document_id),
        )
        record_audit(
            "document_reviewed",
            "dokumen",
            document_id,
            f"type={document['jenis_dokumen']};status={status}",
        )
        database.commit()
    except Exception:
        database.rollback()
        raise
    finally:
        cursor.close()
    flash("Hasil pemeriksaan dokumen tersimpan.", "success")
    return redirect(url_for("admin.admin_manage") + "#pendaftaran")


@admin_bp.post("/admin/pendaftaran/<int:customer_id>/keputusan")
@login_required("staff")
def decide_application(customer_id):
    decision = request.form.get("decision", "")
    reason = request.form.get("verification_note", "").strip()
    verified = request.form.get("identity_verified") == "yes"
    if decision not in {"approve", "reject"} or not verified or len(reason) < 10:
        flash("Verifikasi identitas dan alasan keputusan (minimal 10 karakter) wajib diisi.", "error")
        return redirect(url_for("admin.admin_manage") + "#pendaftaran")

    database = get_db()
    cursor = database.cursor(dictionary=True)
    try:
        database.start_transaction()
        cursor.execute(
            """
            SELECT n.id_nasabah, a.id_akun
            FROM nasabah AS n
            JOIN akun_login AS a ON a.id_nasabah = n.id_nasabah
            WHERE n.id_nasabah = %s AND n.status_verifikasi = 'menunggu'
            FOR UPDATE
            """,
            (customer_id,),
        )
        applicant = cursor.fetchone()
        if not applicant:
            database.rollback()
            flash("Pengajuan tidak ditemukan atau sudah diproses.", "error")
            return redirect(url_for("admin.admin_manage") + "#pendaftaran")

        if decision == "approve":
            cursor.execute(
                """
                SELECT id_dokumen, jenis_dokumen, status
                FROM dokumen_verifikasi
                WHERE id_nasabah = %s
                FOR UPDATE
                """,
                (customer_id,),
            )
            documents = cursor.fetchall()
            if not documents or not any(
                doc["jenis_dokumen"] == "KTP" and doc["status"] == "valid"
                for doc in documents
            ) or any(doc["status"] != "valid" for doc in documents):
                database.rollback()
                flash("Setiap dokumen wajib diperiksa dan dinyatakan valid sebelum persetujuan.", "error")
                return redirect(url_for("admin.admin_manage") + "#pendaftaran")
            cursor.execute(
                """
                SELECT id_jenis, saldo_minimum FROM jenis_rekening
                WHERE nama_jenis = 'reguler'
                ORDER BY id_jenis LIMIT 1
                """
            )
            account_type = cursor.fetchone()
            if not account_type or INITIAL_BALANCE < account_type["saldo_minimum"]:
                database.rollback()
                flash("Jenis rekening reguler tidak tersedia atau saldo demo kurang dari minimum.", "error")
                return redirect(url_for("admin.admin_manage") + "#pendaftaran")
            account_number = create_account_number(cursor)
            cursor.execute(
                """
                INSERT INTO rekening
                    (id_nasabah, id_jenis, nomer_rekening, saldo, status)
                VALUES (%s, %s, %s, %s, 'aktif')
                """,
                (customer_id, account_type["id_jenis"], account_number, INITIAL_BALANCE),
            )
            account_id = cursor.lastrowid
            cursor.execute(
                """
                INSERT INTO transaksi
                    (id_rekening, jenis_transaksi, jumlah, keterangan)
                VALUES (%s, 'buka_rekening', %s, 'Saldo awal pendaftaran (nilai demo)')
                """,
                (account_id, INITIAL_BALANCE),
            )
            transaction_id = cursor.lastrowid
            cursor.execute(
                """
                INSERT INTO mutasi_saldo
                    (id_rekening, id_transaksi, jenis_mutasi, saldo_awal, saldo_akhir)
                VALUES (%s, %s, 'kredit', 0, %s)
                """,
                (account_id, transaction_id, INITIAL_BALANCE),
            )
            cursor.execute(
                "UPDATE nasabah SET status_verifikasi = 'disetujui' WHERE id_nasabah = %s",
                (customer_id,),
            )
            cursor.execute(
                "UPDATE akun_login SET status_akun = 'aktif' WHERE id_akun = %s",
                (applicant["id_akun"],),
            )
            action = "application_approved"
            details = (
                f"verified;account_id={account_id};"
                f"demo_initial_balance={INITIAL_BALANCE};note={reason}"
            )
        else:
            cursor.execute(
                "UPDATE nasabah SET status_verifikasi = 'ditolak' WHERE id_nasabah = %s",
                (customer_id,),
            )
            action = "application_rejected"
            details = f"verified;login remains inactive;note={reason}"
        record_audit(action, "nasabah", customer_id, details)
        database.commit()
    except Exception:
        database.rollback()
        raise
    finally:
        cursor.close()

    flash(
        "Pendaftaran disetujui dan rekening reguler demo dibuka."
        if decision == "approve"
        else "Pendaftaran ditolak; akun tetap nonaktif.",
        "success",
    )
    return redirect(url_for("admin.admin_manage") + "#pendaftaran")


@admin_bp.post("/admin/rekening/<int:account_id>/status")
@login_required("staff")
def change_account_status(account_id):
    status = request.form.get("status", "")
    reason = request.form.get("reason", "").strip()
    if status not in ACCOUNT_STATUSES or len(reason) < 5:
        flash("Pilih status rekening dan isi alasan (minimal 5 karakter).", "error")
        return redirect(url_for("admin.admin_manage") + "#rekening")
    database = get_db()
    cursor = database.cursor()
    try:
        cursor.execute(
            "SELECT id_rekening, status FROM rekening WHERE id_rekening = %s FOR UPDATE",
            (account_id,),
        )
        account = cursor.fetchone()
        if account is None:
            database.rollback()
            flash("Rekening tidak ditemukan.", "error")
            return redirect(url_for("admin.admin_manage") + "#rekening")
        cursor.execute(
            "UPDATE rekening SET status = %s WHERE id_rekening = %s",
            (status, account_id),
        )
        record_audit(
            "account_status_changed",
            "rekening",
            account_id,
            f"old_status={account[1]};status={status};reason={reason}",
        )
        database.commit()
    except Exception:
        database.rollback()
        raise
    finally:
        cursor.close()
    flash(f"Status rekening diperbarui menjadi {status}.", "success")
    return redirect(url_for("admin.admin_manage") + "#rekening")


@admin_bp.post("/admin/nasabah/<int:customer_id>/kontak")
@login_required("staff")
def update_customer_contact(customer_id):
    phone = request.form.get("no_telepon", "").strip()
    email = request.form.get("email", "").strip().lower()
    address = request.form.get("alamat", "").strip()
    verified = request.form.get("identity_verified") == "yes"
    reason = request.form.get("verification_note", "").strip()
    if (
        not verified
        or len(reason) < 10
        or not re.fullmatch(r"[0-9]{8,15}", phone)
        or len(email) > 100
        or not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email)
        or not address
        or len(address) > 5000
    ):
        flash("Verifikasi identitas, alasan, dan data kontak yang valid wajib diisi.", "error")
        return redirect(url_for("admin.admin_manage") + f"#nasabah-{customer_id}")

    database = get_db()
    cursor = database.cursor()
    try:
        cursor.execute(
            "SELECT id_nasabah FROM nasabah WHERE id_nasabah = %s",
            (customer_id,),
        )
        if cursor.fetchone() is None:
            database.rollback()
            flash("Nasabah tidak ditemukan.", "error")
            return redirect(url_for("admin.admin_manage") + f"#nasabah-{customer_id}")
        cursor.execute(
            """
            UPDATE nasabah SET no_telepon = %s, email = %s, alamat = %s
            WHERE id_nasabah = %s
            """,
            (phone, email, address, customer_id),
        )
        record_audit(
            "customer_contact_updated",
            "nasabah",
            customer_id,
            f"fields=phone,email,address;identity_verified;note={reason}",
        )
        database.commit()
    except IntegrityError:
        database.rollback()
        flash("Email tersebut sudah digunakan nasabah lain.", "error")
        return redirect(url_for("admin.admin_manage") + f"#nasabah-{customer_id}")
    except Exception:
        database.rollback()
        raise
    finally:
        cursor.close()
    flash("Data kontak nasabah berhasil diperbarui.", "success")
    return redirect(url_for("admin.admin_manage") + f"#nasabah-{customer_id}")


@admin_bp.post("/admin/nasabah/<int:customer_id>/reset-password")
@login_required("staff")
def reset_customer_password(customer_id):
    verified = request.form.get("identity_verified") == "yes"
    reason = request.form.get("verification_note", "").strip()
    if not verified or len(reason) < 10:
        flash("Verifikasi identitas dan alasan (minimal 10 karakter) wajib diisi.", "error")
        return redirect(url_for("admin.admin_manage") + f"#nasabah-{customer_id}")
    temporary_password = secrets.token_urlsafe(18)
    database = get_db()
    cursor = database.cursor()
    try:
        cursor.execute(
            """
            UPDATE akun_login
            SET password_hash = %s, wajib_ganti_password = 1
            WHERE id_nasabah = %s AND role = 'nasabah'
            """,
            (generate_password_hash(temporary_password), customer_id),
        )
        if cursor.rowcount != 1:
            database.rollback()
            flash("Akun login nasabah tidak ditemukan.", "error")
            return redirect(url_for("admin.admin_manage") + f"#nasabah-{customer_id}")
        record_audit(
            "customer_password_reset",
            "nasabah",
            customer_id,
            f"identity_verified;password_change_required;note={reason}",
        )
        database.commit()
    except Exception:
        database.rollback()
        raise
    finally:
        cursor.close()
    return render_management(temporary_password=temporary_password)


@admin_bp.get("/admin/audit")
@login_required("staff")
def audit_log():
    page = max(request.args.get("page", 1, type=int) or 1, 1)
    page_size = 50
    total = query_one("SELECT COUNT(*) AS total FROM audit_log")["total"]
    entries = query_all(
        """
        SELECT id_audit, actor_username, actor_role, aksi AS action, target_type,
               target_id, details, created_at
        FROM audit_log
        ORDER BY id_audit DESC
        LIMIT %s OFFSET %s
        """,
        (page_size, (page - 1) * page_size),
    )
    return render_template(
        "admin_audit.html",
        entries=entries,
        page=page,
        pages=max((total + page_size - 1) // page_size, 1),
    )
