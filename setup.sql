CREATE DATABASE IF NOT EXISTS last_seat;
CREATE DATABASE IF NOT EXISTS last_seat_test;

CREATE USER IF NOT EXISTS 'last_seat'@'127.0.0.1' IDENTIFIED BY 'last_seat_local';
GRANT SELECT, INSERT, UPDATE, DELETE ON last_seat.* TO 'last_seat'@'127.0.0.1';
GRANT SELECT, INSERT, UPDATE, DELETE ON last_seat_test.* TO 'last_seat'@'127.0.0.1';

USE last_seat;

CREATE TABLE IF NOT EXISTS events (
    id INT PRIMARY KEY,
    name VARCHAR(120) NOT NULL,
    seats_left INT UNSIGNED NOT NULL
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS bookings (
    id INT AUTO_INCREMENT PRIMARY KEY,
    event_id INT NOT NULL,
    FOREIGN KEY (event_id) REFERENCES events(id)
) ENGINE=InnoDB;

INSERT IGNORE INTO events (id, name, seats_left) VALUES (1, 'After Hours at the Planetarium', 1);

USE last_seat_test;

CREATE TABLE IF NOT EXISTS events LIKE last_seat.events;
CREATE TABLE IF NOT EXISTS bookings (
    id INT AUTO_INCREMENT PRIMARY KEY,
    event_id INT NOT NULL,
    FOREIGN KEY (event_id) REFERENCES events(id)
) ENGINE=InnoDB;

INSERT IGNORE INTO events (id, name, seats_left) VALUES (1, 'After Hours at the Planetarium', 1);
