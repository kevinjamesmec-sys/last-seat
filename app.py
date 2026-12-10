import os
from contextlib import contextmanager

import mysql.connector
from flask import Flask, jsonify, render_template


app = Flask(__name__)


def connect():
    return mysql.connector.connect(
        host=os.getenv("LAST_SEAT_HOST", "127.0.0.1"),
        port=int(os.getenv("LAST_SEAT_PORT", "3306")),
        user=os.getenv("LAST_SEAT_USER", "last_seat"),
        password=os.getenv("LAST_SEAT_PASSWORD", "last_seat_local"),
        database=os.getenv("LAST_SEAT_DB", "last_seat"),
        connection_timeout=5,
        autocommit=False,
    )


@contextmanager
def transaction():
    connection = connect()
    try:
        with connection.cursor() as cursor:
            yield cursor
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def book_last_seat():
    with transaction() as cursor:
        # InnoDB locks this row and rechecks the condition after a competing write.
        cursor.execute(
            "UPDATE events SET seats_left = seats_left - 1 "
            "WHERE id = 1 AND seats_left > 0"
        )
        if cursor.rowcount == 0:
            return None
        cursor.execute("INSERT INTO bookings (event_id) VALUES (1)")
        return cursor.lastrowid


@app.get("/")
def index():
    with transaction() as cursor:
        cursor.execute("SELECT name, seats_left FROM events WHERE id = 1")
        name, seats_left = cursor.fetchone()
    return render_template("index.html", name=name, seats_left=seats_left)


@app.post("/book")
def book():
    booking_id = book_last_seat()
    if booking_id is None:
        return jsonify(message="Sold out", seats_left=0), 409
    return jsonify(message="Booked", booking_id=booking_id, seats_left=0), 201


@app.post("/reset")
def reset():
    with transaction() as cursor:
        cursor.execute("UPDATE events SET seats_left = 1 WHERE id = 1")
        cursor.execute("DELETE FROM bookings WHERE event_id = 1")
    return jsonify(seats_left=1)


@app.errorhandler(mysql.connector.Error)
def database_error(error):
    app.logger.exception("Database operation failed", exc_info=error)
    return jsonify(message="Database unavailable. Check the Flask terminal."), 503


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.getenv("LAST_SEAT_WEB_PORT", "5000")), threaded=True)
