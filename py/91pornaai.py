# coding=utf-8
#!/usr/bin/python
# 91PornaAI短剧: 91porna.com搜索ai最新20,每分类20条,列表爬成JSON存接口仓库 py/91pornaai/data.json,不直连原站列单
# 结构:{"categories":[{"id":"latest","name":"最新","count":20},...],
#       "items":[{vod_id,vod_name(中文标题),vod_en(原标题),vod_pic,vod_remarks(时长),
#        vod_class,cat_ids,cat_ranks,detail_url}...]} 字段已瘦身
# 播放:playerContent实时POST /api/videos/<id>/playback取streams.main,带CDN鉴权头;auth_key签名不入JSON
# 规则:主分类最新/最佳(或AI短剧),分类放筛选;去掉推荐默认进第一个分类;
#       每分类前20封面本地化走jsDelivr py/91pornaai/img/,其余原链+UA后缀
import sys
sys.path.append('..')
from base.spider import Spider
import html
import json
import re

UA = ('Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 '
      '(KHTML, like Gecko) Chrome/120.0 Mobile Safari/537.36')
BASE = 'https://91porna.com/'


class Spider(Spider):
    BASES = [
        'https://down.nigx.cn/raw.githubusercontent.com/wsonline2008/tvbox/refs/heads/master/',
        'https://cdn.jsdelivr.net/gh/wsonline2008/tvbox@master/',
        'https://raw.githubusercontent.com/wsonline2008/tvbox/master/',
    ]
    _data = None
    _index = None

    def getName(self):
        return "91PornaAI短剧"

    def init(self, extend=""):
        self.headers = {'User-Agent': UA, 'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8'}

    def isVideoFormat(self, url):
        return False

    def manualVideoCheck(self):
        return True

    def _load(self):
        if Spider._data is not None:
            return Spider._data
        for base in self.BASES:
            try:
                rsp = self.fetch(base + 'py/91pornaai/data.json', headers=self.headers, timeout=15)
                Spider._data = json.loads(rsp.text)
                Spider._index = {str(i['vod_id']): i for i in Spider._data.get('items', [])}
                return Spider._data
            except Exception:
                continue
        return {'categories': [], 'items': []}

    def _get(self, url):
        for _ in range(2):
            try:
                t = self.fetch(url, headers=dict(self.headers, Referer=BASE), timeout=30).text
                if t:
                    return t
            except Exception:
                pass
        return ''

    def _resolve(self, url):
        vid = re.search(r'video_key=(\d+)', url)
        if not vid: return [], {}
        rsp = self.post('https://91porna.com/api/videos/%s/playback' % vid.group(1),
                        data='{}', headers=dict(self.headers, Referer=url,
                        **{'Content-Type': 'application/json'}), timeout=20)
        d = (json.loads(rsp.text).get('data') or {})
        main = (d.get('streams') or {}).get('main') or ''
        cdn = d.get('cdn') or {}; extra = {}
        if cdn.get('authKey'):
            extra[cdn['authKey']] = cdn.get('authValue', '')
            extra['x-cdn-app'] = cdn.get('app', '')
        return ([('播放', main)] if main else []), extra

    def homeContent(self, filter):
        d = self._load()
        cats = d.get('categories', [])
        cat_filter = [{'key': 'cat', 'name': '分类', 'value':
            [{'n': '全部', 'v': ''}] + [{'n': c['name'], 'v': c['id']} for c in cats]}]
        return {'class': [{'type_id': c['id'], 'type_name': c['name']} for c in cats],
                'filters': {c['id']: cat_filter for c in cats}, 'list': []}

    def homeVideoContent(self):
        return {'list': []}

    def categoryContent(self, tid, pg, filter, extend):
        d = self._load()
        want = (extend or {}).get('cat') or tid
        items = [i for i in d.get('items', []) if want in i.get('cat_ids', [])]
        items.sort(key=lambda i: i.get('cat_ranks', {}).get(want, 999))
        return {'list': items, 'page': 1, 'pagecount': 1,
                'limit': len(items), 'total': len(items)}

    def detailContent(self, ids):
        self._load()
        info = (Spider._index or {}).get(str(ids[0]))
        if not info:
            return {'list': []}
        vod = dict(info)
        vod['vod_play_from'] = '91PornaAI短剧'
        vod['vod_play_url'] = '播放$' + info.get('detail_url', '')
        return {'list': [vod]}

    def searchContent(self, key, quick, pg='1'):
        d = self._load()
        kw = str(key).lower()
        hits = [i for i in d.get('items', [])
                if kw in i.get('vod_name', '').lower() or kw in (i.get('vod_en') or '').lower()]
        return {'list': hits, 'page': 1, 'pagecount': 1,
                'limit': len(hits), 'total': len(hits)}

    def playerContent(self, flag, id, vipFlags):
        url = str(id or '').strip()
        header = {'User-Agent': UA, 'Referer': BASE}
        if re.search(r'\.(mp4|m3u8)(\?|$)', url):
            return {'parse': 0, 'playUrl': '', 'url': url, 'header': header}
        try:
            quals, extra = self._resolve(url)
        except Exception:
            quals, extra = [], {}
        header.update(extra or {})
        header['Referer'] = url
        if quals:
            flat = []
            for label, src in quals:
                flat += [label, src]
            return {'parse': 0, 'playUrl': '', 'url': flat, 'header': header}
        return {'parse': 1, 'playUrl': '', 'url': url, 'header': header}
