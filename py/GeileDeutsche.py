# coding=utf-8
#!/usr/bin/python
# GeileDeutsche德国 —— 列表爬成JSON(每分类50条),不直连原站列表
# 数据: py/geiledeutsche/data.json
#   {"categories":[{"id":"latest","name":"最新","count":50},{"id":"best","name":"最佳","count":50}],
#    "filters":[{"id":<分类slug>,"name":<中文分类>,"name_de":<德文>,"count":50},...30个],
#    "items":[{"vod_id"(slug),"vod_name"(中文标题),"vod_en"(德文原标题),"vod_pic"(jpg封面),
#              "vod_remarks"(时长),"vod_class"(中文分类),"cat_ranks":{分类id:名次},
#              "rank_new","rank_best","detail_url","vod_play_url"(全集$mp4直链)}]} 字段已瘦身
# 原站 geile-deutsche-pornos.com: 主分类 最新/neue-pornos、最佳/meistgesehene-pornos(最多观看),
#   30个 /kategorie/{slug}/ 分类放筛选;去掉推荐,默认进最新,整类一次显示不分页。
# 播放: 详情页 <source src> cdn.tr4cker.net/video/<token>.mp4,无签名查询参数,两次取址一致,
#   响应 Last-Modified 2022/Expires 2037/Cache-Control max-age=10年,判定永久直链直接存JSON;
#   只有一个清晰度。playerContent 对 mp4 直接返回,详情地址则实时抓 <source> 兜底。
# 封面 image.geile-deutsche-pornos.com/.../287/*.jpg 明文JPEG,okhttp UA 实测200。
import sys
sys.path.append('..')
from base.spider import Spider
import html as _html
import json
import re

BASE = 'https://geile-deutsche-pornos.com'
UA = ('Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 '
      '(KHTML, like Gecko) Chrome/120.0 Mobile Safari/537.36')


class Spider(Spider):
    _cache = None
    _index = None

    def getName(self):
        return 'GeileDeutsche德国'

    def init(self, extend=''):
        self.headers = {'User-Agent': UA, 'Accept-Language': 'de-DE,de;q=0.9'}

    def isVideoFormat(self, url):
        return False

    def manualVideoCheck(self):
        return True

    # ---------- 数据 ----------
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
                rsp = self.fetch(base + 'py/geiledeutsche/data.json', headers=self.headers)
                Spider._cache = json.loads(rsp.text)
                Spider._index = {str(i['vod_id']): i for i in Spider._cache.get('items', [])}
                return Spider._cache
            except Exception:
                continue
        Spider._cache = {'categories': [], 'filters': [], 'items': []}
        Spider._index = {}
        return Spider._cache

    def _item(self, it):
        return {'vod_id': it['vod_id'], 'vod_name': it['vod_name'], 'vod_pic': it.get('vod_pic', ''),
                'vod_remarks': it.get('vod_remarks', ''), 'vod_class': it.get('vod_class', '')}

    def _main_list(self, tid):
        key = 'rank_best' if str(tid) == 'best' else 'rank_new'
        items = [it for it in self._load().get('items', []) if it.get(key) is not None]
        return sorted(items, key=lambda x: x[key])

    def _cat_list(self, cat):
        items = [it for it in self._load().get('items', []) if cat in it.get('cat_ranks', {})]
        return sorted(items, key=lambda x: x['cat_ranks'][cat])

    # ---------- 接口 ----------
    def homeContent(self, filter):
        d = self._load()
        cats = [{'type_id': c['id'], 'type_name': c['name']} for c in d.get('categories', [])] \
            or [{'type_id': 'latest', 'type_name': '最新'}, {'type_id': 'best', 'type_name': '最佳'}]
        f = [{'key': 'cat', 'name': '分类',
              'value': [{'n': '全部', 'v': ''}] +
                       [{'n': x['name'], 'v': x['id']} for x in d.get('filters', [])]}]
        # 去掉推荐,默认显示第一个分类(最新)
        return {'class': cats, 'filters': {c['type_id']: f for c in cats}, 'list': []}

    def homeVideoContent(self):
        return {'list': []}

    def categoryContent(self, tid, pg, filter, extend):
        extend = extend or {}
        cat = extend.get('cat', '')
        if cat:
            items = self._cat_list(cat)
        elif str(tid) in ('latest', 'best'):
            items = self._main_list(tid)
        else:
            items = self._cat_list(str(tid))
        # 本地JSON分类一次全部显示,不分页
        return {'list': [self._item(it) for it in items], 'page': 1, 'pagecount': 1,
                'limit': len(items), 'total': len(items)}

    def detailContent(self, ids):
        self._load()
        info = (Spider._index or {}).get(str(ids[0]))
        if not info:
            return {'list': []}
        vod = self._item(info)
        vod['vod_en'] = info.get('vod_en', '')
        vod['vod_play_from'] = 'GeileDeutsche'
        # mp4 为永久直链已存JSON;缺失时退回详情地址由 playerContent 实时取
        vod['vod_play_url'] = info.get('vod_play_url') or ('全集$' + info.get('detail_url', ''))
        return {'list': [vod]}

    def searchContent(self, key, quick, pg='1'):
        kw = str(key or '').strip().lower()
        hits = [self._item(it) for it in self._load().get('items', [])
                if kw in it.get('vod_name', '').lower() or kw in it.get('vod_en', '').lower()]
        return {'list': hits, 'page': 1, 'pagecount': 1,
                'limit': len(hits), 'total': len(hits)}

    def playerContent(self, flag, id, vipFlags):
        url = str(id or '').strip()
        header = {'User-Agent': UA, 'Referer': BASE + '/'}
        if '.mp4' in url:
            return {'parse': 0, 'playUrl': '', 'url': url, 'header': header}
        # id 是详情地址:实时抓 <source src> 的 mp4 兜底
        try:
            rsp = self.fetch(url, headers=dict(self.headers, Referer=BASE + '/neue-pornos'),
                             timeout=15)
            m = re.search(r'<source src="([^"]+\.mp4[^"]*)"', rsp.text) or \
                re.search(r'https://[^\s"\'<>]+\.mp4[^\s"\'<>]*', rsp.text)
            if m:
                header['Referer'] = url
                return {'parse': 0, 'playUrl': '',
                        'url': _html.unescape(m.group(1) if m.lastindex else m.group(0)),
                        'header': header}
        except Exception:
            pass
        return {'parse': 1, 'playUrl': '', 'url': url, 'header': header}
