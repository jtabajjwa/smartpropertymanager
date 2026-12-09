"""
Desktop (website) how-to clips: the same captions, narration and rendering as
the phone clips (demo.py), but filmed in a desktop browser.

Edge runs headless through Playwright at 1280x640 (1.5x pixel density, so
frames are 1920x960); with the caption band the video is 1920x1080. A mouse
pointer is drawn into the page (moving smoothly, with a ripple on each click),
and frames come from Chrome DevTools' screencast, written at a steady 30 fps.

  pip install playwright      (uses the installed Microsoft Edge: no browser download)
"""

import base64
import subprocess
import threading
import time

import demo
from demo import OUT, Clip

BASE = 'http://127.0.0.1:8000'
VIEW_W, VIEW_H, DPR = 1280, 640, 1.5
FRAME_W, FRAME_H = int(VIEW_W * DPR), int(VIEW_H * DPR)

# The pointer and click ripple, drawn into every page.
CURSOR_JS = r'''
(() => {
  if (window.__demoCursor) return;
  window.__demoCursor = true;
  const add = () => {
    const css = document.createElement('style');  // Edge's own password "eye" duplicates the app's
    css.textContent = 'input::-ms-reveal, input::-ms-clear { display: none !important; }';
    document.documentElement.appendChild(css);
    const c = document.createElement('div');
    c.id = '__demo_cursor';
    c.innerHTML = '<svg width="26" height="26" viewBox="0 0 26 26"><path d="M3 2 L3 21 L8.5 16 L12 24 L15.5 22.5 L12 15 L19.5 15 Z" fill="#1C2230" stroke="white" stroke-width="1.6" stroke-linejoin="round"/></svg>';
    Object.assign(c.style, {position: 'fixed', left: (window.__cx ?? -50) + 'px', top: (window.__cy ?? -50) + 'px', zIndex: 2147483647,
      pointerEvents: 'none', transform: 'translate(-3px,-2px)', filter: 'drop-shadow(0 1px 2px rgba(0,0,0,.35))'});
    document.documentElement.appendChild(c);
    addEventListener('mousemove', e => { window.__cx = e.clientX; window.__cy = e.clientY; c.style.left = e.clientX + 'px'; c.style.top = e.clientY + 'px'; }, true);
    addEventListener('mousedown', e => {
      const r = document.createElement('div');
      Object.assign(r.style, {position: 'fixed', left: e.clientX - 18 + 'px', top: e.clientY - 18 + 'px', width: '36px', height: '36px', borderRadius: '50%',
        background: 'rgba(193,112,74,.35)', border: '2px solid rgba(193,112,74,.9)', zIndex: 2147483646, pointerEvents: 'none',
        transition: 'transform .45s ease-out, opacity .45s ease-out', transform: 'scale(.4)', opacity: '1'});
      document.documentElement.appendChild(r);
      requestAnimationFrame(() => { r.style.transform = 'scale(1.4)'; r.style.opacity = '0'; });
      setTimeout(() => r.remove(), 600);
    }, true);
  };
  if (document.documentElement) add(); else addEventListener('DOMContentLoaded', add);
})();
'''


class Browser:
    """One headless Edge window (a fresh profile: nobody signed in)."""

    def __init__(self):
        from playwright.sync_api import sync_playwright
        self._pw = sync_playwright().start()
        self.browser = self._pw.chromium.launch(channel='msedge', headless=True, args=['--hide-scrollbars', '--force-color-profile=srgb'])
        self.new_context()

    def new_context(self):
        """A fresh browser profile (e.g. to switch from the landlord to the tenant)."""
        if getattr(self, 'context', None):
            self.context.close()
        self.context = self.browser.new_context(viewport={'width': VIEW_W, 'height': VIEW_H}, device_scale_factor=DPR,
                                                locale='en-GB', timezone_id='Africa/Kampala', base_url=BASE)
        self.context.add_init_script(CURSOR_JS)
        self.page = self.context.new_page()
        self.mouse = [VIEW_W * 0.6, VIEW_H * 0.55]
        return self.page

    def close(self):
        self.context.close()
        self.browser.close()
        self._pw.stop()

    # --- Acting like a person ------------------------------------------------------------------

    def wait(self, seconds: float):
        """Waits while letting the browser deliver frames (a plain sleep would freeze the recording)."""
        self.page.wait_for_timeout(int(seconds * 1000))

    def goto(self, path: str):
        self.page.goto(path, wait_until='networkidle')
        self.show_pointer()

    def show_pointer(self):
        x, y = self.mouse
        self.page.mouse.move(x, y)

    def locate(self, target):
        """A Playwright locator: a CSS selector, "text=…", "role=button[name='…']" or a locator itself."""
        return self.page.locator(target).first if isinstance(target, str) else target

    def into_view(self, target):
        loc = self.locate(target)
        loc.wait_for(state='visible', timeout=30000)
        box = loc.bounding_box()
        # Off screen, or covered (e.g. by the sidebar's pinned profile panel): scroll it to the middle.
        covered = loc.evaluate('''e => { const r = e.getBoundingClientRect();
            const hit = document.elementFromPoint(r.left + Math.min(r.width / 2, 140), r.top + r.height / 2);
            return !hit || !(e === hit || e.contains(hit) || hit.contains(e)); }''')
        if not box or box['y'] < 70 or box['y'] + box['height'] > VIEW_H - 30 or covered:
            loc.evaluate("e => e.scrollIntoView({block: 'center', behavior: 'smooth'})")
            self.wait(0.9)
        return loc

    def move_to(self, target, pause: float = 0.25):
        loc = self.into_view(target)
        box = loc.bounding_box()
        x, y = box['x'] + min(box['width'] / 2, 140), box['y'] + box['height'] / 2
        distance = ((x - self.mouse[0]) ** 2 + (y - self.mouse[1]) ** 2) ** 0.5
        self.page.mouse.move(x, y, steps=max(8, min(40, int(distance / 18))))
        self.mouse = [x, y]
        self.wait(pause)
        return loc

    def click(self, target, pause: float = 0.8):
        self.move_to(target, pause=0.2)
        self.page.mouse.down()
        self.wait(0.08)
        self.page.mouse.up()
        self.wait(pause)

    def fill(self, target, text: str, pause: float = 0.4):
        self.click(target, pause=0.25)
        loc = self.locate(target)
        if loc.input_value():
            self.page.keyboard.press('Control+A')
            self.page.keyboard.press('Backspace')
        self.page.keyboard.type(text, delay=55)
        self.wait(pause)

    def choose(self, target, label: str, pause: float = 0.6):
        """A <select>: point at it and pick the option (the browser's own drop-down isn't filmed)."""
        self.move_to(target, pause=0.2)
        self.locate(target).select_option(label=label)
        self.wait(pause)

    def tick(self, target, pause: float = 0.6):
        self.click(target, pause=pause)


class WebClip(Clip):
    """A Clip filmed from the browser instead of the phone."""

    def __init__(self, name: str, title: str, browser: Browser):
        super().__init__(name, title)
        self.b = browser
        self.width, self.height, self.band = FRAME_W, FRAME_H, 120
        self.title_size, self.caption_size = 26, 44
        self._latest = None
        self._writing = False

    def sleep(self, seconds: float):
        self.b.wait(seconds)

    def _on_frame(self, params):
        self._latest = base64.b64decode(params['data'])
        try:
            self._cdp.send('Page.screencastFrameAck', {'sessionId': params['sessionId']})
        except Exception:
            pass

    def _writer(self, ffmpeg):
        frame = 1 / 30
        n = 0
        while self._writing:
            target = self.t0 + n * frame
            delay = target - time.monotonic()
            if delay > 0:
                time.sleep(delay)
            if self._latest:
                try:
                    ffmpeg.stdin.write(self._latest)
                except (BrokenPipeError, OSError):
                    return
            n += 1

    def _start(self):
        OUT.mkdir(parents=True, exist_ok=True)
        self._raw = OUT / f'{self.name}.raw{len(self.parts)}.mp4'
        self._latest = self.b.page.screenshot(type='jpeg', quality=90)  # until the first screencast frame
        self._cdp = self.b.context.new_cdp_session(self.b.page)
        self._cdp.on('Page.screencastFrame', self._on_frame)
        self._cdp.send('Page.startScreencast', {'format': 'jpeg', 'quality': 90, 'maxWidth': FRAME_W, 'maxHeight': FRAME_H, 'everyNthFrame': 1})
        self._ffmpeg = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'image2pipe', '-framerate', '30', '-c:v', 'mjpeg', '-i', '-',
                                         '-vf', f'scale={FRAME_W}:{FRAME_H},format=yuv420p', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '16', str(self._raw)],
                                        stdin=subprocess.PIPE)
        self.t0 = time.monotonic()
        self._writing = True
        self._thread = threading.Thread(target=self._writer, args=(self._ffmpeg,), daemon=True)
        self._thread.start()
        self.b.wait(0.6)

    def _stop(self, keep: bool = True):
        filmed = time.monotonic() - self.t0
        self._writing = False
        self._thread.join(timeout=5)
        try:
            self._cdp.send('Page.stopScreencast')
            self._cdp.detach()
        except Exception:
            pass
        self._ffmpeg.stdin.close()
        self._ffmpeg.wait(timeout=120)
        if not keep:
            self._raw.unlink(missing_ok=True)
            return
        self.parts.append((self._raw, 0.0))
        self.offset += filmed

    def __enter__(self):
        demo._recording = self
        self._start()
        return self
