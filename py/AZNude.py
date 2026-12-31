# AZNude艳照门 —— 读本地 JSON 版爬虫(不直连原站)
# 数据: py/aznude/categories.json + cat/<分类id>.json + search.json + detail/<vod_id末位>.json
# 规则: 主分类只留最新/最佳,其余分类(中文名)放筛选;去掉推荐,默认第一分类(最新);
#       清晰度爬取时已小到大排(低清lo/高清hi/超清hd/HLS),默认播小的 lo。
import json, sys
sys.path.append("..")
from base.spider import Spider as BaseSpider

BASES = ["https://down.nigx.cn/raw.githubusercontent.com/wsonline2008/tvbox/refs/heads/master/",
         "https://cdn.jsdelivr.net/gh/wsonline2008/tvbox@master/",
         "https://raw.githubusercontent.com/wsonline2008/tvbox/master/"]
DIR = "py/aznude/"

class Spider(BaseSpider):
    _cache = {}
    def getName(self): return "AZNude艳照门"
    def init(self, extend=""): pass
    def _load(self, name, default):
        if name in Spider._cache: return Spider._cache[name]
        for b in BASES:
            try:
                r = self.fetch(b + DIR + name)
                Spider._cache[name] = json.loads(r.text); return Spider._cache[name]
            except Exception: continue
        return default
    def _pic(self, items):
        # cdn2.aznude.com 对 okhttp UA 可能403(Cloudflare)，vod_pic追加@User-Agent=由APP ImgUtil解析带浏览器UA
        out = []
        for x in items:
            x = dict(x)
            if x.get("vod_pic") and "@User-Agent=" not in x["vod_pic"]:
                x["vod_pic"] += "@User-Agent=Mozilla/5.0"
            out.append(x)
        return out
    def homeContent(self, filter):
        meta = self._load("categories.json", {"main": [{"id": "latest", "name": "最新"}], "filters": []})
        main = meta["main"]
        values = [{"n": "全部", "v": ""}] + [{"n": c["name"], "v": c["id"]} for c in meta["filters"]]
        filters = {c["id"]: [{"key": "cat", "name": "分类", "value": values}] for c in main}
        first = self.categoryContent(main[0]["id"], "1", filter, {})
        return {"class": main, "filters": filters, "list": first["list"]}
    def homeVideoContent(self):
        return self.categoryContent("latest", "1", False, {})
    def categoryContent(self, tid, pg, filter, extend):
        want = (extend or {}).get("cat") or tid
        items = self._load(f"cat/{want}.json", [])
        return {"list": self._pic(items), "page": 1, "pagecount": 1, "limit": len(items), "total": len(items)}
    def detailContent(self, ids):
        vid = str(ids[0])
        shard = self._load(f"detail/{vid[-1]}.json", {})
        v = shard.get(vid)
        if not v: return {"list": []}
        v = dict(v); v["vod_play_from"] = "AZNude艳照门"
        if v.get("vod_pic") and "@User-Agent=" not in v["vod_pic"]: v["vod_pic"] += "@User-Agent=Mozilla/5.0"
        return {"list": [v]}
    def searchContent(self, key, quick, pg="1"):
        k = (key or "").strip().lower()
        items = self._load("search.json", [])
        hit = [i for i in items if k in i.get("vod_name", "").lower()] if k else []
        return {"list": self._pic(hit), "page": 1, "pagecount": 1, "limit": len(hit), "total": len(hit)}
    def playerContent(self, flag, id, vipFlags):
        return {"parse": 0, "playUrl": "", "url": id,
                "header": {"User-Agent": "Mozilla/5.0", "Referer": "https://www.aznude.com/"}}
