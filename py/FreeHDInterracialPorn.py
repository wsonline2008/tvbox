# coding=utf-8
import sys
sys.path.append('..')
from base.spider import Spider
import json


class Spider(Spider):
    # FreeHDInterracialPorn 免费管站，数据爬成JSON（标题已译中文）
    # 原站分类为自动生成垃圾分类（216个多数极少条目），改用时长筛选

    def getName(self):
        return 'FreeHDInterracialPorn跨种族'

    def init(self, extend=''):
        self.headers = {'User-Agent': 'Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 Chrome/120.0 Mobile Safari/537.36'}

    def isVideoFormat(self, url):
        return False

    def manualVideoCheck(self):
        return True

    _cache = None

    def _load(self):
        if Spider._cache is not None:
            return Spider._cache
        bases = [
            'https://cdn.jsdelivr.net/gh/wsonline2008/tvbox@master/',
            'https://down.nigx.cn/raw.githubusercontent.com/wsonline2008/tvbox/refs/heads/master/',
            'https://raw.githubusercontent.com/wsonline2008/tvbox/master/',
        ]
        for base in bases:
            try:
                rsp = self.fetch(base + 'py/freehdinterracialporn/1.json', headers=self.headers)
                Spider._cache = json.loads(rsp.text)
                return Spider._cache
            except Exception as e:
                self.log(f'FreeHD JSON加载失败 {base}: {e}')
        Spider._cache = {'latest': [], 'hot': []}
        return Spider._cache

    def _item(self, it):
        return {'vod_id': it['vod_id'], 'vod_name': it['vod_name'], 'vod_pic': it['vod_pic'],
                'vod_remarks': it['vod_remarks'], 'vod_class': it['vod_class']}

    def homeContent(self, filter):
        f = [{'key': 'dur', 'name': '时长', 'value': [
            {'n': '全部', 'v': ''}, {'n': '20分钟以上', 'v': '1200'},
            {'n': '10分钟以上', 'v': '600'}, {'n': '5-10分钟', 'v': '300-600'},
            {'n': '5分钟以内', 'v': '0-300'}]}]
        return {'class': [{'type_id': 'latest', 'type_name': '最新'},
                          {'type_id': 'hot', 'type_name': '最热'}],
                'filters': {'latest': f, 'hot': f}, 'list': []}

    def homeVideoContent(self):
        return {'list': [self._item(it) for it in self._load()['latest'][:60]]}

    def categoryContent(self, tid, pg, filter, extend):
        items = self._load().get(str(tid), [])
        dur = (extend or {}).get('dur', '')
        if dur:
            if '-' in dur:
                lo, hi = dur.split('-')
                items = [it for it in items if int(lo) <= it.get('dur_s', 0) < int(hi)]
            else:
                items = [it for it in items if it.get('dur_s', 0) >= int(dur)]
        return {'list': [self._item(it) for it in items], 'page': 1, 'pagecount': 1,
                'limit': len(items), 'total': len(items)}

    def detailContent(self, ids):
        vid = str(ids[0])
        for it in self._load()['latest']:
            if it['vod_id'] == vid:
                vod = self._item(it)
                vod['vod_play_from'] = 'FreeHD'
                vod['vod_play_url'] = it['vod_play_url']
                return {'list': [vod]}
        return {'list': []}

    def searchContent(self, key, quick, pg='1'):
        key = (key or '').strip()
        items = [self._item(it) for it in self._load()['latest'] if key in it['vod_name']]
        return {'list': items, 'page': 1, 'pagecount': 1, 'limit': len(items), 'total': len(items)}

    def playerContent(self, flag, id, vipFlags):
        return {'parse': 0, 'url': id, 'header': self.headers}
