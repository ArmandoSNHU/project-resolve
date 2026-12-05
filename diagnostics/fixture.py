"""Private bounded HTTP fault target. Control is local exec only, never an HTTP route."""
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
import argparse,json,os,tempfile,threading,time

MODES=('healthy','unavailable','redirect','malformed','slow')
MODE_FILE=Path('/tmp/resolve-diagnostic-mode')

def mode():
 if not MODE_FILE.exists():return 'healthy'
 if MODE_FILE.is_symlink() or MODE_FILE.stat().st_size>32:return 'unavailable'
 try:value=MODE_FILE.read_text(encoding='ascii').strip()
 except (OSError,UnicodeError):return 'unavailable'
 return value if value in MODES else 'unavailable'

def set_mode(value):
 if value not in MODES:raise ValueError('Unknown mode')
 if MODE_FILE.is_symlink():raise ValueError('Linked mode refused')
 descriptor,path=tempfile.mkstemp(prefix='resolve-mode-',dir=MODE_FILE.parent)
 try:
  with os.fdopen(descriptor,'w',encoding='ascii') as output:output.write(value)
  os.replace(path,MODE_FILE)
 finally:
  if os.path.exists(path):os.unlink(path)

class Server(ThreadingHTTPServer):
 daemon_threads=True
 def __init__(self,*args,**kwargs):self.slots=threading.BoundedSemaphore(4);super().__init__(*args,**kwargs)
 def process_request(self,request,address):
  if not self.slots.acquire(blocking=False):self.shutdown_request(request);return
  try:super().process_request(request,address)
  except Exception:self.slots.release();raise
 def process_request_thread(self,request,address):
  try:super().process_request_thread(request,address)
  finally:self.slots.release()
 def handle_error(self,request,address):pass

class Handler(BaseHTTPRequestHandler):
 def setup(self):super().setup();self.connection.settimeout(3)
 def log_message(self,*args):pass
 def do_GET(self):
  selected='healthy' if self.path=='/health/live' else mode()
  if self.path not in ('/','/health/live'):self.send_error(404);return
  if selected=='slow':time.sleep(4)
  if selected=='malformed':self.connection.sendall(b'INVALID STATUS\r\n\r\n');self.close_connection=True;return
  status={'unavailable':503,'redirect':302}.get(selected,200)
  self.send_response(status)
  if selected=='redirect':self.send_header('Location','http://diagnostic-target:8091/')
  self.send_header('Content-Length','0');self.send_header('Cache-Control','no-store');self.end_headers()

def main():
 parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('action',choices=['serve','mode','status']);parser.add_argument('--mode',choices=MODES);args=parser.parse_args()
 if args.action=='serve':Server(('0.0.0.0',8091),Handler).serve_forever()
 elif args.action=='mode':set_mode(args.mode);print(json.dumps({'mode':mode()}))
 else:print(json.dumps({'mode':mode()}))

if __name__=='__main__':main()
