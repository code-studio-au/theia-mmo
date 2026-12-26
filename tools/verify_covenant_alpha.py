"""Cross-check a final Covenant export against Story and local playthroughs.

Pass --realm DRAFT --story STORY_CHECKOUT --report FILE. To verify server
receipts as well, add --runs DIR containing the homelands, mandatory and
catalogues output directories from qualify_covenant_quests.py.
"""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
from urllib.parse import unquote

if __package__:
    from .covenant_playtest_evidence import indexed, objectives, require
else:
    from covenant_playtest_evidence import indexed, objectives, require

HOMELANDS = {"human": "Human", "dwarf": "Dwarven", "aelari": "Aelari", "korrath": "Korrath"}


def load(path):
    return json.loads(path.read_bytes())


def normal(text):
    return re.sub("[^a-z0-9]", "", text.casefold())


def register(path):
    """Read the quest tables, preserving distinct references even for similar titles."""
    entries = {}
    fields = None
    for line in path.read_text(encoding="utf-8").splitlines():
        cells = [x.strip() for x in line.split("|")[1:-1]]
        if cells[:2] == ["Quest", "Type"]:
            # Dominion registers include a hub before the two contact columns.
            fields = [i for i, label in enumerate(cells) if label.startswith(("Offer", "Turn-in"))]
            continue
        if len(cells) < 4 or cells[1] not in ("Main", "Optional"):
            continue
        ref, title = cells[0].split(" ", 1)
        require(ref not in entries, f"Duplicate {ref} in {path.name}")
        require(fields and len(fields) == 2 and all(normal(cells[i]) for i in fields),
                f"Missing endpoint for {ref}")
        entries[ref] = (re.sub(r" \(level \d+(?:, optional)?\)$", "", title),
                        cells[1], cells[fields[0]], cells[fields[1]])
    return entries


def beta_inventory(root, human):
    """Count planning references only. None of these counts imply playable levels 21–40."""
    files = sorted((root / "Characters").glob("*_1_20_Zone_NPC_Register.md"))
    sizes = {p.name.split("_")[0]: len(register(p)) for p in files}
    require(len(sizes) == 8 and sum(sizes.values()) == 369, "Reassess Beta homeland scope")
    # Q091 ends the Human level 35–40 band. The race-specific Q035 gate
    # is checked separately and is not an ordinary dependency edge.
    refs = set()
    edges = 0
    for num in range(1, 92):
        ref = f"Q{num:03}"
        needs = human[ref]["eligibility"]["prerequisite_quest_refs"]
        require(set(needs) <= refs, f"Missing or forward Human prerequisite at {ref}")
        edges += len(needs)
        refs.add(ref)
    return dict(homeland_quests=sizes, endpoint_slots=2 * sum(sizes.values()),
                human_numbered_references=len(refs), ordinary_prerequisites=edges)


def verify_route(route, rows, bindings, quests, contacts, thresholds):
    ids = {bindings[ref]["id"]: ref for ref in rows}
    order, main = route["order"], route["main"]
    require(len(ids) == len(rows) == len(order) and ids.keys() == set(order), "Homeland inventory mismatch")
    require(main == [key for key in order if rows[ids[key]][1] == "Main"], "Wrong mandatory itinerary")
    done = set()
    for key in order:
        ref = ids[key]
        title, _, giver, end = rows[ref]
        q = quests[key]
        require(normal(q["title"]) == normal(title), f"{ref} title mismatch")
        for field, expected in (("giver", giver), ("turn_in", end)):
            # In K2-05 Urodan sends the instruction via Tarek Oss.
            speaker = "Tarek Oss" if ref == "K2-05" and expected == "Urodan via Tarek Oss" else expected
            actual = contacts[q[field]]["name"]
            require(bool(normal(speaker)) and normal(actual).startswith(normal(speaker))
                    or (speaker, actual) in {("Aldren", "King Aldren"), ("Haldrek", "Thane Haldrek")},
                    f"{ref} {field} expects {expected}, got {actual}")
        require(set(q["prerequisites"]) <= done, f"{ref} depends on a later or foreign quest")
        if key in main:
            require(set(q["prerequisites"]) <= set(main), f"Optional quest gates {ref}")
        done.add(key)
    budget = sum(quests[key]["experience"] for key in main)
    require(budget == thresholds[-1] and len(thresholds) == 20, "Required quests miss level 20")
    return dict(required=len(main), optional=len(order)-len(main), finale=ids[main[-1]],
                required_quest_xp=budget, endpoint_roles=2*len(rows))


def verify_dialogue(quests, contacts, placements):
    require(contacts.keys() == placements.keys(), "Speakers and exported placements differ")
    choices = {}
    for key, c in contacts.items():
        nodes = indexed(c["nodes"], "id")
        greeting = nodes[c["start"]]
        require(bool(greeting["text"].strip()), f"Missing greeting at {key}")
        choices[key] = indexed(greeting["choices"], "id")
        for choice in choices[key].values():
            require(choice["label"].strip() and nodes[choice["next"]]["text"].strip(),
                    f"Empty choice or reply at {key}")
    count = 0
    for q in quests:
        for obj in objectives(q):
            if obj["kind"] != "npc_interaction":
                continue
            action = choices[obj["npc"]][obj["interaction"]]
            require(action.get("requires_objective") == obj["id"], f"Wrong dialogue gate for {obj['id']}")
            count += 1
    return count


def verify_witnesses(case, practice, payment):
    """The optional interview is independent of the evidence used to pursue Cassian."""
    case_actor = "theia.people.witness"
    practice_actor = "theia.covenant.hal"
    for quest, expected in ((case, case_actor), (practice, practice_actor)):
        witnesses = [o["npc"] for o in objectives(quest)
                     if o.get("npc") in (case_actor, practice_actor)]
        require(witnesses == [expected], f"Wrong witness in {quest['id']}")
    require(payment["prerequisites"] == [case["id"]] and not practice["prerequisites"],
            "Practice interview must remain independent of the case")


def verify_story(story, links, quests, contacts, placements):
    root = story / "Theia"
    campaign = root / "Campaigns"
    source = campaign / "Human_1_80_Current_Quest_Authoring_Manifest.json"
    human = indexed(load(source)["quests"], "campaign_reference")
    refs = [f"Q{i:03}" for i in range(1, 37)]
    actors = set()
    count = 0
    for ref in refs:
        entry, b = human[ref], links[ref]
        q = quests[b["id"]]
        require(q["title"] == entry["title"], f"Changed Human title for {ref}")
        if entry["runtime_id"]:
            require(entry["runtime_id"] == q["id"], f"Changed runtime ID for {ref}")
        gate = entry["eligibility"]
        require(q["prerequisites"] == [links[r]["id"] for r in gate["prerequisite_quest_refs"]],
                f"Wrong prerequisites for {ref}")
        actions = [a["source"] for a in b["source_actions"]]
        if ref == "Q035":
            actions.insert(0, b["delivery"]["source"])
        require(actions == [o["objective_id"] for o in objectives(entry)], f"Unmapped story action in {ref}")
        count += len(actions)
        # Q014 combines two actions in its last stage. Q015 and Q034 each
        # expand one editorial decision into two alternative objectives.
        expected = [(s["id"], o["id"]) for s in q["stages"] for o in s["objectives"]]
        mapped = [(a["stage"], oid) for a in b["source_actions"] for oid in a["objectives"]]
        require(all(a["objectives"] for a in b["source_actions"]) and mapped == expected,
                f"Runtime stage order or objective coverage differs for {ref}")
        actors.update((q["giver"], q["turn_in"]))
        actors.update(o["npc"] for o in objectives(q) if "npc" in o)
    verify_witnesses(*(quests[links[key]["id"]] for key in ("Q022", "Q025", "Q027")))
    summons, briefing = (quests[links[key]["id"]] for key in ("Q035", "Q036"))
    finales = human["Q035"]["eligibility"]["race_finales"]
    require(summons["race_finales"] == finales and set(finales) == HOMELANDS.keys(),
            "Q035 differs from the Story race map")
    require(links["Q035"]["delivery"]["contacts"] == {k: quests[v]["turn_in"] for k, v in finales.items()},
            "Wrong local summons bearer")
    require(summons["description"] in (campaign / "Human_20_30_NPC_Dialogue_Scripts.md").read_text(encoding="utf-8"),
            "Corven's letter differs from Story")
    require(summons["turn_in"] == "theia.people.amabel" and
            briefing["giver"] == briefing["turn_in"] == "theia.people.corven" and
            briefing["prerequisites"] == [summons["id"]] and not briefing.get("race_finales"),
            "Shared Tidehold handoff differs")
    # The original table predates the separate practice speaker. The correction
    # above it records his position separately from the 17 planning profiles.
    location_file = root / "Characters/Human_Alpha_NPC_Reconciliation_2026-12-18.md"
    positions = {}
    cards = set()
    for line in location_file.read_text(encoding="utf-8").splitlines():
        cells = [x.strip() for x in line.split("|")[1:-1]]
        if len(cells) >= 4 and cells[1].strip("`").startswith("theia."):
            positions[cells[1].strip("`")] = list(map(float, cells[3].split(",")))
            if match := re.search(r"\[Card\]\(([^)]+)\)", line):
                card = location_file.parent / unquote(match[1])
                require(card.is_file() and card.stat().st_size, f"Missing profile for {cells[0]}")
                cards.add(card)
    require(len(cards) == 17, "Expected fifteen planning profiles and two Tidehold profiles")
    require(len(positions) == 43 and actors == positions.keys() | {"theia.covenant.hal"},
            "Unexpected Alpha actor inventory")
    require(placements["theia.covenant.hal"]["feet"][::2] == [10325, 9754],
            "Halden moved from the petition writer's post")
    for key, xz in positions.items():
        require(placements[key]["feet"][::2] == xz, f"Placement changed for {key}")
    summary = dict(manifest_sha256=sha256(source.read_bytes()).hexdigest(), quests=len(refs),
                   authoring_actions=count, contacts=len(actors), registered_positions=len(positions),
                   planning_profiles=len(cards),
                   practice_contact=contacts["theia.covenant.hal"]["name"])
    return summary, beta_inventory(root, human)


def verify(realm, story):
    world = realm / "playtest/world"
    gameplay = world / "gameplay"
    manifest = load(gameplay / "gameplay.manifest.json")
    path = gameplay / manifest["quest"]
    catalogue = load(path)
    quests = indexed(catalogue["quests"], "id")
    contacts = indexed(load(gameplay / manifest["dialogue"])["contacts"], "npc")
    placements = indexed(load(world / "authored.world.json")["contacts"], "npc")
    thresholds = load(gameplay / manifest["progression"])["level_thresholds"]
    plan = load(realm / "campaign-bindings.json")
    links = plan["campaign"]
    campaign = {b["id"] for b in links.values()}
    local = set(plan["local"])
    visits = set()
    if catalogue["schema"] >= 7:
        order = ["theia.ashen.watch", "theia.ashen.quarry"]
        require(set(plan["expeditions"]) == {"orc", "halfling", "vaelari", "vorrath"} and
                all(route["order"] == order for route in plan["expeditions"].values()),
                "Wrong Dominion itinerary")
        visits = set(order)
        require({q["id"] for q in quests.values() if "alliance" in q} == visits
                and all(quests[key]["alliance"] == "dominion" and quests[key]["experience"] == 0 and
                        quests[key]["prerequisites"] == order[:i] for i, key in enumerate(order)),
                "Ashen Reach admission or progression differs")
        require(not any(visits.intersection(quests[key]["prerequisites"]) for key in campaign | local),
                "Covenant quest depends on a Dominion expedition")
    require(len(campaign) == len(links) == 150 and len(local) == len(plan["local"]) == 42 and
            campaign.isdisjoint(local) and visits.isdisjoint(campaign | local)
            and campaign | local | visits == quests.keys(), "Campaign, local or expedition overlap or gap")
    routes = {}
    for race, name in HOMELANDS.items():
        rows = register(story / f"Theia/Characters/{name}_1_20_Zone_NPC_Register.md")
        route = plan["homelands"][race]
        routes[race] = verify_route(route, rows, links, quests, contacts, thresholds)
        require(route["shared"] == [links["Q035"]["id"], links["Q036"]["id"]] and
                route["main"][-1] == quests[links["Q035"]["id"]]["race_finales"][race],
                f"Wrong {race} transition")
    human, beta = verify_story(story, links, quests, contacts, placements)
    report = dict(manifest_sha256=sha256((gameplay / "gameplay.manifest.json").read_bytes()).hexdigest(),
                  quest_sha256=sha256(path.read_bytes()).hexdigest(), catalogue_revision=catalogue["revision"],
                  campaign=len(campaign), local=len(local), speakers=len(contacts), routes=routes,
                  dialogue_objectives=verify_dialogue((quests[k] for k in campaign), contacts, placements),
                  expedition_quests=len(visits),
                  expedition_dialogue=verify_dialogue((quests[k] for k in visits), contacts, placements),
                  human=human, beta_planning=beta)
    return report, catalogue, plan


def kill_receipts(lines, kill_xp, epochs):
    """Recover the kill XP between turn-ins and reject re-used simulations."""
    runs = set()
    awards = []
    xp = 0
    for line in lines:
        if "KillEvent {" in line:
            event = re.search(r'WorldEpoch\((\d+)\).*creature: ContentId\("([^"]+)"\)', line)
            require(event and event[2] in kill_xp, "Unknown kill receipt")
            runs.add(event[1])
            xp += kill_xp[event[2]]
        if line.startswith("PASS "):
            awards.append(xp)
            xp = 0
    require(len(runs) == 1 and runs.isdisjoint(epochs) and xp == 0, "Missing or duplicated run")
    epochs.update(runs)
    return awards


def verify_dialogue_receipts(lines, interactions):
    """Local errands can reuse a line. Match the number of uses, not just the set."""
    logged = []
    for line in lines:
        if line.startswith("  dialogue "):
            match = re.fullmatch(r'  dialogue "([^"]+)"', line)
            require(match, "Malformed dialogue receipt")
            logged.append(match[1])
    require(Counter(logged) == Counter(interactions), "Dialogue log differs from the saved objectives")
    return dict(actions=len(logged), distinct=len(set(logged)))


def verify_run(folder, catalogue, ids, race, grants, digest, progression, epochs):
    rows = load(folder / "results.json")
    snapshot = load(folder / "snapshot.json")
    journal = json.loads(bytes(snapshot["journal"]))
    saved = indexed(journal["quests"], "quest")
    require(journal["schema"] == 1 and journal["catalog"] == catalogue["id"]
            and journal["catalog_revision"] == catalogue["revision"],
            f"Wrong catalogue in {folder}")
    require(set(ids) == saved.keys() == indexed(rows, "id").keys(), f"Wrong completion set in {folder}")
    quests = indexed(catalogue["quests"], "id")
    lines = (folder / "play.log").read_text(encoding="utf-8").splitlines()
    reload = (folder / "reload.log").read_text(encoding="utf-8").splitlines()
    fingerprint = "Quest file [" + ", ".join(f"{n:02x}" for n in bytes.fromhex(digest)) + "]"
    require(fingerprint in lines and fingerprint in reload, f"Build changed during {folder}")
    require(lines[0] == reload[0] and lines[0].endswith("collision_verified=true")
            and not any(re.search(r"(^\s*FAIL|panicked|Error:)", line) for line in lines + reload),
            f"World load or simulation failure in {folder}")
    cap = progression["level_thresholds"][-1]
    kill_xp = {r["creature"]: r["experience"] for r in progression["kill_rewards"]}
    awards = kill_receipts(lines, kill_xp, epochs)
    kills = sum("KillEvent {" in line for line in lines)
    respawns = sum(line.startswith("Died fighting ") and ", respawned at " in line for line in lines)
    require(any(line.startswith("Equipped Some(") for line in lines), f"Equipment missing in {folder}")
    require(any(re.fullmatch(fr"Finished {kills} kills, {respawns} deaths, {cap} XP, \d+ ticks, "
                             fr"{len(rows)} completions", line) for line in lines),
            f"Missing combat or respawn receipts in {folder}")
    done = set()
    choices = set()
    revision = previous_xp = 0
    accepts, receipts, interactions = [], [], []
    for row, gained in zip(rows, awards, strict=True):
        key = row["id"]
        q, state = quests[key], saved[key]
        require(set(q["prerequisites"]) <= done, f"Premature completion of {key}")
        npc = q["giver"]
        if "race_finales" in q:
            require(q["race_finales"][race] in done, f"Missing {race} finale")
            npc = quests[q["race_finales"][race]]["turn_in"]
        # Local errands can be held concurrently and turned in out of offer order.
        accepts.append(f"Accept {q['title']} at {npc}")
        receipts.extend([f"TurnIn {q['title']} at {q['turn_in']}",
                         f"PASS {q['title']} (+{row['xp']} XP +{row['tokens']} tokens), {row['total_xp']} XP"])
        # Kill XP may have accrued since the preceding turn-in. The server
        # truncates the last award at the development cap, then grants zero.
        before = row["total_xp"] - row["xp"]
        require(min(previous_xp + gained, cap) == before and row["xp"] == min(q["experience"], cap - before),
                f"Invalid capped award for {key}")
        previous_xp = row["total_xp"]
        require(row["status"] == "Completed" and state["status"] == "completed" and row["title"] == q["title"] and
                row["stages"] == len(q["stages"]) and row["objectives"] == len(objectives(q)) and
                state["definition_version"] == q["version"] and state["stage"] == q["stages"][-1]["id"] and
                row["tokens"] == grants.get(key, 0) and
                row["journal_revision"] > revision, f"Wrong state or reward receipt for {key}")
        revision = row["journal_revision"]
        counts = indexed(state["objectives"], "objective")
        require(counts.keys() == {o["id"] for o in objectives(q)}, f"Wrong saved objectives for {key}")
        for stage in q["stages"]:
            goals = stage["objectives"]
            required = stage["completion"].get("count", len(goals))
            completed = [o for o in goals if counts[o["id"]]["count"] == o.get("required", 1)]
            require(len(completed) == required, f"Wrong saved objective count for {stage['id']}")
            for o in completed:
                if o["kind"] == "npc_interaction":
                    interactions.append(o["interaction"])
                if ".option-" in o["id"]:
                    choices.add(o["id"])
        done.add(key)
    require(sorted(line for line in lines if line.startswith("Accept ")) == sorted(accepts) and
            [line for line in lines if line.startswith(("TurnIn ", "PASS "))] == receipts,
            f"Wrong contact or reward receipt in {folder}")
    require(snapshot["revision"] == revision and rows[-1]["total_xp"] == snapshot["xp"] == cap,
            f"Wrong final XP or journal revision for {folder}")
    require(reload[-1] == f"Database restart verified {len(done)} completed {cap} XP, "
            f"bag revision {snapshot['bag']['revision']}, journal revision {revision}",
            f"Missing matching reload for {folder}")
    return dict(completed=len(done), xp=cap, journal_revision=revision, reload_verified=True,
                equipped=True, kills=kills, respawns=respawns,
                dialogue=verify_dialogue_receipts(lines, interactions),
                retries=sum(line.startswith("Incorrect response left ") for line in lines),
                saved_choices=len(choices)), choices


def verify_runs(root, realm, report, catalogue, plan):
    gameplay = realm / "playtest/world/gameplay"
    rewards = load(gameplay / "quest_item_rewards.json")["rewards"]
    grants = {r["quest"]: sum(g["count"] for g in r["grants"] if g["item"] == "theia.dev.training-token")
              for r in rewards}
    progression = load(gameplay / "progression.json")
    epochs = set()
    checks = {}
    digest = report["quest_sha256"]
    for folder, field in (("homelands", "order"), ("mandatory", "main")):
        for race, route in plan["homelands"].items():
            ids = route[field] + route["shared"]
            checks[f"{folder}/{race}"], _ = verify_run(root/folder/race, catalogue, ids, race, grants, digest,
                                                        progression, epochs)
    required = [plan["campaign"][ref]["id"] for ref in plan["main"]]
    ids = [q["id"] for q in catalogue["quests"] if q.get("alliance") != "dominion"]
    selected = set()
    for mode in ("main", "all", "alternate"):
        checks[mode], choices = verify_run(root/"catalogues"/mode, catalogue, required if mode == "main" else ids,
                                           "human", grants, digest, progression, epochs)
        if mode != "main":
            selected.update(choices)
    expected = {o["id"] for q in catalogue["quests"] for o in objectives(q) if ".option-" in o["id"]}
    require(selected == expected, "Some decisions were never saved")
    return checks


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--realm", required=True, type=Path)
    parser.add_argument("--story", required=True, type=Path)
    parser.add_argument("--report", required=True, type=Path)
    parser.add_argument("--runs", type=Path)
    args = parser.parse_args()
    report, catalogue, plan = verify(args.realm, args.story)
    if args.runs:
        report["runs"] = verify_runs(args.runs, args.realm, report, catalogue, plan)
    args.report.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
