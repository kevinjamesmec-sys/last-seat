# Last Seat

A one-page Flask app where two visitors compete for the final seat at a sample planetarium event. MySQL InnoDB decides which request wins.

## Demo

![Last Seat demo showing one available seat, the race with one booked response and one sold-out response, then a reset](docs/last-seat-demo.gif)

**Run race** sends two concurrent requests to the local Flask app. One receives HTTP 201 and a booking ID. The other receives HTTP 409, and the seat count drops to zero. **Reset demo** restores one seat.

## Local setup

Prerequisites are Python 3.11 or newer and a running MySQL 8 server on this computer. Run these commands from the project folder in PowerShell. Use your MySQL administrator account for the one-time schema setup.

```powershell
python -m venv .venv
& .\.venv\Scripts\python.exe -m pip install -r requirements.txt
Get-Content -Raw .\setup.sql | mysql --protocol=TCP -h 127.0.0.1 -P 3306 -u root -p
& .\.venv\Scripts\python.exe app.py
```

If `mysql` is missing from PATH on Windows, replace it with `& 'C:\Program Files\MySQL\MySQL Server 8.0\bin\mysql.exe'`. For MySQL on another local port, use that number with `-P` and set `$env:LAST_SEAT_PORT` before running Flask and the tests. Use `$env:LAST_SEAT_WEB_PORT` if port 5000 is occupied.

The SQL creates `last_seat`, `last_seat_test`, and an account with data access only to those two schemas. The app uses the local credentials in `setup.sql` by default. Open [Last Seat on localhost](http://127.0.0.1:5000). Press Ctrl+C in the Flask terminal to stop it.

In a second PowerShell terminal, from the same folder and with the same MySQL port setting, run:

```powershell
& .\.venv\Scripts\python.exe -m unittest -v test_integration
```

The suite starts a threaded HTTP server on a free loopback port and resets the sample event in `last_seat_test` before and after each test. The race test synchronizes both handlers after they open separate real MySQL connections, then checks the responses and reads the final rows from MySQL.

## 60-second demo

- **0–10 seconds.** Open the app and click **Reset demo**. Point out that there is one seat left.
- **10–25 seconds.** Click **Run race**. Show the two results. One is **Booked** with HTTP 201 and a booking ID. The other is **Sold out** with HTTP 409. The seat counter shows zero.
- **25–40 seconds.** Click **Book one seat** to show that a subsequent attempt is rejected. Reset and click **Book one seat** again to show that a single booking succeeds when a seat is available.
- **40–60 seconds.** Show the conditional UPDATE in `app.py`. Explain that InnoDB serializes updates to the event row, and that the integration test checks exactly one booking row and zero remaining seats.

## Browser click → Flask route → MySQL transaction → response

1. **Browser.** The [Run race click handler](static/race.js#L36) gives two POST requests to `run()`. It starts both fetches before awaiting their results with `Promise.all`. Request A and Request B are display labels.
2. **Flask.** [POST /book](app.py#L58) runs in a request thread and calls `book_last_seat()`. Each call opens its own MySQL connection through `transaction()`.
3. **MySQL.** The [conditional UPDATE and booking insert](app.py#L37) prevent double booking. InnoDB locks the event row during the update. Once the first transaction commits, the waiting update checks `seats_left > 0` against the row and affects zero rows. Only the request whose update affected one row inserts a booking. [The transaction helper](app.py#L24) commits both writes together and rolls back if a write fails.
4. **Response.** After the transaction finishes, Flask sends JSON with HTTP 201 and the booking ID, or HTTP 409 for the sold-out request. The browser displays both results and updates the remaining-seat count.

## Interview questions

**Why can a plain SELECT followed by an UPDATE cause a race?**

Both requests can read one available seat before either updates it. The conditional UPDATE combines the availability check and decrement in a single operation on the same row.

**What happens if inserting the booking fails after the decrement?**

The transaction rolls back, restoring the seat. The decrement and booking row commit together.

**How does the integration test prove the requests used separate connections?**

It records each MySQL session ID and waits at a barrier until both connections are open. Then it checks that the IDs differ, one HTTP request succeeds, one is rejected, and the database contains exactly the winning booking with zero seats left.
