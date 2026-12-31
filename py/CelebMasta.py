# coding=utf-8
#!/usr/bin/python
import sys
sys.path.append('..')
from base.spider import Spider
import json
import zlib


class Spider(Spider):
    # CelebMasta艳照门 数据已爬成JSON存接口仓库 py/celebmasta/，标题/分类中文，不直连原站
    # 15分类各前150条 + 最新150 + 最佳150(原站无最佳/热门排序，最佳取longest最长)
    # 播放为 source.mp4 全长直链(preview不取)，单清晰度
    CATS = [('nude', '裸体'), ('boobs', '胸部'), ('sex-scene', '性爱场景'), ('ass', '臀部'),
            ('bikini', '比基尼'), ('cleavage', '乳沟'), ('thong', '丁字裤'),
            ('see-through', '透视'), ('bush', '阴毛'), ('lesbian', '女同'),
            ('underwear', '内衣'), ('tv-shows', '电视剧'), ('red-carpet', '红毯'),
            ('commercials', '广告'), ('music-videos', '音乐视频')]
    SPECIAL = [('new', '最新'), ('best', '最佳')]
    BASES = [
        'https://down.nigx.cn/raw.githubusercontent.com/wsonline2008/tvbox/refs/heads/master/',
        'https://cdn.jsdelivr.net/gh/wsonline2008/tvbox@master/',
        'https://raw.githubusercontent.com/wsonline2008/tvbox/master/',
    ]
    _cache = {}

    def getName(self):
        return "CelebMasta艳照门"

    def init(self, extend=""):
        self.headers = {'User-Agent': 'Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 Chrome/120.0 Mobile Safari/537.36'}

    def isVideoFormat(self, url):
        return False

    def manualVideoCheck(self):
        return True

    def _load(self, path):
        if path in self._cache:
            return self._cache[path]
        for base in self.BASES:
            try:
                rsp = self.fetch(base + path, headers=self.headers)
                data = json.loads(rsp.text)
                self._cache[path] = data
                return data
            except Exception:
                continue
        return []

    def _pic(self, items):
        # photos.celebmasta.com 对 okhttp UA 返回403，APP Glide走OkHttp；vod_pic追加@User-Agent=由ImgUtil解析带浏览器UA
        out = []
        for x in items:
            x = dict(x)
            if x.get('vod_pic') and '@User-Agent=' not in x['vod_pic']:
                x['vod_pic'] += '@User-Agent=Mozilla/5.0'
            out.append(x)
        return out

    def homeContent(self, filter):
        # 主分类只留最新/最佳，15分类中文名放筛选；无推荐，默认第一分类(最新)
        result = {'class': [], 'filters': {}, 'list': []}
        for tid, name in self.SPECIAL:
            result['class'].append({'type_id': tid, 'type_name': name})
        cat_filter = [{'key': 'cat', 'name': '分类', 'value':
            [{'n': '全部', 'v': ''}] + [{'n': n, 'v': slug} for slug, n in self.CATS]}]
        for tid, _ in self.SPECIAL:
            result['filters'][tid] = cat_filter
        return result

    def homeVideoContent(self):
        return {'list': []}

    def categoryContent(self, tid, pg, filter, extend):
        pg = int(pg)
        extend = extend or {}
        slug = extend.get('cat') or str(tid)
        items = self._load(f'py/celebmasta/{slug}.json')
        per = 60
        total = len(items)
        pagecount = max(1, (total + per - 1) // per)
        return {'list': self._pic(items[(pg - 1) * per: pg * per]), 'page': pg,
                'pagecount': pagecount, 'limit': per, 'total': total}

    def detailContent(self, ids):
        vod_id = str(ids[0])
        head = vod_id.split('/')[0]
        shard = int(head) % 20 if head.isdigit() else zlib.crc32(vod_id.encode()) % 20
        data = self._load(f'py/celebmasta/detail/{shard}.json')
        info = data.get(vod_id, {}) if isinstance(data, dict) else {}
        vod = {
            'vod_id': vod_id,
            'vod_name': info.get('vod_name', vod_id),
            'vod_pic': (info.get('vod_pic', '') + '@User-Agent=Mozilla/5.0') if info.get('vod_pic') else '',
            'vod_remarks': info.get('vod_remarks', ''),
            'vod_class': info.get('vod_class', ''),
            'vod_play_from': 'CelebMasta艳照门',
            'vod_play_url': info.get('vod_play_url', ''),
        }
        return {'list': [vod]}

    def searchContent(self, key, quick, pg='1'):
        pg = int(pg)
        items = self._load('py/celebmasta/search.json')
        kw = str(key).lower()
        hits = [x for x in items if kw in x.get('vod_name', '').lower()
                or kw in x.get('vod_class', '').lower()]
        per = 60
        total = len(hits)
        pagecount = max(1, (total + per - 1) // per)
        return {'list': self._pic(hits[(pg - 1) * per: pg * per]), 'page': pg,
                'pagecount': pagecount, 'limit': per, 'total': total}

    def playerContent(self, flag, id, vipFlags):
        url = str(id).partition('|')[0]
        header = {'User-Agent': self.headers['User-Agent'],
                  'Referer': 'https://celebmasta.com/'}
        return {'parse': 0, 'playUrl': '', 'url': url, 'header': header}
