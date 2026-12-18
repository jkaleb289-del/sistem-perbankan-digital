-- phpMyAdmin SQL Dump
-- version 5.2.3
-- https://www.phpmyadmin.net/
--
-- Host: localhost:3306
-- Generation Time: Dec 13, 2026 at 12:05 PM
-- Server version: 8.4.3
-- PHP Version: 8.3.33

SET SQL_MODE = "NO_AUTO_VALUE_ON_ZERO";
START TRANSACTION;
SET time_zone = "+00:00";


/*!40101 SET @OLD_CHARACTER_SET_CLIENT=@@CHARACTER_SET_CLIENT */;
/*!40101 SET @OLD_CHARACTER_SET_RESULTS=@@CHARACTER_SET_RESULTS */;
/*!40101 SET @OLD_COLLATION_CONNECTION=@@COLLATION_CONNECTION */;
/*!40101 SET NAMES utf8mb4 */;

--
-- Database: `sistem_perbankan_digital`
--

-- --------------------------------------------------------

--
-- Table structure for table `akun_login`
--

CREATE TABLE `akun_login` (
  `id_akun` int NOT NULL,
  `username` varchar(50) NOT NULL,
  `password_hash` varchar(255) NOT NULL,
  `role` enum('nasabah','staff') NOT NULL,
  `id_nasabah` int DEFAULT NULL,
  `id_staff` int DEFAULT NULL,
  `status_akun` enum('aktif','nonaktif') NOT NULL DEFAULT 'aktif',
  `wajib_ganti_password` tinyint(1) NOT NULL DEFAULT '0',
  `dibuat_pada` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `terakhir_login` datetime DEFAULT NULL
) ;

--
-- Dumping data for table `akun_login`
--

INSERT INTO `akun_login` (`id_akun`, `username`, `password_hash`, `role`, `id_nasabah`, `id_staff`, `status_akun`, `wajib_ganti_password`, `dibuat_pada`, `terakhir_login`) VALUES
(1, 'andi', 'pbkdf2:sha256:600000$fdb6219a99358c97$b05040fe728175ce7790412f68e5dec61d9e5c1c2e15682c8958e066fa8ecbcf', 'nasabah', 6, NULL, 'aktif', 0, '2026-12-13 11:53:05', NULL),
(2, 'staff', 'pbkdf2:sha256:600000$d5d59122bfe76ddc$bebb101a1d3f502889d948397fb7b60771c74d03dcb923141c5c5f64abd25c90', 'staff', NULL, 1, 'aktif', 0, '2026-12-13 11:53:05', NULL);

-- --------------------------------------------------------

--
-- Table structure for table `angsuran`
--

CREATE TABLE `angsuran` (
  `id_angsuran` int NOT NULL,
  `id_pinjaman` int NOT NULL,
  `angsuran` int NOT NULL,
  `jumlah_bayar` decimal(15,5) NOT NULL,
  `tanggal_bayar` date NOT NULL,
  `status` varchar(20) NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

--
-- Dumping data for table `angsuran`
--

INSERT INTO `angsuran` (`id_angsuran`, `id_pinjaman`, `angsuran`, `jumlah_bayar`, `tanggal_bayar`, `status`) VALUES
(1, 1, 1, 437500.00000, '2026-12-04', 'Lunas');

-- --------------------------------------------------------

--
-- Table structure for table `jenis_rekening`
--

CREATE TABLE `jenis_rekening` (
  `id_jenis` int NOT NULL,
  `nama_jenis` varchar(50) NOT NULL,
  `biaya_admin` decimal(15,2) NOT NULL,
  `saldo_minimum` decimal(15,5) NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

--
-- Dumping data for table `jenis_rekening`
--

INSERT INTO `jenis_rekening` (`id_jenis`, `nama_jenis`, `biaya_admin`, `saldo_minimum`) VALUES
(1, 'reguler', 2500.00, 50000.00000);

-- --------------------------------------------------------

--
-- Table structure for table `kartu_atm`
--

CREATE TABLE `kartu_atm` (
  `id_kartu` int NOT NULL,
  `id_rekening` int NOT NULL,
  `nomor_kartu` varchar(20) NOT NULL,
  `tanggal_kadaluarsa` date NOT NULL,
  `status_kartu` varchar(20) NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

--
-- Dumping data for table `kartu_atm`
--

INSERT INTO `kartu_atm` (`id_kartu`, `id_rekening`, `nomor_kartu`, `tanggal_kadaluarsa`, `status_kartu`) VALUES
(1, 6, '5200123400000002', '2030-12-31', 'Aktif');

-- --------------------------------------------------------

--
-- Table structure for table `mutasi_saldo`
--

CREATE TABLE `mutasi_saldo` (
  `id_mutasi` int NOT NULL,
  `id_rekening` int NOT NULL,
  `id_transaksi` int NOT NULL,
  `jenis_mutasi` varchar(20) NOT NULL,
  `saldo_awal` decimal(15,2) NOT NULL,
  `saldo_akhir` decimal(15,2) NOT NULL,
  `tanggal_mutasi` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

--
-- Dumping data for table `mutasi_saldo`
--

INSERT INTO `mutasi_saldo` (`id_mutasi`, `id_rekening`, `id_transaksi`, `jenis_mutasi`, `saldo_awal`, `saldo_akhir`, `tanggal_mutasi`) VALUES
(1, 6, 1, 'debit', 1500000.00, 1300000.00, '2026-12-04 13:45:22');

-- --------------------------------------------------------

--
-- Table structure for table `nasabah`
--

CREATE TABLE `nasabah` (
  `id_nasabah` int NOT NULL,
  `nama` varchar(100) NOT NULL,
  `nik` varchar(20) NOT NULL,
  `alamat` text NOT NULL,
  `no_telepon` varchar(15) NOT NULL,
  `email` varchar(100) NOT NULL,
  `tanggal_lahir` date NOT NULL,
  `status_verifikasi` enum('menunggu','disetujui','ditolak') NOT NULL DEFAULT 'disetujui'
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

--
-- Dumping data for table `nasabah`
--

INSERT INTO `nasabah` (`id_nasabah`, `nama`, `nik`, `alamat`, `no_telepon`, `email`, `tanggal_lahir`, `status_verifikasi`) VALUES
(6, 'Andi Pratama', '3374011501990001', 'Surakarta, Jawa Tengah', '081234560001', 'andi.pratama@example.com', '1999-01-15', 'disetujui'),
(7, 'Siti Rahmawati', '3374022202000002', 'Sukoharjo, Jawa Tengah', '081234560002', 'siti.rahmawati@example.com', '2000-02-22', 'disetujui'),
(8, 'Budi Santoso', '3374031001980003', 'Klaten, Jawa Tengah', '081234560003', 'budi.santoso@example.com', '1998-03-10', 'disetujui'),
(9, 'Dewi Lestari', '3374040502010004', 'Karanganyar, Jawa Tengah', '081234560004', 'dewi.lestari@example.com', '2001-04-05', 'disetujui'),
(10, 'Rizky Firmansyah', '3374051819970005', 'Boyolali, Jawa Tengah', '081234560005', 'rizky.firmansyah@example.com', '1997-05-18', 'disetujui');

-- --------------------------------------------------------

--
-- Table structure for table `pinjaman`
--

CREATE TABLE `pinjaman` (
  `id_pinjaman` int NOT NULL,
  `id_nasabah` int NOT NULL,
  `jumlah_pinjaman` decimal(15,2) NOT NULL,
  `bunga` decimal(5,2) NOT NULL,
  `tenor` int NOT NULL,
  `tanggal_pinjaman` date NOT NULL,
  `status_pinjaman` varchar(30) NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

--
-- Dumping data for table `pinjaman`
--

INSERT INTO `pinjaman` (`id_pinjaman`, `id_nasabah`, `jumlah_pinjaman`, `bunga`, `tenor`, `tanggal_pinjaman`, `status_pinjaman`) VALUES
(1, 6, 5000000.00, 5.00, 12, '2026-10-01', 'disetujui');

-- --------------------------------------------------------

--
-- Table structure for table `rekening`
--

CREATE TABLE `rekening` (
  `id_rekening` int NOT NULL,
  `id_nasabah` int NOT NULL,
  `id_jenis` int NOT NULL,
  `nomer_rekening` varchar(20) NOT NULL,
  `saldo` decimal(15,2) NOT NULL,
  `tanggal_dibuat` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `status` varchar(20) NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

--
-- Dumping data for table `rekening`
--

INSERT INTO `rekening` (`id_rekening`, `id_nasabah`, `id_jenis`, `nomer_rekening`, `saldo`, `tanggal_dibuat`, `status`) VALUES
(6, 6, 1, '1000000003', 7500000.00, '2026-12-04 13:37:21', 'aktif');

-- --------------------------------------------------------

--
-- Table structure for table `staff`
--

CREATE TABLE `staff` (
  `id_staff` int NOT NULL,
  `nama` varchar(100) NOT NULL,
  `nik` varchar(20) NOT NULL,
  `alamat` text NOT NULL,
  `no_telepon` varchar(15) NOT NULL,
  `email` varchar(100) NOT NULL,
  `tanggal_lahir` date NOT NULL,
  `jabatan` varchar(50) NOT NULL,
  `tanggal_masuk` date NOT NULL,
  `status_pegawai` enum('aktif','nonaktif') NOT NULL DEFAULT 'aktif'
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

--
-- Dumping data for table `staff`
--

INSERT INTO `staff` (`id_staff`, `nama`, `nik`, `alamat`, `no_telepon`, `email`, `tanggal_lahir`, `jabatan`, `tanggal_masuk`, `status_pegawai`) VALUES
(1, 'Admin Bank', '3374060101900001', 'Surakarta, Jawa Tengah', '081234560010', 'staff.bank@example.com', '1990-01-06', 'Administrator', '2024-01-02', 'aktif');

-- --------------------------------------------------------

--
-- Table structure for table `transaksi`
--

CREATE TABLE `transaksi` (
  `id_transaksi` int NOT NULL,
  `id_rekening` int NOT NULL,
  `jenis_transaksi` varchar(30) NOT NULL,
  `jumlah` decimal(15,2) NOT NULL,
  `tanggal_transaksi` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `keterangan` text NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

--
-- Dumping data for table `transaksi`
--

INSERT INTO `transaksi` (`id_transaksi`, `id_rekening`, `jenis_transaksi`, `jumlah`, `tanggal_transaksi`, `keterangan`) VALUES
(1, 6, 'setor', 100000.00, '2026-12-04 13:40:06', 'Setoran tunai');

-- --------------------------------------------------------

--
-- Table structure for table `transfer`
--

CREATE TABLE `transfer` (
  `id_transfer` int NOT NULL,
  `id_transaksi` int NOT NULL,
  `rekening_asal` int NOT NULL,
  `rekening_tujuan` int NOT NULL,
  `biaya_transfer` decimal(15,2) DEFAULT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

-- --------------------------------------------------------

CREATE TABLE `dokumen_verifikasi` (
  `id_dokumen` int NOT NULL AUTO_INCREMENT,
  `id_nasabah` int NOT NULL,
  `jenis_dokumen` varchar(100) NOT NULL,
  `status` enum('menunggu','valid','ditolak') NOT NULL DEFAULT 'menunggu',
  `catatan` varchar(500) DEFAULT NULL,
  `diperiksa_oleh` int DEFAULT NULL,
  `diajukan_pada` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `diperiksa_pada` datetime DEFAULT NULL,
  PRIMARY KEY (`id_dokumen`),
  UNIQUE KEY `uq_dokumen_nasabah_jenis` (`id_nasabah`,`jenis_dokumen`),
  KEY `ix_dokumen_pemeriksa` (`diperiksa_oleh`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

-- --------------------------------------------------------

CREATE TABLE `audit_log` (
  `id_audit` bigint NOT NULL AUTO_INCREMENT,
  `actor_id` int DEFAULT NULL,
  `actor_username` varchar(50) NOT NULL,
  `actor_role` varchar(20) NOT NULL,
  `aksi` varchar(80) NOT NULL,
  `target_type` varchar(40) DEFAULT NULL,
  `target_id` bigint DEFAULT NULL,
  `details` varchar(500) DEFAULT NULL,
  `created_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id_audit`),
  KEY `ix_audit_created_at` (`created_at`),
  KEY `ix_audit_actor` (`actor_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

--
-- Indexes for dumped tables
--

--
-- Indexes for table `akun_login`
--
ALTER TABLE `akun_login`
  ADD PRIMARY KEY (`id_akun`),
  ADD UNIQUE KEY `uq_akun_username` (`username`),
  ADD UNIQUE KEY `uq_akun_nasabah` (`id_nasabah`),
  ADD UNIQUE KEY `uq_akun_staff` (`id_staff`);

--
-- Indexes for table `angsuran`
--
ALTER TABLE `angsuran`
  ADD PRIMARY KEY (`id_angsuran`),
  ADD KEY `id_pinjaman` (`id_pinjaman`);

--
-- Indexes for table `jenis_rekening`
--
ALTER TABLE `jenis_rekening`
  ADD PRIMARY KEY (`id_jenis`);

--
-- Indexes for table `kartu_atm`
--
ALTER TABLE `kartu_atm`
  ADD PRIMARY KEY (`id_kartu`),
  ADD KEY `id_rekening` (`id_rekening`);

--
-- Indexes for table `mutasi_saldo`
--
ALTER TABLE `mutasi_saldo`
  ADD PRIMARY KEY (`id_mutasi`),
  ADD KEY `id_rekening` (`id_rekening`),
  ADD KEY `id_transaksi` (`id_transaksi`);

--
-- Indexes for table `nasabah`
--
ALTER TABLE `nasabah`
  ADD PRIMARY KEY (`id_nasabah`),
  ADD UNIQUE KEY `uq_nasabah_nik` (`nik`),
  ADD UNIQUE KEY `uq_nasabah_email` (`email`);

--
-- Indexes for table `pinjaman`
--
ALTER TABLE `pinjaman`
  ADD PRIMARY KEY (`id_pinjaman`),
  ADD KEY `id_nasabah` (`id_nasabah`);

--
-- Indexes for table `rekening`
--
ALTER TABLE `rekening`
  ADD PRIMARY KEY (`id_rekening`),
  ADD UNIQUE KEY `uq_rekening_nomer` (`nomer_rekening`),
  ADD KEY `id_nasabah` (`id_nasabah`),
  ADD KEY `id_jenis` (`id_jenis`);

--
-- Indexes for table `staff`
--
ALTER TABLE `staff`
  ADD PRIMARY KEY (`id_staff`),
  ADD UNIQUE KEY `uq_staff_nik` (`nik`),
  ADD UNIQUE KEY `uq_staff_email` (`email`);

--
-- Indexes for table `transaksi`
--
ALTER TABLE `transaksi`
  ADD PRIMARY KEY (`id_transaksi`),
  ADD KEY `id_rekening` (`id_rekening`);

--
-- Indexes for table `transfer`
--
ALTER TABLE `transfer`
  ADD PRIMARY KEY (`id_transfer`),
  ADD UNIQUE KEY `id_transaksi` (`id_transaksi`),
  ADD KEY `rekening_asal` (`rekening_asal`),
  ADD KEY `rekening_tujuan` (`rekening_tujuan`);

--
-- AUTO_INCREMENT for dumped tables
--

--
-- AUTO_INCREMENT for table `akun_login`
--
ALTER TABLE `akun_login`
  MODIFY `id_akun` int NOT NULL AUTO_INCREMENT;

--
-- AUTO_INCREMENT for table `angsuran`
--
ALTER TABLE `angsuran`
  MODIFY `id_angsuran` int NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=3;

--
-- AUTO_INCREMENT for table `jenis_rekening`
--
ALTER TABLE `jenis_rekening`
  MODIFY `id_jenis` int NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=2;

--
-- AUTO_INCREMENT for table `kartu_atm`
--
ALTER TABLE `kartu_atm`
  MODIFY `id_kartu` int NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=3;

--
-- AUTO_INCREMENT for table `mutasi_saldo`
--
ALTER TABLE `mutasi_saldo`
  MODIFY `id_mutasi` int NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=3;

--
-- AUTO_INCREMENT for table `nasabah`
--
ALTER TABLE `nasabah`
  MODIFY `id_nasabah` int NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=13;

--
-- AUTO_INCREMENT for table `pinjaman`
--
ALTER TABLE `pinjaman`
  MODIFY `id_pinjaman` int NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=3;

--
-- AUTO_INCREMENT for table `rekening`
--
ALTER TABLE `rekening`
  MODIFY `id_rekening` int NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=7;

--
-- AUTO_INCREMENT for table `staff`
--
ALTER TABLE `staff`
  MODIFY `id_staff` int NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=2;

--
-- AUTO_INCREMENT for table `transaksi`
--
ALTER TABLE `transaksi`
  MODIFY `id_transaksi` int NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=3;

--
-- AUTO_INCREMENT for table `transfer`
--
ALTER TABLE `transfer`
  MODIFY `id_transfer` int NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=7;

--
-- Constraints for dumped tables
--

--
-- Constraints for table `akun_login`
--
ALTER TABLE `akun_login`
  ADD CONSTRAINT `akun_login_fk_nasabah` FOREIGN KEY (`id_nasabah`) REFERENCES `nasabah` (`id_nasabah`),
  ADD CONSTRAINT `akun_login_fk_staff` FOREIGN KEY (`id_staff`) REFERENCES `staff` (`id_staff`);

--
-- Constraints for table `angsuran`
--
ALTER TABLE `angsuran`
  ADD CONSTRAINT `angsuran_ibfk_1` FOREIGN KEY (`id_pinjaman`) REFERENCES `pinjaman` (`id_pinjaman`) ON DELETE CASCADE ON UPDATE CASCADE;

--
-- Constraints for table `kartu_atm`
--
ALTER TABLE `kartu_atm`
  ADD CONSTRAINT `kartu_atm_ibfk_1` FOREIGN KEY (`id_rekening`) REFERENCES `rekening` (`id_rekening`) ON DELETE CASCADE ON UPDATE CASCADE;

--
-- Constraints for table `mutasi_saldo`
--
ALTER TABLE `mutasi_saldo`
  ADD CONSTRAINT `mutasi_saldo_ibfk_1` FOREIGN KEY (`id_rekening`) REFERENCES `rekening` (`id_rekening`) ON DELETE CASCADE ON UPDATE CASCADE,
  ADD CONSTRAINT `mutasi_saldo_ibfk_2` FOREIGN KEY (`id_transaksi`) REFERENCES `transaksi` (`id_transaksi`) ON DELETE CASCADE ON UPDATE CASCADE;

--
-- Constraints for table `pinjaman`
--
ALTER TABLE `pinjaman`
  ADD CONSTRAINT `pinjaman_ibfk_1` FOREIGN KEY (`id_nasabah`) REFERENCES `nasabah` (`id_nasabah`) ON DELETE CASCADE ON UPDATE CASCADE;

--
-- Constraints for table `rekening`
--
ALTER TABLE `rekening`
  ADD CONSTRAINT `rekening_ibfk_1` FOREIGN KEY (`id_nasabah`) REFERENCES `nasabah` (`id_nasabah`) ON DELETE CASCADE ON UPDATE CASCADE,
  ADD CONSTRAINT `rekening_ibfk_2` FOREIGN KEY (`id_jenis`) REFERENCES `jenis_rekening` (`id_jenis`) ON DELETE CASCADE ON UPDATE CASCADE;

--
-- Constraints for table `transaksi`
--
ALTER TABLE `transaksi`
  ADD CONSTRAINT `transaksi_ibfk_1` FOREIGN KEY (`id_rekening`) REFERENCES `rekening` (`id_rekening`) ON DELETE CASCADE ON UPDATE CASCADE;

--
-- Constraints for table `transfer`
--
ALTER TABLE `transfer`
  ADD CONSTRAINT `transfer_ibfk_1` FOREIGN KEY (`id_transaksi`) REFERENCES `transaksi` (`id_transaksi`) ON DELETE CASCADE ON UPDATE CASCADE,
  ADD CONSTRAINT `transfer_ibfk_2` FOREIGN KEY (`rekening_asal`) REFERENCES `rekening` (`id_rekening`) ON DELETE CASCADE ON UPDATE CASCADE,
  ADD CONSTRAINT `transfer_ibfk_3` FOREIGN KEY (`rekening_tujuan`) REFERENCES `rekening` (`id_rekening`) ON DELETE CASCADE ON UPDATE CASCADE;

--
-- Constraints for new admin features
--
ALTER TABLE `dokumen_verifikasi`
  ADD CONSTRAINT `dokumen_nasabah_fk` FOREIGN KEY (`id_nasabah`) REFERENCES `nasabah` (`id_nasabah`) ON DELETE CASCADE,
  ADD CONSTRAINT `dokumen_pemeriksa_fk` FOREIGN KEY (`diperiksa_oleh`) REFERENCES `akun_login` (`id_akun`) ON DELETE SET NULL;

ALTER TABLE `audit_log`
  ADD CONSTRAINT `audit_actor_fk` FOREIGN KEY (`actor_id`) REFERENCES `akun_login` (`id_akun`) ON DELETE SET NULL;
COMMIT;

/*!40101 SET CHARACTER_SET_CLIENT=@OLD_CHARACTER_SET_CLIENT */;
/*!40101 SET CHARACTER_SET_RESULTS=@OLD_CHARACTER_SET_RESULTS */;
/*!40101 SET COLLATION_CONNECTION=@OLD_COLLATION_CONNECTION */;
