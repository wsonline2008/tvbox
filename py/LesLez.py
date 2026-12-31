# coding=utf-8
#!/usr/bin/python
import sys
sys.path.append('..')
from base.spider import Spider
import html as html_lib
import re
import urllib.parse


class Spider(Spider):
    # LesLez https://leslez.com 免费管站（KVS类）
    # 列表 /{cat}/ /new/ /best/，分页 /{cat}/{n}/，搜索 /search/{slug}/
    # 详情 /videos/{id}/{slug}/，播放 /get_file/... 302到CDN m3u8直链
    # 封面 icdn05 webp 明文

    CATS = [('pussy-licking', 'Pussy Licking'), ('strapon', 'Strapon'), ('teens-1', 'Teen'), ('scissoring', 'Scissoring'), ('squirts', 'Squirt'), ('ass-licking', 'Ass Licking'), ('moms', 'Mom'), ('threesome', 'Threesome'), ('kissing', 'Kissing'), ('amateur-porn', 'Amateur'), ('romantic-sex', 'Romantic'), ('ebony', 'Ebony'), ('milf', 'MILF'), ('big-boobs-1', 'Big Tits'), ('orgasm', 'Orgasm'), ('hairy-pussy', 'Hairy Pussy'), ('anal-sex', 'Anal'), ('latinas', 'Latina'), ('massage', 'Massage'), ('fingering', 'Fingering'), ('sensual', 'Sensual'), ('facesitting', 'Face Sitting'), ('matures', 'Mature'), ('beautiful', 'Beautiful'), ('69-position', '69 position'), ('18yo-19yo-1', '18-19 Years'), ('lingerie', 'Lingerie'), ('homemade-porn', 'Homemade'), ('small-tits', 'Small Tits'), ('fisting', 'Fisting'), ('female-masturbation', 'Masturbation'), ('stockings', 'Stockings'), ('schoolgirl', 'Schoolgirl'), ('big-ass', 'Big Ass'), ('skinny', 'Skinny'), ('interracial-sex', 'Interracial'), ('asian', 'Asian'), ('lezdom', 'Lezdom'), ('blondes', 'Blonde'), ('shaved', 'Shaved Pussy'), ('petite', 'Petite'), ('high-heels', 'High Heels'), ('busty-girls', 'Busty'), ('mutual-masturbation', 'Mutual Masturbation'), ('dildos', 'Dildo'), ('japanese', 'Japanese'), ('sister', 'Stepsister'), ('bdsm', 'BDSM'), ('chubby', 'Chubby'), ('sextoys', 'Toys'), ('old-and-young', 'Old & Young'), ('foot-fetish', 'Foot Fetish'), ('russian-porn', 'Russian'), ('pantyhose', 'Pantyhose'), ('curvy', 'Curvy'), ('hardcore', 'Hardcore'), ('natural-tits', 'Natural Tits'), ('cute-girls', 'Cute'), ('babes', 'Babe'), ('panties', 'Panties'), ('american-porn', 'American'), ('bbw', 'BBW'), ('babysitter', 'Babysitter'), ('bathroom', 'Bathroom'), ('beach', 'Beach'), ('bondage', 'Bondage'), ('brazil-porn', 'Brazilian'), ('british-porn', 'British'), ('brunettes', 'Brunette'), ('car-sex', 'Car'), ('casting', 'Casting'), ('cheerleader', 'Cheerleader'), ('close-up', 'Close Up'), ('clothed', 'Clothed'), ('college', 'College'), ('colombian-porn', 'Colombian'), ('compilation', 'Compilation'), ('cosplay', 'Cosplay'), ('cougar', 'Cougar'), ('czech-porn', 'Czech'), ('dirty-talking', 'Dirty Talk'), ('doctor', 'Doctor'), ('doggystyle', 'Doggystyle')]
    SPECIAL = [('new', 'New Videos'), ('best', 'Best Videos')]

    def getName(self):
        return "LesLez"

    def init(self, extend=""):
        self.host = "https://leslez.com"
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Mobile Safari/537.36',
            'Referer': self.host + '/',
        }

    def isVideoFormat(self, url):
        return False

    def manualVideoCheck(self):
        return True

    def _get(self, path):
        rsp = self.fetch(self.host + path, headers=self.headers)
        return rsp.text

    def _parse_list(self, text):
        items, seen = [], set()
        for chunk in text.split('<section class="item')[1:]:
            m = re.search(r'href="(?:https://leslez\.com)?/videos/(\d+)/([^/"]+)/"', chunk)
            if not m:
                continue
            vid, slug = m.group(1), m.group(2)
            if vid in seen:
                continue
            pic_m = re.search(r'data-src="([^"]+)" alt="([^"]*)"', chunk)
            dur_m = re.search(r'<span class="dr">([^<]+)</span>', chunk)
            seen.add(vid)
            items.append({
                'vod_id': vid + '/' + slug,
                'vod_name': html_lib.unescape(pic_m.group(2)).strip() if pic_m else slug,
                'vod_pic': html_lib.unescape(pic_m.group(1)) if pic_m else '',
                'vod_remarks': dur_m.group(1).strip() if dur_m else '',
                'group_id': vid,
            })
        return items

    def homeContent(self, filter):
        result = {'class': [], 'filters': {}, 'list': []}
        for tid, name in self.SPECIAL + self.CATS:
            result['class'].append({'type_id': tid, 'type_name': name})
        try:
            result['list'] = self.homeVideoContent()['list']
        except Exception as e:
            self.log(f"LesLez首页获取出错: {e}")
        return result

    def homeVideoContent(self):
        return {'list': self._parse_list(self._get('/'))}

    def categoryContent(self, tid, pg, filter, extend):
        pg = int(pg)
        tid = str(tid)
        path = f'/{tid}/' if pg == 1 else f'/{tid}/{pg}/'
        text = self._get(path)
        items = self._parse_list(text)
        has_next = f'/{tid}/{pg + 1}/' in text
        return {'list': items, 'page': pg,
                'pagecount': pg + 1 if has_next else pg,
                'limit': len(items), 'total': 99999}

    def detailContent(self, ids):
        vod_id = str(ids[0])
        text = self._get(f'/videos/{vod_id}/')
        vid = vod_id.split('/')[0]
        title_m = re.search(r'property="og:title" content="([^"]+)"', text)
        if not title_m:
            title_m = re.search(r'<title>(.*?)</title>', text, re.S)
        name = html_lib.unescape(title_m.group(1)).replace(' - LesLez', '').strip() if title_m else vid
        pic_m = re.search(r'property="og:image" content="([^"]+)"', text)
        dur_m = re.search(r'data-duration="([^"]+)"', text)
        src_m = re.search(r'<source src="([^"]+)"', text)
        play_url = ''
        if src_m:
            play_url = urllib.parse.urljoin(self.host + '/', html_lib.unescape(src_m.group(1)))
        vod = {
            'vod_id': vod_id,
            'vod_name': name,
            'vod_pic': html_lib.unescape(pic_m.group(1)) if pic_m else '',
            'vod_remarks': dur_m.group(1) if dur_m else '',
            'group_id': vid,
            'vod_play_from': 'LesLez',
            'vod_play_url': '播放$' + play_url if play_url else '',
        }
        return {'list': [vod]}

    def searchContent(self, key, quick, pg='1'):
        pg = int(pg)
        slug = re.sub(r'[^a-z0-9]+', '-', str(key).lower()).strip('-')
        if not slug:
            return {'list': [], 'page': pg, 'pagecount': pg, 'limit': 0, 'total': 0}
        path = f'/search/{slug}/' if pg == 1 else f'/search/{slug}/{pg}/'
        text = self._get(path)
        if 'page-error' in text:
            return {'list': [], 'page': pg, 'pagecount': pg, 'limit': 0, 'total': 0}
        items = self._parse_list(text)
        has_next = f'/search/{slug}/{pg + 1}/' in text
        return {'list': items, 'page': pg,
                'pagecount': pg + 1 if has_next else pg,
                'limit': len(items), 'total': 99999}

    def playerContent(self, flag, id, vipFlags):
        return {'parse': 0, 'playUrl': '', 'url': id,
                'header': {'User-Agent': self.headers['User-Agent'],
                           'Referer': self.host + '/'}}
