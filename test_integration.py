import json
import os
import unittest
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier, Thread
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from werkzeug.serving import make_server

import app as last_seat


class BookingIntegrationTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Always use the dedicated sample test schema, even if the app uses another one.
        cls.enterClassContext(patch.dict(os.environ, LAST_SEAT_DB="last_seat_test"))
        server = make_server("127.0.0.1", 0, last_seat.app, threaded=True)
        thread = Thread(target=server.serve_forever)
        thread.start()
        cls.addClassCleanup(server.server_close)
        cls.addClassCleanup(thread.join, 10)
        cls.addClassCleanup(server.shutdown)
        cls.base_url = f"http://127.0.0.1:{server.server_port}"

    def post(self, path):
        request = Request(self.base_url + path, method="POST")
        try:
            response = urlopen(request, timeout=15)
        except HTTPError as error:
            response = error
        with response:
            return response.status, json.load(response)

    def setUp(self):
        self.assertEqual(self.post("/reset"), (200, {"seats_left": 1}))
        self.addCleanup(self.post, "/reset")
        self.assertEqual(self.snapshot(), (1, []))

    def snapshot(self):
        with last_seat.transaction() as cursor:
            cursor.execute("SELECT seats_left FROM events WHERE id = 1")
            seats = cursor.fetchone()[0]
            cursor.execute("SELECT id FROM bookings WHERE event_id = 1 ORDER BY id")
            return seats, [row[0] for row in cursor.fetchall()]

    def test_normal_booking_then_sold_out(self):
        status, booked = self.post("/book")
        self.assertEqual(status, 201)
        self.assertEqual(booked["message"], "Booked")
        self.assertEqual(self.post("/book"), (409, {"message": "Sold out", "seats_left": 0}))
        self.assertEqual(self.snapshot(), (0, [booked["booking_id"]]))
        self.assertEqual(self.post("/reset"), (200, {"seats_left": 1}))
        self.assertEqual(self.snapshot(), (1, []))

    def test_two_requests_compete_for_the_final_seat(self):
        ready = Barrier(2, timeout=8)
        real_connect = last_seat.connect
        connection_ids = []

        def connect_together():
            connection = real_connect()
            try:
                connection_ids.append(connection.connection_id)
                # Both HTTP handlers must own separate live sessions before either writes.
                ready.wait()
                return connection
            except Exception:
                connection.close()
                raise

        with patch.object(last_seat, "connect", side_effect=connect_together):
            with ThreadPoolExecutor(max_workers=2) as pool:
                outcomes = sorted(pool.map(self.post, ["/book", "/book"]))

        self.assertEqual(len(set(connection_ids)), 2)
        (winner_status, winner), rejected = outcomes
        self.assertEqual(winner_status, 201)
        self.assertEqual(winner["seats_left"], 0)
        self.assertEqual(rejected, (409, {"message": "Sold out", "seats_left": 0}))
        self.assertEqual(self.snapshot(), (0, [winner["booking_id"]]))


if __name__ == "__main__":
    unittest.main()
