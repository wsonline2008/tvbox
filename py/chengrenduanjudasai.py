# 成人短剧大赛AI短剧 —— 读 JSON 版爬虫(xxnet 分类133 AI成人短剧,每分类20条)
# 数据: py/chengrenduanjudasai/data.json {"categories":[{"id","name","count"}...],
#  "items":[{vod_id,vod_name,vod_pic,vod_remarks,vod_class,vod_play_url,cat_ids}...]}
# 规则: 主分类最新/最佳,中文分类放筛选,去掉推荐默认进最新;封面每分类前20已本地化走jsDelivr;
#       清晰度单档(无多清晰度),集数顺序即播放顺序。
import json, sys
sys.path.append("..")
from base.spider import Spider as BaseSpider

BASES = ["https://down.nigx.cn/raw.githubusercontent.com/wsonline2008/tvbox/refs/heads/master/",
         "https://cdn.jsdelivr.net/gh/wsonline2008/tvbox@master/",
         "https://raw.githubusercontent.com/wsonline2008/tvbox/master/"]

class Spider(BaseSpider):
    _data = None
    def getName(self): return "成人短剧大赛AI短剧"
    def init(self, extend=""): pass
    def _load(self):
        if Spider._data: return Spider._data
        for b in BASES:
            try:
                r = self.fetch(b + "py/chengrenduanjudasai/data.json")
                Spider._data = json.loads(r.text); return Spider._data
            except Exception: continue
        return {"categories": [], "items": []}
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
        lst = self._list(items)
        return {"list": lst, "page": 1, "pagecount": 1, "limit": len(lst), "total": len(lst)}
    def detailContent(self, ids):
        d = self._load()
        for i in d.get("items") or []:
            if str(i["vod_id"]) == str(ids[0]):
                v = dict(i); v["vod_play_from"] = "成人短剧大赛AI短剧"; return {"list": [v]}
        return {"list": []}
    def searchContent(self, key, quick, pg="1"):
        d = self._load()
        return {"list": self._list([i for i in d.get("items") or [] if key in i.get("vod_name", "")]), "page": 1}
    def playerContent(self, flag, id, vipFlags):
        return {"parse": 0, "playUrl": "", "url": id, "header": {"User-Agent": "Mozilla/5.0"}}
