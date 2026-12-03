# Drives bin/fm-ask-freshness.sh against the REAL clock with disposable reports.
import subprocess,tempfile,os,time,hashlib
def ts(h): return time.strftime("%Y-%m-%dT%H:%MZ",time.gmtime(time.time()-h*3600))
F,S=ts(.5),ts(10)
def T(*r): return "| item | checked_at |\n|---|---|\n"+"".join("| %s | %s |\n"%x for x in r)
f,s=T(("a",F)),T(("old ask",S))
C=[("fresh report passes",f,[],0,"all 1 rows"),
("8h-old already-sent ask is refused",T(("a",F),("send reminder",ts(8))),[],1,"STALE age 8h"),
("--max-age 12h accepts it",s,["--max-age","12h"],0,"all 1 rows"),
("--max-age bad",f,["--max-age","2x"],2,"not a duration"),
("--column",f.replace("checked_at","**Verified**"),["--column=verified"],0,"all 1"),
("undated table beside fresh",f+"\n| item | x |\n|---|---|\n| b | y |\n",[],2,"no 'checked_at' column"),
("empty/date-only/future/bad offset unreadable",T(("a",""),("b",F[:10]),("c",ts(-3)),("d",F[:-1]+"+29:00"),("e",F)),[],1,"4 of 5"),
("short row",f+"| b |\n",[],1,"UNREADABLE"),
("pipeless row",f+"old ask\n",[],1,"UNREADABLE"),
("list notes end table",f+"- follow up note\n1. second\n",[],0,"all 1"),
("piped numbered row still checked","item | checked_at\n--- | ---\na | %s\n2. resend reply | %s\n"%(F,S),[],1,"STALE"),
("closing html tag ends table","<details>\n\n"+f+"</details>\n",[],0,"all 1"),
("fenced example skipped, later stale found",f+"\n```md\n| x | y |\n|---|---|\n| 1 | 2 |\n```\n\n"+s,[],1,"STALE"),
("tilde fence with inner backtick fence",f+"\n~~~\n```\n| x | y |\n|---|---|\n~~~\n\n"+s,[],1,"STALE"),
("inline code not a fence",f+"\n```fm --help``` lists it.\n\n"+s,[],1,"STALE"),
("4-space closer does not close",f+"\n```text\nEx:\n    ```\nx\n```\n\n"+s,[],1,"STALE"),
("3-space closer closes",f+"\n```text\nEx:\n   ```\n\n"+s,[],1,"STALE"),
("tab-indented closer does not close",f+"\n```text\nEx:\n\t```\nx\n```\n\n"+s,[],1,"STALE"),
("list-marker opener (a) refused",f+"\n- ```sh\n  fm --help\n  ```\n\n"+s,[],2,"still open at the end"),
("4-space list closer (b) refused",f+"\n- step\n    cont\n   ```sh\n    cmd\n    ```\n\n"+s,[],2,"still open at the end"),
("unclosed fence refused even with fresh rows",f+"\n```\n",[],2,"still open at the end"),
("CRLF stale",(f+"\n```\r\nx\n```\n\n"+s).replace("\r","").replace("\n","\r\n"),[],1,"STALE"),
("documented limit: blockquoted table not read",f+"\n"+"".join("> "+l+"\n" for l in s.splitlines()),[],0,"all 1"),
("no table","# hi\n",[],2,"no markdown table"),
("no rows",T(),[],2,"no table rows"),]
bad=0
env={k:v for k,v in os.environ.items() if k!="FM_ASK_FRESHNESS_NOW"}
with tempfile.TemporaryDirectory() as d:
  for n,b,a,rc,want in C:
    p=d+"/report.md"; open(p,"w",newline="").write(b)
    h=open(p,"rb").read()
    r=subprocess.run(["bin/fm-ask-freshness.sh",p]+a,capture_output=True,text=True,env=env)
    ok=r.returncode==rc and want in r.stdout+r.stderr and open(p,"rb").read()==h
    bad+=not ok
    print("==== %s: %s\n--- report\n%s--- exit %d (want %d), report unchanged\n%s%s"%("PASS" if ok else "FAIL",n,b,r.returncode,rc,r.stdout,r.stderr.replace(d,"<tmp>")))
  for a in ([],["/nonexistent.md"],["--bogus"],["a","b"],["--max-age"]):
    r=subprocess.run(["bin/fm-ask-freshness.sh"]+a,capture_output=True,text=True,env=env); ok=r.returncode==2;bad+=not ok
    print("==== %s: args %s exit %d\n%s"%("PASS" if ok else "FAIL",a,r.returncode,r.stderr))
print("cases",len(C)+5,"failed",bad)
