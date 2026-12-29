# coding=utf-8
import re
import json
from urllib.parse import quote
from base.spider import Spider as BaseSpider


class Spider(BaseSpider):
    def getName(self):
        return 'KISSAV'

    def init(self, extend=''):
        self.host = 'https://kissavs.com'
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36',
            'Referer': self.host + '/',
        }
        self.categories = [
            ('new', '新作', '/av/new/'),
            ('hot', '东京热', '/hotmovies/alwayshot/'),
            ('uncensored', '无码', '/av/theme/uncensored/update/'),
            ('chinese-subtitle', '中文字幕', '/av/theme/chinese-subtitle/update/'),
            ('uniform', '制服', '/av/theme/uniform/update/'),
            ('pantyhose', '丝袜', '/av/theme/pantyhose/update/'),
            ('roleplay', '角色剧情', '/av/theme/roleplay/update/'),
            ('lesbian', '女同', '/av/theme/lesbian/update/'),
            ('group-sex', '群交', '/av/theme/group-sex/update/'),
            ('pov', 'POV', '/av/theme/pov/update/'),
            ('hidden-cam', '偷拍', '/av/theme/hidden-cam/update/'),
            ('bdsm', 'BDSM', '/av/theme/bdsm/update/'),
            ('sex-only', '纯做', '/av/theme/sex-only/update/'),
        ]

    def _fetch(self, path):
        return self.fetch(self.host + path, headers=self.headers).text

    def _parse_list(self, html):
        videos = []
        seen = set()
        pics = {}
        for m in re.finditer(r'href="/video/([^/"]+)/"[^>]*>\s*<img[^>]*(?:z-image-loader-url|x-image-loader-url)="([^"]+\.bnc)"', html):
            pics.setdefault(m.group(1), m.group(2))
        # ld+json 里有标题和时长
        for m in re.finditer(r'<script type="application/ld\+json">(.*?)</script>', html, re.S):
            try:
                data = json.loads(m.group(1))
            except Exception:
                continue
            elements = (data.get('mainEntity') or {}).get('itemListElement') or []
            for el in elements:
                item = el.get('item') or {}
                url = item.get('url') or ''
                slug = url.rstrip('/').rsplit('/', 1)[-1]
                if not slug or slug in seen:
                    continue
                seen.add(slug)
                duration = item.get('duration') or ''
                dm = re.match(r'PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?', duration)
                remarks = ''
                if dm:
                    h, mi, s = (int(dm.group(i) or 0) for i in (1, 2, 3))
                    remarks = f'{h}:{mi:02d}:{s:02d}' if h else f'{mi}:{s:02d}'
                videos.append({
                    'vod_id': slug,
                    'vod_name': item.get('name', ''),
                    'vod_pic': pics.get(slug, ''),
                    'vod_remarks': remarks,
                    'group_id': slug,
                })
        if videos:
            return videos
        # 兜底: 卡片解析
        for m in re.finditer(r'href="/video/([^/"]+)/"[^>]*>\s*<img[^>]*alt="([^"]*)"', html):
            slug, name = m.group(1), m.group(2)
            if slug in seen:
                continue
            seen.add(slug)
            videos.append({'vod_id': slug, 'vod_name': name, 'vod_pic': '', 'vod_remarks': '', 'group_id': slug})
        return videos

    def _page_count(self, html):
        pages = [int(p) for p in re.findall(r'/page/(\d+)/', html)]
        return max(pages) if pages else 1

    def homeContent(self, filter):
        classes = [{'type_id': cid, 'type_name': name} for cid, name, _ in self.categories]
        try:
            html = self._fetch('/av/new/')
            videos = self._parse_list(html)
        except Exception:
            videos = []
        return {'class': classes, 'list': videos}

    def homeVideoContent(self):
        html = self._fetch('/av/new/')
        return {'list': self._parse_list(html)}

    def categoryContent(self, tid, pg, filter, extend):
        pg = int(pg)
        path = dict((cid, p) for cid, _, p in self.categories).get(tid, '/av/new/')
        if pg > 1:
            path = path + f'page/{pg}/'
        html = self._fetch(path)
        videos = self._parse_list(html)
        return {
            'list': videos,
            'page': pg,
            'pagecount': self._page_count(html),
            'limit': len(videos),
            'total': len(videos) * self._page_count(html),
        }

    def detailContent(self, ids):
        slug = ids[0]
        html = self._fetch(f'/video/{slug}/')
        title = ''
        m = re.search(r'<title>([^<]+)</title>', html)
        if m:
            title = m.group(1).split('|')[0].strip()
        pic = ''
        m = re.search(r'"thumbnailUrl":\s*"([^"]+)"', html)
        if m:
            pic = m.group(1)
        m3u8 = ''
        m = re.search(r'(https?://[^"\']+\.m3u8[^"\']*)', html)
        if m:
            m3u8 = m.group(1)
        vod = {
            'vod_id': slug,
            'vod_name': title,
            'vod_pic': pic,
            'vod_remarks': '',
            'vod_play_from': 'KISSAV',
            'vod_play_url': f'播放${m3u8}' if m3u8 else '',
            'group_id': slug,
        }
        return {'list': [vod]}

    def searchContent(self, key, quick, pg='1'):
        pg = int(pg)
        path = f'/search/{quote(key)}/'
        if pg > 1:
            path += f'page/{pg}/'
        html = self._fetch(path)
        videos = self._parse_list(html)
        return {
            'list': videos,
            'page': pg,
            'pagecount': self._page_count(html),
            'limit': len(videos),
            'total': len(videos),
        }

    def playerContent(self, flag, id, vipFlags):
        return {
            'parse': 0,
            'url': id,
            'header': {'Referer': self.host + '/', 'User-Agent': self.headers['User-Agent']},
        }
