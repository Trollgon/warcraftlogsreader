import csv
from datetime import datetime
from util import ENCOUNTER_IDS_TO_NAME, get_data_from_one_log, get_report_meta_data, get_ability_data

TIER_IDENTIFIER = "MN_1"

# if set to true, log_ids will be grabbed from wcl via provided guild name/server/region
AUTO_GRAB_LOGS = True
GUILD_NAME = "Profanities"
GUILD_SERVER = "kazzak"
GUILD_REGION = "eu"
TIER_START = datetime(2026, 5, 1, 0, 0).timestamp() * 1000  # year, month, day, hour, minute
TIER_END = datetime(2026, 5, 21, 0, 0).timestamp() * 1000  # year, month, day, hour, minute

# blacklist logs you dont want to get scanned. e.g.: mythic alt runs
LOG_IDS_BLACKLIST = ["ryQfqRZ3CbwPFnTd"]  # ["abcdefg123"]

# add logs that are not attributed to the guild
EXTRA_LOG_IDS = []  # ["abcdefg123"]

# manual insert
log_ids = [
    "VrhmCP9aLA4XHg3y",
    "nTjfPJMYkpw9b7Xg",
    "RW6Gt3MCg1xdTcr4",
    "ahcdTNpm7CbgMDyJ",
    "kwQL4DM2cgCYRWhV",
    "ydqhbnpNWDJak2H3",
    "QVn6tdWfPy7LxpRF",
    "tjkXazgcnqZbxr8N",
    "ARjZqBv6Vk1wHmMc",
    "aJ4xyMcYbn2VvWLH",
    "48V6v1mWRBdfg9Gp"
]

# archive
omega_log_ids = [
    "dQZDM3xKpXFk4vVG",
    "9Y61BHW2MmvzxApc",
    "CRQ7bkcXdNmKnx4v",
    "wav64dVqkALBpr98",
    "aH41A8M72QrRp3tP",
    "pN2PBhb41yfrCKkH",
    "xXcPrw7zdQYa6tH2",
    "fchaGTgXtNnVbQr1",
    "ZbXzxMHmpGK3yPaR",
    "4zFhrmkR3yGBfQNx",
    "CnN6KFGJbat347HY",
    "wNtx4V8vB9m1R6fK",
    "fCpnFDBNgM92cPYR",
    "6XcRK8dtVMxwPQN2",
    "pJQ48XKtd63Vrqay",
    "Vbfm1k823C7rTv9Q",
    "tMg3znJR9jx4rbYP",
    "znMJkKrWPygqcpfL",
    "TLdY7DCck8yKmGzh",
    "KP73ywvRtk8B6QnF",
    "M3wjvaLA1khdpbcK",
    "3dpDaXHrM8ACNZm7",
    "ZGbYJwpfRtBKyP3V",
    "K4y6wVB9cJDtW3jr",
    "z6AqPJY8b9QkjgXc",
]
orig_log_ids = [
    "9QPnbt2ZvRHFdxjc",
    "8CRKGPzpTgcMyVFH",
    "3KZpMPgb2Jk9FnWX",
    "ZW6Tg7JytcGpVXkx",
    "VhKmPyxBCz36ZcQY",
    "MA8Wkvbpwx3VDXHY",
    "k94L6wK8WNpnJMDz",
    "AytKDzawG17kphnC",
    "VnYCFTp74yadrgNv",
    "tVNPrwdZfvQH1xpY",
    "RbMaC2WQnDyvf7Lw",
    "2jC7pR9Zf3yH1hAt",
    "VHJ1fYZdhAnLFPtc",
    "3p6hLqKJX2781nRx",
    "VyptfrxFJzwGjQbq",
    "FGgtzqMvRbT6mKkp",
    "QD9TrmdLw8qhkFRV",
    "3Pr86Mv7hfLxHFZA",
    "zT9mBgnQyc18wrJj",
    "QfY9TbgtkCyzKBFp",
    "NbCg3MDPJxHrYBtz",
    "cz3atpvdyjXA1r7b",
    "bxCGgjz67LMd8vrK",
    "YambjTdPRq1J2cWV",
    "abL1htn9BA6ZJFTw",
    "G7jPH4tKfaxchd2Q",
    "qdHZJChz7QYKGLjn",
    "Njh1PLt6W9Hqp34J",
    "6MxZf7p21tjRv4Hd",
    "haxzHYPvdr6mACnN",
]


# TODO: maybe save pulls per player on a per boss basis?


def get_death_events(api_data, meta_data, player_data, ability_data):
    data = api_data["data"]["reportData"]["report"]["events"]["data"]
    result = []

    for d in data:
        death_entry = {}
        death_entry["date"] = meta_data[d["fight"]]["date"]
        death_entry["fight"] = d["fight"]
        death_entry["boss"] = ENCOUNTER_IDS_TO_NAME[TIER_IDENTIFIER][meta_data[d["fight"]]["encounterID"]]
        death_entry["killingAbility"] = ability_data[
            d["killingAbilityGameID"]] if "killingAbilityGameID" in d.keys() else "Unknown"
        death_entry["player"] = player_data[d["targetID"]]
        death_entry["timestamp_in_fight_in_s"] = (d["timestamp"] + meta_data[d["fight"]]["unix_ts_log_start"] -
                                                  meta_data[d["fight"]]["unix_ts_fight_start"]) / 1000

        result.append(death_entry)

    return result


if __name__ == "__main__":
    # diff 5 is mythic
    final_result = []
    pulls_per_player = {}

    # get log ids via guild from wcl if enabled
    if AUTO_GRAB_LOGS:
        log_ids_result = get_data_from_one_log("""
                    query {{ 
                        reportData {{
                            reports(guildName:"{}", guildServerSlug:"{}", guildServerRegion:"{}", startTime: {}, endTime: {}) {{
                                data {{
                                    code
                                }}
                        }}}}}}""".format(GUILD_NAME, GUILD_SERVER, GUILD_REGION, TIER_START, TIER_END))

        log_ids = [log_id["code"] for log_id in log_ids_result["data"]["reportData"]["reports"]["data"]]

        # remove blacklisted logs
        for blacklisted_log in LOG_IDS_BLACKLIST:
            if blacklisted_log in log_ids:
                log_ids.remove(blacklisted_log)

        # add extra logs
        log_ids += EXTRA_LOG_IDS

    print("Found {} log(s).".format(len(log_ids)))

    for idx, log_id in enumerate(log_ids):
        print("Currently at log {}/{}.".format(idx + 1, len(log_ids)))

        try:
            # get meta data
            meta_data, fight_ids, players_per_pull, character_data = get_report_meta_data(log_id, ENCOUNTER_IDS_TO_NAME[TIER_IDENTIFIER].keys())

            # get numbers of pulls per player
            pulls_per_player_this_fight = {}

            for fight_entry in players_per_pull:
                for i in fight_entry:
                    if character_data[i] in pulls_per_player_this_fight.keys():
                        pulls_per_player_this_fight[character_data[i]] = pulls_per_player_this_fight[
                                                                             character_data[i]] + 1
                    else:
                        pulls_per_player_this_fight[character_data[i]] = 1

            # get ability names
            ability_name_data = get_ability_data(log_id)

            # get first three deaths per fight
            death_query = """query($code:String) {{
                reportData{{
                    report(code:$code){{
                        events(fightIDs: {}, wipeCutoff: 3, dataType: Deaths) {{
                            data nextPageTimestamp
                        }} }} }} }}
                """.format(fight_ids)

            temp_result = get_death_events(
                get_data_from_one_log(death_query, code=log_id),
                meta_data,
                character_data,
                ability_name_data
            )

            # add tmp to final
            final_result += temp_result
            pulls_per_player = {k: pulls_per_player.get(k, 0) + pulls_per_player_this_fight.get(k, 0) for k in
                                pulls_per_player.keys() | pulls_per_player_this_fight.keys()}

        except Exception as e:
            print("Exception on Log number {}: {}".format(idx + 1, e))
            print("Url: https://www.warcraftlogs.com/reports/{}".format(log_id))
            print("Continuing with next log...")

    print("Done processing.")
    print("Exporting...")

    # calculate deaths per pulls
    deaths_per_pulls_table = []
    for player in pulls_per_player.keys():
        early_deaths = sum(entry['player'] == player for entry in final_result)

        player_dict = {
            "Player": player,
            "Early Deaths": early_deaths,
            "Pulls": pulls_per_player[player],
            "Early Deaths/Pulls": round(early_deaths / pulls_per_player[player], 5),
        }

        deaths_per_pulls_table.append(player_dict)

    # sorting by values
    # sorted_final_result = {k: v for k, v in sorted(final_result.items(), key=lambda item: item[1], reverse=True)}

    # export to csv
    keys = final_result[0].keys()

    with open('first_three_deaths_mn_1.csv', 'w', newline='') as output_file:
        dict_writer = csv.DictWriter(output_file, keys)
        dict_writer.writeheader()
        dict_writer.writerows(final_result)

    keys = deaths_per_pulls_table[0].keys()

    with open('pulls.csv', 'w', newline='') as csv_file:
        dict_writer = csv.DictWriter(csv_file, keys)
        dict_writer.writeheader()
        dict_writer.writerows(deaths_per_pulls_table)

    print("Done.")
