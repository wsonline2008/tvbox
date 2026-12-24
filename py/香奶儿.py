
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
        result = {}
        result = {"class": [
            {"type_id": "20", "type_name": "20国"},
            #{"type_id": "21", "type_name": "21偷"},
            {"type_id": "22", "type_name": "22妻"},
            {"type_id": "23", "type_name": "23强"},
            {"type_id": "24", "type_name": "24乱"},
            {"type_id": "25", "type_name": "25学生"},
            {"type_id": "26", "type_name": "26巨乳"},
            {"type_id": "27", "type_name": "27自"},
            {"type_id": "28", "type_name": "28群"},
            {"type_id": "29", "type_name": "29港台"},
            {"type_id": "30", "type_name": "30韩"},
            {"type_id": "31", "type_name": "31变"},
            {"type_id": "32", "type_name": "32动画"}
                            ],
                 }
        return result

    def homeVideoContent(self):
        visited = list(self.visited)
        try:
            return self.categoryContent("20", 1, False, {})
        except Exception:
            return {"list": []}
        finally:
            self.visited = visited

    def categoryContent(self, tid, pg, filter, extend):
        tag = tid
        # 刷新/切分类时重置去重记录，否则同一页第二次加载会被 visited 全部过滤成空
        if str(pg) == "1" or getattr(self, "_last_tag", None) != str(tag):
            self.visited = []
        self._last_tag = str(tag)
        ban_list = {"偷拍", "摄像头", "酒店", "探花","抄底","厕拍","盜撮","寻花","足交","女厕","盗摄","偷窥","写真","黑虎","宾馆","公厕","漫展","摄影","广场舞","厕所","权哥","寻欢","拉屎","推油","破解","坏蛋大叔"}
        #pg=str(int(pg)+47)
        data = self.load_json(tag, pg)
        videos = []
        pagecount=data["pagecount"]
        #pagecount=str(int(pagecount)-47)
        limit=data["limit"]
        total=data["total"]
        arr=data["list"]
        '''videos.append({
            "vod_id": "https://video17.balecao.com/video/20220227/e0f64dfe84cbfe8c1367dfba2c689afd/index.m3u8",
            "vod_name": "",
            "vod_pic": "https://www.baidu.com/img/flexible/logo/pc/result.png",
            "vod_remarks": ""
        })'''
        for item in arr:
            vodname=item["vod_name"].replace(" ","")
            if any(word in vodname for word in ban_list):
                continue
            vod_id = item["vod_play_url"]
            baseId = vod_id.rsplit("/", 2)[1]
            if baseId in self.visited:
                continue
            else:
                self.visited.append(baseId)
            remarks=item["vod_id"]
            videos.append({
                "vod_id": vod_id,
                "group_id":item["vod_id"],
                "vod_name": pg+vodname,
                "vod_pic": item["vod_pic"],
                "vod_remarks": remarks
            })
        return {
            "list": videos,
            "page": pg,
            "pagecount": pagecount,
            "limit": limit,
            "total": total
        }
    def load_json(self, tag, pg, timeout=15):
        if str(tag)=="20" or str(tag)=="21":
            path = f"py/gdlsp/{tag}.json"
        else:
            path = f"py/gdlsp/{tag}/{pg}.json"
        # 先走 jsDelivr，失败再走 GitHub raw，谁通用谁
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
                return r.json()
            except Exception as e:
                last_err = e
                continue
        raise RuntimeError(f"全部源均失败: {last_err}")
    def detailContent(self, array):
        url = array[0]
        vod = {
            "vod_play_from": "线路",
            "vod_play_url": f"正片${url}"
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
          
