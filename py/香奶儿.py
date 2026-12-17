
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

class Spider(Spider):
    visited = []
    BASE_DIR = Path(__file__).resolve().parent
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
        {"type_id": "20", "type_name": "20国0"},
        {"type_id": "21", "type_name": "21偷"},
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
        pass

    def categoryContent(self, tid, pg, filter, extend):
        tag = tid
        ban_list = {"偷拍", "摄像头", "酒店", "探花","抄底","厕拍","盜撮","寻花","足交","女厕","盗摄","偷窥","写真","黑虎","宾馆","公厕","漫展","unwanted","摄影","广场舞","厕所","权哥","寻欢","拉屎"}
        data = {}
        GDLSP_DIR = self.BASE_DIR / "gdlsp"
        GDLSP_DIR = GDLSP_DIR / tag
        json_path = GDLSP_DIR / f"{pg}.json"
        with open(json_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        videos = []
        pagecount=data["pagecount"]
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
          
