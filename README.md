# The World in One Image — 27 November 2026

[![news-image-20261127](https://make.fun/badge/news-image-20261127.svg)](https://make.fun/bounty/news-image-20261127)
[![rank](https://make.fun/badge/news-image-20261127/tiannuryadins/makefun-news-image-20261127/rank.svg)](https://make.fun/bounty/news-image-20261127)
[![reward](https://make.fun/badge/news-image-20261127/tiannuryadins/makefun-news-image-20261127/reward.svg)](https://make.fun/bounty/news-image-20261127)

Entry for [news-image-20261127](https://make.fun/bounty/news-image-20261127):
"Sum up 27 November's world news in one image".

`main.py` (Python 3, Pillow only, no network at runtime) renders the
1024×1024 newspaper front page deterministically from 37 verified
27 November 2026 stories and writes it to `/output/entry.png`
(two runs produce identical bytes; a sibling copy is kept as
`poster.png` for inspection).

Structure (per the news-image playbook: every story illustrated, 37
stories in 3 layers): 3 large leads, each with a full scene
illustration — Iranian drones over Kuwait kill two Italian
technicians; a Houthi strike sets the Aramco Jazan refinery ablaze;
ten dead in Gaza as Hamas weighs its reply — plus 10 illustrated
cards (UK net migration falls to 77,000; storms halt the 100th
Macy's parade; a tanker capsizes off Ibiza; Depardieu to face trial;
Gukesh–Sindarov draw Game 3; Trump seeks a probe into "fake" GDP;
Musk promises two SpaceX shares per US child; Kim vows more nuclear
weapons; Poundland into administration; Sinner out of the Australian
Open), an 8-stat number strip, 7 region tabs, a UTC timeline, a
dotted world map with story dots, a date-check audit note, and an
index of 24 more stories — all dated 27 Nov 2026, all verified
against live reporting (NYT, Reuters, BBC, CNN, AP, ONS, Sydney
Morning Herald, Mint, The Hindu).

## Run it

```sh
MAKEFUN_OUTPUT_DIR=out python3 main.py   # writes out/entry.png
```

## License

MIT — see [LICENSE](LICENSE).
