-- mysql_setup.sql
-- Run this script: mysql -u root -p < mysql_setup.sql

CREATE DATABASE IF NOT EXISTS ecommerce_db
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

CREATE USER IF NOT EXISTS 'root'@'localhost'
  IDENTIFIED BY 'Andronux@123';

GRANT ALL PRIVILEGES ON ecommerce_db.* TO 'root'@'localhost';
FLUSH PRIVILEGES;

SELECT 'Database and user created successfully!' AS Status;
