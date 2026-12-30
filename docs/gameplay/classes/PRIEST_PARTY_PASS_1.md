# Priest party prototype — pass 1 (30 December 2026)

Provisional Mender healing slice added to the existing Mage/Bastion encounter.
Not runtime authority, final tuning, a complete Priest ability catalogue or a
replacement for the integrated Warrior rotation. Seven healing/support families
are modeled; offensive, cleanse, other specialization, talent and advanced
Mender effects remain outstanding. Positioning/LOS for Priest healing is assumed
eligible; no movement or generic cast pushback, except Repose interruption by
health damage. Fixed mixed reference stats, no Priest allocation sweep yet.

Numerical candidates: 1% maximum Mana per second in combat, 5% direct healing
critical chance at 1.5x, no HoT crits. Actual restoration only contributes
0.5 threat per point distributed by existing threat_sim rules. Overheal and
ward prevention are recorded separately; no ward threat candidate added.
Quarter-second schedule, 1.5s GCD, costs from rank-gate Mana, shared prevention
floor of 20% raw damage across existing Mage and Priest wards. The existing
duo's simplified Bastion fixture and full Mage encounter rotation are retained.

## Reproduce
From tools/balance:

    python -m unittest mage_encounter priest_sim threat_sim -q

    python - <<'PY'
    from mage_encounter import simulate, PATHS
    import itertools
    rows = [simulate(l,p,"mixed",n,s,duo=True,priest=True,spread=spread,seed=seed)
            for l,p,n,s,spread,seed in itertools.product(
                (10,20,40,60,80),PATHS,(3,5),(1,1.5),(False,True),range(3))]
    for scale in (1,1.5):
        a = [r for r in rows if r["scale"] == scale]
        print(scale,sum(r["cleared"] for r in a),len(a),
              min(r["priest_mana_pct"] for r in a),
              max(r["priest_aggro_pct"] for r in a))
    PY

13 focused tests passed locally; 180/180 clears at ordinary scale and 153/180
at 1.5x health and incoming pressure. Minimum ending Priest Mana 55.21% and
0.37% respectively; maximum healer aggro-time 0.46% and 0.84%. At level 80
with mixed Emberwright and clustered five enemies at scale 1, the duo failed;
the trio cleared in 38.5s, tank 86.02% HP, Priest 73.56% Mana, effective
healing 3325.2. These are synthetic results; do not interpret them as dungeon
difficulty targets. Next: sustained fights, full Mender and Sanctuary,
Penitent solo, target range and disruption, complete Bastion integration,
threat stress and numerical tuning.
