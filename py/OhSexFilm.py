# coding=utf-8
#!/usr/bin/python
import sys
sys.path.append('..')
from base.spider import Spider
import json
import re


class Spider(Spider):
    # OhSexFilm德国: ohsexfilm.com,列表已爬成JSON存接口仓库 py/ohsexfilm/data.json
    # 每分类50条:主 最新(/sex-filme/)/最佳(/top-sexfilme/),9分类放筛选
    # (reif熟女/oralsex口交/anal肛交/voyeur偷窥/amateur素人/gruppensex群交/
    #  interracial跨种族/vintage-porno复古/webcam-porno网络摄像头)
    # 结构:{"categories":[{"id","name","count"}...],
    #       "items":[{vod_id(slug-id),vod_name(中文),vod_en(德文原标题),vod_pic,
    #        vod_remarks(时长),vod_class,cat_ids,vod_play_url(全集$mp4直链)}...]} 字段已瘦身
    # 详情 flashvars video_url mp4无签名(302到CDN)已直存JSON;个别取不到的存详情地址,
    # playerContent 实时抓详情解析兜底。封面 cdn.ohsexfilm.com jpg okhttp实测200
    # 规则:去掉推荐默认进最新,分类中文筛选,标题翻译中文
    CATS = [('reif', '熟女'), ('oralsex', '口交'), ('anal', '肛交'),
            ('voyeur', '偷窥'), ('amateur', '素人'), ('gruppensex', '群交'),
            ('interracial', '跨种族'), ('vintage-porno', '复古'),
            ('webcam-porno', '网络摄像头')]
    BASES = [
        'https://down.nigx.cn/raw.githubusercontent.com/wsonline2008/tvbox/refs/heads/master/',
        'https://cdn.jsdelivr.net/gh/wsonline2008/tvbox@master/',
        'https://raw.githubusercontent.com/wsonline2008/tvbox/master/',
    ]
    _data = None
    _index = None

    def getName(self):
        return "OhSexFilm德国"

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
                rsp = self.fetch(base + 'py/ohsexfilm/data.json', headers=self.headers, timeout=15)
                Spider._data = json.loads(rsp.text)
                Spider._index = {str(i['vod_id']): i for i in Spider._data.get('items', [])}
                return Spider._data
            except Exception:
                continue
        return {'categories': [], 'items': []}

    def homeContent(self, filter):
        # 去掉推荐,默认进第一个分类(最新);9分类放筛选
        cat_filter = [{'key': 'cat', 'name': '分类', 'value':
            [{'n': '全部', 'v': ''}] + [{'n': n, 'v': slug} for slug, n in self.CATS]}]
        return {'class': [{'type_id': 'latest', 'type_name': '最新'},
                          {'type_id': 'best', 'type_name': '最佳'}],
                'filters': {'latest': cat_filter, 'best': cat_filter}, 'list': []}

    def homeVideoContent(self):
        return {'list': []}

    def categoryContent(self, tid, pg, filter, extend):
        d = self._load()
        items = d.get('items', [])
        cat = (extend or {}).get('cat') or ''
        want = cat if cat else str(tid)
        items = [i for i in items if want in i.get('cat_ids', [])]
        # 本地JSON分类一次全部显示,不分页
        return {'list': items, 'page': 1, 'pagecount': 1,
                'limit': len(items), 'total': len(items)}

    def detailContent(self, ids):
        self._load()
        info = (Spider._index or {}).get(str(ids[0]))
        if not info:
            return {'list': []}
        vod = dict(info)
        vod['vod_play_from'] = 'OhSexFilm德国'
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
                  'Referer': 'https://www.ohsexfilm.com/'}
        url = str(id)
        if '.mp4' in url:
            return {'parse': 0, 'playUrl': '', 'url': url, 'header': header}
        # id 是详情地址,实时抓 flashvars video_url 兜底
        try:
            rsp = self.fetch(url, headers=self.headers, timeout=15)
            m = re.search(r"video_url:\s*'([^']+)'", rsp.text)
            if m:
                header['Referer'] = url
                return {'parse': 0, 'playUrl': '', 'url': m.group(1).replace('&amp;', '&'),
                        'header': header}
        except Exception:
            pass
        return {'parse': 1, 'playUrl': '', 'url': url, 'header': header}
