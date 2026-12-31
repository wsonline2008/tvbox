# CosplayPornTubeCosplay —— 读本地 JSON 版爬虫(不直连原站)
# 数据: py/cosplayporntube/data.json
# {main:[最新/最佳], filters:{category/character/media/tag:[{id,name,en,kind}]},
#  latest:[vod_id...], best:[vod_id...],
#  tax_ids:[taxonomy id...], items:[{vod_id,vod_name(中文),vod_en,vod_pic,
#          vod_remarks(时长),vod_class,vod_play_url(正片$直链,单清晰度),
#          cats:[tax_ids 下标...]}]}
# 规则: 主分类只留最新/最佳,分类/角色/作品/标签放筛选;去推荐 home list=[];
#       播放直链无签名(m3u8 或 mp4,单清晰度,无需排序)。
import json, sys
sys.path.append("..")
from base.spider import Spider as BaseSpider

BASES = ["https://down.nigx.cn/raw.githubusercontent.com/wsonline2008/tvbox/refs/heads/master/",
         "https://cdn.jsdelivr.net/gh/wsonline2008/tvbox@master/",
         "https://raw.githubusercontent.com/wsonline2008/tvbox/master/"]
DATA_PATH = "py/cosplayporntube/data.json"
PAGE_SIZE = 60
FILTER_GROUPS = [("category", "大类"), ("character", "角色"),
                 ("media", "作品"), ("tag", "标签")]

class Spider(BaseSpider):
    _data = None
    _by_id = None
    _tax_index = None

    def getName(self):
        return "CosplayPornTubeCosplay"

    def init(self, extend=""):
        self.extend = extend or ""

    def _load(self):
        if Spider._data:
            return Spider._data
        urls = []
        if self.extend.startswith("http"):
            urls.append(self.extend)
        urls += [b + DATA_PATH for b in BASES]
        for u in urls:
            try:
                r = self.fetch(u)
                Spider._data = json.loads(r.text)
                Spider._by_id = {i["vod_id"]: i for i in Spider._data["items"]}
                Spider._tax_index = {t: n for n, t in
                                     enumerate(Spider._data.get("tax_ids") or [])}
                return Spider._data
            except Exception:
                continue
        Spider._data = {"main": [{"id": "latest", "name": "最新"},
                                 {"id": "best", "name": "最佳"}],
                        "filters": {}, "latest": [], "best": [], "items": []}
        Spider._by_id = {}
        Spider._tax_index = {}
        return Spider._data

    def homeContent(self, filter):
        d = self._load()
        main = d.get("main") or [{"id": "latest", "name": "最新"},
                                 {"id": "best", "name": "最佳"}]
        groups = []
        for key, name in FILTER_GROUPS:
            vals = d.get("filters", {}).get(key) or []
            if vals:
                groups.append({"key": key, "name": name,
                               "value": [{"n": "全部", "v": ""}] +
                                        [{"n": v["name"], "v": v["id"]} for v in vals]})
        return {"class": main,
                "filters": {c["id"]: groups for c in main},
                "list": []}

    def homeVideoContent(self):
        return {"list": []}

    def _page(self, ids, pg):
        try:
            pg = max(1, int(pg))
        except Exception:
            pg = 1
        total = len(ids)
        pagecount = max(1, (total + PAGE_SIZE - 1) // PAGE_SIZE)
        chunk = ids[(pg - 1) * PAGE_SIZE: pg * PAGE_SIZE]
        lst = []
        for i in chunk:
            if i in Spider._by_id:
                v = dict(Spider._by_id[i]); v.pop("cats", None); lst.append(v)
        return {"list": lst, "page": pg, "pagecount": pagecount,
                "limit": PAGE_SIZE, "total": total}

    def categoryContent(self, tid, pg, filter, extend):
        d = self._load()
        order = d.get("best") if tid == "best" else d.get("latest")
        order = order or [i["vod_id"] for i in d["items"]]
        want = [v for k, _ in FILTER_GROUPS
                for v in [(extend or {}).get(k) or ""] if v]
        # 兼容单键 cat 传参
        if (extend or {}).get("cat"):
            want.append(extend["cat"])
        if want:
            want_idx = {Spider._tax_index[w] for w in want if w in Spider._tax_index}
            if len(want_idx) != len(set(want)):
                return self._page([], pg)
            ids = [i for i in order
                   if want_idx.issubset(set(Spider._by_id.get(i, {}).get("cats") or []))]
        else:
            ids = list(order)
        return self._page(ids, pg)

    def detailContent(self, ids):
        self._load()
        out = []
        for vid in ids or []:
            i = Spider._by_id.get(str(vid))
            if i:
                v = dict(i)
                v.pop("cats", None)
                v["vod_play_from"] = "CosplayPornTubeCosplay"
                out.append(v)
        return {"list": out}

    def searchContent(self, key, quick, pg="1"):
        d = self._load()
        k = (key or "").strip().lower()
        if not k:
            return {"list": [], "page": 1, "pagecount": 1, "limit": PAGE_SIZE, "total": 0}
        ids = []
        for vid in d.get("latest") or []:
            i = Spider._by_id.get(vid)
            if not i:
                continue
            tax_ids = d.get("tax_ids") or []
            hay = " ".join([i.get("vod_name", ""), i.get("vod_en", ""),
                            i.get("vod_class", ""),
                            " ".join(tax_ids[n] for n in i.get("cats") or []
                                     if n < len(tax_ids))]).lower()
            if k in hay:
                ids.append(vid)
        return self._page(ids, pg)

    def playerContent(self, flag, id, vipFlags):
        return {"parse": 0, "playUrl": "", "url": id,
                "header": {"User-Agent": "Mozilla/5.0"}}
