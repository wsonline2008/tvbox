# coding=utf-8
#!/usr/bin/python
import sys
sys.path.append('..')
from base.spider import Spider
import html as html_lib
import re
import urllib.parse


class Spider(Spider):
    # 呦呦 https://m14on.navlu.cc （91Hub）
    # 视频 /video/{id}/，AV /av/{id}/，播放走站内 /media/m3u8/ 代理（直链403）
    # 封面 .bnc ECB / imkrq jpeg CBC 加密，APP 2.8.3 可解

    MOVIE = [
        ('jtll','家庭乱伦'),('llsn','美女少女'),('jmtt','禁漫天堂'),('whmx','网黄明星'),
        ('snsf','熟女少妇'),('tpzp','偷拍自拍'),('qjmj','强奸迷奸'),('zwgc','自慰高潮'),
        ('lqzk','猎奇重口'),('hsam','会所按摩'),('nsjn','男上加男'),('hlcg','黑料吃瓜'),
        ('ryts','人妖TS'),('xyss','校园师生'),('tyjr','童颜巨乳'),('gccm','国产传媒'),
        ('gcsj','国产三级'),('rhll','日韩伦理'),('omjq','欧美激情'),('mhyz','媚黑一族'),
        ('thds','探花大神'),('flj','福利姬'),('zfyh','制服诱惑'),('wtns','无套内射'),
        ('aihl','AI换脸'),('smdj','SM调教'),('whzb','网黄主播'),('hwds','户外搭讪'),
        ('czyh','车震野合'),('ntll','女同拉拉'),('lmhq','绿帽换妻'),('crzy','成人综艺'),
        ('bhnx','白虎嫩穴'),('gytq','勾引偷情'),('zjgj','足交肛交'),('drqj','多人群交'),
        ('yysj','异域三级'),('ycjx','原创精选'),('zqbb','足球宝贝'),('aicrdj','AI成人短剧'),
    ]
    AV = [('av_update','AV更新'),('av_new','AV新作'),('av_hotmovie','AV热门'),('av_play','AV播放榜')]
    THEMES = [('','全部'),('dpqj','多P群交'),('jsjq','角色剧情'),('swmt','丝袜美腿'),
              ('nysj','男友视角'),('zwzm','中文字幕'),('zfyh','制服诱惑'),('zndj','主奴调教'),
              ('lrqb','凌辱强暴'),('zjkp','直接开啪'),('dstp','盗摄偷拍'),('nthy','女同欢愉'),
              ('wmjf','无码解放')]
    SORTS = [('latest','最近更新'),('hot','近期最佳'),('popular','最多观看'),('favorites','最多收藏')]

    def getName(self):
        return "呦呦"

    def init(self, extend=""):
        self.host = "https://m14on.navlu.cc"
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

    def _parse_list(self, text, kind):
        items, seen = [], set()
        pat = re.compile(
            r'href="/' + kind + r'/(\d+)/"[^>]*>\s*<div class="poster.*?<img[^>]*data-src="([^"]+)" alt="([^"]*)"'
            r'(?:.*?<div class="text-sm[^"]*bg-black[^"]*">([^<]*)</div>)?', re.S)
        for m in pat.finditer(text):
            vid, pic, name, dur = m.group(1), m.group(2), m.group(3), (m.group(4) or '').strip()
            if vid in seen:
                continue
            seen.add(vid)
            items.append({
                'vod_id': kind + ':' + vid,
                'vod_name': html_lib.unescape(name).strip(),
                'vod_pic': pic,
                'vod_remarks': dur,
                'group_id': vid,
            })
        if not items:  # 兜底：简单卡片
            for m in re.finditer(r'href="/' + kind + r'/(\d+)/".*?data-src="([^"]+)" alt="([^"]*)"', text, re.S):
                if m.group(1) in seen:
                    continue
                seen.add(m.group(1))
                items.append({'vod_id': kind + ':' + m.group(1),
                              'vod_name': html_lib.unescape(m.group(3)).strip(),
                              'vod_pic': m.group(2), 'vod_remarks': '', 'group_id': m.group(1)})
        return items

    def homeContent(self, filter):
        result = {'class': [], 'filters': {}, 'list': []}
        for tid, name in self.AV + self.MOVIE:
            result['class'].append({'type_id': tid, 'type_name': name})
        sort_filter = [{'key': 'sort', 'name': '排序',
                        'value': [{'n': n, 'v': v} for v, n in self.SORTS]}]
        theme_filter = [{'key': 'theme', 'name': '主题',
                         'value': [{'n': n, 'v': v} for v, n in self.THEMES]}]
        for tid, _ in self.MOVIE:
            result['filters'][tid] = sort_filter
        for tid, _ in self.AV:
            result['filters'][tid] = theme_filter
        try:
            result['list'] = self.homeVideoContent()['list']
        except Exception as e:
            self.log(f"呦呦首页获取出错: {e}")
        return result

    def homeVideoContent(self):
        text = self._get('/av/update/')
        return {'list': self._parse_list(text, 'av')}

    def categoryContent(self, tid, pg, filter, extend):
        pg = int(pg)
        extend = extend or {}
        tid = str(tid)
        if tid.startswith('av_'):
            theme = extend.get('theme', '')
            if theme:
                path = f'/av/theme/{theme}/week/'
            else:
                path = '/av/' + tid[3:] + '/'
            kind = 'av'
        else:
            sort = extend.get('sort', 'latest')
            if sort not in ('latest', 'hot', 'popular', 'favorites'):
                sort = 'latest'
            path = f'/movie/{tid}/{sort}/'
            kind = 'video'
        if pg > 1:
            path += f'page/{pg}/'
        text = self._get(path)
        items = self._parse_list(text, kind)
        has_next = 'rel="next"' in text
        return {'list': items, 'page': pg,
                'pagecount': pg + 1 if has_next else pg,
                'limit': len(items), 'total': 99999}

    def _unpack(self, text):
        m = re.search(r"eval\(function\(p,a,c,k,e,d\).*?\}\('(.*?)',(\d+),(\d+),'(.*?)'\.split\('\|'\)", text, re.S)
        if not m:
            return ''
        p, a, c, k = m.group(1), int(m.group(2)), int(m.group(3)), m.group(4).split('|')
        digits = '0123456789abcdefghijklmnopqrstuvwxyz'
        def b36(n):
            return digits[n] if n < 36 else b36(n // 36) + digits[n % 36]
        def enc(n):
            return ('' if n < a else enc(n // a)) + (chr(n % a + 29) if n % a > 35 else b36(n % a))
        d = {enc(i): (k[i] or enc(i)) for i in range(c)}
        return re.sub(r'\b\w+\b', lambda x: d.get(x.group(0), x.group(0)), p).replace("\\'", "'")

    def detailContent(self, ids):
        vod_id = str(ids[0])
        kind, _, vid = vod_id.partition(':')
        if kind not in ('video', 'av'):
            kind, vid = 'video', vod_id
        text = self._get(f'/{kind}/{vid}/')
        title_m = re.search(r'<title>(.*?)</title>', text, re.S)
        name = html_lib.unescape(title_m.group(1)).split('|')[0].strip() if title_m else vid
        pic_m = re.search(r'property="og:image" content="([^"]+)"', text)
        play_url = ''
        unpacked = self._unpack(text)
        url_m = re.search(r"'url':\"([^\"]+)\"", unpacked)
        if url_m:
            play_url = self.host + url_m.group(1)
        vod = {
            'vod_id': vod_id,
            'vod_name': name,
            'vod_pic': pic_m.group(1) if pic_m else '',
            'vod_remarks': '',
            'group_id': vid,
            'vod_play_from': '呦呦',
            'vod_play_url': '播放$' + play_url if play_url else '',
        }
        return {'list': [vod]}

    def searchContent(self, key, quick, pg='1'):
        pg = int(pg)
        path = '/search/' + urllib.parse.quote(key) + '/'
        if pg > 1:
            path += f'page/{pg}/'
        text = self._get(path)
        items = self._parse_list(text, 'video')
        has_next = 'rel="next"' in text
        return {'list': items, 'page': pg,
                'pagecount': pg + 1 if has_next else pg,
                'limit': len(items), 'total': 99999}

    def playerContent(self, flag, id, vipFlags):
        return {'parse': 0, 'playUrl': '', 'url': id,
                'header': {'User-Agent': self.headers['User-Agent'],
                           'Referer': self.host + '/'}}
