# coding=utf-8
# v1百色中文 —— 读 JSON 版爬虫(xxnet104 batch3)
# 数据: py/v1baise/data.json {categories:[{id,name}], items:[{vod_id,vod_name,vod_pic,vod_remarks,vod_class,cat_id,vod_play_url}]}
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
        return 'v1百色中文'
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
                r = self.fetch(b + 'py/v1baise/data.json', headers=self.headers)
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
                v['vod_play_from'] = 'v1百色中文'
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
    # ---- 实时取链: JSON只存详情ID,播放时抓播放页解析player_aaaa(源站延迟高/WAF) ----
    def _dec(self, t):
        import re, base64
        m = re.search(r'<div id="app"[^>]*>([^<]+)</div>', t)
        if not m:
            return t
        try:
            from Crypto.Cipher import AES
            ct = base64.b64decode(m.group(1).strip())
            key = b'1234567898882222'
            pt = AES.new(key, AES.MODE_CBC, key).decrypt(ct)
            return pt[16:].decode('utf-8', 'ignore')
        except Exception:
            return t
    def playerContent(self, flag, id, vipFlags):
        import re
        vid = str(id)
        url = ''
        try:
            headers = dict(self.headers)
            
            r = self.fetch('https://baise.v1bs7.cfd/index.php/vod/play/id/{id}/sid/1/nid/1.html'.replace('{id}', vid), headers=headers)
            t = self._dec(r.text)
            m = re.search(r'player_(?:aaaa|data)\s*=\s*(\{.*?\})\s*</script>', t, re.S)
            if m:
                d = json.loads(m.group(1))
                if not d.get('trysee') and not d.get('points'):
                    url = d.get('url') or ''
            if not url:
                streams = re.findall(r'https?://[^\s"\'<>\\]+\.(?:m3u8|mp4)[^\s"\'<>\\]*', t)
                streams = [s for s in dict.fromkeys(streams) if 'preview' not in s]
                if streams:
                    def _q(s):
                        q = re.search(r'(\d{3,4})p', s)
                        return int(q.group(1)) if q else 0
                    url = sorted(streams, key=_q)[0]
            if url and '/share/' in url:
                url = 'https://hsm3.hwzcfz.com/' + url.split('/share/', 1)[1].strip('/') + '/index.m3u8'
        except Exception:
            url = ''
        return {'parse': 0, 'playUrl': '', 'url': url,
                'header': {'User-Agent': 'Mozilla/5.0', 'Referer': 'https://baise.v1bs7.cfd/'}}
