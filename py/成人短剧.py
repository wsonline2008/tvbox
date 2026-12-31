# coding=utf-8
#!/usr/bin/python
import sys
sys.path.append('..')
from base.spider import Spider
import base64
import hashlib
import json
import time

from Crypto.Cipher import AES
from Crypto.Util.Padding import pad, unpad


class Spider(Spider):
    # 成人短剧（黄果短剧 Web 版 https://w5.cjivvhpas.cc ，渠道落地页跳转而来）
    # API: https://api4.xznpbyqxhmm.cc/api/v1 ，POST 加密信封
    #   data = base64(AES-128-CBC(json, key=QU3CnAjuCRZoU8gZ, iv=ZoFQ3JXEnbd6GJMg))
    #   sign = md5(sha256("_ver=v1&data=..&timestamp=.." + key).hexdigest())
    # 免费集（通常第1集）给完整 m3u8，VIP/金币集只给约14秒预览，站内付费模型，无游客解锁

    def getName(self):
        return "成人短剧"

    def init(self, extend=""):
        self.hosts = [
            "https://api4.xznpbyqxhmm.cc",
            "https://api6.xznpbyqxhmm.cc",
            "https://api7.xznpbyqxhmm.cc",
        ]
        self.key = b"QU3CnAjuCRZoU8gZ"
        self.iv = b"ZoFQ3JXEnbd6GJMg"
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Linux; Android 11) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Mobile Safari/537.36',
            'Origin': 'https://w5.cjivvhpas.cc',
            'Referer': 'https://w5.cjivvhpas.cc/',
        }
        # (channel_id, category_id, 名称)；黄果原创频道为 sections 模式，category_id 即 section id
        self.cats = [
            (80, 542, '黄果原创·精品'),
            (80, 630, '黄果原创·最新'),
            (80, 543, '黄果原创·热映'),
            (102, 631, 'VIP专区·推荐'),
            (102, 632, 'VIP专区·最新'),
            (102, 633, 'VIP专区·全部'),
            (81, 544, 'AI漫剧'),
            (82, 594, '真人·现代都市'),
            (82, 595, '真人·古装古风'),
            (82, 596, '真人·校园职场'),
            (82, 597, '真人·民国'),
            (82, 598, '真人·穿越'),
            (82, 599, '真人·系统'),
            (82, 591, '真人·末世'),
            (82, 600, '真人·异能'),
            (82, 601, '真人·重生'),
            (82, 604, '真人·甜宠'),
            (82, 605, '真人·神豪'),
            (82, 606, '真人·强者'),
            (82, 607, '真人·架空'),
            (82, 609, '真人·复仇'),
            (82, 610, '真人·逆袭'),
            (82, 611, '真人·乡村'),
            (82, 612, '真人·年代'),
            (82, 614, '真人·宫廷'),
            (104, 636, '男同·推荐'),
            (104, 637, '男同·最新'),
            (104, 638, '男同·全部'),
            (98, 589, '魔改·大神精选'),
            (98, 590, '魔改·影视魔改'),
        ]

    def isVideoFormat(self, url):
        return False

    def manualVideoCheck(self):
        return True

    def _call(self, path, payload):
        plain = json.dumps(payload, separators=(',', ':'), ensure_ascii=False).encode('utf-8')
        data = base64.b64encode(
            AES.new(self.key, AES.MODE_CBC, self.iv).encrypt(pad(plain, 16))
        ).decode()
        ts = int(time.time())
        sign_src = f"_ver=v1&data={data}&timestamp={ts}" + self.key.decode()
        sign = hashlib.md5(hashlib.sha256(sign_src.encode()).hexdigest().encode()).hexdigest()
        body = {'timestamp': ts, 'data': data, 'sign': sign, '_ver': 'v1'}
        last_err = None
        for host in self.hosts:
            try:
                rsp = self.post(host + '/api/v1' + path, json=body, headers=self.headers, timeout=15)
                result = json.loads(rsp.text)
                if result.get('data'):
                    decrypted = unpad(
                        AES.new(self.key, AES.MODE_CBC, self.iv).decrypt(
                            base64.b64decode(result['data'])), 16)
                    result = json.loads(decrypted.decode('utf-8'))
                if result.get('code') == 200:
                    return result.get('data') or {}
                last_err = result.get('message')
            except Exception as e:
                last_err = e
        raise Exception(f"成人短剧接口出错: {last_err}")

    def _vod(self, item):
        tags = item.get('tags') or []
        return {
            'vod_id': str(item['id']),
            'group_id': str(item['id']),
            'vod_name': item.get('title') or '',
            # 封面为 AES-CBC 加密图（efzstic.cn 域名，密钥与 KISSAV jpeg 相同），
            # APP 2.8.3 解密白名单只有 imkrq/eisees，填了会显示错误图标，先留空
            'vod_pic': '',
            'vod_remarks': item.get('episode_text') or '',
            'vod_class': ','.join(tags) if isinstance(tags, list) else str(tags),
        }

    def _items(self, data):
        return [self._vod(i) for i in (data.get('items') or [])
                if i.get('item_type') in (None, 'drama') and i.get('id')]

    def homeContent(self, filter):
        classes = [{'type_id': f"{ch}:{cat}", 'type_name': name}
                   for ch, cat, name in self.cats]
        result = {'class': classes, 'list': []}
        try:
            ch, cat, _ = self.cats[0]
            result['list'] = self.categoryContent(f"{ch}:{cat}", '1', False, {}).get('list', [])
        except Exception as e:
            self.log(f"成人短剧首页获取出错: {e}")
        return result

    def homeVideoContent(self):
        ch, cat, _ = self.cats[0]
        return {'list': self.categoryContent(f"{ch}:{cat}", '1', False, {}).get('list', [])}

    def categoryContent(self, tid, pg, filter, extend):
        pg = int(pg)
        channel_id, category_id = (int(x) for x in str(tid).split(':'))
        data = self._call('/content/short-drama/feed-v2', {
            'channel_id': channel_id, 'category_id': category_id,
            'page': pg, 'limit': 40,
        })
        videos = self._items(data)
        has_more = bool(data.get('has_more'))
        return {
            'list': videos,
            'page': pg,
            'pagecount': pg + 1 if has_more else pg,
            'limit': len(videos),
            'total': (pg + 1) * len(videos) if has_more else pg * len(videos),
        }

    def detailContent(self, ids):
        vid = int(ids[0])
        detail = self._call('/content/videos/detail', {'id': vid}).get('item') or {}
        episodes = []
        page = 1
        while True:
            data = self._call('/content/videos/episodes-list',
                              {'mv_id': vid, 'page': page, 'limit': 100})
            batch = data.get('list') or []
            episodes.extend(batch)
            pagination = data.get('pagination') or {}
            if not batch or page >= int(pagination.get('total_pages') or page):
                break
            page += 1
        play = []
        for ep in sorted(episodes, key=lambda e: e.get('episode_no') or 0):
            name = ep.get('title') or f"第{ep.get('episode_no')}集"
            if not ep.get('is_unlocked'):
                name += '(预览)'
            play.append(f"{name}${vid}:{ep['episode_id']}")
        cover = ''
        try:
            cover = json.loads(detail.get('cover_thumb') or '{}').get('720', '')
        except Exception:
            pass
        vod = {
            'vod_id': str(vid),
            'group_id': str(vid),
            'vod_name': detail.get('title') or '',
            'vod_pic': '',  # 加密封面，见 _vod 注释；原地址 cover 变量保留备查
            'vod_remarks': f"共{detail.get('episode_count') or len(episodes)}集",
            'vod_actor': detail.get('actors') or '',
            'vod_director': detail.get('directors') or '',
            'vod_content': detail.get('description') or '',
            'vod_class': detail.get('tags') or '',
            'vod_play_from': '成人短剧',
            'vod_play_url': '#'.join(play),
        }
        return {'list': [vod]}

    def searchContent(self, key, quick, pg="1"):
        pg = int(pg)
        data = self._call('/content/short-drama/search', {
            'keyword': key, 'sort': 'comprehensive', 'page': pg, 'limit': 24,
        })
        videos = self._items(data)
        has_more = bool(data.get('has_more'))
        return {
            'list': videos,
            'page': pg,
            'pagecount': pg + 1 if has_more else pg,
            'limit': len(videos),
            'total': int(data.get('count') or len(videos)),
        }

    def playerContent(self, flag, id, vipFlags):
        if ':' in id and not id.startswith('http'):
            mv_id, episode_id = id.split(':', 1)
            data = self._call('/content/videos/episode-detail-v2',
                              {'mv_id': int(mv_id), 'episode_id': int(episode_id)})
            episode = data.get('episode') or {}
            url = episode.get('play_url') or episode.get('preview_url') or ''
            return {'parse': 0, 'playUrl': '', 'url': url, 'header': self.headers}
        return {'parse': 0, 'playUrl': '', 'url': id, 'header': self.headers}

    def localProxy(self, param):
        return None

    def destroy(self):
        pass
