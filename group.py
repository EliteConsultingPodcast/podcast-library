import re, html, xml.etree.ElementTree as ET, unicodedata, email.utils
from shows import SHOW_BY_ID

NS={'itunes':'http://www.itunes.com/dtds/podcast-1.0.dtd'}
CHRISTMAS=re.compile(r'^CHRISTMAS SPECIAL\s*[-–—]\s*', re.I)
PREFIX=re.compile(
    r'^(ATKINSON|O\.S\.\s?MARDEN|MARDEN|GODDARD|NAPOLEON HILL(?:\s*&\s*ANDREW CARNEGIE)?|'
    r'EMERSON|P\.T\.\s?BARNUM|ROTHSCHILDS|HENRY FORD|JOHN D\. ROCKEFELLER|'
    r'ANDREW CARNEGIE|SCHOPENHAUER|RENE DESCARTES|C\.G\.JUNG|HUGH HEFNER|'
    r'SIGMUND FREUD|Neville Goddard|SIVANANDA|CHARLES M\. SCHWAB|FORBES|'
    r'GEORGE BERKELEY|ARISTOTLE|WILLIAM WALKER ATKINSON|ORISON SWETT MARDEN)\s*[-–—]\s*',
    re.I)
ALIAS={
 'SECRET TEACHING':'ARCANE TEACHING','DESIRE POWER YOUR ENERGIZING FORCES':'DESIRE POWER',
 'LAW OF ATTRACTION IN THOUGHT WORLD':'LAW OF ATTRACTION','AS A MAN THINKETH JAMES ALLEN 1902 HQ FULL BOOK LAW OF ATTRACTION':'AS A MAN THINKETH',
 'THE MASTERY OF DESTINY JAMES ALLEN 1909 HQ FULL BOOK':'THE MASTERY OF DESTINY','SECRET DOCTRINE OF ROSICRUCIANS':'SECRET DOCTRINE OF ROSICRUCIANS',
 'VIRTUE HAPPINESS GOOD LIFE':'ARISTOTLES NICOMACHEAN ETHICS','AT YOUR COMMAND 1939 HIGH QUALITY FULL BOOK NEW THOUGHT':'AT YOUR COMMAND',
 'THE SOULS SINCERE DESIRE GLENN CLARK 1925 HQ FULL BOOK':'THE SOULS SINCERE DESIRE','NAPOLEON HILL GOLDEN RULES':'GOLDEN RULES',
 'THE GOD IN YOU':None,
}
KEY_ALIAS={
 'SECRET TEACHING':'ARCANE TEACHING','SECRET FORMULAS OR MENTAL ALCHEMY':'ARCANE FORMULAS OR MENTAL ALCHEMY',
 'DESIRE POWER YOUR ENERGIZING FORCES':'DESIRE POWER','LAW OF ATTRACTION IN THOUGHT WORLD':'LAW OF ATTRACTION',
 'SECRET LAW OF ATTRACTION':'LAW OF ATTRACTION','SECRET LAW OF VIBRATION':'DYNAMIC THOUGHT ATKINSON',
 'VIRTUE HAPPINESS GOOD LIFE':'ARISTOTLE S NICOMACHEAN ETHICS','ARISTOTLES NICOMACHEAN ETHICS':'ARISTOTLE S NICOMACHEAN ETHICS',
 'NAPOLEON HILL GOLDEN RULES':'GOLDEN RULES','DYNAMIC THOUGHT OR LAW OF VIBRANT ENERGY':'DYNAMIC THOUGHT ATKINSON',
 'LAW OF SUCCESS':'LAW OF SUCCESS IN 16 LESSONS','LAW OF SUCCESS IN SIXTEEN LESSONS':'LAW OF SUCCESS IN 16 LESSONS',
 'SUCCESS THROUGH A POSITIVE MENTAL ATTITUDE':'SUCCESS THROUGH POSITIVE MENTAL ATTITUDE',
 'CREATIVE MIND SUCCESS':'CREATIVE MIND AND SUCCESS','MIND ITS MYSTERIES CONTROL':'MIND MYSTERIES CONTROL',
 'MIND ITS MYSTERIES AND CONTROL':'MIND MYSTERIES CONTROL','OWN STORY OF SUCCESS':'MY OWN STORY',
 'MY LIFE AND WORK':'MY LIFE WORK','INCREDIBLE SUCCESS':'INCREDIBLE SUCCESS',
 'MASTER OF WEALTH POWER PHILANTHROPY':'INCREDIBLE SUCCESS',
 'THE SECRET TEACHINGS OF ALL AGES':'SECRET TEACHINGS OF ALL AGES',
 'AS A MAN THINKETH JAMES ALLEN 1902 HQ FULL BOOK LAW OF ATTRACTION':'AS A MAN THINKETH',
 'GOLDEN RULES UNLOCKING PATH TO ACHIEVEMENT SUCCESS':'GOLDEN RULES',
 'THOUGHT POWER THE SECRET SCIENCE OF MENTAL MASTERY':'THOUGHT POWER SIVANANDA',
 'NICOMACHEAN ETHICS THE ART OF LIVING WELL':'ARISTOTLE S NICOMACHEAN ETHICS',
 'NICOMACHEAN ETHICS':'ARISTOTLE S NICOMACHEAN ETHICS',
 'LIFE OF P T BARNUM MASTER SHOWMAN ENTREPRENEUR ARCHITECT OF OPPORTUNITY':'LIFE OF P T BARNUM',
 'BHAGAVAD GITA THE SUPREME SCIENCE OF SELF REALIZATION':'BHAGAVAD GITA',
 'MESSAGE OF THE MASTER BHAGAVAD GITA':'MESSAGE OF THE MASTER',
}

def norm(s):
    s=unicodedata.normalize('NFKD',s).encode('ascii','ignore').decode()
    return re.sub(r'\s+',' ',re.sub(r'[^A-Za-z0-9 ]',' ',s)).strip().upper()

def _strip_author_tail(t):
    t=re.sub(r'\s*[#|].*$','',t)
    t=re.sub(r'\s*[-–—]\s*(?:HQ Full Book\.?|Complete Guide.*)$','',t,flags=re.I)
    return t.strip()

def bookkey(t):
    raw=html.unescape(t or '').strip()
    if re.search(r'Success Through PMA', raw, re.I):
        return 'SUCCESS THROUGH POSITIVE MENTAL ATTITUDE'
    if re.search(r'morals\s*&\s*dogma', raw, re.I):
        return 'MORALS AND DOGMA'
    if re.search(r'Think\s*&\s*Grow Rich|Think and Grow Rich', raw, re.I):
        return 'THINK GROW RICH'
    if re.search(r'SECRET TEACHINGS OF ALL AGES', raw, re.I):
        return 'SECRET TEACHINGS OF ALL AGES'
    if re.search(r'HOW TO OWN YOUR OWN MIND|CONTROLLED ATTENTION|CREATIVE VISION|ORGANIZED THOUGHT', raw, re.I) and re.search(r'Hill|Carnegie', raw, re.I):
        return 'HOW TO OWN YOUR OWN MIND'
    if re.search(r'MIND:\s*ITS MYSTERIES|MIND MYSTERIES', raw, re.I):
        return 'MIND MYSTERIES CONTROL'
    t=CHRISTMAS.sub('', raw)
    t=PREFIX.sub('', t)
    t=_strip_author_tail(t)
    head=re.split(r':', t)[0].strip()
    # If the title uses dashes rather than a colon, keep the leading work title.
    if ':' not in t:
        parts=re.split(r'\s+[-–—]\s+', t)
        if len(parts)>1 and 1 <= len(parts[0].split()) <= 8:
            head=parts[0].strip()
    else:
        left=re.split(r'\s+[-–—]\s+', head)[0].strip()
        if 1 <= len(left.split()) <= 6:
            head=left
    head=re.sub(r'\s+\d+[ºo°]?\s*[-–—].*$','', head)
    head=re.sub(r'\s+[—–-]\s*\d+\..*$','', head)
    head=re.sub(r'\s+\d+$','', head)
    head=re.sub(r'\s+\d+[ºo°]$','', head)
    k=norm(head); k=re.sub(r'^THE ','', k)
    k=KEY_ALIAS.get(k, k)
    if k.startswith('AS A MAN THINKETH'): k='AS A MAN THINKETH'
    if k.startswith('GOLDEN RULES'): k='GOLDEN RULES'
    if k.startswith('THOUGHT POWER THE SECRET SCIENCE'): k='THOUGHT POWER SIVANANDA'
    if 'NICOMACHEAN ETHICS' in k: k='ARISTOTLE S NICOMACHEAN ETHICS'
    if k.startswith('LIFE OF P T BARNUM'): k='LIFE OF P T BARNUM'
    if k.startswith('BHAGAVAD GITA'): k='BHAGAVAD GITA'
    if k.startswith('MIND ITS MYSTERIES') or (k=='MIND' and re.search(r'MYSTERIES', raw, re.I)):
        k='MIND MYSTERIES CONTROL'
    if k in ('PATH TO SELF KNOWLEDGE','SELF KNOWLEDGE'): k='SELF KNOWLEDGE'
    if k in ('PRACTICE OF KARMA YOGA','KARMA YOGA'): k='KARMA YOGA'
    if k.startswith('SOUL S SINCERE DESIRE'): k='SOULS SINCERE DESIRE'
    if k in ('INNER SECRET TO SUCCESS POWER','INNER SECRET OF SUCCESS POWER'): k='INNER SECRET OF SUCCESS POWER'
    if k.startswith('WHO AM I'): k='WHO AM I'
    if k=='JESUS' and re.search(r'LAST GREAT INITIATE', raw, re.I): k='JESUS THE LAST GREAT INITIATE'
    if k=='ONE' and re.search(r'STUDY OF THE ABSOLUTE', raw, re.I): k='ONE STUDY OF THE ABSOLUTE'
    if k.startswith('MEN WHO MADE AMERICA') or (k=='FORBES'): k='MEN WHO MADE AMERICA'
    if k.startswith('I AM THE ANSWER'): k='I AM THE ANSWER'
    if 'FINISHED KINGDOM' in k: k='FINISHED KINGDOM ABSOLUTE'
    if 'CHRIST WITHIN' in k: k='CHRIST WITHIN ABSOLUTE'
    if k=='GOD IN YOU':
        k='GOD IN YOU MULFORD' if re.search(r'Mulford', raw, re.I) else 'GOD IN YOU COLLIER'
    if k=='NEW PSYCHOLOGY':
        k+=' HAANEL' if re.search(r'Haanel', raw, re.I) else ' ATKINSON'
    if k=='CONQUEST OF FEAR':
        k+=' '+('MARDEN' if re.search(r'Marden', raw, re.I) else 'SIVANANDA' if re.search(r'Sivananda', raw, re.I) else 'KING')
    if k=='DYNAMIC THOUGHT':
        k+=' ATKINSON' if re.search(r'Atkinson|VIBRANT ENERGY', raw, re.I) else ' HAMBLIN'
    if k=='THOUGHT POWER':
        k='THOUGHT POWER RADIO MENTALISM' if re.search(r'RADIO MENTALISM', raw, re.I) else 'THOUGHT POWER SIVANANDA'
    if k=='LAW OF ATTRACTION' and re.search(r'Mulford', raw, re.I):
        k='LAW OF ATTRACTION MULFORD'
    if k=='LAW OF ATTRACTION' and re.search(r'Atkinson|THOUGHT WORLD|THOUGHT VIBRATION|SECRET LAW OF ATTRACTION', raw, re.I):
        k='LAW OF ATTRACTION'
    if k in ('I AM THE ANSWER','FINISHED KINGDOM THE ABSOLUTE','FINISHED KINGDOM AND THE ABSOLUTE','CHRIST WITHIN THE ABSOLUTE','CHRIST WITHIN AND THE ABSOLUTE'):
        k=k.replace(' AND ',' ').replace(' THE ABSOLUTE',' ABSOLUTE')
        if 'FINISHED KINGDOM' in k: k='FINISHED KINGDOM ABSOLUTE'
        if 'CHRIST WITHIN' in k: k='CHRIST WITHIN ABSOLUTE'
        if 'I AM THE ANSWER' in k: k='I AM THE ANSWER'
    if k.startswith('BRAHMACHARYA'):
        k='BRAHMACHARYA COMPLETE' if re.search(r'COMPLETE|ENERGY MASTERY', raw, re.I) and not re.search(r'SEXUAL ENERGY', raw, re.I) else 'BRAHMACHARYA SEXUAL ENERGY' if re.search(r'SEXUAL', raw, re.I) else k
    if k.startswith('CHARLES M SCHWAB') or k=='CHARLES M SCHWAB':
        if re.search(r'BETHLEHEM', raw, re.I): k='STORY OF BETHLEHEM STEEL'
        elif re.search(r'SUCCEEDING WITH WHAT YOU HAVE', raw, re.I): k='SUCCEEDING WITH WHAT YOU HAVE'
    if k=='MIND POWER' or k.startswith('MIND POWER'):
        k='MIND POWER'
    if k.startswith('RAJA YOGA'):
        k='RAJA YOGA'
    if k.startswith('JOHN D ROCKEFELLER') and re.search(r'ROCKEFELLER\s*[123]', raw, re.I):
        k='JOHN D ROCKEFELLER'
    if k in ('RISE OF JOHN D ROCKEFELLER MERCHANT 1839 1869','MAKING OF THE GREAT TRUST 1869 1882','YEARS THAT FORGED ABSOLUTE POWER 1874 1883','YEARS THAT FORGED AN EMPIRE 1874 1883'):
        k='JOHN D ROCKEFELLER'
    return k

def part_id(title):
    t=html.unescape(title or '')
    m=re.search(r'Think\s*&\s*Grow Rich\s*[-–—]\s*(\d+)(i)?', t, re.I)
    if m: return f'ch{m.group(1)}{m.group(2) or ""}'
    m=re.search(r'(?:LAW OF SUCCESS(?: IN 16 LESSONS)?|SECRET TEACHINGS OF ALL AGES|MIND[- ]POWER(?:\s*[-–—:].*?)?|MIND MYSTERIES(?:\s*&\s*|\s+AND\s+)?CONTROL|MIND:\s*ITS MYSTERIES(?:\s*&\s*|\s+AND\s+)?CONTROL|RAJA YOGA|PLAYBOY PHILOSOPHY|HOW THEY SUCCEEDED|SUCCESS SECRETS OF GREAT AMERICANS|RISE OF ROTHSCHILDS|REIGN OF ROTHSCHILDS|JOHN D\.?\s*ROCKEFELLER)\s*[-–—:]?\s*(\d+)', t, re.I)
    if m: return f'p{m.group(1)}'
    m=re.search(r'MENTAL MAGIC\s+(\d+)', t, re.I)
    if m: return f'p{m.group(1)}'
    m=re.search(r'MYSTERIES(?:\s*&\s*|\s+AND\s+)?CONTROL\s+(\d+)', t, re.I)
    if m: return f'p{m.group(1)}'
    m=re.search(r'KARMA YOGA', t, re.I)
    if m: return 'full'
    m=re.search(r'MORALS\s*&\s*DOGMA.*?(\d+)\s*[ºo°]?\s*[-–—]', t, re.I)
    if m: return f'p{m.group(1)}'
    m=re.search(r'^(\d+)\.\s+.+(?:Success Through PMA)', t, re.I)
    if m: return f'pma{m.group(1)}'
    if re.search(r'CONTROLLED ATTENTION', t, re.I): return 'ownmind-attention'
    if re.search(r'CREATIVE VISION', t, re.I) and re.search(r'Hill|Carnegie', t, re.I): return 'ownmind-vision'
    if re.search(r'ORGANIZED THOUGHT', t, re.I): return 'ownmind-organized'
    if re.search(r'HOW TO OWN YOUR OWN MIND', t, re.I): return 'full'
    return 'full'

def dur_secs(d):
    if d is None: return 0
    s=str(d).strip()
    if s.isdigit(): return int(s)
    parts=s.split(':')
    try:
        parts=[int(x) for x in parts]
    except ValueError:
        return 0
    if len(parts)==3: return parts[0]*3600+parts[1]*60+parts[2]
    if len(parts)==2: return parts[0]*60+parts[1]
    return 0

def same_recording(a, b):
    da, db = dur_secs(a.get('dur')), dur_secs(b.get('dur'))
    if not da or not db: return False
    return abs(da-db) <= max(30, int(0.01*max(da, db)))

def prefer(a, b):
    ra=SHOW_BY_ID.get(str(a.get('show_id')),{}).get('rank', 99)
    rb=SHOW_BY_ID.get(str(b.get('show_id')),{}).get('rank', 99)
    if ra!=rb: return a if ra<rb else b
    da=email.utils.parsedate_to_datetime(a['date']) if a.get('date') and ',' in str(a.get('date')) else None
    # RSS dates are RFC 2822; API dates are 'YYYY-MM-DD HH:MM:SS'
    def when(e):
        d=e.get('date') or ''
        try:
            return email.utils.parsedate_to_datetime(d)
        except Exception:
            try:
                import datetime
                return datetime.datetime.fromisoformat(d.replace(' ','T'))
            except Exception:
                return None
    wa, wb = when(a), when(b)
    if wa and wb and wa!=wb: return a if wa>wb else b
    return a if len(a.get('desc') or '')>=len(b.get('desc') or '') else b

def dedupe(eps):
    """Collapse reuploads of the same work/part. Keep distinct parts and distinct recordings."""
    kept=[]; dropped=[]
    clusters=[]
    for e in eps:
        e=dict(e)
        e['key']=e.get('key') or bookkey(e['title'])
        e['part']=part_id(e['title'])
        placed=False
        for c in clusters:
            if c[0]['key']==e['key'] and c[0]['part']==e['part'] and same_recording(c[0], e):
                c.append(e); placed=True; break
        if not placed:
            clusters.append([e])
    for c in clusters:
        winner=c[0]
        for other in c[1:]:
            winner=prefer(winner, other)
        winner=dict(winner)
        winner['dupes']=[x['id'] for x in c if x['id']!=winner['id']]
        winner['dupe_shows']=sorted({str(x.get('show_id')) for x in c})
        kept.append(winner)
        for x in c:
            if x['id']!=winner['id']:
                dropped.append(x)
    return kept, dropped

def load(path='feed.xml', show_id=None):
    r=ET.parse(path).getroot(); eps=[]
    channel_title=r.findtext('./channel/title') or ''
    for i in r.findall('.//item'):
        g=i.findtext('guid') or ''
        eid=g.rsplit('/',1)[-1]
        d=i.findtext('description') or ''
        im=i.find('itunes:image',NS)
        title=html.unescape(i.findtext('title') or '').strip()
        eps.append(dict(id=eid,guid=g,title=title,desc=d,link=i.findtext('link'),
            date=i.findtext('pubDate'),dur=i.findtext('itunes:duration',namespaces=NS),
            img=im.get('href') if im is not None else None,key=bookkey(title),
            show_id=str(show_id) if show_id else None, show_title=channel_title))
    return eps

def sort_eps(lst):
    def key(e):
        title=e['title']
        m=re.search(r'(?:DOGMA OF FREEMASONRY|Freemasonry)\s*[-–]\s*(\d+)', title)
        dogma=int(m.group(1)) if m else 0
        mdeg=re.search(r'MORALS\s*&\s*DOGMA.*?(\d+)\s*[ºo°]', title, re.I)
        dogma=int(mdeg.group(1)) if mdeg else dogma
        part=e.get('part') or part_id(title)
        full=0 if part=='full' else 1
        nums=re.findall(r'\d+', part)
        n=int(nums[0]) if nums else 0
        extra=1 if part.endswith('i') else 0
        try:
            dt=email.utils.parsedate_to_datetime(e['date'])
        except Exception:
            dt=e.get('date')
        return (full, dogma, n, extra, dt)
    return sorted(lst, key=key)

if __name__=='__main__':
    from collections import OrderedDict
    g=OrderedDict()
    for e in load(): g.setdefault(e['key'],[]).append(e['title'])
    print(len(g))
    for k,v in g.items(): print(k,'=>',len(v),'|',v[0][:90])
