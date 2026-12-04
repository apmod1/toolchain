H='/home/vboxuser/CipherKey1-sb-tests8/docs/SECURITY_REVIEW_HISTORY_B1-B6.md'
C='/home/vboxuser/toolchain/sb_next_pr/work/docs_edit/commit_msg.txt'
t=open(H,encoding='utf-8').read()
def rp(o,n):
    global t
    assert t.count(o)==1,o[:50]; t=t.replace(o,n)
rp("so the 469, 471 and 478-test results stay valid for those orders","so the 469 (as recorded in earlier entries of 12.11, not recomputed here: not verified), 471 and 478-test results (the last two read from the result XML) stay valid for those orders")
rp("(inferred from the file times and the script; not verified).","(inferred from the file times and the script; not verified). A search of the coordinator's session record for a command that names `s_G1` or edits `ConcurrencyTestKit.kt` found only later read-only commands, so the G1 change may have been made by an agent whose transcript was not searched.")
rp("Red runs stored in `evidence_helper_gaps/`, each","Red runs stored in `evidence_helper_gaps/` (the evidence folders named in this note are under `~/toolchain/sb_next_pr/work/`, outside the repository; the G1 run is `evidence_helper_gaps/s_G1/` and `console_s_G1.txt` there), each")
open(H,'w',encoding='utf-8').write(t)
m=open(C,encoding='utf-8').read()
m=m.replace("with all four groups per part (round 4: 10/0/0/24, 1/0/0/3, 18/4/2/0 regrouped with a driver table of 0/22/2/0; round 4b:\n25/0/0/9)","with all four groups per part (round 4: 10/0/0/24, 1/0/0/3, 18/4/2/0 regrouped\nwith a driver table of 0/22/2/0; round 4b: 25/0/0/9)")
open(C,'w',encoding='utf-8').write(m); print('ok')
