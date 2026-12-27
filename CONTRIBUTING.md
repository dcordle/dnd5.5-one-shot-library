# What may be shared

This is for sharing a one-shot. To improve the one-shot maker itself, see [its own guide](https://github.com/dcordle/dnd-one-shot-maker-copy/blob/main/CONTRIBUTING.md).

Use `/share-one-shot` in the one-shot maker. It makes the folder in the right form and runs the same checks this library runs.

## The rules

- **It is yours.** You wrote it, or it is based on something whose license lets you share it, and you credit that.
- **Only the SRD 5.2.1 and your own ideas.** Don't use monsters, places, characters or text from any other book, even one you own.
  What you run at your own table is up to you. This is only about what gets published.
- **Nothing private.** No player names, characters, emails or account links.
- **You agree to share it under the [GNU General Public License](LICENSE), version 3 or any later version.** Anyone may use, change and even sell it, as
  long as they keep your name and share their copies under the same license. You keep the copyright. You can't take the license back for copies people
  already have.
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

## Who decides

Anyone may open a pull request. Nothing goes in until the owner has read and approved it.

## Changing yours later

Share it again from the same game. It keeps its id, so the new version replaces the old one.
