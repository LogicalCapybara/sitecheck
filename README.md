# sitecheck

Reads one small-business home page and says, in plain words, what's worth fixing.

```text
                           _________
                    .__################L_.
                __#########################_
             _J##############################.
            J#################################
            """""""7##########################[
          __J###L______  '"""""###############'
          """"7#############___     J#F7#####F
           ______. """""""""' __J#_#F'  ]#"""
       ._J############L__J##########L   J#_.
     .J##################"  ]########L_#####L
    .#########################################.
    ###"""""7##################################L
    ###.  ._J###################################L
    ###L ]#######################################L
    7### ]########################################[
    '###.'#########################################
     7#"'  """####################################F
     .___.  .__.J################################F'
 .__'7####_#####################################"
 7##['""  """#################################"
  "'                 ]#####################F"
                     J##################""
                     ##############"""
                     '""""""""'
```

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

## How it was made

I set the requirements, directed AI coding agents to build it, and tested the results.

The tool opens with a short intro. On Windows, press any key to skip it. Set `NO_BANNER=1` to turn it off.

## License

Copyright (c) 2026 James Stewart (DevSlade). All rights reserved. You're welcome to read it and try it, but not to reuse or sell it. See [LICENSE](LICENSE).

More of my work: [jamesstewartdev.github.io](https://jamesstewartdev.github.io/)
