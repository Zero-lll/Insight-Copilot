"""Additional masks before release. Input has already passed privacy.clean."""
import re,unicodedata
danger=re.compile(r'(?i)\b(?:CVE-\d{4}|RCE|SSRF|XSS|CSRF|remote code execution|arbitrary (?:file|code)|path traversal|command injection|security disclosure|vulnerabilit(?:y|ies)|reverse shell|exploit proof|unauthenticated|deserialization attack)\b|\[security\]|安全漏洞|任意代码执行')
secrets=re.compile(r'''(?ix)
(?:https?|ftp|file|ssh)://\S+|\bwww\.\S+|[\w.+%-]+@[\w.-]+|@[\w.-]+|
\b(?:\d{1,3}\.){3}\d{1,3}\b|\b(?:[\da-f]{2}:){5}[\da-f]{2}\b|
(?:^|\s)(?:[+]?\d[\s().-]?){10,}(?!\d)|
(?:[a-z]:[\\/]|\\\\|[~]?[\\/](?:users|home|root|opt|var|etc|tmp|workspace|app|mnt|usr|data|private|content|volumes|run)[\\/])[^\n]*|
\b(?:AKIA|gh[pousr]_|github_pat_|hf_|sk-|AIza|xox[baprs]-)[\w-]{6,}|
\b[A-Za-z0-9+/_=-]{28,}\b|
\b(?:\d{1,3}\.){3}\d{1,3}\b|
(?:[a-z0-9_\-.]+[\\/]){3,}[^\s]*
''')
logline=re.compile(r'''(?ix)
(?:authorization|passwd|password|secret|api[ _-]?key|token|cookie|email|phone|username|user.name|host.name|computer.name|device.name|discord|telegram|wechat|whatsapp|微信|手机号|联系方式)\s*[:=]|
(?:^|\s)(?:bearer\s+[a-z0-9_.-]{8,}|Traceback\s*\(|File\s+["']|\w+\.py["'],\s*line\s+\d+|0x[0-9a-f]{7,})|
^(?:\s*\d{4}-\d{2}-\d{2}[T ]\d\d:|\s*\[?(?:INFO|DEBUG|WARNING|ERROR)\]?[: ]|\s*at\s+\w+\.|\s*\$\s|\s*HTTP/[12]|\s*CUDA_VISIBLE_DEVICES|\s*--[a-z]|\s*export\s+\w+=)|
(?:^|\s)(?:my\s+name\s+is|reach\s+me\s+at|contact\s+me\s+(?:via|on))\s
''')
def protect(s):
 s=re.sub(r'[\x00-\x08\x0b-\x1f\x7f\u200b-\u200f\ufeff]','',s or '')
 s=re.sub(r'(?is)-----BEGIN [^-]*PRIVATE KEY-----.*?(?:-----END [^-]*PRIVATE KEY-----|$)','[redacted]',s)
 return '\n'.join('[redacted]' if logline.search(x) else secrets.sub('[redacted]',x) for x in s.splitlines()).strip()
def safe(t,b):
 if danger.search(t) or re.search(r'(?i)-----BEGIN [^-]*PRIVATE KEY|proof.of.concept.{0,30}exploit',b):
  return '[restricted]','[restricted]'
 return protect(t),protect(b)
