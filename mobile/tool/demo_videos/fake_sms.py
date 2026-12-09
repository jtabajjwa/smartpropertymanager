"""
A stand-in for the SMS provider while recording, so no real text is sent.

Start the local Laravel server with SMS switched on but pointed here:

  MARZ_SMS_ENABLED=true MARZ_SMS_BASE_URL=http://127.0.0.1:9911 MARZ_SMS_API_KEY=demo MARZ_SMS_API_SECRET=demo php artisan serve ...

Every "sent" SMS is appended to sms.jsonl in the videos folder (clips.py reads
tenant sign-in codes from it). Listens on this computer only.
"""

import json
import os
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

OUT = Path(os.environ.get('DEMO_OUT') or Path.home() / 'Videos' / 'Primora demos')
LOG = OUT / '.sms.jsonl'
PORT = int(os.environ.get('FAKE_SMS_PORT', '9911'))


class Handler(BaseHTTPRequestHandler):
    def _reply(self, body: dict, status: int = 200):
        data = json.dumps(body).encode()
        self.send_response(status)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self):
        length = int(self.headers.get('Content-Length') or 0)
        raw = self.rfile.read(length).decode('utf-8', 'replace')
        try:
            payload = json.loads(raw)
        except ValueError:
            payload = {'raw': raw}
        if self.path.rstrip('/').endswith('/sms/send'):
            OUT.mkdir(parents=True, exist_ok=True)
            with LOG.open('a', encoding='utf-8') as f:
                f.write(json.dumps({'at': time.time(), 'to': payload.get('recipient'), 'message': payload.get('message')}) + '\n')
            return self._reply({'status': 'success', 'message': 'Simulated: not sent'})
        self._reply({'status': 'error', 'message': 'Unknown endpoint'}, 404)

    def do_GET(self):
        if self.path.rstrip('/').endswith('/account/balance'):
            return self._reply({'status': 'success', 'data': {'balance': 100000}})
        self._reply({'status': 'error', 'message': 'Unknown endpoint'}, 404)

    def log_message(self, *args):
        pass


if __name__ == '__main__':
    print(f'Fake SMS provider on http://127.0.0.1:{PORT} (writing to {LOG})', flush=True)
    ThreadingHTTPServer(('127.0.0.1', PORT), Handler).serve_forever()
