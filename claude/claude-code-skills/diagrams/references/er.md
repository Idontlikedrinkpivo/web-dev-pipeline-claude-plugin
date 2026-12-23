# Database (ER)

**Draw** always when the schema document exists, and again after every change of its DBML.

The program takes tables, fields, types, keys and links from the DBML. The model decides one thing: in which column each table
stands.

**Example:** `assets/examples/er.svg` with `er.layout.json` beside it.

## Layout file

`diagrams/er.layout.json` beside the schema document — columns from left to right, in each the tables from top to bottom:

```json
{"columns": [["rooms", "residents"], ["bookings"], ["payments", "reminders"]]}
```

- The table with the most links goes to the middle column; those it refers to — to one side, those that refer to it — to
  the other. A link between neighbouring columns is short; one over a column has to go around tables.
- Tables linked to each other stand at about the same height. Keep the columns near one another in total height: a table of thirty fields
  is a column of its own.
- A table without links closes the shortest column.

## Draw

```bash
python3 "<SKILLS ROOT>/diagrams/scripts/er.py" <schema document> --project "<PROJECT>"
```

It draws every `er*.layout.json` of the folder into the `.svg` of the same name and checks it. Without a layout file it prints the
tables, the links and a first draft of the columns. A table missing from the layout is named, and nothing is drawn: a picture
without it would look complete.

## More than 15 tables

- `er.svg` shows all tables with keys only; the program does it by itself.
- Each group of tables the schema document names gets `er-<group>.layout.json` and a picture with all fields;
  its layout also has `"title"`, the group's name in the document's language. A link that
  leaves the group is written beside the field. The document has no groups — take the modules of the
  architecture, or the groups of requirements in the SRS.

Look at the PNG as for any other picture: long parallel lines and a tall empty column mean that two tables should swap places.
