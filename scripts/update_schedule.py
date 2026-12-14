"""Extract scheduled Uppsala rail calls from public Samtrafiken GTFS archive."""
import csv, datetime as dt, io, json, re, sys, tempfile, urllib.request, zipfile
from collections import defaultdict
from pathlib import Path
from zoneinfo import ZoneInfo
BASE='https://data.samtrafiken.se/trafiklab/gtfs-sverige-2/'
TODAY=dt.datetime.now(ZoneInfo('Europe/Stockholm')).date()
def download(path):
    errors=[]
    for i in range(1,8):
        d=TODAY-dt.timedelta(days=i)
        url=f'{BASE}{d:%Y/%m}/sweden-{d:%Y%m%d}.zip'
        try:
            with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'RailwayWindow/1.0'}),timeout=120) as r, open(path,'wb') as f:
                while chunk:=r.read(1024*1024): f.write(chunk)
            if not zipfile.is_zipfile(path): raise ValueError('not ZIP')
            return d.isoformat(),url
        except Exception as e: errors.append(f'{url}: {e}')
    raise RuntimeError('\n'.join(errors))
def extract(path,label):
    with zipfile.ZipFile(path) as z:
        names={n.rsplit('/',1)[-1]:n for n in z.namelist()}
        def rows(n):
            if n not in names:return
            with z.open(names[n]) as f, io.TextIOWrapper(f,encoding='utf-8-sig',newline='') as t:yield from csv.DictReader(t)
        stops={r['stop_id']:r for r in rows('stops.txt')}
        target={i for i,r in stops.items() if i=='740000005' or (re.match(r'^Uppsala (?:Centralstation|C)(?:\s+(?:Spår|\(|$)|$)',r.get('stop_name',''),re.I) and not re.search(r'buss|läge',r.get('stop_name',''),re.I))}
        for _ in range(4):target|={i for i,r in stops.items() if r.get('parent_station') in target}
        if not target:raise ValueError('Uppsala C not found')
        agencies={r.get('agency_id',''):r.get('agency_name','') for r in rows('agency.txt')}
        routes={r['route_id']:r for r in rows('routes.txt') if r.get('route_type') and (int(r['route_type'])==2 or 100<=int(r['route_type'])<=117)}
        trips={r['trip_id']:r for r in rows('trips.txt') if r['route_id'] in routes}
        hits={r['trip_id'] for r in rows('stop_times.txt') if r['stop_id'] in target and r['trip_id'] in trips}
        calls=defaultdict(list)
        for r in rows('stop_times.txt'):
            if r['trip_id'] in hits:calls[r['trip_id']].append(r)
        def name(r):return stops.get(r['stop_id'],{}).get('stop_name','–') if r else '–'
        def side(r,fallback):
            s=stops.get(r['stop_id'],{});n=s.get('stop_name','')
            if re.search(r'sala|gävle|tierp|uppsala norra|sundsvall|östervåla|storvreta|mora|falun|borlänge',n,re.I):return -1
            if re.search(r'stockholm|arlanda|knivsta|märsta|solna|älvsjö|södertälje|skavsta|norrköping|linköping',n,re.I):return 1
            try:return -1 if float(s['stop_lat'])>59.861 or float(s['stop_lon'])<17.60 else 1
            except (ValueError,KeyError):return fallback
        def seconds(v):
            a=list(map(int,v.split(':')));return a[0]*3600+a[1]*60+(a[2] if len(a)>2 else 0)
        def journey_stop(row):
            stop=stops.get(row['stop_id'],{})
            parent=stops.get(stop.get('parent_station'),{})
            title=parent.get('stop_name') or stop.get('stop_name') or '–'
            def read_time(value):
                try:return seconds(value) if value else None
                except (ValueError,AttributeError,IndexError):return None
            arr=read_time(row.get('arrival_time') or row.get('departure_time'))
            dep=read_time(row.get('departure_time') or row.get('arrival_time'))
            if arr is not None and dep is not None and dep<arr:dep+=86400
            def coordinate(key,limit):
                for item in (parent,stop):
                    try:
                        value=float(item.get(key,''))
                        if -limit<=value<=limit and value!=0:return round(value,6)
                    except (ValueError,TypeError):pass
                return None
            return dict(name=title,arr=arr,dep=dep,lat=coordinate('stop_lat',90),lon=coordinate('stop_lon',180))
        records=[];services=set()
        for tid,seq in calls.items():
            t=trips[tid];r=routes[t['route_id']];a=agencies.get(r.get('agency_id','')) or r.get('route_long_name') or 'Tåg';desc=' '.join([a,r.get('route_short_name',''),r.get('route_long_name',''),t.get('trip_headsign','')]);kind='X60' if re.search(r'pendeltåg|\bSL\b|stockholms lokaltrafik',desc,re.I) else 'ER1' if re.search(r'mälartåg|mälardalstrafik',desc,re.I) else 'X2';seq.sort(key=lambda c:int(c['stop_sequence']))
            journey=[journey_stop(row) for row in seq]
            for i,c in enumerate(seq):
                if c['stop_id'] not in target:continue
                prev=next((x for x in reversed(seq[:i]) if x['stop_id'] not in target),None);nxt=next((x for x in seq[i+1:] if x['stop_id'] not in target),None)
                if not(prev or nxt):continue
                try:arr=seconds(c.get('arrival_time') or c.get('departure_time'));dep=seconds(c.get('departure_time') or c.get('arrival_time'))
                except (ValueError,AttributeError,IndexError):continue
                if dep<arr:dep+=86400
                st=stops[c['stop_id']];m=re.fullmatch(r'\s*([1-8])[A-Za-z]?\s*',st.get('platform_code','')) or re.search(r'(?:spår|track|platform)\s*([1-8])[A-Za-z]?\b',st.get('stop_name',''),re.I)
                approach=side(prev,1) if prev else None;exit=side(nxt,-approach if approach else 1) if nxt else None
                number=t.get('trip_short_name') or r.get('route_short_name') or ''
                records.append(dict(service=t['service_id'],uid=tid+':'+c['stop_sequence'],id=' '.join(filter(None,[a,number])),operator=a,kind=kind,arr=arr,dep=dep,from_=name(seq[0]) if prev else '–',to=(t.get('trip_headsign') or name(seq[-1])) if nxt else '–',approach=approach,exit=exit,platform=int(m[1]) if m else None,arrBoard=bool(prev),depBoard=bool(nxt),journey=journey,journeyIndex=i))
                records[-1]['from']=records[-1].pop('from_');services.add(t['service_id'])
        cal={r['service_id']:dict(start=r['start_date'],end=r['end_date'],week=[r.get(k)=='1' for k in ('sunday','monday','tuesday','wednesday','thursday','friday','saturday')]) for r in rows('calendar.txt') if r['service_id'] in services}
        exceptions=defaultdict(dict)
        for r in rows('calendar_dates.txt'):
            if r['service_id'] in services:exceptions[r['service_id']][r['date']]=int(r['exception_type'])
        dates=sorted([d for c in cal.values() for d in (c['start'],c['end'])]+[d for e in exceptions.values() for d in e])
        if not records or not dates:raise ValueError('No valid Uppsala timetable')
        return dict(name=label,records=records,cal=cal,exceptions=exceptions,start=dates[0],end=dates[-1])
def main():
    with tempfile.TemporaryDirectory() as d:
        path=Path(d)/'sweden.zip'
        if len(sys.argv)>1:path=Path(sys.argv[1]);label=path.name;url=None
        else:label,url=download(path)
        data=extract(path,label);data['source']=url
        today=TODAY.strftime('%Y%m%d')
        if len(sys.argv)==1 and not data['start']<=today<=data['end']:raise ValueError('Feed does not cover today')
        if len(sys.argv)==1 and not any((data['exceptions'].get(r['service'],{}).get(today)==1 or (data['exceptions'].get(r['service'],{}).get(today)!=2 and (c:=data['cal'].get(r['service'])) and c['start']<=today<=c['end'] and c['week'][(TODAY.weekday()+1)%7])) for r in data['records']):raise ValueError('No active train calls for today')
        dest=Path('site/schedule.json');dest.parent.mkdir(exist_ok=True);dest.write_text(json.dumps(data,ensure_ascii=False,separators=(',',':')),encoding='utf-8');print(f"{len(data['records'])} calls; coverage {data['start']}–{data['end']}")
if __name__=='__main__':main()
