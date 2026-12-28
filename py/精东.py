
# coding=utf-8
# !/usr/bin/python
import sys
import requests
import re
import base64
import json
from requests import Session
from base.spider import Spider
from pyquery import PyQuery as pq
from urllib.parse import quote, unquote,urljoin
from pathlib import Path
sys.path.append('..') 
#https://down.nigx.cn/raw.githubusercontent.com/wsonline2008/tvbox/refs/heads/main/0825.json
#https://raw.githubusercontent.com/wsonline2008/tvbox/refs/heads/master/py/gdlsp/21.json
class Spider(Spider):
    visited = []
    REPO = "wsonline2008/tvbox"
    BRANCH = "master"
    CDN_BASE = f"https://cdn.jsdelivr.net/gh/{REPO}@{BRANCH}"
    NIG_BASE = f"https://down.nigx.cn/raw.githubusercontent.com/{REPO}/refs/heads/{BRANCH}"
    RAW_BASE = f"https://raw.githubusercontent.com/{REPO}/{BRANCH}"
    def init(self, extend="{}"):
        self.host = "https://www.gdlsp.com"
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (iPhone; CPU iPhone OS 14_4 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/14.0 Mobile/15E148 Safari/604.1',
            'Referer': self.host, 'Origin': self.host, 'Connection': 'keep-alive'
        }
        self.session = Session()
        self.session.headers.update(self.headers)

    def getName(self):
        pass

    def isVideoFormat(self, url):
        pass

    def manualVideoCheck(self):
        pass

    def destroy(self):
        pass
    def homeContent(self, filter):
        result = {"class": [
            {"type_id": "91", "type_name": "91"},
            {"type_id": "mini", "type_name": "mini"},
            {"type_id": "乌鸦", "type_name": "乌鸦"},
            {"type_id": "乐播", "type_name": "乐播"},
            {"type_id": "传媒", "type_name": "传媒"},
            {"type_id": "国产", "type_name": "国产"},
            {"type_id": "开心鬼", "type_name": "开心鬼"},
            {"type_id": "成人头条", "type_name": "成人头条"},
            {"type_id": "麻豆", "type_name": "麻豆"},
            {"type_id": "日仓1", "type_name": "日仓1"},
            {"type_id": "日仓2", "type_name": "日仓2"},
            {"type_id": "日仓3", "type_name": "日仓3"},
            {"type_id": "日仓4", "type_name": "日仓4"},
            {"type_id": "日仓5", "type_name": "日仓5"},
            {"type_id": "日仓6", "type_name": "日仓6"},
            {"type_id": "日仓7", "type_name": "日仓7"},
            {"type_id": "日仓8", "type_name": "日仓8"},
            {"type_id": "日仓9", "type_name": "日仓9"}
                            ],
                 }
        return result

    def homeVideoContent(self):
        visited = list(self.visited)
        try:
            return self.categoryContent("91", 1, False, {})
        except Exception:
            return {"list": []}
        finally:
            self.visited = visited

    def categoryContent(self, tid, pg, filter, extend):
        tag = str(tid)
        # 刷新/切分类时重置去重记录，否则同一页第二次加载会被 visited 全部过滤成空
        if str(pg) == "1" or getattr(self, "_last_tag", None) != tag:
            self.visited = []
        self._last_tag = tag
        ban_list = {"偷拍", "摄像头", "酒店", "探花","抄底","厕拍","盜撮","寻花","足交","女厕","盗摄","偷窥","写真","黑虎","宾馆","公厕","漫展","摄影","广场舞","厕所","权哥","寻欢","拉屎","推油","破解","坏蛋大叔","有码"}
        data = self.load_json(tag, pg)
        arr = data.get("list", [])
        total = len(arr)
        limit = total
        pagecount = 1
        videos = []
        for item in arr:
            vodname = item.get("vod_name", "").replace(" ", "")
            if any(word in vodname for word in ban_list):
                continue
            vod_id = item.get("vod_play_url", "")
            baseId = item.get("vod_remarks") or vod_id.rsplit("/", 2)[1] if "/" in vod_id else vod_id
            if baseId in self.visited:
                continue
            self.visited.append(baseId)
            videos.append({
                "vod_id": vod_id,
                "group_id": item.get("vod_remarks") or item.get("vod_id", ""),
                "vod_name": vodname,
                "vod_pic": item.get("vod_pic", ""),
                "vod_remarks": item.get("vod_duration", ""),
                "vod_class": item.get("vod_class", "")
            })
        return {
            "list": videos,
            "page": 1,
            "pagecount": pagecount,
            "limit": limit,
            "total": total
        }
    def load_json(self, tag, pg, timeout=15):
        cache = getattr(self, "_cache", None)
        if cache is None:
            cache = self._cache = {}
        if str(tag) in cache:
            return cache[str(tag)]
        path = "py/chujia/%s.json" % quote(str(tag))
        urls = [
            f"{self.NIG_BASE}/{path}",
            f"{self.CDN_BASE}/{path}",
            f"{self.RAW_BASE}/{path}",
        ]
        last_err = None
        for url in urls:
            try:
                r = self.session.get(url, timeout=timeout)
                r.raise_for_status()
                data = r.json()
                cache[str(tag)] = data
                return data
            except Exception as e:
                last_err = e
                continue
        raise RuntimeError(f"全部源均失败: {last_err}")
    def detailContent(self, array):
        url = array[0]
        vod = {
            "vod_play_from": "线路",
            "vod_play_url": url
        }
        return {"list": [vod]}

    def searchContent(self, key, quick, pg="1"):
        pass

    def playerContent(self, flag, id, vipFlags):
        return {
            "url": id,
            "parse": '0',
            "contentType": '',
            "header": self.headers
        }

    def getjson(self, path):
        rsp = self.session.get(f'{path}', timeout=5)
        return rsp.json()
          
