"""Build the Uppsala C planned timetable from public Samtrafiken GTFS archives."""
import csv, datetime as dt, io, json, os, re, tempfile, urllib.request, zipfile
from pathlib import Path
from zoneinfo import ZoneInfo
from collections import defaultdict

def download(path):
    today=dt.datetime.now(ZoneInfo("Europe/Stockholm")).date()
    for i in range(1,15):
        d=today-dt.timedelta(days=i)
        url=f"https://data.samtrafiken.se/trafiklab/gtfs-sverige-2/{d:%Y/%m}/sweden-{d:%Y%m%d}.zip"
        try:
            print("Trying",url,flush=True)
            with urllib.request.urlopen(url,timeout=120) as src, open(path,"wb") as dest:
                while chunk:=src.read(1024*1024): dest.write(chunk)
            if zipfile.is_zipfile(path): return d,url
        except Exception as e: print(e,flush=True)
    raise RuntimeError("No accessible official archive in the last 14 days")

def build(path, day, url):
    with zipfile.ZipFile(path) as z:
        names={n.rsplit("/",1)[-1]:n for n in z.namelist()}
        def rows(n):
            if n not in names: return
            with z.open(names[n]) as f:
                yield from csv.DictReader(io.TextIOWrapper(f,encoding="utf-8-sig",newline=""))
        stops={r["stop_id"]:r for r in rows("stops.txt")}
        target={k for k,r in stops.items() if k=="740000005" or (re.match(r"^Uppsala Centralstation(?:\s+(?:Spår|\(|$)|$)",r["stop_name"],re.I) and not re.search("buss|läge",r["stop_name"],re.I))}
        for _ in range(3): target.update(k for k,r in stops.items() if r.get("parent_station") in target)
        assert target,"Uppsala C not found"
        agencies={r.get("agency_id",""):r["agency_name"] for r in rows("agency.txt")}
        routes={r["route_id"]:r for r in rows("routes.txt") if r.get("route_type","").isdigit() and (int(r["route_type"])==2 or 100<=int(r["route_type"])<=117)}
        trips={r["trip_id"]:r for r in rows("trips.txt") if r["route_id"] in routes}
        hits={r["trip_id"] for r in rows("stop_times.txt") if r["trip_id"] in trips and r["stop_id"] in target}
        calls=defaultdict(list)
        for r in rows("stop_times.txt"):
            if r["trip_id"] in hits: calls[r["trip_id"]].append(r)
        def side(s, default):
            n=s.get("stop_name","")
            if re.search("sala|gävle|tierp|uppsala norra|sundsvall|östervåla|storvreta|mora|falun|borlänge",n,re.I):return -1
            if re.search("stockholm|arlanda|knivsta|märsta|solna|älvsjö|södertälje|skavsta|norrköping|linköping",n,re.I):return 1
            try:return -1 if float(s["stop_lat"])>59.861 or float(s["stop_lon"])<17.60 else 1
            except (ValueError,KeyError):return default
        def time(s):
            h,m,sec=map(int,s.split(":"));return h*3600+m*60+sec
        def name(r):return stops.get(r["stop_id"],{}).get("stop_name","–")
        records=[]
        for tid,seq in calls.items():
            t=trips[tid];r=routes[t["route_id"]];a=agencies.get(r.get("agency_id",""),r.get("route_long_name") or "Tåg")
            desc=" ".join([a,r.get("route_short_name",""),r.get("route_long_name",""),t.get("trip_headsign","")])
            kind="X60" if re.search(r"pendeltåg|\bSL\b|stockholms lokaltrafik",desc,re.I) else "ER1" if re.search("mälartåg|mälardalstrafik",desc,re.I) else "X2"
            seq.sort(key=lambda c:int(c["stop_sequence"]))
            for i,c in enumerate(seq):
                if c["stop_id"] not in target:continue
                prev=next((x for x in reversed(seq[:i]) if x["stop_id"] not in target),None)
                nxt=next((x for x in seq[i+1:] if x["stop_id"] not in target),None)
                if not (prev or nxt):continue
                try:arr=time(c["arrival_time"] or c["departure_time"]);dep=time(c["departure_time"] or c["arrival_time"])
                except (ValueError,KeyError):continue
                if dep<arr:dep+=86400
                approach=side(stops.get(prev["stop_id"],{}),1) if prev else None
                exit=side(stops.get(nxt["stop_id"],{}),1 if approach is None else -approach) if nxt else None
                stop=stops[c["stop_id"]]
                m=re.match(r"^\s*([1-8])[A-Za-z]?\s*$",stop.get("platform_code","")) or re.search(r"(?:spår|track|platform)\s*([1-8])[A-Za-z]?\b",stop.get("stop_name",""),re.I)
                number=t.get("trip_short_name") or r.get("route_short_name","")
                records.append(dict(service=t["service_id"],uid=tid+":"+c["stop_sequence"],id=" ".join(x for x in (a,number) if x),operator=a,kind=kind,arr=arr,dep=dep,**{"from":name(seq[0]) if prev else "–","to":(t.get("trip_headsign") or name(seq[-1])) if nxt else "–"},approach=approach,exit=exit,platform=int(m[1]) if m else None,arrBoard=bool(prev),depBoard=bool(nxt)))
        ids={r["service"] for r in records}
        cal={r["service_id"]:dict(start=r["start_date"],end=r["end_date"],week=[r[k]=="1" for k in ("sunday","monday","tuesday","wednesday","thursday","friday","saturday")]) for r in rows("calendar.txt") if r["service_id"] in ids}
        exc=defaultdict(dict)
        for r in rows("calendar_dates.txt"):
            if r["service_id"] in ids:exc[r["service_id"]][r["date"]]=int(r["exception_type"])
        dates=sorted([d for c in cal.values() for d in (c["start"],c["end"])]+[d for e in exc.values() for d in e])
        assert records and dates,"Empty schedule"
        result=dict(name=f"Samtrafiken GTFS {day}",source=url,records=records,cal=cal,exceptions=exc,start=dates[0],end=dates[-1])
        print(len(records),"records",dates[0],dates[-1])
        out=Path("timetable.json");temp=out.with_suffix(".tmp");temp.write_text(json.dumps(result,ensure_ascii=False,separators=(",",":")),encoding="utf-8");temp.replace(out)

if __name__=="__main__":
    with tempfile.TemporaryDirectory() as td:
        path=Path(td)/"gtfs.zip"
        day,url=download(path)
        build(path,day,url)
