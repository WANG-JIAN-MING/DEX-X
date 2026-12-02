#!/usr/bin/env python3
"""Explicitly publish validated JSON only. Never upload APKs or private X sources."""
import argparse,json,re,subprocess
from pathlib import Path
REPO='WANG-JIAN-MING/DEX-X'
def validate(p):
 d=json.loads(p.read_text());assert d['schemaVersion']==2 and d['outcome']=='PASS'
 assert d['features'] and all(f['outcome'] in ('PASS','PASS_WITH_EXPECTED_FAILURES') for f in d['features'])
 assert d.get('sourceDirty') is False,'Generate from a committed X source before publishing'
 assert re.fullmatch(r'[0-9a-f]{40}',d.get('sourceCommit','')),'Missing source commit'
 assert all(f.get('methodHash') and f.get('technicalId') for f in d['features']),'Missing matching identifiers'
 assert not d.get('counts',{}).get('unexpectedFailure',0),'Unexpected resolver failures'
 expected=f"wechat-{d['versionName']}-{d['versionCode']}-{'google-play' if d['isGooglePlay'] else 'domestic'}.json";assert p.name==expected
 s=p.read_text();assert not re.search(r'/home/|/var/minis/|/data/user/|stackTrace|featureError',s),'Private diagnostics detected'
 return d
def main():
 a=argparse.ArgumentParser();a.add_argument('report',type=Path);a.add_argument('--publish',action='store_true',help='Explicit external upload to public Dex-Test Release');o=a.parse_args();validate(o.report);print('Report validation PASS')
 if not o.publish:return
 exists=subprocess.run(['gh','release','view','Dex-Test','--repo',REPO],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
 if exists.returncode:
  subprocess.run(['gh','release','create','Dex-Test','--repo',REPO,'--title','X Dex reports','--notes','Independently generated on Android Linux. JSON reports only; no APKs or private source.'],check=True)
 subprocess.run(['gh','release','upload','Dex-Test',str(o.report),'--repo',REPO],check=True)
if __name__=='__main__':main()
