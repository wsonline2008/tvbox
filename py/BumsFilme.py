# coding=utf-8
#!/usr/bin/python
import sys
sys.path.append('..')
from base.spider import Spider
import json


class Spider(Spider):
    # BumsFilme德国: bumsfilme.com WP站54分类(6类全xhamster源无静态直链已剔除,余48),列表已爬成JSON存接口仓库 py/bumsfilme/data.json
    # 结构:{"categories":[{"id":"latest","name":"最新","count":50},
    #        {"id":"best","name":"最佳","count":50},
    #        {"id":分类slug,"name":中文分类名,"count":50}...48个],
    #       "items":[{vod_id(slug),vod_name(中文),vod_en(德语原题),vod_pic,vod_remarks(时长),
    #        vod_class(中文分类),cat_ids(latest/best/分类slug),
    #        vod_play_url(360p$mp4#720p$mp4 清晰度升序,默认播小的)}...]} 字段已瘦身
    # mp4 为 twincdn 直链无签名(详情iframe embed取<source data-res>),JSON直接存直链
    # 规则:主分类 最新/最佳,48分类放筛选(中文名),去掉推荐默认进最新
    BASES = [
        'https://down.nigx.cn/raw.githubusercontent.com/wsonline2008/tvbox/refs/heads/master/',
        'https://cdn.jsdelivr.net/gh/wsonline2008/tvbox@master/',
        'https://raw.githubusercontent.com/wsonline2008/tvbox/master/',
    ]
    _data = None
    _index = None

    def getName(self):
        return "BumsFilme德国"

    def init(self, extend=""):
        self.headers = {'User-Agent': 'Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 Chrome/120.0 Mobile Safari/537.36',
                        'Accept-Language': 'de-DE,de;q=0.9'}

    def isVideoFormat(self, url):
        return False

    def manualVideoCheck(self):
        return True

    def _load(self):
        if Spider._data is not None:
            return Spider._data
        for base in self.BASES:
            try:
                rsp = self.fetch(base + 'py/bumsfilme/data.json', headers=self.headers, timeout=15)
                Spider._data = json.loads(rsp.text)
                Spider._index = {str(i['vod_id']): i for i in Spider._data.get('items', [])}
                return Spider._data
            except Exception:
                continue
        return {'categories': [], 'items': []}

    def homeContent(self, filter):
        # 去掉推荐,默认进第一个分类(最新);48分类放筛选
        d = self._load()
        cats = [c for c in d.get('categories', []) if c.get('id') not in ('latest', 'best')]
        groups = [{'key': 'category', 'name': '分类',
                   'value': [{'n': '全部', 'v': ''}] +
                            [{'n': c['name'], 'v': c['id']} for c in cats]}] if cats else []
        return {'class': [{'type_id': 'latest', 'type_name': '最新'},
                          {'type_id': 'best', 'type_name': '最佳'}],
                'filters': {'latest': groups, 'best': groups}, 'list': []}

    def homeVideoContent(self):
        return {'list': []}

    def categoryContent(self, tid, pg, filter, extend):
        d = self._load()
        items = d.get('items', [])
        want = (extend or {}).get('category') or ''
        if want:
            # 选中筛选分类:显示该分类爬的50条
            items = [i for i in items if want in i.get('cat_ids', [])]
        elif tid in ('latest', 'best'):
            items = [i for i in items if tid in i.get('cat_ids', [])]
        # 本地JSON分类一次全部显示,不分页
        return {'list': items, 'page': 1, 'pagecount': 1,
                'limit': len(items), 'total': len(items)}

    def detailContent(self, ids):
        self._load()
        info = (Spider._index or {}).get(str(ids[0]))
        if not info:
            return {'list': []}
        vod = dict(info)
        vod['vod_play_from'] = 'BumsFilme德国'
        return {'list': [vod]}

    def searchContent(self, key, quick, pg='1'):
        d = self._load()
        kw = str(key).lower()
        hits = [i for i in d.get('items', [])
                if kw in i.get('vod_name', '').lower()
                or kw in i.get('vod_en', '').lower()
                or kw in i.get('vod_class', '').lower()]
        return {'list': hits, 'page': 1, 'pagecount': 1,
                'limit': len(hits), 'total': len(hits)}

    def playerContent(self, flag, id, vipFlags):
        header = {'User-Agent': self.headers['User-Agent'],
                  'Referer': 'https://bumsfilme.com/'}
        return {'parse': 0, 'playUrl': '', 'url': str(id), 'header': header}
