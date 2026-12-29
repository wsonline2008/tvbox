# coding=utf-8
#!/usr/bin/python
import sys
sys.path.append('..')
from base.spider import Spider
import base64
import html as html_lib
import json
import re
import urllib.parse


class Spider(Spider):
    # 金牌影院 https://www.jpys.cc （MacCMS）
    # 分类/详情/搜索走 HTML，播放页解析 player_aaaa 的 m3u8

    def getName(self):
        return "金牌影院"

    def init(self, extend=""):
        self.host = "https://www.jpys.cc"
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Linux; Android 11) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Mobile Safari/537.36',
            'Referer': self.host + '/',
        }

    def isVideoFormat(self, url):
        return False

    def manualVideoCheck(self):
        return True

    def homeContent(self, filter):
        classes = [
            {'type_id': '1', 'type_name': '电影'},
            {'type_id': '2', 'type_name': '电视剧'},
            {'type_id': '3', 'type_name': '综艺'},
            {'type_id': '4', 'type_name': '动漫'},
        ]
        areas = ['大陆', '香港', '台湾', '美国', '日本', '韩国', '印度', '泰国', '英国', '法国', '德国', '加拿大', '俄罗斯', '巴西']
        langs = ['国语', '普通话', '英语', '粤语', '韩语', '日语', '泰语', '其他']
        type_classes = {
            '1': ['动作', '喜剧', '爱情', '恐怖', '科幻', '剧情', '伦理', '战争', '情色', '犯罪', '动画', '奇幻', '武侠', '冒险', '悬疑', '惊悚', '古装', '历史', '运动'],
            '2': ['古装', '战争', '喜剧', '家庭', '犯罪', '动作', '奇幻', '剧情', '历史'],
            '3': ['真人秀', '选秀', '情感', '访谈', '旅游', '音乐', '美食', '纪实', '曲艺', '生活', '游戏', '互动'],
            '4': ['动作', '科幻', '热血', '推理', '搞笑', '冒险', '萝莉', '校园', '机战', '运动', '战争', '其他'],
        }
        filters = {}
        for c in classes:
            filters[c['type_id']] = [
                {'key': 'class', 'name': '类型', 'value': [{'n': '全部', 'v': ''}] + [
                    {'n': t, 'v': t} for t in type_classes[c['type_id']]]},
                {'key': 'lang', 'name': '语言', 'value': [{'n': '全部', 'v': ''}] + [
                    {'n': l, 'v': l} for l in langs]},
                {'key': 'by', 'name': '排序', 'value': [
                    {'n': '时间', 'v': 'time'}, {'n': '人气', 'v': 'hits'}, {'n': '评分', 'v': 'score'}]},
                {'key': 'year', 'name': '年份', 'value': [{'n': '全部', 'v': ''}] + [
                    {'n': str(y), 'v': str(y)} for y in range(2026, 2014, -1)]},
                {'key': 'area', 'name': '地区', 'value': [{'n': '全部', 'v': ''}] + [
                    {'n': a, 'v': a} for a in areas]},
            ]
        result = {'class': classes, 'filters': filters, 'list': []}
        try:
            result['list'] = self.categoryContent('1', '1', False, {}).get('list', [])
        except Exception as e:
            self.log(f"金牌首页获取出错: {e}")
        return result

    def homeVideoContent(self):
        return {'list': self.categoryContent('1', '1', False, {}).get('list', [])}

    def _parse_list(self, page):
        videos = []
        seen = set()
        pattern = re.compile(
            r'href="/index\.php/vod/detail/id/(\d+)\.html"\s+title="([^"]*)"\s+data-original="([^"]*)"'
            r'(?:.*?<span class="pic-text">([^<]*)</span>)?',
            re.S,
        )
        for vid, name, pic, remarks in pattern.findall(page):
            if vid in seen:
                continue
            seen.add(vid)
            videos.append({
                'vod_id': vid,
                'vod_name': html_lib.unescape(name),
                'vod_pic': pic,
                'vod_remarks': html_lib.unescape(remarks or '').strip(),
                'group_id': vid,
            })
        return videos

    def categoryContent(self, tid, pg, filter, extend):
        pg = int(pg)
        extend = extend or {}
        parts = []
        for key in ('by', 'year', 'area', 'class', 'lang'):
            value = extend.get(key)
            if value:
                parts.append(f"{key}/{urllib.parse.quote(str(value))}")
        parts.append(f"id/{tid}")
        if pg > 1:
            parts.append(f"page/{pg}")
        url = self.host + "/index.php/vod/show/" + "/".join(parts) + ".html"
        page = self.fetch(url, headers=self.headers).text
        videos = self._parse_list(page)
        pages = [int(p) for p in re.findall(r'/page/(\d+)\.html', page)]
        pagecount = max(pages) if pages else pg
        return {
            'list': videos,
            'page': pg,
            'pagecount': pagecount,
            'limit': len(videos),
            'total': pagecount * max(len(videos), 1),
        }

    def detailContent(self, ids):
        vid = str(ids[0])
        url = f"{self.host}/index.php/vod/detail/id/{vid}.html"
        page = self.fetch(url, headers=self.headers).text
        name = re.search(r'<h1[^>]*>([^<]+)</h1>', page)
        pic = re.search(r'data-original="([^"]+)"', page)
        remarks = re.search(r'状态：<span[^>]*>([^<]+)</span>', page)
        actor = re.search(r'主演：([^<]+)</p>', page)
        director = re.search(r'导演：([^<]+)</p>', page)
        content = re.search(r'class="detail-content"[^>]*>(.*?)</span>', page, re.S)
        sources = {}
        for sid, nid, ep_name in re.findall(
            r'href="/index\.php/vod/play/id/%s/sid/(\d+)/nid/(\d+)\.html"[^>]*>([^<]+)</a>' % re.escape(vid), page
        ):
            ep_name = ep_name.strip()
            if ep_name == '立即播放':
                continue
            play_url = f"{self.host}/index.php/vod/play/id/{vid}/sid/{sid}/nid/{nid}.html"
            sources.setdefault(sid, {})[int(nid)] = f"{ep_name}${play_url}"
        play_from = []
        play_url = []
        for sid in sorted(sources, key=int):
            play_from.append(f"线路{sid}")
            play_url.append('#'.join(sources[sid][n] for n in sorted(sources[sid])))
        vod = {
            'vod_id': vid,
            'group_id': vid,
            'vod_name': html_lib.unescape(name.group(1).strip()) if name else '',
            'vod_pic': pic.group(1) if pic else '',
            'vod_remarks': remarks.group(1).strip() if remarks else '',
            'vod_actor': actor.group(1).strip() if actor else '',
            'vod_director': director.group(1).strip() if director else '',
            'vod_content': html_lib.unescape(re.sub(r'<[^>]+>', '', content.group(1))).strip() if content else '',
            'vod_play_from': '$$$'.join(play_from),
            'vod_play_url': '$$$'.join(play_url),
        }
        return {'list': [vod]}

    def searchContent(self, key, quick, pg="1"):
        pg = int(pg)
        url = f"{self.host}/index.php/vod/search/page/{pg}/wd/{urllib.parse.quote(key)}.html"
        page = self.fetch(url, headers=self.headers).text
        videos = self._parse_list(page)
        pages = [int(p) for p in re.findall(r'/vod/search/page/(\d+)/wd/', page)]
        return {
            'list': videos,
            'page': pg,
            'pagecount': max(pages) if pages else pg,
            'limit': len(videos),
            'total': len(videos),
        }

    def playerContent(self, flag, id, vipFlags):
        if id.startswith('http') and '/vod/play/' in id:
            page = self.fetch(id, headers=self.headers).text
            m = re.search(r'var player_\w+=(\{.*?\})</script>', page, re.S)
            if m:
                data = json.loads(m.group(1))
                play_url = data.get('url', '')
                encrypt = data.get('encrypt', 0)
                if encrypt == 1:
                    play_url = urllib.parse.unquote(play_url)
                elif encrypt == 2:
                    play_url = urllib.parse.unquote(base64.b64decode(play_url).decode('utf-8', 'ignore'))
                return {'parse': 0, 'playUrl': '', 'url': play_url, 'header': self.headers}
        return {'parse': 0, 'playUrl': '', 'url': id, 'header': self.headers}

    def localProxy(self, param):
        return None

    def destroy(self):
        pass
