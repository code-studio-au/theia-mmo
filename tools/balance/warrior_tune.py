"""Sensitivity runs, no changes to canonical ability tables."""
import statistics,itertools,csv,unittest
from warrior_integrated import simulate
from warrior_sim import ALLOCATIONS

def sweep():
    rows=[]
    def record(bucket,value,level,spec,alloc,profile,**kw):
        r=simulate(level,spec,alloc,profile,**kw);r={"sweep":bucket,"candidate":value,**r};rows.append(r)
    for factor,level,alloc in itertools.product((1.,1.25,1.5,1.75,2.),range(1,10),("mixed","strength","stamina","unspent")):
        record("early_slash",str(factor),level,"Core",alloc,"solo",early=factor)
    for reduction,setup,level,alloc in itertools.product((0,3,5,8),(0,8,12),range(10,81,5),("mixed","strength","stamina","unspent")):
        record("breaker",f"{reduction}/{setup}",level,"Breaker",alloc,"solo",breaker_reduction=reduction,setup_min_seconds=setup)
    for cadence,level,alloc in itertools.product((1.,.95,.90,.85,.80),range(10,81,5),("mixed","strength","stamina","unspent")):
        record("skirmisher_cadence",str(cadence),level,"Skirmisher",alloc,"solo",skirmisher_cadence=cadence)
    for count,scale,level,spec,alloc in itertools.product((2,3),(.5,.65,.8,1.),(10,20,40,60,80),("Bastion","Breaker","Skirmisher"),("mixed","strength","stamina","unspent")):
        record("pack",f"{count}/{scale}",level,spec,alloc,"pack",pack_count=count,pack_scale=scale)
    return rows
def summarize(rows):
    for bucket in ("early_slash","breaker","skirmisher_cadence","pack"):
        for cand in sorted({r["candidate"] for r in rows if r["sweep"]==bucket}):
            found=[r for r in rows if r["sweep"]==bucket and r["candidate"]==cand]
            mixed=[r for r in found if r["allocation"]=="mixed"]
            clear=sum(r["result"]=="kill" for r in found)
            eighty=[(r["spec"],r["seconds"],r["result"]) for r in mixed if r["level"]==80]
            print(bucket,cand,len(found),clear,round(statistics.median(r["ratio"] for r in mixed),3),eighty)
class Tests(unittest.TestCase):
    def test_reference(self):
        self.assertEqual(simulate(80,"Bastion","mixed","solo")["seconds"],18.)
        self.assertEqual(simulate(80,"Breaker","mixed","solo")["seconds"],21.)
        self.assertEqual(simulate(80,"Skirmisher","mixed","solo")["seconds"],15.75)
    def test_pack_direction(self):
        r=simulate(80,"Bastion","mixed","pack",pack_scale=.5,pack_count=2)
        self.assertEqual(r["result"],"kill")
    def test_early(self):
        self.assertLess(simulate(1,"Core","mixed","solo",early=1.5)["seconds"],simulate(1,"Core","mixed","solo")["seconds"])
def combined():
    for spec,levels in (("Core",range(1,10)),("Bastion",range(10,81)),("Breaker",range(10,81)),("Skirmisher",range(10,81))):
        for label in ("baseline","candidate"):
            options={} if label=="baseline" else {"early":1.75,"breaker_reduction":5,"setup_min_seconds":12,"skirmisher_cadence":.85}
            for level,alloc,profile in itertools.product(levels,ALLOCATIONS,("solo","caster")):
                yield {"sweep":"combined","candidate":label,**simulate(level,spec,alloc,profile,**options)}

if __name__=="__main__":
    rows=sweep()
    with open("tuning-results.csv","w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
    print("cases",len(rows));summarize(rows)
    holdout=list(combined())
    with open("tuning-combined.csv","w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=holdout[0]);w.writeheader();w.writerows(holdout)
    for spec,label in itertools.product(("Core","Bastion","Breaker","Skirmisher"),("baseline","candidate")):
        sub=[r for r in holdout if r["spec"]==spec and r["candidate"]==label]
        mixed=[r for r in sub if r["profile"]=="solo" and r["allocation"]=="mixed"]
        print("combined",spec,label,len(sub),sum(r["result"]=="kill" for r in sub),round(statistics.median(r["ratio"] for r in mixed),3),max(r["ratio"] for r in mixed),mixed[-1]["seconds"])
