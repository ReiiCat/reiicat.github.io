"""Local browser checks using Chrome DevTools; Python standard library only."""
import base64
import http.server
import json
import os
from pathlib import Path
import socket
import struct
import subprocess
import threading
import time
import urllib.request
import uuid

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / '.reference'
OUT.mkdir(exist_ok=True)
requests = []

class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT / '_site'), **kwargs)
    def translate_path(self, path):
        if path.startswith('/reiicat/'):
            path = path[len('/reiicat'):]
        return super().translate_path(path)
    def log_request(self, code='-', size='-'):
        requests.append((self.path, code))

class CDP:
    def __init__(self, url):
        from urllib.parse import urlsplit
        parsed = urlsplit(url)
        self.sock = socket.create_connection((parsed.hostname, parsed.port), timeout=15)
        key = base64.b64encode(os.urandom(16)).decode()
        request = (f'GET {parsed.path} HTTP/1.1\r\nHost: {parsed.hostname}:{parsed.port}\r\n'
                   f'Upgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n')
        self.sock.sendall(request.encode())
        response = b''
        while b'\r\n\r\n' not in response:
            response += self.sock.recv(1)
        assert b'101' in response.split(b'\r\n')[0], response
        self.id = 0
        self.events = []
    def read(self, n):
        data = b''
        while len(data) < n:
            packet = self.sock.recv(n - len(data))
            if not packet:
                raise ConnectionError('WebSocket closed')
            data += packet
        return data
    def receive(self):
        first, second = self.read(2)
        size = second & 127
        if size == 126:
            size = struct.unpack('!H', self.read(2))[0]
        elif size == 127:
            size = struct.unpack('!Q', self.read(8))[0]
        mask = self.read(4) if second & 128 else None
        data = self.read(size)
        if mask:
            data = bytes(v ^ mask[i % 4] for i, v in enumerate(data))
        return json.loads(data)
    def call(self, method, params=None):
        self.id += 1
        data = json.dumps({'id': self.id, 'method': method, 'params': params or {}}).encode()
        mask = os.urandom(4)
        size = len(data)
        header = bytes([129, 128 | size]) if size < 126 else bytes([129, 254]) + struct.pack('!H', size)
        self.sock.sendall(header + mask + bytes(v ^ mask[i % 4] for i, v in enumerate(data)))
        while True:
            result = self.receive()
            if result.get('id') == self.id:
                if 'error' in result:
                    raise RuntimeError(result['error'])
                return result.get('result', {})
            self.events.append(result)
    def evaluate(self, expression):
        result = self.call('Runtime.evaluate', {'expression': expression, 'returnByValue': True, 'awaitPromise': True})
        if 'exceptionDetails' in result:
            raise RuntimeError(result['exceptionDetails'])
        return result.get('result', {}).get('value')
    def viewport(self, width, height, mobile=False):
        self.call('Emulation.setDeviceMetricsOverride', {'width': width, 'height': height, 'deviceScaleFactor': 1, 'mobile': mobile})
    def wait(self, seconds=.3):
        self.evaluate(f'new Promise(resolve => setTimeout(resolve, {seconds * 1000}))')
    def screenshot(self, name, full=False):
        params = {'format': 'png', 'captureBeyondViewport': full}
        if full:
            content = self.call('Page.getLayoutMetrics')['cssContentSize']
            params['clip'] = {**content, 'scale': 1}
        data = self.call('Page.captureScreenshot', params)['data']
        (OUT / name).write_bytes(base64.b64decode(data))


def main():
    if not (ROOT / '_site/index.html').is_file():
        raise RuntimeError('Run scripts/build.py before browser verification')
    server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    port = server.server_address[1]
    # Chrome gets an isolated profile inside the ignored verification directory.
    profile = OUT / ('family-chrome-' + uuid.uuid4().hex[:8])
    log = open(OUT / 'family-chrome.log', 'w', encoding='utf-8')
    chrome = subprocess.Popen([
        r'C:\Program Files\Google\Chrome\Application\chrome.exe',
        '--headless=new', '--disable-gpu', '--no-first-run', '--no-default-browser-check',
        '--disable-background-networking', '--disable-extensions', '--remote-debugging-port=0',
        '--disable-background-timer-throttling', '--disable-renderer-backgrounding',
        '--user-data-dir=' + str(profile), 'about:blank'
    ], stdout=subprocess.DEVNULL, stderr=log,
        creationflags=subprocess.CREATE_NO_WINDOW)
    cdp = None
    checks = {}
    try:
        devtools_file = profile / 'DevToolsActivePort'
        for _ in range(20):
            try:
                debug_port = int(devtools_file.read_text().splitlines()[0])
                targets = json.load(urllib.request.urlopen(
                    f'http://127.0.0.1:{debug_port}/json', timeout=1))
                break
            except (OSError, ValueError, IndexError):
                if chrome.poll() is not None:
                    raise RuntimeError(f'Chrome exited: {chrome.returncode}; see .reference/family-chrome.log')
                time.sleep(.2)
        else:
            raise RuntimeError(f'Chrome failed to start, exit={chrome.poll()}')
        cdp = CDP(next(t['webSocketDebuggerUrl'] for t in targets if t['type'] == 'page'))
        for domain in ('Runtime', 'Page', 'Log', 'Network'):
            cdp.call(domain + '.enable')
        cdp.call('Emulation.setFocusEmulationEnabled', {'enabled': True})
        cdp.viewport(1440, 1000)
        base = f'http://127.0.0.1:{port}'
        cdp.call('Page.navigate', {'url': base + '/reiicat/'})
        cdp.wait(.6)
        cdp.evaluate('document.fonts.ready.then(() => true)')
        checks['exact_content'] = cdp.evaluate('''
          document.title === 'Reii Cat Family' &&
          document.querySelector('.brand').textContent === 'Reii Cat Family' &&
          document.querySelector('h1').textContent === 'Reii Cat Family' &&
          document.body.innerText.trim().split(/\\n+/).map(s => s.trim()).join('|') ===
            'Reii Cat Family|Reii Cat Family|Buy $REIICAT|Our X' &&
          !document.querySelector('nav, footer, section, dialog')
        ''')
        checks['unconfigured_buttons_have_no_destination'] = cdp.evaluate('''
          [...document.querySelectorAll('[data-link]')].every(a =>
            !a.hasAttribute('href') && a.getAttribute('aria-disabled') === 'true')
        ''')
        checks['local_video_loaded'] = cdp.evaluate('''
          (async () => {
            const v = document.querySelector('video');
            if (v.readyState < 2) await new Promise((resolve, reject) => {
              const timeout = setTimeout(() => reject(new Error('Video load timeout')), 10000);
              v.addEventListener('loadeddata', () => {clearTimeout(timeout); resolve();}, {once:true});
              v.addEventListener('error', () => {clearTimeout(timeout); reject(new Error('Video load error'));}, {once:true});
            });
            await v.play();
            return v.currentSrc.endsWith('/assets/reiicat-loop.mp4') &&
              v.videoWidth === 1280 && v.videoHeight === 512 && v.duration === 8;
          })()
        ''')
        checks['video_attributes'] = cdp.evaluate('''
          (() => { const v = document.querySelector('video'); return (
            v.autoplay && v.muted && v.loop && v.playsInline && !v.controls &&
            v.disablePictureInPicture && v.disableRemotePlayback &&
            getComputedStyle(v).objectFit === 'cover'); })()
        ''')
        checks['poster_loaded'] = cdp.evaluate('''
          new Promise(resolve => { const image = new Image();
            image.onload = () => resolve(image.naturalWidth > 0);
            image.onerror = () => resolve(false);
            image.src = document.querySelector('video').poster; })
        ''')
        checks['original_font_loaded'] = cdp.evaluate("document.fonts.check('700 48px \"Inter Tight\"')")
        checks['button_style'] = cdp.evaluate('''
          [...document.querySelectorAll('.button')].every(a => {
            const s = getComputedStyle(a); return s.backgroundColor === 'rgb(255, 255, 255)' &&
              s.color === 'rgb(0, 0, 0)' && parseFloat(s.borderRadius) >= 100; })
        ''')

        layouts = {}
        for width, height, name in [
            (280, 653, 'small-mobile'), (320, 568, 'mobile-small'),
            (390, 844, 'mobile'), (430, 932, 'mobile-large'),
            (768, 1024, 'tablet'), (1024, 768, 'tablet-landscape'),
            (1440, 1000, 'desktop'), (1920, 1080, 'desktop-large'),
            (2560, 1440, 'desktop-wide'), (667, 375, 'mobile-landscape'),
            (844, 390, 'mobile-landscape-wide'), (1440, 600, 'short-desktop')
        ]:
            cdp.viewport(width, height, width < 800 or height < 450)
            cdp.wait(.1)
            layouts[name] = cdp.evaluate('''
              (() => {
                const title = document.querySelector('h1').getBoundingClientRect();
                const header = document.querySelector('.brand').getBoundingClientRect();
                const actions = document.querySelector('.hero-actions').getBoundingClientRect();
                const rects = [...document.querySelectorAll('.brand, h1, .button')]
                  .map(el => el.getBoundingClientRect());
                window.scrollTo(500, 500);
                return document.documentElement.scrollWidth <= innerWidth &&
                  document.documentElement.scrollHeight <= innerHeight &&
                  document.body.scrollWidth <= innerWidth &&
                  document.body.scrollHeight <= innerHeight && scrollX === 0 && scrollY === 0 &&
                  rects.every(r => r.left >= 0 && r.top >= 0 &&
                    r.right <= innerWidth + 1 && r.bottom <= innerHeight + 1) &&
                  Math.abs((title.left + title.right) / 2 - innerWidth / 2) < 1 &&
                  Math.abs((actions.left + actions.right) / 2 - innerWidth / 2) < 1 &&
                  header.bottom < title.top && actions.top > title.bottom;
              })()
            ''')
            if name in ('mobile', 'tablet', 'desktop', 'mobile-landscape'):
                cdp.screenshot('family-' + name + '.png')
        checks['responsive_layouts_without_scroll_or_clipping'] = layouts

        cdp.viewport(1440, 1000)
        cdp.call('Emulation.setEmulatedMedia', {'features': [
            {'name': 'prefers-reduced-motion', 'value': 'reduce'}]})
        checks['reduced_motion_hover'] = cdp.evaluate('''
          getComputedStyle(document.querySelector('.button')).transitionDuration === '0s'
        ''')
        cdp.call('Emulation.setEmulatedMedia', {'features': []})
        for _ in range(2):
            cdp.call('Input.dispatchKeyEvent', {'type': 'keyDown', 'key': 'Tab',
                     'code': 'Tab', 'windowsVirtualKeyCode': 9})
            cdp.call('Input.dispatchKeyEvent', {'type': 'keyUp', 'key': 'Tab',
                     'code': 'Tab', 'windowsVirtualKeyCode': 9})
        checks['buttons_keyboard_accessible'] = cdp.evaluate("document.activeElement.dataset.link === 'x'")
        cdp.call('Page.navigate', {'url': base + '/'})
        cdp.wait(.3)
        checks['root_path_works'] = cdp.evaluate("document.querySelector('h1').textContent === 'Reii Cat Family'")

        # Test configuration in browser memory only; never write test destinations to config.js.
        script = (ROOT / '_site/script.js').read_text(encoding='utf-8')
        cdp.evaluate('window.REIICAT_CONFIG = { links: {buy:"javascript:void(0)",x:"invalid"} };' + script)
        checks['invalid_links_stay_inactive'] = cdp.evaluate('''
          [...document.querySelectorAll('[data-link]')].every(a => !a.hasAttribute('href'))
        ''')
        cdp.evaluate('window.REIICAT_CONFIG = {links:{buy:"https://github.com/",x:"https://x.com/"}};' + script)
        checks['configured_links_work'] = cdp.evaluate('''
          [...document.querySelectorAll('[data-link]')].every(a => a.protocol === 'https:' &&
            a.target === '_blank' && a.rel.includes('noopener') && !a.hasAttribute('aria-disabled'))
        ''')

        checks['real_video_autoplays_muted'] = cdp.evaluate('''
          (() => { const v = document.querySelector('video'); return !v.paused && v.muted &&
            v.videoWidth === 1280 && v.classList.contains('is-playing') && !v.controls; })()
        ''')
        before = cdp.evaluate("document.querySelector('video').currentTime")
        cdp.wait(.4)
        checks['real_video_time_advances'] = cdp.evaluate("document.querySelector('video').currentTime") != before
        checks['real_video_frames_change'] = cdp.evaluate('''
          (async () => {
            const v = document.querySelector('video');
            const canvas = document.createElement('canvas');
            canvas.width = v.videoWidth; canvas.height = v.videoHeight;
            const ctx = canvas.getContext('2d', {willReadFrequently:true});
            function pixels() {
              ctx.drawImage(v, 0, 0);
              return ctx.getImageData(400, 150, 560, 280).data;
            }
            const first = pixels();
            await new Promise(resolve => setTimeout(resolve, 1500));
            const second = pixels();
            let difference = 0;
            for (let i = 0; i < first.length; i += 4) difference += Math.abs(first[i] - second[i]);
            return difference / (first.length / 4) > .5;
          })()
        ''')
        cdp.evaluate('''
          window.testLooped = false; const v = document.querySelector('video');
          v.addEventListener('timeupdate', () => {
            if (v.currentTime < (window.testLastTime || 0)) window.testLooped = true;
            window.testLastTime = v.currentTime;
          });
        ''')
        # SimpleHTTPRequestHandler has no byte-range seeking; test a full natural loop.
        cdp.wait(8.5)
        checks['real_video_loops'] = cdp.evaluate('window.testLooped === true')
        cdp.evaluate("document.querySelector('video').src = 'data:video/mp4;base64,AAAA'")
        cdp.wait(.3)
        checks['bad_video_keeps_poster'] = cdp.evaluate('''
          !document.querySelector('video').classList.contains('is-playing') &&
          getComputedStyle(document.querySelector('.background')).backgroundImage.includes('reiicat-original.jpg')
        ''')

        checks['runtime_errors'] = [e for e in cdp.events if e.get('method') == 'Runtime.exceptionThrown']
        checks['failed_requests'] = [(p, code) for p, code in requests if isinstance(code, int) and code >= 400]
        checks['requests_only_local'] = all(
            e['params']['request']['url'].startswith((base, 'data:', 'blob:'))
            for e in cdp.events if e.get('method') == 'Network.requestWillBeSent')
        (OUT / 'family-browser-results.json').write_text(json.dumps(checks, indent=2), encoding='utf-8')
        print(json.dumps(checks, indent=2))
        for key, value in checks.items():
            if isinstance(value, bool):
                assert value, f'Browser check failed: {key}'
            elif isinstance(value, dict):
                assert all(value.values()), f'Responsive check failed: {value}'
            elif isinstance(value, list):
                assert not value, f'Browser errors: {key}: {value}'
    finally:
        if cdp:
            cdp.sock.close()
        chrome.terminate()
        chrome.wait(timeout=15)
        log.close()
        server.shutdown()


if __name__ == '__main__':
    main()

