# coding=utf-8
#!/usr/bin/python
import sys
sys.path.append('..')
from base.spider import Spider
import html as html_lib
import re
import urllib.parse


class Spider(Spider):
    # Lesbify https://lesbify.com 免费管站
    # 列表 /videos/{cat}/ /new/ 首页Best，分页 /{n}/（首页 ?page=n），分类可 ?sort=popular
    # 详情 /video/{id}/ 内嵌 hls 直链（vcdn02，.mp4后缀实为master m3u8，带key/end签名）
    # 封面 dicdn webp 明文

    CATS = [('strapon', 'Strapon'), ('seduction', 'Seduction'), ('stepmom', 'Stepmom'), ('amateur', 'Amateur'), ('threesome', 'Threesome'), ('scissoring', 'Scissoring'), ('teen', 'Teen'), ('old-and-young-18', 'Old And Young (18+)'), ('domination', 'Domination'), ('cum-in-mouth', 'Cum In Mouth'), ('public', 'Public'), ('mom', 'Mom'), ('pussy-licking', 'Pussy Licking'), ('ffm', 'FFM'), ('homemade', 'Homemade'), ('curvy', 'Curvy'), ('squirt', 'Squirt'), ('japanese', 'Japanese'), ('brutal', 'Brutal'), ('orgasm', 'Orgasm'), ('ass-licking', 'Ass Licking'), ('ebony', 'Ebony'), ('femdom', 'Femdom'), ('massage', 'Massage'), ('anal', 'Anal'), ('fingering', 'Fingering'), ('masturbation', 'Masturbation'), ('tribbing', 'Tribbing'), ('sister', 'Sister'), ('orgy', 'Orgy'), ('kissing', 'Kissing'), ('teacher', 'Teacher'), ('pissing', 'Pissing'), ('bdsm', 'BDSM'), ('vintage', 'Vintage'), ('perfect', 'Perfect'), ('compilation', 'Compilation'), ('interracial', 'Interracial'), ('pregnant', 'Pregnant'), ('milf', 'MILF'), ('big-tits', 'Big Tits'), ('voyeur', 'Voyeur'), ('lesbian', 'Lesbian'), ('black-girl', 'Black Girl'), ('gloryhole', 'Gloryhole'), ('facesitting', 'Facesitting'), ('cfnm', 'CFNM'), ('cartoon', 'Cartoon'), ('asian', 'Asian'), ('group', 'Group'), ('granny', 'Granny'), ('swinger', 'Swingers'), ('slave', 'Slave'), ('chubby', 'Chubby'), ('ass', 'Ass'), ('schoolgirl', 'Schoolgirl'), ('mature', 'Mature'), ('cosplay', 'Cosplay'), ('hd', 'HD'), ('gilf', 'GILF'), ('french', 'French'), ('69', '69'), ('housewife', 'Housewife'), ('fisting', 'Fisting'), ('big-pussy', 'Big Pussy'), ('spreading', 'Spreading'), ('party', 'Party'), ('dildo', 'Dildo'), ('spanking', 'Spanking'), ('latina', 'Latina'), ('gangbang', 'Gangbang'), ('pov', 'POV'), ('bondage', 'Bondage'), ('small-tits', 'Small Tits'), ('solo', 'Solo'), ('big-cock', 'Big Cock'), ('black-1', 'Black'), ('hairy', 'Hairy'), ('fake-taxi', 'Fake Taxi'), ('nipples', 'Nipples'), ('wife', 'Wife'), ('casting', 'Casting'), ('feet', 'Feet'), ('thong', 'Thong'), ('aged', 'Aged'), ('webcam', 'Webcam'), ('panties', 'Panties'), ('cumshot', 'Cumshot'), ('flashing', 'Flashing'), ('couple', 'Couple'), ('cuckold', 'Cuckold'), ('shower', 'Shower'), ('outdoor', 'Outdoor'), ('british', 'British'), ('cougar', 'Cougar'), ('stockings', 'Stockings'), ('wrestling', 'Wrestling'), ('double-penetration', 'Double Penetration'), ('indian', 'Indian'), ('ass-worship', 'Ass Worship'), ('yoga', 'Yoga'), ('huge-tits', 'Huge Tits'), ('handjob', 'Handjob'), ('german', 'German'), ('redhead', 'Redhead'), ('pussy', 'Pussy'), ('nude', 'Nude'), ('pantyhose', 'Pantyhose'), ('cameltoe', 'Cameltoe'), ('creampie', 'Creampie'), ('upskirt', 'Upskirt'), ('slut', 'Slut'), ('old-man', 'Old Man'), ('bbw', 'BBW'), ('wet', 'Wet'), ('czech', 'Czech'), ('sexy', 'Sexy'), ('skinny', 'Skinny'), ('hot', 'Hot'), ('natural-boobs', 'Natural Boobs'), ('lingerie', 'Lingerie'), ('ass-fuck', 'Ass Fuck'), ('bikini', 'Bikini'), ('bitch', 'Bitch'), ('doggystyle', 'Doggystyle'), ('russian', 'Russian'), ('beach', 'Beach'), ('pawg', 'PAWG'), ('ghetto', 'Ghetto'), ('babes', 'Babes'), ('thick', 'Thick'), ('nylon', 'Nylon'), ('footjob', 'Footjob'), ('fat', 'Fat'), ('blowjob', 'Blowjob'), ('deepthroat', 'Deepthroat'), ('shaved', 'Shaved Pussy'), ('ass-to-mouth', 'Ass To Mouth'), ('shorts', 'Shorts'), ('legs', 'Legs'), ('brunette', 'Brunette'), ('blonde', 'Blonde'), ('facial', 'Facial'), ('buttfucking', 'Buttfucking'), ('black-man', 'Black Man'), ('big-ass', 'Big Ass'), ('busty', 'Busty'), ('smoking', 'Smoking')]
    SPECIAL = [('best', 'Best Videos'), ('new', 'New Videos')]

    def getName(self):
        return "Lesbify"

    def init(self, extend=""):
        self.host = "https://lesbify.com"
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

    @staticmethod
    def _dur(sec):
        try:
            sec = int(sec)
        except Exception:
            return ''
        return '%d:%02d' % (sec // 60, sec % 60)

    def _parse_list(self, text):
        items, seen = [], set()
        pat = re.compile(
            r'data-gallery-id="(\d+)" data-duration="(\d+)"'
            r'.*?<a href="/video/\d+/[^"]*" class="u-card-link" title="([^"]*)"'
            r'.*?<source[^>]*srcset="([^"]+)"', re.S)
        for m in pat.finditer(text):
            vid, dur, name, pic = m.group(1), m.group(2), m.group(3), m.group(4)
            if vid in seen:
                continue
            seen.add(vid)
            items.append({
                'vod_id': vid,
                'vod_name': html_lib.unescape(name).strip(),
                'vod_pic': html_lib.unescape(pic),
                'vod_remarks': self._dur(dur),
                'group_id': vid,
            })
        return items

    def homeContent(self, filter):
        result = {'class': [], 'filters': {}, 'list': []}
        for tid, name in self.SPECIAL + self.CATS:
            result['class'].append({'type_id': tid, 'type_name': name})
        sort_filter = [{'key': 'sort', 'name': '排序', 'value': [
            {'n': '默认', 'v': ''}, {'n': 'Popular', 'v': 'popular'}]}]
        for tid, _ in self.CATS:
            result['filters'][tid] = sort_filter
        try:
            result['list'] = self.homeVideoContent()['list']
        except Exception as e:
            self.log(f"Lesbify首页获取出错: {e}")
        return result

    def homeVideoContent(self):
        return {'list': self._parse_list(self._get('/'))}

    def categoryContent(self, tid, pg, filter, extend):
        pg = int(pg)
        extend = extend or {}
        tid = str(tid)
        if tid == 'best':
            path = '/' if pg == 1 else f'/?page={pg}'
        elif tid == 'new':
            path = '/new/' if pg == 1 else f'/new/{pg}/'
        else:
            path = f'/videos/{tid}/' if pg == 1 else f'/videos/{tid}/{pg}/'
            if extend.get('sort') == 'popular':
                path += '?sort=popular'
        text = self._get(path)
        items = self._parse_list(text)
        has_next = 'rel="next"' in text
        return {'list': items, 'page': pg,
                'pagecount': pg + 1 if has_next else pg,
                'limit': len(items), 'total': 99999}

    def detailContent(self, ids):
        vod_id = str(ids[0]).split('/')[0]
        text = self._get(f'/video/{vod_id}/')
        plain = html_lib.unescape(text)
        title_m = re.search(r'property="og:title" content="([^"]+)"', text)
        if not title_m:
            title_m = re.search(r'<title>(.*?)</title>', text, re.S)
        name = html_lib.unescape(title_m.group(1)).replace(' - Lesbify.com', '').strip() if title_m else vod_id
        pic_m = re.search(r'property="og:image" content="([^"]+)"', text)
        dur_m = re.search(r'"duration":\[0,(\d+)\]', plain)
        url_m = re.search(r'"hls":\[0,"([^"]+)"\]', plain)
        play_url = url_m.group(1) if url_m else ''
        vod = {
            'vod_id': vod_id,
            'vod_name': name,
            'vod_pic': html_lib.unescape(pic_m.group(1)) if pic_m else '',
            'vod_remarks': self._dur(dur_m.group(1)) if dur_m else '',
            'group_id': vod_id,
            'vod_play_from': 'Lesbify',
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
        if 'there are no results' in text:
            return {'list': [], 'page': pg, 'pagecount': pg, 'limit': 0, 'total': 0}
        items = self._parse_list(text)
        has_next = 'rel="next"' in text
        return {'list': items, 'page': pg,
                'pagecount': pg + 1 if has_next else pg,
                'limit': len(items), 'total': 99999}

    def playerContent(self, flag, id, vipFlags):
        return {'parse': 0, 'playUrl': '', 'url': id,
                'header': {'User-Agent': self.headers['User-Agent'],
                           'Referer': self.host + '/'}}
