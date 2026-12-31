# coding=utf-8
# NudeCosplayGirlsCosplay —— 读 JSON 版爬虫(不直连原站)
# 数据: py/nudecosplaygirls/data.json
# {"categories":[{"id":"genshin","name":"原神"},...],   # 筛选分类(标题+标签归类,中文)
#  "latest":[vod_id...],   # 最新:发布日期降序
#  "best":[vod_id...],     # 最佳:原站无播放量/评分,按 mp4 文件大小降序
#  "items":[{"vod_id":..,"vod_name":"中文标题","vod_en":"原标题","vod_pic":..,
#            "vod_remarks":"2026-12-06","vod_class":"中文分类","vod_time":..,
#            "vod_play_url":"正片$https://nudecosplaygirls.com/.../x.mp4",
#            "cats":["genshin",...]},...]}
# 规则: 主分类只留最新/最佳,分类放筛选;去推荐,默认第一分类(最新);
#       单文件 mp4 直链无签名/无多清晰度(多集帖按集序),字段已瘦身。
import json
import sys

sys.path.append("..")
from base.spider import Spider as BaseSpider

BASES = [
    "https://down.nigx.cn/raw.githubusercontent.com/wsonline2008/tvbox/refs/heads/master/",
    "https://cdn.jsdelivr.net/gh/wsonline2008/tvbox@master/",
    "https://raw.githubusercontent.com/wsonline2008/tvbox/master/",
]
DATA_PATH = "py/nudecosplaygirls/data.json"
PER = 60


class Spider(BaseSpider):
    _data = None

    def getName(self):
        return "NudeCosplayGirlsCosplay"

    def init(self, extend=""):
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 "
                          "Chrome/120.0 Mobile Safari/537.36"
        }

    def isVideoFormat(self, url):
        return False

    def manualVideoCheck(self):
        return True

    def _load(self):
        if Spider._data:
            return Spider._data
        for base in BASES:
            try:
                rsp = self.fetch(base + DATA_PATH, headers=getattr(self, "headers", {}))
                Spider._data = json.loads(rsp.text)
                return Spider._data
            except Exception:
                continue
        return {"categories": [], "latest": [], "best": [], "items": []}

    def _ordered(self, tid):
        d = self._load()
        by_id = {str(i["vod_id"]): i for i in d["items"]}
        order = d.get("best") if str(tid) == "best" else d.get("latest")
        if order:
            return [by_id[i] for i in order if i in by_id]
        return list(d["items"])

    @staticmethod
    def _page(items, pg):
        pg = max(1, int(pg or 1))
        total = len(items)
        return {
            "list": items[(pg - 1) * PER: pg * PER],
            "page": pg,
            "pagecount": max(1, (total + PER - 1) // PER),
            "limit": PER,
            "total": total,
        }

    def homeContent(self, filter):
        d = self._load()
        main = [
            {"type_id": "latest", "type_name": "最新"},
            {"type_id": "best", "type_name": "最佳"},
        ]
        cat_filter = [{
            "key": "cat",
            "name": "分类",
            "value": [{"n": "全部", "v": ""}]
                     + [{"n": c["name"], "v": c["id"]} for c in d["categories"]],
        }]
        first = self.categoryContent("latest", "1", filter, {})
        return {
            "class": main,
            "filters": {c["type_id"]: cat_filter for c in main},
            "list": first["list"],
        }

    def homeVideoContent(self):
        return self.categoryContent("latest", "1", False, {})

    def categoryContent(self, tid, pg, filter, extend):
        items = self._ordered(tid)
        want = (extend or {}).get("cat") or ""
        if want:
            items = [i for i in items if want in (i.get("cats") or [])]
        return self._page(items, pg)

    def detailContent(self, ids):
        d = self._load()
        for i in d["items"]:
            if str(i["vod_id"]) == str(ids[0]):
                v = dict(i)
                v.pop("cats", None)
                v["vod_play_from"] = "NudeCosplayGirlsCosplay"
                return {"list": [v]}
        return {"list": []}

    def searchContent(self, key, quick, pg="1"):
        key = (key or "").strip().lower()
        d = self._load()
        items = [
            i for i in d["items"]
            if key in i.get("vod_name", "").lower()
            or key in i.get("vod_en", "").lower()
            or key in i.get("vod_class", "").lower()
        ]
        return self._page(items, pg)

    def playerContent(self, flag, id, vipFlags):
        return {
            "parse": 0,
            "playUrl": "",
            "url": id,
            "header": {
                "User-Agent": "Mozilla/5.0",
                "Referer": "https://nudecosplaygirls.com/",
            },
        }
