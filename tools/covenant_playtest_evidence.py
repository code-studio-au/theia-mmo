"""Export reviewed Seven Roads quest and restart checks for the website (P3-11).

Run with a released gameplay/quest.json, two or more fresh-character capture
directories and --output FILE. The neighbouring progression.json and
quest_item_rewards.json supply the XP and fixed reward definitions.

These legacy logs do not embed a build fingerprint. Pin the reviewed build and
quest file here, then verify each capture against the definitions, receipts,
saved journal and restart log. This is a consistency check on trusted local
artifacts. No private records or campaign acceptance scores go to the website.
"""
import argparse
from collections import Counter
from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path
import re


@dataclass(frozen=True)
class Capture:
    tested: str
    revision: str
    client: str
    realm: str
    digest: str
    world: str = 'theia.zone.covenant-roads'
    world_revision: int = 1


R9 = Capture('2026-12-17', 'd0849688', '0.1.0.16', 'R9',
             'a5077284ac3d5fb1b11863da1aa71b3777d706530e991bb4fae2cabab27f192f')


def require(ok, message):
    if not ok:
        raise ValueError(message)


def indexed(rows, key):
    index = {row[key]: row for row in rows}
    require(len(index) == len(rows), f'Duplicate {key}')
    return index


def objectives(quest):
    return [o for stage in quest['stages'] for o in stage['objectives']]


def check_journal(snapshot, catalogue, quests):
    journal = json.loads(bytes(snapshot['journal']))
    require(journal['schema'] == 1 and journal['catalog'] == catalogue['id']
            and journal['catalog_revision'] == catalogue['revision'], 'Wrong journal catalogue')
    saved = indexed(journal['quests'], 'quest')
    require(saved.keys() == quests.keys(), 'Saved quest IDs differ')
    for key, q in quests.items():
        row = saved[key]
        require(row['status'] == 'completed' and row['definition_version'] == q['version']
                and row['stage'] == q['stages'][-1]['id'], 'Incomplete or outdated saved quest')
        actual = indexed(row['objectives'], 'objective')
        expected = indexed(objectives(q), 'id')
        require(actual.keys() == expected.keys() and all(
            type(actual[k]['count']) is int and actual[k]['count'] == obj.get('required', 1)
            for k, obj in expected.items()), 'Saved objective progress differs')


def check_run(root, catalogue, quests, tokens, kill_xp, capture):
    results = json.loads((root / 'results.json').read_bytes())
    snapshot = json.loads((root / 'snapshot.json').read_bytes())
    log = (root / 'play.log').read_text(encoding='utf-8').splitlines()
    reload = (root / 'reload.log').read_text(encoding='utf-8').splitlines()
    header = (f'world_package content_id={capture.world} revision={capture.world_revision} '
              'collision_verified=true')
    require(log and reload and log[0] == reload[0] == header, 'World check missing or mismatched')
    require(not any(re.search(r'(^\s*FAIL|panicked|Error:)', line) for line in log + reload),
            'A run reported a failure')
    require(indexed(results, 'id').keys() == quests.keys(), 'Quest receipts differ from catalogue')
    check_journal(snapshot, catalogue, quests)

    accepts = Counter(line for line in log if line.startswith('Accept '))
    require(accepts == Counter(f"Accept {q['title']} at {q['giver']}" for q in quests.values()),
            'Quest offers differ')
    expected = []
    completed = set()
    revision = 0
    for result in results:
        key = result['id']
        q = quests[key]
        require(completed.issuperset(q['prerequisites']), 'Prerequisite completed out of order')
        require(result['status'] == 'Completed' and result['title'] == q['title']
                and result['stages'] == len(q['stages'])
                and result['objectives'] == len(objectives(q))
                and result['xp'] == q['experience'] and result['tokens'] == tokens.get(key, 0)
                and result['journal_revision'] > revision, 'Quest completion receipt differs')
        revision = result['journal_revision']
        expected.extend([f"TurnIn {q['title']} at {q['turn_in']}",
                         f"PASS {q['title']} (+{result['xp']} XP +{result['tokens']} tokens), "
                         f"{result['total_xp']} XP"])
        completed.add(key)
    require([line for line in log if line.startswith(('TurnIn ', 'PASS '))] == expected,
            'Turn-in or reward log differs')

    # Kill receipts include the fresh simulation epoch. A copy of a run under a
    # second directory cannot establish another restart.
    kills = [line for line in log if line.startswith('Kill ')]
    epochs = set()
    xp = sum(q['experience'] for q in quests.values())
    for n, line in enumerate(kills, 1):
        kill = re.fullmatch(r'Kill (\d+) KillEvent .*WorldEpoch\((\d+)\).*creature: ContentId\("([^"]+)"\) }', line)
        require(kill and int(kill[1]) == n and kill[3] in kill_xp, 'Invalid kill receipt')
        epochs.add(kill[2])
        xp += kill_xp[kill[3]]
    require(len(epochs) == 1, 'Missing or inconsistent simulation epoch')
    require(results[-1]['total_xp'] == snapshot['xp'] == xp and snapshot['revision'] == revision,
            'Final XP or journal revision differs')
    require(re.fullmatch(fr'Finished {len(kills)} kills, \d+ deaths, {xp} XP, \d+ ticks, '
                         fr'{len(quests)} completions', log[-1]), 'Incomplete play log')
    require(reload[-1] == f"Database restart verified {len(quests)} completed {xp} XP, "
            f"bag revision {snapshot['bag']['revision']}, journal revision {revision}",
            'Restart receipt differs from saved state')
    return epochs.pop()


def aggregate(quest_file, runs, capture=R9):
    raw = quest_file.read_bytes()
    require(sha256(raw).hexdigest() == capture.digest, 'Unexpected quest catalogue SHA-256')
    catalogue = json.loads(raw)
    quests = indexed(catalogue['quests'], 'id')
    require(quests and len(runs) >= 2, 'Expected a catalogue and at least two independent runs')
    rewards = json.loads(quest_file.with_name('quest_item_rewards.json').read_bytes())
    progression = json.loads(quest_file.with_name('progression.json').read_bytes())
    require(rewards['quest_catalog'] == catalogue['id'], 'Wrong fixed reward catalogue')
    tokens = {r['quest']: sum(g['count'] for g in r['grants']) for r in rewards['rewards']}
    kill_xp = {r['creature']: r['experience'] for r in progression['kill_rewards']}
    epochs = {check_run(root, catalogue, quests, tokens, kill_xp, capture) for root in runs}
    require(len(epochs) == len(runs), 'Duplicate simulation run')

    def passed(total):
        return {'done': total, 'total': total}

    return {
        'schema': 1, 'tested': capture.tested, 'revision': capture.revision,
        'client': capture.client, 'realm': capture.realm, 'catalogueSha256': capture.digest,
        'quests': passed(len(quests)),
        'objectives': passed(sum(len(objectives(q)) for q in quests.values())),
        'restarts': passed(len(epochs)),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('quest_file', type=Path)
    parser.add_argument('runs', type=Path, nargs='+')
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    try:
        data = aggregate(args.quest_file, args.runs)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(data, indent=2) + '\n', encoding='utf-8')
    except (OSError, ValueError, KeyError, IndexError, TypeError) as exc:
        parser.error(str(exc))


if __name__ == '__main__':
    main()
