"""Compare the port against the uploaded MQL core via pure C++ calculations.

No MT5 account code is included or executed. Requires g++ (GitHub Ubuntu has it).
"""
import random
from pathlib import Path
import subprocess
import tempfile
from price_action import Bar,core_setup


def fixtures():
    out=[]
    for d in (1,-1):
        b=[Bar(100,101,99,100) for _ in range(23)]
        def put(i,o,h,l,c):
            b[i]=Bar(o,h,l,c) if d==1 else Bar(200-o,200-l,200-h,200-c)
        def add(h,m,expected):
            assert core_setup(b,d,h,m,2)==expected
            out.append((list(b),d,h,m,2))
        put(2,100,102,99.9,101.8); put(1,101.8,103,101.7,102.9)
        add(d,d,1); add(d,-d,0)
        put(1,102,103,101,102); add(d,d,0)
        put(2,100,100.1,98,98.5); put(1,98.5,100.8,98.4,100.7)
        add(0,0,2); add(-d,0,0)
        put(5,102,105,101,104); put(4,103,104,100,101)
        put(3,101,104.2,100,102); put(2,102,103,100,101)
        put(1,101,104,100.9,103.9); add(d,d,3)
        put(3,101,103.5,100,102); add(d,d,0)
    return out


def main():
    source=Path('BTCUSD_PriceAction.mq5').read_text()
    core=source.split('// CORE BEGIN')[1].split('// CORE END')[0]
    core=core.replace('const MqlRates &b[]','const MqlRates b[]')
    code='''#include <cmath>
#include <algorithm>
#include <iostream>
#define MathMin std::min
#define MathMax std::max
#define MathFloor std::floor
struct MqlRates { double open,high,low,close; };
'''+core+'''
int main() { int n; std::cin>>n;
 while(n--) { MqlRates b[23]; int d,h,m; double atr;
 std::cin>>d>>h>>m>>atr;
 for(auto &r:b) std::cin>>r.open>>r.high>>r.low>>r.close;
 std::cout<<setup(b,d,h,m,atr)<<"\\n"; }
}
'''
    cases=fixtures(); rng=random.Random(20122605)
    for _ in range(2000):
        bars=[]
        for i in range(23):
            low=rng.uniform(90,105); high=low+rng.uniform(.01,8)
            bars.append(Bar(rng.uniform(low,high),high,low,rng.uniform(low,high)))
        cases.append((bars,rng.choice([-1,1]),rng.choice([-1,0,1]),rng.choice([-1,0,1]),rng.uniform(.1,8)))
    text=str(len(cases))+'\n'
    for bars,d,h,m,atr in cases:
        text+=f'{d} {h} {m} {atr:.17g}\n'
        text+='\n'.join(' '.join(f'{v:.17g}' for v in bar) for bar in bars)+'\n'
    with tempfile.TemporaryDirectory() as tmp:
        binary=str(Path(tmp)/'core-check')
        subprocess.run(['g++','-std=c++17','-x','c++','-','-o',binary],input=code,text=True,check=True,capture_output=True)
        result=subprocess.run([binary],input=text,text=True,check=True,capture_output=True)
    expected=[core_setup(b,d,h,m,a) for b,d,h,m,a in cases]
    actual=[int(n) for n in result.stdout.split()]
    assert actual==expected,'Python/MQL core parity mismatch'
    print(f'{len(cases)} Python/MQL-core comparisons passed. This is NOT MT5 compilation or a profitability backtest.')


if __name__=='__main__': main()
