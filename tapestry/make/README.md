# How the pictures are made

The scenes, the rider and the name come from the embroidery kit of [the portfolio](https://github.com/Aya04LA/Aya04LA.github.io).

1. Serve a checkout of the portfolio: `python3 -m http.server 8191`
2. `node sew.cjs http://localhost:8191 layers.json` sews the pieces (needs Playwright)
3. `python build.py layers.json PORTFOLIO/fonts ..` writes the animated SVGs (needs fonttools, brotli and pillow)

Titles, colours, tools and movements are all in `build.py`. The pictures stand still for people who ask their
device for less motion. The letters are shapes drawn from Texturina and Grenze (SIL Open Font License).
