# What may be shared

Use `/share-one-shot` in the one-shot maker. It makes the folder in the right form and runs the same checks this library runs.

## The rules

- **It is yours.** You wrote it, or it is based on something whose license lets you share it, and you credit that.
- **Only the SRD 5.2.1 and your own ideas.** Don't use monsters, places, characters or text from any other book, even one you own.
  What you run at your own table is up to you. This is only about what gets published.
- **Nothing private.** No player names, characters, emails or account links.
- **You agree to [CC BY 4.0](LICENSE).** Anyone may use it, change it and sell what they make from it if they credit you. You can't take that back for
  copies people already have.
- **Say how the pictures were made.** Pictures made with AI are allowed and labeled. Pictures from a game, a film or another artist are not,
  unless you have the right to share them.
- **Suitable for a general table.** Danger and horror are fine. Sexual content and hate are not.

## The form

One pull request adds or updates one folder:

```
one-shots/<name>/
  about.json      title, level, players, length, credit and license
  brief.json      what the GM asked for
  layout.json     the map
  dungeon.json    the story, rooms, monsters and traps
  README.md       written by the maker from about.json
  art/            the pictures, if you share them
```

Finished Foundry zips are never accepted. They hold scripts that run inside a GM's game, so the maker builds a new one from the data instead.

A one-shot may be 60 MB in all, and one picture 15 MB.

## Changing yours later

Share it again from the same game. It keeps its id, so the new version replaces the old one.
