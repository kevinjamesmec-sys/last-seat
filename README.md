# Last Seat

A one-page Flask app where two visitors compete for the final seat at a sample planetarium event. MySQL InnoDB decides which request wins.

## Demo

![Last Seat demo showing one available seat, the race with one booked response and one sold-out response, then a reset](docs/last-seat-demo.gif)

**Run race** sends two concurrent requests to the local Flask app. One receives HTTP 201 and a booking ID. The other receives HTTP 409, and the seat count drops to zero. **Reset demo** restores one seat.

## How it works

The [booking transaction](app.py#L37) decrements the seat count only if a seat is available. InnoDB locks the event row during the update. After the winning transaction commits, the waiting update checks the new seat count and changes zero rows. The winning seat decrement and booking insert commit together.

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

## Integration tests

From the project folder, with the same MySQL port setting, run:

```powershell
& .\.venv\Scripts\python.exe -m unittest -v test_integration
```

The suite uses the dedicated `last_seat_test` schema and starts its own local HTTP server. The [race test](test_integration.py#L58) waits for both handlers to open separate MySQL connections, then verifies one successful response, one sold-out response, exactly one booking row, and zero seats left.
