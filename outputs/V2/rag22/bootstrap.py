"""Explicit public model download for development machines without bundled files."""
from pathlib import Path
import os,hashlib,urllib.request,tempfile,sys
from . import HOME,MODEL,WEIGHTS,TOKENS
def download(name,sha):
    dest=HOME/Path(name).name
    HOME.mkdir(exist_ok=True,parents=True)
    if dest.exists():
        with dest.open('rb') as f:
            if hashlib.file_digest(f,'sha256').hexdigest()==sha:return
        raise ValueError('Existing local model checksum mismatch. No files changed.')
    repo,rev=MODEL.split('@')
    url='https://huggingface.co/'+repo+'/resolve/'+rev+'/'+name
    with tempfile.NamedTemporaryFile(dir=HOME,delete=False) as f:
        tmp=Path(f.name)
        with urllib.request.urlopen(url,timeout=90) as r:
            while block:=r.read(1024*1024):f.write(block)
    with tmp.open('rb') as f:
        if hashlib.file_digest(f,'sha256').hexdigest()!=sha:raise ValueError('Downloaded model SHA mismatch.')
    tmp.replace(dest)
if __name__=='__main__':
    download('tokenizer.json',TOKENS)
    download('onnx/model_quantized.onnx',WEIGHTS)

