#!/usr/bin/env python3
"""Generate reports in an ignored private X source copy; never publish automatically."""
import argparse,hashlib,json,os,re,shutil,subprocess,time
from pathlib import Path
ROOT=Path(__file__).resolve().parent
REV='ffa6c51c38fe3ecfddb18d8949c30c48dbfbfd6a'
def run(args,**kw):return subprocess.run(list(map(str,args)),check=True,**kw)
def main():
 p=argparse.ArgumentParser();p.add_argument('--x-source',type=Path,required=True);p.add_argument('--apk',type=Path,required=True);p.add_argument('--features');p.add_argument('--native-library',type=Path,required=True);p.add_argument('--ndk-version',default='29.0.14206865');a=p.parse_args()
 source=a.x_source.resolve();apk=a.apk.resolve();native=a.native_library.resolve()
 assert source.is_dir() and apk.is_file() and native.is_file()
 local=ROOT/'.local';local.mkdir(exist_ok=True);dest=local/'X-private';dest.mkdir(exist_ok=True)
 files=subprocess.check_output(['rg','--files','--hidden','-g','!**/.git/**','-g','!**/build/**','-g','!target/**','-g','!**/.gradle/**'],cwd=source,text=True).splitlines()
 for rel in files:
  src=source/rel;out=dest/rel
  if src.is_file():out.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(src,out)
 if not (dest/'.git').exists():
  run(['git','init'],cwd=dest,stdout=subprocess.DEVNULL)
  run(['git','add','-A'],cwd=dest)
  run(['git','-c','user.name=local-generator','-c','user.email=local@invalid','commit','-m','Local private snapshot'],cwd=dest,stdout=subprocess.DEVNULL)
 # Reuse toolchain/cache only; private source never leaves .local/.
 for name in ['.gradle','buildSrc/.gradle','buildSrc/build','libs/common/bsh/build','libs/common/reflekt/build','libs/common/annotation-scanner/build']:
  old=source/name;new=dest/name
  if old.exists() and not new.exists():new.parent.mkdir(parents=True,exist_ok=True);new.symlink_to(old,target_is_directory=True)
 worker=dest/'app/src/test/java/com/wjm/x/dextest';worker.mkdir(parents=True,exist_ok=True)
 for f in (ROOT/'worker').glob('*.kt'):
  if f.name!='FeaturesScanner.kt':shutil.copy2(f,worker/f.name)
 shutil.copy2(ROOT/'worker/FeaturesScanner.kt',dest/'libs/common/annotation-scanner/src/main/java/com/wjm/x/features/FeaturesScanner.kt')
 script=dest/'app/build.gradle.kts'
 script.write_text(script.read_text()+'''\n tasks.withType<Test>().configureEach {\n   filter { includeTestsMatching("com.wjm.x.dextest.DexTestWorkerTest") }\n   outputs.upToDateWhen { false }\n   outputs.cacheIf { false }\n   System.getProperties().forEach { key, value -> if (key.toString().startsWith("wekit.dexTest.")) systemProperty(key.toString(), value) }\n }\n''')
 catalog=dest/'gradle/libs.versions.toml';catalog.write_text(re.sub(r'(?m)^ndk = "[^"]+"',f'ndk = "{a.ndk_version}"',catalog.read_text()))
 env=os.environ.copy();jdk=env.get('JAVA_HOME','/usr/lib/jvm/java-21-openjdk');sdk=env.get('ANDROID_HOME','/opt/android-sdk');env.update(JAVA_HOME=jdk,ANDROID_HOME=sdk,ANDROID_SDK_ROOT=sdk,PATH=jdk+'/bin:'+env.get('PATH',''))
 compat=Path('/opt/minis-build/compat/jvm_mmap.so')
 if compat.exists():env['LD_PRELOAD']=str(compat)
 badging=subprocess.check_output([sdk+'/build-tools/36.1.0/aapt2','dump','badging',apk],stderr=subprocess.DEVNULL,text=True,env=env)
 m=re.search(r"package: name='([^']+)' versionCode='(\d+)' versionName='([^']+)'",badging);assert m and m[1]=='com.tencent.mm'
 manifest=subprocess.check_output([sdk+'/build-tools/36.1.0/aapt2','dump','xmltree',apk,'--file','AndroidManifest.xml'],stderr=subprocess.DEVNULL,text=True,env=env)
 tag=re.search(r'com.tencent.mm.BuildInfo.BUILD_TAG.*?android:value[^\n]*?="([^"]+)"',manifest,re.S);tag=tag[1] if tag else ''
 if not tag:raise RuntimeError('Cannot identify BUILD_TAG; refuse to guess domestic/Google Play channel')
 report=local/'raw-report.json';report.unlink(missing_ok=True)
 props={'apk':str(apk),'nativeLibrary':str(native),'report':str(report),'dexKitVersion':'2.2.0','dexKitRevision':REV,'versionCode':m[2],'versionName':m[3],'buildTag':tag,'isGooglePlay':str('GP' in tag.upper()).lower()}
 if a.features:props['features']=a.features
 cmd=['./gradlew',':app:testStandardDebugUnitTest','--no-daemon','--max-workers=2','-Dorg.gradle.jvmargs=-Xmx3072m -XX:MaxMetaspaceSize=1024m','-Pkotlin.compiler.execution.strategy=in-process','-Pandroid.aapt2FromMavenOverride='+sdk+'/build-tools/36.1.0/aapt2']+['-Dwekit.dexTest.'+k+'='+v for k,v in props.items()]
 start=time.monotonic()
 with (local/'generate.log').open('w') as log:
  rc=subprocess.run(cmd,cwd=dest,env=env,stdout=log,stderr=subprocess.STDOUT).returncode
 print('Gradle exit:',rc,'elapsed:',round(time.monotonic()-start,2),'log:',local/'generate.log')
 if rc or not report.exists():raise SystemExit('Generation failed; no public asset produced')
 raw=json.loads(report.read_text());out=ROOT/'reports';out.mkdir(exist_ok=True)
 raw.update(apkPath='',fileName='',label='WeChat '+m[3])
 for f in raw.get('features',[]):
  f.pop('featureError',None)
  for d in f.get('delegates',[]):
   for key in ['message','exceptionType','stackTrace']:d.pop(key,None)
 raw['sourceCommit']=subprocess.check_output(['git','rev-parse','HEAD'],cwd=source,text=True).strip()
 raw['sourceDirty']=bool(subprocess.check_output(['git','status','--porcelain'],cwd=source,text=True).strip())
 name=f"wechat-{m[3]}-{m[2]}-{'google-play' if props['isGooglePlay']=='true' else 'domestic'}.json"
 final=out/name;final.write_text(json.dumps(raw,ensure_ascii=False,indent=2)+'\n');print('Report:',final,'outcome:',raw['outcome'])
 if raw['outcome']!='PASS':raise SystemExit('Report failed; retained locally only, publishing forbidden')
if __name__=='__main__':main()
