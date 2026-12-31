# coding=utf-8
#!/usr/bin/python
import sys
sys.path.append('..')
from base.spider import Spider
import html as html_lib
import re
import urllib.parse


class Spider(Spider):
    # YourLesbians https://yourlesbians.com （KVS）
    # 免费全长 mp4（480p/720p），但 get_file 链接必须带详情页下发的
    # kt_acctoken/PHPSESSID Cookie（与客户端 IP 绑定），无 Cookie 返回 403。
    # 因此详情把 Cookie 拼在播放 id 后（url|cookie），playerContent 拆出放 header。
    # 列表封面为明文 jpg；列表 data-preview 是预览 mp4，不用。

    CATEGORIES = [
        ('sensual-lesbian-porn', 'Sensual Lesbian'),
        ('lesbian-scissoring-porn', 'Lesbian Scissoring'),
        ('hairy-lesbian-porn', 'Hairy Lesbian'),
        ('lesbian-sex-in-60-seconds-porn', 'Lesbian Sex In 60 Seconds'),
        ('petite-lesbian-porn', 'Petite Lesbian'),
        ('lesbian-masturbation-porn', 'Lesbian Masturbation'),
        ('lesbian-stepmom-porn', 'Lesbian Stepmom'),
        ('lesbian-milf-porn', 'Lesbian MILF'),
        ('lesbian-pov-porn', 'Lesbian POV'),
        ('ebony-lesbian-porn', 'Ebony Lesbian'),
        ('lesbian-fingering-porn', 'Lesbian Fingering'),
        ('lesbian-massage-porn', 'Lesbian Massage'),
        ('solo-female-masturbation-porn', 'Solo Female Masturbation'),
        ('lesbian-dildo-porn', 'Lesbian Dildo'),
        ('lesbian-pussy-licking-porn', 'Lesbian Pussy Licking'),
        ('mature-lesbian-porn', 'Mature Lesbian'),
        ('big-booty-lesbians', 'Big Booty Lesbian'),
        ('big-tits-lesbian-porn', 'Big Tits Lesbian'),
        ('lesbian-teen-porn', 'Lesbian Teen'),
        ('latina-lesbian-porn', 'Latina Lesbian'),
        ('chinese-lesbian-porn', 'Chinese Lesbian'),
        ('interracial-lesbian-porn', 'Interracial Lesbian'),
        ('lesbians-kissing-porn', 'Lesbians Kissing'),
        ('lesbian-threesome-porn', 'Lesbian Threesome'),
        ('lesbian-anal-porn', 'Lesbian Anal'),
        ('vintage-lesbian-porn', 'Vintage Lesbian'),
        ('lesbian-babysitter-porn', 'Lesbian Babysitter'),
        ('anal-fingering-porn', 'Anal Fingering'),
        ('submissive-lesbian-porn', 'Submissive Lesbian'),
        ('lesbian-fisting-porn', 'Lesbian Fisting'),
        ('black-lesbian-porn', 'Black Lesbian'),
        ('kinky-lesbian-porn', 'Kinky Lesbian'),
        ('lesbian-foot-worship', 'Lesbian Foot Worship'),
        ('old-and-young-lesbian-porn', 'Old And Young Lesbian'),
        ('amateur-lesbian-porn', 'Amateur Lesbian'),
        ('lesbian-cosplay-porn', 'Lesbian Cosplay'),
        ('homemade-lesbian-porn', 'Homemade Lesbian'),
        ('lesbian-orgy-porn', 'Lesbian Orgy'),
        ('hardcore-lesbian-porn', 'Hardcore Lesbian'),
        ('lesbian-onlyfans-porn', 'Lesbian OnlyFans'),
        ('lesbian-spanking-porn', 'Lesbian Spanking'),
        ('lezdom-porn', 'Lezdom'),
        ('lesbian-strapon-porn', 'Lesbian Strapon'),
        ('lesbian-squirt-porn', 'Lesbian Squirt'),
        ('lesbian-bdsm-porn', 'Lesbian BDSM'),
        ('bbw-lesbian-porn', 'BBW Lesbian'),
        ('young-lesbian-porn', 'Young Lesbian'),
        ('asian-lesbian-porn', 'Asian Lesbian'),
        ('lesbian-foursome-porn', 'Lesbian Foursome'),
        ('lesbian-furry-porn', 'Lesbian Furry'),
        ('lesbian-slave-porn', 'Lesbian Slave'),
        ('first-time-lesbian-porn', 'First Time Lesbian'),
        ('lesbian-wrestling-porn', 'Lesbian Wrestling'),
        ('public-lesbian-porn', 'Public Lesbian'),
        ('lesbian-breastfeeding-porn', 'Lesbian Breastfeeding'),
        ('lesbian-hentai-porn', 'Lesbian Hentai'),
        ('solo-female-seduction-porn', 'Solo Female Seduction'),
    ]
    # type_id -> 路径
    TOP = [('latest', 'Latest', '/lesbian-videos/'),
           ('top-rated', 'Top Rated', '/top-rated/'),
           ('most-popular', 'Most Popular', '/most-popular/')]

    def getName(self):
        return "YourLesbians"

    def init(self, extend=""):
        self.host = "https://yourlesbians.com"
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Mobile Safari/537.36',
            'Referer': self.host + '/',
        }
        self.cookie = ''

    def isVideoFormat(self, url):
        return False

    def manualVideoCheck(self):
        return True

    def _get(self, path, extra_headers=None):
        headers = dict(self.headers)
        if extra_headers:
            headers.update(extra_headers)
        rsp = self.fetch(self.host + path, headers=headers)
        # 捕获下发的 Cookie（kt_acctoken 与 IP 绑定，播放必需）
        try:
            jar = getattr(rsp, 'cookies', None)
            if jar:
                pairs = []
                try:
                    pairs = [f'{k}={v}' for k, v in jar.get_dict().items()]
                except Exception:
                    pairs = [f'{c.name}={c.value}' for c in jar]
                if pairs:
                    self.cookie = '; '.join(pairs)
            if not self.cookie:
                sc = rsp.headers.get('Set-Cookie', '') if getattr(rsp, 'headers', None) else ''
                pairs = re.findall(r'(kt_acctoken|PHPSESSID)=([^;,\s]+)', sc or '')
                if pairs:
                    self.cookie = '; '.join(f'{k}={v}' for k, v in pairs)
        except Exception:
            pass
        return rsp.text

    def _parse_list(self, text):
        items, seen = [], set()
        pat = re.compile(
            r'href="https://yourlesbians\.com/video/([a-z0-9\-]+)/"\s+title="([^"]*)"'
            r'.*?<img[^>]*data-original="([^"]+)"'
            r'(?:.*?<div class="time">([^<]*)</div>)?', re.S)
        for m in pat.finditer(text):
            slug, name, pic, dur = m.group(1), m.group(2), m.group(3), (m.group(4) or '').strip()
            if slug in seen:
                continue
            seen.add(slug)
            items.append({
                'vod_id': slug,
                'vod_name': html_lib.unescape(name).strip(),
                'vod_pic': pic,
                'vod_remarks': dur,
                'group_id': slug,
            })
        return items

    def _pagecount(self, text, pg, items):
        # 只看分页块，避免相关推荐等其他 block 的 from: 干扰
        m = re.search(r'_pagination">(.*?)</div>', text, re.S)
        scope = m.group(1) if m else text
        pages = [int(p) for p in re.findall(
            r'data-parameters="[^"]*from(?:_videos\+from_albums)?:(\d+)', scope)]
        if pages:
            return max(max(pages), pg)
        return pg + 1 if len(items) >= 20 else pg

    def homeContent(self, filter):
        result = {'class': [], 'filters': {}, 'list': []}
        for tid, name, _ in self.TOP:
            result['class'].append({'type_id': tid, 'type_name': name})
        for slug, name in self.CATEGORIES:
            result['class'].append({'type_id': 'cat:' + slug, 'type_name': name})
        try:
            result['list'] = self.homeVideoContent()['list']
        except Exception as e:
            self.log(f"YourLesbians首页获取出错: {e}")
        return result

    def homeVideoContent(self):
        return {'list': self._parse_list(self._get('/lesbian-videos/'))}

    def categoryContent(self, tid, pg, filter, extend):
        pg = int(pg)
        tid = str(tid)
        top = dict((t, p) for t, _, p in self.TOP)
        if tid in top:
            path = top[tid]
        elif tid.startswith('cat:'):
            path = '/categories/' + tid[4:] + '/'
        else:
            path = '/lesbian-videos/'
        if pg > 1:
            path += f'{pg}/'
        text = self._get(path)
        items = self._parse_list(text)
        return {'list': items, 'page': pg,
                'pagecount': self._pagecount(text, pg, items),
                'limit': len(items), 'total': 99999}

    def detailContent(self, ids):
        slug = str(ids[0])
        text = self._get(f'/video/{slug}/')
        title_m = re.search(r'property="og:title" content="([^"]+)"', text)
        if not title_m:
            title_m = re.search(r'<title>(.*?)</title>', text, re.S)
        name = html_lib.unescape(title_m.group(1)).strip() if title_m else slug
        pic_m = re.search(r'property="og:image" content="([^"]+)"', text)
        # flashvars: video_url(480p) / video_alt_url(720p)，带 v-acctoken
        plays = []
        alt = re.search(r"video_alt_url:\s*'([^']+)'.*?video_alt_url_text:\s*'([^']*)'", text, re.S)
        main = re.search(r"video_url:\s*'([^']+)'.*?video_url_text:\s*'([^']*)'", text, re.S)
        for m in (alt, main):
            if m:
                label = m.group(2).strip() or '播放'
                url = m.group(1)
                if self.cookie:
                    url = url + '|' + self.cookie
                plays.append(f'{label}${url}')
        vod = {
            'vod_id': slug,
            'vod_name': name,
            'vod_pic': pic_m.group(1) if pic_m else '',
            'vod_remarks': '',
            'group_id': slug,
            'vod_play_from': 'YourLesbians',
            'vod_play_url': '#'.join(plays),
        }
        return {'list': [vod]}

    def searchContent(self, key, quick, pg='1'):
        pg = int(pg)
        q = urllib.parse.quote_plus(key)
        if pg <= 1:
            text = self._get(f'/search/{q}/')
        else:
            # 搜索分页走 KVS async block
            path = (f'/search/{q}/?mode=async&function=get_block'
                    f'&block_id=list_videos_videos_list_search_result'
                    f'&q={q}&sort_by=video_viewed&from_videos={pg}&from_albums={pg}')
            text = self._get(path, {'X-Requested-With': 'XMLHttpRequest'})
        items = self._parse_list(text)
        return {'list': items, 'page': pg,
                'pagecount': self._pagecount(text, pg, items),
                'limit': len(items), 'total': 99999}

    def playerContent(self, flag, id, vipFlags):
        url, _, cookie = str(id).partition('|')
        header = {'User-Agent': self.headers['User-Agent'],
                  'Referer': self.host + '/'}
        cookie = cookie or getattr(self, 'cookie', '')
        if cookie:
            header['Cookie'] = cookie
        return {'parse': 0, 'playUrl': '', 'url': url, 'header': header}
