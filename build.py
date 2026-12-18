"""Generate Xu Zhu's static website with Python 3.9 or later."""
import argparse
import base64
import datetime
import json
import re
import shutil
import tempfile
from html import escape as h
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit
from xml.etree import ElementTree as ET

BASE = 'https://zhuxu317.github.io/'
root = Path(__file__).resolve().parent
assets = root / 'assets'
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--preview', action='store_true', help='Also create a portable preview.html')
args = parser.parse_args()
tmp = tempfile.TemporaryDirectory()
site = Path(tmp.name) / '_site'
for name in ['assets/figures','assets/lato','papers','bib']:
    (site/name).mkdir(parents=True,exist_ok=True)
(site/'.nojekyll').write_text('')
for name in ['xu-zhu.jpg','mark.svg','style.css','site.js','lato/regular.woff2','lato/bold.woff2','lato/OFL.txt']:
    shutil.copyfile(assets/name,site/'assets'/name)

def load_json(path):
    return json.loads(path.read_text(encoding='utf-8'))

profile = load_json(root/'profile.json')
GS, ORCID, RG = (profile[k] for k in ['scholar','orcid','researchgate'])
topicnames = dict(diagnostics='Flame diagnostics', flows='Reacting flows', ai='AI for CFD', turbine='Turbine flows')
featured = 'heat-release-rate-surrogates'
papers = []
keys, identifiers = set(), set()

def load_paper(path):
    p = load_json(path)
    slug = path.stem
    if not re.fullmatch('[a-z0-9]+(?:-[a-z0-9]+)*',slug):
        raise ValueError(f'Use a lowercase hyphenated filename for {path.name}.')
    for field in ['title','authors','venue','year','doi','key','topic','question','summary','finding']:
        if not p.get(field):
            raise ValueError(f'{slug} is missing {field}')
    if not isinstance(p['authors'],list) or 'Xu Zhu' not in p['authors'] or p['topic'] not in topicnames:
        raise ValueError(f'Check authors and topic for {slug}.')
    if not re.fullmatch(r'10\.\d{4,9}/[^\s"<>]+',p['doi']) or not re.fullmatch('[A-Za-z0-9_-]+',p['key']):
        raise ValueError(f'Check the DOI and BibTeX key for {slug}.')
    if p['key'] in keys or p['doi'].lower() in identifiers:
        raise ValueError(f'Duplicate BibTeX key or DOI in {slug}.')
    keys.add(p['key'])
    identifiers.add(p['doi'].lower())
    for key in ['vol','num','page','online','date','alt','terms','arxiv','paper_number']:
        p[key] = str(p.get(key,''))
    p.setdefault('lang','en')
    p.setdefault('links',[])
    p.setdefault('related',[])
    p['slug'] = slug
    p['by'] = ', '.join(p['authors'])
    p['pre'] = p['venue']=='arXiv'
    p['conference'] = bool(p['paper_number'])
    p['identifier'] = p['arxiv'] if p['pre'] else p['doi']
    p['url'] = ('https://arxiv.org/abs/' if p['pre'] else 'https://doi.org/')+p['identifier']
    p['kind'] = 'Preprint' if p['pre'] else 'Conference paper' if p['conference'] else 'Journal article'
    if p['pre'] and not (p['arxiv'] and p['date']):
        raise ValueError(f'Provide arxiv and date for {slug}.')
    if p.get('figure'):
        name = f'figures/{slug}.png'
        shutil.copyfile(assets/name,site/'assets'/name)
    return p

for path in sorted((root/'publications').glob('*.json')):
    papers.append(load_paper(path))
papers.sort(key=lambda p: (p['date'] or p['online'] or str(p['year']),p['online']), reverse=True)
byid = {p['slug']:p for p in papers}
cnf = byid[featured]
HAL = cnf['links'][0][1]
for p in papers:
    if not all(s in byid and s!=p['slug'] for s in p['related']):
        raise ValueError(f"Check related publication names in {p['slug']}.")

def public_metadata(obj,p=None):
    address = BASE + (url(p) if p else '')
    obj['url'] = address
    if p:
        obj['mainEntityOfPage'] = address
        if p.get('figure'):
            obj['image'] = BASE+'assets/figures/'+p['slug']+'.png'
    else:
        obj['image'] = BASE+'assets/xu-zhu.jpg'
    return obj

def early_online(p):
    return p['online'] and int(p['online'][:4]) < int(p['year'])

def data(path):
    t={'.jpg':'image/jpeg','.png':'image/png','.woff2':'font/woff2','.svg':'image/svg+xml','.bib':'text/plain;charset=utf-8'}[path.suffix]
    return f'data:{t};base64,'+base64.b64encode(path.read_bytes()).decode()
def icon(k):
    s={'up':'M12 20V4m-7 7 7-7 7 7','down':'M12 4v16m-7-7 7 7 7-7','next':'M3 12h17m-7-7 7 7-7 7','back':'M21 12H4m7-7-7 7 7 7','ext':'M5 19 19 5M6 5h13v13','search':'M17 10a7 7 0 1 1-14 0 7 7 0 1 1 14 0m-2 5 6 6','download':'M12 3v12m-5-5 5 5 5-5M4 16v4h16v-4','copy':'M9 8h11v13H9z M5 16H3V3h11v2','book':'M12 6C8 3 6 3 2 4v14c4-1 6-1 10 2 4-3 6-3 10-2V4c-4-1-6-1-10 2v14','school':'M2 8l10-5 10 5Z M5 11v7m5-7v7m4-7v7m5-7v7M2 21h20'}[k]
    return f'<svg class="icon i-{k}" aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round" stroke-width="1.7"><path d="{s}"/></svg>'
ext=icon('ext')
def datefmt(s):
    if not s:return ''
    return datetime.date.fromisoformat(s+('' if len(s)==10 else '-01')).strftime('%d %B %Y' if len(s)==10 else '%B %Y').lstrip('0')
def url(p):
    return 'papers/'+p['slug']+'.html'
def bib(p):
    a=' and '.join('{}, {}'.format(*s.rsplit(' ',1)[::-1]) for s in p['authors'])
    fields=dict(title='{'+p['title'].replace('–','--')+'}',author=a)
    if p['pre']:
        typ='misc'
        fields.update(year=p['year'],eprint=p['identifier'],archivePrefix='arXiv',note='Preprint')
    else:
        typ='inproceedings' if p['conference'] else 'article'
        if typ=='article':fields['journal']=p['venue']
        else:fields.update(booktitle=p['venue'],note='Paper '+p['paper_number'],address=p.get('location',''))
        fields.update(year=p['year'],volume=p['vol'],number=p['num'],pages=p['page'].replace('–','--'))
        if p['lang']=='zh': fields.update(language='Chinese',note='In Chinese')
        if early_online(p):fields['note']='Available online '+datefmt(p['online'])
    fields.update(doi=p['doi'],url=p['url'])
    return '@'+typ+'{'+p['key']+',\n'+',\n'.join('  '+k+' = {'+str(v)+'}' for k,v in fields.items() if v)+'\n}\n'
for p in papers:(site/'bib'/(p['slug']+'.bib')).write_text(bib(p))
(site/'bib'/'xu-zhu.bib').write_text('\n'.join(map(bib,papers)))
def auth(p):
    return ', '.join('<b>Xu Zhu</b>' if s=='Xu Zhu' else '<span>'+s+'</span>' for s in p['authors'])
def venue(p,short=False):
    v=p['venue']
    if p['pre']:return 'arXiv '+p['identifier']+' · '+str(p['year'])
    if p['conference']:return (p.get('conference_short',v) if short else v)+' · '+p['paper_number']+' · '+p['page']
    issue=p['vol']+('('+p['num']+')' if p['num'] else '')
    return v+(' '+issue if issue else '')+(', '+p['page'] if p['page'] else '')+' ('+str(p['year'])+')'
def person():
    return {'@type':'Person','@id':BASE+'#researcher','url':BASE,'image':BASE+'assets/xu-zhu.jpg','name':'Xu Zhu','givenName':'Xu','familyName':'Zhu','alternateName':'朱旭','sameAs':[GS,ORCID,RG],'affiliation':{'@type':'Organization','name':profile['institute'],'parentOrganization':{'@type':'CollegeOrUniversity','name':profile['university']}},'knowsAbout':['Combustion diagnostics','Chemical state reconstruction','Turbine flow reconstruction','AI for computational fluid dynamics']}
issns={'Proceedings of the Combustion Institute':'1540-7489','Combustion and Flame':'0010-2180','Fuel':'0016-2361','Physics of Fluids':'1070-6631','Theoretical and Applied Mechanics Letters':'2095-0349','Journal of Engineering for Gas Turbines and Power':'0742-4795','Combustion Science and Technology':'0010-2202'}
def schema(p):
    obj={'@context':'https://schema.org','@type':'ScholarlyArticle','name':p['title'],'headline':p['title'],'author':[person() if a=='Xu Zhu' else {'@type':'Person','name':a,'givenName':a.rsplit(' ',1)[0],'familyName':a.rsplit(' ',1)[1]} for a in p['authors']],'datePublished':p['date'] or str(p['year']),'inLanguage':p['lang'],'identifier':{'@type':'PropertyValue','propertyID':'DOI','value':p['doi']},'sameAs':['https://doi.org/'+p['doi']],'description':p['summary'],'abstract':p['summary']+' '+p['finding'],'genre':p['kind']}
    if p['pre']:obj['sameAs'].append(p['url'])
    if p is cnf:obj['sameAs'].append(HAL)
    if p.get('code_example'):
        obj['mentions'] = {'@type': 'SoftwareSourceCode', 'name': p['code_example'],
                           'codeRepository': p['code'], 'url': p['code']}
    if p['alt']:obj['alternateName']=p['alt']
    container={'@type':'CreativeWork' if p['pre'] or p['conference'] else 'Periodical','name':p['venue']}
    if p['venue'] in issns:container['issn']=issns[p['venue']]
    if p['vol']:
        container={'@type':'PublicationVolume','volumeNumber':p['vol'],'datePublished':str(p['year']),'isPartOf':container}
    if p['num']:
        container={'@type':'PublicationIssue','issueNumber':p['num'],'isPartOf':container}
    obj['isPartOf']=container
    if p['page']: obj['pagination']=p['page']
    if p['online']:obj['datePublished']=p['online']
    return obj
def jsonld(obj):
    return json.dumps(obj,ensure_ascii=False,indent=2).replace('<',r'\u003c')

def meta(p=None,stand=False):
    if not p:
        title='Xu Zhu 朱旭 | Combustion diagnostics and computational fluid dynamics'
        desc=profile['description']
        obj={'@context':'https://schema.org','@type':'ProfilePage','mainEntity':person()}
        tags=[('author','Xu Zhu')]
    else:
        title=p['title']+' | Xu Zhu'
        desc=p['summary'] if p is not cnf else 'Xu Zhu and coauthors test QSSA heat release rate reconstruction in ammonia and hydrogen flames, including OH constraints, noise and spatial alignment.'
        obj=schema(p)
        tags=[('citation_title',p['title'])]+[('citation_author',a) for a in p['authors']]
        tags+=[('citation_publication_date',(p['date'] if len(p['date'])==10 else str(p['year'])).replace('-','/')),('citation_doi',p['doi']),('citation_language',p['lang'])]
        if p['pre']:tags+=[('citation_arxiv_id',p['identifier']),('citation_technical_report_institution','arXiv'),('citation_technical_report_number','arXiv:'+p['identifier'])]
        else:
            tags+=[('citation_conference_title' if p['conference'] else 'citation_journal_title',p['venue']),('citation_issn',issns.get(p['venue'])),('citation_volume',p['vol']),('citation_issue',p['num']),('citation_firstpage',p['page'].split('–')[0]),('citation_online_date',p['online'].replace('-','/'))]
            if '–' in p['page']:tags.append(('citation_lastpage',p['page'].split('–')[-1]))
    public_metadata(obj,p)
    m='\n'.join(f'<meta name="{k}" content="{h(str(v))}">' for k,v in tags if v)
    prefix='../' if p else ''
    fav=data(site/'assets/mark.svg') if stand else prefix+'assets/mark.svg'
    head_assets=('<style>\n'+(assets/'style.css').read_text()+'</style>') if stand else f'<link rel="stylesheet" href="{prefix}assets/style.css">\n<script defer src="{prefix}assets/site.js"></script>'
    if not stand and not p:head_assets+='\n<link rel="alternate" type="application/ld+json" href="publications.jsonld" title="Publication catalogue">'
    if not stand:
        address=h(obj['url'])
        head_assets+='\n<link rel="canonical" href="'+address+'">\n<meta property="og:url" content="'+address+'">'
        if 'image' in obj:head_assets+='\n<meta property="og:image" content="'+h(obj['image'])+'">'
        if p:head_assets+='\n<meta name="citation_abstract_html_url" content="'+address+'">'
    return f'''<!doctype html>
<html lang="en"><head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{h(title)}</title>
<meta name="description" content="{h(desc)}">
<meta property="og:type" content="{'article' if p else 'profile'}">
<meta property="og:title" content="{h(title)}">
<meta property="og:description" content="{h(desc)}">
{m}
<script type="application/ld+json">{jsonld(obj)}</script>
<link rel="icon" href="{fav}" type="image/svg+xml">
{head_assets}
</head>'''
def header(p=False,stand=False):
    return f'''<body id="top" class="{'portable' if stand else 'standard'}">
<a href="#{'paper' if p else 'overview'}" class="skip">Skip to content</a>'''
def end(stand=False):
    js='<script>'+ (assets/'site.js').read_text() +'</script>' if stand else ''
    return f'''<footer class="wrap"><span>Xu Zhu · <a href="{h(GS)}">Google Scholar</a></span><a class="right" href="#top">Back to top ↑</a></footer>{js}</body></html>'''
def photo(p,stand=False,thumb=False):
    slug=p['slug']
    if not p.get('figure'):return ''
    figure=p['figure']
    number,caption=figure['number'],figure['caption']
    target=(slug+'-' if stand else '')+'figure'
    src=('' if stand or thumb else '../')+'assets/figures/'+slug+'.png'
    img=f'<img src="{src}" alt="{h(caption)}" decoding="async">'
    if thumb:
        return f'<a class="thumb" href="{url(p)}#figure" title="{number} · {h(caption)}">{img}</a>'
    name,source=figure['label'],figure['source']
    credit=' '+h(figure.get('credit',''))
    return f'<figure id="{target}" class="original">{img}<figcaption><a href="{h(source)}">{h(number)} · {h(name)}</a> &nbsp; {h(caption)}{credit}</figcaption></figure>'
def row(p):
    slug=p['slug']
    classes='entry'+(' firstpaper' if p is cnf else '')+(' noimage' if not p.get('figure') else '')
    v=venue(p,True)
    if early_online(p):v+=' · Online '+datefmt(p['online'][:7])
    if p['pre']:v='Preprint · '+v
    if p['conference']:v='Conference paper · '+v
    links=[('overview',url(p)),('arXiv' if p['pre'] else 'paper',p['url'])]
    if p is cnf:links.append(('author manuscript',HAL))
    if not p['pre']:
        links.extend(('preprint',v) for _,v in p['links'] if v.startswith('https://arxiv.org/abs/'))
    if p.get('code'):links.append(('code',p['code']))
    links.append(('BibTeX',url(p)+'#citation'))
    bar=' <span>/</span> '.join(f'<a href="{h(u)}">{n}</a>' for n,u in links)
    note='<p class="highlight">We quantify how OH signals, noise and spatial alignment affect heat release estimates.</p>' if p is cnf else ''
    keywords = ' '.join([p['terms'],p['doi'],p['alt'],str(p['year']),p.get('code_example','')]).strip()
    return f'''<article class="{classes}" data-topic="{p['topic']}" data-type="{p['kind']}" data-more="{h(keywords)}">
{photo(p,thumb=True)}
<h3><a href="{url(p)}">{h(p['title'])}</a></h3>
<div class="pubdata"><p class="authors">{auth(p)}</p><p class="journal">{v}</p>{note}<div class="rowlinks">{bar}</div></div>
</article>'''
def formula(s):
    parts=re.split(r'(<[^>]*>|<pre.*?</pre>)',s,flags=re.S)
    code=False
    for i,part in enumerate(parts):
        if part.startswith('<pre'):code=True
        if part=='</pre>':code=False
        if not code and i%2==0:
            parts[i]=re.sub(r'\b(NH|CH|H|N|O|NO)([234x])(?=O?\b)',r'\1<sub>\2</sub>',part)
    return ''.join(parts)
def home():
    order=[cnf]+[p for p in papers if p is not cnf]
    bio=re.sub(r'\[([^\]]+)\]',lambda m:'<a href="'+url(cnf)+'">'+m[1]+'</a>',h(profile['bio']))
    tools=''.join('<li><a href="'+h(t['url'])+'">'+h(t['name'])+'</a> '+h(t['text'])+'</li>' for t in profile['tools'])
    filters=''.join(f'<option value="{k}">{v}</option>' for k,v in topicnames.items())
    return f'''<main id="home" class="wrap">
<section id="overview" class="intro">
<div class="identity">
<h1>Xu Zhu <span lang="zh">朱旭</span></h1>
<p class="affiliation"><a href="{h(profile['affiliation_url'])}">{h(profile['institute'])}, {h(profile['university'])}</a></p>
</div>
<img class="portrait" src="assets/xu-zhu.jpg" width="256" height="256" alt="Xu Zhu">
<p class="bio">{bio}</p>
<nav aria-label="Profile and sections"><a href="{h(GS)}">Google Scholar</a> <span>/</span> <a href="{ORCID}">ORCID</a> <span>/</span> <a href="{RG}">ResearchGate</a> <span>/</span> <a href="#publications">Publications</a> <span>/</span> <a href="#tools">Tools</a></nav>
</section>
<section id="tools">
<h2>Tools</h2>
<ul>{tools}</ul>
</section>
<section id="publications">
<div class="pubtop"><h2>Publications</h2><div class="pubnav"><button hidden id="toggle" type="button" aria-controls="filters" aria-expanded="false">Search &amp; filter</button><a href="bib/xu-zhu.bib" download="xu-zhu.bib">All BibTeX</a></div></div>
<div class="controls" id="filters" hidden>
<label><input type="search" id="search" autocomplete="off" placeholder="Title, author or DOI" aria-label="Search title, author or DOI"></label>
<select id="topic" aria-label="Research area"><option value="">All topics</option>{filters}</select>
<select id="type" aria-label="Publication type"><option value="">All types</option><option value="Journal article">Journal articles</option><option value="Conference paper">Conference papers</option><option value="Preprint">Preprints</option></select>
<span aria-live="polite" id="count">{len(papers)} works</span><button hidden id="clear" type="button">Reset</button></div>
<div class="nohits" hidden>No matching publications. Try another keyword or clear the filters.</div>
{''.join(map(row,order))}
</section></main>'''
def detail(p,stand=False):
    slug=p['slug']
    rootp='' if stand else '../'
    anchor=slug+'-' if stand else ''
    cit=anchor+'citation'
    link=lambda slug:rootp+url(byid[slug])
    bk='' if stand else '../index.html'
    links=''.join(f'<a href="{h(u)}">{h(t)} {ext}</a>' for t,u in p['links'])
    others=''.join(f'<li><a href="{link(k)}">{h(byid[k]["title"])} {icon("next")}</a><span>{venue(byid[k],True)}</span></li>' for k in p['related'])
    if others:others='<section class="related"><h2>Related work</h2><ul>'+others+'</ul></section>'
    extra=''
    if p is cnf:
        extra=re.sub('@([a-z0-9-]+)',lambda m:link(m.group(1)),(root/'content'/(featured+'.html')).read_text())
    online=''
    if p['online'] and not p['conference']:
        online='First published online '+datefmt(p['online'])
        if early_online(p):online+=' · '+datefmt(p['date'][:7] or str(p['year'])+'-01')+' issue'
    if p['pre']:online='First posted '+datefmt(p['date'])
    if p['conference']:online=' · '.join(v for v in [p.get('location'),p.get('schedule'),'Volume '+p['vol'] if p['vol'] else ''] if v)
    note=''
    if p['alt']:
        note=('<p>Original title in Chinese</p><p lang="zh">'+p['alt']+'</p>' if p['lang']=='zh' else '<p>Preprint title</p><p>'+p['alt']+'</p>')
    primary=('View on arXiv' if p['pre'] else 'View at publisher')
    halbtn=f'<a class="plain" href="{HAL}">Open manuscript {ext}</a>' if p is cnf else ''
    example = ''
    if p.get('code_example'):
        example = f'<a class="plain" href="{h(p["code"])}">{h(p["code_example"])} example code {ext}</a>'
    return f'''<{'article' if stand else 'main'} id="{slug if stand else 'paper'}" class="paper wrap" tabindex="-1">
<a class="back" href="{bk}#publications">← Xu Zhu &nbsp; / &nbsp; All publications</a>
<div class="mast">
<p class="kicker"><span>{p['kind']}</span><em>{topicnames[p['topic']]} · {p['year']}</em></p>
<h1>{h(p['title'])}</h1>
<p class="authors">{auth(p)}</p>
<p class="ref">{venue(p)}</p>
{f'<p class="when">{online}</p>' if online else ''}
<div class="actions"><a class="button" href="{p['url']}">{primary} {ext}</a>{halbtn}{example}<a class="plain" href="#{cit}">{icon('book')} Cite this work</a></div>
</div>
<div class="bodycols">
<div class="reading">
<section class="explain first"><h2>{h(p['question'])}</h2><p>{h(p['summary'])}</p><p>{h(p['finding'])}</p></section>
{photo(p,stand=stand)}
{extra}
<section class="citation" id="{cit}"><h2>Cite this work</h2>
<p>{h(p['by'])}. {h(p['title'])}. <i>{venue(p)}</i>{' [Preprint]' if p['pre'] else ''}. <a href="https://doi.org/{p['doi']}">https://doi.org/{p['doi']}</a></p>
<div class="codebox"><div><strong>BibTeX</strong><button class="copy" type="button" hidden>{icon('copy')} Copy</button><a href="{rootp}bib/{slug}.bib" download="{slug}.bib">{icon('download')} Download</a></div>
<pre tabindex="0"><code>{h(bib(p).strip())}</code></pre></div></section>
</div>
<aside>
<section><h2>Paper links</h2>
<a href="https://doi.org/{p['doi']}">DOI {ext}<span>{p['doi']}</span></a>
{f'<a href="{p["url"]}">arXiv · {p["identifier"]} {ext}</a>' if p['pre'] else ''}
{links}
{note}
</section>
{('<section class="contents"><h2>In this paper</h2><a href="#method">Inputs and QSSA</a><a href="#conditions">Tested conditions</a><a href="#uncertainty">Measurement uncertainty</a></section>') if p is cnf else ''}
</aside>
</div>
{others}
</{'article' if stand else 'main'}>'''
catalogue={'@context':'https://schema.org','@type':'ItemList','name':'Publications by Xu Zhu','numberOfItems':len(papers),'itemListElement':[]}
for pos,p in enumerate([cnf]+[q for q in papers if q is not cnf],1):
    record=schema(p)
    record.pop('@context')
    public_metadata(record,p)
    catalogue['itemListElement'].append({'@type':'ListItem','position':pos,'item':record})
(site/'publications.jsonld').write_text(json.dumps(catalogue,ensure_ascii=False,indent=2))
(site/'index.html').write_text(meta()+header()+formula(home())+end())
for p in papers:
    (site/url(p)).write_text(meta(p)+header(True)+formula(detail(p))+end())
if args.preview:
    body=header(stand=True)+formula(home()+''.join(detail(p,True) for p in papers))+end(True)
    for p in papers:
        body=body.replace(url(p)+'#figure','#'+p['slug']+'-figure').replace(url(p)+'#citation','#'+p['slug']+'-citation').replace(url(p),'#'+p['slug'])
    for f in [site/'assets/xu-zhu.jpg']+list((site/'bib').glob('*.bib'))+list((site/'assets/figures').glob('*.png')):
        body=body.replace('"'+str(f.relative_to(site))+'"','"'+data(f)+'"')
    standalone=meta(stand=True)+body
    for font in (site/'assets/lato').glob('*.woff2'):
        standalone=standalone.replace('lato/'+font.name,data(font))
    standalone=standalone.replace('</head>','<!-- '+(assets/'lato/OFL.txt').read_text().replace('--','- -')+' -->\n</head>')
    (root/'preview.html').write_text(standalone)

# A failed build never replaces the site.
class Links(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.ids = set()
        self.urls = []
        self.feed(path.read_text(encoding="utf-8"))

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if 'id' in values:
            if values['id'] in self.ids:
                raise ValueError(f"Duplicate anchor {values['id']}")
            self.ids.add(values['id'])
        for key in ['href','src']:
            if key in values:
                self.urls.append(values[key])

documents = {file.resolve(): Links(file) for file in site.rglob('*.html')}
sitemap = ET.Element('urlset', xmlns="http://www.sitemaps.org/schemas/sitemap/0.9")
for file, page in sorted(documents.items()):
    path = file.relative_to(site.resolve()).as_posix()
    address = BASE + ('' if path=='index.html' else path)
    ET.SubElement(ET.SubElement(sitemap,'url'),'loc').text = address
    content = file.read_text(encoding='utf-8')
    data_block = re.search(r'<script type="application/ld\+json">(.*?)</script>', content, re.S)
    meta_data = json.loads(data_block[1])
    if meta_data['url'] != address or f'<link rel="canonical" href="{address}">' not in content:
        raise ValueError(f'Check canonical URL for {path}')
    for link in page.urls:
        uri = urlsplit(link)
        if uri.scheme == 'https' and uri.netloc:
            continue
        target = (file.parent / uri.path).resolve() if uri.path else file
        if uri.scheme or uri.netloc or site.resolve() not in target.parents or not target.is_file():
            raise ValueError(f'Check link in {path} to {link}')
        if uri.fragment and (target not in documents or uri.fragment not in documents[target].ids):
            raise ValueError(f'Check section in {path} linking to {link}')
ET.ElementTree(sitemap).write(site/'sitemap.xml',encoding='utf-8',xml_declaration=True)
(site/'robots.txt').write_text('User-agent: *\nAllow: /\nSitemap: '+BASE+'sitemap.xml\n')
destination = root/'_site'
if destination.exists():
    if destination.is_symlink() or not (destination/'.nojekyll').is_file():
        raise ValueError('The _site folder must contain only generated files.')
    shutil.rmtree(destination)
shutil.copytree(site,destination)
tmp.cleanup()
print(f"Verified {len(papers)} publications and {len(documents)} pages in _site.")
