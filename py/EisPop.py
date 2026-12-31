# coding=utf-8
# EisPop德国 —— 实时解析爬虫(播放签名约2h过期,不能存静态JSON)
# 列表: POST /posts/load_more_posts (原站 multifilter 接口,36条/页,
#       quantity=50 一次取50条封顶) filter_type=date=最新 / rating=最佳,
#       category_id[]=<频道id> 即96分类筛选;接口失败时退回 GET 列表页
#       (/videos/、/videos/page/2、/kanäle/{id}/{slug}[/page/2],ä 需编码)。
# 详情: /videos/{id}/ (自动跳 canonical slug 页),JSON-LD 取标题/封面/
#       时长/关键词/embedUrl;勿用列表 previewclips 10秒预览。
# 播放: playerContent 实时走 详情->player iframe(videos.eispop.com/
#       player/index/{vid}/3045/15218)->window.player_args srcSet,
#       取 h264 多清晰度升序(360/540/720/1080,mp4 带 ?md5&expires 约2h),
#       url 列表首个为默认,即最小清晰度。
# 封面: image-cdn.eispop.com 明文 jpg,okhttp UA 实测200。
# 搜索: POST /videos/s= (query + main_category_id=1),命中分类名时原站
#       会跳频道页,同一列表解析兼容。
# 规则: 主分类只留最新/最佳,96分类中文名放筛选;去推荐,home list
#       直接给第一分类(最新)50条;每分类只取50条内;分类名全译中文,
#       标题为德语原题(实时抓取无翻译源,轻量词典会弄乱人名,保留原题)。
import sys
sys.path.append('..')
from base.spider import Spider
import html as _html
import json
import re
import time
from urllib.parse import quote, urljoin

BASE = 'https://eispop.com'
UA = ('Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 '
      '(KHTML, like Gecko) Chrome/120.0 Mobile Safari/537.36')
LIMIT = 50

# (频道id, slug, 德语名, 中文名) —— 首页 /kanäle/ 链接实测96个
CHANNELS = [
    ('33', 'anal', 'Anal', '肛交'),
    ('89', 'anale-jungfrauen', 'Anale Jungfrauen', '肛交处女'),
    ('91', 'arabisch', 'Arabisch', '阿拉伯'),
    ('1125', 'arschlecken', 'Arschlecken', '舔肛'),
    ('38', 'asiatisch', 'Asiatisch', '亚洲'),
    ('46', 'bbw', 'BBW', 'BBW胖妞'),
    ('36', 'blond', 'Blond', '金发'),
    ('52', 'blowjob', 'Blowjob', '口交'),
    ('55', 'bondage-bdsm', 'Bondage (BDSM)', '捆绑BDSM'),
    ('1042', 'brutaler-sex', 'Brutaler Sex', '粗暴性爱'),
    ('63', 'bruenette', 'Brünette', '棕发'),
    ('59', 'bukkake', 'Bukkake', '群体颜射'),
    ('1226', 'cfnm', 'CFNM', 'CFNM女穿男裸'),
    ('1233', 'cosplay', 'Cosplay', 'Cosplay角色扮演'),
    ('47', 'creampie', 'Creampie', '内射'),
    ('1236', 'cuckold', 'Cuckold', '绿帽'),
    ('799', 'cumshot', 'Cumshot', '射精'),
    ('1173', 'cunnilingus', 'Cunnilingus', '舔阴'),
    ('80', 'deep-throat', 'Deep Throat', '深喉'),
    ('43', 'dicke-titten', 'Dicke Titten', '大胸'),
    ('64', 'double-penetration', 'Double Penetration', '双插'),
    ('884', 'draussen', 'Draußen', '户外'),
    ('1043', 'dreier', 'Dreier', '三人行'),
    ('93', 'echte-dicke-titten', 'Echte dicke Titten', '天然大胸'),
    ('83', 'emo', 'Emo', 'Emo情绪风'),
    ('1243', 'erotisch', 'Erotisch', '情色'),
    ('1117', 'europaeisch', 'Europäisch', '欧洲'),
    ('820', 'exfreundin', 'Exfreundin', '前女友'),
    ('803', 'exhibitionist', 'Exhibitionist', '露出癖'),
    ('807', 'extrem', 'Extrem', '极端'),
    ('66', 'faust', 'Faust', '拳交'),
    ('1225', 'femdom', 'Femdom', '女性支配'),
    ('57', 'fetish', 'Fetish', '恋物'),
    ('882', 'full-hd', 'Full HD', 'Full HD全高清'),
    ('875', 'fussfetisch', 'Fußfetisch', '足部恋物'),
    ('82', 'gangbang', 'GangBang', '群交'),
    ('50', 'gesichtsbesamung', 'Gesichtsbesamung', '颜射'),
    ('1199', 'gloryhole', 'Gloryhole', '墙洞'),
    ('1198', 'grosser-arsch', 'Großer Arsch', '大屁股'),
    ('802', 'grosser-penis', 'Großer Penis', '大尺寸'),
    ('42', 'gruppensex', 'Gruppensex', '群体性爱'),
    ('855', 'haarige-muschi', 'Haarige Muschi', '多毛私处'),
    ('1235', 'hardcore', 'Hardcore', '硬核'),
    ('51', 'hentai', 'Hentai', '里番'),
    ('1230', 'hentai-3d', 'Hentai 3D', '3D里番'),
    ('1231', 'hentai-uncensored', 'Hentai Uncensored', '无码里番'),
    ('73', 'herrschaft', 'Herrschaft', '支配'),
    ('53', 'interracial', 'Interracial', '跨种族'),
    ('812', 'junge-schwarze', 'Junge Schwarze', '年轻黑妞'),
    ('88', 'jungfrau', 'Jungfrau', '处女'),
    ('850', 'klassiker', 'Klassiker', '经典'),
    ('67', 'kleine-titten', 'Kleine Titten', '小胸'),
    ('1234', 'krankenschwester', 'Krankenschwester', '护士'),
    ('54', 'latina', 'Latina', '拉丁裔'),
    ('40', 'lesben', 'Lesben', '女同'),
    ('877', 'liliputaner', 'Liliputaner', '侏儒'),
    ('74', 'massage', 'Massage', '按摩'),
    ('48', 'masturbation', 'Masturbation', '自慰'),
    ('77', 'mature-and-young-guy', 'Mature and Young Guy', '熟女与年轻男'),
    ('39', 'milf', 'Milf', 'MILF熟女'),
    ('76', 'old-man-young-girl', 'Old Man Young Girl', '老男人与年轻女'),
    ('1175', 'ol', 'Öl', '油'),
    ('814', 'oma', 'Oma', '老奶奶'),
    ('58', 'pov', 'POV', 'POV第一视角'),
    ('85', 'pissing', 'Pissing', '撒尿'),
    ('87', 'porn-casting', 'Porn Casting', '色情试镜'),
    ('1127', 'porno-zusammenstellung', 'Porno Zusammenstellung', '色情合集'),
    ('65', 'pornos-fuer-frauen', 'Pornos für Frauen', '女性向色情'),
    ('879', 'pornstar', 'Pornstar', '色情明星'),
    ('822', 'rauchen', 'Rauchen', '吸烟'),
    ('41', 'reife-frauen', 'Reife Frauen', '成熟女性'),
    ('60', 'rothaarige', 'Rothaarige', '红发'),
    ('860', 'schwanger', 'Schwanger', '孕妇'),
    ('45', 'schwarz', 'Schwarz', '黑人'),
    ('878', 'schwarzer-hintern', 'Schwarzer Hintern', '黑人屁股'),
    ('815', 'sekretaerin', 'Sekretärin', '秘书'),
    ('856', 'sexspielzeug', 'Sexspielzeug', '性玩具'),
    ('75', 'sexy-dessous', 'Sexy Dessous', '性感内衣'),
    ('805', 'soft', 'Soft', '软色情'),
    ('1178', 'solo', 'Solo', '单人'),
    ('35', 'spermaschlucken', 'Spermaschlucken', '吞精'),
    ('810', 'spionage', 'Spionage', '偷窥'),
    ('68', 'squirting', 'Squirting', '潮吹'),
    ('1197', 'stieffamilie', 'Stieffamilie', '继亲家庭'),
    ('1240', 'strand', 'Strand', '海滩'),
    ('816', 'strumpfhose', 'Strumpfhose', '连裤袜'),
    ('79', 'studentinnen', 'Studentinnen', '女学生'),
    ('34', 'teen', 'Teen', '青少年'),
    ('86', 'tittenfick', 'Tittenfick', '乳交'),
    ('1172', 'uhd-4k', 'UHD 4K', 'UHD 4K超高清'),
    ('819', 'umschnalldildo', 'Umschnalldildo', '穿戴假具'),
    ('84', 'uniform', 'Uniform', '制服'),
    ('1227', 'upskirt', 'Upskirt', '裙底'),
    ('70', 'webcam', 'Webcam', '直播摄像头'),
    ('90', 'xxx-szenario', 'XXX Szenario', 'XXX场景'),
    ('71', 'bisexuell', 'Bisexuell', '双性恋'),
]
_CH_BY_ID = {c[0]: c for c in CHANNELS}
_ZH_BY_DE = {c[2].lower(): c[3] for c in CHANNELS}
_ZH_BY_DE.update({'4k porno': 'UHD 4K超高清', 'milf': 'MILF熟女'})


class Spider(Spider):
    _items = {}          # vod_id -> 列表条目(detail 兜底)
    _list_cache = {}     # (tid, cat) -> (ts, items) 短缓存避免 home/category 重复抓

    def getName(self):
        return 'EisPop德国'

    def init(self, extend=''):
        self.extend = extend or ''
        self.headers = {'User-Agent': UA, 'Accept-Language': 'de-DE,de;q=0.9'}

    def isVideoFormat(self, url):
        return False

    def manualVideoCheck(self):
        return True

    # ---------- 工具 ----------
    @staticmethod
    def _fmt_dur(sec):
        try:
            sec = int(sec)
        except Exception:
            return ''
        if sec <= 0:
            return ''
        h, m, s = sec // 3600, sec % 3600 // 60, sec % 60
        return '%d:%02d:%02d' % (h, m, s) if h else '%d:%02d' % (m, s)

    def _parse_list(self, text, vod_class=''):
        """解析列表 HTML(multifilter / search_posts / 频道页同构 section)。"""
        out, seen = [], set()
        if not text:
            return out
        # 以 data-post_id 的 section 为界切块
        parts = re.split(r'(?=<section[^>]+data-post_id="\d+")', text)
        for chunk in parts:
            m = re.search(r'data-post_id="(\d+)"', chunk)
            if not m:
                continue
            vid = m.group(1)
            if vid in seen:
                continue
            # 标题:同一条目有缩略图链接(内含时长/好评率)和 h2 标题链接,
            # 取文本最长且不是时长/百分比的那个;都没有再用链接 alt
            title = ''
            for lm in re.finditer(
                    r'<a[^>]+href="/videos/%s/[^"]+\.html"[^>]*>(.*?)</a>' % vid,
                    chunk, re.S):
                txt = re.sub(r'\s+', ' ', _html.unescape(
                    re.sub(r'<[^>]+>', ' ', lm.group(1)))).strip()
                txt = re.sub(r'^(?:\d+:\d{2}(?::\d{2})?\s*)+\d*%?$', '', txt).strip()
                if len(txt) > len(title):
                    title = txt
            if not title:
                tm = re.search(r'href="/videos/%s/[^"]+"[^>]*alt="([^"]{4,})"' % vid,
                               chunk)
                title = _html.unescape(tm.group(1)).strip() if tm else vid
            # 封面:优先 js_video_preview 真封面(避开 blurmyass 里的 sfw 图
            # 和 ?prev=1 预览图),绝不取 previewclips 预览 mp4
            pic = ''
            pm = re.search(r'class="js_video_preview[^"]*"[^>]*data-base_url="'
                           r'(https://image-cdn\.eispop\.com/[^"]+\.jpg)"', chunk)
            if not pm:
                pm = re.search(r'data-base_url="(https://image-cdn\.eispop\.com/[^"]+\.jpg)"',
                               chunk)
            if pm:
                pic = _html.unescape(pm.group(1))
            else:
                for cand in re.findall(
                        r'(?:data-src|src)="(https://image-cdn\.eispop\.com/[^"]+\.jpg[^"]*)"',
                        chunk):
                    cand = _html.unescape(cand)
                    if '?' in cand:
                        continue
                    pic = cand
                    break
            dur = ''
            dm = re.search(r'data-post_duration="(\d+)"', chunk)
            if dm:
                dur = self._fmt_dur(dm.group(1))
            if not dur:
                bm = re.search(r'bubble_duration"><span>([\d:]+)</span>', chunk)
                dur = bm.group(1) if bm else ''
            item = {'vod_id': vid, 'vod_name': title, 'vod_pic': pic,
                    'vod_remarks': dur, 'vod_class': vod_class}
            seen.add(vid)
            out.append(item)
            Spider._items[vid] = item
            if len(out) >= LIMIT:
                break
        return out

    def _fetch_list_post(self, tid, cat):
        """原站 multifilter 接口:date=最新 rating=最佳(总时段,月榜小分类不足50),quantity=50。"""
        data = [('main_category_id', '1'), ('type', 'post'),
                ('name', 'multifilter_videos'), ('sfw_enabled', '1'),
                ('filters[filter_type]', 'rating' if tid == 'best' else 'date'),
                ('filters[filter_period]', ''),
                ('offset', '0'), ('quantity', str(LIMIT)), ('adblock_enabled', '')]
        if cat:
            data.append(('category_id[]', str(cat)))
        headers = dict(self.headers, Referer=BASE + '/videos/',
                       **{'X-Requested-With': 'XMLHttpRequest'})
        rsp = self.post(BASE + '/posts/load_more_posts', data=data,
                        headers=headers, timeout=20)
        payload = json.loads(rsp.text)
        content = (payload.get('data') or {}).get('content') or ''
        return content

    def _fetch_list_get(self, tid, cat):
        """兜底:GET 列表页两页拼50(最佳无 GET 排序,退回默认列表)。"""
        if cat and cat in _CH_BY_ID:
            slug = _CH_BY_ID[cat][1]
            base = '%s/kanäle/%s/%s' % (BASE, cat, slug)
            urls = [quote(base, safe=':/?&=%'), quote(base + '/page/2', safe=':/?&=%')]
        else:
            urls = [BASE + '/videos/', BASE + '/videos/page/2']
        texts = []
        for u in urls:
            try:
                texts.append(self.fetch(u, headers=dict(
                    self.headers, Referer=BASE + '/'), timeout=20).text)
            except Exception as e:
                self.log('EisPop GET列表失败 %s: %s' % (u, e))
        return '\n'.join(texts)

    def _list(self, tid, cat):
        tid = 'best' if str(tid) == 'best' else 'latest'
        cat = str(cat or '')
        if cat and cat not in _CH_BY_ID:
            return []
        key = (tid, cat)
        cached = Spider._list_cache.get(key)
        if cached and time.time() - cached[0] < 120:
            return cached[1]
        vod_class = _CH_BY_ID[cat][3] if cat else ''
        items = []
        try:
            items = self._parse_list(self._fetch_list_post(tid, cat), vod_class)
        except Exception as e:
            self.log('EisPop multifilter接口失败 tid=%s cat=%s: %s' % (tid, cat, e))
        if not items:
            try:
                items = self._parse_list(self._fetch_list_get(tid, cat), vod_class)
            except Exception as e:
                self.log('EisPop GET列表兜底失败 tid=%s cat=%s: %s' % (tid, cat, e))
        items = items[:LIMIT]
        if items:
            Spider._list_cache[key] = (time.time(), items)
        return items

    # ---------- 接口 ----------
    def homeContent(self, filter):
        cats = [{'type_id': 'latest', 'type_name': '最新'},
                {'type_id': 'best', 'type_name': '最佳'}]
        groups = [{'key': 'cat', 'name': '分类',
                   'value': [{'n': '全部', 'v': ''}] +
                            [{'n': c[3], 'v': c[0]} for c in CHANNELS]}]
        # 去掉推荐:默认显示第一个分类(最新)
        first = self._list('latest', '')
        return {'class': cats, 'filters': {c['type_id']: groups for c in cats},
                'list': first}

    def homeVideoContent(self):
        return {'list': []}

    def categoryContent(self, tid, pg, filter, extend):
        extend = extend or {}
        cat = extend.get('cat') or extend.get('category') or ''
        if not cat and str(tid) in _CH_BY_ID:
            cat, tid = str(tid), 'latest'
        items = self._list(tid, cat)
        return {'list': items, 'page': 1, 'pagecount': 1,
                'limit': len(items), 'total': len(items)}

    def detailContent(self, ids):
        out = []
        for raw in ids or []:
            vid = re.sub(r'\D', '', str(raw).split('/')[-2] if '/videos/' in str(raw)
                         else str(raw))
            if not vid:
                continue
            detail_url = '%s/videos/%s/' % (BASE, vid)
            vod = dict(Spider._items.get(vid) or
                       {'vod_id': vid, 'vod_name': vid, 'vod_pic': '',
                        'vod_remarks': '', 'vod_class': ''})
            try:
                text = self.fetch(detail_url, headers=dict(
                    self.headers, Referer=BASE + '/videos/'), timeout=20).text
                ld = None
                for m in re.finditer(r'application/ld\+json">(\{.*?\})</script>',
                                     text, re.S):
                    try:
                        cand = json.loads(m.group(1))
                    except Exception:
                        continue
                    if cand.get('@type') == 'VideoObject':
                        ld = cand
                        break
                if ld:
                    if ld.get('name'):
                        vod['vod_name'] = ld['name']
                    if ld.get('thumbnailUrl'):
                        vod['vod_pic'] = ld['thumbnailUrl']
                    if ld.get('url'):
                        detail_url = ld['url']
                    dm = re.match(r'PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?',
                                  ld.get('duration') or '')
                    if dm:
                        sec = (int(dm.group(1) or 0) * 3600 +
                               int(dm.group(2) or 0) * 60 + int(dm.group(3) or 0))
                        vod['vod_remarks'] = self._fmt_dur(sec) or vod['vod_remarks']
                    kws = [k.strip() for k in (ld.get('keywords') or '').split(',')
                           if k.strip()]
                    zh = [_ZH_BY_DE.get(k.lower(), k) for k in kws]
                    if zh:
                        vod['vod_class'] = ','.join(dict.fromkeys(zh))
                else:
                    hm = re.search(r'<h1[^>]*>(.*?)</h1>', text, re.S)
                    if hm:
                        vod['vod_name'] = re.sub(
                            r'\s+', ' ', _html.unescape(
                                re.sub(r'<[^>]+>', ' ', hm.group(1)))).strip() or vod['vod_name']
            except Exception as e:
                self.log('EisPop 详情抓取失败 %s: %s' % (vid, e))
            vod['vod_id'] = vid
            vod['vod_play_from'] = 'EisPop德国'
            # 只存详情地址;签名直链播放时实时取(约2h过期,不能预存)
            vod['vod_play_url'] = '全集$' + detail_url
            out.append(vod)
        return {'list': out}

    def searchContent(self, key, quick, pg='1'):
        kw = (key or '').strip()
        if not kw:
            return {'list': [], 'page': 1, 'pagecount': 1, 'limit': 0, 'total': 0}
        items = []
        try:
            rsp = self.post(BASE + '/videos/s=',
                            data={'query': kw, 'main_category_id': '1',
                                  'main_category_filter': '1'},
                            headers=dict(self.headers, Referer=BASE + '/'),
                            timeout=20)
            items = self._parse_list(rsp.text)
        except Exception as e:
            self.log('EisPop 搜索失败 %s: %s' % (kw, e))
        items = items[:LIMIT]
        return {'list': items, 'page': 1, 'pagecount': 1,
                'limit': len(items), 'total': len(items)}

    # ---------- 实时取链 ----------
    def _get(self, url, referer, marker):
        last = None
        for ref in (referer, BASE + '/', referer):
            try:
                headers = dict(self.headers)
                if ref:
                    headers['Referer'] = ref
                text = self.fetch(url, headers=headers, timeout=20).text
                if text and marker in text:
                    return text
                last = 'no marker %s len=%s' % (marker, len(text or ''))
            except Exception as e:
                last = repr(e)
        self.log('EisPop fetch失败 %s: %s' % (url, last))
        return ''

    @staticmethod
    def _player_url(detail_html):
        # JSON-LD embedUrl / iframe 均指向 videos.eispop.com/player/index/{vid}/3045/15218
        urls = [_html.unescape(u) for u in
                re.findall(r'<iframe[^>]+src="([^"]*/player/index/[^"]*)"', detail_html)]
        if not urls:
            urls = [u.replace('\\/', '/') for u in
                    re.findall(r'["\'](https?:\\?/\\?/[^"\']*/player/index/[^"\']*)["\']',
                               detail_html)]
        if not urls:
            return ''
        for u in urls:  # 优先带/auto/的主播放器iframe,其次 embedUrl 短链
            if '/auto/' in u:
                return urljoin(BASE + '/', u)
        return urljoin(BASE + '/', urls[0])

    @staticmethod
    def _qualities(player_html):
        """srcSet取h264多清晰度,升序[(label,url),...];无h264退任意srcSet。"""
        text = player_html.replace('\\/', '/')
        arrays = []
        for m in re.finditer(r'"codec":"(h264|av1)"\s*,\s*"srcSet":', text):
            try:
                arr, _ = json.JSONDecoder().raw_decode(text[m.end():].lstrip())
                arrays.append((m.group(1), arr))
            except Exception:
                continue
        if not arrays:
            for m in re.finditer(r'"srcSet":', text):
                try:
                    arr, _ = json.JSONDecoder().raw_decode(text[m.end():].lstrip())
                    arrays.append(('', arr))
                    break
                except Exception:
                    continue
        chosen = None
        for codec, arr in arrays:
            if codec == 'h264':
                chosen = arr
                break
        if chosen is None and arrays:
            chosen = arrays[0][1]
        out, seen = [], set()
        for x in chosen or []:
            src, label = x.get('src', ''), x.get('label', '')
            if not src or 'previewclip' in src or label in seen:
                continue
            seen.add(label)
            m = re.search(r'(\d{3,4})p', label)
            out.append((int(m.group(1)) if m else 9999, label or '全集', src))
        out.sort(key=lambda t: t[0])  # 小到大,默认播小的(列表首个)
        return [(label, src) for _, label, src in out]

    def playerContent(self, flag, id, vipFlags):
        url = str(id or '').strip()
        header = {'User-Agent': UA, 'Referer': BASE + '/'}
        if re.search(r'\.(mp4|m3u8)(\?|$)', url) and 'previewclip' not in url:
            return {'parse': 0, 'playUrl': '', 'url': url, 'header': header}
        detail_url = url
        if '/player/index/' in url:
            player_url = url
        else:
            if not url.startswith('http'):
                vid = re.sub(r'\D', '', url)
                detail_url = '%s/videos/%s/' % (BASE, vid)
            detail_html = self._get(detail_url, BASE + '/videos/', '/player/index/')
            player_url = self._player_url(detail_html) if detail_html else ''
            header['Referer'] = detail_url
        if player_url:
            player_html = self._get(player_url, detail_url, 'srcSet')
            quals = self._qualities(player_html) if player_html else []
            if quals:
                flat = []
                for label, src in quals:
                    flat += [label, src]
                return {'parse': 0, 'playUrl': '', 'url': flat, 'header': header}
        # 实时取链失败:退回详情页嗅探
        return {'parse': 1, 'playUrl': '', 'url': detail_url, 'header': header}
