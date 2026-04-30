from collections import Counter

from util import get_report_meta_data, get_data_from_one_log


def is_same_hit(timestamp_1, timestamp_2):
    return abs(timestamp_1 - timestamp_2) < 20


log_ids = [
    "BQVRW8yZp7gMHXn6",  # latest
]

single_soak = []

for idx, log_id in enumerate(log_ids):
    print("Currently at log {}/{}.".format(idx + 1, len(log_ids)))

    try:
        # get meta data
        meta_data, fight_ids, players_per_pull, character_data = get_report_meta_data(log_id, [3182])

        for f_idx, fight_id in enumerate(fight_ids):
            print("Currently at fight {}/{}.".format(f_idx + 1, len(fight_ids)))

            try:
                for quill_ability_id in [1242093, 1242094]:
                    query = """query($code:String) {{
                        reportData{{
                            report(code:$code){{
                                events(fightIDs: {}, dataType: DamageTaken, abilityID: {}) {{
                                    data nextPageTimestamp
                                }} }} }} }}
                        """.format(fight_id, quill_ability_id)
                    quill_result = get_data_from_one_log(query, code=log_id)
                    quill_result = quill_result["data"]["reportData"]["report"]["events"]["data"]

                    last_timestamp = 0

                    for q_idx, q in enumerate(quill_result):
                        if (len(quill_result) == 1 or
                                not is_same_hit(q["timestamp"], last_timestamp) and
                                q_idx + 1 < len(quill_result) and not is_same_hit(q["timestamp"], quill_result[q_idx + 1]["timestamp"])):
                            single_soak.append(character_data[q["targetID"]])

                        last_timestamp = q["timestamp"]

            except Exception as e:
                print("Exception on Log number {} and fight {}: {}".format(idx + 1, fight_id, e))
                print("Url: https://www.warcraftlogs.com/reports/{}".format(log_id))
                print("Continuing with next fight...")

    except Exception as e:
        print("Exception on Log number {}: {}".format(idx + 1, e))
        print("Url: https://www.warcraftlogs.com/reports/{}".format(log_id))
        print("Continuing with next log...")

result = Counter(single_soak).most_common()

for r in result:
    print("{}: {}".format(r[0], r[1]))
