# sitecheck

Reads one small-business home page and says, in plain words, what's worth fixing.

![sitecheck reading example.com and listing what is fine and what to fix](img/demo.gif)

## Use it

Needs Python 3.10 or newer. Nothing to install.

```
python sitecheck.py example.com
python sitecheck.py example.com --out report.html --by "Your name"
```

## What it checks

- Secure address, phone layout, page title and search description
- Tap-to-call number, hours and a map link
- Picture descriptions and an out-of-date copyright year
- How long the page file took to arrive

Each result is OK, FIX or LOOK. LOOK means a person should check, because the tool can't be sure.

## How it behaves

- It reads robots.txt first and stops if the site says no.
- It reads one page. It never logs in, submits a form or crawls.
- If a page is drawn by scripts, it says it can't see everything instead of calling the page broken.

## Tests

```
python -m unittest discover tests
```

## License

© 2026 James Stewart. All rights reserved. You can read it and try it, but please don't reuse or sell it. See [LICENSE](LICENSE).
