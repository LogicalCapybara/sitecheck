"""The intro shown when a tool starts in a terminal. Copyright (c) 2026 James Stewart (LogicalCapybara).

The capybara is drawn line by line in sunset colors, a gleam of light crosses it, then the title card appears.
On Windows, any key skips to the end. NO_BANNER=1 turns it off, and NO_COLOR=1 keeps it plain.
"""
import os
import shutil
import sys
import time

ART = r'''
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
'''

SUNSET = ((255, 236, 196), (255, 190, 104), (232, 122, 54), (196, 66, 58))      # cap to chin
GOLD, CREAM, DIM = (255, 190, 104), (255, 236, 196), (168, 138, 120)
DRAW, GLEAM, TITLE = 3.4, 0.9, 1.3                                               # seconds
WIDTH = 56


def _blend(stops, at):
    """The color `at` (0 to 1) of the way through a list of colors."""
    at = min(max(at, 0.0), 1.0) * (len(stops) - 1)
    i = min(int(at), len(stops) - 2)
    return tuple(round(a + (b - a) * (at - i)) for a, b in zip(stops[i], stops[i + 1]))


def _ansi_ready():
    """Can this terminal show colors? Older Windows consoles need them switched on first."""
    if os.environ.get("TERM") == "dumb":
        return False
    if os.name != "nt":
        return True
    import ctypes
    from ctypes import wintypes
    kernel = ctypes.WinDLL("kernel32")
    kernel.GetStdHandle.restype = wintypes.HANDLE
    kernel.GetConsoleMode.argtypes = (wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD))
    kernel.SetConsoleMode.argtypes = (wintypes.HANDLE, wintypes.DWORD)
    handle, mode = kernel.GetStdHandle(wintypes.DWORD(-12)), wintypes.DWORD()    # -12 is stderr
    return bool(kernel.GetConsoleMode(handle, ctypes.byref(mode)) and kernel.SetConsoleMode(handle, mode.value | 4))


class _Intro:
    def __init__(self, out, ansi):
        self.out, self.ansi = out, ansi
        self.color = ansi and not os.environ.get("NO_COLOR")
        self.skipped = False

    def paint(self, text, rgb, bold=False):
        if not self.color or not text.strip():
            return text
        return f"\x1b[{'1;' if bold else ''}38;2;{rgb[0]};{rgb[1]};{rgb[2]}m{text}\x1b[0m"

    def write(self, text):
        self.out.write(text)
        self.out.flush()

    def wait(self, seconds):
        """Pause, unless a key was pressed to skip ahead."""
        end = time.perf_counter() + seconds
        while not self.skipped and (left := end - time.perf_counter()) > 0:
            if os.name == "nt":
                import msvcrt
                if msvcrt.kbhit():               # leave the key unread, so typing ahead loses nothing
                    self.skipped = True
            time.sleep(min(left, 0.02))

    def draw(self, lines):
        """Each line sweeps in from the left."""
        pause = DRAW / sum(len(line) // 6 + 1 for line in lines)
        for row, line in enumerate(lines):
            rgb = _blend(SUNSET, row / (len(lines) - 1))
            for i in range(0, len(line), 6):
                self.write(self.paint(line[i:i + 6], rgb))
                self.wait(pause)
            self.write("\n")
            self.wait(pause)

    def gleam(self, lines):
        """A slanted band of light crosses the finished drawing."""
        frames = 26
        for frame in range(frames + 1):
            if self.skipped:
                frame = frames                       # the last frame has no light left on it
            shine = -8 + (WIDTH + len(lines) + 16) * frame / frames
            rows = []
            for row, line in enumerate(lines):
                base, text = _blend(SUNSET, row / (len(lines) - 1)), ""
                for i in range(0, len(line), 2):
                    glow = max(0.0, 1 - abs(i + row - shine) / 6)
                    text += self.paint(line[i:i + 2], _blend((base, (255, 255, 255)), glow))
                rows.append(text)
            self.write(f"\x1b[{len(lines)}A\r" + "\n".join(rows) + "\n")
            if frame == frames:
                break
            self.wait(GLEAM / frames)

    def title(self, tool):
        """A gold rule opens from the middle, then the credits."""
        try:
            "\u2500\u00a9".encode(self.out.encoding or "ascii")
            bar, mark = "\u2500", "\u00a9"
        except (UnicodeEncodeError, LookupError):
            bar, mark = "-", "(c)"
        if self.ansi:
            for half in range(2, WIDTH // 2 + 1, 2):
                self.write("\r" + self.paint((bar * half * 2).center(WIDTH), GOLD))
                self.wait(TITLE * 0.3 / (WIDTH // 4))
        else:
            self.write(bar * WIDTH)
        self.write("\n\n")
        name = "J A M E S   S T E W A R T"
        self.write(" " * ((WIDTH - len(name)) // 2))
        for letter in name:
            self.write(self.paint(letter, CREAM, bold=True))
            self.wait(TITLE * 0.5 / len(name))
        self.write("\n")
        for text, rgb in ((tool, GOLD), ("", DIM), (f"{mark} 2026 James Stewart (LogicalCapybara). All rights reserved.", DIM),
                          ("jamesstewartdev.github.io", DIM)):
            self.write(self.paint(text.center(WIDTH).rstrip(), rgb) + "\n")
            self.wait(TITLE * 0.05)
        self.write("\n" + self.paint(bar * WIDTH, GOLD) + "\n\n")


def show(tool: str) -> None:
    """Play the intro for a person at a terminal. Stay quiet in pipes, in scripts and when NO_BANNER is set."""
    out = sys.stderr
    if out is None or not out.isatty() or os.environ.get("NO_BANNER"):
        return
    ansi, size = _ansi_ready(), shutil.get_terminal_size()
    lines = ["  " + line for line in ART.strip("\n").split("\n")]
    intro = _Intro(out, ansi)
    if ansi:
        intro.write("\x1b[?25l")                     # hide the cursor while drawing
    try:
        intro.write("\n")
        if size.columns > WIDTH:
            intro.draw(lines)
            if intro.color and size.lines > len(lines) + 1:
                intro.gleam(lines)
            intro.write("\n")
        intro.title(tool)
    finally:
        if ansi:
            intro.write("\x1b[0m\x1b[?25h")
