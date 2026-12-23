# Sequence

**Draw** only for a key scenario: three or more ports or external calls, parallel calls, a transaction that spans an
external call, retries or idempotency, a long operation. For the others the table of steps already says everything.

**Source:** the scenario's table «Шаги» and the ports of architecture §4. The table is the contract; the picture follows it.

**Example:** `assets/examples/confirm-booking.steps` and the picture made from it, `confirm-booking.svg`.

The model writes the steps; every coordinate is the program's.

## The steps file

`diagrams/<scenario>.steps` beside the scenarios document, `<scenario>` in kebab-case (`ConfirmBooking` → `confirm-booking`):

```text
title ConfirmBooking
participant "adapters/httpserver" as http
participant "ConfirmBooking" as uc
participant "BookingRepository" as repo
participant "Платёжный сервис (внешний)" as pay

http -> uc : ConfirmBookingInput
uc -> pay : capture(paymentId)
pay --> uc : Captured | Declined
alt оплата прошла
  uc -> repo : save(booking)
else отказ банка
  uc --> http : PAYMENT_DECLINED
end
```

| Line | Means |
|---|---|
| `title <text>` | the name of the scenario |
| `participant "<name>" as <id>`, `participant <id>` | a part of the product; «(внешний)» in the name makes it an external system |
| `actor …`, `database …` | a person, a store |
| `a -> b : <text>`, `a --> b : <text>` | a call, an answer; `a -> a` — a step inside |
| `alt` / `else`, `opt`, `loop`, `par` / `else`, `break`, `group` … `end` | a frame, with its condition after the word |
| `note over a, b : <text>`, `note right of a` … `end note` | a note, on one line or several |
| `' …` | a comment |

Any other line is an error with its number: a dropped step would make the picture lie.

## What to write

- Participants from left to right: who calls, the use case, the entities it asks, the ports, the external systems. Names as in the
  architecture.
- One message per row of «Шаги», in its words, with the rule's id where the row cites one. An answer carries the returned
  type.
- A transaction — `group транзакция`, a retry — `loop` with its limit, parallel calls — `par`, a branch the table names —
  `alt`.
- No HTTP statuses, SQL or insides of an adapter.
- Over 30 messages or 9 participants the picture stops being read: look for a second scenario in it, and say so in the
  report.

## Draw

```bash
python3 "<SKILLS ROOT>/diagrams/scripts/sequence.py" <file>.steps --project "<PROJECT>"
```

It writes `<file>.svg` beside and checks it. A tight or empty place in the picture is cured in the steps — a shorter
text, a line break `\n`, another order of participants — never in the SVG.
