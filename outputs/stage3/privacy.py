import re
def clean(t):
 t=(t or '').replace('\r','')
 t=re.sub(r'(?is)<!--.*?-->|<details.*?</details>|\x60\x60\x60.*?(?:\x60\x60\x60|$)|<img[^>]*>|!\[[^\]]*\]\([^)]*\)',' ',t)
 t=re.split(r'(?im)^#{1,5}\s*(?:.*(?:logs?|traceback|console output|system info|debug info|config file|environment variables|stack trace)|sysinfo)\s*:?\s*$|^Traceback \(most recent',t)[0]
 t=re.sub(r'(?im)^.*(?:\b(?:token|password|secret|authorization|api[_ -]?key)\b\s*[:=]|\bFile ["\x27]|^\s*at \w+\.|^\s*\[?\d{2}:\d{2}:\d{2}|^\s*(?:name|email|discord|contact|username|phone)\s*:|^\s*[-*]\s*\[[ x]\]).*$', ' ',t)
 t=re.sub(r'(?i)https?://\S+|www\.\S+|[\w.+-]+@[\w.-]+|@[\w.-]+|\b(?:\d{1,3}\.){3}\d{1,3}\b|(?:\+?\d[ -]?){10,}|[a-zA-Z0-9_+/=-]{32,}|\b(?:hf_|ghp_|sk-)[\w-]+','[隐去]',t)
 t=re.sub(r'(?im)(?:[A-Z]:[\\/]|\\\\|~?/home/|/Users/|/root/|/mnt/|/opt/|/var/|/tmp/|/usr/|/workspace/|/content/|/app/|/data/|/Volumes/|\.\.?[\\/])[^\n]*','[路径]',t)
 t=re.sub(r'(?im)^.{500,}$|^\s*(?:_No response_|No response|None|N/A|null)\s*$', ' ',t)
 t=re.sub(r'(?im)^.*(?:pip install|packages/|site-packages|Downloading:|node_modules|[a-z0-9]+\.py[:,] line|[0-9]+%\||^\s*(?:Requirement already|venv |Collecting |Using cached |Installing |Downloading |error: subprocess|INFO:|DEBUG:|WARNING:|[a-f0-9]{8}:|Python 3\.))[^\n]*',' ',t)
 t=re.sub(r'(?i)(?:[\\/][\w.\-]+){3,}|\b[0-9a-f]{8}-[0-9a-f-]{27,}|\b[\w-]+\.(?:local|corp|internal)\b|(?:\+\d{1,3} )?\(?\d{3}\)?[ .-]\d{3}[ .-]\d{4}\b','[隐去]',t)
 t=re.sub(r'\n\s*\n','\n',t).strip()
 return t if len(t)<=12000 else t[:12000]+' [截断]'

