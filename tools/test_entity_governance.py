"""Validate current practice, principal identity, and acyclic lab hierarchy."""
from pathlib import Path
import json,re
ROOT=Path(__file__).resolve().parents[1]/'seven-eighty-three-website'
HOLD='https://angelventures.biz/#organization'
PERSON='https://theangel.biz/#person'
LAB='https://seveneightythree.com/#organization'
WILD='https://wildlakestudio.com/#organization'

def refs(x):return x if isinstance(x,list) else [x] if x else []

pages=list(ROOT.rglob('*.html'))
for path in pages:
 text=path.read_text()
 graph=json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>',text,re.S)[1])['@graph']
 nodes={n['@id']:n for n in graph}
 assert len(nodes)==len(graph),('Duplicate entity IDs',path)
 company=nodes[HOLD];person=nodes[PERSON]
 assert company['name']=='Angel Ventures'
 assert company['alternateName']=='Angel'
 assert company['@type']=='Organization'
 assert company['url']=='https://angelventures.biz/'
 assert person['url']=='https://theangel.biz/'
 assert 'Foundry Architect' in refs(person['jobTitle'])
 assert person['worksFor']=={'@id':HOLD}
 assert nodes[LAB]['parentOrganization']=={'@id':HOLD}
 assert nodes[WILD]['parentOrganization']=={'@id':HOLD}
 footer=re.search(r'<p[^>]*holding-attribution[^>]*>.*?</p>',text,re.S)[0]
 assert 'ANGEL VENTURES' in footer and 'FOUNDRY ARCHITECT:' in footer
 assert 'https://angelventures.biz/' in footer and 'https://theangel.biz/' in footer
 assert not re.search(r'MANAGING PRINCIPAL|gothamgay.com',footer,re.I)
 edges={}
 for node in graph:
  for parent in refs(node.get('parentOrganization')):edges.setdefault(parent['@id'],set()).add(node['@id'])
  for child in refs(node.get('subOrganization'))+refs(node.get('department')):edges.setdefault(node['@id'],set()).add(child['@id'])
 active=set();visited=set()
 def visit(node):
  assert node not in active,('Circular entity hierarchy',path,node)
  if node in visited:return
  active.add(node)
  for child in edges.get(node,[]):visit(child)
  active.remove(node);visited.add(node)
 for node in list(edges):visit(node)
for name in ['llms.txt','llm.txt']:
 text=(ROOT/name).read_text()
 assert 'Angel Ventures' in text and 'Foundry Architect' in text
 assert not re.search('angel investment firm|capital vehicle|managing principal',text,re.I)
print(f'PASS: {len(pages)} pages; canonical company/person, current role, correct footers, and acyclic hierarchy.')
