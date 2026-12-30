"""Paired Penitent hard-party and Mage/early-pack watchlist replay, offline only."""
import argparse
import json
import statistics
import unittest
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from itertools import product

from extreme_build_calibration import BUILDS, case as group_case
from solo_stress_calibration import case as solo_case

MAGES=("Emberwright","Frostbinder","Arcanist")
EARLY=("Binder","Bonecaller","Ironhide","Mortuary","Plaguewright")


def jobs():
    for build,seed in product(BUILDS,range(4)):
        yield "group",("Penitent",80,build,seed,"hard")
    for path,level,build,profile in product(MAGES,(10,20,40,60,80),BUILDS,
                                           ("chain","rest10","pack2","pack3")):
        yield "solo",(path,level,build,0,profile)
    for path,level,build,seed,profile in product(EARLY,(10,20),BUILDS,range(2),
                                                ("pack2","pack3")):
        yield "solo",(path,level,build,seed,profile)


def run(job):
    family,args=job
    return family,args,(group_case if family=="group" else solo_case)(args)


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--workers",type=int,default=4)
    p.add_argument("--output")
    a=p.parse_args()
    with ProcessPoolExecutor(max_workers=a.workers) as pool:
        rows=list(pool.map(run,jobs(),chunksize=4))
    group=[r for f,_,r in rows if f=="group"]
    print("Penitent hard:",len(group),"clears",sum(r["clear"] for r in group),
          "tank deaths",sum(r["tank_deaths"] for r in group),
          "median damage",statistics.median(r["damage"] for r in group))
    print("Solo failures:",dict(sorted(Counter((r["path"],r["profile"])
        for f,_,r in rows if f=="solo" and r["result"]!="kill").items())))
    if a.output:
        with open(a.output,"w") as f:json.dump(rows,f)


class Tests(unittest.TestCase):
    def test_probe_coverage(self):
        work=list(jobs())
        self.assertEqual(len(work),832)
        self.assertEqual(len(set(work)),len(work))

    def test_penitent_hard_seed_panel(self):
        results=[group_case(j) for f,j in jobs() if f=="group"]
        self.assertEqual(sum(r["clear"] for r in results),len(results))
        self.assertLess(sum(r["tank_deaths"] for r in results),17)
        # Damage remains substantial; do not turn the DPS path into a pure healer.
        self.assertGreater(statistics.median(r["damage"] for r in results),1000)
        self.assertTrue(all(r["damage"]>0 for r in results))

    def test_recommended_pack_and_chain(self):
        for path in MAGES:
            with self.subTest(path=path):
                self.assertEqual(solo_case((path,80,"recommended",0,"chain"))["result"],"kill")
        for seed in range(2):
            self.assertEqual(solo_case(("Ironhide",10,"recommended",seed,"pack2"))["result"],"kill")
            self.assertEqual(solo_case(("Plaguewright",10,"recommended",seed,"pack2"))["result"],"kill")


if __name__=="__main__":main()
