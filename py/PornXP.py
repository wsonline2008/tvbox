# coding=utf-8
# PornXPCosplay —— pxp.pink cosplay 标签全量爬成 JSON,爬虫只读 JSON 不直连原站
# 数据: py/pornxp/data.json
#   {"categories":[{"id":"latest","name":"最新"},{"id":"best","name":"最佳"}],
#    "filters":[{"id":<英文标签>,"name":<中文标签>,"count":n},...],
#    "items":[{"vod_id","vod_name"(中文标题),"vod_en","vod_pic","vod_remarks"(时长),
#              "vod_class","vod_time","vod_play_url"(清晰度升序 360p$..#720p$..#1080p$..),
#              "tags":[...],"dur_s","rank_new","rank_best"}]}
# 规则: 主分类只留最新/最佳,标签分类放筛选;去掉推荐,默认第一分类(最新);
#       多清晰度小到大,默认播小的。播放直链无签名过期参数(两次取址一致,实测)。
import sys
sys.path.append('..')
from base.spider import Spider
import json


class Spider(Spider):
    _cache = None

    def getName(self):
        return 'PornXPCosplay'

    def init(self, extend=''):
        self.headers = {'User-Agent': 'Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 Chrome/120.0 Mobile Safari/537.36'}

    def isVideoFormat(self, url):
        return False

    def manualVideoCheck(self):
        return True

    def _load(self):
        if Spider._cache is not None:
            return Spider._cache
        bases = [
            'https://down.nigx.cn/raw.githubusercontent.com/wsonline2008/tvbox/refs/heads/master/',
            'https://cdn.jsdelivr.net/gh/wsonline2008/tvbox@master/',
            'https://raw.githubusercontent.com/wsonline2008/tvbox/master/',
        ]
        for base in bases:
            try:
                rsp = self.fetch(base + 'py/pornxp/data.json', headers=self.headers)
                Spider._cache = json.loads(rsp.text)
                return Spider._cache
            except Exception as e:
                self.log(f'PornXP JSON加载失败 {base}: {e}')
        Spider._cache = {'categories': [], 'filters': [], 'items': []}
        return Spider._cache

    def _item(self, it):
        return {'vod_id': it['vod_id'], 'vod_name': it['vod_name'], 'vod_pic': it['vod_pic'],
                'vod_remarks': it['vod_remarks'], 'vod_class': it['vod_class']}

    def _sorted(self, tid):
        items = self._load().get('items', [])
        key = 'rank_best' if str(tid) == 'best' else 'rank_new'
        return sorted(items, key=lambda x: x.get(key, 10 ** 9))

    def homeContent(self, filter):
        d = self._load()
        cats = [{'type_id': c['id'], 'type_name': c['name']} for c in d.get('categories', [])] \
            or [{'type_id': 'latest', 'type_name': '最新'}, {'type_id': 'best', 'type_name': '最佳'}]
        f = [{'key': 'cat', 'name': '分类',
              'value': [{'n': '全部', 'v': ''}] +
                       [{'n': x['name'], 'v': x['id']} for x in d.get('filters', [])]},
             {'key': 'dur', 'name': '时长',
              'value': [{'n': '全部', 'v': ''}, {'n': '30分钟以上', 'v': '1800'},
                        {'n': '15-30分钟', 'v': '900-1800'}, {'n': '15分钟以内', 'v': '0-900'}]}]
        # 去掉推荐:默认显示第一个分类(最新)
        first = self.categoryContent(cats[0]['type_id'], '1', filter, {})
        return {'class': cats, 'filters': {c['type_id']: f for c in cats}, 'list': first['list']}

    def homeVideoContent(self):
        return {'list': [self._item(it) for it in self._sorted('latest')[:60]]}

    def categoryContent(self, tid, pg, filter, extend):
        items = self._sorted(tid)
        extend = extend or {}
        cat = extend.get('cat', '')
        if cat:
            items = [it for it in items if cat in it.get('tags', [])]
        dur = extend.get('dur', '')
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
        for it in self._load().get('items', []):
            if str(it['vod_id']) == vid:
                vod = self._item(it)
                vod['vod_play_from'] = 'PornXP'
                vod['vod_play_url'] = it['vod_play_url']
                return {'list': [vod]}
        return {'list': []}

    def searchContent(self, key, quick, pg='1'):
        key = (key or '').strip().lower()
        items = [self._item(it) for it in self._sorted('latest')
                 if key in it['vod_name'].lower() or key in it.get('vod_en', '').lower()]
        return {'list': items, 'page': 1, 'pagecount': 1, 'limit': len(items), 'total': len(items)}

    def playerContent(self, flag, id, vipFlags):
        return {'parse': 0, 'playUrl': '', 'url': id, 'header': self.headers}
