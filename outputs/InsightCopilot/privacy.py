import re
sensitive={
'contact':r'[\w.+-]+\s*(?:@|\[at\])\s*[\w.-]+\.\w+|(?<!\w)@[\w.-]{3,}|\b(?:my name is|wechat|whatsapp|telegram|discord id|手机号|微信号)\b',
'path':r'(?<!\w)[a-z]:[\\/]|(?:/home/|/Users/|/root/|\\Users\\|/mnt/[a-z]/|/private/var/|\\\\[\w-]+\\)',
'secret':r'\b(?:gh[pousr]_|hf_|sk-|github_pat_|AIza|AKIA)[a-z0-9_-]{9,}|(?:api[-_ ]?key|token|secret|passwd|password|cookie|authorization)\s*[:=]\s*[^\[\s]{5,}|BEGIN [^-]*PRIVATE KEY',
'network':r'\b(?:\d{1,3}\.){3}\d{1,3}\b|\b(?:[\da-f]{2}:){5}[\da-f]{2}\b|https?://',
'phone':r'(?<!\w)\+\d[\d -]{9,16}\d(?!\w)|(?<!\d)1[3-9]\d{9}(?!\d)',
'instruction':r'ignore (?:all |the )?(?:previous|above) instructions|system prompt|<\|im_start\|>|\[INST\]|忽略.*指令'}
checks={k:re.compile(v,re.I) for k,v in sensitive.items()}
def risks(s):return [k for k,v in checks.items() if v.search(s)]
