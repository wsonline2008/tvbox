# 麻豆社中文 —— 读本地 JSON 版爬虫(由 sitebatch gen-spider 生成后按站微调)
# 数据: py/madou/data.json 结构:
# {"categories":[{"id":"latest","name":"最新"},...],
#  "items":[{"vod_id":..,"vod_name":"中文标题","vod_pic":..,"vod_remarks":..,
#            "vod_class":"中文分类","vod_play_url":"全集$url"},...]}
# 规则: 分类多放筛选(filter),主分类只留最新/最佳;去掉推荐,默认第一分类;
#       清晰度已在爬取时小到大排好,默认播小的。
import json, sys
import re
sys.path.append("..")
from base.spider import Spider as BaseSpider

BASES = ["https://down.nigx.cn/raw.githubusercontent.com/wsonline2008/tvbox/refs/heads/master/",
         "https://cdn.jsdelivr.net/gh/wsonline2008/tvbox@master/",
         "https://raw.githubusercontent.com/wsonline2008/tvbox/master/"]

class Spider(BaseSpider):
    _data = None
    def getName(self): return "麻豆社中文"
    def init(self, extend=""): pass
    def _load(self):
        if Spider._data: return Spider._data
        for b in BASES:
            try:
                r = self.fetch(b + "py/madou/data.json")
                Spider._data = json.loads(r.text); return Spider._data
            except Exception: continue
        return {"categories": [], "items": []}
    def homeContent(self, filter):
        d = self._load(); cats = d["categories"] or [{"id": "all", "name": "全部"}]
        # 主分类:前两个(最新/最佳);其余分类进筛选
        main = cats[:2]
        filters = {c["id"]: [{"key": "cat", "name": "分类",
                     "value": [{"n": "全部", "v": ""}] + [{"n": c2["name"], "v": c2["id"]} for c2 in cats]}]
                   for c in main}
        first = self.categoryContent(main[0]["id"], "1", filter, {})
        return {"class": main, "filters": filters, "list": first["list"]}
    def homeVideoContent(self): return self.categoryContent(self._load()["categories"][0]["id"], "1", False, {})
    def categoryContent(self, tid, pg, filter, extend):
        d = self._load(); want = (extend or {}).get("cat") or tid
        items = [i for i in d["items"] if want in ("", "all") or i.get("cat_id") == want or tid == want and not i.get("cat_id")]
        return {"list": items, "page": 1, "pagecount": 1, "limit": len(items), "total": len(items)}
    def detailContent(self, ids):
        d = self._load()
        for i in d["items"]:
            if str(i["vod_id"]) == str(ids[0]):
                v = dict(i); v["vod_play_from"] = "麻豆社中文"; return {"list": [v]}
        return {"list": []}
    def searchContent(self, key, quick, pg="1"):
        d = self._load()
        return {"list": [i for i in d["items"] if key in i.get("vod_name", "")], "page": 1}
    def playerContent(self, flag, id, vipFlags):
        import requests
        try:
            hd={"User-Agent":"Mozilla/5.0"}
            r=requests.get(id,headers=hd,timeout=15)
            m=re.search(r"dash\.madou\.club/share/([0-9a-f]+)",r.text)
            if m:
                r2=requests.get("https://dash.madou.club/share/"+m.group(1),headers={**hd,"Referer":id},timeout=15)
                tk=re.search(r'var token = "([^"]+)"',r2.text)
                u="https://dash.madou.club/videos/%s/index.m3u8"%m.group(1)
                if tk: u+="?token="+tk.group(1)
                return {"parse":0,"playUrl":"","url":u,"header":{**hd,"Referer":"https://dash.madou.club/"}}
        except Exception: pass
        return {"parse":0,"playUrl":"","url":id,"header":{"User-Agent":"Mozilla/5.0"}}
