# 尤物视频中文 —— 读本地 JSON 版爬虫(由 sitebatch gen-spider 生成后按站微调)
# 数据: py/youwu/data.json 结构:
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
    def getName(self): return "尤物视频中文"
    def init(self, extend=""): pass
    def _load(self):
        if Spider._data: return Spider._data
        for b in BASES:
            try:
                r = self.fetch(b + "py/youwu/data.json")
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
                v = dict(i); v["vod_play_from"] = "尤物视频中文"; return {"list": [v]}
        return {"list": []}
    def searchContent(self, key, quick, pg="1"):
        d = self._load()
        return {"list": [i for i in d["items"] if key in i.get("vod_name", "")], "page": 1}
    def playerContent(self, flag, id, vipFlags):
        import requests,base64
        try:
            from Crypto.Cipher import AES
            hd={"User-Agent":"Mozilla/5.0"}
            dom=requests.get("https://oze2i.ywsp28.com/admin/get_urls.php?category=ywsp",headers=hd,timeout=15).json()[0]["url"]
            r=requests.get("https://abcde.%s/ywsp/index.php/vod/play/id/%s/sid/1/nid/1.html"%(dom,id),headers=hd,timeout=15)
            m=re.search(r'<div id="app"[^>]*>([A-Za-z0-9+/=]+)</div>',r.text)
            text=r.text
            if m:
                key=b"1234567898882222"; ct=base64.b64decode(m.group(1))
                pt=AES.new(key,AES.MODE_CBC,key).decrypt(ct)
                if pt and pt[-1]<=16: pt=pt[:-pt[-1]]
                text=pt[16:].decode("utf-8","ignore")
            mm=re.search(r'"url":"(https:[^"]+\.m3u8[^"]*)"',text.replace("\\/","/"))
            if mm: return {"parse":0,"playUrl":"","url":mm.group(1).replace("\\",""),"header":hd}
        except Exception: pass
        return {"parse":0,"playUrl":"","url":id,"header":{"User-Agent":"Mozilla/5.0"}}
