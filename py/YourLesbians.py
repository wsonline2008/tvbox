# coding=utf-8
#!/usr/bin/python
import sys
sys.path.append('..')
from base.spider import Spider
import json
import zlib


class Spider(Spider):
    # YourLesbians女同 数据已爬成JSON存接口仓库 py/yourlesbians/，标题/分类中文，不直连原站
    CATS = [('sensual-lesbian-porn', '感性'), ('lesbian-scissoring-porn', '剪刀式'), ('hairy-lesbian-porn', '毛发'), ('lesbian-sex-in-60-seconds-porn', '60秒速战'), ('petite-lesbian-porn', '娇小'), ('lesbian-masturbation-porn', '自慰'), ('lesbian-stepmom-porn', '继母'), ('lesbian-milf-porn', '熟女'), ('lesbian-pov-porn', '第一视角'), ('ebony-lesbian-porn', '黑人'), ('lesbian-fingering-porn', '指交'), ('lesbian-massage-porn', '按摩'), ('solo-female-masturbation-porn', '单人自慰'), ('lesbian-dildo-porn', '假阳具'), ('lesbian-pussy-licking-porn', '舔阴'), ('mature-lesbian-porn', '成熟'), ('big-booty-lesbians', '大屁股'), ('big-tits-lesbian-porn', '大胸'), ('lesbian-teen-porn', '少女'), ('latina-lesbian-porn', '拉丁'), ('chinese-lesbian-porn', '中国'), ('interracial-lesbian-porn', '跨种族'), ('lesbians-kissing-porn', '接吻'), ('lesbian-threesome-porn', '三人'), ('lesbian-anal-porn', '肛交'), ('vintage-lesbian-porn', '复古'), ('lesbian-babysitter-porn', '保姆'), ('anal-fingering-porn', '肛门指交'), ('submissive-lesbian-porn', '顺从'), ('lesbian-fisting-porn', '拳交'), ('black-lesbian-porn', '黑人'), ('kinky-lesbian-porn', '怪癖'), ('lesbian-foot-worship', '恋足'), ('old-and-young-lesbian-porn', '老少配'), ('amateur-lesbian-porn', '素人'), ('lesbian-cosplay-porn', '角色扮演'), ('homemade-lesbian-porn', '自制'), ('lesbian-orgy-porn', '群交'), ('hardcore-lesbian-porn', '重口味'), ('lesbian-onlyfans-porn', 'OnlyFans'), ('lesbian-spanking-porn', '打屁股'), ('lezdom-porn', '女同支配'), ('lesbian-strapon-porn', '穿戴式'), ('lesbian-squirt-porn', '潮吹'), ('lesbian-bdsm-porn', 'BDSM'), ('bbw-lesbian-porn', '胖美人'), ('young-lesbian-porn', '年轻'), ('asian-lesbian-porn', '亚洲'), ('lesbian-foursome-porn', '四人'), ('lesbian-furry-porn', '兽人'), ('lesbian-slave-porn', '奴隶'), ('first-time-lesbian-porn', '初次'), ('lesbian-wrestling-porn', '摔跤'), ('public-lesbian-porn', '公共场所'), ('lesbian-breastfeeding-porn', '哺乳'), ('lesbian-hentai-porn', '动漫'), ('solo-female-seduction-porn', '单人诱惑')]
    SPECIAL = [('latest', '最新'), ('top-rated', '最高评分'), ('most-popular', '最受欢迎')]
    BASES = [
        'https://cdn.jsdelivr.net/gh/wsonline2008/tvbox@master/',
        'https://raw.githubusercontent.com/wsonline2008/tvbox/master/',
        'https://down.nigx.cn/raw.githubusercontent.com/wsonline2008/tvbox/refs/heads/master/',
    ]
    _cache = {}

    def getName(self):
        return "YourLesbians女同"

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

    def homeContent(self, filter):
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
        items = self._load(f'py/yourlesbians/{slug}.json')
        per = 60
        total = len(items)
        pagecount = max(1, (total + per - 1) // per)
        return {'list': items[(pg - 1) * per: pg * per], 'page': pg,
                'pagecount': pagecount, 'limit': per, 'total': total}

    def detailContent(self, ids):
        vod_id = str(ids[0])
        head = vod_id.split('/')[0]
        shard = int(head) % 20 if head.isdigit() else zlib.crc32(vod_id.encode()) % 20
        data = self._load(f'py/yourlesbians/detail/{shard}.json')
        info = data.get(vod_id, {}) if isinstance(data, dict) else {}
        vod = {
            'vod_id': vod_id,
            'vod_name': info.get('vod_name', vod_id),
            'vod_pic': info.get('vod_pic', ''),
            'vod_remarks': info.get('vod_remarks', ''),
            'vod_play_from': 'YourLesbians女同',
            'vod_play_url': info.get('vod_play_url', ''),
        }
        return {'list': [vod]}

    def searchContent(self, key, quick, pg='1'):
        pg = int(pg)
        items = self._load('py/yourlesbians/search.json')
        kw = str(key).lower()
        hits = [x for x in items if kw in x.get('vod_name', '').lower()]
        per = 60
        total = len(hits)
        pagecount = max(1, (total + per - 1) // per)
        return {'list': hits[(pg - 1) * per: pg * per], 'page': pg,
                'pagecount': pagecount, 'limit': per, 'total': total}

    def playerContent(self, flag, id, vipFlags):
        url, _, cookie = str(id).partition('|')
        header = {'User-Agent': self.headers['User-Agent'],
                  'Referer': 'https://yourlesbians.com/'}
        if cookie:
            header['Cookie'] = cookie
        return {'parse': 0, 'playUrl': '', 'url': url, 'header': header}
