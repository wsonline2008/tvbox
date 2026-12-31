# coding=utf-8
#!/usr/bin/python
import sys
sys.path.append('..')
from base.spider import Spider
import json
import re


class Spider(Spider):
    # MondeGay: superporn.com/fr/gay 只有 Gay 分类,排序 最新/趋势/热门 24条/页
    # 每分类只爬50条:最新50+热门50,列表已爬成JSON存接口仓库 py/mondegay/data.json
    # 结构:{"categories":[{"id":"latest","name":"最新","count":50},
    #        {"id":"popular","name":"热门","count":50}],
    #       "items":[{vod_id(slug),vod_name(中文),vod_en(原标题),vod_pic,vod_remarks(时长),
    #        vod_class(同志),cat_ids,vod_play_url(全集$详情地址)}...]} 字段已瘦身
    # mp4 地址带 secure 签名约24h过期,JSON只存详情地址,playerContent 实时抓详情取 mp4
    # 规则:主分类 最新/热门,去掉推荐默认进最新;封面原 img*.superporn.com 主机
    #       (okhttp UA 实测200,不可改 img. 主机否则404)
    BASES = [
        'https://down.nigx.cn/raw.githubusercontent.com/wsonline2008/tvbox/refs/heads/master/',
        'https://cdn.jsdelivr.net/gh/wsonline2008/tvbox@master/',
        'https://raw.githubusercontent.com/wsonline2008/tvbox/master/',
    ]
    _data = None
    _index = None

    def getName(self):
        return "MondeGay"

    def init(self, extend=""):
        self.headers = {'User-Agent': 'Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 Chrome/120.0 Mobile Safari/537.36',
                        'Accept-Language': 'fr-FR,fr;q=0.9'}

    def isVideoFormat(self, url):
        return False

    def manualVideoCheck(self):
        return True

    def _load(self):
        if Spider._data is not None:
            return Spider._data
        for base in self.BASES:
            try:
                rsp = self.fetch(base + 'py/mondegay/data.json', headers=self.headers, timeout=15)
                Spider._data = json.loads(rsp.text)
                Spider._index = {str(i['vod_id']): i for i in Spider._data.get('items', [])}
                return Spider._data
            except Exception:
                continue
        return {'categories': [], 'items': []}

    def homeContent(self, filter):
        # 去掉推荐,默认进第一个分类(最新)
        return {'class': [{'type_id': 'latest', 'type_name': '最新'},
                          {'type_id': 'popular', 'type_name': '热门'}],
                'filters': {}, 'list': []}

    def homeVideoContent(self):
        return {'list': []}

    def categoryContent(self, tid, pg, filter, extend):
        d = self._load()
        items = d.get('items', [])
        if tid in ('latest', 'popular'):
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
        vod['vod_play_from'] = 'MondeGay'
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
                  'Referer': 'https://www.superporn.com/'}
        url = str(id)
        if '.mp4' in url:
            return {'parse': 0, 'playUrl': '', 'url': url, 'header': header}
        # id 是详情地址,实时抓取带24h签名的 mp4(只有一个清晰度)
        try:
            rsp = self.fetch(url, headers=dict(self.headers, Referer='https://www.superporn.com/fr/gay'),
                             timeout=15)
            m = re.search(r'https://[^\s"\'<>]+\.mp4[^\s"\'<>]*', rsp.text)
            if m:
                header['Referer'] = url
                return {'parse': 0, 'playUrl': '', 'url': m.group(0).replace('&amp;', '&'),
                        'header': header}
        except Exception:
            pass
        return {'parse': 1, 'playUrl': '', 'url': url, 'header': header}
