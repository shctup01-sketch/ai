import json,os
D=os.path.dirname(os.path.abspath(__file__))
d=json.load(open(os.path.join(D,'data.json')))
s=json.dumps(d,ensure_ascii=False,separators=(',',':')).replace('</','<\\/')
t=open(os.path.join(D,'template.html')).read().replace('__DATA__',s)
open(os.path.join(D,'index.html'),'w').write(t)
print(len(t.encode()))
