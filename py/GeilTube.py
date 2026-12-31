# coding=utf-8
#!/usr/bin/python
import sys
sys.path.append('..')
from base.spider import Spider
import json


class Spider(Spider):
    # GeilTube德国: geiltubexxx.com 无显式分类/标签(导航仅 Beliebte/Lange/Random,
    # 详情页无分类标签,仅页脚 /xxx/ SEO链接),主分类 最新/最热/最长,无筛选
    # 每分类只爬50条,列表已爬成JSON存接口仓库 py/geiltube/data.json,不直连原站
    # 结构:{"categories":[{"id":"latest","name":"最新","count":50},
    #        {"id":"hottest","name":"最热","count":50},
    #        {"id":"longest","name":"最长","count":50}],
    #       "items":[{vod_id(数字id),vod_name(中文标题),vod_en(德文原标题),vod_pic,
    #        vod_remarks(时长),vod_class(德国),cat_ids,vod_play_url}...]} 字段已瘦身
    # 播放:vod_play_url 存站内 https://www.geiltubexxx.com/videos/{id}/{slug}.mp4
    #       该URL 302到CDN签名直链(过期约2027-01),播放时跳转,不存签名地址
    # 规则:去掉推荐默认进最新;封面 www.geiltubexxx.com/media/videos/...jpg
    #       (okhttp UA Range实测206);列表卡片时长/封面齐全
    BASES = [
        'https://down.nigx.cn/raw.githubusercontent.com/wsonline2008/tvbox/refs/heads/master/',
        'https://cdn.jsdelivr.net/gh/wsonline2008/tvbox@master/',
        'https://raw.githubusercontent.com/wsonline2008/tvbox/master/',
    ]
    _data = None
    _index = None

    def getName(self):
        return "GeilTube德国"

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
                rsp = self.fetch(base + 'py/geiltube/data.json', headers=self.headers, timeout=15)
                Spider._data = json.loads(rsp.text)
                Spider._index = {str(i['vod_id']): i for i in Spider._data.get('items', [])}
                return Spider._data
            except Exception:
                continue
        return {'categories': [], 'items': []}

    def homeContent(self, filter):
        # 去掉推荐,默认进第一个分类(最新);无分类/标签,不设筛选
        return {'class': [{'type_id': 'latest', 'type_name': '最新'},
                          {'type_id': 'hottest', 'type_name': '最热'}],
                'filters': {}, 'list': []}

    def homeVideoContent(self):
        return {'list': []}

    def categoryContent(self, tid, pg, filter, extend):
        d = self._load()
        items = [i for i in d.get('items', []) if tid in i.get('cat_ids', [])]
        # 本地JSON分类一次全部显示,不分页
        return {'list': items, 'page': 1, 'pagecount': 1,
                'limit': len(items), 'total': len(items)}

    def detailContent(self, ids):
        self._load()
        info = (Spider._index or {}).get(str(ids[0]))
        if not info:
            return {'list': []}
        vod = dict(info)
        vod['vod_play_from'] = 'GeilTube德国'
        return {'list': [vod]}

    def searchContent(self, key, quick, pg='1'):
        d = self._load()
        kw = str(key).lower()
        hits = [i for i in d.get('items', [])
                if kw in i.get('vod_name', '').lower() or kw in i.get('vod_en', '').lower()]
        return {'list': hits, 'page': 1, 'pagecount': 1,
                'limit': len(hits), 'total': len(hits)}

    def playerContent(self, flag, id, vipFlags):
        # id 是站内 .mp4 地址,302 到 CDN 签名直链,播放器跟随跳转
        header = {'User-Agent': self.headers['User-Agent'],
                  'Referer': 'https://www.geiltubexxx.com/'}
        return {'parse': 0, 'playUrl': '', 'url': str(id), 'header': header}
