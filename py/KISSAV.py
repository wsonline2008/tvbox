# coding=utf-8
import sys
sys.path.append('..')
from base.spider import Spider
import json


class Spider(Spider):
    # KISSAV 无码（数据已爬成 JSON 放接口仓库，手机连不上原站也能看）
    # 新作全部过滤有码/破解后只剩无码，封面 .bnc 由 APP 解密

    def getName(self):
        return 'KISSAV'

    def init(self, extend=''):
        self.host = 'https://kissavs.com'
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Linux; Android 11) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Mobile Safari/537.36',
            'Referer': self.host + '/',
        }

    def isVideoFormat(self, url):
        return False

    def manualVideoCheck(self):
        return True

    _json_cache = None

    def _load_json(self):
        if Spider._json_cache is not None:
            return Spider._json_cache
        bases = [
            'https://down.nigx.cn/raw.githubusercontent.com/wsonline2008/tvbox/refs/heads/master/',
            'https://cdn.jsdelivr.net/gh/wsonline2008/tvbox@master/',
            'https://raw.githubusercontent.com/wsonline2008/tvbox/master/',
        ]
        for base in bases:
            try:
                rsp = self.fetch(base + 'py/kissav/1.json', headers=self.headers)
                data = json.loads(rsp.text)
                Spider._json_cache = data.get('list', [])
                return Spider._json_cache
            except Exception as e:
                self.log(f"KISSAV JSON加载失败 {base}: {e}")
        Spider._json_cache = []
        return Spider._json_cache

    def _item(self, it):
        return {
            'vod_id': str(it.get('vod_id', '')),
            'vod_name': it.get('vod_name', ''),
            'vod_pic': it.get('vod_pic', ''),
            'vod_remarks': it.get('vod_remarks', ''),
            'vod_class': it.get('vod_class', ''),
            'group_id': str(it.get('group_id', it.get('vod_id', ''))),
        }

    def homeContent(self, filter):
        result = {'class': [{'type_id': 'uncensored', 'type_name': '无码'}], 'list': []}
        try:
            result['list'] = self.homeVideoContent()['list']
        except Exception as e:
            self.log(f"KISSAV首页获取出错: {e}")
        return result

    def homeVideoContent(self):
        return {'list': [self._item(it) for it in self._load_json()[:60]]}

    def categoryContent(self, tid, pg, filter, extend):
        items = self._load_json()
        return {
            'list': [self._item(it) for it in items],
            'page': 1,
            'pagecount': 1,
            'limit': len(items),
            'total': len(items),
        }

    def detailContent(self, ids):
        vid = str(ids[0])
        for it in self._load_json():
            if str(it.get('vod_id')) == vid:
                return {'list': [it]}
        return {'list': []}

    def searchContent(self, key, quick, pg='1'):
        key = (key or '').strip().lower()
        videos = [self._item(it) for it in self._load_json()
                  if key in str(it.get('vod_name', '')).lower()
                  or key in str(it.get('vod_id', '')).lower()]
        return {
            'list': videos,
            'page': 1,
            'pagecount': 1,
            'limit': len(videos),
            'total': len(videos),
        }

    def playerContent(self, flag, id, vipFlags):
        return {
            'parse': 0,
            'url': id,
            'header': {'Referer': self.host + '/', 'User-Agent': self.headers['User-Agent']},
        }

    def localProxy(self, param):
        return None

    def destroy(self):
        pass
