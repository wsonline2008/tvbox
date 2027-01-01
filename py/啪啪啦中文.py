# 啪啪啦中文 —— 读JSON爬虫(分类104 batch1 staging)
import json, sys, re
sys.path.append("..")
from base.spider import Spider as BaseSpider
BASES=["https://down.nigx.cn/raw.githubusercontent.com/wsonline2008/tvbox/refs/heads/master/",
"https://cdn.jsdelivr.net/gh/wsonline2008/tvbox@master/",
"https://raw.githubusercontent.com/wsonline2008/tvbox/master/"]
class Spider(BaseSpider):
    _data=None
    def getName(self): return "啪啪啦中文"
    def init(self,extend=""): pass
    def _load(self):
        if Spider._data: return Spider._data
        for b in BASES:
            try:
                r=self.fetch(b+"py/papala/data.json")
                Spider._data=json.loads(r.text); return Spider._data
            except Exception: continue
        return {"categories":[],"items":[]}
    def homeContent(self,filter):
        d=self._load(); cats=d["categories"]
        main=cats[:2]
        filters={c["id"]:[{"key":"cat","name":"分类","value":[{"n":"全部","v":""}]+[{"n":c2["name"],"v":c2["id"]} for c2 in cats]}] for c in main}
        first=self.categoryContent(main[0]["id"],"1",filter,{})
        return {"class":main,"filters":filters,"list":first["list"]}
    def homeVideoContent(self):
        cats=self._load()["categories"]; return self.categoryContent(cats[0]["id"],"1",False,{}) if cats else {"list":[]}
    def categoryContent(self,tid,pg,filter,extend):
        d=self._load(); want=(extend or {}).get("cat") or tid
        items=[{k:v for k,v in i.items() if k not in ("detail_url",)} for i in d["items"] if want in ("","all") or i.get("cat_id")==want]
        return {"list":items,"page":1,"pagecount":1,"limit":len(items),"total":len(items)}
    def detailContent(self,ids):
        d=self._load()
        for i in d["items"]:
            if str(i["vod_id"])==str(ids[0]):
                v={k:val for k,val in i.items() if k!="detail_url"}
                v["vod_play_from"]="啪啪啦中文"
                if i.get("detail_url"): v["vod_play_url"]="全集$"+i["detail_url"]
                return {"list":[v]}
        return {"list":[]}
    def searchContent(self,key,quick,pg="1"):
        d=self._load(); return {"list":[i for i in d["items"] if key in i.get("vod_name","")],"page":1}
    def playerContent(self,flag,id,vipFlags):
        url=id
        if "papalah.com" in id:
            try:
                import urllib.parse as _up
                r=self.fetch(id); m=re.search(r"const _\w+ = (\[.*?\]);\s*const _\w+ = (\[.*?\]);",r.text,re.S)
                if m:
                    arr=json.loads(m.group(1)); order=json.loads(m.group(2))
                    s="".join(arr[order.index(i)] for i in range(len(order)))
                    url=re.sub(r"_[a-z0-9]{6}","",_up.unquote(s))
            except Exception: pass
        return {"parse":0,"playUrl":"","url":url,"header":{"User-Agent":"Mozilla/5.0","Referer":"https://www.papalah.com/"}}
