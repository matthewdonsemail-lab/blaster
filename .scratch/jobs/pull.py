import json,subprocess,re
cos=[("Binsky Home Service","binskyhome.com"),("Delaware Valley Paving","delawarevalleypaving.com"),("Grand View Roofing & Exteriors","gvexteriors.com"),("Veterans Roofing","veteransroofingnj.com"),
("Teph Seal Auto Appearance","tephseal.com"),("CSN Collision","1collision.net"),("Gerber Collision & Glass","gerbercollision.com"),("Crash Champions","crashchampions.com"),("Classic Collision","classiccollision.com"),("Tint World","tintworld.com"),("All-Pro Auto Reconditioning","allprorecon.com"),("Ken Garff Automotive Group","kengarff.com"),("Delray Buick GMC","delraybuickgmc.com")]
out={}
for n,d in cos:
    r=subprocess.run(["treg","call","predictleads.companies.job_openings","--query",f"company_id_or_domain={d}","--query","last_seen_at_from=2026-09-01","--query","limit=1000"],capture_output=True,text=True,encoding="utf-8")
    try: j=json.loads(r.stdout)
    except Exception: out[n]={"domain":d,"err":r.stdout[:200]+r.stderr[:200]};continue
    rows=[]
    for x in j.get("data",[]):
        a=x["attributes"];rows.append({"title":a["title"],"url":a["url"],"loc":a["location"],"first":a["first_seen_at"][:10],"last":a["last_seen_at"][:10],"cat":a["categories"],"sal":a.get("salary")})
    out[n]={"domain":d,"rows":rows}
    print(n,d,len(rows))
json.dump(out,open(".scratch/jobs/all.json","w"))
