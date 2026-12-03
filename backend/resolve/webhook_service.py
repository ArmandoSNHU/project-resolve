"""Private worker entrypoint; no-send unless --run is explicitly supplied."""
import argparse,json,time
from pathlib import Path
from .webhook_config import load_config
from .delivery_store import DeliveryStore,ReceiptStore
from .webhook_transport import run_once
from .receiver import create_receiver

HEARTBEAT=Path('/tmp/resolve-worker-health.json')

def receiver_app():
 url,keys=load_config(role='receiver')
 return create_receiver(store=ReceiptStore(url),keys=keys)

def main(argv=None):
 parser=argparse.ArgumentParser(description=__doc__)
 parser.add_argument('--run',action='store_true');parser.add_argument('--once',action='store_true');parser.add_argument('--health',action='store_true')
 args=parser.parse_args(argv)
 if not args.run and not args.health:
  print(json.dumps(run_once(None,{})));return 0
 try:
  url,keys=load_config(role='worker');store=DeliveryStore(url)
  if args.health:
   state=json.loads(HEARTBEAT.read_text())
   if state['healthy'] is not True or not 0<=time.time()-state['at']<=15:return 1
   if any(tenant not in keys for tenant in store.enabled_tenants()):return 1
   return 0
  if args.once:
   print(json.dumps(run_once(store,keys,run=True)));return 0
  while True:
   healthy=True
   try:
    result=run_once(store,keys,run=True)
    if result.get('attempted'):print(json.dumps(result),flush=True)
   except Exception:
    healthy=False;print(json.dumps({'worker_error':True,'details_withheld':True}),flush=True)
   HEARTBEAT.write_text(json.dumps({'healthy':healthy,'at':time.time()}))
   time.sleep(1)
 except Exception:
  print('Webhook worker unavailable; details withheld.');return 1

if __name__=='__main__':raise SystemExit(main())
