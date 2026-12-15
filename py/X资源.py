# coding=utf-8
import sys
from requests import Session
from base.spider import Spider
from pyquery import PyQuery as pq

sys.path.append('..')


class Spider(Spider):
    """站点爬虫：gdlsp.com 视频列表接口"""

    # ---- 常量集中管理 ----
    HOST = "https://www.gdlsp.com"
    TIMEOUT = 5
    BAN_KEYWORDS = ("偷拍", "摄像头", "酒店", "探花","抄底","厕拍","盜撮","寻花","足交","女厕","盗摄","偷窥")   # 敏感词过滤

    def init(self, extend="{}"):
        self.host = self.HOST
        self.headers = {
            'User-Agent': (
                'Mozilla/5.0 (Windows NT 10.0; Win64; x64) '
                'AppleWebKit/537.36 (KHTML, like Gecko) '
                'Chrome/120.0.0.0 Safari/537.36'
            ),
            'Referer': self.host,
            'Origin': self.host,
            'Connection': 'keep-alive',
        }
        self.session = Session()
        self.session.headers.update(self.headers)

    # ---- 基础方法补齐默认返回值，避免框架拿 None ----
    def getName(self):
        return "gdlsp"

    def isVideoFormat(self, url):
        return False

    def manualVideoCheck(self):
        return False

    def destroy(self):
        pass

    # ---- 首页分类 ----
    def homeContent(self, filter=None):
        return {
            "class": [
                {"type_id": "20", "type_name": "20国8"},
                {"type_id": "21", "type_name": "21偷"},
                {"type_id": "22", "type_name": "22妻"},
                {"type_id": "23", "type_name": "23强"},
                {"type_id": "24", "type_name": "24乱"},
                {"type_id": "25", "type_name": "25学生"},
                {"type_id": "26", "type_name": "26巨乳"},
                {"type_id": "27", "type_name": "27自"},
                {"type_id": "28", "type_name": "28群"},
                {"type_id": "29", "type_name": "29港台"},
                {"type_id": "30", "type_name": "30韩"},
                {"type_id": "31", "type_name": "31变"},
                {"type_id": "32", "type_name": "32动画"}
            ]
        }

    def homeVideoContent(self):
        return {"list": []}

    # ---- 分类列表 ----
    def categoryContent(self, tid, pg, filter, extend):
        # 1) 安全转换 pg，避免 int("")/int(None) 抛异常
        try:
            pg_num = int(pg)
        except (TypeError, ValueError):
            pg_num = 1

        # 2) 使用 requests 的 params，避免手工拼 URL 带来的编码问题
        params = {'t': tid}
        if pg_num > 1:
            params['pg'] = pg_num

        data = self.getjson(f"{self.host}/api/json.php", params=params)
        if not isinstance(data, dict):
            return self._empty_result(pg_num)

        videos = []
        for item in data.get("list") or []:
            if not isinstance(item, dict):
                continue

            # 3) vod_name 为 None 时不会崩溃
            vod_name = (item.get("vod_name") or "").replace(" ", "")
            if not vod_name:
                continue
            # 4) 敏感词过滤
            if any(word in vod_name for word in self.BAN_KEYWORDS):
                continue

            play_url = item.get("vod_play_url") or ""
            if not play_url:
                continue

            videos.append({
                "vod_id": play_url,
                # 5) 原代码 `pg + vod_name` 会把页码拼到名称前，
                #    这里修复为仅保留名称；若确实要页码，改成 f"[{pg_num}]{vod_name}"
                "vod_name": vod_name,
                "vod_pic": item.get("vod_pic") or "",
                "vod_remarks": str(item.get("vod_id") or ""),
            })

        # 6) 所有数值字段做兜底，避免 KeyError
        return {
            "list": videos,
            "page": pg_num,
            "pagecount": int(data.get("pagecount") or 1),
            "limit": int(data.get("limit") or len(videos)),
            "total": int(data.get("total") or len(videos)),
        }

    # ---- 详情页 ----
    def detailContent(self, array):
        if not array:
            return {"list": []}
        url = array[0]
        # 7) 补充 vod_id、vod_name、vod_pic 字段，避免框架部分场景缺字段
        vod = {
            "vod_id": url,
            "vod_name": "",
            "vod_pic": "",
            "vod_play_from": "线路",
            "vod_play_url": f"正片${url}",
        }
        return {"list": [vod]}

    # ---- 搜索（该站无搜索接口，返回空列表，不要返回 None） ----
    def searchContent(self, key, quick, pg="1"):
        return {"list": []}

    # ---- 播放 ----
    def playerContent(self, flag, id, vipFlags):
        return {
            "url": id,
            "parse": '0',
            "contentType": '',
            "header": self.headers,
        }

    # ---------- 内部辅助 ----------

    def getjson(self, path, params=None):
        """统一 JSON 请求；出错返回 None，由调用方兜底"""
        try:
            rsp = self.session.get(path, params=params, timeout=self.TIMEOUT)
            rsp.raise_for_status()
            return rsp.json()
        except Exception as e:
            print(f"getjson 失败: {path} params={params} err={e}")
            return None

    def getpq(self, path):
        """统一 HTML 请求；出错返回 None"""
        try:
            rsp = self.session.get(path, timeout=self.TIMEOUT)
            rsp.raise_for_status()
            return pq(rsp.text)
        except Exception as e:
            print(f"getpq 失败: {path} err={e}")
            return None

    @staticmethod
    def _empty_result(pg):
        return {"list": [], "page": pg, "pagecount": 1, "limit": 0, "total": 0}
