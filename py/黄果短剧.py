# coding=utf-8
#!/usr/bin/python
import sys
sys.path.append('..')
from base.spider import Spider
import html as html_lib
import json
import re
import urllib.parse


class Spider(Spider):
    # 黄果短剧 https://www.md44.cc （MacCMS）
    # 分类走 HTML 列表页（接口 t 参数过滤无效），详情/搜索走 api.php 接口

    def getName(self):
        return "黄果短剧"

    def init(self, extend=""):
        self.host = "https://www.md44.cc"
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Linux; Android 11) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Mobile Safari/537.36',
            'Referer': self.host + '/',
        }

    def isVideoFormat(self, url):
        return False

    def manualVideoCheck(self):
        return True

    _json_cache = {}

    def _load_json(self, name='1.json'):
        # 原创短剧已爬成 JSON 放接口仓库，手机连不上原站也能看
        if name in Spider._json_cache:
            return Spider._json_cache[name]
        bases = [
            'https://down.nigx.cn/raw.githubusercontent.com/wsonline2008/tvbox/refs/heads/master/',
            'https://cdn.jsdelivr.net/gh/wsonline2008/tvbox@master/',
            'https://raw.githubusercontent.com/wsonline2008/tvbox/master/',
        ]
        for base in bases:
            try:
                rsp = self.fetch(base + 'py/huangguo/' + name, headers=self.headers)
                data = json.loads(rsp.text)
                Spider._json_cache[name] = data.get('list', [])
                return Spider._json_cache[name]
            except Exception as e:
                self.log(f"黄果短剧JSON加载失败 {base}{name}: {e}")
        Spider._json_cache[name] = []
        return Spider._json_cache[name]

    def _api(self, params):
        url = self.host + "/api.php/provide/vod/?" + urllib.parse.urlencode(params)
        rsp = self.fetch(url, headers=self.headers)
        return json.loads(rsp.text)

    def _item(self, it):
        return {
            'vod_id': str(it.get('vod_id', '')),
            'vod_name': html_lib.unescape(str(it.get('vod_name', ''))),
            'vod_pic': it.get('vod_pic', ''),
            'vod_remarks': it.get('vod_remarks', ''),
            'vod_class': it.get('vod_class', ''),
            'group_id': str(it.get('vod_id', '')),
        }

    def homeContent(self, filter):
        result = {'class': [], 'list': []}
        try:
            data = self._api({'ac': 'list', 'pg': 1})
            result['class'] = [
                {'type_id': str(c.get('type_id')), 'type_name': c.get('type_name', '')}
                for c in data.get('class', [])
            ]
        except Exception as e:
            self.log(f"黄果短剧分类获取出错: {e}")
        if not result['class']:
            result['class'] = [{'type_id': '1', 'type_name': '原创短剧'}]
        result['class'].append({'type_id': 'dup', 'type_name': '单集疑似重复'})
        try:
            result['list'] = self.homeVideoContent()['list']
        except Exception as e:
            self.log(f"黄果短剧首页获取出错: {e}")
        return result

    def homeVideoContent(self):
        # 首页推荐：原创短剧第一页
        return {'list': self.categoryContent('1', '1', False, {}).get('list', [])}

    def categoryContent(self, tid, pg, filter, extend):
        pg = int(pg)
        if str(tid) in ('1', 'dup'):
            items = self._load_json('dup.json' if str(tid) == 'dup' else '1.json')
            if items:
                return {
                    'list': [{k: it.get(k, '') for k in ('vod_id', 'vod_name', 'vod_pic', 'vod_remarks', 'vod_class', 'group_id')} for it in items],
                    'page': 1,
                    'pagecount': 1,
                    'limit': len(items),
                    'total': len(items),
                }
        if pg == 1:
            url = f"{self.host}/index.php/vod/type/id/{tid}.html"
        else:
            url = f"{self.host}/index.php/vod/type/id/{tid}/page/{pg}.html"
        rsp = self.fetch(url, headers=self.headers)
        page = rsp.text
        videos = []
        seen = set()
        pattern = re.compile(
            r'href="/index\.php/vod/detail/id/(\d+)\.html"\s+title="([^"]*)"\s+data-original="([^"]*)"'
            r'.*?<span class="pic-text[^"]*"><b>([^<]*)</b></span>',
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
                'vod_remarks': html_lib.unescape(remarks).strip(),
                'group_id': vid,
            })
        pages = [int(p) for p in re.findall(r'/vod/type/id/%s/page/(\d+)\.html' % re.escape(str(tid)), page)]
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
        for it in self._load_json():
            if str(it.get('vod_id')) == vid:
                return {'list': [it]}
        url = f"{self.host}/index.php/vod/detail/id/{vid}.html"
        page = self.fetch(url, headers=self.headers).text
        name = re.search(r'<h1 class="title">([^<]+)</h1>', page)
        pic = re.search(r'data-original="([^"]+)"', page)
        remarks = re.search(r'状态：<span[^>]*>([^<]+)</span>', page)
        actor = re.search(r'主演：([^<]+)</p>', page)
        director = re.search(r'导演：([^<]+)</p>', page)
        content = re.search(r'class="detail-content"[^>]*>(.*?)</span>', page, re.S)
        # 剧集：按播放源 sid 分组，集名$播放页地址，播放时再解析 m3u8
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
            'vod_name': html_lib.unescape(name.group(1)) if name else '',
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
        videos = []
        seen = set()
        pattern = re.compile(
            r'href="/index\.php/vod/detail/id/(\d+)\.html"\s+title="([^"]*)"\s+data-original="([^"]*)"'
            r'.*?<span class="pic-text[^"]*"><b>([^<]*)</b></span>',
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
                'vod_remarks': html_lib.unescape(remarks).strip(),
                'group_id': vid,
            })
        pages = [int(p) for p in re.findall(r'/vod/search/page/(\d+)/wd/', page)]
        return {
            'list': videos,
            'page': pg,
            'pagecount': max(pages) if pages else pg,
            'limit': len(videos),
            'total': len(videos),
        }

    def playerContent(self, flag, id, vipFlags):
        # id 是播放页地址，解析 player_aaaa 里的 m3u8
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
                    import base64
                    play_url = urllib.parse.unquote(base64.b64decode(play_url).decode('utf-8', 'ignore'))
                return {'parse': 0, 'playUrl': '', 'url': play_url, 'header': self.headers}
        return {'parse': 0, 'playUrl': '', 'url': id, 'header': self.headers}

    def localProxy(self, param):
        return None

    def destroy(self):
        pass
