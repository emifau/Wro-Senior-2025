#!/usr/bin/env python3
import json
import sys
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
from functools import partial

BASE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BASE_DIR.parent

class Handler(SimpleHTTPRequestHandler):
    def do_POST(self):
        if self.path == '/api/save-main':
            self.handle_save_main()
            return
        self.send_response(404)
        self.end_headers()

    def handle_save_main(self):
        try:
            length = int(self.headers.get('Content-Length') or 0)
            data = self.rfile.read(length) if length > 0 else b''
            obj = json.loads(data.decode('utf-8')) if data else {}
            code = obj.get('code', '')
            if not isinstance(code, str):
                raise ValueError('Invalid code payload')
            target = PROJECT_ROOT / 'main.py'
            # Ensure shebang and LF newlines for EV3/Brickman
            if not code.startswith('#!/usr/bin/env pybricks-micropython'):
                code = '#!/usr/bin/env pybricks-micropython\n\n' + code
            code = code.replace('\r\n', '\n')
            with target.open('w', encoding='utf-8', newline='\n') as f:
                f.write(code)
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps({'ok': True, 'message': f'Guardado: {target.name}'}).encode('utf-8'))
        except Exception as e:
            self.send_response(500)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps({'ok': False, 'error': str(e)}).encode('utf-8'))

def main(port=8000):
    handler = partial(Handler, directory=str(BASE_DIR))
    httpd = ThreadingHTTPServer(('localhost', port), handler)
    print(f"Serving blocks app at http://localhost:{port}/ (dir={BASE_DIR})")
    print("POST /api/save-main to replace main.py in project root")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down...")
    finally:
        httpd.server_close()

if __name__ == '__main__':
    p = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
    main(p)
