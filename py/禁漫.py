# coding=utf-8
import re
import html as html_lib
from urllib.parse import quote
from base.spider import Spider as BaseSpider


class Spider(BaseSpider):
    def getName(self):
        return '禁漫'

    def init(self, extend=''):
        self.host = 'https://y3tt6.mivla.cc'
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36',
            'Referer': self.host + '/',
        }
        self.cookie = ''
        # (type_id, 名称, 路径, 分页后缀格式)
        self.categories = [
            ('mv', '全部视频', '/mv/all', '/page/{pg}'),
            ('mv/gccm', '国产传媒', '/mv/all/gccm', '/{pg}'),
            ('mv/gcsp', '国产视频', '/mv/all/gcsp', '/{pg}'),
            ('mv/rbav', '日本AV', '/mv/all/rbav', '/{pg}'),
            ('mv/gqav', '高清AV', '/mv/all/gqav', '/{pg}'),
            ('mv/wmlc', '无码流出', '/mv/all/wmlc', '/{pg}'),
            ('mv/cgbl', '吃瓜爆料', '/mv/all/cgbl', '/{pg}'),
            ('mv/zbfl', '主播福利', '/mv/all/zbfl', '/{pg}'),
            ('mv/tp', '偷拍摄像', '/mv/all/tp', '/{pg}'),
            ('mv/cyll', '次元姑娘', '/mv/all/cyll', '/{pg}'),
            ('cartoon', '动漫', '/cartoon/all', '/page/{pg}'),
            ('cartoon/3ddm', '3D动漫', '/cartoon/all/3ddm', '/{pg}'),
            ('cartoon/trrb', '同人热播', '/cartoon/all/trrb', '/{pg}'),
            ('drama', '短剧', '/drama/all', '/page/{pg}'),
            ('drama/aidduanju', 'AI短剧', '/drama/all/aidduanju', '/{pg}'),
        ]

    def _fetch(self, path):
        headers = dict(self.headers)
        if self.cookie:
            headers['Cookie'] = self.cookie
        text = self.fetch(self.host + path, headers=headers).text
        # 详情/搜索页有 Cookie 检查: 提取 _mg 后带上重试
        if '<title>加载中</title>' in text:
            m = re.search(r'_mg=[a-f0-9]+', text)
            if m:
                self.cookie = m.group(0)
                headers['Cookie'] = self.cookie
                text = self.fetch(self.host + path, headers=headers).text
        return text

    def _parse_list(self, text):
        videos = []
        seen = set()
        pattern = re.compile(
            r'href="/(mv|cartoon|drama)/detail/(\d+)"[^>]*>\s*<img[^>]*data-src="([^"]*)"[^>]*alt="([^"]*)"[^>]*>.*?'
            r'<span class="jm-vcard__dur">([^<]*)</span>', re.S)
        for m in pattern.finditer(text):
            kind, vid, pic, name, dur = m.group(1), m.group(2), m.group(3), m.group(4), m.group(5)
            key = f'{kind}:{vid}'
            if key in seen:
                continue
            seen.add(key)
            videos.append({
                'vod_id': key,
                'vod_name': html_lib.unescape(name),
                'vod_pic': pic,
                'vod_remarks': dur.strip(),
                'group_id': key,
            })
        if videos:
            return videos
        for m in re.finditer(r'href="/(mv|cartoon|drama)/detail/(\d+)"[^>]*>([^<]{2,})</a>', text):
            key = f'{m.group(1)}:{m.group(2)}'
            if key in seen:
                continue
            seen.add(key)
            videos.append({
                'vod_id': key,
                'vod_name': html_lib.unescape(m.group(3).strip()),
                'vod_pic': '',
                'vod_remarks': '',
                'group_id': key,
            })
        return videos

    def _page_count(self, text):
        m = re.search(r'data-rec-total="(\d+)"', text)
        if m:
            return max(1, (int(m.group(1)) + 19) // 20)
        pages = [int(p) for p in re.findall(r'href="[^"]*/(\d+)"[^>]*>(?:\d+|末页)</a>', text)]
        return max(pages) if pages else 1

    def homeContent(self, filter):
        classes = [{'type_id': cid, 'type_name': name} for cid, name, _, _ in self.categories]
        try:
            videos = self._parse_list(self._fetch('/mv/all'))
        except Exception:
            videos = []
        return {'class': classes, 'list': videos}

    def homeVideoContent(self):
        return {'list': self._parse_list(self._fetch('/mv/all'))}

    def categoryContent(self, tid, pg, filter, extend):
        pg = int(pg)
        cat = next((c for c in self.categories if c[0] == tid), self.categories[0])
        path = cat[2] + (cat[3].format(pg=pg) if pg > 1 else '')
        text = self._fetch(path)
        videos = self._parse_list(text)
        return {
            'list': videos,
            'page': pg,
            'pagecount': self._page_count(text),
            'limit': len(videos),
            'total': len(videos) * self._page_count(text),
        }

    def detailContent(self, ids):
        kind, _, vid = ids[0].partition(':')
        if not vid:
            kind, vid = 'mv', ids[0]
        text = self._fetch(f'/{kind}/detail/{vid}')
        title = ''
        m = re.search(r'<h1[^>]*>([^<]+)</h1>', text)
        if m:
            title = html_lib.unescape(m.group(1).strip())
        play_url = ''
        m = re.search(r'"(?:view_)?url":\s*"(\\/media\\/m3u8[^"]+)"', text)
        if m:
            play_url = self.host + m.group(1).replace('\\/', '/')
        else:
            m = re.search(r'(https?://[^"\']+\.m3u8[^"\']*)', text)
            if m:
                play_url = m.group(1)
        vod = {
            'vod_id': ids[0],
            'vod_name': title,
            'vod_pic': '',
            'vod_remarks': '',
            'vod_play_from': '禁漫',
            'vod_play_url': f'播放${play_url}' if play_url else '',
            'group_id': ids[0],
        }
        return {'list': [vod]}

    def searchContent(self, key, quick, pg='1'):
        pg = int(pg)
        path = f'/mv/search/{quote(key)}'
        if pg > 1:
            path += f'/page/{pg}'
        text = self._fetch(path)
        videos = self._parse_list(text)
        return {
            'list': videos,
            'page': pg,
            'pagecount': self._page_count(text),
            'limit': len(videos),
            'total': len(videos),
        }

    def playerContent(self, flag, id, vipFlags):
        return {
            'parse': 0,
            'url': id,
            'header': {'Referer': self.host + '/', 'User-Agent': self.headers['User-Agent']},
        }
