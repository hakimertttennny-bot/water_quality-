-- phpMyAdmin SQL Dump
-- version 5.2.1
-- https://www.phpmyadmin.net/
--
-- Hôte : 127.0.0.1
-- Généré le : sam. 20 déc. 2025 à 18:15
-- Version du serveur : 10.4.32-MariaDB
-- Version de PHP : 8.2.12

SET SQL_MODE = "NO_AUTO_VALUE_ON_ZERO";
START TRANSACTION;
SET time_zone = "+00:00";


/*!40101 SET @OLD_CHARACTER_SET_CLIENT=@@CHARACTER_SET_CLIENT */;
/*!40101 SET @OLD_CHARACTER_SET_RESULTS=@@CHARACTER_SET_RESULTS */;
/*!40101 SET @OLD_COLLATION_CONNECTION=@@COLLATION_CONNECTION */;
/*!40101 SET NAMES utf8mb4 */;

--
-- Base de données : `water_quality_db`
--

-- --------------------------------------------------------

--
-- Structure de la table `incidents`
--

CREATE TABLE `incidents` (
  `incident_id` int(11) NOT NULL,
  `zone_id` int(11) NOT NULL,
  `description` text NOT NULL,
  `severity` enum('low','medium','high') DEFAULT 'medium',
  `status` enum('Ouvert','En cours','Résolu','Fermé') DEFAULT 'Ouvert',
  `resolution` text DEFAULT NULL,
  `created_at` timestamp NOT NULL DEFAULT current_timestamp(),
  `updated_at` timestamp NOT NULL DEFAULT current_timestamp() ON UPDATE current_timestamp()
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

--
-- Déchargement des données de la table `incidents`
--

INSERT INTO `incidents` (`incident_id`, `zone_id`, `description`, `severity`, `status`, `resolution`, `created_at`, `updated_at`) VALUES
(1, 5, 'Qualité de l\'eau non potable détectée dans la zone Tetouan Center. Confiance du modèle: 76.1%', 'high', 'Ouvert', NULL, '2025-12-17 20:03:09', '2025-12-17 20:03:09'),
(2, 2, 'Qualité de l\'eau NON POTABLE détectée dans la zone Ain Bouanane. Problèmes identifiés: pH hors norme (4.33 - norme: 6.5-8.5), Turbidité élevée (9.55 NTU - max: 5.0), Solides dissous élevés (30549 - max recommandé: 30000), Carbone organique élevé (23.49 - max recommandé: 15.0), Chloramines élevées (14.31 - max recommandé: 10.0). Confiance du modèle: 59.7%', 'high', 'Ouvert', NULL, '2025-12-17 20:54:35', '2025-12-17 20:54:35'),
(3, 2, 'Qualité de l\'eau NON POTABLE détectée dans la zone Ain Bouanane. Problèmes identifiés: pH hors norme (9.01 - norme: 6.5-8.5), Turbidité élevée (6.43 NTU - max: 5.0), Solides dissous élevés (42245 - max recommandé: 30000), Carbone organique élevé (16.54 - max recommandé: 15.0), Chloramines élevées (14.14 - max recommandé: 10.0). Confiance du modèle: 86.1%', 'high', 'Ouvert', NULL, '2025-12-17 20:54:52', '2025-12-17 20:54:52'),
(4, 2, 'Qualité de l\'eau NON POTABLE détectée dans la zone Ain Bouanane. Problèmes identifiés: pH hors norme (5.02 - norme: 6.5-8.5), Turbidité élevée (9.92 NTU - max: 5.0), Solides dissous élevés (37854 - max recommandé: 30000), Carbone organique élevé (23.87 - max recommandé: 15.0), Chloramines élevées (11.09 - max recommandé: 10.0). Confiance du modèle: 78.3%', 'high', 'Ouvert', NULL, '2025-12-17 20:55:01', '2025-12-17 20:55:01'),
(5, 2, 'Qualité de l\'eau non potable détectée dans la zone Ain Bouanane. Confiance du modèle: 54.8%', 'high', 'Ouvert', NULL, '2025-12-17 20:59:55', '2025-12-17 20:59:55'),
(6, 2, 'Qualité de l\'eau NON POTABLE détectée dans la zone Ain Bouanane. Problèmes identifiés: pH hors norme (5.55 - norme: 6.5-8.5), Turbidité élevée (6.79 NTU - max: 5.0), Solides dissous élevés (47624 - max recommandé: 30000), Carbone organique élevé (18.81 - max recommandé: 15.0). Confiance du modèle: 58.0%', 'high', 'Ouvert', NULL, '2025-12-17 21:00:06', '2025-12-17 21:00:06'),
(7, 2, 'Qualité de l\'eau non potable détectée dans la zone Ain Bouanane. Confiance du modèle: 50.4%', 'high', 'Ouvert', NULL, '2025-12-17 21:00:15', '2025-12-17 21:00:15'),
(8, 9, 'Qualité de l\'eau non potable détectée dans la zone Simulation. Confiance du modèle: 59.3%', 'high', 'Ouvert', NULL, '2025-12-17 21:03:40', '2025-12-17 21:03:40'),
(9, 9, 'Qualité de l\'eau NON POTABLE détectée dans la zone Simulation. Problèmes identifiés: pH hors norme (9.77 - norme: 6.5-8.5), Turbidité élevée (5.53 NTU - max: 5.0), Solides dissous élevés (47327 - max recommandé: 30000), Carbone organique élevé (21.53 - max recommandé: 15.0), Chloramines élevées (12.29 - max recommandé: 10.0). Confiance du modèle: 87.9%', 'high', 'Ouvert', NULL, '2025-12-17 21:03:51', '2025-12-17 21:03:51'),
(10, 9, 'Qualité de l\'eau non potable détectée dans la zone Simulation. Confiance du modèle: 61.7%', 'high', 'Ouvert', NULL, '2025-12-17 21:03:59', '2025-12-17 21:03:59'),
(11, 10, 'Qualité de l\'eau NON POTABLE détectée dans la zone Quartier Sud 439. Problèmes identifiés: pH hors norme (5.86 - norme: 6.5-8.5), Turbidité élevée (9.93 NTU - max: 5.0), Solides dissous élevés (38920 - max recommandé: 30000), Carbone organique élevé (21.89 - max recommandé: 15.0). Confiance du modèle: 66.6%', 'high', 'Ouvert', NULL, '2025-12-17 21:07:24', '2025-12-17 21:07:24'),
(12, 11, 'Qualité de l\'eau NON POTABLE détectée dans la zone Zone Centre 650. Problèmes identifiés: pH hors norme (5.18 - norme: 6.5-8.5), Turbidité élevée (6.32 NTU - max: 5.0), Solides dissous élevés (31011 - max recommandé: 30000), Carbone organique élevé (15.18 - max recommandé: 15.0), Chloramines élevées (10.63 - max recommandé: 10.0). Confiance du modèle: 57.3%', 'high', 'Ouvert', NULL, '2025-12-17 21:07:32', '2025-12-17 21:07:32'),
(13, 12, 'Qualité de l\'eau NON POTABLE détectée dans la zone Quartier Côtier 711. Problèmes identifiés: pH hors norme (9.14 - norme: 6.5-8.5), Turbidité élevée (9.74 NTU - max: 5.0), Solides dissous élevés (48054 - max recommandé: 30000), Carbone organique élevé (20.89 - max recommandé: 15.0). Confiance du modèle: 85.6%', 'high', 'Ouvert', NULL, '2025-12-17 21:07:45', '2025-12-17 21:07:45'),
(14, 13, 'Qualité de l\'eau NON POTABLE détectée dans la zone District Montagneux 119. Problèmes identifiés: pH hors norme (8.51 - norme: 6.5-8.5), Turbidité élevée (7.19 NTU - max: 5.0), Solides dissous élevés (39354 - max recommandé: 30000), Carbone organique élevé (15.43 - max recommandé: 15.0), Chloramines élevées (12.14 - max recommandé: 10.0). Confiance du modèle: 88.0%', 'high', 'Ouvert', NULL, '2025-12-17 21:07:54', '2025-12-17 21:07:54'),
(15, 14, 'Qualité de l\'eau non potable détectée dans la zone Quartier Côtier 57. Confiance du modèle: 61.1%', 'high', 'Ouvert', NULL, '2025-12-18 12:35:58', '2025-12-18 12:35:58'),
(16, 15, 'Qualité de l\'eau non potable détectée dans la zone Zone Ouest 173. Confiance du modèle: 58.6%', 'high', 'Ouvert', NULL, '2025-12-18 12:36:07', '2025-12-18 12:36:07'),
(17, 16, 'Qualité de l\'eau NON POTABLE détectée dans la zone Zone Est 556. Problèmes identifiés: pH hors norme (9.52 - norme: 6.5-8.5), Turbidité élevée (8.08 NTU - max: 5.0), Solides dissous élevés (44988 - max recommandé: 30000), Carbone organique élevé (16.53 - max recommandé: 15.0), Chloramines élevées (14.99 - max recommandé: 10.0). Confiance du modèle: 83.1%', 'high', 'Ouvert', NULL, '2025-12-18 12:36:18', '2025-12-18 12:36:18');

-- --------------------------------------------------------

--
-- Structure de la table `users`
--

CREATE TABLE `users` (
  `user_id` int(11) NOT NULL,
  `email` varchar(255) NOT NULL,
  `password_hash` varchar(255) NOT NULL,
  `full_name` varchar(255) DEFAULT NULL,
  `role` varchar(50) DEFAULT 'user',
  `created_at` timestamp NOT NULL DEFAULT current_timestamp(),
  `last_login` timestamp NULL DEFAULT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

--
-- Déchargement des données de la table `users`
--

INSERT INTO `users` (`user_id`, `email`, `password_hash`, `full_name`, `role`, `created_at`, `last_login`) VALUES
(1, 'mohamed@gmail.com', 'admin123', 'mohamed el attaoui ', 'user', '2025-12-15 14:35:08', NULL),
(3, 'admin@waterquality.com', '240be518fabd2724ddb6f04eeb1da5967448d7e831c08c8fa822809f74c720a9', 'Administrateur Principal', 'admin', '2025-12-15 14:38:10', NULL),
(4, 'manager@waterquality.com', '866485796cfa8d7c0cf7111640205b83076433547577511d81f8030ae99ecea5', 'Gestionnaire Système', 'manager', '2025-12-15 14:38:10', NULL),
(5, 'analyst@waterquality.com', '20249749412d73a3f5799f6f1dcf910e7b4aa3ce4de133b1f8a63c044792a4e9', 'Analyste Qualité', 'analyst', '2025-12-15 14:38:10', NULL),
(6, 'technician@waterquality.com', '3ac40463b419a7de590185c7121f0bfbe411d6168699e8014f521b050b1d6653', 'Technicien Terrain', 'user', '2025-12-15 14:38:10', NULL),
(7, 'citizen@waterquality.com', '4b4b4c19fdc4b422ca5a52085c3ba8fd2087c62afb06dae791f8fb9c51c56b4b', 'Citoyen Test', 'user', '2025-12-15 14:38:10', NULL),
(8, 'admin@gmail.com', '240be518fabd2724ddb6f04eeb1da5967448d7e831c08c8fa822809f74c720a9', 'admin', 'admin', '2025-12-15 14:40:25', '2025-12-15 16:32:20');

-- --------------------------------------------------------

--
-- Structure de la table `water_quality_records`
--

CREATE TABLE `water_quality_records` (
  `record_id` int(11) NOT NULL,
  `zone_id` int(11) NOT NULL,
  `ph` decimal(5,2) DEFAULT NULL,
  `hardness` decimal(10,2) DEFAULT NULL,
  `solids` decimal(10,2) DEFAULT NULL,
  `chloramines` decimal(8,2) DEFAULT NULL,
  `sulfate` decimal(8,2) DEFAULT NULL,
  `conductivity` decimal(10,2) DEFAULT NULL,
  `organic_carbon` decimal(8,2) DEFAULT NULL,
  `trihalomethanes` decimal(8,2) DEFAULT NULL,
  `turbidity` decimal(8,2) DEFAULT NULL,
  `predicted_potability` int(11) DEFAULT NULL,
  `prediction_confidence` decimal(5,2) DEFAULT NULL,
  `recorded_at` timestamp NOT NULL DEFAULT current_timestamp()
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

--
-- Déchargement des données de la table `water_quality_records`
--

INSERT INTO `water_quality_records` (`record_id`, `zone_id`, `ph`, `hardness`, `solids`, `chloramines`, `sulfate`, `conductivity`, `organic_carbon`, `trihalomethanes`, `turbidity`, `predicted_potability`, `prediction_confidence`, `recorded_at`) VALUES
(1, 1, 7.20, 180.00, 19500.00, 6.80, 320.00, 420.00, 11.50, 65.00, 3.80, 0, 68.22, '2025-12-08 12:12:22'),
(2, 2, 7.50, 220.00, 21000.00, 7.20, 350.00, 480.00, 12.80, 72.00, 4.20, 0, 69.73, '2025-12-08 12:12:22'),
(3, 3, 7.00, 195.00, 18800.00, 6.50, 310.00, 400.00, 10.90, 58.00, 3.50, 0, 68.17, '2025-12-08 12:12:22'),
(4, 4, 7.30, 205.00, 20000.00, 7.00, 330.00, 450.00, 12.00, 68.00, 4.00, 0, 73.18, '2025-12-08 12:12:22'),
(5, 5, 7.10, 175.00, 18500.00, 6.30, 300.00, 390.00, 10.50, 55.00, 3.20, 0, 59.82, '2025-12-08 12:12:22'),
(6, 6, 6.80, 240.00, 22500.00, 7.50, 380.00, 520.00, 14.20, 78.00, 4.80, 1, 63.40, '2025-12-08 12:12:23'),
(7, 7, 7.40, 190.00, 19200.00, 6.90, 315.00, 410.00, 11.20, 62.00, 3.60, 0, 73.90, '2025-12-08 12:12:23'),
(8, 1, 7.00, 200.00, 20000.00, 7.00, 300.00, 400.00, 12.00, 60.00, 4.00, 1, 85.50, '2025-12-08 12:43:07'),
(9, 8, 7.00, 200.00, 20000.00, 7.00, 300.00, 400.00, 12.00, 60.00, 4.00, 0, 73.24, '2025-12-08 12:45:13');

-- --------------------------------------------------------

--
-- Structure de la table `zones`
--

CREATE TABLE `zones` (
  `zone_id` int(11) NOT NULL,
  `zone_name` varchar(100) NOT NULL,
  `region` varchar(100) DEFAULT 'Tetouan',
  `created_at` timestamp NOT NULL DEFAULT current_timestamp(),
  `image_path` varchar(255) DEFAULT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

--
-- Déchargement des données de la table `zones`
--

INSERT INTO `zones` (`zone_id`, `zone_name`, `region`, `created_at`, `image_path`) VALUES
(1, 'Downtown Tetouan', 'Tetouan', '2025-12-08 11:58:41', 'images/regions\\ss.jpg'),
(2, 'Ain Bouanane', 'Tetouan', '2025-12-08 11:58:41', NULL),
(3, 'Ain Lahcen', 'Tetouan', '2025-12-08 11:58:41', NULL),
(4, 'Ain Mezouar', 'Tetouan', '2025-12-08 11:58:41', NULL),
(5, 'Tetouan Center', 'Tetouan', '2025-12-08 11:58:41', NULL),
(6, 'Tetouan North', 'Tetouan', '2025-12-08 11:58:41', NULL),
(7, 'Tetouan South', 'Tetouan', '2025-12-08 11:58:41', NULL),
(8, 'Zone hydraulique de Dersa', 'Tetouan', '2025-12-08 12:42:32', NULL),
(9, 'Simulation', 'Simulation', '2025-12-17 21:03:40', NULL),
(10, 'Quartier Sud 439', 'Tetouan', '2025-12-17 21:07:24', NULL),
(11, 'Zone Centre 650', 'Tetouan', '2025-12-17 21:07:32', NULL),
(12, 'Quartier Côtier 711', 'Tetouan', '2025-12-17 21:07:45', NULL),
(13, 'District Montagneux 119', 'Tetouan', '2025-12-17 21:07:54', NULL),
(14, 'Quartier Côtier 57', 'Tetouan', '2025-12-18 12:35:58', NULL),
(15, 'Zone Ouest 173', 'Tetouan', '2025-12-18 12:36:07', NULL),
(16, 'Zone Est 556', 'Tetouan', '2025-12-18 12:36:18', NULL);

--
-- Index pour les tables déchargées
--

--
-- Index pour la table `incidents`
--
ALTER TABLE `incidents`
  ADD PRIMARY KEY (`incident_id`),
  ADD KEY `idx_zone_id_incident` (`zone_id`),
  ADD KEY `idx_status` (`status`),
  ADD KEY `idx_created_at` (`created_at`);

--
-- Index pour la table `users`
--
ALTER TABLE `users`
  ADD PRIMARY KEY (`user_id`),
  ADD UNIQUE KEY `email` (`email`),
  ADD KEY `idx_email` (`email`);

--
-- Index pour la table `water_quality_records`
--
ALTER TABLE `water_quality_records`
  ADD PRIMARY KEY (`record_id`),
  ADD KEY `idx_zone_id` (`zone_id`),
  ADD KEY `idx_recorded_at` (`recorded_at`);

--
-- Index pour la table `zones`
--
ALTER TABLE `zones`
  ADD PRIMARY KEY (`zone_id`),
  ADD UNIQUE KEY `zone_name` (`zone_name`),
  ADD KEY `idx_zone_name` (`zone_name`);

--
-- AUTO_INCREMENT pour les tables déchargées
--

--
-- AUTO_INCREMENT pour la table `incidents`
--
ALTER TABLE `incidents`
  MODIFY `incident_id` int(11) NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=18;

--
-- AUTO_INCREMENT pour la table `users`
--
ALTER TABLE `users`
  MODIFY `user_id` int(11) NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=9;

--
-- AUTO_INCREMENT pour la table `water_quality_records`
--
ALTER TABLE `water_quality_records`
  MODIFY `record_id` int(11) NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=11;

--
-- AUTO_INCREMENT pour la table `zones`
--
ALTER TABLE `zones`
  MODIFY `zone_id` int(11) NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=17;

--
-- Contraintes pour les tables déchargées
--

--
-- Contraintes pour la table `incidents`
--
ALTER TABLE `incidents`
  ADD CONSTRAINT `incidents_ibfk_1` FOREIGN KEY (`zone_id`) REFERENCES `zones` (`zone_id`) ON DELETE CASCADE;

--
-- Contraintes pour la table `water_quality_records`
--
ALTER TABLE `water_quality_records`
  ADD CONSTRAINT `water_quality_records_ibfk_1` FOREIGN KEY (`zone_id`) REFERENCES `zones` (`zone_id`) ON DELETE CASCADE;
COMMIT;

/*!40101 SET CHARACTER_SET_CLIENT=@OLD_CHARACTER_SET_CLIENT */;
/*!40101 SET CHARACTER_SET_RESULTS=@OLD_CHARACTER_SET_RESULTS */;
/*!40101 SET COLLATION_CONNECTION=@OLD_COLLATION_CONNECTION */;
