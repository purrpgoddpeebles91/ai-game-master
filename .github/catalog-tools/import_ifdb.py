"""Extract only titles and public listing IDs from a dated IFDB export; never execute SQL."""
from pathlib import Path
from html import unescape
from zipfile import ZipFile
from collections import defaultdict
import re
import sys
from import_wikidata import key, normalize
from refresh_world import write

VALUE = re.compile(r"'(?:[^'\\]|\\.)*'|NULL|-?\d+(?:\.\d+)?")
PREFIX = b'INSERT INTO `games` VALUES '

def parse(line):
    s=line[len(PREFIX):].decode().rstrip('\r\n'); i=0
    while i<len(s):
        if s[i]!='(': raise ValueError('Expected row')
        i+=1; row=[]
        while True:
            m=VALUE.match(s,i)
            if not m: raise ValueError('Unexpected SQL field')
            val=m[0]; i=m.end(); row.append(val)
            delim=s[i]; i+=1
            if delim==')': break
            if delim!=',': raise ValueError('Unexpected delimiter')
        if len(row)!=26: raise ValueError('Unexpected games table schema')
        yield row
        delim=s[i]; i+=1
        if delim==';' and i==len(s): break
        if delim!=',': raise ValueError('Unexpected row separator')

def string(value):
    if not value.startswith("'"): return ''
    return unescape(re.sub(r'\\(.)', lambda m:{'n':' ','r':' ','t':' ','0':''}.get(m[1],m[1]), value[1:-1])).strip()

def import_dump(archive, target, date_value='2026-09-01'):
    shards=defaultdict(list); seen=set(); num_rows=0
    with ZipFile(archive) as z, z.open('ifdb-archive.sql') as data:
        for line in data:
            if not line.startswith(PREFIX): continue
            for row in parse(line):
                num_rows+=1
                ident,title=(string(v) for v in row[:2])
                if not re.fullmatch(r'[a-z0-9]{1,32}',ident) or ident in seen: raise ValueError('Unexpected ID')
                seen.add(ident)
                if title and normalize(title): shards[key(normalize(title))].append([ident,title,'',[]])
    if not shards: raise ValueError('Empty catalog')
    (target/'titles').mkdir(parents=True, exist_ok=True)
    for name, rows in shards.items():
        write(target/'titles'/f'{name}.json', sorted(rows,key=lambda r:(normalize(r[1]),r[0])))
    write(target/'index.json',{'count':sum(map(len,shards.values())), 'keys':sorted(shards), 'platforms':{}, 'date':date_value})
    print(f'{num_rows} source rows, {sum(map(len,shards.values()))} imported, {len(shards)} shards')

if __name__=='__main__': import_dump(Path(sys.argv[1]),Path(sys.argv[2]))
