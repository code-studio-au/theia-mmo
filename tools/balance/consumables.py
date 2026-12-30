"""Finite, level-gated consumable balance fixture; not runtime item authority."""
from collections import Counter
from mage_sim import targets, maxmana, roundhalf

GATES=(1,10,20,40,60,80)
MODES=("none","potions","recovery","meal","full")
# Per character, per expedition, not replenished between waves.
SUPPLY={"health_potion":3,"mana_potion":3,"food":5,"drink":5,"meal":1,"tonic":1}

class Consumables:
    def __init__(self,level,actors,mode,potion_stock=3,mana_users=None):
        if not isinstance(potion_stock,int) or not 0<=potion_stock<=100:raise ValueError("invalid potion stock")
        if mode not in MODES:raise ValueError("invalid consumable mode")
        self.mode=mode;self.level=level;self.gate=max(g for g in GATES if g<=level)
        self.actors=sorted(actors);self.stock={a:Counter() for a in self.actors}
        for a in self.actors:
            for name,n in SUPPLY.items():
                if (a=="tank" if mana_users is None else a not in mana_users) and name in ("mana_potion","drink"):continue
                if mode=="none" or (name=="tonic" and level<20):continue
                if mode=="potions" and name not in ("health_potion","mana_potion"):continue
                if mode=="recovery" and name in ("meal","tonic"):continue
                if mode=="meal" and name=="tonic":continue
                self.stock[a][name]=potion_stock if name in ("health_potion","mana_potion") else n
        self.initial={a:c.copy() for a,c in self.stock.items()}
        self.ready={};self.channels={};self.buffs={};self.used=Counter();self.actual=Counter()
        self.wasted=Counter()
        if mode in ("meal","full"):
            for a in self.actors:
                for name,duration,bonus in (("meal",1200,.02),("tonic",600,.03)):
                    if not self.consume(a,name):continue
                    self.buffs[a,name]=(duration*4,bonus)

    def consume(self,a,name):
        if self.stock[a][name]<=0:return False
        self.stock[a][name]-=1;self.used[name]+=1
        return True

    def output_bonus(self,a,t):
        return sum(v for (owner,_),(end,v) in self.buffs.items() if owner==a and t<end)

    def amount(self,name):
        # Rank-gate absolute amounts: gear/buff max-pool swaps cannot increase them.
        if name=="health_potion":return roundhalf(.25*targets(self.gate)[0])
        if name=="mana_potion":return roundhalf(.30*maxmana(self.gate))
        if name=="food":return .02*targets(self.gate)[0]
        if name=="drink":return .02*maxmana(self.gate)
        raise ValueError("not a recovery item")

    def potion(self,t,a,h,hmax,m=None,mmax=None):
        if self.mode=="none" or h<=0 or t<self.ready.get(a,0):return 0.,0.
        # Shared potion family cooldown, one activation. HP priority in emergencies.
        options=[]
        if h/hmax<=.45:options.append("health_potion")
        if m is not None and m/mmax<=.25:options.append("mana_potion")
        for name in options:
            if not self.consume(a,name):continue
            self.ready[a]=t+90*4
            potential=self.amount(name)
            actual=min(potential,hmax-h if name=="health_potion" else mmax-m)
            self.actual[name]+=actual;self.wasted[name]+=potential-actual
            return (actual,0.) if name=="health_potion" else (0.,actual)
        return 0.,0.

    def begin_rest(self,t,a,h,hmax,m=None,mmax=None):
        if h<=0:return
        for name,missing in (("food",1-h/hmax),("drink",1-m/mmax if m is not None else 0)):
            if missing>=.15 and (a,name) not in self.channels and self.consume(a,name):
                self.channels[a,name]=(t,t+20*4)

    def interrupt(self,a):
        for key in list(self.channels):
            if key[0]==a:self.channels.pop(key)

    def end_rest(self):
        self.channels.clear()

    def recover(self,t,a,h,hmax,m=None,mmax=None):
        if h<=0:self.interrupt(a);return 0.,0.
        recovered=[]
        for name,missing in (("food",hmax-h),("drink",mmax-m if m is not None else 0)):
            start,end=self.channels.get((a,name),(t,t))
            if start<t<=end and (t-start)%4==0:
                potential=self.amount(name)
                actual=min(missing,potential);self.actual[name]+=actual;self.wasted[name]+=potential-actual
                recovered.append(actual)
            else:recovered.append(0.)
            if t>=end:self.channels.pop((a,name),None)
        return tuple(recovered)

    def report(self):
        for a in self.actors:
            assert all(n>=0 for n in self.stock[a].values())
        totals=Counter()
        for a in self.actors:totals.update(self.initial[a]-self.stock[a])
        assert totals==self.used
        return dict(mode=self.mode,items_used=dict(self.used),effective_recovery={k:round(v,2) for k,v in self.actual.items()},wasted_recovery={k:round(v,2) for k,v in self.wasted.items()})
