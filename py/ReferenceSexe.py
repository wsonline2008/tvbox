# coding=utf-8
# ReferenceSexe法国 —— 列表爬成JSON(每分类50条),播放直链签名约2h不存JSON
# 数据: py/referencesexe/data.json
#   {"categories":[{"id":"latest","name":"最新"},{"id":"best","name":"最佳"}],
#    "filters":[{"id":<分类id>,"name":<中文分类>,"name_fr":<法文>,"count":50},...],
#    "items":[{"vod_id","vod_name"(中文标题),"vod_fr","vod_pic"(明文jpg),
#              "vod_remarks"(时长),"vod_class"(中文分类),"detail_url",
#              "cat_ranks":{分类id:名次},"rank_new","rank_best"}]}
# 规则: 主分类只留最新/最佳,分类放筛选;去掉推荐,默认第一分类(最新),整类一次显示。
# 播放: playerContent实时走 详情页->player iframe->srcSet,取h264多清晰度
#       升序排列(url列表首个为默认,即最小清晰度),带Referer重试。
import sys
sys.path.append('..')
from base.spider import Spider
import html as _html
import json
import re
from urllib.parse import urljoin

BASE = 'https://www.reference-sexe.com'
UA = ('Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 '
      '(KHTML, like Gecko) Chrome/120.0 Mobile Safari/537.36')


class Spider(Spider):
    _cache = None

    def getName(self):
        return 'ReferenceSexe法国'

    def init(self, extend=''):
        self.headers = {'User-Agent': UA, 'Accept-Language': 'fr-FR,fr;q=0.9'}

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
                rsp = self.fetch(base + 'py/referencesexe/data.json', headers=self.headers)
                Spider._cache = json.loads(rsp.text)
                return Spider._cache
            except Exception as e:
                self.log('ReferenceSexe JSON加载失败 %s: %s' % (base, e))
        Spider._cache = {'categories': [], 'filters': [], 'items': []}
        return Spider._cache

    def _item(self, it):
        return {'vod_id': it['vod_id'], 'vod_name': it['vod_name'], 'vod_pic': it['vod_pic'],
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
        # 去掉推荐:默认显示第一个分类(最新)
        first = self.categoryContent(cats[0]['type_id'], '1', filter, {})
        return {'class': cats, 'filters': {c['type_id']: f for c in cats}, 'list': first['list']}

    def homeVideoContent(self):
        return {'list': [self._item(it) for it in self._main_list('latest')]}

    def categoryContent(self, tid, pg, filter, extend):
        extend = extend or {}
        cat = extend.get('cat', '')
        if cat:
            items = self._cat_list(cat)
        elif str(tid) in ('latest', 'best'):
            items = self._main_list(tid)
        else:
            items = self._cat_list(str(tid))
        return {'list': [self._item(it) for it in items], 'page': 1, 'pagecount': 1,
                'limit': len(items), 'total': len(items)}

    def detailContent(self, ids):
        vid = str(ids[0])
        for it in self._load().get('items', []):
            if str(it['vod_id']) == vid:
                vod = self._item(it)
                vod['vod_play_from'] = 'ReferenceSexe'
                # 只存详情地址;签名直链播放时实时取(约2h过期,不能预存)
                vod['vod_play_url'] = '全集$' + it['detail_url']
                return {'list': [vod]}
        return {'list': []}

    def searchContent(self, key, quick, pg='1'):
        key = (key or '').strip().lower()
        items = [self._item(it) for it in self._main_list('latest') +
                 [x for x in self._load().get('items', []) if x.get('rank_new') is None]
                 if key in it['vod_name'].lower() or key in it.get('vod_fr', '').lower()]
        return {'list': items, 'page': 1, 'pagecount': 1, 'limit': len(items), 'total': len(items)}

    # ---------- 实时取链 ----------
    def _get(self, url, referer, marker):
        """带Referer重试:详情页Referer -> 站点首页Referer -> 详情页Referer再试。"""
        last = None
        for ref in (referer, BASE + '/', referer):
            try:
                headers = dict(self.headers)
                if ref:
                    headers['Referer'] = ref
                text = self.fetch(url, headers=headers).text
                if text and marker in text:
                    return text
                last = 'no marker %s len=%s' % (marker, len(text or ''))
            except Exception as e:
                last = repr(e)
        self.log('ReferenceSexe fetch失败 %s: %s' % (url, last))
        return ''

    @staticmethod
    def _player_url(detail_html):
        urls = [_html.unescape(u) for u in
                re.findall(r'<iframe[^>]+src="([^"]*/player/index/[^"]*)"', detail_html)]
        if not urls:
            urls = [_html.unescape(u) for u in
                    re.findall(r'["\'](https?://[^"\']*/player/index/[^"\']*)["\']', detail_html)]
        if not urls:
            return ''
        for u in urls:  # 优先带/auto/的主播放器iframe
            if '/auto/' in u:
                return urljoin(BASE + '/', u)
        return urljoin(BASE + '/', urls[0])

    @staticmethod
    def _qualities(player_html):
        """srcSet取h264多清晰度,升序[(label,url),...];无h264退任意srcSet。"""
        text = player_html.replace('\\/', '/')
        arrays = []
        for m in re.finditer(r'"codec":"(h264|av1)"\s*,\s*"srcSet":', text):
            try:
                arr, _ = json.JSONDecoder().raw_decode(text[m.end():].lstrip())
                arrays.append((m.group(1), arr))
            except Exception:
                continue
        if not arrays:
            for m in re.finditer(r'"srcSet":', text):
                try:
                    arr, _ = json.JSONDecoder().raw_decode(text[m.end():].lstrip())
                    arrays.append(('', arr))
                    break
                except Exception:
                    continue
        chosen = None
        for codec, arr in arrays:
            if codec == 'h264':
                chosen = arr
                break
        if chosen is None and arrays:
            chosen = arrays[0][1]
        out, seen = [], set()
        for x in chosen or []:
            src, label = x.get('src', ''), x.get('label', '')
            if not src or label in seen:
                continue
            seen.add(label)
            m = re.search(r'(\d{3,4})p', label)
            out.append((int(m.group(1)) if m else 9999, label or '全集', src))
        out.sort(key=lambda t: t[0])  # 小到大,默认播小的(列表首个)
        return [(label, src) for _, label, src in out]

    def playerContent(self, flag, id, vipFlags):
        url = str(id or '').strip()
        header = {'User-Agent': UA, 'Referer': BASE + '/'}
        if re.search(r'\.(mp4|m3u8)(\?|$)', url):
            return {'parse': 0, 'playUrl': '', 'url': url, 'header': header}
        detail_url = url
        if '/player/index/' in url:
            player_url = url
        else:
            detail_html = self._get(detail_url, BASE + '/', '/player/index/')
            player_url = self._player_url(detail_html) if detail_html else ''
            header['Referer'] = detail_url
        if player_url:
            player_html = self._get(player_url, detail_url, 'srcSet')
            quals = self._qualities(player_html) if player_html else []
            if quals:
                flat = []
                for label, src in quals:
                    flat += [label, src]
                return {'parse': 0, 'playUrl': '', 'url': flat, 'header': header}
        # 实时取链失败:退回详情页嗅探
        return {'parse': 1, 'playUrl': '', 'url': detail_url, 'header': header}
