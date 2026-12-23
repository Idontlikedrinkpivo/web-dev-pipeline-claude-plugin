# Style and markup of a hand-written diagram

For the seven kinds the model writes as SVG. The database and sequences get the same look from their programs.

Contents: [Order of work](#order-of-work) · [Grid](#grid) · [Card](#card) · [Colours](#colours) · [Icons](#icons) ·
[Lines and labels](#lines-and-labels) · [Words](#words) · [Markup for the check](#markup-for-the-check) ·
[What the check says and what to do](#what-the-check-says-and-what-to-do)

## Order of work

1. From the document, list what the kind's page asks for: the elements, then the links as «from → to: what for».
2. Place the elements in columns and rows on paper first (Grid). Most bad diagrams are bad here: a card in the wrong
   cell forces a line around three others, and no routing repairs it. Move cards until most links join neighbours.
3. Copy `assets/skeleton.svg` — the page head, the styles, the arrowheads and the icons — and write into it, in this order:
   groups, links, labels, elements. What is written later lies on top.
4. Check and look:

   ```bash
   python3 "<SKILLS ROOT>/diagrams/scripts/check_diagram.py" <file>.svg --doc <document> --png <SCRATCH>/<file>.png
   ```

   Correct until it prints no errors, then open the PNG. The program sees a text that sticks out; it does not see an
   arrow to the wrong card, a label nearer to another line, a hole in the middle of the page. No Chromium on the
   machine — the program says so, the report says «картинку смотрел: нет», and nothing is installed for it.

## Grid

- The page is as large as the content needs: `width`, `height` and `viewBox` are the last thing to settle. Margins are 40;
  content starts at y = 142 with a group frame, at 150 without.
- Width is what costs the reader: a document shows the whole picture in one column, so at 2000 the labels still read, and
  past 2600 every look means zooming. Before the page grows, break labels into two or three lines, narrow the gaps to them
  and use the empty cells of the next row. Still wider — leave it whole and say so in the report's NOTES.
- Where the page of a kind gives its own numbers, they win: a process or a row of states is built from other parts.
- One card size per picture: 360–400 × 228 for components, 340–360 × 182–228 for containers and neighbours, 320 × 94 for a person
  without a description. Equal cards in a row share the top edge, in a column — the left edge.
- Gaps between cards belong to the labels: 180–260 between columns, 110–130 between rows. Measure the longest label
  first: at size 17 a letter is about 10 wide, so a line of 18 letters needs 180 plus 30 on each side.
- A group frame stands 30–40 outside its cards and 48 above the first row, so that its name has room.
- What everybody talks to goes to the middle; people and callers to the left, external systems and stores to the right.

## Card

Offsets from the card's top left corner:

| Part | Position | Size |
|---|---|---|
| Icon plate, 46 × 46 | (24, 24) | — |
| Type: «Компонент · bookings» | x 86, baseline 41 | 17, weight 500 |
| Name | x 86, baseline 71 | 25, weight 700 |
| Divider | (24, 92) to (width − 24, 92) | 1.5 |
| Description, up to three lines | x 24, baselines 126, 154, 182 | 19 |

- The name always stands to the right of the icon, never under it. A card without a description ends at 94, without the divider.
- A name of two lines moves the divider and the description down by 29. Do not shrink the letters to fit a name: widen
  the cards of that column.
- Text ends at least 16 before the card's edge. SVG does not wrap: each line is its own `<text>`, broken by meaning, and
  a preposition goes with the next word («резиденту / и администратору»).

## Colours

The classes of the skeleton hold them; there are no others.

| Element | Class | Type | Name | Description | Divider |
|---|---|---|---|---|---|
| Person | `person` `#102F5B` | `#D7E8FF` | `#FFFFFF` | `#FFFFFF` | `#4A6C9B` |
| The product, its container, its database | `sys` `#1856AF` | `#E4F0FF` | `#FFFFFF` | `#FFFFFF` | `#6F9BDB` |
| External system, an app on the user's device | `ext` `#F1F4F8`, border `#CED9E6` | `#4C617B` | `#1F3550` | `#304964` | `#CED9E6` |
| Component inside an opened container | `comp` `#FFFFFF`, border `#A7C5EC` | `#155EC3` | `#103967` | `#28435F` | `#DCE6F5` |
| Group frame | `group` `#F1F6FF`, border `#A1BADF`, dashed | — | `#112C50` | — | — |

White page, flat shapes: no shadows, gradients, logos or decorative icons, and no legend. A colour marks the type of an element, never
its state, and every difference is also said in words.

## Icons

`<use href="#i-person" x="24" y="24"/>` from the skeleton; the sources are in `assets/icons/`.

| Icon | For |
|---|---|
| `i-person` | any role; in a Use Case — the UML figure instead |
| `i-container` | an application or a service of the product, a deployed container |
| `i-component` | every module inside a container, whatever it does |
| `i-database` | a store itself |
| `i-external` | someone else's service |
| `i-desktop`, `i-phone` | an application on a computer, on a phone |

The product as one block on the context diagram has no icon: its text starts at x 24.

## Lines and labels

- Class `l` — a usual link; `lm` — the one main path of an infrastructure diagram; add `dash` where the kind's page gives the dash a
  meaning.
- A line leaves a card's edge at a right angle and ends exactly on the edge of the target: the arrowhead is drawn back
  from its end. Straight where possible; a turn is 90° with a radius of 9: `H851Q860 350 860 359V440`.
- The arrow goes from the one who asks to the one who answers, once per pair. An answer gets no second arrow.
- Lines do not pass through cards or texts and do not share a stretch, unless they start or end together. Two lines into
  one side of a card stand at least 40 apart. A crossing is a reason to swap two cards; keep it only when every other
  layout is worse.
- The label of a horizontal line stands above it, centred on the free stretch, the last baseline 14 above the line. Beside a vertical
  line it starts 16 to the right, or ends 16 to the left with class `e`. Lines of a label are 22 apart, three at most.
- A line that crosses a group frame: centre the label on the part outside or inside the frame, not on the frame.

## Words

- The name answers «что это?», the description «что делает?», a label «что передаёт или просит?»: «Проверяет
  переговорную», «Отправляет письма». A label starts with a verb of the one the arrow leaves.
- One action has one verb everywhere. «Обновляет данные» says nothing: name the data.
- A description is one or two short sentences from the document, retold, not invented. Identifiers (`bookings`,
  `BR-3`) stay as they are.

## Markup for the check

The program cannot guess that a rectangle is a card. The marks say it, and they are what the check compares with the document.

```svg
<svg … data-kind="modules">
<g data-group="backend" data-doc="backend"> frame, name plate, name </g>
<path data-from="bookings" data-to="rooms" d="…"/>
<g data-node="rooms" data-type="component" data-doc="rooms" transform="translate(600 190)"> border, icon, texts </g>
```

- **`data-kind`** — `process`, `use-cases`, `states`, `context`, `containers`, `modules`, `infrastructure`.
- **An element** is a `<g data-node="<id>" data-type="…">`: the first shape in it is the border, and all its text is inside.
  Types: `person` `system` `container` `database` `external` `app` `component` `state` `start` `end` `actor` `usecase`
  `task` `event` `gateway`.
- **`data-doc`** — the element's name as the document writes it; the same words are visible on the card. Tasks, events, gateways, the
  start and end points and an app outside the system (a browser) have none: the document tells them in its own words.
- **A group** is a `<g data-group="<id>">` with its frame and its name; elements are not nested in it. A lane also has
  `data-type="lane"`.
- **A link** has `data-from` and `data-to`: ids of elements or groups.
- Allowed: `g rect circle ellipse path line polyline polygon text use`, plain classes in `<style>`. Not `tspan`,
  `foreignObject`, images, scripts or anything loaded from outside: the file must open without a network.

## What the check says and what to do

| It says | Do |
|---|---|
| text sticks out of a card | break the line or widen the column; not a smaller letter |
| two texts overlap, a text on a card or a frame | give the gap more room, then move the label |
| a line passes through a card | swap cards; a detour comes second |
| the end of a line does not touch an element | recompute from the card's `translate` and size |
| a name of the document is missing | add the element; it is there for a reason |
| a name is not in the document | take the document's word; there is none — remove the element |
| a link the document does not have, or one is missing | the document's table decides |

A warning is a place to look at, not an order.
