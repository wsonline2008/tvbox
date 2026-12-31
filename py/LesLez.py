# coding=utf-8
#!/usr/bin/python
import sys
sys.path.append('..')
from base.spider import Spider
import json
import zlib


class Spider(Spider):
    # LesLez女同 数据已爬成JSON存接口仓库 py/leslez/，标题/分类中文，不直连原站
    CATS = [('pussy-licking', '舔阴'), ('strapon', '穿戴式'), ('teens-1', '少女'), ('scissoring', '剪刀式'), ('squirts', '潮吹'), ('ass-licking', '舔肛'), ('moms', '妈妈'), ('threesome', '三人'), ('kissing', '接吻'), ('amateur-porn', '素人'), ('romantic-sex', '浪漫'), ('ebony', '黑人'), ('milf', '熟女'), ('big-boobs-1', '大胸'), ('orgasm', '高潮'), ('hairy-pussy', '毛发'), ('anal-sex', '肛交'), ('latinas', '拉丁'), ('massage', '按摩'), ('fingering', '指交'), ('sensual', '感性'), ('facesitting', '坐脸'), ('matures', '成熟'), ('beautiful', '美女'), ('69-position', '69式'), ('18yo-19yo-1', '18-19岁'), ('lingerie', '内衣'), ('homemade-porn', '自制'), ('small-tits', '小胸'), ('fisting', '拳交'), ('female-masturbation', '自慰'), ('stockings', '丝袜'), ('schoolgirl', '女学生'), ('big-ass', '大屁股'), ('skinny', '苗条'), ('interracial-sex', '跨种族'), ('asian', '亚洲'), ('lezdom', '女同支配'), ('blondes', '金发'), ('shaved', '剃毛'), ('petite', '娇小'), ('high-heels', '高跟鞋'), ('busty-girls', '丰满'), ('mutual-masturbation', '互相自慰'), ('dildos', '假阳具'), ('japanese', '日本'), ('sister', '继姐妹'), ('bdsm', 'BDSM'), ('chubby', '丰腴'), ('sextoys', '玩具'), ('old-and-young', '老少配'), ('foot-fetish', '恋足'), ('russian-porn', '俄罗斯'), ('pantyhose', '连裤袜'), ('curvy', '曲线'), ('hardcore', '重口味'), ('natural-tits', '天然胸'), ('cute-girls', '可爱'), ('babes', '宝贝'), ('panties', '内裤'), ('american-porn', '美国'), ('bbw', '胖美人'), ('babysitter', '保姆'), ('bathroom', '浴室'), ('beach', '海滩'), ('bondage', '捆绑'), ('brazil-porn', '巴西'), ('british-porn', '英国'), ('brunettes', '棕发'), ('car-sex', '车内'), ('casting', '试镜'), ('cheerleader', '啦啦队'), ('close-up', '特写'), ('clothed', '穿衣'), ('college', '大学'), ('colombian-porn', '哥伦比亚'), ('compilation', '合集'), ('cosplay', '角色扮演'), ('cougar', '熟女猎手'), ('czech-porn', '捷克'), ('dirty-talking', '污言秽语'), ('doctor', '医生'), ('doggystyle', '后入式')]
    SPECIAL = [('new', '最新'), ('best', '最佳')]
    BASES = [
        'https://cdn.jsdelivr.net/gh/wsonline2008/tvbox@master/',
        'https://raw.githubusercontent.com/wsonline2008/tvbox/master/',
        'https://down.nigx.cn/raw.githubusercontent.com/wsonline2008/tvbox/refs/heads/master/',
    ]
    _cache = {}

    def getName(self):
        return "LesLez女同"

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
        items = self._load(f'py/leslez/{slug}.json')
        per = 60
        total = len(items)
        pagecount = max(1, (total + per - 1) // per)
        return {'list': items[(pg - 1) * per: pg * per], 'page': pg,
                'pagecount': pagecount, 'limit': per, 'total': total}

    def detailContent(self, ids):
        vod_id = str(ids[0])
        head = vod_id.split('/')[0]
        shard = int(head) % 20 if head.isdigit() else zlib.crc32(vod_id.encode()) % 20
        data = self._load(f'py/leslez/detail/{shard}.json')
        info = data.get(vod_id, {}) if isinstance(data, dict) else {}
        vod = {
            'vod_id': vod_id,
            'vod_name': info.get('vod_name', vod_id),
            'vod_pic': info.get('vod_pic', ''),
            'vod_remarks': info.get('vod_remarks', ''),
            'vod_play_from': 'LesLez女同',
            'vod_play_url': info.get('vod_play_url', ''),
        }
        return {'list': [vod]}

    def searchContent(self, key, quick, pg='1'):
        pg = int(pg)
        items = self._load('py/leslez/search.json')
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
                  'Referer': 'https://leslez.com/'}
        if cookie:
            header['Cookie'] = cookie
        return {'parse': 0, 'playUrl': '', 'url': url, 'header': header}
