from collections import Counter

from util import get_report_meta_data, get_data_from_one_log

log_ids = [
    "cTmh4y8pdJzrnB6k", # latest
    #"jxgnbWT2NQRdZhfC",
    #"LwydAZkj3t1YrmcF",
]

result = {}

for idx, log_id in enumerate(log_ids):
    print("Currently at log {}/{}.".format(idx + 1, len(log_ids)))

    try:
        # get meta data
        meta_data, fight_ids, players_per_pull, character_data = get_report_meta_data(log_id, [3181])

        result[meta_data[fight_ids[0]]["date"]] = {}

        for f_idx, fight_id in enumerate(fight_ids):
            print("Currently at fight {}/{}.".format(f_idx + 1, len(fight_ids)))

            try:
                fight_result = []

                query = """query($code:String) {{
                    reportData{{
                        report(code:$code){{
                            events(fightIDs: {}, dataType: Debuffs, abilityID: 1259861) {{
                                data nextPageTimestamp
                            }} }} }} }}
                    """.format(fight_id)
                debuff_result = get_data_from_one_log(query, code=log_id)

                debuffRemovals = []

                for event in debuff_result["data"]["reportData"]["report"]["events"]["data"]:
                    if event["type"] == "removedebuff":
                        debuffRemovals.append({
                            "timestamp": event["timestamp"] - meta_data[fight_id]["relative_fight_start_ts"],
                            "player": character_data[event["sourceID"]],
                        })

                query = """query($code:String) {{
                    reportData{{
                        report(code:$code){{
                            events(fightIDs: {}, dataType: Resources, hostilityType: Enemies) {{
                                data nextPageTimestamp
                            }} }} }} }}
                    """.format(fight_id)
                resource_result = get_data_from_one_log(query, code=log_id)

                resourceChanges = []

                for event in resource_result["data"]["reportData"]["report"]["events"]["data"]:
                    if event["resourceChange"] == -5:
                        resourceChanges.append({
                            "timestamp": event["timestamp"] - meta_data[fight_id]["relative_fight_start_ts"],
                            "player": "Aleria Windrunner",
                        })

                # merge
                fight_result += debuffRemovals
                fight_result += resourceChanges

                if fight_result:
                    fight_result = sorted(fight_result, key=lambda d: d['timestamp'])

                    result[meta_data[fight_id]["date"]][fight_id] = fight_result

            except Exception as e:
                print("Exception on Log number {} and fight {}: {}".format(idx + 1, fight_id, e))
                print("Url: https://www.warcraftlogs.com/reports/{}".format(log_id))
                print("Continuing with next fight...")

    except Exception as e:
        print("Exception on Log number {}: {}".format(idx + 1, e))
        print("Url: https://www.warcraftlogs.com/reports/{}".format(log_id))
        print("Continuing with next log...")

# Analysis
successful_arrows = []
failed_first_arrows = []
failed_second_arrows = []
failed_pairs = []

# this assumes there are always 2 players targeted per arrow
for day in result:
    for fight in result[day]:
        fight_data = result[day][fight]
        number_of_missed_arrows = 0
        i = 0

        while i < (24 - number_of_missed_arrows) and i+2 < len(fight_data):
            if fight_data[i]["player"] != "Aleria Windrunner" and fight_data[i+1]["player"] != "Aleria Windrunner" and fight_data[i+2]["player"] != "Aleria Windrunner":
                player_a = fight_data[i]["player"]
                player_b = fight_data[i+1]["player"]

                failed_first_arrows.append(player_a)
                failed_second_arrows.append(player_b)

                failed_pairs.append(sorted([player_a, player_b]))

                i += 2
                number_of_missed_arrows += 1
            else:
                # sanity check for some buggy log
                if fight_data[i+2]["timestamp"] - fight_data[i]["timestamp"] > 1000 and (fight_data[i]["player"] == "Aleria Windrunner" or fight_data[i+1]["player"] == "Aleria Windrunner"):
                    if fight_data[i]["player"] != "Aleria Windrunner":
                        successful_arrows.append(fight_data[i]["player"])
                    if fight_data[i+1]["player"] != "Aleria Windrunner":
                        successful_arrows.append(fight_data[i+1]["player"])

                    i += 2
                    number_of_missed_arrows += 1
                else:
                    if fight_data[i]["player"] != "Aleria Windrunner":
                        successful_arrows.append(fight_data[i]["player"])
                    if fight_data[i+1]["player"] != "Aleria Windrunner":
                        successful_arrows.append(fight_data[i+1]["player"])
                    if fight_data[i+2]["player"] != "Aleria Windrunner":
                        successful_arrows.append(fight_data[i+2]["player"])

                    i += 3


failed_arrows = failed_first_arrows + failed_second_arrows
failed_first_arrow_counter = Counter(failed_first_arrows)
failed_counter = Counter(failed_arrows)
successful_counter = Counter(successful_arrows)
# failed_pairs_counter = Counter(failed_pairs)


print("Failed arrows:")

for key in failed_counter.keys():
    print("{}: {} ({} as first target) out of {} ({}%)".format(
        key,
        failed_counter[key],
        failed_first_arrow_counter[key] if key in failed_first_arrow_counter.keys() else 0,
        failed_counter[key] + successful_counter[key],
        round(failed_counter[key]*100/(failed_counter[key] + successful_counter[key]), 2)))

print("---")

print()

