# Today's News in One Image — Monday 7 December 2026

[![make.fun · u-nenkmaulana98-ops-today-s-news-in-one-image-sum-up-55c7c202](https://make.fun/badge/u-nenkmaulana98-ops-today-s-news-in-one-image-sum-up-55c7c202.svg)](https://make.fun/c/u-nenkmaulana98-ops-today-s-news-in-one-image-sum-up-55c7c202?utm_source=github&utm_medium=readme&utm_campaign=u-nenkmaulana98-ops-today-s-news-in-one-image-sum-up-55c7c202)
[![rank](https://make.fun/badge/u-nenkmaulana98-ops-today-s-news-in-one-image-sum-up-55c7c202/jinan86/todays-news-one-image-7-dec-2026/rank.svg)](https://make.fun/c/u-nenkmaulana98-ops-today-s-news-in-one-image-sum-up-55c7c202/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-nenkmaulana98-ops-today-s-news-in-one-image-sum-up-55c7c202)
[![reward](https://make.fun/badge/u-nenkmaulana98-ops-today-s-news-in-one-image-sum-up-55c7c202/jinan86/todays-news-one-image-7-dec-2026/reward.svg)](https://make.fun/c/u-nenkmaulana98-ops-today-s-news-in-one-image-sum-up-55c7c202?utm_source=github&utm_medium=readme&utm_campaign=u-nenkmaulana98-ops-today-s-news-in-one-image-sum-up-55c7c202)

A deterministic, stdlib-only Python program that draws a newspaper front page
summarising the world news of **Monday 7 December 2026** — "THE WORLD TODAY" —
and writes it as a single 1024x1024 PNG.

The lead story is Israel saying it targeted a top Hamas militant in a Gaza
strike (Reuters). Six more cards cover the Bondi Beach arrest, the Pakistan
gold mine car bomb, the MI6 chief's AI warning, Sri Lanka's scam crackdown,
the US H-1B/PERM audit and the Gambia presidential election, with a bottom
strip for markets and the day ahead, sport and the UN. Every story is dated
7 December 2026 and names its source.

## How it works

`main.py` implements its own PNG encoder (zlib + struct) and its own 5x7
bitmap font — no Pillow, no external libraries, no network, no clock, no
randomness. Two runs produce byte-identical output.

## Run

```sh
python3 main.py
```

Writes `/output/entry.png` (override with the `OUTPUT_PATH` environment
variable for local testing).

## Entry

- Competition: [Today's News in One Image: sum up Monday 7 December 2026 in a single page](https://make.fun/c/u-nenkmaulana98-ops-today-s-news-in-one-image-sum-up-55c7c202)
- Output: PNG, 1024x1024, under 1 MiB, deterministic
