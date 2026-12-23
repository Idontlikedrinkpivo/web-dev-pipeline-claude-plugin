# Business process (BPMN)

**Draw** when the work passes from one role to another: a request, an approval, a hand-over. One picture per process.
**Not** for one person's path through the product (a use case), nor for what modules call each other (a sequence).

**Source:** the section of the business requirements that tells the flow; without that document — SRS §6. Lanes take the
roles' names from the document; steps retell its sentences in two or three words.

**Example:** `assets/examples/process-event.svg` — three lanes, a return, a refusal, two ends.

## What to show

| Element | How | Type |
|---|---|---|
| The product or organisation | the blue strip on the left, 48 wide, its name turned | group |
| A role | a lane: header 46 wide, name turned, height 250–290 | group, `lane` |
| The start | a circle r 22, thin border, under it what has happened: «Нужен зал» | `event` |
| A step | a card 220 × 90, verb and object: «Выставить счёт». Icon top left: a person does it — `t-user`, the system does — `t-system` | `task` |
| A choice | a diamond 56 × 56 with a cross, the question beside it: «Зал свободен?» | `gateway` |
| An end | a circle r 22, border 5, under it the outcome: «Заявка снята» | `event` |

- Every branch out of a gateway is labelled with the answer: «Да», «Нет», «Вернуть на доработку».
- Every way ends in an end event or returns to a step. Different outcomes are different ends.
- A step belongs to the lane of the role that does it. What the system does by itself stands in the lane of the role whose
  step started it: the order is registered — the check of the guarantee stays with the one who registered it. «Отправить
  смету клиенту» in the client's lane would read as the client sending it.
- One action — one card. A person's decision is a step too («Согласовать смету»), and the gateway after it holds the
  question.
- A caption of an event takes two lines rather than reach the lane's header or the frame.
- Statuses, fields, screens and error codes stay out: this picture is for the people of the process.

## Layout

- Lanes from top to bottom in the order the roles enter. Time runs to the right: a step never stands left of the step
  before it, except by a return.
- Steps of one lane share a centre line. Leave 70 between neighbours, 110 after a gateway for the answer.
- The hand-over to another lane is a vertical line down from a gateway or a step into the top of the next one, so the
  next step stands under the previous.
- A return runs along the top or the bottom edge of the lane, 100 above the centre line, and enters the step from above.
- The question of a gateway stands above it, or to the right when nothing leaves on that side. Its answers stand by their own lines,
  close to the gateway, also on a long bypass.
- `t-user` and `t-system` with their styles come from the example, together with the classes `task` and `tn`.
