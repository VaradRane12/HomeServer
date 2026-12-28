import json,os,urllib.request
env=dict(l.strip().split("=",1) for l in open(os.path.expanduser("~/stacks/media/.env")) if "=" in l)
def call(m,p,b=None,t=None):
    r=urllib.request.Request("http://127.0.0.1:8096"+p,method=m,headers={"Content-Type":"application/json","Authorization":'MediaBrowser Client="setup", Device="setup", DeviceId="setup", Version="1.0"'+(f', Token="{t}"' if t else "")},data=None if b is None else json.dumps(b).encode())
    x=urllib.request.urlopen(r,timeout=30).read(); return json.loads(x) if x else None
t=call("POST","/Users/AuthenticateByName",{"Username":env["ADMIN_USER"],"Pw":env["ADMIN_PASSWORD"]})["AccessToken"]
n=0
for s in call("GET","/Sessions?activeWithinSeconds=600",t=t):
    i=s.get("NowPlayingItem")
    if i: n+=1; print(s["UserName"],s["Client"],i["Name"],s["PlayState"].get("PositionTicks",0)//10**7,"of",i["RunTimeTicks"]//10**7,"s paused",s["PlayState"]["IsPaused"])
print("watching:",n); call("POST","/Sessions/Logout",t=t)
