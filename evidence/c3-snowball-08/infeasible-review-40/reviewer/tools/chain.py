# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
import sys,json,os,csv,subprocess
sys.path.insert(0,os.path.dirname(__file__))
import rd
mdir='mesh'
funcs={}
for f in sorted(os.listdir(mdir)):
    nm=subprocess.run(['riscv32-esp-elf-nm',os.path.join(mdir,f)],capture_output=True,text=True).stdout
    for l in nm.splitlines():
        p=l.split()
        if len(p)==3 and p[1] in 'tT': funcs[p[2]]=os.path.join(mdir,f)
rows=[r for r in csv.DictReader(open('my-out.tsv'),delimiter='\t') if r['class'] in('A','B')]
cache={}
def chain(ins,IN,a,reg,d=0):
    out=[]
    for k,da in sorted(IN[a].get(reg,{('ENTRY',0)})):
        if k!='DEF': out.append('%s@%x'%(k,da)); continue
        i=ins[da]; t='%x:%s %s%s'%(da,i['mn'],i['ops'],(' ['+','.join(s for _,s in i['rel'] if not s.startswith('*'))+']') if i['rel'] else '')
        ops=i['opsl']
        if i['mn']=='mv': t+=' <= '+chain(ins,IN,da,ops[1],d+1)
        elif i['mn']=='lw':
            base=ops[1].split('(')[1][:-1]; t+=' <= '+chain(ins,IN,da,base,d+1)
        out.append(t)
    return '{'+' | '.join(out)+'}'
for r in rows:
    b=r['body']
    if b not in cache: cache[b]=rd.analyse(funcs[b],b)
    ins,IN,end,ind,labels=cache[b]
    a=int(r['site'],16)
    print(r['class'],b,r['site'],ins[a]['mn'],ins[a]['ops'],'::',chain(ins,IN,a,r['reg']))
