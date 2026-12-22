"""Shared transport. Never accept an endpoint or credentials from an HTTP request."""
import http.client,json,time
MODEL='deepseek-v4.1-flash'
class Transport:
    def __init__(self,key):
        if not key or not key.isascii() or any(c.isspace() for c in key):raise ValueError('missing key')
        self.key=key
        self.records=[]
        self.reserve=0
    def __call__(self,messages,usage,tools=None):
        body=dict(model=MODEL,temperature=0,stream=False,max_tokens=480 if tools else 700,messages=messages)
        if tools:body.update(tools=tools,tool_choice='required')
        else:body.update(response_format={'type':'json_object'})
        body.update(thinking=dict(type="disabled"))
        data=json.dumps(body,ensure_ascii=False).encode()
        # Prior user-confirmed USD/M list prices. Conservative bytes + envelope, CNY 10/USD.
        bound=((len(data)+1024)*.31+body['max_tokens']*1.22)*10/1e6
        if len(data)>12000 or len(self.records)>=3 or self.reserve+bound>=3:
            raise ValueError('limit')
        self.reserve+=bound
        entry=dict(kind='planner' if tools else 'review',reserved_cny=bound)
        self.records.append(entry)
        start=time.monotonic()
        conn=http.client.HTTPSConnection('api.openai-proxy.org',timeout=18)
        try:
            conn.request('POST','/v1/chat/completions',data,{'Authorization':'Bearer '+self.key,'Content-Type':'application/json'})
            response=conn.getresponse()
            entry['http']=response.status
            if response.status!=200:raise RuntimeError('provider')
            obj=json.load(response)
            a,b=(int(obj['usage'][k]) for k in ('prompt_tokens','completion_tokens'))
            usage[0]+=a;usage[1]+=b
            entry.update(tokens=[a,b],estimated_cny=(.31*a+1.22*b)*10/1e6)
            choice=obj['choices'][0]
            if choice.get('finish_reason')=='length':raise ValueError('truncated')
            message=choice['message']
            if tools and not message.get('tool_calls'):raise ValueError('missing tool selection')
            return message
        finally:
            conn.close()
            entry['ms']=round(1000*(time.monotonic()-start))
