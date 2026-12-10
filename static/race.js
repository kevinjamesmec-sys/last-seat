const seats = document.querySelector("#seats");
const seatLabel = document.querySelector("#seat-label");
const results = document.querySelector("#results");
const buttons = document.querySelectorAll("button");

async function post(path, label) {
  try {
    const response = await fetch(path, { method: "POST" });
    const data = await response.json();
    if (data.seats_left !== undefined) {
      seats.textContent = data.seats_left;
      seatLabel.textContent = data.seats_left === 1 ? "seat left" : "seats left";
    }
    const detail = data.booking_id ? ` · booking #${data.booking_id}` : "";
    return `${label} · ${data.message ?? "One seat available"}${detail} · HTTP ${response.status}`;
  } catch {
    return `${label} · Could not reach the app. Refresh to check the seat count.`;
  }
}

async function run(requests) {
  buttons.forEach(button => { button.disabled = true; });
  results.textContent = "Working…";
  try {
    const outcomes = await Promise.all(requests.map(([path, label]) => post(path, label)));
    results.replaceChildren(...outcomes.map(outcome => {
      const item = document.createElement("li");
      item.textContent = outcome;
      return item;
    }));
  } finally {
    buttons.forEach(button => { button.disabled = false; });
  }
}

document.querySelector("#race").onclick = () => run([
  ["/book", "Request A"], ["/book", "Request B"],
]);
document.querySelector("#book").onclick = () => run([["/book", "Booking"]]);
document.querySelector("#reset").onclick = () => run([["/reset", "Demo reset"]]);
