from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

from flask import Blueprint, flash, redirect, render_template, request, session, url_for

from banking.audit import record_audit
from banking.auth import login_required
from banking.database import get_db, query_all, query_one


customers_bp = Blueprint("customers", __name__)
CENT = Decimal("0.01")
MAX_MONEY = Decimal("9999999999999.99")


@customers_bp.get("/nasabah")
@login_required("nasabah")
def customer_dashboard():
    customer_id = session["id_nasabah"]
    accounts = query_all(
        """
        SELECT r.id_rekening, r.nomer_rekening, r.saldo, r.status,
               j.nama_jenis, j.saldo_minimum
        FROM rekening AS r
        JOIN jenis_rekening AS j ON j.id_jenis = r.id_jenis
        WHERE r.id_nasabah = %s
        ORDER BY r.id_rekening
        """,
        (customer_id,),
    )
    transactions = query_all(
        """
        SELECT t.id_transaksi, t.jenis_transaksi, t.jumlah,
               t.tanggal_transaksi, t.keterangan, r.nomer_rekening
        FROM transaksi AS t
        JOIN rekening AS r ON r.id_rekening = t.id_rekening
        WHERE r.id_nasabah = %s
        ORDER BY t.tanggal_transaksi DESC, t.id_transaksi DESC
        LIMIT 10
        """,
        (customer_id,),
    )
    loans = query_all(
        """
        SELECT id_pinjaman, jumlah_pinjaman, bunga, tenor,
               tanggal_pinjaman, status_pinjaman
        FROM pinjaman
        WHERE id_nasabah = %s
        ORDER BY tanggal_pinjaman DESC
        """,
        (customer_id,),
    )
    total_saldo = sum((Decimal(str(item["saldo"])) for item in accounts), Decimal("0"))
    return render_template(
        "customer_dashboard.html",
        accounts=accounts,
        transactions=transactions,
        loans=loans,
        total_saldo=total_saldo,
    )


@customers_bp.post("/transfer")
@login_required("nasabah")
def transfer():
    try:
        source_id = int(request.form.get("rekening_asal", ""))
        destination_number = request.form.get("rekening_tujuan", "").strip()
        amount = Decimal(request.form.get("jumlah", "")).quantize(
            CENT, rounding=ROUND_HALF_UP
        )
    except (ValueError, InvalidOperation):
        flash("Periksa kembali rekening dan jumlah transfer.", "error")
        return redirect(url_for("customers.customer_dashboard"))

    if (
        not destination_number
        or not amount.is_finite()
        or amount <= 0
        or amount > MAX_MONEY
    ):
        flash("Nomor rekening tujuan dan jumlah transfer harus valid.", "error")
        return redirect(url_for("customers.customer_dashboard"))

    database = get_db()
    cursor = database.cursor(dictionary=True)
    try:
        database.start_transaction()
        source = query_one(
            """
            SELECT id_rekening, nomer_rekening
            FROM rekening
            WHERE id_rekening = %s AND id_nasabah = %s AND status = 'aktif'
            """,
            (source_id, session["id_nasabah"]),
        )
        destination = query_one(
            """
            SELECT id_rekening, nomer_rekening
            FROM rekening
            WHERE nomer_rekening = %s AND status = 'aktif'
            """,
            (destination_number,),
        )
        if not source or not destination:
            database.rollback()
            flash("Rekening asal atau tujuan tidak ditemukan / tidak aktif.", "error")
            return redirect(url_for("customers.customer_dashboard"))
        if source["id_rekening"] == destination["id_rekening"]:
            database.rollback()
            flash("Rekening tujuan harus berbeda dari rekening asal.", "error")
            return redirect(url_for("customers.customer_dashboard"))

        locked_source, locked_destination = lock_transfer_accounts(
            cursor, source["id_rekening"], destination["id_rekening"]
        )
        if (
            not locked_source
            or not locked_destination
            or locked_source["status"] != "aktif"
            or locked_destination["status"] != "aktif"
        ):
            database.rollback()
            flash("Status rekening berubah. Silakan coba kembali.", "error")
            return redirect(url_for("customers.customer_dashboard"))

        balance_before = Decimal(str(locked_source["saldo"]))
        balance_after = balance_before - amount
        minimum = Decimal(str(locked_source["saldo_minimum"]))
        if balance_after < minimum:
            database.rollback()
            flash("Saldo tidak cukup atau akan berada di bawah saldo minimum.", "error")
            return redirect(url_for("customers.customer_dashboard"))

        destination_before = Decimal(str(locked_destination["saldo"]))
        destination_after = destination_before + amount
        if destination_after > MAX_MONEY:
            database.rollback()
            flash("Saldo rekening tujuan melebihi batas maksimum sistem.", "error")
            return redirect(url_for("customers.customer_dashboard"))

        record_transfer(
            cursor,
            source,
            destination,
            destination_number,
            amount,
            balance_before,
            balance_after,
            destination_before,
            destination_after,
        )
        record_audit(
            "transfer_completed",
            "rekening",
            source["id_rekening"],
            f"destination_account_id={destination['id_rekening']};amount={amount}",
        )
        database.commit()
        flash("Transfer berhasil diproses.", "success")
    except Exception:
        database.rollback()
        raise
    finally:
        cursor.close()
    return redirect(url_for("customers.customer_dashboard"))


def lock_transfer_accounts(cursor, source_id, destination_id):
    """Lock both accounts in a consistent order while processing a transfer."""
    account_ids = sorted((source_id, destination_id))
    cursor.execute(
        """
        SELECT r.id_rekening, r.nomer_rekening, r.saldo, r.status,
               j.saldo_minimum
        FROM rekening AS r
        JOIN jenis_rekening AS j ON j.id_jenis = r.id_jenis
        WHERE r.id_rekening IN (%s, %s)
        ORDER BY r.id_rekening
        FOR UPDATE
        """,
        tuple(account_ids),
    )
    accounts = {row["id_rekening"]: row for row in cursor.fetchall()}
    return accounts.get(source_id), accounts.get(destination_id)


def record_transfer(
    cursor,
    source,
    destination,
    destination_number,
    amount,
    source_balance_before,
    source_balance_after,
    destination_balance_before,
    destination_balance_after,
):
    """Write transfer transactions, balances, transfer details, and ledger rows."""
    cursor.execute(
        """
        INSERT INTO transaksi
            (id_rekening, jenis_transaksi, jumlah, keterangan)
        VALUES (%s, 'transfer_keluar', %s, %s)
        """,
        (
            source["id_rekening"],
            amount,
            f"Transfer ke rekening {destination_number}",
        ),
    )
    source_transaction_id = cursor.lastrowid
    cursor.execute(
        """
        INSERT INTO transaksi
            (id_rekening, jenis_transaksi, jumlah, keterangan)
        VALUES (%s, 'transfer_masuk', %s, %s)
        """,
        (
            destination["id_rekening"],
            amount,
            f"Transfer dari rekening {source['nomer_rekening']}",
        ),
    )
    destination_transaction_id = cursor.lastrowid
    cursor.execute(
        "UPDATE rekening SET saldo = %s WHERE id_rekening = %s",
        (source_balance_after, source["id_rekening"]),
    )
    cursor.execute(
        "UPDATE rekening SET saldo = %s WHERE id_rekening = %s",
        (destination_balance_after, destination["id_rekening"]),
    )
    cursor.execute(
        """
        INSERT INTO transfer
            (id_transaksi, rekening_asal, rekening_tujuan, biaya_transfer)
        VALUES (%s, %s, %s, %s)
        """,
        (source_transaction_id, source["id_rekening"], destination["id_rekening"], 0),
    )
    cursor.executemany(
        """
        INSERT INTO mutasi_saldo
            (id_rekening, id_transaksi, jenis_mutasi, saldo_awal, saldo_akhir)
        VALUES (%s, %s, %s, %s, %s)
        """,
        [
            (
                source["id_rekening"],
                source_transaction_id,
                "debit",
                source_balance_before,
                source_balance_after,
            ),
            (
                destination["id_rekening"],
                destination_transaction_id,
                "kredit",
                destination_balance_before,
                destination_balance_after,
            ),
        ],
    )
