"""Run the full local research service. No private inputs required."""
import argparse,sys,os,runpy
from pathlib import Path

ROOT=Path(__file__).resolve().parent
APP=ROOT/'outputs/V2'
def preflight(args,parser):
    import socket,sqlite3,tempfile
    from importlib.util import find_spec
    if sys.version_info<(3,11):parser.error('请使用 Python 3.13，当前版本低于 3.11。')
    try:
        with sqlite3.connect(':memory:') as db:
            db.execute('create virtual table probe using fts5(content)')
            db.execute("select json_valid('[]')")
        db.close()
    except sqlite3.Error:parser.error('SQLite 缺少 FTS5 或 JSON 支持，请使用标准 Python 3.13。')
    try:
        directory=APP/'runtime'
        directory.mkdir(exist_ok=True)
        with tempfile.TemporaryFile(dir=directory):pass
    except OSError:parser.error('runtime 目录不可写，请将项目解压至你有写入权限的文件夹。')
    if not args.prepare:
        try:
            with socket.socket() as sock:sock.bind(('127.0.0.1',args.port))
        except OSError:parser.error(f'端口 {args.port} 无法使用，请加 --port 并指定空闲端口。')
    if not args.local:
        if not all(find_spec(x) for x in ('openai','dotenv')):
            parser.error('缺少模型依赖，请执行 python -m pip install -r requirements.txt，或使用 --local --fts-only。')
        import gateway
        if not gateway.ready():parser.error('请在项目根目录 .env 中配置 CLOSEAI_API_KEY 并保持默认网关，或使用 --local。')
    if not args.fts_only:
        missing=[m for m in ('numpy','faiss','onnxruntime','psutil','tokenizers') if not find_spec(m)]
        if missing:parser.error('缺少向量依赖 '+', '.join(missing)+'。请安装 requirements.txt 或使用 --fts-only。')
    print('本机检查通过。未测试外部连接、密钥有效性或模型额度。')

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--local',action='store_true',help='Disable model API calls')
    parser.add_argument('--fts-only',action='store_true',help='Skip local embedding setup')
    parser.add_argument('--prepare',action='store_true',help='Initialize and verify the library, then exit')
    parser.add_argument('--fetch',action='store_true',help='Fetch the linked public issues locally before starting')
    parser.add_argument('--port',type=int,default=8640)
    parser.add_argument('--check',action='store_true',help='Check local setup without downloading or calling a model')
    args=parser.parse_args()
    if not 1024<=args.port<=65535:parser.error('Invalid port')
    os.environ['IC_PORT']=str(args.port)
    sys.path.insert(0,str(APP))
    preflight(args,parser)
    if args.check:return
    import sources21
    version=sources21.init().stem
    if args.fetch:
        from sources21.restore import hydrate
        hydrate()
        version=sources21.dbpath().stem
    print('Research library:',version, sum(s['count'] for s in sources21.catalog()['sources']),flush=True)
    if not args.fts_only:
        print('Checking local embedding model and index...',flush=True)
        try:
            runpy.run_module('rag22.bootstrap',run_name='__main__')
            from rag22 import ensure
            print('Indexed:',ensure(version)['indexed'],flush=True)
        except Exception as exc:
            print('Embedding setup failed:',type(exc).__name__,file=sys.stderr)
            if args.prepare:parser.error("检查下载网络、磁盘空间和模型校验值。也可使用 --fts-only。")
            print('Using FTS5 only. Retry with --prepare after checking the network and dependencies.')
            args.fts_only=True
    if args.fts_only:os.environ['IC_FTS_ONLY']='1'
    if not args.prepare:
        runpy.run_path(str(APP/'server/main.py'))['run']('local' if args.local else 'live')
if __name__=='__main__':
    try:main()
    except KeyboardInterrupt:pass
