-- Jalankan satu kali pada database sistem_perbankan_digital yang sudah ada.
ALTER TABLE nasabah
  ADD COLUMN status_verifikasi ENUM('menunggu', 'disetujui', 'ditolak')
    NOT NULL DEFAULT 'disetujui';

ALTER TABLE akun_login
  ADD COLUMN wajib_ganti_password TINYINT(1) NOT NULL DEFAULT 0;

CREATE TABLE dokumen_verifikasi (
  id_dokumen INT NOT NULL AUTO_INCREMENT,
  id_nasabah INT NOT NULL,
  jenis_dokumen VARCHAR(100) NOT NULL,
  status ENUM('menunggu', 'valid', 'ditolak') NOT NULL DEFAULT 'menunggu',
  catatan VARCHAR(500) DEFAULT NULL,
  diperiksa_oleh INT DEFAULT NULL,
  diajukan_pada DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  diperiksa_pada DATETIME DEFAULT NULL,
  PRIMARY KEY (id_dokumen),
  UNIQUE KEY uq_dokumen_nasabah_jenis (id_nasabah, jenis_dokumen),
  CONSTRAINT dokumen_nasabah_fk
    FOREIGN KEY (id_nasabah) REFERENCES nasabah (id_nasabah) ON DELETE CASCADE,
  CONSTRAINT dokumen_pemeriksa_fk
    FOREIGN KEY (diperiksa_oleh) REFERENCES akun_login (id_akun) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE audit_log (
  id_audit BIGINT NOT NULL AUTO_INCREMENT,
  actor_id INT DEFAULT NULL,
  actor_username VARCHAR(50) NOT NULL,
  actor_role VARCHAR(20) NOT NULL,
  aksi VARCHAR(80) NOT NULL,
  target_type VARCHAR(40) DEFAULT NULL,
  target_id BIGINT DEFAULT NULL,
  details VARCHAR(500) DEFAULT NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id_audit),
  KEY ix_audit_created_at (created_at),
  KEY ix_audit_actor (actor_id),
  CONSTRAINT audit_actor_fk
    FOREIGN KEY (actor_id) REFERENCES akun_login (id_akun) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
