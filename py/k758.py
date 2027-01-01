# coding=utf-8
#!/usr/bin/python
import sys
sys.path.append('..')
from base.spider import Spider
import json, re


class Spider(Spider):
    # 高清三级AI短剧 数据 py/k758/data.json {categories,items} 每分类20条,字段已瘦身
    # 主分类前两个,其余分类放筛选;去推荐默认第一分类;封面每分类前20本地化 jsDelivr
    # 免费电影全长,master多清晰度升序默认最小
    BASES=['https://down.nigx.cn/raw.githubusercontent.com/wsonline2008/tvbox/refs/heads/master/',
           'https://cdn.jsdelivr.net/gh/wsonline2008/tvbox@master/',
           'https://raw.githubusercontent.com/wsonline2008/tvbox/master/']
    _data=None; _index=None
    def getName(self): return "高清三级AI短剧"
    def init(self,extend=""):
        self.headers={'User-Agent':'Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 Chrome/120.0 Mobile Safari/537.36','Accept-Language':'zh-CN,zh;q=0.9'}
    def isVideoFormat(self,url): return False
    def manualVideoCheck(self): return True
    def _load(self):
        if Spider._data is not None: return Spider._data
        for b in self.BASES:
            try:
                r=self.fetch(b+'py/k758/data.json',headers=self.headers,timeout=15)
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
        v['vod_play_from']="高清三级AI短剧"; v['vod_play_url']=i.get('vod_play_url','')
        return {"list":[v]}
    def searchContent(self,key,quick,pg="1"):
        d=self._load()
        out=[{k:i.get(k,'') for k in ('vod_id','vod_name','vod_pic','vod_remarks','vod_class')} for i in d.get('items',[]) if key in i.get('vod_name','')]
        return {"list":out,"page":1,"pagecount":1,"limit":len(out),"total":len(out)}
    def playerContent(self,flag,id,vipFlags):
        # id=影片id,实时取详情页master m3u8,清晰度升序取最小(默认播小的);token约数天级不存JSON
        r=self.fetch('https://k758.com/cloud/vod/'+str(id),headers=self.headers,timeout=15)
        m=re.search(r'https://player\.xxnet999\.com[^"\' ]+\.m3u8[^"\' ]*',r.text)
        if not m: return {"parse":0,"playUrl":"","url":"","header":self.headers}
        master=m.group(0)
        try:
            t=self.fetch(master,headers=self.headers,timeout=15).text
            streams=re.findall(r'#EXT-X-STREAM-INF:[^\n]*BANDWIDTH=(\d+)[^\n]*\n([^\n]+)',t)
            if streams:
                streams.sort(key=lambda x:int(x[0]))
                from urllib.parse import urljoin
                return {"parse":0,"playUrl":"","url":urljoin(master,streams[0][1].strip()),"header":self.headers}
        except Exception: pass
        return {"parse":0,"playUrl":"","url":master,"header":self.headers}

