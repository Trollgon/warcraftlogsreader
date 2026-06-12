import csv
from datetime import datetime
from util import ENCOUNTER_IDS_TO_NAME, get_data_from_one_log, get_report_meta_data, get_ability_data

TIER_IDENTIFIER = "MN_1"

# if set to true, log_ids will be grabbed from wcl via provided guild name/server/region
AUTO_GRAB_LOGS = True
GUILD_NAME = "Profanities"
GUILD_SERVER = "kazzak"
GUILD_REGION = "eu"
TIER_START = datetime(2026, 5, 5, 0, 0).timestamp() * 1000  # year, month, day, hour, minute
TIER_END = datetime(2026, 6, 1, 0, 0).timestamp() * 1000  # year, month, day, hour, minute

# blacklist logs you dont want to get scanned. e.g.: mythic alt runs
LOG_IDS_BLACKLIST = ["ryQfqRZ3CbwPFnTd", "6aHqPAxbYjh1M8C7", "9XJWzcYrpAGjftFb"]  # ["abcdefg123"]

# add logs that are not attributed to the guild via wcl
EXTRA_LOG_IDS = ["jWHNBvJgmGzkLQd7", "kPD8rb9g6YVLfC2A", "6TcF2KwNjMaYLvkX", "rXkCG9Yc26tPdBgx"]  # ["abcdefg123"]

# attribute deaths to one of these abilities if they get hit within 5 seconds before their death
FILTER_FOR_ABILITIES = [
    1254076,  # Heaven's Glaives
    1282469,  # Dark Quasar
    1266584,  # Dark Constellation
    1266586,  # Dark Constellation
    1281178,  # Criticality
]
# exclude deaths with specific auras active on died player. e.g. Lights End
IGNORE_DEATHS_WITH_ABILITY = [
    1284699,  # Light's End
    1282458,  # Radiance
    1249585,  # Dissonance
    1254256,  # Naaru's Lament
]


# manual insert
log_ids = ["YghJAWCzrfX2THkb"]


def get_death_events(api_data, meta_data, player_data, ability_data, log_id):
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

        # check damage taken before death
        dmg_taken_query = """query($code:String, $fightIDs:[Int], $eventStart:Float, $eventEnd:Float, $targetID:Int) {
                    reportData{
                        report(code:$code){
                            events(fightIDs: $fightIDs, includeResources: true, startTime:$eventStart, endTime:$eventEnd, dataType: DamageTaken, sourceID: $targetID) {
                                data
                            }
                        } } }
            """

        fight_start_ts = meta_data[d["fight"]]["relative_fight_start_ts"]

        last_dmg_events = get_data_from_one_log(
            dmg_taken_query, code=log_id, fightIDs=[death_entry["fight"]],
            eventStart=(fight_start_ts + death_entry["timestamp_in_fight_in_s"] * 1000) - 5000,
            eventEnd=fight_start_ts + death_entry["timestamp_in_fight_in_s"] * 1000,
            targetID=d["targetID"]
        )
        last_dmg_events = last_dmg_events["data"]["reportData"]["report"]["events"]["data"]

        # get ability ids and reverse order so killing blow is first id and remove duplicates
        last_dmg_event_ids = [event['abilityGameID'] for event in last_dmg_events if 'abilityGameID' in event]
        last_dmg_event_ids = list(reversed(last_dmg_event_ids))
        last_dmg_event_ids = list(dict.fromkeys(last_dmg_event_ids))

        # write to result
        found_actual_killing_ability = False
        do_not_write_to_result = False

        for ability_id in last_dmg_event_ids:
            # overwrite killing ability with last hit before death from FILTER_FOR_ABILITIES
            if not found_actual_killing_ability and ability_id in FILTER_FOR_ABILITIES:
                found_actual_killing_ability = True
                death_entry["killingAbility"] = ability_data[ability_id] if ability_id in ability_data.keys() else "Unknown"

            # only append if death doesn't contain ability from IGNORE_DEATHS_WITH_ABILITY
            if ability_id in IGNORE_DEATHS_WITH_ABILITY:
                do_not_write_to_result = True

        if not do_not_write_to_result:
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

    print("Received {} log(s).".format(len(log_ids)))

    for idx, log_id in enumerate(log_ids):
        print("Currently at log {}/{}.".format(idx + 1, len(log_ids)))

        try:
            # get meta data
            meta_data, fight_ids, players_per_pull, character_data = get_report_meta_data(log_id, [3183])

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
            death_query = """query($code:String, $fightIDs:[Int]) {
                reportData{
                    report(code:$code){
                        events(fightIDs: $fightIDs, wipeCutoff: 3, dataType: Deaths) {
                            data nextPageTimestamp
                        } } } }
                """

            temp_result = get_death_events(
                get_data_from_one_log(death_query, code=log_id, fightIDs=fight_ids),
                meta_data,
                character_data,
                ability_name_data,
                log_id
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

    with open('first_three_deaths_mn_1.csv', 'w', newline='', encoding='utf-32') as output_file:
        dict_writer = csv.DictWriter(output_file, keys)
        dict_writer.writeheader()
        dict_writer.writerows(final_result)

    keys = deaths_per_pulls_table[0].keys()

    with open('pulls.csv', 'w', newline='', encoding='utf-32') as csv_file:
        dict_writer = csv.DictWriter(csv_file, keys)
        dict_writer.writeheader()
        dict_writer.writerows(deaths_per_pulls_table)

    print("Done.")
