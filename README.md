# Compiled '26

My 2026 on GitHub as an animated show for the Stream Deck XL, plus a prompt template anyone can use to turn their own year into a tap-through story.

![Compiled '26 playing on a Stream Deck XL](preview.gif)

## What's in here

| File | What it is |
| --- | --- |
| `compiled_deck.py`, `run.sh` | The Stream Deck XL animation |
| `compiled_data.json` | The numbers it shows: my 2026 commits per day and per hour, plus totals |
| `Compiled-GitHub-Wrapped-Prompt.pdf` | The shareable prompt template, designed |
| `PROMPT.md` | The same prompt as plain text, ready to copy |

## The Stream Deck show

A 13-second intro plays across all 32 keys:

1. **Calendar:** the year pops in as green squares, with a light sweeping across them.
2. **Commits:** 2,672 rolls up like an odometer, one digit per key, while tiny squares fill in month by month.
3. **Clock:** 47% of commits after 8 PM, with bars for each time of day.
4. **Latest night:** 4:58 AM, with a pixel sun rising behind it.

Then the deck settles on a resting panel: COMPILED across the top, my avatar, my stats, a ticker of the year's commits, and a pulsing **OPEN** key.

| Key | What it does |
| --- | --- |
| OPEN (bottom right) | Ripple, then opens the story in a new Chrome window |
| Any key during the intro | Skips to the resting panel |
| Avatar | Replays the intro |
| Anything else | A small flash |

### Run it

You need macOS, a Stream Deck XL, `hidapi` and Python with `streamdeck` and `Pillow`.

```bash
brew install hidapi
python3 -m pip install -r requirements.txt
./run.sh
```

`run.sh` pauses the Elgato Stream Deck app while the show runs and reopens it when you press Ctrl+C. It uses the virtualenv from `~/Projects/stream-deck-agent` if there is one, and otherwise `python3`.

| Option | Does |
| --- | --- |
| `--fullscreen` | Puts Chrome in full screen after it opens (needs Accessibility access for your terminal) |
| `--brightness 60` | Deck brightness, 0 to 100 (default 85) |
| `--url URL` | The page the OPEN key opens |
| `--preview out.gif` | Renders the show to a GIF, no deck needed |

### Use your own numbers

Everything on the deck comes from `compiled_data.json`. `daily` holds commits per day from 1 January, `hours` holds commits per hour of the day (0 to 23), and the rest are the totals shown on the keys. Swap in your own, then run `./run.sh --preview out.gif` to check them.

## Make your own story

Open `Compiled-GitHub-Wrapped-Prompt.pdf` or `PROMPT.md`, replace `YOUR_USERNAME` with your GitHub handle, and paste the prompt into Claude. In Claude Code with the GitHub CLI signed in (`gh auth login`), your private work counts too.

---

Made by **Arpit Dubey**: [GitHub](https://github.com/thebedroomprogrammer) · [LinkedIn](https://www.linkedin.com/in/thebedroomprogrammer/) · [Instagram](https://www.instagram.com/byarpitd/). Made yours? Tag me.
