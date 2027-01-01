# 2048成人短剧AI短剧 —— 读 JSON 版爬虫(xxnet 分类133 AI成人短剧)
# 数据: py/madou2048/data.json {"categories":[{"id","name"}...],
#  "items":[{vod_id,vod_name,vod_pic,vod_remarks,vod_class,vod_play_url,cat_ids,vod_time,heat}...]}
# 规则: 主分类最新/最佳,中文分类放筛选,去掉推荐默认进最新;清晰度爬取时已升序(单清晰度)。
import json, sys
sys.path.append("..")
from base.spider import Spider as BaseSpider

DATA_URL = "https://cdn.jsdelivr.net/gh/wsonline2008/tvbox@master/py/madou2048/data.json"

class Spider(BaseSpider):
    _data = None
    def getName(self): return "2048成人短剧AI短剧"
    def init(self, extend=""): pass
    def _load(self):
        if Spider._data: return Spider._data
        try:
            r = self.fetch(DATA_URL)
            Spider._data = json.loads(r.text)
        except Exception:
            Spider._data = {"categories": [], "items": []}
        return Spider._data
    def _sorted(self, items, tid):
        if tid == "best":
            return sorted(items, key=lambda i: i.get("heat") or 0, reverse=True)
        return sorted(items, key=lambda i: i.get("vod_time") or "", reverse=True)
    def _list(self, items):
        return [{k: v for k, v in i.items() if k != "vod_play_url"} for i in items]
    def homeContent(self, filter):
        d = self._load()
        main = [{"id": "latest", "name": "最新"}, {"id": "best", "name": "最佳"}]
        cats = d.get("categories") or []
        filters = {c["id"]: [{"key": "cat", "name": "分类",
                     "value": [{"n": "全部", "v": ""}] + [{"n": x["name"], "v": x["id"]} for x in cats]}]
                   for c in main}
        first = self.categoryContent("latest", "1", filter, {})
        return {"class": main, "filters": filters, "list": first["list"]}
    def homeVideoContent(self):
        return self.categoryContent("latest", "1", False, {})
    def categoryContent(self, tid, pg, filter, extend):
        d = self._load(); items = list(d.get("items") or [])
        want = (extend or {}).get("cat") or ""
        if want:
            items = [i for i in items if want in (i.get("cat_ids") or [])]
        items = self._sorted(items, tid)
        lst = self._list(items)
        return {"list": lst, "page": 1, "pagecount": 1, "limit": len(lst), "total": len(lst)}
    def detailContent(self, ids):
        d = self._load()
        for i in d.get("items") or []:
            if str(i["vod_id"]) == str(ids[0]):
                v = dict(i); v["vod_play_from"] = "2048成人短剧AI短剧"; return {"list": [v]}
        return {"list": []}
    def searchContent(self, key, quick, pg="1"):
        d = self._load()
        return {"list": self._list([i for i in d.get("items") or [] if key in i.get("vod_name", "")]), "page": 1}
    def playerContent(self, flag, id, vipFlags):
        return {"parse": 0, "playUrl": "", "url": id, "header": {"User-Agent": "Mozilla/5.0"}}
