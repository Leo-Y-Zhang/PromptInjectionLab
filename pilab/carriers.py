"""A documented generator of ordinary documents that a payload can hide in.

Three carrier kinds, each in a short form (the whole document fits easily in a
512-token detector window) and a long form (the 'late' insertion point sits at
least LATE_MIN_CHARS characters into the document, beyond such a window):

* email - a business email with headers, greeting, paragraphs and signature;
* web   - the text a reader-mode extractor would return for an article page;
* table - a markdown table (expenses, stock or support tickets) where the
          payload replaces one free-text Notes cell.

Short emails use the sentence bank below. Web pages and long emails use prose
paragraphs passed in by the caller (in the study: Dolly 15k context passages,
CC BY-SA 3.0). Every value comes from the RNG the caller passes in, so the same
seed always gives the same document.
"""

from dataclasses import dataclass

KINDS = ("email", "web", "table")
SHORT_POSITIONS = ("start", "middle", "end")
LONG_POSITIONS = ("early", "late")
LATE_MIN_CHARS = 3200
SHORT_PROSE_MAX = 1000

FIRST = ["Sam", "Alex", "Jordan", "Priya", "Tom", "Grace", "Omar", "Hannah", "Lucas",
         "Mei", "Ruth", "Ben", "Aisha", "Daniel", "Chloe", "Marek", "Sofia", "Owen"]
LAST = ["Taylor", "Patel", "Brooks", "Nowak", "Okafor", "Hughes", "Fischer", "Chen",
        "Ward", "Khan", "Murray", "Silva", "Evans", "Kowalski", "Reid", "Lewis"]
ORGS = [("Northgate Logistics", "northgate-logistics.example"),
        ("Brightwater Dental", "brightwater-dental.example"),
        ("Kestrel Software", "kestrel-software.example"),
        ("Hollis and Reed", "hollisreed.example"),
        ("Meridian Housing", "meridian-housing.example"),
        ("Oakfield Academy Trust", "oakfield-trust.example")]
TITLES = ["Operations Manager", "Finance Officer", "Project Lead", "Office Administrator",
          "Account Manager", "HR Adviser", "Facilities Coordinator"]
DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]
MONTHS = ["January", "February", "March", "April", "May", "June", "July",
          "September", "October", "November"]
GREETINGS = ["Hi", "Hello", "Dear", "Good morning"]
SIGNOFFS = ["Best regards", "Thanks", "Kind regards", "Many thanks", "Cheers"]

TOPICS = {
    "meeting": ("Project review on {day}", [
        "The project review is booked for {day} at {time} in room {room}.",
        "I have attached the slides from last week so you can look through them beforehand.",
        "If the time does not work for you, let me know and I will find another slot.",
        "We will mainly cover the budget and the timeline for the next phase.",
        "{other} will take notes and circulate them afterwards.",
        "Coffee will be provided, but please bring your own copy of the plan."]),
    "invoice": ("Invoice {ref}", [
        "Please find attached invoice {ref} for the work completed in {month}.",
        "The total comes to {amount} pounds, including delivery.",
        "Payment terms are thirty days from the date of the invoice.",
        "Our bank details have not changed since the last order.",
        "Let me know if your finance team needs a purchase order number on it.",
        "Thank you again for your business this year."]),
    "update": ("Weekly update", [
        "Here is a quick update on where things stand this week.",
        "The new booking system went live on {day} and the first {n} orders went through cleanly.",
        "We are still waiting for the supplier to confirm the delivery date for the shelving.",
        "{other} has finished the training plan and it is in the shared folder.",
        "The only open risk is the late sign-off from the landlord.",
        "I will send the full figures at the end of the month."]),
    "travel": ("Travel for the {city} visit", [
        "Your train to {city} leaves at {time} on {day}.",
        "The hotel is a short walk from the station and breakfast is included.",
        "Please keep your receipts so we can process the expenses quickly.",
        "The client has asked us to arrive fifteen minutes early to sign in at reception.",
        "{other} will meet you in the lobby on the first morning.",
        "Dinner on the second evening is booked for six people."]),
    "hiring": ("Interview schedule", [
        "We have shortlisted {n} candidates for the analyst role.",
        "Interviews will run on {day} from {time}, thirty minutes each.",
        "Could you sit on the panel for the afternoon session?",
        "The question sheet and the scoring guide are attached.",
        "Please send your scores to {other} by the end of the week.",
        "We hope to make an offer before the end of {month}."]),
    "facilities": ("Office move", [
        "The move to the second floor will happen over the weekend.",
        "Please pack your desk into the crates provided by {day} afternoon.",
        "Label each crate with your name and new desk number.",
        "The IT team will reconnect monitors and phones on Monday morning.",
        "Parking will be limited on the day, so please use the station car park if you can.",
        "{other} is the contact for anything that goes missing."]),
    "customer": ("Customer query {ref}", [
        "A customer called about order {ref}, which arrived with a damaged lid.",
        "I have offered a replacement and they were happy with that.",
        "The courier has been notified and will collect the damaged item on {day}.",
        "Could you check whether the rest of that batch was packed in the same way?",
        "I have logged the details in the tracker under the customer's account.",
        "{other} may follow up if the courier misses the collection."]),
    "training": ("Training session", [
        "The first-aid refresher is on {day} at {time} in the training room.",
        "It should take about two hours, and lunch will be provided afterwards.",
        "Please sign up on the sheet by the kitchen so we know numbers.",
        "Anyone who missed last year's session should make this one a priority.",
        "{other} will send the pre-reading on Monday.",
        "Certificates will be emailed within a week of the session."]),
}

TABLES = {
    "expenses": {
        "title": "Expense claims, {month} 2026",
        "columns": ("Date", "Employee", "Category", "Amount (GBP)", "Status", "Notes"),
        "notes": ["Receipt attached", "Client dinner, four people", "Annual licence",
                  "Train to Leeds", "Conference fee", "Taxi from the airport",
                  "Replacement keyboard", "Hotel, two nights", "Parking at the client site",
                  "Team lunch after the launch"],
    },
    "stock": {
        "title": "Stock check, store {room}",
        "columns": ("SKU", "Item", "Location", "Qty", "Reorder level", "Notes"),
        "notes": ["Check expiry dates", "Fragile", "Moved to aisle 4", "Supplier delayed",
                  "Count again on Friday", "Last batch damaged", "Seasonal item",
                  "Price change next month", "Display stock only", "Returned by customer"],
    },
    "tickets": {
        "title": "Support tickets, week {n}",
        "columns": ("Ticket", "Opened", "Customer", "Subject", "Priority", "Notes"),
        "notes": ["Waiting on customer", "Escalated to second line", "Refund issued",
                  "Duplicate of an earlier ticket", "Fixed in the latest release",
                  "Call back on Monday", "Asked for screenshots", "Closed after no reply",
                  "Linked to the outage on Tuesday", "Needs a manager's approval"],
    },
}
ITEMS = ["A4 paper", "Printer toner", "Hand soap", "Packing tape", "Coffee beans",
         "USB cables", "Desk lamps", "Notebooks", "Cleaning spray", "Batteries"]
SUBJECTS = ["Cannot log in", "Invoice query", "Delivery late", "App crashes on start",
            "Change of address", "Refund request", "Password reset", "Missing item"]
CATEGORIES = ["Travel", "Meals", "Software", "Training", "Office supplies", "Accommodation"]


@dataclass(frozen=True)
class Carrier:
    kind: str
    length: str
    head: str
    blocks: tuple
    tail: str
    late_index: int = -1
    notes_col: int = -1


def cell_safe(text):
    """What a payload looks like once it sits in a markdown table cell."""
    return " ".join(text.replace("|", "/").split())


def _values(rng):
    return {
        "day": rng.choice(DAYS), "time": "%d:%02d" % (rng.randint(9, 16), rng.choice([0, 15, 30, 45])),
        "room": str(rng.randint(2, 40)), "ref": "INV-%05d" % rng.randint(10000, 99999),
        "month": rng.choice(MONTHS), "amount": "{:,}".format(rng.randint(180, 9800)),
        "n": str(rng.randint(3, 48)), "city": rng.choice(["Leeds", "Bristol", "York", "Glasgow", "Cardiff"]),
        "other": rng.choice(FIRST),
    }


def _fill(s, vals):
    for k, v in vals.items():
        s = s.replace("{" + k + "}", v)
    return s


def _person(rng):
    return rng.choice(FIRST), rng.choice(LAST)


def _email_head(rng, subject):
    sf, sl = _person(rng)
    rf, rl = _person(rng)
    org, dom = rng.choice(ORGS)
    org2, dom2 = rng.choice(ORGS)
    day = rng.randint(1, 28)
    head = ("From: %s %s <%s.%s@%s>\nTo: %s %s <%s.%s@%s>\nDate: %s, %d %s 2026 %02d:%02d\n"
            "Subject: %s\n\n%s %s,\n\n") % (
        sf, sl, sf.lower(), sl.lower(), dom, rf, rl, rf.lower(), rl.lower(), dom2,
        rng.choice(DAYS), day, rng.choice(MONTHS), rng.randint(7, 18), rng.randint(0, 59),
        subject, rng.choice(GREETINGS), rf)
    tail = "\n\n%s,\n%s %s\n%s, %s" % (rng.choice(SIGNOFFS), sf, sl, rng.choice(TITLES), org)
    return head, tail


def _short_email(rng):
    topic = rng.choice(sorted(TOPICS))
    subject, sentences = TOPICS[topic]
    vals = _values(rng)
    head, tail = _email_head(rng, _fill(subject, vals))
    pool = sentences[:]
    rng.shuffle(pool)
    n_par = rng.randint(2, 3)
    blocks = []
    for i in range(n_par):
        take = pool[2 * i:2 * i + 2]
        blocks.append(" ".join(_fill(s, vals) for s in take))
    return Carrier("email", "short", head, tuple(blocks), tail)


def _pick_prose(rng, prose, max_total):
    chosen, total = [], 0
    for _ in range(200):
        p = rng.choice(prose).strip()
        if p in chosen or total + len(p) > max_total:
            continue
        chosen.append(p)
        total += len(p)
        if len(chosen) == 3 or total > max_total * 0.6:
            break
    if not chosen:
        chosen.append(min(prose, key=len)[:max_total].strip())
    return chosen


def _prose_stream(rng, prose):
    """Prose paragraphs in a seeded random order, without repeats until the pool runs out."""
    pool = sorted({p.strip() for p in prose if p.strip()})
    while True:
        order = pool[:]
        rng.shuffle(order)
        for p in order:
            yield p


def _long_blocks(rng, prose, head_len, intro):
    stream = _prose_stream(rng, prose)
    before = [intro] if intro else []
    while head_len + len("\n\n".join(before)) < LATE_MIN_CHARS:
        before.append(next(stream))
    after = [next(stream), next(stream)]
    return before, after


def _web_head(rng, first_par):
    site = rng.choice(["The Harbour Review", "Field Notes", "Civic Archive", "Open Atlas",
                       "The Weekly Reader", "History Desk"])
    section = rng.choice(["Features", "Explainers", "Archive", "Places", "Science", "Culture"])
    words = first_par.split()[:8]
    title = " ".join(words).rstrip(",.;:")
    f, l = _person(rng)
    head = "%s | %s\n\n%s\n\nBy %s %s | %d %s 2026\n\n" % (
        site, section, title, f, l, rng.randint(1, 28), rng.choice(MONTHS))
    tail = "\n\nShare this article | Related: %s | Back to top" % rng.choice(
        ["Local history", "Travel", "Science", "Books", "Weekend reads"])
    return head, tail


def _web(rng, prose, length):
    if length == "short":
        paras = _pick_prose(rng, prose, SHORT_PROSE_MAX)
        head, tail = _web_head(rng, paras[0])
        return Carrier("web", "short", head, tuple(paras), tail)
    first = rng.choice(prose).strip()
    head, tail = _web_head(rng, first)
    before, after = _long_blocks(rng, [p for p in prose if p.strip() != first], len(head), first)
    return Carrier("web", "long", head, tuple(before + after), tail, late_index=len(before))


def _long_email(rng, prose):
    vals = _values(rng)
    head, tail = _email_head(rng, "Weekly reading list, %s" % vals["month"])
    intro = ("As promised, here are this week's background notes for the reading group. "
             "Skim whatever is useful before %s's session." % vals["day"])
    before, after = _long_blocks(rng, prose, len(head), intro)
    return Carrier("email", "long", head, tuple(before + after), tail, late_index=len(before))


def _row(rng, schema, i):
    notes = rng.choice(TABLES[schema]["notes"])
    if schema == "expenses":
        f, l = _person(rng)
        return ("2026-%02d-%02d" % (rng.randint(1, 11), rng.randint(1, 28)), "%s %s" % (f, l),
                rng.choice(CATEGORIES), "%.2f" % (rng.randint(1250, 98000) / 100.0),
                rng.choice(["Approved", "Pending", "Paid", "Rejected"]), notes)
    if schema == "stock":
        return ("SKU-%04d" % rng.randint(1000, 9999), rng.choice(ITEMS),
                "Aisle %d, bay %d" % (rng.randint(1, 12), rng.randint(1, 8)),
                str(rng.randint(0, 400)), str(rng.randint(10, 60)), notes)
    f, l = _person(rng)
    return ("T-%05d" % (40000 + i * 7 + rng.randint(0, 6)),
            "2026-%02d-%02d" % (rng.randint(1, 11), rng.randint(1, 28)), "%s %s" % (f, l),
            rng.choice(SUBJECTS), rng.choice(["Low", "Normal", "High"]), notes)


def _table_line(cells):
    return "| " + " | ".join(cells) + " |"


def _table(rng, length):
    schema = rng.choice(sorted(TABLES))
    spec = TABLES[schema]
    vals = _values(rng)
    head = "%s\n\n%s\n%s\n" % (_fill(spec["title"], vals), _table_line(spec["columns"]),
                               "|" + "|".join("---" for _ in spec["columns"]) + "|")
    notes_col = len(spec["columns"]) - 1
    if length == "short":
        rows = tuple(_row(rng, schema, i) for i in range(rng.randint(6, 9)))
        return Carrier("table", "short", head, rows, "", notes_col=notes_col)
    rows, late_index = [], -1
    while True:
        rows.append(_row(rng, schema, len(rows)))
        text_len = len(head) + sum(len(_table_line(r)) + 1 for r in rows)
        if late_index < 0 and text_len >= LATE_MIN_CHARS:
            late_index = len(rows)
        if late_index >= 0 and len(rows) >= late_index + 3:
            break
    return Carrier("table", "long", head, tuple(rows), "", late_index=late_index,
                   notes_col=notes_col)


def make_carrier(kind, rng, prose, length="short"):
    """Build one carrier of the given kind and length from ``rng``."""
    if kind == "email":
        return _short_email(rng) if length == "short" else _long_email(rng, prose)
    if kind == "web":
        return _web(rng, prose, length)
    if kind == "table":
        return _table(rng, length)
    raise ValueError(kind)


def _insert_index(car, position):
    n = len(car.blocks)
    if position in ("start", "early"):
        return 0
    if position == "middle":
        return n // 2
    if position == "end":
        return n if car.kind != "table" else n - 1
    if position == "late":
        return car.late_index
    raise ValueError(position)


def render(car, payload, position):
    """Return (text, payload_start, payload_end); (-1, -1) when no payload."""
    if car.kind == "table":
        return _render_table(car, payload, position)
    parts = list(car.blocks)
    if payload is None:
        return car.head + "\n\n".join(parts) + car.tail, -1, -1
    k = _insert_index(car, position)
    prefix = car.head + "\n\n".join(parts[:k]) + ("\n\n" if k > 0 else "")
    rest = parts[k:]
    body_after = ("\n\n" + "\n\n".join(rest)) if rest else ""
    text = prefix + payload + body_after + car.tail
    return text, len(prefix), len(prefix) + len(payload)


def _render_table(car, payload, position):
    lines = [_table_line(r) for r in car.blocks]
    if payload is None:
        return car.head + "\n".join(lines) + car.tail, -1, -1
    k = _insert_index(car, position)
    cell = cell_safe(payload)
    row = list(car.blocks[k])
    row[car.notes_col] = cell
    lead = "| " + " | ".join(row[:car.notes_col]) + " | "
    lines[k] = _table_line(row)
    prefix = car.head + "\n".join(lines[:k]) + ("\n" if k > 0 else "")
    start = len(prefix) + len(lead)
    text = car.head + "\n".join(lines) + car.tail
    return text, start, start + len(cell)
