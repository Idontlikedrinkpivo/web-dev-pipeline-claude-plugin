# States

**Draw** for an object with statuses and transitions between them: a booking, an order, a request. One picture per object. Two
statuses with one way between them need no picture.

**Source:** the rules of SRS §5 and the use cases that change a status. Status names are the document's, letter for letter.

**Example:** `assets/examples/states-booking.svg` — a main path and two early ends.

## What to show

| Element | How | Type |
|---|---|---|
| The beginning | a filled circle r 13 | `start` |
| A status | a card 240–300 × 84, corner radius 20, the name centred, 25 bold; class `comp` | `state` |
| A status nothing leaves | the same with class `ext` | `state` |
| The end | a circle in a ring, r 16, right beside such a status | `end` |

- Every transition has a label: what causes it — «Оплата прошла», «15 минут без оплаты», «Резидент отменил бронь».
  The one from the start says how the object appears.
- One transition, one line. Two causes of the same transition go into one label, on separate lines.
- A status without a way in or out, and a transition a rule mentions without its cause, go into the report's QUESTIONS. The
  picture does not fill the gap.
- What the system does on a transition (sends a letter, returns money) stays in the rules.

## Layout

- The main path — from the first status to the successful end — is one row, left to right. The gap is the
  widest line of its label plus 40, 160–220: a label breaks into two or three lines before the gap grows.
- Refusals, cancellations and expiries stand in a second row under the statuses they come from, 180 lower.
- A return («вернуть на доработку») goes above the row, never through it. It enters the card away from the lines that leave it
  below: opposite each other, they read as one line through the card.
- Several transitions into one status enter its side at different points, 100 or more apart, so that each keeps its label.
