# coding=utf-8
#!/usr/bin/python
import sys
sys.path.append('..')
from base.spider import Spider
import json, re


class Spider(Spider):
    # AI爽剧网AI短剧 数据 py/aishuangju/data.json {categories,items} 每分类20条,字段已瘦身
    # 主分类前两个,其余分类放筛选;去推荐默认第一分类;封面每分类前20本地化 jsDelivr
    # 第1集免费全长,余集金币无预览;封面XOR加密已解密本地化
    BASES=['https://down.nigx.cn/raw.githubusercontent.com/wsonline2008/tvbox/refs/heads/master/',
           'https://cdn.jsdelivr.net/gh/wsonline2008/tvbox@master/',
           'https://raw.githubusercontent.com/wsonline2008/tvbox/master/']
    _data=None; _index=None
    def getName(self): return "AI爽剧网AI短剧"
    def init(self,extend=""):
        self.headers={'User-Agent':'Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 Chrome/120.0 Mobile Safari/537.36','Accept-Language':'zh-CN,zh;q=0.9'}
    def isVideoFormat(self,url): return False
    def manualVideoCheck(self): return True
    def _load(self):
        if Spider._data is not None: return Spider._data
        for b in self.BASES:
            try:
                r=self.fetch(b+'py/aishuangju/data.json',headers=self.headers,timeout=15)
                Spider._data=json.loads(r.text)
                Spider._index={str(i['vod_id']):i for i in Spider._data.get('items',[])}
                return Spider._data
            except Exception: continue
        Spider._data={"categories":[],"items":[]}; Spider._index={}; return Spider._data
    def homeContent(self,filter):
        d=self._load(); cats=d.get('categories') or [{"id":"all","name":"全部"}]
        main=cats[:2]
        filters={c['id']:[{"key":"cat","name":"分类","value":[{"n":"全部","v":""}]+[{"n":c2['name'],"v":c2['id']} for c2 in cats]}] for c in main}
        first=self.categoryContent(main[0]['id'],"1",filter,{})
        return {"class":main,"filters":filters,"list":first["list"]}
    def homeVideoContent(self):
        cats=self._load().get('categories') or [{"id":"all"}]
        return self.categoryContent(cats[0]['id'],"1",False,{})
    def categoryContent(self,tid,pg,filter,extend):
        d=self._load(); want=(extend or {}).get('cat') or tid
        items=[i for i in d.get('items',[]) if want in ("","all") or want in (i.get('cat_ids') or [])]
        out=[{k:i.get(k,'') for k in ('vod_id','vod_name','vod_pic','vod_remarks','vod_class')} for i in items]
        return {"list":out,"page":1,"pagecount":1,"limit":len(out),"total":len(out)}
    def detailContent(self,ids):
        self._load(); i=Spider._index.get(str(ids[0]))
        if not i: return {"list":[]}
        v={k:i.get(k,'') for k in ('vod_id','vod_name','vod_pic','vod_remarks','vod_class')}
        v['vod_play_from']="AI爽剧网AI短剧"; v['vod_play_url']=i.get('vod_play_url','')
        return {"list":[v]}
    def searchContent(self,key,quick,pg="1"):
        d=self._load()
        out=[{k:i.get(k,'') for k in ('vod_id','vod_name','vod_pic','vod_remarks','vod_class')} for i in d.get('items',[]) if key in i.get('vod_name','')]
        return {"list":out,"page":1,"pagecount":1,"limit":len(out),"total":len(out)}
    def playerContent(self,flag,id,vipFlags):
        # id=playletId|chapterId;ticket约15分钟,实时取chapter/detail新链;仅免费集(通常第1集)入JSON,付费集无预览不列
        pid,ch=str(id).split('|')
        r=self.fetch('https://dom4u0wucc6ai.cloudfront.net/api/playlet/chapter/detail?chapterId=%s&playletId=%s'%(ch,pid),headers=self.headers,timeout=15)
        d=(json.loads(r.text).get('data') or {})
        url=d.get('videoUrl') or ''
        if url and not url.startswith('http'): url='https://dom4u0wucc6ai.cloudfront.net/h5/m3u8/'+url.lstrip('/')
        return {"parse":0,"playUrl":"","url":url,"header":self.headers}

