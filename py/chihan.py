# 痴汉俱乐部中文 —— 读 JSON 版爬虫(xxnet104 batch5)
# 数据 py/chihan/data.json;去掉推荐直接用分类,分类同时放筛选;清晰度单源。
# dx签名短命,playerContent实时POST playback取链
import json, sys
sys.path.append("..")
from base.spider import Spider as BaseSpider
BASES = ["https://down.nigx.cn/raw.githubusercontent.com/wsonline2008/tvbox/refs/heads/master/",
         "https://cdn.jsdelivr.net/gh/wsonline2008/tvbox@master/",
         "https://raw.githubusercontent.com/wsonline2008/tvbox/master/"]
SITE_BASE = "https://brrv.cfbflsmf.cc"
ENDPOINT = "/api/videos/{vid}/playback"
class Spider(BaseSpider):
    _data = None
    def getName(self): return "痴汉俱乐部中文"
    def init(self, extend=""): pass
    def _load(self):
        if Spider._data: return Spider._data
        for b in BASES:
            try:
                r = self.fetch(b + "py/chihan/data.json")
                Spider._data = json.loads(r.text); return Spider._data
            except Exception: continue
        return {"categories": [], "items": []}
    def homeContent(self, filter):
        d = self._load(); cats = d["categories"] or [{"id": "all", "name": "全部"}]
        filters = {c["id"]: [{"key": "cat", "name": "分类",
                     "value": [{"n": "全部", "v": ""}] + [{"n": c2["name"], "v": c2["id"]} for c2 in cats]}]
                   for c in cats}
        first = self.categoryContent(cats[0]["id"], "1", filter, {})
        return {"class": cats, "filters": filters, "list": first["list"]}
    def homeVideoContent(self):
        cats = self._load()["categories"]
        return self.categoryContent(cats[0]["id"] if cats else "all", "1", False, {})
    def categoryContent(self, tid, pg, filter, extend):
        d = self._load(); want = (extend or {}).get("cat") or tid
        items = [i for i in d["items"] if want in ("", "all") or i.get("cat_id") == want]
        return {"list": items, "page": 1, "pagecount": 1, "limit": len(items), "total": len(items)}
    def detailContent(self, ids):
        d = self._load()
        for i in d["items"]:
            if str(i["vod_id"]) == str(ids[0]):
                v = dict(i); v["vod_play_from"] = "痴汉俱乐部中文"; return {"list": [v]}
        return {"list": []}
    def searchContent(self, key, quick, pg="1"):
        d = self._load()
        return {"list": [i for i in d["items"] if key in i.get("vod_name", "")], "page": 1}
    def playerContent(self, flag, id, vipFlags):
        if id.startswith("dx://"):
            # 签名约2h,实时取链
            vid = id[5:]
            try:
                import requests
                r = requests.post(SITE_BASE + ENDPOINT.format(vid=vid), json={},
                    headers={"User-Agent": "Mozilla/5.0", "Origin": SITE_BASE,
                             "X-Requested-With": "XMLHttpRequest", "Referer": SITE_BASE + "/"},
                    timeout=15, verify=False)
                main = ((r.json().get("data") or {}).get("streams") or {}).get("main", "")
                if main:
                    return {"parse": 0, "playUrl": "", "url": main, "header": {"User-Agent": "Mozilla/5.0"}}
            except Exception:
                pass
            return {"parse": 0, "playUrl": "", "url": "", "header": {}}
        return {"parse": 0, "playUrl": "", "url": id, "header": {"User-Agent": "Mozilla/5.0"}}
