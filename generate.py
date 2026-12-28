#!/usr/bin/env python3
"""Generate the Elite Consulting Audiobook Library from six flagship Spreaker shows.

Usage: python3 generate.py

Downloads the public RSS feeds for the six included shows, collapses cross-show
reuploads of the same recording, and rebuilds ./docs. Feeds are cached under
cache/ so a later refresh can reuse them if a download fails.
"""
import os, re, json, html, shutil, urllib.request, datetime, email.utils
from collections import OrderedDict, Counter
from group import load, bookkey, dedupe, sort_eps
from summaries import S
from shows import SHOWS, SHOW_BY_ID, SHOW_COVER_HASHES
HERE=os.path.dirname(os.path.abspath(__file__)); OUT=os.path.join(HERE,'docs'); CACHE=os.path.join(HERE,'cache')
SITE='https://podcast.eliteconsult.eu'
HAKANAI_SITE_KEY = os.environ.get("HAKANAI_SITE_KEY", "3d43c412-0958-459d-bebb-18c90c3925ca")
SHOW='Elite Consulting Audiobook Library'
FEED=SHOWS[0]['feed']
APPLE=SHOWS[0]['apple']
SPOTIFY=SHOWS[0]['spotify']
SPREAKER='https://www.spreaker.com/organization/elite-consulting--12099961'
LOGO=os.environ.get('LOGO','')
AUTHORS=['William Walker Atkinson','Orison Swett Marden','Napoleon Hill','Neville Goddard','Albert Pike','Arthur Schopenhauer','Manly P. Hall','Ernest S. Holmes','Robert Collier','Prentice Mulford','James Allen','Wallace D. Wattles','Charles F. Haanel','Florence Scovel Shinn','Joseph Murphy','Ralph Waldo Emerson','Henry Ford','Andrew Carnegie','John D. Rockefeller','P. T. Barnum','Egon Caesar Corti','Max Heindel','Arthur Edward Waite','Sigmund Freud','Hugh Hefner','Edward E. Beals','Frank Channing Haddock','René Descartes','Marcus Aurelius','Edward L. Bernays','John Reeves','William George Jordan','Richard A. Werner','Emile Coué','George S. Clason','W. L. Wilmshurst','Swami Sivananda','Florence Scovel Shinn','Henry Thomas Hamblin','Claude M. Bristol','Thomas Troward','Basil King','J. D. Buck','Genevieve Behrend','Glenn Clark','Aristotle','John McDonald','C. G. Jung','Napoleon Bonaparte','Carl von Clausewitz','Abraham Lincoln','Sun Tzu','Niccolò Machiavelli','Carl Jung','Lillian DeWaters','Swami Vivekananda','Ramana Maharshi','Adi Shankara','Adi Shankaracharya','Prabhu Dutt Shastri','Edward Walker','George Berkeley','Cyril Scott','Édouard Schuré','Edouard Schure','Joseph Fort Newton','William Wynn Westcott','Gustavus Myers','Charles M. Schwab','B. C. Forbes','Burton Hendrick','W. Clement Stone','Ralph Waldo Trine','Three Initiates']
ALIASES={'Marden':'Orison Swett Marden','Atkinson':'William Walker Atkinson','Goddard':'Neville Goddard','Schopenhauer':'Arthur Schopenhauer','Haanel':'Charles F. Haanel','Bristol':'Claude M. Bristol','Coué':'Emile Coué','Corti':'Egon Caesar Corti','Conti':'Egon Caesar Corti','Barnum':'P. T. Barnum','Machiavelli':'Niccolò Machiavelli','Jung':'C. G. Jung','Kybalion':'Three Initiates','J.P. MORGAN':'Carl Hovey','Rockefeller':'John D. Rockefeller','Carnegie':'Andrew Carnegie','Murphy':'Joseph Murphy','Wilmshurst':'W. L. Wilmshurst','WILMSHURST':'W. L. Wilmshurst','Clausewitz':'Carl von Clausewitz','Descartes':'René Descartes','Aristotle':'Aristotle','Lincoln':'Abraham Lincoln','Napoleon Bonaparte':'Napoleon Bonaparte','NAPOLEON BONAPARTE':'Napoleon Bonaparte','Ford':'Henry Ford','Emerson':'Ralph Waldo Emerson','Collier':'Robert Collier','Hill':'Napoleon Hill','Freud':'Sigmund Freud','Hefner':'Hugh Hefner','Heindel':'Max Heindel','Holmes':'Ernest S. Holmes','Hall':'Manly P. Hall','SUN TZU':'Sun Tzu','MARCUS AURELIUS':'Marcus Aurelius','Sivananda':'Swami Sivananda','DeWaters':'Lillian DeWaters','Vivekananda':'Swami Vivekananda','Shankara':'Adi Shankara','Shankaracharya':'Adi Shankara','Westcott':'William Wynn Westcott','Newton':'Joseph Fort Newton','Schuré':'Édouard Schuré','Schure':'Édouard Schuré','Myers':'Gustavus Myers','Schwab':'Charles M. Schwab','Berkeley':'George Berkeley','Forbes':'B. C. Forbes','FORBES':'B. C. Forbes'}
KEY_AUTHOR={'J P MORGAN':'J. P. Morgan','KYBALION':'Three Initiates','FINANCIAL RULERS OF NATIONS':'John Reeves','LIFE OF P T BARNUM':'Joel Benton','INCREDIBLE SUCCESS':'Andrew Carnegie','ALCHEMY OF SUCCESS':'John D. Rockefeller','JOHN D ROCKEFELLER':'John D. Rockefeller','STORY OF SUCCESS':'Henry Ford','HOW THEY SUCCEEDED':'Orison Swett Marden','SUCCESS SECRETS OF GREAT AMERICANS':'Orison Swett Marden','NAPOLEON BONAPARTE MEMOIRS':'Napoleon Bonaparte','MASTERY OF BEING':'William Walker Atkinson','THOUGHT POWER SIVANANDA':'Swami Sivananda','THOUGHT POWER RADIO MENTALISM':'William Walker Atkinson','MIND MYSTERIES CONTROL':'Swami Sivananda','KARMA YOGA':'Swami Sivananda','SELF KNOWLEDGE':'Swami Sivananda','BHAGAVAD GITA':'Swami Sivananda','BRAHMACHARYA COMPLETE':'Swami Sivananda','BRAHMACHARYA SEXUAL ENERGY':'Swami Sivananda','I AM THE ANSWER':'Lillian DeWaters','FINISHED KINGDOM ABSOLUTE':'Lillian DeWaters','CHRIST WITHIN ABSOLUTE':'Lillian DeWaters','HOW TO OWN YOUR OWN MIND':'Napoleon Hill','SECRET TEACHINGS OF ALL AGES':'Manly P. Hall','MORALS AND DOGMA':'Albert Pike','BUILDERS':'Joseph Fort Newton','SEFER YETZIRAH':'Anonymous','SEFER HA BAHIR':'Anonymous','OLD TESTAMENT GENESIS':'Anonymous','HISTORY OF THE GREAT AMERICAN FORTUNES':'Gustavus Myers','AGE OF BIG BUSINESS':'Burton J. Hendrick','UNITED STATES STEEL':'Various','STORY OF BETHLEHEM STEEL':'Charles M. Schwab','SUCCEEDING WITH WHAT YOU HAVE':'Charles M. Schwab','EDISON AS I KNOW HIM':'Henry Ford','MY OWN STORY':'Henry Ford','POWER THAT WINS':'Henry Ford','JNANA YOGA':'Swami Vivekananda','WHO AM I HIDDEN SECRET TO INNER PEACE SPIRITUAL POWER SELF REALIZATION RAMANA MAHARSHI':'Ramana Maharshi','WHO AM I':'Ramana Maharshi','MEN WHO MADE AMERICA':'B. C. Forbes','INNER SECRET OF SUCCESS POWER':'William Walker Atkinson','JESUS THE LAST GREAT INITIATE':'Édouard Schuré','ONE STUDY OF THE ABSOLUTE':'Lillian DeWaters','ONE ABSOLUTE REALITY':'Adi Shankara','SHANKARA S CREST JEWEL OF DISCRIMINATION VIVEKA CHUDAMANI':'Adi Shankara'}
def author_of(key,title,desc):
    if key in KEY_AUTHOR: return KEY_AUTHOR[key]
    if title.upper().startswith('NAPOLEON HILL'): return 'Napoleon Hill'
    for a in sorted(AUTHORS,key=len,reverse=True):
        if a.lower() in title.lower(): return a
    for k,v in ALIASES.items():
        if re.search(r'\b'+re.escape(k)+r'\b',title): return v
    plain=re.sub('<[^>]+>',' ',desc)
    for a in sorted(AUTHORS,key=len,reverse=True):
        if a.lower() in plain.lower(): return a
    return 'Various'
PREFIX=re.compile(r'^(?:CHRISTMAS SPECIAL\s*[-–—]\s*)?(ATKINSON|O\.S\.\s?MARDEN|MARDEN|GODDARD|NAPOLEON HILL(?:\s*&\s*ANDREW CARNEGIE)?|EMERSON|P\.T\.\s?BARNUM|ROTHSCHILDS|HENRY FORD|JOHN D\. ROCKEFELLER|ANDREW CARNEGIE|SCHOPENHAUER|RENE DESCARTES|C\.G\.JUNG|HUGH HEFNER|SIGMUND FREUD|Neville Goddard|SIVANANDA|CHARLES M\. SCHWAB|FORBES|GEORGE BERKELEY|ARISTOTLE)\s*[-–—]\s*',re.I)
SMALL={'a','an','and','as','at','by','for','in','of','on','or','the','to','vs','is'}
def tcase(s):
    w=s.lower().split(); o=[]
    for i,x in enumerate(w):
        o.append(x if (i and x in SMALL) else (x[:1].upper()+x[1:]))
    s=' '.join(o)
    return re.sub(r"\b(Ii|Iii|Iv|Vi)\b",lambda m:m.group(0).upper(),s).replace("P. t.","P. T.").replace("J.p.","J.P.")
BOOK_TITLES={
 'MORALS AND DOGMA':'Morals and Dogma of Freemasonry','SUN TZU':'The Art of War','ARCANE TEACHING':'Arcane Teaching',
 'DESIRE POWER':'Desire Power','LAW OF ATTRACTION':'Thought Vibration or the Law of Attraction in the Thought World',
 'LAW OF ATTRACTION MULFORD':'The Law of Attraction','ARISTOTLE S NICOMACHEAN ETHICS':"Aristotle's Nicomachean Ethics",
 'JOHN D ROCKEFELLER':'The Life of John D. Rockefeller','GOLDEN RULES':'The Golden Rules','THINK GROW RICH':'Think and Grow Rich',
 'HOW TO OWN YOUR OWN MIND':'How to Own Your Own Mind','SECRET TEACHINGS OF ALL AGES':'The Secret Teachings of All Ages',
 'MIND MYSTERIES CONTROL':'Mind: Its Mysteries and Control','MIND POWER':'Mind-Power: The Secret of Mental Magic',
 'THOUGHT POWER SIVANANDA':'Thought Power','THOUGHT POWER RADIO MENTALISM':'Thought Power: Radio Mentalism',
 'SUCCESS THROUGH POSITIVE MENTAL ATTITUDE':'Success Through a Positive Mental Attitude',
 'LAW OF SUCCESS IN 16 LESSONS':'The Law of Success in Sixteen Lessons','RAJA YOGA':'Raja Yoga',
 'I AM THE ANSWER':'I Am the Answer','FINISHED KINGDOM ABSOLUTE':'The Finished Kingdom and the Absolute',
 'CHRIST WITHIN ABSOLUTE':'The Christ Within and the Absolute','SELF KNOWLEDGE':'Self-Knowledge',
 'KARMA YOGA':'Karma Yoga','BHAGAVAD GITA':'The Bhagavad Gita','SOULS SINCERE DESIRE':"The Soul's Sincere Desire",
 'BRAHMACHARYA COMPLETE':'Brahmacharya: The Complete Yogic Science of Energy Mastery',
 'BRAHMACHARYA SEXUAL ENERGY':'Brahmacharya: Sexual Energy Mastery','WHO AM I':'Who Am I?',
 'LIFE OF P T BARNUM':'Life of P. T. Barnum','AGE OF BIG BUSINESS':'The Age of Big Business',
 'INNER SECRET OF SUCCESS POWER':'Inner Secret of Success and Power','WHO AM I':'Who Am I?',
 'JESUS THE LAST GREAT INITIATE':'Jesus the Last Great Initiate','ONE STUDY OF THE ABSOLUTE':'The One: A Study of the Absolute',
 'MEN WHO MADE AMERICA':'Men Who Made America','INCREDIBLE SUCCESS':'Incredible Success',
 'MESSAGE OF THE MASTER':'Message of the Master (Bhagavad Gita)','MY LIFE WORK':'My Life and Work',
}
def book_title(key,t):
    if key in BOOK_TITLES: return BOOK_TITLES[key]
    t=PREFIX.sub('',t)
    h=re.split(r':| [-–—] ',t)[0].strip()
    h=re.sub(r'\s+\d+$','',h); h=re.sub(r'\s*\(\d{4}\)$','',h)
    h={'SECRET TEACHING':'Arcane Teaching','ATKINSON - ARCANE TEACHING':'Arcane Teaching'}.get(h,h)
    h={'METHAPHYSICAL MEDITATIONS':'Meditations on First Philosophy','CLAUSEWITZ’S ON WAR':'On War','J.P. MORGAN':'J. P. Morgan: Master of Money'}.get(h,h)
    h=re.sub(r'- Glenn Clark.*','',h)
    return tcase(h).replace("'S ","'s ").replace("’S ","’s ")
def slugify(s):
    s=html.unescape(s); import unicodedata
    s=unicodedata.normalize('NFKD',s).encode('ascii','ignore').decode().lower()
    return re.sub(r'-+','-',re.sub(r'[^a-z0-9]+','-',s)).strip('-')[:70].strip('-')
CH=re.compile(r'\((\d{2}:\d{2}:\d{2})\)\s*([^<]+)')
def chapters(desc): return [(a,html.unescape(b).strip()) for a,b in CH.findall(desc)]
def about(desc,maxp=5):
    d=re.sub(r'\(\d{2}:\d{2}:\d{2}\)[^<]*<br\s*/?>','',desc)
    d=re.split(r'Become a supporter',d)[0]
    paras=[re.sub(r'\s+',' ',html.unescape(re.sub('<[^>]+>','',p))).strip() for p in re.split(r'(?:<br\s*/?>\s*){2,}',d)]
    paras=[p for p in paras if len(p)>60 and not p.startswith('#') and 'http' not in p]
    return paras[:maxp]
HEAD_RE=re.compile(r"^(?:(?:LESSON|PART|CHAPTER|KAPITEL|TEIL|BOOK|SECTION)\b.*|[IVXLC]+\.\s.{1,90}|\d{1,3}[.)]\s.{1,90}|(?=[^a-z]*[A-Z]{3})[^a-z]{4,120})$")
INLINE_HEAD=re.compile(r"(?<=[a-z.!?:;)\"”])\s*(?=(?:LESSON|PART|CHAPTER|KAPITEL)\s+[IVXLC\d]+\b)")
def fmt_desc(desc):
    d=re.sub(r'^\s*<!\[CDATA\[|\]\]>\s*$','',desc.strip())
    d=re.split(r'Become a supporter',d)[0]
    d=re.sub(r'\(\d{2}:\d{2}:\d{2}\)[^<\n]*(?:<br\s*/?>)?','',d)
    d=re.sub(r'(?i)</?(?:p|div|li|h\d)[^>]*>|<br\s*/?>','\n',d)
    bold=set(html.unescape(re.sub(r'\s+',' ',re.sub('<[^>]+>','',b))).strip() for b in re.findall(r'(?is)<(?:b|strong)>(.*?)</(?:b|strong)>',d))
    d=html.unescape(re.sub('<[^>]+>','',d))
    d=INLINE_HEAD.sub('\n',d)
    d=re.sub(r'(?<=[a-z][.!?])(?=[A-Z][a-z])',' ',d)
    out=[]
    for ln in d.split('\n'):
        ln=re.sub(r'\s+',' ',ln).strip()
        if not ln or 'http' in ln: continue
        if ln in bold: out.append(f'<p class="dh"><strong>{E(ln)}</strong></p>')
        elif HEAD_RE.match(ln) and len(ln)<=120: out.append(f'<h4>{E(ln)}</h4>')
        else: out.append(f'<p>{E(ln)}</p>')
    return ''.join(out)
def secs(t):
    h,m,s=map(int,t.split(':')); return h*3600+m*60+s
def hms(d):
    try: d=int(d)
    except: return ''
    h,m=d//3600,(d%3600)//60; return f'{h} h {m} min' if h else f'{m} min'
def iso_dur(d):
    try: d=int(d); return f'PT{d//3600}H{(d%3600)//60}M{d%60}S'
    except: return None
E=html.escape
def fetch(url,dst):
    try:
        req=urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0 EliteConsultingPodcastLibrary/1.0'})
        open(dst,'wb').write(urllib.request.urlopen(req,timeout=60).read())
        return True
    except Exception as ex:
        print('fetch failed, using cached',dst,ex); return False
CSS='''*{box-sizing:border-box}body{margin:0;font-family:Georgia,'Times New Roman',serif;background:#faf6ee;color:#2a1a1a;line-height:1.65}
a{color:#4A0A10}h1,h2,h3,.brand{font-family:'Cinzel',Georgia,serif;letter-spacing:.03em}
header.top{background:#4A0A10;color:#D4A24C;padding:.6rem 1rem;display:flex;align-items:center;gap:.8rem;border-bottom:2px solid #D4A24C}
header.top a{color:#D4A24C;text-decoration:none}header.top img{width:40px;height:40px;border-radius:50%}
.brand{font-size:1rem}.wrap{max-width:1080px;margin:0 auto;padding:1.2rem}
.hero{background:radial-gradient(circle at 50% 30%,#6b141c,#4A0A10 70%);color:#f3e6cc;text-align:center;padding:2.5rem 1rem 2rem;border-bottom:3px solid #D4A24C}
.hero img{width:200px;height:200px;border-radius:50%;border:3px solid #D4A24C;box-shadow:0 6px 30px rgba(0,0,0,.4)}
.hero h1{color:#D4A24C;font-size:clamp(1.4rem,4vw,2.3rem);margin:.8rem 0 .3rem}.hero p{max-width:760px;margin:.6rem auto}
.btns{display:flex;flex-wrap:wrap;gap:.6rem;justify-content:center;margin:1.2rem 0}
.btn{display:inline-block;padding:.6rem 1.2rem;border:2px solid #D4A24C;border-radius:30px;color:#D4A24C;text-decoration:none;font-family:'Cinzel',serif;font-size:.9rem;background:rgba(0,0,0,.15)}
.btn:hover,.btn.solid{background:#D4A24C;color:#4A0A10}
.light .btn{color:#4A0A10;border-color:#4A0A10;background:none}.light .btn:hover{background:#4A0A10;color:#D4A24C}
h2.author{color:#4A0A10;border-bottom:1px solid #D4A24C;padding-bottom:.3rem;margin-top:2.2rem}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:1rem}
.card{background:#fff;border:1px solid #e6d6b4;border-radius:10px;padding:1rem;text-decoration:none;color:inherit;display:flex;gap:.8rem;align-items:center;transition:.15s}
.card:hover{border-color:#D4A24C;box-shadow:0 4px 14px rgba(74,10,16,.12)}.card img{width:64px;height:64px;border-radius:6px;flex:none}
.card b{font-family:'Cinzel',serif;color:#4A0A10;font-size:.92rem;display:block}.card span{font-size:.8rem;color:#7a5a3a}
.toc{columns:2 220px;font-size:.92rem}.toc a{text-decoration:none}
article h1{color:#4A0A10;font-size:clamp(1.4rem,4vw,2.2rem);margin:.2rem 0}.by{color:#8a6a3a;font-style:italic;margin:0 0 1rem}
.cover{float:right;width:180px;margin:0 0 1rem 1rem;border-radius:8px;border:2px solid #D4A24C}
.ideas li{margin:.3rem 0}.part{background:#fff;border:1px solid #e6d6b4;border-radius:10px;padding:1rem;margin:1.2rem 0}
.part h3{margin-top:0;color:#4A0A10;font-size:1rem}ol.ch{list-style:none;padding-left:0;font-size:.92rem}ol.ch li{margin:.15rem 0}ol.ch time{color:#8a6a3a;font-family:monospace;margin-right:.4rem}
iframe{width:100%;height:200px;border:0;border-radius:8px}.crumb{font-size:.85rem}
footer{background:#4A0A10;color:#D4A24C;text-align:center;padding:1.5rem;margin-top:3rem;font-size:.85rem}footer a{color:#D4A24C}
.desc{margin-top:1rem;font-size:.95rem}.desc summary{font-family:'Cinzel',serif;color:#4A0A10;cursor:pointer;font-weight:700}.desc h4{font-family:'Cinzel',serif;color:#4A0A10;margin:1.1rem 0 .3rem;font-size:.95rem}.desc p{margin:.5rem 0}.desc p.dh{margin-top:.8rem}
.search{display:block;width:100%;max-width:420px;margin:1rem 0 0;padding:.65rem .9rem;border:1px solid #e6d6b4;border-radius:8px;font:inherit;background:#fff}
.showtag{font-size:.78rem;color:#8a6a3a;margin:.15rem 0 .6rem}
.hidden{display:none!important}
@media(max-width:600px){.cover{float:none;display:block;margin:0 auto 1rem;width:60%}}'''
SEARCH_JS='''<script>
(function(){
  var q=document.getElementById("q"); if(!q) return;
  q.addEventListener("input", function(){
    var s=q.value.trim().toLowerCase();
    document.querySelectorAll("h2.author").forEach(function(h){
      var grid=h.nextElementSibling, any=false;
      if(!grid || !grid.classList.contains("grid")) return;
      grid.querySelectorAll(".card").forEach(function(c){
        var hit=!s || (c.textContent+" "+h.textContent).toLowerCase().indexOf(s)>=0;
        c.classList.toggle("hidden", !hit); if(hit) any=true;
      });
      h.classList.toggle("hidden", !!s && !any); grid.classList.toggle("hidden", !!s && !any);
    });
    document.querySelectorAll(".toc li").forEach(function(li){
      var a=li.querySelector("a"); if(!a) return;
      var id=(a.getAttribute("href")||"").replace("#","");
      var h=id && document.getElementById(id);
      li.classList.toggle("hidden", !!s && h && h.classList.contains("hidden"));
    });
  });
})();
</script>'''
def page(title,desc,path,body,img,jsonld,extra_head=''):
    url=SITE+path
    return f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{E(title)}</title><meta name="description" content="{E(desc)}"><link rel="canonical" href="{url}">
<meta property="og:type" content="website"><meta property="og:title" content="{E(title)}"><meta property="og:description" content="{E(desc)}"><meta property="og:url" content="{url}"><meta property="og:image" content="{E(img)}"><meta property="og:site_name" content="Elite Consulting Audiobook Library">
<meta name="twitter:card" content="summary_large_image"><meta name="twitter:title" content="{E(title)}"><meta name="twitter:description" content="{E(desc)}"><meta name="twitter:image" content="{E(img)}">
<link rel="icon" href="/assets/logo-192.jpg"><link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Cinzel:wght@500;700&display=swap" rel="stylesheet"><link rel="stylesheet" href="/assets/style.css">
<script type="application/ld+json">{json.dumps(jsonld,ensure_ascii=False)}</script>{extra_head}</head><body>
<header class="top"><a href="/"><img src="/assets/logo-192.jpg" alt="Elite Consulting logo" width="40" height="40"></a><a class="brand" href="/">Elite Consulting · Audiobook Library</a></header>
{body}
<footer><p>© {datetime.date.today().year} Elite Consulting · <a href="{APPLE}">Apple Podcasts</a> · <a href="{SPOTIFY}">Spotify</a> · <a href="{SPREAKER}">Spreaker</a> · <a href="https://www.eliteconsult.eu">eliteconsult.eu</a></p><p>Full readings of public-domain classics on success, wealth, mind, industry and inner mastery.</p></footer></body></html>'''
def apple_search(e):
    import urllib.parse
    w=re.sub(r'[^A-Za-z0-9 ]',' ',e['title']).split()
    for term in (' '.join(w[:12]),' '.join(w[:6])):
      try:
        r=json.load(urllib.request.urlopen('https://itunes.apple.com/search?media=podcast&entity=podcastEpisode&limit=50&term='+urllib.parse.quote(term),timeout=30))
        for x in r['results']:
            if x.get('episodeGuid')==e['guid']: return x['trackViewUrl'].split('&uo')[0].split('?uo')[0]
      except Exception as ex: print('apple search failed',ex)
def show_apple(e):
    return SHOW_BY_ID.get(str(e.get('show_id')), SHOWS[0])['apple']
def existing_slug_map():
    mapping={}
    books=os.path.join(OUT,'books')
    if not os.path.isdir(books): return mapping
    for slug in os.listdir(books):
        path=os.path.join(books, slug, 'index.html')
        if not os.path.isfile(path): continue
        for eid in re.findall(r'episode_id=(\d+)', open(path, encoding='utf-8').read()):
            mapping.setdefault(eid, slug)
    return mapping
def preserve_assets():
    saved={}
    assets=os.path.join(OUT,'assets')
    if os.path.isdir(assets):
        for name in os.listdir(assets):
            p=os.path.join(assets, name)
            if os.path.isfile(p): saved[name]=open(p,'rb').read()
    return saved
def write_logos(saved):
    os.makedirs(OUT+'/assets', exist_ok=True)
    src=LOGO if LOGO and os.path.isfile(LOGO) else None
    if src:
        from PIL import Image
        im=Image.open(src).convert('RGB')
        im.resize((512,512)).save(OUT+'/assets/logo-512.jpg',quality=85)
        im.resize((192,192)).save(OUT+'/assets/logo-192.jpg',quality=85)
        return
    for name in ('logo-512.jpg','logo-192.jpg'):
        if name in saved:
            open(os.path.join(OUT,'assets',name),'wb').write(saved[name])
        elif os.path.isfile(os.path.join(HERE,'docs','assets',name)):
            pass
    if not os.path.isfile(OUT+'/assets/logo-512.jpg'):
        raise SystemExit('Missing logo assets; set LOGO or keep docs/assets/logo-512.jpg')
def image_hash(url):
    m=re.search(r'/original/([a-f0-9]+)', url or '')
    return m.group(1) if m else None
def load_show_cover_hashes():
    hashes=set(SHOW_COVER_HASHES)
    for s in SHOWS:
        try:
            req=urllib.request.Request(f'https://api.spreaker.com/v2/shows/{s["id"]}', headers={'User-Agent':'Mozilla/5.0 EliteConsultingPodcastLibrary/1.0'})
            show=json.load(urllib.request.urlopen(req, timeout=30))['response']['show']
            for field in ('image_original_url','image_url'):
                h=image_hash(show.get(field))
                if h: hashes.add(h)
        except Exception as ex:
            print('show cover lookup failed', s['id'], ex)
    return hashes
def homepage_card_image(lst, cover_hashes, logo='/assets/logo-512.jpg'):
    for e in lst:
        url=e.get('img')
        h=image_hash(url)
        if url and h and h not in cover_hashes:
            return url
    return logo
def load_apple():
    apple={}
    os.makedirs(CACHE, exist_ok=True)
    for s in SHOWS:
        dst=os.path.join(CACHE, f'apple-{s["id"]}.json')
        fetch(f'https://itunes.apple.com/lookup?id={s["apple_id"]}&entity=podcastEpisode&limit=300', dst)
        try:
            results=json.load(open(dst))['results']
        except Exception as ex:
            print('apple lookup unreadable', s['id'], ex); continue
        for r in results:
            if r.get('wrapperType')=='podcastEpisode' and r.get('episodeGuid'):
                apple[r['episodeGuid']]=r['trackViewUrl'].split('&uo')[0].split('?uo')[0]
    return apple
def load_episodes():
    os.makedirs(CACHE, exist_ok=True)
    raw=[]; counts={}
    for s in SHOWS:
        dst=os.path.join(CACHE, f'feed-{s["id"]}.xml')
        fetch(s['feed'], dst)
        if not os.path.isfile(dst):
            raise SystemExit('No feed available for show '+s['id'])
        eps=load(dst, s['id'])
        counts[s['id']]=len(eps)
        raw.extend(eps)
    kept, dropped = dedupe(raw)
    return raw, kept, dropped, counts
def main():
    os.chdir(HERE)
    slug_map=existing_slug_map()
    saved=preserve_assets()
    raw, eps, dropped, raw_counts = load_episodes()
    cover_hashes=load_show_cover_hashes()
    apple=load_apple()
    books=OrderedDict()
    for e in eps: books.setdefault(e['key'],[]).append(e)
    if os.path.exists(OUT): shutil.rmtree(OUT)
    os.makedirs(OUT+'/assets')
    open(OUT+'/assets/style.css','w').write(CSS)
    write_logos(saved)
    LOGOURL=SITE+'/assets/logo-512.jpg'
    entries=[]; unmatched=[]; used=set()
    for key,lst in books.items():
        lst=sort_eps(lst)
        first=lst[0]; title=book_title(key,first['title']); author=author_of(key,first['title'],first['desc'])
        slug=None
        votes=Counter(slug_map[e['id']] for e in lst if e['id'] in slug_map)
        title_slug=slugify(title+' '+author.split()[-1])
        words=[w for w in slugify(title).split('-') if len(w)>3]
        if len(votes)==1:
            old=next(iter(votes))
            slug=old if any(w in old for w in words) else title_slug
        else:
            slug=title_slug
        base=slug
        while slug in used: slug=base+'-2'; base=slug
        used.add(slug)
        img=first['img'] or LOGOURL
        summ=S.get(key)
        intro=summ[0][0] if summ else (about(first['desc'],1) or [title])[0]
        mdesc=(f'Listen free to the full audiobook reading of {title} by {author}. '+intro)[:300].rsplit(' ',1)[0]+'…'
        parts=[]; ld_eps=[]
        for i,e in enumerate(lst):
            am=apple.get(e['guid']) or apple_search(e)
            if not am: unmatched.append(e['title'])
            chs=chapters(e['desc'])
            ch_html=''.join(f'<li><time>{a}</time>{E(b)}</li>' for a,b in chs)
            pl=f'<iframe loading="lazy" title="{E(e["title"])}" src="https://widget.spreaker.com/player?episode_id={e["id"]}&amp;theme=dark" allow="autoplay"></iframe>'
            apple_href=am or show_apple(e)
            links=f'<div class="btns light" style="justify-content:flex-start"><a class=btn href={E(apple_href)!r}>Apple Podcasts</a><a class="btn" href="{SPOTIFY}">Spotify</a><a class="btn" href="{E(e["link"] or SPREAKER)}">Spreaker</a></div>'
            show_name=SHOW_BY_ID.get(str(e.get('show_id')),{}).get('short','')
            tag=f'<p class="showtag">{E(show_name)}</p>' if show_name else ''
            parts.append(f'<section class="part" id="part-{i+1}"><h3>{E(e["title"])}</h3><p class="by">{hms(e["dur"])}</p>{tag}{pl}{links}'+(f'<h3>Chapters</h3><ol class="ch">{ch_html}</ol>' if chs else '')+(f'<details class="desc" open><summary>Episode description</summary>{dh}</details>' if (dh:=fmt_desc(e['desc'])) else '')+'</section>')
            series=SHOW_BY_ID.get(str(e.get('show_id')),{}).get('title', SHOW)
            ld_eps.append({'@type':'PodcastEpisode','name':e['title'],'url':SITE+f'/books/{slug}/#part-{i+1}','datePublished':email.utils.parsedate_to_datetime(e['date']).date().isoformat(),
              'timeRequired':iso_dur(e['dur']),'associatedMedia':{'@type':'MediaObject','embedUrl':f'https://widget.spreaker.com/player?episode_id={e["id"]}'},'partOfSeries':{'@type':'PodcastSeries','name':series,'url':SITE+'/'},'sameAs':[x for x in [am,e['link']] if x]})
        if summ:
            sm='<h2>Summary</h2>'+''.join(f'<p>{E(p)}</p>' for p in summ[0])+'<h2>Key ideas</h2><ul class="ideas">'+''.join(f'<li>{E(x)}</li>' for x in summ[1])+'</ul>'
        else:
            sm=''
        ld={'@context':'https://schema.org','@graph':[{'@type':'Book','name':title,'author':{'@type':'Person','name':author},'inLanguage':'en','image':img,'url':SITE+f'/books/{slug}/','description':mdesc},*ld_eps]}
        body=f'''<main class="wrap"><p class="crumb"><a href="/">Library</a> › <a href="/#{slugify(author)}">{E(author)}</a></p><article>
<img class="cover" src="{E(img.replace('t_rss_itunes_square_1400','t_rss_itunes_square_1400'))}" alt="{E(title)} cover" width="180" height="180" loading="lazy">
<h1>{E(title)}</h1><p class="by">by {E(author)} · {len(lst)} episode{'s' if len(lst)>1 else ''} · full audiobook reading</p>
<div class="btns light" style="justify-content:flex-start"><a class="btn" href="#part-1">▶ Listen now</a></div>
{sm}<h2>Listen{'' if len(lst)==1 else ' – all parts'}</h2>{''.join(parts)}<section id="comments" style="margin-top:2.5em"><h2>Kommentare / Comments</h2><p style="opacity:.8">Fragen oder Gedanken zu diesem Buch? Schreib uns hier — nur ein Name nötig, kein Konto. · Questions or thoughts? Leave a comment — just a name, no account.</p><div id="hakanai-connect"></div><script async src="https://connect.hakanai.io/embed.js" data-key="{E(HAKANAI_SITE_KEY)}" data-page-id="{slug}" data-theme="dark" data-locale="en"></script></section></article></main>'''
        os.makedirs(f'{OUT}/books/{slug}')
        open(f'{OUT}/books/{slug}/index.html','w').write(page(f'{title} – {author} | Full Audiobook Podcast',mdesc,f'/books/{slug}/',body,img,ld))
        entries.append(dict(title=title,author=author,slug=slug,img=img,card_img=homepage_card_image(lst, cover_hashes),n=len(lst),date=max(email.utils.parsedate_to_datetime(x['date']) for x in lst)))
    byA=OrderedDict()
    for a in sorted({x['author'] for x in entries},key=lambda a:(-sum(1 for x in entries if x['author']==a),a)): byA[a]=sorted([x for x in entries if x['author']==a],key=lambda x:x['title'])
    nav=''.join(f'<li><a href="#{slugify(a)}">{E(a)}</a> ({len(v)})</li>' for a,v in byA.items())
    grids=''.join(f'<h2 class="author" id="{slugify(a)}">{E(a)}</h2><div class="grid">'+''.join(f'<a class="card" href="/books/{x["slug"]}/"><img src="{E(x["card_img"])}" alt="" width="64" height="64" loading="lazy"><div><b>{E(x["title"])}</b><span>{x["n"]} episode{"s" if x["n"]>1 else ""}</span></div></a>' for x in v)+'</div>' for a,v in byA.items())
    latest=sorted(entries,key=lambda x:x['date'],reverse=True)[:6]
    lat='<h2 class="author">Latest additions</h2><div class="grid">'+''.join(f'<a class="card" href="/books/{x["slug"]}/"><img src="{E(x["card_img"])}" alt="" width="64" height="64" loading="lazy"><div><b>{E(x["title"])}</b><span>{E(x["author"])}</span></div></a>' for x in latest)+'</div>'
    body=f'''<section class="hero"><img src="/assets/logo-512.jpg" alt="Elite Consulting crest" width="200" height="200"><h1>Elite Consulting Audiobook Library</h1>
<p><em>Complete readings of timeless classics on success, wealth, mind and inner mastery</em></p><p>One library of unabridged public-domain audiobooks from six Elite Consulting collections: success, wealth, leadership and psychology; Napoleon Hill and the industrial mentors; manifestation, belief and the subconscious; the titans of industry; the yogi path of inner mastery; and the philosophy of Freemasonry. {len(entries)} books, {len(eps)} episodes, free to listen.</p>
<div class="btns"><a class="btn solid" href="{APPLE}">Apple Podcasts</a><a class="btn" href="{SPOTIFY}">Spotify</a><a class="btn" href="{SPREAKER}">Spreaker</a></div></section>
<main class="wrap">{lat}<h2 class="author">Authors</h2><label class="by" for="q">Search the library</label><input class="search" id="q" type="search" placeholder="Search by book or author" autocomplete="off"><ul class="toc">{nav}</ul>{grids}</main>{SEARCH_JS}'''
    ld={'@context':'https://schema.org','@type':'CollectionPage','name':SHOW,'url':SITE+'/','image':LOGOURL,'author':{'@type':'Organization','name':'Elite Consulting','url':'https://www.eliteconsult.eu'},'sameAs':[APPLE,SPOTIFY,SPREAKER]+[s['feed'] for s in SHOWS]}
    open(OUT+'/index.html','w').write(page('Elite Consulting Audiobook Library – Free Full Readings of Success, Wealth & Mind Classics','Free full audiobook readings of public-domain classics on success, wealth, leadership, industry, manifestation and inner mastery. '+str(len(entries))+' books with summaries and chapter lists.','/',body,LOGOURL,ld))
    today=datetime.date.today().isoformat()
    sm='<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'+f'<url><loc>{SITE}/</loc><lastmod>{today}</lastmod></url>\n'+''.join(f'<url><loc>{SITE}/books/{x["slug"]}/</loc><lastmod>{x["date"].date().isoformat()}</lastmod></url>\n' for x in entries)+'</urlset>\n'
    open(OUT+'/sitemap.xml','w').write(sm)
    open(OUT+'/robots.txt','w').write(f'User-agent: *\nAllow: /\nSitemap: {SITE}/sitemap.xml\n')
    open(OUT+'/CNAME','w').write('podcast.eliteconsult.eu\n'); open(OUT+'/.nojekyll','w').write('')
    open(OUT+'/404.html','w').write(page('Not found','Page not found','/404.html','<main class="wrap"><h1>Page not found</h1><p><a href="/">Back to the library</a></p></main>',LOGOURL,{}))
    kept_ids={e['id'] for e in eps}
    per_show=[]
    for s in SHOWS:
        raw_n=raw_counts[s['id']]
        kept_n=sum(1 for e in eps if e['show_id']==s['id'])
        dropped_n=sum(1 for e in dropped if e['show_id']==s['id'])
        per_show.append(dict(show_id=s['id'], title=s['short'], spreaker_episodes=raw_n, catalog_episodes=kept_n, collapsed_reuploads=dropped_n))
    report=dict(books=len(entries), episodes=len(eps), raw_episodes=len(raw), collapsed_reuploads=len(dropped),
                custom_summaries=sum(1 for k in books if S.get(k)), unmatched=unmatched, shows=per_show,
                dropped=[{'id':e['id'],'show_id':e['show_id'],'title':e['title']} for e in dropped])
    json.dump(report, open(HERE+'/build_report.json','w'), indent=1, ensure_ascii=False)
    print(json.dumps({k:report[k] for k in report if k!='dropped' and k!='unmatched'}, indent=1, ensure_ascii=False))
    print('unmatched apple', len(unmatched))
if __name__=='__main__': main()
