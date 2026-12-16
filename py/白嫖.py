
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
sys.path.append('..') 

class Spider(Spider):
    
    def init(self, extend="{}"):
        self.host = "https://www.kxgav.com"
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
            {"type_id": "21", "type_name": "21主播"},
            {"type_id": "22", "type_name": "22妻"},
            {"type_id": "23", "type_name": "23强"},
            {"type_id": "24", "type_name": "24亚无"},
            {"type_id": "25", "type_name": "25亚有"},
            {"type_id": "26", "type_name": "26中文"},
            {"type_id": "27", "type_name": "27口潮"},
            {"type_id": "28", "type_name": "28制服"},
            {"type_id": "29", "type_name": "29自群"},
            {"type_id": "30", "type_name": "30三"},
            {"type_id": "31", "type_name": "31同"},
            {"type_id": "32", "type_name": "32变"},
            {"type_id": "33", "type_name": "33卡通"},
            {"type_id": "35", "type_name": "35欧美"},
            {"type_id": "36", "type_name": "36动物"},
            {"type_id": "37", "type_name": "37推荐"}
                            ],
                 }
        return result

    def homeVideoContent(self):
        pass

    def categoryContent(self, tid, pg, filter, extend):
        tag = tid
        ban_list = {"偷拍", "摄像头", "酒店", "探花","抄底","厕拍","盜撮","寻花","足交","女厕","盗摄","偷窥"}
        urlstr=f'?pg={pg}&t={tag}' if int(pg)>1 else f'?t={tag}'
        data = self.getjson(self.host+'/api/json.php'+urlstr)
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
          
    def getpq(self, path):
        try:
            rsp = self.session.get(f'{path}', timeout=5).text
            return pq(rsp.encode('utf-8'))
        except Exception as e:
            print(f"请求失败: , {str(e)}")
            return None
    

