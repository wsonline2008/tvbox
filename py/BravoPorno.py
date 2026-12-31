# coding=utf-8
#!/usr/bin/python
import sys
sys.path.append('..')
from base.spider import Spider
import json


class Spider(Spider):
    # BravoPorno德国: bravoporno.net 主导航39分类 + 最新(/neue-pornofilme)/最佳(/top-pornofilme)
    # 每分类只爬50条,列表已爬成JSON存接口仓库 py/bravoporno/data.json,不直连原站
    # 结构:{"categories":[{"id":"latest","name":"最新","count":50},{"id":"best","name":"最佳","count":50},
    #        {"id":"<分类slug>","name":"中文分类","count":50}...共41],
    #       "items":[{vod_id(slug),vod_name(中文标题),vod_en(德文原标题),vod_pic(.webp封面),
    #        vod_remarks(时长),vod_class(中文分类),cat_ids,vod_play_url}...]} 字段已瘦身
    # 播放:详情JSON-LD contentUrl mp4无签名直链(多为360p,少数240/480/720/1080p);
    #       360p/480p变体HEAD探测Content-Length>0才加(0字节占位文件不少),清晰度升序默认播最小
    # 规则:主分类只留最新/最佳,39分类放中文筛选;去掉推荐默认进最新;封面 bravoporno.net/thumbs/*.webp
    #       (okhttp UA Range实测206)
    BASES = [
        'https://down.nigx.cn/raw.githubusercontent.com/wsonline2008/tvbox/refs/heads/master/',
        'https://cdn.jsdelivr.net/gh/wsonline2008/tvbox@master/',
        'https://raw.githubusercontent.com/wsonline2008/tvbox/master/',
    ]
    _data = None
    _index = None

    def getName(self):
        return "BravoPorno德国"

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
                rsp = self.fetch(base + 'py/bravoporno/data.json', headers=self.headers, timeout=15)
                Spider._data = json.loads(rsp.text)
                Spider._index = {str(i['vod_id']): i for i in Spider._data.get('items', [])}
                return Spider._data
            except Exception:
                continue
        return {'categories': [], 'items': []}

    def homeContent(self, filter):
        # 去掉推荐,默认进第一个分类(最新);主分类最新/最佳,39分类放筛选
        d = self._load()
        cats = d.get('categories', [])
        sub = [c for c in cats if c['id'] not in ('latest', 'best')]
        cat_filter = [{'key': 'cat', 'name': '分类', 'value':
            [{'n': '全部', 'v': ''}] + [{'n': c['name'], 'v': c['id']} for c in sub]}]
        return {'class': [{'type_id': 'latest', 'type_name': '最新'},
                          {'type_id': 'best', 'type_name': '最佳'}],
                'filters': {'latest': cat_filter, 'best': cat_filter}, 'list': []}

    def homeVideoContent(self):
        return {'list': []}

    def categoryContent(self, tid, pg, filter, extend):
        d = self._load()
        want = (extend or {}).get('cat') or tid
        items = [i for i in d.get('items', []) if want in i.get('cat_ids', [])]
        # 本地JSON分类一次全部显示,不分页
        return {'list': items, 'page': 1, 'pagecount': 1,
                'limit': len(items), 'total': len(items)}

    def detailContent(self, ids):
        self._load()
        info = (Spider._index or {}).get(str(ids[0]))
        if not info:
            return {'list': []}
        vod = dict(info)
        vod['vod_play_from'] = 'BravoPorno德国'
        return {'list': [vod]}

    def searchContent(self, key, quick, pg='1'):
        d = self._load()
        kw = str(key).lower()
        hits = [i for i in d.get('items', [])
                if kw in i.get('vod_name', '').lower() or kw in i.get('vod_en', '').lower()]
        return {'list': hits, 'page': 1, 'pagecount': 1,
                'limit': len(hits), 'total': len(hits)}

    def playerContent(self, flag, id, vipFlags):
        header = {'User-Agent': self.headers['User-Agent'],
                  'Referer': 'https://bravoporno.net/'}
        return {'parse': 0, 'playUrl': '', 'url': str(id), 'header': header}
