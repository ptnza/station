<h1><img src="docs/mark.svg" height="24" alt=""> Station</h1>

A resource for brand design engineer manager directors of the modern world.

![Station: rows of links in flat blocks of color, with two rows of pictures](docs/station.png)

It's my start page. Links from the internet, next to links I saved from the internet.

Five to a row, five more if you ask. Pictures hold still until you hover.

## What's in each row

**Hacker News**
- Top stories from [Hacker News](https://news.ycombinator.com/), in their order.

**Design**
- [DesEngs](https://github.com/remvze/desengs), a list of resources for design engineers.
- [The Brand Identity](https://the-brandidentity.com/), new identities and the studios behind them.
- [Hoverstat.es](https://www.hoverstat.es/), the home of alternative web design. A different few each morning.
- [It's Nice That](https://www.itsnicethat.com/), whatever they published last.
- [Minimal Gallery](https://minimal.gallery/), two minimal sites a day.

**Pictures, top row.** Product motion and data viz, from [Are.na](https://www.are.na/) boards:
- [UI Delicatessenwinkel](https://www.are.na/alexandre-gellard/ui-delicatessenwinkel) by alexandre gellard
- [expensive UI](https://www.are.na/victor-mark/expensive-ui) by Victor Mark
- [UI Motion](https://www.are.na/alex-delker/ui-motion-ziakzcwhd1a) by Alex Delker
- [Web UI](https://www.are.na/bernice-johnson/web-ui-1-aby1sqbgi) by Bernice Johnson
- [Chart/Diagrams](https://www.are.na/bill-whithers/chart-diagrams) by Bill Whithers
- [Data Vis](https://www.are.na/jenn-flores/data-vis-o7811jb8xfq) by Jenn flores
- [BIG DATA](https://www.are.na/alison-y/big-data-dqmx7uhmlfi) by Alison Y

**GitHub**
- The most starred new projects on [GitHub](https://github.com/) in typography, creative coding, generative art, WebGL, data visualization and SVG. Three months old at most. AI projects are filtered out. They have enough places to be.

**Curated**
- My own bookmarks, from [Raindrop](https://raindrop.io/). Pink is work, lime is reference, violet is tools, blue is assets.

**Pictures, bottom row.** Brand work, also from Are.na:
- [Brand Guidelines](https://www.are.na/thread/brand-guidelines-dg6dmrkc2zk) by Thread
- [.branding .social](https://www.are.na/sergio-abstracts/branding-social) by Sergio Abstracts
- [Brand: Identity System](https://www.are.na/eda-bilgi/brand-identity-system) by Eda Bilgi
- [brand identity](https://www.are.na/vika-tok/brand-identity-hjfjl1dr_iy) by Vika Tok

The pictures belong to the people who made them. They aren't stored here, and each one on the page links back to its Are.na block.

## How it works

One HTML file. No framework, no build step.

`refresh.py` runs every morning. It collects the links, turns the GIFs and videos into short silent loops, and writes it all to `data.json`. If a source is down, the rest of the row fills in, or yesterday's links stay put.

The bookmarks come along with the rest. Only the Raindrop folders listed in `refresh.py` ever leave Raindrop. Everything else stays my business. On claude.ai, where this started, the same page loads them live.

To see it with today's links (needs Python, Pillow and ffmpeg):

```
python3 refresh.py site
python3 -m http.server -d site
```

## Credits

The idea comes from [jimmyr.com](https://jimmyr.com/), which has been putting the whole internet on one page for a long time.

The mark is a slash with a ring on it. It's a one-character font.

Made by [Gavin Potenza](https://gavinpotenza.xyz/).
