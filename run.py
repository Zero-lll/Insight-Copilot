"""Run the full local research service. No private inputs required."""
import argparse,sys,os,runpy
from pathlib import Path

ROOT=Path(__file__).resolve().parent
APP=ROOT/'outputs/V2'
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--local',action='store_true',help='Disable model API calls')
    parser.add_argument('--fts-only',action='store_true',help='Skip local embedding setup')
    parser.add_argument('--prepare',action='store_true',help='Initialize and verify the library, then exit')
    parser.add_argument('--fetch',action='store_true',help='Fetch the linked public issues locally before starting')
    parser.add_argument('--port',type=int,default=8640)
    args=parser.parse_args()
    if not 1024<=args.port<=65535:parser.error('Invalid port')
    os.environ['IC_PORT']=str(args.port)
    sys.path.insert(0,str(APP))
    import sources21
    version=sources21.init().stem
    if args.fetch:
        from sources21.restore import hydrate
        hydrate()
        version=sources21.dbpath().stem
    print('Research library:',version, sum(s['count'] for s in sources21.catalog()['sources']),flush=True)
    if not args.local:
        import gateway
        if not gateway.ready():parser.error('Set CLOSEAI_API_KEY in .env or use --local')
    if not args.fts_only:
        print('Checking local embedding model and index...',flush=True)
        try:
            runpy.run_module('rag22.bootstrap',run_name='__main__')
            from rag22 import ensure
            print('Indexed:',ensure(version)['indexed'],flush=True)
        except Exception as exc:
            print('Embedding setup failed:',type(exc).__name__,file=sys.stderr)
            if args.prepare:raise
            print('Using FTS5 only. Retry with --prepare after checking the network and dependencies.')
            args.fts_only=True
    if args.fts_only:os.environ['IC_FTS_ONLY']='1'
    if not args.prepare:
        runpy.run_path(str(APP/'server/main.py'))['run']('local' if args.local else 'live')
if __name__=='__main__':
    try:main()
    except KeyboardInterrupt:pass
