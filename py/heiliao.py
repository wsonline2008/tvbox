# 黑料热榜中文 —— 读 JSON + 播放时实时抓详情取链(签名短命,含AES加密页解密);封面原链+UA后缀;无推荐,主分类前2+中文筛选
import json,sys,re,urllib.request,urllib.parse,ssl,base64,hashlib
sys.path.append("..")
from base.spider import Spider as BaseSpider
BASES=["https://down.nigx.cn/raw.githubusercontent.com/wsonline2008/tvbox/refs/heads/master/","https://cdn.jsdelivr.net/gh/wsonline2008/tvbox@master/","https://raw.githubusercontent.com/wsonline2008/tvbox/master/"]
UA="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124 Safari/537.36"
class Spider(BaseSpider):
    _data=None
    def getName(self): return "黑料热榜中文"
    def init(self,extend=""): pass
    def _load(self):
        if Spider._data: return Spider._data
        for b in BASES:
            try:
                r=self.fetch(b+"py/heiliao/data.json"); Spider._data=json.loads(r.text); return Spider._data
            except Exception: continue
        return {"categories":[],"items":[]}
    def homeContent(self,filter):
        d=self._load(); cats=d["categories"] or [{"id":"all","name":"全部"}]
        main=[{"id":c["id"],"name":c["name"],"type_id":c["id"],"type_name":c["name"]} for c in cats[:2]]
        filters={c["id"]:[{"key":"cat","name":"分类","value":[{"n":"全部","v":""}]+[{"n":c2["name"],"v":c2["id"]} for c2 in cats]}] for c in cats[:2]}
        first=self.categoryContent(cats[0]["id"],"1",filter,{})
        return {"class":main,"filters":filters,"list":first["list"]}
    def homeVideoContent(self): return self.categoryContent(self._load()["categories"][0]["id"],"1",False,{})
    def categoryContent(self,tid,pg,filter,extend):
        d=self._load(); want=(extend or {}).get("cat") or tid
        items=[i for i in d["items"] if want in ("","all") or i.get("cat_id")==want]
        return {"list":items,"page":1,"pagecount":1,"limit":len(items),"total":len(items)}
    def detailContent(self,ids):
        for i in self._load()["items"]:
            if str(i["vod_id"])==str(ids[0]):
                v=dict(i); v["vod_play_from"]="黑料热榜中文"; return {"list":[v]}
        return {"list":[]}
    def searchContent(self,key,quick,pg="1"):
        return {"list":[i for i in self._load()["items"] if key in i.get("vod_name","")],"page":1}
    def _dec(self,t):
        try:
            from Crypto.Cipher import AES
            if "errormessage" in t:
                ct=re.search(r'errormessage = "([^"]+)"',t).group(1)
                iv=re.search(r'aei = "([^"]+)"',t).group(1); key=re.search(r'aek = "([^"]+)"',t).group(1)
                pt=AES.new(key.encode(),AES.MODE_CBC,iv.encode()).decrypt(base64.b64decode(ct))
                return pt[:-pt[-1]].decode("utf-8","ignore")
            m=re.search(r"var s='([A-Za-z0-9+/=]+)'",t)
            if m:
                js=base64.b64decode(m.group(1)).decode()
                key=re.search(r'KEY_STRING="([^"]+)"',js).group(1)
                iv=re.search(r'iv:"([^"]+)"',js).group(1); ct=re.search(r'ct:"([^"]+)"',js).group(1)
                pt=AES.new(hashlib.sha256(key.encode()).digest(),AES.MODE_CBC,base64.b64decode(iv)).decrypt(base64.b64decode(ct))
                return pt[:-pt[-1]].decode("utf-8","ignore")
            m=re.search(r'<div id="app"[^>]*>([A-Za-z0-9+/=]{100,})</div>',t)
            if m:
                ct=base64.b64decode(m.group(1))
                for k in dict.fromkeys(re.findall(r"'(\d{16})'",t)+["1234567898882222","5534567898882222"]):
                    try:
                        s=AES.new(k.encode(),AES.MODE_CBC,k.encode()).decrypt(ct)[16:].decode("utf-8","ignore")
                        if "<" in s[:200] or "vod" in s[:2000]: return s
                    except Exception: pass
        except Exception: pass
        return t
    def playerContent(self,flag,id,vipFlags):
        url=id
        if id.startswith("detail:"):
            detail=id[7:]; url=""; t=""
            try: t=self.fetch(detail,headers={"User-Agent":UA}).text
            except Exception: t=""
            if ".m3u8" not in t and "errormessage" not in t and 'id="app"' not in t:
                try:
                    req=urllib.request.Request(detail,headers={"User-Agent":UA})
                    try: raw=urllib.request.urlopen(req,timeout=20,context=ssl._create_unverified_context()).read()
                    except Exception as e: raw=getattr(e,"partial",b"") or b""
                    t2=raw.decode("utf-8","ignore")
                    if len(t2)>len(t): t=t2
                except Exception: pass
            t=self._dec(t).replace("\\/","/").replace("&amp;","&").replace("\\u0026","&")
            m=re.search(r'hlsUrl\s*=\s*"([^"]+\.m3u8[^"]*)"',t) or re.search(r'"url"\s*:\s*"([^"]+\.m3u8[^"]*)"',t) or re.search(r'((?:https?:)?//[^\s"\'<>]+\.m3u8[^\s"\'<>]*)',t)
            if m: url=urllib.parse.urljoin(detail,m.group(1))
        return {"parse":0,"playUrl":"","url":url,"header":{"User-Agent":UA,"Referer":"https://xn--32pqr-yb7q.hlrb39.top/hlrb/"}}
