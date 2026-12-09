"""
Records Primora how-to clips on an Android emulator (or phone), with real taps
(Android's "show taps" dots) and a caption band burnt in underneath the screen.

  python mobile/tool/demo_videos/clips.py            # every clip
  python mobile/tool/demo_videos/clips.py estate     # one clip

How it works: adb drives the device (taps found through the accessibility tree,
typing a few characters at a time), `screenrecord` films it, and ffmpeg adds the
captions. Runs against the LOCAL dev server with a throwaway demo landlord;
never point it at production.
"""

import os
import re
import shlex
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
from contextlib import contextmanager
from dataclasses import dataclass, field
from pathlib import Path

ADB = os.environ.get('ADB') or str(Path(os.environ['LOCALAPPDATA']) / 'Android/Sdk/platform-tools/adb.exe')
OUT = Path(os.environ.get('DEMO_OUT') or Path.home() / 'Videos' / 'Primora demos')
APP = 'com.primoraproptech.primora'

# Look: the brand's navy and terracotta.
NAVY, ORANGE = '1C2230', 'C1704A'
SCREEN_W, SCREEN_H, BAND = 1080, 2220, 300


def adb(*args: str, timeout: float = 60) -> str:
    for attempt in range(2):  # a stall (e.g. the PC sleeping for a moment) can time a call out: try once more
        try:
            r = subprocess.run([ADB, *args], capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=timeout)
            return r.stdout
        except subprocess.TimeoutExpired:
            if attempt:
                raise
            time.sleep(2)


def shell(cmd: str, timeout: float = 60) -> str:
    return adb('shell', cmd, timeout=timeout)


# --- Reading the screen ------------------------------------------------------------

@dataclass
class Node:
    text: str
    desc: str
    hint: str
    cls: str
    rid: str
    bounds: tuple
    focused: bool
    checked: bool
    scrollable: bool

    @property
    def center(self):
        x1, y1, x2, y2 = self.bounds
        return (x1 + x2) // 2, (y1 + y2) // 2

    @property
    def label(self) -> str:
        return ' '.join(s for s in (self.text, self.desc, self.hint) if s)


_recording = None  # the Clip being filmed: screen reads are idle time it trims out


def dump() -> list[Node]:
    started = time.monotonic()
    try:
        for _ in range(5):
            nodes = _read_screen()
            # Chrome sometimes hands over an empty page tree: ask again.
            empty_web = any(n.desc == 'Web View' for n in nodes) and not any(n.cls == 'android.webkit.WebView' for n in nodes)
            if nodes and not empty_web:
                return nodes
            time.sleep(0.3)
        return nodes
    finally:
        if _recording:
            _recording.idle(started, time.monotonic())


def _read_screen() -> list[Node]:
    for _ in range(10):  # fails while an app is still starting up
        xml = adb('exec-out', 'uiautomator', 'dump', '/dev/tty')
        xml = xml[xml.find('<?xml'):xml.rfind('>') + 1] if '<?xml' in xml else ''
        if xml:
            break
        time.sleep(1.0)
    else:
        raise RuntimeError('Could not read the screen (uiautomator dump failed)')

    nodes = []
    for e in ET.fromstring(xml).iter('node'):
        b = [int(v) for v in re.findall(r'\d+', e.get('bounds', '[0,0][0,0]'))]
        if b[2] - b[0] <= 0 or b[3] - b[1] <= 0:
            continue
        nodes.append(Node(e.get('text', ''), e.get('content-desc', ''), e.get('hint', ''), e.get('class', ''),
                          e.get('resource-id', ''), tuple(b), e.get('focused') == 'true', e.get('checked') == 'true',
                          e.get('scrollable') == 'true'))
    return nodes


def _matches(node: Node, target) -> bool:
    if callable(target):
        return target(node)
    t = target.lower()
    return any(t == s.lower() or s.lower().startswith(t + '\n') for s in (node.text, node.desc, node.hint) if s)


def find(target, timeout: float = 20, contains: bool = False, nodes=None) -> Node:
    """The first visible element whose text / description / hint is `target` (or contains it)."""
    end = time.monotonic() + timeout
    while True:
        for n in nodes if nodes is not None else dump():
            if _matches(n, target) or (contains and isinstance(target, str) and target.lower() in n.label.lower()):
                return n
        if nodes is not None or time.monotonic() > end:
            raise LookupError(f'Not on screen: {target!r}')
        time.sleep(0.4)


def exists(target, contains: bool = False) -> bool:
    try:
        find(target, contains=contains, nodes=dump())
        return True
    except LookupError:
        return False


# --- Acting ----------------------------------------------------------------------------

def tap(target=None, *, xy=None, contains=False, pause: float = 0.7, timeout: float = 20) -> Node | None:
    node = None
    if xy is None:
        node = find(target, timeout=timeout, contains=contains)
        xy = node.center
    shell(f'input tap {xy[0]} {xy[1]}')
    time.sleep(pause)
    return node


def keyboard_open() -> bool:
    return 'mInputShown=true' in shell('dumpsys input_method | grep mInputShown')


def hide_keyboard():
    if keyboard_open():
        shell('input keyevent KEYCODE_BACK')
        time.sleep(0.6)


def type_text(text: str, chunk: int = 3, pause: float = 0.05):
    """Types like a person: a few characters per adb call."""
    parts = [text[i:i + chunk] for i in range(0, len(text), chunk)]
    for i in range(len(parts) - 1, 0, -1):  # `input text -x` reads as an option: keep a dash off the front
        while parts[i].startswith('-'):
            parts[i - 1] += '-'
            parts[i] = parts[i][1:]
    for part in filter(None, parts):
        shell('input text ' + shlex.quote(part.replace(' ', '%s')))
        time.sleep(pause)


def fill(label, value: str, pause: float = 0.6):
    """Tap a field (found by its label or hint), then type into it."""
    tap(label, pause=0.5)
    type_text(value)
    time.sleep(pause)


def swipe_up(px: int = 700, ms: int = 450):
    x = SCREEN_W // 2
    y = int(SCREEN_H * 0.70)
    shell(f'input swipe {x} {y} {x} {max(200, y - px)} {ms}')
    time.sleep(0.8)


def scroll_to(target, contains=False, tries: int = 8, bottom_margin: int = 0) -> Node:
    """Scrolls down until `target` is on screen (and above the keyboard / bottom margin)."""
    limit = SCREEN_H - 150 - bottom_margin
    for _ in range(tries):
        try:
            n = find(target, contains=contains, nodes=dump())
            if n.bounds[3] <= limit:
                return n
        except LookupError:
            pass
        swipe_up(500)
    raise LookupError(f'Not found after scrolling: {target!r}')


def wait_for(target, timeout: float = 30, contains=False) -> Node:
    return find(target, timeout=timeout, contains=contains)


# --- The Flutter app -------------------------------------------------------------------------

KEYBOARD_TOP = 1250  # screen y above which fields stay visible while the on-screen keyboard is up


def tap_fab(pause: float = 1.2):
    """The round orange "+" button at the bottom right (it has an icon, no text)."""
    def is_fab(n: Node):
        x1, y1, x2, y2 = n.bounds
        return x2 > SCREEN_W - 120 and 1500 < y2 <= 2160 and 120 < x2 - x1 < 600 and 120 < y2 - y1 < 220 and not n.text
    tap(is_fab, pause=pause)


def _visible_bottom(nodes) -> int:
    """Lowest screen y where a tap still lands on the page: above the keyboard or the bottom tab bar."""
    if keyboard_open():
        return KEYBOARD_TOP
    tabs = [n.bounds[1] for n in nodes if 'Tab 1 of' in n.label]
    return min(tabs) if tabs else SCREEN_H - 50


def _bring_into_view(label, contains: bool, tries: int = 5) -> Node:
    """Finds `label`, scrolling the page up until it is fully visible (not under the keyboard or tab bar)."""
    n = None
    for _ in range(tries):
        nodes = dump()
        bottom = _visible_bottom(nodes)
        try:
            n = find(label, contains=contains, nodes=nodes)
            x1, y1, x2, y2 = n.bounds
            if y2 <= bottom - 10 and y2 - y1 >= 60:
                return n
            distance = max(300, y2 - bottom + 250)
        except LookupError:
            distance = 600
        y = min(bottom - 60, 1150)
        shell(f'input swipe 540 {y} 540 {max(250, y - distance)} 500')
        time.sleep(0.9)
    if n is None:
        raise LookupError(f'Not on screen: {label!r}')
    return n


def app_fill(label, value: str, contains: bool = False, pause: float = 0.6):
    """Taps a field of the app's form (scrolling it into view first), then types."""
    n = _bring_into_view(label, contains)
    tap(xy=n.center, pause=0.5)
    if n.text and n.text != n.hint:  # already filled in (e.g. the amount owed): clear it first
        shell('input keyevent KEYCODE_MOVE_END ' + ' '.join(['67'] * (len(n.text) + 2)))
        time.sleep(0.4)
    for attempt in range(3):
        type_text(value)
        time.sleep(0.4)
        field = next((f for f in dump() if f.focused and f.cls.endswith('EditText')), None)
        typed = field.text if field else value
        # (The keyboard may capitalise the first letter; password fields don't expose their text.)
        if typed.replace(' ', '').lower() == value.replace(' ', '').lower() or not typed or typed == field.hint or attempt == 2:
            break
        shell('input keyevent KEYCODE_MOVE_END ' + ' '.join(['67'] * (len(typed) + 2)))  # clear it, then type again
        time.sleep(0.4)
    time.sleep(pause)


def app_tap(label, contains: bool = False, pause: float = 1.0):
    """Taps a button or item, scrolling it into view first."""
    tap(xy=_bring_into_view(label, contains).center, pause=pause)


def choose(field_label, option: str, pause: float = 1.0):
    """Opens a dropdown and picks an option."""
    app_tap(field_label, contains=True, pause=1.0)
    tap(option, pause=pause)


def wait(seconds: float):
    time.sleep(seconds)


# --- Web pages in Chrome --------------------------------------------------------------------

class Web:
    """
    A page open in Chrome on the device. Element positions come from Chrome's
    DevTools (Chrome hides the page from the accessibility tree while a field
    has focus); the taps themselves are real screen taps, so they show.
    """

    WEB_BOTTOM = 2156  # screen y where the page area ends (above the navigation bar)

    def __init__(self, url_part: str, timeout: float = 30):
        import json
        self._json = json
        self._id = 0
        self.ws = None
        self._connect(url_part, timeout)

    def _connect(self, url_part: str = '', timeout: float = 30):
        """Attaches to the Chrome tab whose address contains `url_part` (any page tab when empty)."""
        import json
        import urllib.request
        import websocket  # pip install websocket-client

        if self.ws:
            try:
                self.ws.close()
            except Exception:
                pass
        adb('forward', 'tcp:9222', 'localabstract:chrome_devtools_remote')
        end = time.monotonic() + timeout
        page = None
        while True:
            try:  # Chrome opens its DevTools socket a moment after it starts
                pages = json.load(urllib.request.urlopen('http://127.0.0.1:9222/json', timeout=10))
                page = next((p for p in pages if p.get('type') == 'page' and url_part in p.get('url', '')), None)
            except OSError:
                adb('forward', 'tcp:9222', 'localabstract:chrome_devtools_remote')
            if page or time.monotonic() > end:
                break
            time.sleep(0.5)
        if not page:
            raise LookupError(f'No Chrome tab with {url_part!r}')
        self.ws = websocket.create_connection(page['webSocketDebuggerUrl'], suppress_origin=True, timeout=20)

    def js(self, expression: str):
        """Runs JavaScript in the page. While a page is loading the call can hang: reconnect and retry."""
        for attempt in range(4):
            try:
                return self._evaluate(expression)
            except RuntimeError:
                raise
            except Exception:
                if attempt == 3:
                    raise
                time.sleep(1.5)
                self._connect('', timeout=30)

    def _evaluate(self, expression: str):
        self._id += 1
        self.ws.send(self._json.dumps({'id': self._id, 'method': 'Runtime.evaluate',
                                       'params': {'expression': expression, 'returnByValue': True, 'awaitPromise': True}}))
        while True:
            msg = self._json.loads(self.ws.recv())
            if msg.get('id') == self._id:
                result = msg.get('result', {})
                if 'exceptionDetails' in result:
                    raise RuntimeError(result['exceptionDetails'].get('text', 'JS error'))
                return result.get('result', {}).get('value')

    # Elements are a CSS selector, or "text=Create account" for a visible button / link with that text.
    _FIND = r'''
    (t => {
      const visible = e => { const r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0 && getComputedStyle(e).visibility !== 'hidden'; };
      if (t.startsWith('text=')) {
        const want = t.slice(5).trim().toLowerCase();
        return [...document.querySelectorAll('button, a, label, [role=button]')].find(e => visible(e) && e.innerText.trim().toLowerCase() === want) || null;
      }
      return [...document.querySelectorAll(t)].find(visible) || null;
    })
    '''

    def where(self, target: str, timeout: float = 15) -> tuple:
        """Scrolls `target` into view if needed and returns its centre on the screen."""
        import json
        end = time.monotonic() + timeout
        last = None
        while True:
            r = self.js(f'''(() => {{
                const e = {self._FIND}({json.dumps(target)});
                if (!e) return null;
                let r = e.getBoundingClientRect();
                const vh = visualViewport.height;
                // With the keyboard up, the visible area can sit lower in the page than the layout viewport.
                const ox = visualViewport.offsetLeft, oy = visualViewport.offsetTop;
                if (r.top - oy < 40 || r.bottom - oy > vh - 20) {{ e.scrollIntoView({{block: 'center', behavior: 'smooth'}}); return 'scrolling'; }}
                return {{x: r.left - ox + r.width / 2, y: r.top - oy + r.height / 2, ih: innerHeight, dpr: devicePixelRatio}};
            }})()''')
            if isinstance(r, dict):
                top = self.WEB_BOTTOM - r['ih'] * r['dpr']
                xy = int(r['x'] * r['dpr']), int(top + r['y'] * r['dpr'])
                if xy == last:  # still: not mid-scroll, keyboard not sliding in
                    return xy
                last = xy
                time.sleep(0.35)
                continue
            last = None
            if r == 'scrolling':
                time.sleep(0.9)
                continue
            if time.monotonic() > end:
                raise LookupError(f'Not on the page: {target!r}')
            time.sleep(0.4)

    def tap(self, target: str, pause: float = 0.7):
        tap(xy=self.where(target), pause=pause)

    def fill(self, target: str, value: str, pause: float = 0.5):
        import json
        self.tap(target, pause=0.9)  # Chrome's autofill bar can swallow keys typed straight after focusing
        get = f'({self._FIND})({json.dumps(target)}).value'
        for attempt in range(3):
            type_text(value)
            time.sleep(0.3)
            if (self.js(get) or '').replace(' ', '') == value.replace(' ', ''):
                break
            # Lost keystrokes: clear the field and type it again.
            self.js(f'(e => {{ e.value = ""; e.dispatchEvent(new Event("input", {{bubbles: true}})); }})(({self._FIND})({json.dumps(target)}))')
            time.sleep(0.5)
        time.sleep(pause)

    def wait_for(self, target: str, timeout: float = 30):
        self.where(target, timeout=timeout)

    def url(self) -> str:
        return self.js('location.href')


def open_in_chrome(url: str):
    shell('am force-stop com.android.chrome')
    shell(f'am start -a android.intent.action.VIEW -d {shlex.quote(url)} com.android.chrome')


# --- Device setup ----------------------------------------------------------------------

def prepare_device():
    """Taps shown, clean status bar (10:00, full battery, no notifications), screen on, local server reachable."""
    adb('reverse', 'tcp:8000', 'tcp:8000')
    shell('settings put system show_touches 1')
    shell('settings put secure show_ime_with_hard_keyboard 1')  # the on-screen keyboard shows, as on a real phone
    shell('settings put secure stylus_handwriting_enabled 0')  # Gboard's "Try out your stylus" pop-up eats typing
    shell('svc power stayon true')
    shell('input keyevent KEYCODE_WAKEUP')
    shell('wm dismiss-keyguard')
    shell('settings put global sysui_demo_allowed 1')
    for extra in ('enter', 'clock -e hhmm 1000', 'battery -e level 100 -e plugged false',
                  'network -e wifi show -e level 4 -e fully true', 'network -e mobile hide',
                  'notifications -e visible false'):
        cmd, *rest = extra.split(' ', 1)
        shell(f'am broadcast -a com.android.systemui.demo -e command {cmd} {rest[0] if rest else ""}'.strip())


def launch_app(clear: bool = False):
    shell(f'am force-stop {APP}')
    if clear:
        shell(f'pm clear {APP}')
    shell(f'monkey -p {APP} -c android.intent.category.LAUNCHER 1')


# --- Recording -------------------------------------------------------------------------

@dataclass
class Clip:
    name: str          # file name, e.g. "02-add-an-estate"
    title: str         # small label in the caption band, e.g. "Add an estate"
    captions: list = field(default_factory=list)  # [start, end, text]
    voice: list = field(default_factory=list)     # [start, seconds, mp3]: narration, kept whole (never trimmed)
    idles: list = field(default_factory=list)     # [start, end]: the script reading the screen, trimmed out
    parts: list = field(default_factory=list)     # raw recordings, joined in order (see offscreen())
    proc: subprocess.Popen | None = None
    t0: float = 0.0
    offset: float = 0.0  # length of the parts already recorded
    width: int = SCREEN_W    # the recorded screen (the phone; WebClip sets a desktop size)
    height: int = SCREEN_H
    band: int = BAND         # the caption band under it
    title_size: int = 34
    caption_size: int = 54

    def sleep(self, seconds: float):
        time.sleep(seconds)

    KEEP_IDLE = 0.35  # seconds of each screen read left in, so cuts don't feel abrupt

    def now(self) -> float:
        """Seconds into the finished clip's raw timeline (all parts so far)."""
        return self.offset + time.monotonic() - self.t0

    def idle(self, started: float, ended: float):
        self.idles.append([self.offset + started - self.t0, self.offset + ended - self.t0])

    def _start(self):
        shell('rm -f /sdcard/demo.mp4')
        self.proc = subprocess.Popen([ADB, 'shell', 'screenrecord', '--bit-rate', '12000000', '--time-limit', '180', '/sdcard/demo.mp4'],
                                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.t0 = time.monotonic() + 0.6  # screenrecord's start-up delay
        time.sleep(1.2)

    def _stop(self, keep: bool = True):
        shell('pkill -INT screenrecord')
        self.proc.wait(timeout=30)
        time.sleep(1.5)  # let the file finish
        if not keep:
            return
        OUT.mkdir(parents=True, exist_ok=True)
        raw = OUT / f'{self.name}.raw{len(self.parts)}.mp4'
        adb('pull', '/sdcard/demo.mp4', str(raw), timeout=120)
        length = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(raw)],
                                      capture_output=True, text=True).stdout or 0)
        filmed = time.monotonic() - self.t0
        # screenrecord only writes frames when the screen changes, so a still ending is a little short;
        # far shorter means it stopped early.
        if filmed > 15 and length < filmed * 0.6:
            raise RuntimeError(f'The screen recording stopped early ({length:.0f}s of {filmed:.0f}s): record this clip again.')
        # Hold the last frame for the still moments at the end, so the timeline matches the time filmed.
        hold = max(0.0, filmed - length)
        self.parts.append((raw, hold))
        self.offset += length + hold

    def __enter__(self):
        global _recording
        _recording = self
        self._start()
        return self

    @contextmanager
    def offscreen(self):
        """Stops filming while the block runs (e.g. signing in as someone else); the parts are joined."""
        global _recording
        self.finish_speaking(gap=0.6)
        time.sleep(0.8)
        self._stop()
        _recording = None
        try:
            yield
        finally:
            _recording = self
            self._start()

    def finish_speaking(self, gap: float = 0.25):
        """Waits until the narration so far has been spoken."""
        if self.voice:
            start, seconds, _ = self.voice[-1]
            remaining = start + seconds + gap - self.now()
            if remaining > 0:
                self.sleep(remaining)

    def say(self, text: str, speak: str | None = None):
        """
        Shows `text` in the caption band and speaks it (or `speak`, a fuller
        spoken version), once the previous line has been spoken.
        """
        mp3 = seconds = None
        if NARRATE:
            started = time.monotonic()
            mp3, seconds = voice_line(speak or text)
            self.idle(started, time.monotonic())  # making the audio is not part of the video
        self.finish_speaking()
        now = self.now()
        if self.captions:
            self.captions[-1][1] = now
        self.captions.append([max(0.0, now), None, text])
        if mp3:
            self.voice.append([max(0.0, now), seconds, mp3])

    def __exit__(self, exc_type, exc, tb):
        global _recording
        if not exc_type:
            self.finish_speaking(gap=0.6)
        _recording = None
        time.sleep(1.5)
        self._stop(keep=not exc_type)
        if self.captions and self.captions[-1][1] is None:
            self.captions[-1][1] = self.offset + 1.5  # stays on the frozen last frame
        if exc_type:
            for p, _ in self.parts:
                p.unlink(missing_ok=True)
            return False
        raw = OUT / f'{self.name}.raw.mp4'
        # One steady 30 fps recording: each part's still ending held, then the parts joined in order.
        inputs = sum((['-i', str(p)] for p, _ in self.parts), [])
        joined = ''.join(f'[{i}:v]fps=30,scale={self.width}:{self.height},setsar=1,tpad=stop_mode=clone:stop_duration={hold:.3f}[v{i}];'
                         for i, (_, hold) in enumerate(self.parts))
        joined += ''.join(f'[v{i}]' for i in range(len(self.parts))) + f'concat=n={len(self.parts)}:v=1:a=0[v]'
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', *inputs, '-filter_complex', joined, '-map', '[v]',
                        '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '16', str(raw)], check=True)
        for p, _ in self.parts:
            p.unlink(missing_ok=True)
        render(raw, self, OUT / f'{self.name}.mp4')
        if os.environ.get('DEMO_KEEP_RAW') != '1':
            raw.unlink(missing_ok=True)
        print(f'  saved {OUT / (self.name + ".mp4")}')
        return False


# --- Narration ----------------------------------------------------------------------------

NARRATE = os.environ.get('DEMO_NARRATE', '1') != '0'
VOICE = os.environ.get('DEMO_VOICE', 'en-KE-AsiliaNeural')  # East African English, female (there's no Ugandan voice); `python -m edge_tts --list-voices` lists others
RATE = os.environ.get('DEMO_RATE', '-5%')                     # a touch slower than normal speech


def voice_line(text: str) -> tuple[Path, float]:
    """The spoken line as an mp3 (made once with edge-tts, then cached) and its length in seconds."""
    import hashlib
    cache = OUT / '.voice'
    cache.mkdir(parents=True, exist_ok=True)
    mp3 = cache / (hashlib.sha1(f'{VOICE}|{RATE}|{text}'.encode()).hexdigest()[:16] + '.mp3')
    if not mp3.exists():
        for attempt in range(3):
            r = subprocess.run([sys.executable, '-m', 'edge_tts', '--voice', VOICE, f'--rate={RATE}', '--text', text, '--write-media', str(mp3)],
                               capture_output=True, text=True)
            if r.returncode == 0 and mp3.exists() and mp3.stat().st_size > 1000:
                break
            time.sleep(2)
        else:
            raise RuntimeError(f'Text-to-speech failed: {r.stderr[-300:]}')
    seconds = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(mp3)],
                                   capture_output=True, text=True).stdout)
    return mp3, seconds


# --- Rendering ------------------------------------------------------------------------------

def _ass_time(t: float) -> str:
    t = max(0.0, t)
    return f'{int(t // 3600)}:{int(t % 3600 // 60):02d}:{t % 60:05.2f}'


def _ass_color(hex6: str) -> str:
    return f'&H00{hex6[4:6]}{hex6[2:4]}{hex6[0:2]}'


def _cuts(clip: Clip) -> list:
    """
    Stretches to trim: each screen read, less a short moment, merged where
    they overlap, and never while a line is being spoken (so speech never
    runs over the next action).
    """
    cuts = sorted([a + clip.KEEP_IDLE, b] for a, b in clip.idles if b - a > clip.KEEP_IDLE + 0.05)
    for start, seconds, _ in clip.voice:  # take the narration out of every cut
        s, e = start, start + seconds + 0.2
        kept = []
        for a, b in cuts:
            if b <= s or a >= e:
                kept.append([a, b])
            else:
                if a < s:
                    kept.append([a, s])
                if b > e:
                    kept.append([e, b])
        cuts = kept
    merged = []
    for a, b in sorted(cuts):
        if b - a < 0.05:
            continue
        if merged and a <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], b)
        else:
            merged.append([max(0.0, a), b])
    return merged


def _shift(t: float, cuts: list) -> float:
    """Where moment `t` of the raw recording lands once the cuts are taken out."""
    removed = 0.0
    for a, b in cuts:
        if t >= b:
            removed += b - a
        elif t > a:
            removed += t - a
    return t - removed


def render(raw: Path, clip: Clip, out: Path):
    """
    Constant 30 fps, idle moments trimmed, the screen with a navy caption band
    under it, captions burnt in, and the narration mixed in at each caption.
    """
    cuts = _cuts(clip)
    clip.captions = [[_shift(s, cuts), _shift(e, cuts), text] for s, e, text in clip.captions]
    voice = [[_shift(s, cuts), mp3] for s, _, mp3 in clip.voice]
    W, H, band = clip.width, clip.height, clip.band
    h = H + band
    ass = [
        '[Script Info]', 'ScriptType: v4.00+', f'PlayResX: {W}', f'PlayResY: {h}', 'WrapStyle: 0', '',
        '[V4+ Styles]',
        'Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, '
        'ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding',
        f'Style: Title,Segoe UI,{clip.title_size},{_ass_color(ORANGE)},&H00FFFFFF,&H00000000,&H00000000,1,0,0,0,100,100,3,0,1,0,0,8,60,60,{H + round(band * 0.14)},1',
        f'Style: Caption,Segoe UI,{clip.caption_size},&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,1,0,0,0,100,100,0,0,1,0,0,8,60,60,{H + round(band * 0.35)},1',
        '', '[Events]', 'Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text',
    ]
    last = max((c[1] for c in clip.captions), default=5)
    ass.append(f'Dialogue: 0,{_ass_time(0)},{_ass_time(last + 2)},Title,,0,0,0,,PRIMORA  ·  {clip.title.upper()}')
    for start, end, text in clip.captions:
        ass.append(f'Dialogue: 0,{_ass_time(start)},{_ass_time(end)},Caption,,0,0,0,,{{\\fad(150,0)}}{text}')
    sub = out.with_suffix('.ass')
    sub.write_text('\n'.join(ass) + '\n', encoding='utf-8')

    trim = ''
    if cuts:
        expr = '+'.join(f'between(t,{a:.3f},{b:.3f})' for a, b in cuts)
        trim = f"select='not({expr})',setpts=N/30/TB,"
    video = (f'[0:v]fps=30,{trim}scale={W}:{H},pad={W}:{h}:0:0:color=0x{NAVY},'
             f'tpad=stop_mode=clone:stop_duration=2,subtitles={sub.name}[v]')
    inputs, graph, maps = ['-i', str(raw)], [video], ['-map', '[v]']
    if voice:
        for i, (start, mp3) in enumerate(voice, start=1):
            inputs += ['-i', str(mp3)]
            ms = int(start * 1000)
            graph.append(f'[{i}:a]aresample=48000,adelay={ms}|{ms}[a{i}]')
        labels = ''.join(f'[a{i}]' for i in range(1, len(voice) + 1))
        graph.append(f'{labels}amix=inputs={len(voice)}:normalize=0:dropout_transition=0,apad[a]')
        maps += ['-map', '[a]', '-c:a', 'aac', '-b:a', '128k', '-shortest']
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', *inputs, '-filter_complex', ';'.join(graph), *maps,
                    '-c:v', 'libx264', '-preset', 'medium', '-crf', '20', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', out.name],
                   cwd=out.parent, check=True)
    sub.unlink(missing_ok=True)
