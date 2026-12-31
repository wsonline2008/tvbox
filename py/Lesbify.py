# coding=utf-8
#!/usr/bin/python
import sys
sys.path.append('..')
from base.spider import Spider
import json
import zlib


class Spider(Spider):
    # Lesbify女同 数据已爬成JSON存接口仓库 py/lesbify/，标题/分类中文，不直连原站
    CATS = [('strapon', '穿戴式'), ('seduction', '诱惑'), ('stepmom', '继母'), ('amateur', '素人'), ('threesome', '三人'), ('scissoring', '剪刀式'), ('teen', '少女'), ('old-and-young-18', '老少配18+'), ('domination', '支配'), ('cum-in-mouth', '口内射精'), ('public', '公共场所'), ('mom', '妈妈'), ('pussy-licking', '舔阴'), ('ffm', '两女一男'), ('homemade', '自制'), ('curvy', '曲线'), ('squirt', '潮吹'), ('japanese', '日本'), ('brutal', '粗暴'), ('orgasm', '高潮'), ('ass-licking', '舔肛'), ('ebony', '黑人'), ('femdom', '女性支配'), ('massage', '按摩'), ('anal', '肛交'), ('fingering', '指交'), ('masturbation', '自慰'), ('tribbing', '磨豆腐'), ('sister', '姐妹'), ('orgy', '群交'), ('kissing', '接吻'), ('teacher', '老师'), ('pissing', '尿尿'), ('bdsm', 'BDSM'), ('vintage', '复古'), ('perfect', '完美'), ('compilation', '合集'), ('interracial', '跨种族'), ('pregnant', '孕妇'), ('milf', '熟女'), ('big-tits', '大胸'), ('voyeur', '偷窥'), ('lesbian', '女同'), ('black-girl', '黑人女孩'), ('gloryhole', '荣耀洞'), ('facesitting', '坐脸'), ('cfnm', '女穿男裸'), ('cartoon', '卡通'), ('asian', '亚洲'), ('group', '群组'), ('granny', '奶奶'), ('swinger', '换妻'), ('slave', '奴隶'), ('chubby', '丰腴'), ('ass', '屁股'), ('schoolgirl', '女学生'), ('mature', '成熟'), ('cosplay', '角色扮演'), ('hd', '高清'), ('gilf', '熟奶奶'), ('french', '法国'), ('69', '69式'), ('housewife', '家庭主妇'), ('fisting', '拳交'), ('big-pussy', '大阴'), ('spreading', '张开'), ('party', '派对'), ('dildo', '假阳具'), ('spanking', '打屁股'), ('latina', '拉丁'), ('gangbang', '轮交'), ('pov', '第一视角'), ('bondage', '捆绑'), ('small-tits', '小胸'), ('solo', '单人'), ('big-cock', '大鸡巴'), ('black-1', '黑人'), ('hairy', '毛发'), ('fake-taxi', '假出租车'), ('nipples', '乳头'), ('wife', '妻子'), ('casting', '试镜'), ('feet', '脚'), ('thong', '丁字裤'), ('aged', '年长'), ('webcam', '网络摄像头'), ('panties', '内裤'), ('cumshot', '射精'), ('flashing', '露阴'), ('couple', '情侣'), ('cuckold', '绿帽'), ('shower', '淋浴'), ('outdoor', '户外'), ('british', '英国'), ('cougar', '熟女猎手'), ('stockings', '丝袜'), ('wrestling', '摔跤'), ('double-penetration', '双插'), ('indian', '印度'), ('ass-worship', '崇拜屁股'), ('yoga', '瑜伽'), ('huge-tits', '巨乳'), ('handjob', '手交'), ('german', '德国'), ('redhead', '红发'), ('pussy', '阴部'), ('nude', '裸体'), ('pantyhose', '连裤袜'), ('cameltoe', '骆驼趾'), ('creampie', '内射'), ('upskirt', '裙底'), ('slut', '荡妇'), ('old-man', '老男人'), ('bbw', '胖美人'), ('wet', '湿身'), ('czech', '捷克'), ('sexy', '性感'), ('skinny', '苗条'), ('hot', '火辣'), ('natural-boobs', '天然胸'), ('lingerie', '内衣'), ('ass-fuck', '肛交'), ('bikini', '比基尼'), ('bitch', '婊子'), ('doggystyle', '后入式'), ('russian', '俄罗斯'), ('beach', '海滩'), ('pawg', '大屁股白女'), ('ghetto', '贫民区'), ('babes', '宝贝'), ('thick', '丰厚'), ('nylon', '尼龙袜'), ('footjob', '足交'), ('fat', '胖'), ('blowjob', '口交'), ('deepthroat', '深喉'), ('shaved', '剃毛'), ('ass-to-mouth', '肛到口'), ('shorts', '短裤'), ('legs', '美腿'), ('brunette', '棕发'), ('blonde', '金发'), ('facial', '颜射'), ('buttfucking', '肛交'), ('black-man', '黑人男性'), ('big-ass', '大屁股'), ('busty', '丰满'), ('smoking', '吸烟')]
    SPECIAL = [('new', '最新'), ('best', '最佳')]
    BASES = [
        'https://cdn.jsdelivr.net/gh/wsonline2008/tvbox@master/',
        'https://raw.githubusercontent.com/wsonline2008/tvbox/master/',
        'https://down.nigx.cn/raw.githubusercontent.com/wsonline2008/tvbox/refs/heads/master/',
    ]
    _cache = {}

    def getName(self):
        return "Lesbify女同"

    def init(self, extend=""):
        self.headers = {'User-Agent': 'Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 Chrome/120.0 Mobile Safari/537.36'}

    def isVideoFormat(self, url):
        return False

    def manualVideoCheck(self):
        return True

    def _load(self, path):
        if path in self._cache:
            return self._cache[path]
        for base in self.BASES:
            try:
                rsp = self.fetch(base + path, headers=self.headers)
                data = json.loads(rsp.text)
                self._cache[path] = data
                return data
            except Exception:
                continue
        return []

    def homeContent(self, filter):
        result = {'class': [], 'filters': {}, 'list': []}
        for tid, name in self.SPECIAL:
            result['class'].append({'type_id': tid, 'type_name': name})
        cat_filter = [{'key': 'cat', 'name': '分类', 'value':
            [{'n': '全部', 'v': ''}] + [{'n': n, 'v': slug} for slug, n in self.CATS]}]
        for tid, _ in self.SPECIAL:
            result['filters'][tid] = cat_filter
        return result

    def homeVideoContent(self):
        return {'list': []}

    def categoryContent(self, tid, pg, filter, extend):
        pg = int(pg)
        extend = extend or {}
        slug = extend.get('cat') or str(tid)
        items = self._load(f'py/lesbify/{slug}.json')
        per = 60
        total = len(items)
        pagecount = max(1, (total + per - 1) // per)
        return {'list': items[(pg - 1) * per: pg * per], 'page': pg,
                'pagecount': pagecount, 'limit': per, 'total': total}

    def detailContent(self, ids):
        vod_id = str(ids[0])
        head = vod_id.split('/')[0]
        shard = int(head) % 20 if head.isdigit() else zlib.crc32(vod_id.encode()) % 20
        data = self._load(f'py/lesbify/detail/{shard}.json')
        info = data.get(vod_id, {}) if isinstance(data, dict) else {}
        vod = {
            'vod_id': vod_id,
            'vod_name': info.get('vod_name', vod_id),
            'vod_pic': info.get('vod_pic', ''),
            'vod_remarks': info.get('vod_remarks', ''),
            'vod_play_from': 'Lesbify女同',
            'vod_play_url': info.get('vod_play_url', ''),
        }
        return {'list': [vod]}

    def searchContent(self, key, quick, pg='1'):
        pg = int(pg)
        items = self._load('py/lesbify/search.json')
        kw = str(key).lower()
        hits = [x for x in items if kw in x.get('vod_name', '').lower()]
        per = 60
        total = len(hits)
        pagecount = max(1, (total + per - 1) // per)
        return {'list': hits[(pg - 1) * per: pg * per], 'page': pg,
                'pagecount': pagecount, 'limit': per, 'total': total}

    def playerContent(self, flag, id, vipFlags):
        url, _, cookie = str(id).partition('|')
        header = {'User-Agent': self.headers['User-Agent'],
                  'Referer': 'https://lesbify.com/'}
        if cookie:
            header['Cookie'] = cookie
        return {'parse': 0, 'playUrl': '', 'url': url, 'header': header}
