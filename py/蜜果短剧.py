# coding=utf-8
#!/usr/bin/python
import sys
sys.path.append('..')
from base.spider import Spider
import base64
import hashlib
import json
import os
import time
import urllib.parse
import urllib.request
import uuid


# ---- P-256 ECDSA 签名（纯 Python，Jacobian 坐标）----
_P = 0xffffffff00000001000000000000000000000000ffffffffffffffffffffffff
_GX = 0x6b17d1f2e12c4247f8bce6e563a440f277037d812deb33a0f4a13945d898c296
_GY = 0x4fe342e2fe1a7f9b8ee7eb4a7c0f9e162bce33576b315ececbb6406837bf51f5
_N = 0xffffffff00000000ffffffffffffffffbce6faada7179e84f3b9cac2fc632551


def _jdouble(pt):
    x, y, z = pt
    if y == 0 or z == 0:
        return (0, 1, 0)
    yy = y * y % _P
    s = 4 * x * yy % _P
    zz = z * z % _P
    m = 3 * (x - zz) * (x + zz) % _P
    x3 = (m * m - 2 * s) % _P
    y3 = (m * (s - x3) - 8 * yy * yy) % _P
    return x3, y3, 2 * y * z % _P


def _jadd(p1, p2):
    x1, y1, z1 = p1
    x2, y2, z2 = p2
    if z1 == 0:
        return p2
    if z2 == 0:
        return p1
    z1z1 = z1 * z1 % _P
    z2z2 = z2 * z2 % _P
    u1 = x1 * z2z2 % _P
    u2 = x2 * z1z1 % _P
    s1 = y1 * z2 % _P * z2z2 % _P
    s2 = y2 * z1 % _P * z1z1 % _P
    if u1 == u2:
        return _jdouble(p1) if s1 == s2 else (0, 1, 0)
    h = (u2 - u1) % _P
    r = (s2 - s1) % _P
    hh = h * h % _P
    hhh = h * hh % _P
    v = u1 * hh % _P
    x3 = (r * r - hhh - 2 * v) % _P
    y3 = (r * (v - x3) - s1 * hhh) % _P
    return x3, y3, h * z1 % _P * z2 % _P


def _mul(k):
    result = (0, 1, 0)
    q = (_GX, _GY, 1)
    while k:
        if k & 1:
            result = _jadd(result, q)
        q = _jdouble(q)
        k >>= 1
    x, y, z = result
    zi = pow(z, -1, _P)
    zi2 = zi * zi % _P
    return x * zi2 % _P, y * zi2 % _P * zi % _P


def _b64u(raw):
    return base64.urlsafe_b64encode(raw).rstrip(b'=').decode()


class Spider(Spider):
    # 蜜果短剧 https://miguodj.com （Vue SPA，接口需 P-256 设备签名，匿名可用）
    # 付费/VIP 集匿名只有约25秒试看，免费集完整播放

    _identity = None
    _cursor_cache = {}

    def getName(self):
        return "蜜果短剧"

    def init(self, extend=""):
        self.host = "https://miguodj.com"
        self.ua = 'Mozilla/5.0 (Linux; Android 11) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Mobile Safari/537.36'
        if Spider._identity is None:
            priv = int.from_bytes(os.urandom(32), 'big') % (_N - 1) + 1
            pub = _mul(priv)
            pub_raw = b'\x04' + pub[0].to_bytes(32, 'big') + pub[1].to_bytes(32, 'big')
            Spider._identity = (priv, _b64u(pub_raw), str(uuid.uuid4()))
        self.priv, self.pub, self.device = Spider._identity

    def isVideoFormat(self, url):
        return False

    def manualVideoCheck(self):
        return True

    def _sign(self, msg):
        z = int.from_bytes(hashlib.sha256(msg).digest(), 'big')
        while True:
            k = int.from_bytes(os.urandom(32), 'big') % (_N - 1) + 1
            r = _mul(k)[0] % _N
            if r:
                s = pow(k, -1, _N) * (z + r * self.priv) % _N
                if s:
                    return r.to_bytes(32, 'big') + s.to_bytes(32, 'big')

    def _api(self, path):
        # path 以 / 开头，不含 /v1 前缀
        full = '/v1' + path
        ts = str(int(time.time() * 1000))
        nonce = _b64u(os.urandom(24))
        digest = hashlib.sha256(b'').hexdigest()
        msg = '\n'.join([
            'HJ-REQUEST-SIGNATURE-V3', 'web-p256', 'signed-https', '-', '-',
            'GET', full, digest, ts, nonce, self.device, self.pub,
        ]).encode()
        headers = {
            'User-Agent': self.ua,
            'Referer': self.host + '/',
            'X-App-Platform': 'web',
            'X-App-Version': '1.0.0',
            'X-Request-Signature-Version': 'v3',
            'X-Request-Mode': 'signed-https',
            'X-Request-Timestamp': ts,
            'X-Request-Nonce': nonce,
            'X-Device-ID': self.device,
            'X-Device-Public-Key': self.pub,
            'X-Request-Signature': _b64u(self._sign(msg)),
            'X-Plaintext-Content-Type': '-',
        }
        req = urllib.request.Request(self.host + full, headers=headers)
        with urllib.request.urlopen(req, timeout=25) as rsp:
            data = json.loads(rsp.read().decode('utf-8'))
        if data.get('code') != 0:
            raise Exception(f"蜜果短剧接口错误 {data.get('code')} {data.get('message')}")
        return data.get('data')

    # 分类：id -> (名称, 类型)
    _classes = [
        ('recommend', '热门推荐'),
        ('new', '新剧速递'),
        ('theater-custom-34d2cc6149864bc8e80204a5', '红果原创'),
        ('theater-custom-0259f32a9718d18079f26f73', 'VIP专区'),
        ('theater-custom-12362a764ba7a56111e0c6e0', '男同专区'),
        ('tags', '分类标签'),
        ('rank', '排行榜'),
    ]

    _tag_groups = [
        ('genre', '题材', [
            ('tag_0mfct7dvg0800', '红果原创'), ('tag_miguo_genre_adult', 'AI成人短剧'),
            ('tag_miguo_genre_comic', 'AI漫剧'), ('tag_0kw8ts0w00802', 'AI魔改'),
            ('tag_0mhyyr18g0800', '男同专区'), ('tag_miguo_genre_ai', '明星换脸'),
            ('tag_0m4qb2f5g0800', '真人短剧'),
        ]),
        ('theme', '主题', [
            ('tag_miguo_theme_urban', '都市生活'), ('tag_miguo_theme_ethics', '禁忌伦理'),
            ('tag_0m57tb2780800', '绿帽淫妻'), ('tag_0mj66gysr0800', '多人淫乱'),
            ('tag_miguo_theme_comeback', '屌丝逆袭'), ('tag_0ky9deb100804', '古风武侠'),
            ('tag_miguo_theme_rebirth', '穿越重生'), ('tag_miguo_theme_fantasy', '系统降临'),
            ('tag_0mg7c9ter0800', '灵异悬疑'), ('tag_0mgv02cag0800', '修真仙侠'),
            ('tag_miguo_theme_emotion', '情感纠葛'),
        ]),
        ('scene', '场景', [
            ('tag_miguo_scene_workplace', '办公室'), ('tag_0m4r5qrjr0800', '校园'),
            ('tag_0mfds3pf00800', '酒店'), ('tag_0mg6zx1080800', '医院'),
            ('tag_0mg70nzkr0800', '健身房'), ('tag_0mg716ah80800', '夜店'),
            ('tag_0mg71j4580800', '卧室'), ('tag_0mg71pr5r0800', '餐厅'),
            ('tag_0mg72208g0800', '商场'), ('tag_0mg7kyzv00800', '农村'),
            ('tag_0mg8t9k8g0800', '工地'), ('tag_0mgq1vxvg0800', '车厢'),
            ('tag_0mgr3tz280800', '户外'),
        ]),
        ('character', '人物', [
            ('tag_miguo_character_magical_girl', '元气少女'), ('tag_miguo_character_busty_mom', '爆乳干妈'),
            ('tag_miguo_character_stockings', '丝袜熟女'), ('tag_miguo_character_train', '电车痴汉'),
            ('tag_miguo_character_student', '女大学生'), ('tag_miguo_character_goddess', '禁欲女神'),
            ('tag_miguo_character_neighbor', '寂寞少妇'), ('tag_0mg6wgm880800', '清冷御姐'),
            ('tag_0mhyv369g0800', '明星网红'), ('tag_0mhzdw2c00800', '体育健将'),
            ('tag_0mj61rpbg0800', '双男情缘'),
        ]),
    ]

    def _item(self, it):
        covers = it.get('covers') or {}
        pic = covers.get('portraitUrl') or covers.get('landscapeUrl') or it.get('cover') or ''
        count = it.get('episodeCount') or 0
        if it.get('updateStatus') == 'completed':
            remarks = f"全{count}集" if count else ''
        else:
            remarks = f"更新至{count}集" if count else ''
        if it.get('isVipOnly'):
            remarks = (remarks + ' VIP').strip()
        elif it.get('isFree'):
            remarks = (remarks + ' 免费').strip()
        tags = it.get('tags') or []
        return {
            'vod_id': str(it.get('id', '')),
            'vod_name': it.get('title', ''),
            'vod_pic': pic,
            'vod_remarks': remarks,
            'vod_class': '·'.join(tags[:2]),
            'group_id': str(it.get('id', '')),
        }

    def homeContent(self, filter):
        classes = [{'type_id': tid, 'type_name': name} for tid, name in self._classes]
        filters = {
            'tags': [
                {'key': key, 'name': name, 'value': [{'n': '全部', 'v': ''}] + [
                    {'n': n, 'v': v} for v, n in values]}
                for key, name, values in self._tag_groups
            ] + [
                {'key': 'sort', 'name': '排序', 'value': [
                    {'n': '综合热度', 'v': 'hot'}, {'n': '最新上架', 'v': 'latest'},
                    {'n': '最高收藏', 'v': 'favorite'}]},
            ],
            'rank': [
                {'key': 'window', 'name': '榜单', 'value': [
                    {'n': '日榜', 'v': 'day'}, {'n': '周榜', 'v': 'week'},
                    {'n': '月榜', 'v': 'month'}]},
            ],
        }
        result = {'class': classes, 'filters': filters, 'list': []}
        try:
            result['list'] = self.homeVideoContent()['list']
        except Exception as e:
            self.log(f"蜜果短剧首页获取出错: {e}")
        return result

    def homeVideoContent(self):
        return {'list': self.categoryContent('recommend', '1', False, {}).get('list', [])}

    def categoryContent(self, tid, pg, filter, extend):
        pg = int(pg)
        extend = extend or {}
        if tid in ('recommend', 'new'):
            name = 'recommend' if tid == 'recommend' else 'latest'
            data = self._api(f'/app/theater/lists/{name}?page={pg}')
            items = [self._item(it) for it in data.get('items', [])]
            total = data.get('total', len(items))
            page_size = data.get('pageSize', 12) or 12
            return {'list': items, 'page': pg,
                    'pagecount': max(1, (total + page_size - 1) // page_size),
                    'limit': page_size, 'total': total}
        if tid == 'rank':
            window = extend.get('window') or 'week'
            data = self._api(f'/app/rankings?window={window}')
            items = [self._item(it) for it in data.get('items', [])]
            return {'list': items, 'page': 1, 'pagecount': 1,
                    'limit': len(items), 'total': len(items)}
        if tid == 'tags':
            return self._tags_category(pg, extend)
        # 自定义分类（红果原创/VIP专区/男同专区）
        limit = 24
        offset = (pg - 1) * limit
        data = self._api(f'/app/theater/categories/{urllib.parse.quote(tid)}/dramas?limit={limit}&offset={offset}')
        items = [self._item(it) for it in data.get('items', [])]
        total = data.get('total', len(items))
        return {'list': items, 'page': pg,
                'pagecount': max(1, (total + limit - 1) // limit),
                'limit': limit, 'total': total}

    def _tags_category(self, pg, extend):
        tag_ids = [extend.get(key) for key, _, _ in self._tag_groups]
        tag_ids = [t for t in tag_ids if t]
        sort = extend.get('sort') or 'hot'
        cache_key = (','.join(sorted(tag_ids)), sort)
        cursors = Spider._cursor_cache.setdefault(cache_key, {})
        # 游标分页：没有目标页游标时从第一页顺序取
        start = pg
        while start > 1 and start not in cursors:
            start -= 1
        data = None
        for page in range(start, pg + 1):
            params = {'categoryId': '', 'sort': sort}
            if tag_ids:
                params['tagIds'] = ','.join(sorted(tag_ids))
            if page > 1:
                params['cursor'] = cursors[page]
                payload = self._api('/app/pages/miguo.theater.tags/modules/grouped/items?'
                                    + urllib.parse.urlencode(params))
            else:
                params['recommendationDisplay'] = 'h5'
                data = self._api('/app/pages/miguo.theater.tags?' + urllib.parse.urlencode(params))
                payload = {}
                for module in data.get('modules', []):
                    if module.get('key') == 'grouped':
                        payload = module.get('payload', {})
                        break
            if payload.get('hasMore') and payload.get('nextCursor'):
                cursors[page + 1] = payload['nextCursor']
            if page == pg:
                items = [self._item(it) for it in payload.get('items', [])]
                return {'list': items, 'page': pg,
                        'pagecount': pg + 1 if payload.get('hasMore') else pg,
                        'limit': len(items), 'total': pg * max(len(items), 1)}
        return {'list': [], 'page': pg, 'pagecount': pg, 'limit': 0, 'total': 0}

    def detailContent(self, ids):
        vid = str(ids[0])
        data = self._api(f'/dramas/{urllib.parse.quote(vid)}')
        drama = data.get('drama', {})
        episodes = []
        for ep in data.get('episodes', []):
            name = ep.get('title') or f"第{ep.get('index')}集"
            if not ep.get('free'):
                name += ' 试看'
            episodes.append(f"{name}${ep.get('id')}")
        item = self._item(drama)
        item.update({
            'vod_actor': drama.get('creatorName', ''),
            'vod_content': drama.get('description', ''),
            'vod_play_from': '蜜果短剧',
            'vod_play_url': '#'.join(episodes),
        })
        return {'list': [item]}

    def searchContent(self, key, quick, pg="1"):
        data = self._api('/search?' + urllib.parse.urlencode({'kw': key, 'limit': 50}))
        items = [self._item(it) for it in (data or [])]
        return {'list': items, 'page': 1, 'pagecount': 1,
                'limit': len(items), 'total': len(items)}

    def playerContent(self, flag, id, vipFlags):
        # id 是剧集 id，换取带签名的 m3u8（付费集为约25秒试看清单）
        data = self._api(f'/episodes/{urllib.parse.quote(str(id))}/play?preview=1')
        url = data.get('url', '')
        if url.startswith('/'):
            url = self.host + url
        return {'parse': 0, 'playUrl': '', 'url': url,
                'header': {'User-Agent': self.ua, 'Referer': self.host + '/'}}

    def localProxy(self, param):
        return None

    def destroy(self):
        pass
