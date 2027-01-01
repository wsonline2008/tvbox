# 色花堂中文 —— 读 JSON + 短命签名实时取链(详情页)
import json,sys,re,urllib.request,ssl
sys.path.append("..")
from base.spider import Spider as BaseSpider
BASES=["https://down.nigx.cn/raw.githubusercontent.com/wsonline2008/tvbox/refs/heads/master/","https://cdn.jsdelivr.net/gh/wsonline2008/tvbox@master/","https://raw.githubusercontent.com/wsonline2008/tvbox/master/"]
UA="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124 Safari/537.36"
class Spider(BaseSpider):
    _data=None
    def getName(self): return "色花堂中文"
    def init(self,extend=""): pass
    def _load(self):
        if Spider._data: return Spider._data
        for b in BASES:
            try:
                r=self.fetch(b+"py/sehuatang/data.json"); Spider._data=json.loads(r.text); return Spider._data
            except Exception: continue
        return {"categories":[],"items":[]}
    def homeContent(self,filter):
        d=self._load(); cats=d["categories"] or [{"id":"all","name":"全部"}]
        main=cats[:2]
        filters={c["id"]:[{"key":"cat","name":"分类","value":[{"n":"全部","v":""}]+[{"n":c2["name"],"v":c2["id"]} for c2 in cats]}] for c in main}
        first=self.categoryContent(main[0]["id"],"1",filter,{})
        return {"class":main,"filters":filters,"list":first["list"]}
    def homeVideoContent(self): return self.categoryContent(self._load()["categories"][0]["id"],"1",False,{})
    def categoryContent(self,tid,pg,filter,extend):
        d=self._load(); want=(extend or {}).get("cat") or tid
        items=[i for i in d["items"] if want in ("","all") or i.get("cat_id")==want]
        return {"list":items,"page":1,"pagecount":1,"limit":len(items),"total":len(items)}
    def detailContent(self,ids):
        for i in self._load()["items"]:
            if str(i["vod_id"])==str(ids[0]):
                v=dict(i); v["vod_play_from"]="色花堂中文"; return {"list":[v]}
        return {"list":[]}
    def searchContent(self,key,quick,pg="1"):
        return {"list":[i for i in self._load()["items"] if key in i.get("vod_name","")],"page":1}
    def playerContent(self,flag,id,vipFlags):
        url=id
        if id.startswith("detail:"):
            detail=id[7:]; url=""
            try:
                req=urllib.request.Request(detail,headers={"User-Agent":UA})
                try:
                    raw=urllib.request.urlopen(req,timeout=40,context=ssl._create_unverified_context()).read()
                except Exception as e:
                    raw=getattr(e,"partial",b"") or b""
                t=raw.decode("utf-8","ignore").replace("\/","/")
                ms=re.findall(r"(?:https?:)?//[^\s\"'<>]+\.m3u8[^\s\"'<>]*",t)
                url=("https:"+ms[0] if ms and ms[0].startswith("//") else ms[0]).replace("&amp;","&") if ms else ""
            except Exception: url=""
        return {"parse":0,"playUrl":"","url":url,"header":{"User-Agent":UA,"Referer":"https://3f995.vexnulaa.cc/"}}
