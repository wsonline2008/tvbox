# coding=utf-8
# 柚子短剧AI短剧 —— 读 JSON 版爬虫(xxnet分类133 AI成人短剧)
# 数据 py/youzidj/data.json;播放链接签名短效,playerContent 实时取链(见下)。
# 规则:去推荐默认第一分类;分类多放筛选;每分类20条;封面前20本地化(jsDelivr)。
import json, re, sys
sys.path.append("..")
from base.spider import Spider as BaseSpider
UA = "Mozilla/5.0 (Linux; Android 13; Mobile) AppleWebKit/537.36 Chrome/120 Mobile Safari/537.36"
UA_PC = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36"
BASES = ["https://down.nigx.cn/raw.githubusercontent.com/wsonline2008/tvbox/refs/heads/master/",
         "https://cdn.jsdelivr.net/gh/wsonline2008/tvbox@master/",
         "https://raw.githubusercontent.com/wsonline2008/tvbox/master/"]
class Spider(BaseSpider):
    _data = None
    def getName(self):
        return "柚子短剧AI短剧"
    def init(self, extend=""):
        pass
    def _load(self):
        if Spider._data:
            return Spider._data
        for b in BASES:
            try:
                r = self.fetch(b + "py/youzidj/data.json", headers={"User-Agent": UA}, timeout=20)
                Spider._data = json.loads(r.text)
                return Spider._data
            except Exception:
                continue
        return {"categories": [], "filters": [], "items": []}
    def homeContent(self, filter):
        d = self._load()
        cats = d.get("categories") or [{"id": "all", "name": "全部"}]
        main = cats[:2] if len(cats) > 2 else cats
        allcats = cats + [f for f in (d.get("filters") or []) if f["id"] not in [c["id"] for c in cats]]
        filters = {}
        if len(allcats) > len(main):
            for c in main:
                filters[c["id"]] = [{"key": "cat", "name": "分类",
                    "value": [{"n": "全部", "v": ""}] + [{"n": x["name"], "v": x["id"]} for x in allcats]}]
        first = self.categoryContent(main[0]["id"], "1", filter, {})
        return {"class": main, "filters": filters, "list": first["list"]}
    def homeVideoContent(self):
        cats = self._load().get("categories") or [{"id": "all"}]
        return self.categoryContent(cats[0]["id"], "1", False, {})
    def categoryContent(self, tid, pg, filter, extend):
        d = self._load()
        want = (extend or {}).get("cat") or tid
        items = [i for i in d.get("items", []) if want in ("", "all") or i.get("cat_id") == want]
        return {"list": items, "page": 1, "pagecount": 1, "limit": len(items), "total": len(items)}
    def detailContent(self, ids):
        d = self._load()
        for i in d.get("items", []):
            if str(i.get("vod_id")) == str(ids[0]):
                v = dict(i)
                v["vod_play_from"] = "柚子短剧AI短剧"
                return {"list": [v]}
        return {"list": []}
    def searchContent(self, key, quick, pg="1"):
        d = self._load()
        return {"list": [i for i in d.get("items", []) if key in i.get("vod_name", "")], "page": 1, "pagecount": 1, "limit": 20, "total": 0}

    def playerContent(self, flag, id, vipFlags):
        # id=youzi:<videoUUID>; 游客bootstrap拿cookie->playback拿lease(约5min),播放需带cookie头
        parts=str(id).split(":")
        url=""; cookie=""
        try:
            h={"User-Agent":UA,"Origin":"https://youzidj.com","Referer":"https://youzidj.com/"}
            r=self.post("https://youzidj.com/api/account/bootstrap",json={},headers=h,timeout=20)
            sc=""
            try: sc=r.headers.get("Set-Cookie","") or ""
            except Exception: sc=""
            m=re.search(r'eden_account=[^;]+',sc)
            if m: cookie=m.group(0)
            h2=dict(h)
            if cookie: h2["Cookie"]=cookie
            r=self.post("https://youzidj.com/api/playback/%s?mode=native"%parts[1],json={},headers=h2,timeout=20)
            d=json.loads(r.text)
            u=d.get("url") or ""
            if u.startswith("/"): u="https://youzidj.com"+u
            lease=d.get("nativeDeliveryLease") or ""
            if u and lease: u+="?native_delivery=1&native_lease="+lease
            url=u
        except Exception:
            pass
        header={"User-Agent":UA,"Referer":"https://youzidj.com/"}
        if cookie: header["Cookie"]=cookie
        return {"parse":0,"playUrl":"","url":url,"header":header}

