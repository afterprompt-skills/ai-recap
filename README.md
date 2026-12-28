# AI Recap

Turn a year of conversations into 11 interactive story cards. See your busiest day, scratch off three quiz answers and find out which line you kept sending back.

<p align="center">
  <img src="docs/card2.png" width="32%" alt="Sam’s top five topics, led by polishing work emails">
  <img src="docs/card3.png" width="32%" alt="Scratch quiz asking which topic came first in January">
  <img src="docs/card8.png" width="32%" alt="Sam’s AI type, 3 A.M. Confider, with Fact Check Detective as the best match">
</p>

## Example conversation

This example and the screenshots above use [Sam’s fictional data](./assets/example.json).

**Sam** — Make my 2026 AI Recap from the chats I uploaded. Call me Sam. Leave the quiz answers a surprise.

**Claude** — Your 11-card recap is ready. Open the HTML file to explore your year. You sent 1,284 messages, and your busiest day was March 4, with 47.

**Sam** — I just finished the quiz. Did I really say “Shorter” that often?

**Claude** — 87 times. Your runner-up was “Not that” at 41. Want the one-word version of your year?

**Sam** — Shorter.

## Get started

Download [ai-recap.zip](https://github.com/afterprompt-skills/ai-recap/raw/refs/heads/main/ai-recap.zip) and add it as a custom skill in Claude. Enable the skill, then ask

> Make my AI Recap for this year using the chats you can access.

Open the resulting HTML in a browser. Tap either side, swipe or use the arrow keys. Select **All cards** to jump to a story. Scratch the quiz panels or focus one and press Enter.

## Find your match

Everyone gets one of eight types based on their chat habits. Each type has one best match, so you can compare cards with friends.

| Type | Best match |
|---|---|
| One More Note Director | Instant Fix Editor |
| 3 A.M. Confider | Fact Check Detective |
| Start It All Explorer | Last Mile Finisher |
| Three Line Boss | Full Story Narrator |

Type names and match lines come in English, Spanish, Japanese and Korean.

## Share it as a story video

> Turn my recap into a story video.

You get a silent vertical MP4 of about 15 seconds, ready to post. Add music when you upload it.

The first time, your assistant asks before installing two free tools, Playwright and FFmpeg. Say yes, approve the permission prompts, and it does the rest. They stay in one folder named `.ai-recap-video` in your home directory, about 250 MB. Delete the folder to remove them. Your recap is filmed on your own computer.

This needs an assistant that can run programs on your computer, such as Claude Code or Codex. Anywhere else, take a screenshot of the last card.

## Personalize your story

Each card shows a character icon, **My Story** and the time since the recap was generated. The label starts at **Just now** and changes to minutes, hours and days. No photo is required.

Tap the icon to choose a JPEG, PNG or WebP from your device. The photo appears on all cards in this view only. It stays in your browser and resets when you reload the file. Tap Play to resume if paused.

## Try the sample locally

With Python 3.9 or newer, run this command from the repository root.

```sh
python -X utf8 scripts/render.py assets/example.json sample.html
```

The sample uses fictional data. The HTML includes all three fonts and runs offline.

## What the numbers mean

The counter reads ChatGPT or Claude conversation exports in ZIP or JSON format. It counts user messages within the selected year and time zone. Native CLI logs require a separate conversion. Missing figures appear as dashes. The time receipt needs your own estimates or measured comparisons.

The counter and the recap builder use only the Python standard library and run locally. The optional video script installs its two tools only after you agree. If you give a chat export to an AI assistant, that service receives the file. Share only the material you want it to process. Review your cards before sharing them with anyone else.

## License

The skill and story template are available under the [MIT License](./LICENSE). You may remove the small “@afterprompt” credit from the cards. Keep the license notices when redistributing the software or substantial portions of it.

The bundled fonts retain their own [SIL Open Font Licenses](./assets).
