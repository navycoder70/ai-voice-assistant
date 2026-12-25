# Engineering review

## Findings and changes

The original token-only matching missed Turkish variants. Added a learned bilingual router, Python to JS parity checks and failure handling for unsupported speech.

## Design decisions

Browser recognition → character-trigram nearest centroid → read-only tools / optional WebSocket → speech synthesis

Try “Yankı, son 12 haftada satışları düşen mağazaları göster”, “July forecast”, “Kargo”, “24 * 8”, “note: buy coffee” or “task: send report”. Use Notes or Tasks to list saved entries. Only explicit confirmation writes a note or task. Weather asks before requesting Ankara data from [Open-Meteo](https://open-meteo.com/). Browser speech recognition can use a browser-managed cloud service. Text works without a microphone.

## Verified locally

3 Python tests passed. 16/16 labeled routing cases matched, with browser parity. Calculator p95 was 1.987 ms on 100 local in-process calls. Desktop, tablet and mobile browser checks used 1300, 820 and 375 pixel widths in English and Turkish. Docker was unavailable locally.

## Limitations and next steps

Live cloud TTS, STT, microphone hardware and local LLM output were not tested. Add independent intent evaluation, production authentication and persistent opt-in sessions before multi-user use.
