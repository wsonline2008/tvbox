# SexeTag法国 —— 读 JSON 版爬虫(不直连原站)
# 数据: py/sexetag/data.json
# {main:[最新/最佳], filters:{category:[{id,name(中文),fr}]}, tax_ids:[分类id...],
#  latest:[vod_id...], best:[vod_id...],
#  items:[{vod_id,vod_name(中文),vod_en(法语原题),vod_pic,vod_remarks(时长),
#          vod_class(中文分类),vod_play_url,cats:[tax_ids下标...]}]}
# 规则: 主分类只留最新/最佳,83个分类放筛选;去推荐 home list=[];
#       清晰度爬取时已小到大排好,默认播小的。mp4 需 Referer(播放头已带);封面 okhttp 403,vod_pic 带 @User-Agent=Mozilla/5.0。
import json, sys
sys.path.append("..")
from base.spider import Spider as BaseSpider

BASES = ["https://down.nigx.cn/raw.githubusercontent.com/wsonline2008/tvbox/refs/heads/master/",
         "https://cdn.jsdelivr.net/gh/wsonline2008/tvbox@master/",
         "https://raw.githubusercontent.com/wsonline2008/tvbox/master/"]
DATA_PATH = "py/sexetag/data.json"
PAGE_SIZE = 60

class Spider(BaseSpider):
    _data = None
    _by_id = None
    _tax_index = None
    def getName(self): return "SexeTag法国"
    def init(self, extend=""): self.extend = extend or ""
    def _load(self):
        if Spider._data: return Spider._data
        urls = ([self.extend] if self.extend.startswith("http") else []) + [b + DATA_PATH for b in BASES]
        for u in urls:
            try:
                r = self.fetch(u)
                Spider._data = json.loads(r.text)
                Spider._by_id = {i["vod_id"]: i for i in Spider._data["items"]}
                Spider._tax_index = {t: n for n, t in enumerate(Spider._data.get("tax_ids") or [])}
                return Spider._data
            except Exception: continue
        Spider._data = {"main": [{"id": "latest", "name": "最新"}, {"id": "best", "name": "最佳"}],
                        "filters": {}, "latest": [], "best": [], "items": []}
        Spider._by_id = {}; Spider._tax_index = {}
        return Spider._data
    def homeContent(self, filter):
        d = self._load()
        main = d.get("main") or [{"id": "latest", "name": "最新"}, {"id": "best", "name": "最佳"}]
        vals = d.get("filters", {}).get("category") or []
        groups = [{"key": "category", "name": "分类",
                   "value": [{"n": "全部", "v": ""}] + [{"n": v["name"], "v": v["id"]} for v in vals]}] if vals else []
        return {"class": main, "filters": {c["id"]: groups for c in main}, "list": []}
    def homeVideoContent(self): return {"list": []}
    def _page(self, ids, pg):
        try: pg = max(1, int(pg))
        except Exception: pg = 1
        total = len(ids)
        pagecount = max(1, (total + PAGE_SIZE - 1) // PAGE_SIZE)
        lst = []
        for i in ids[(pg - 1) * PAGE_SIZE: pg * PAGE_SIZE]:
            if i in Spider._by_id:
                v = dict(Spider._by_id[i]); v.pop("cats", None); lst.append(v)
        return {"list": lst, "page": pg, "pagecount": pagecount, "limit": PAGE_SIZE, "total": total}
    def categoryContent(self, tid, pg, filter, extend):
        d = self._load()
        order = d.get("best") if tid == "best" else d.get("latest")
        order = order or [i["vod_id"] for i in d["items"]]
        want = (extend or {}).get("category") or (extend or {}).get("cat") or ""
        if want:
            if want not in Spider._tax_index: return self._page([], pg)
            wi = Spider._tax_index[want]
            ids = [i for i in order if wi in (Spider._by_id.get(i, {}).get("cats") or [])]
        else:
            ids = list(order)
        return self._page(ids, pg)
    def detailContent(self, ids):
        self._load(); out = []
        for vid in ids or []:
            i = Spider._by_id.get(str(vid))
            if i:
                v = dict(i); v.pop("cats", None); v["vod_play_from"] = "SexeTag法国"; out.append(v)
        return {"list": out}
    def searchContent(self, key, quick, pg="1"):
        d = self._load(); k = (key or "").strip().lower()
        if not k: return {"list": [], "page": 1, "pagecount": 1, "limit": PAGE_SIZE, "total": 0}
        catnames = {v["id"]: (v.get("name", "") + " " + v.get("fr", ""))
                    for v in d.get("filters", {}).get("category") or []}
        tax_ids = d.get("tax_ids") or []; ids = []
        for vid in d.get("latest") or []:
            i = Spider._by_id.get(vid)
            if not i: continue
            hay = " ".join([i.get("vod_name", ""), i.get("vod_en", ""), i.get("vod_class", "")] +
                           [catnames.get(tax_ids[n], "") for n in i.get("cats") or [] if n < len(tax_ids)]).lower()
            if k in hay: ids.append(vid)
        return self._page(ids, pg)
    def playerContent(self, flag, id, vipFlags):
        return {"parse": 0, "playUrl": "", "url": id,
                "header": {"User-Agent": "Mozilla/5.0", "Referer": "https://www.sexetag.com/"}}
