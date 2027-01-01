# coding=utf-8
# AI成人高清中文 —— 读 JSON 版爬虫(xxnet104 batch3)
# 数据: py/ms606/data.json {categories:[{id,name}], items:[{vod_id,vod_name,vod_pic,vod_remarks,vod_class,cat_id,vod_play_url}]}
# 规则: 去掉推荐,主分类为前两个分类,其余分类放筛选;每分类20条;封面已本地化走 jsDelivr;
#       多清晰度已小到大排,默认播小的;字段已瘦身。
import sys, json
sys.path.append('..')
from base.spider import Spider as BaseSpider

BASES = ['https://cdn.jsdelivr.net/gh/wsonline2008/tvbox@master/',
         'https://raw.githubusercontent.com/wsonline2008/tvbox/master/',
         'https://down.nigx.cn/raw.githubusercontent.com/wsonline2008/tvbox/refs/heads/master/']

class Spider(BaseSpider):
    _data = None
    def getName(self):
        return 'AI成人高清中文'
    def init(self, extend=''):
        self.headers = {'User-Agent': 'Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 Chrome/120.0 Mobile Safari/537.36'}
    def isVideoFormat(self, url):
        return False
    def manualVideoCheck(self):
        return True
    def _load(self):
        if Spider._data:
            return Spider._data
        for b in BASES:
            try:
                r = self.fetch(b + 'py/ms606/data.json', headers=self.headers)
                Spider._data = json.loads(r.text)
                return Spider._data
            except Exception:
                continue
        return {'categories': [], 'items': []}
    def homeContent(self, filter):
        d = self._load()
        cats = d.get('categories') or [{'id': 'all', 'name': '全部'}]
        main = cats[:2]
        filters = {}
        for c in main:
            filters[c['id']] = [{'key': 'cat', 'name': '分类',
                'value': [{'n': c2['name'], 'v': c2['id']} for c2 in cats]}]
        return {'class': [{'type_id': c['id'], 'type_name': c['name']} for c in main],
                'filters': filters, 'list': []}
    def homeVideoContent(self):
        return {'list': []}
    def categoryContent(self, tid, pg, filter, extend):
        d = self._load()
        want = (extend or {}).get('cat') or str(tid)
        items = [i for i in d.get('items', []) if i.get('cat_id') == want]
        return {'list': items, 'page': 1, 'pagecount': 1, 'limit': len(items), 'total': len(items)}
    def detailContent(self, ids):
        d = self._load()
        for i in d.get('items', []):
            if str(i.get('vod_id')) == str(ids[0]):
                v = dict(i)
                v.pop('cat_id', None)
                v['vod_play_from'] = 'AI成人高清中文'
                return {'list': [v]}
        return {'list': []}
    def searchContent(self, key, quick, pg='1'):
        d = self._load()
        seen, out = set(), []
        for i in d.get('items', []):
            if key in i.get('vod_name', '') and i.get('vod_name') not in seen:
                seen.add(i.get('vod_name'))
                out.append(i)
        return {'list': out[:60], 'page': 1, 'pagecount': 1, 'limit': len(out[:60]), 'total': len(out)}
    # ---- 签名短命: 播放时实时取链 ----
    # 详情页经网关(_sc=2, xor+lz/zlib)解码取 data-play-ref, 再调 /api/play/source 换签名 m3u8。
    # 签名 verify 为签发时间戳, 接口缓存至多1天, 故不写进 JSON。
    def _gw(self, url):
        sep = '&' if '?' in url else '?'
        r = self.fetch(url + sep + '_sc=2', headers=self.headers)
        b = getattr(r, 'content', None) or r.text.encode('latin1', 'ignore')
        if not b or b[0] not in (76, 68):
            return b.decode('utf-8', 'ignore')
        k = int.from_bytes(b[1:5], 'big'); n = int.from_bytes(b[5:9], 'big')
        tl = int.from_bytes(b[9:11], 'big')
        c = bytearray(b[11 + tl:])
        for i in range(len(c)):
            k ^= (k << 13) & 0xffffffff; k &= 0xffffffff
            k ^= k >> 17; k ^= (k << 5) & 0xffffffff; k &= 0xffffffff
            c[i] ^= (k >> 16) & 255
        if b[0] == 68:
            import zlib
            return zlib.decompress(bytes(c), -15).decode('utf-8', 'ignore')
        o = bytearray(n); p = q = 0
        while p < len(c):
            f = c[p]; p += 1
            for _ in range(8):
                if p >= len(c):
                    break
                if f & 1:
                    x, y = c[p], c[p + 1]; p += 2
                    dist = ((x << 6) | (y >> 2)) + 1; ln = (y & 3) + 3
                    if ln == 6:
                        ln += c[p]; p += 1
                    for rr in range(q - dist, q - dist + ln):
                        o[q] = o[rr]; q += 1
                else:
                    o[q] = c[p]; q += 1; p += 1
                f >>= 1
        return bytes(o[:q]).decode('utf-8', 'ignore')
    def playerContent(self, flag, id, vipFlags):
        import re, urllib.parse
        slug = str(id)
        url = ''
        try:
            t = self._gw('https://ms606.com/' + slug)
            m = re.search(r'data-kaka-config="([^"]+)"', t)
            if m:
                import html as _h
                cfg = json.loads(_h.unescape(m.group(1)))
                url = cfg.get('url') or ''
            if not url:
                m = re.search(r'data-missav-oumei-play="(/api/[^"]+)"', t)
                if m:
                    r = self.fetch('https://ms606.com' + m.group(1), headers=dict(self.headers, Referer='https://ms606.com/' + slug))
                    url = json.loads(r.text).get('url', '')
            if not url:
                m = re.search(r"https?://[^\s\"<>\\]+\.m3u8[^\s\"<>\\]*", t)
                if m:
                    url = m.group(0)
            if not url:
                m = re.search(r'data-play-ref="([^"]+)"', t)
                if m:
                    api = 'https://ms606.com/api/play/source?ref=' + urllib.parse.quote(m.group(1)) + '&fresh=1'
                    r = self.fetch(api, headers=dict(self.headers, Referer='https://ms606.com/' + slug))
                    payload = json.loads(r.text)
                    if payload.get('status') == 1:
                        url = payload.get('url', '')
        except Exception:
            url = ''
        return {'parse': 0, 'playUrl': '', 'url': url,
                'header': {'User-Agent': 'Mozilla/5.0', 'Referer': 'https://ms606.com/'}}
