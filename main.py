import csv
from datetime import datetime

import requests
import config

client_id = config.client_id
client_secret = config.client_secret
token_url = "https://www.warcraftlogs.com/oauth/token"
public_url = "https://www.warcraftlogs.com/api/v2/client"
log_ids = [
    "NnJHhgykXcC2wa1Y",
    "3mb47LPDzfjN1RF6",
    "PA6CkbHypN2fx7tq",
    "gw7KfYdxjLtJ4HDv",
    "jvKdnZzpLRtwV9Db",
    "gXPkaNWKwVTdDvmf",
    "VAa1TXbdtFLDJH4Z",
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
encounter_ids_to_boss_name_nerubar = {
    2898: "Sikran",
    2902: "Ulgrax",
    2917: "The Bloodbound Horror",
    2918: "Rashanan",
    2919: "Broodtwister Ovinax",
    2920: "Kyveza",
    2921: "Silken Court",
    2922: "Queen Ansurek"
}
encounter_ids_to_boss_name = {
    3009: "Vexie",
    3010: "Cauldron",
    3011: "Rik",
    3012: "Stix",
    3013: "Sprocket",
    3014: "OAB",
    3015: "Mugzee",
    3016: "Gallywix",
}


def get_token():
    data = {"grant_type": "client_credentials"}
    auth = (client_id, client_secret)

    with requests.Session() as session:
        response = session.post(token_url, data=data, auth=auth)

        if response.status_code == 200:
            auth_token = read_token(response.json())
            # print("Returned token: {}".format(auth_token))
            return auth_token
        else:
            raise Exception("Unable to retrieve token.")


def read_token(auth_response):
    return auth_response["access_token"]


def get_data_from_one_log(query: str, **kwargs):
    data = {"query": query, "variables": kwargs}

    with requests.Session() as session:
        session.headers = {"Authorization": f"Bearer {get_token()}"}
        response = session.get(public_url, json=data)
        return response.json()


def get_report_meta_data(data):
    log_start_as_unix_ts = data["data"]["reportData"]["report"]["startTime"]
    data = data["data"]["reportData"]["report"]["fights"]

    result = {}

    players = []

    for d in data:
        fight_dict = {
            "encounterID": (d["encounterID"]),
            "relative_fight_start_ts": d["startTime"],
            "unix_ts_log_start": log_start_as_unix_ts,
            "unix_ts_fight_start": log_start_as_unix_ts + d["startTime"],
            "date": datetime.fromtimestamp(int(log_start_as_unix_ts / 1000)).strftime("%d-%m-%Y")
        }
        result[d["id"]] = fight_dict
        players.append(d["friendlyPlayers"])

    return result, list(result.keys()), players


def get_death_events(api_data, meta_data, player_data, ability_data):
    data = api_data["data"]["reportData"]["report"]["events"]["data"]
    result = []

    for d in data:
        death_entry = {}
        death_entry["fight"] = "{}x{}".format(meta_data[d["fight"]]["date"], d["fight"])
        death_entry["boss"] = encounter_ids_to_boss_name[meta_data[d["fight"]]["encounterID"]]
        death_entry["killingAbility"] = ability_data[
            d["killingAbilityGameID"]] if "killingAbilityGameID" in d.keys() else "Unknown"
        death_entry["player"] = player_data[d["targetID"]]
        death_entry["timestamp_in_fight_in_s"] = (d["timestamp"] + meta_data[d["fight"]]["unix_ts_log_start"] -
                                                  meta_data[d["fight"]]["unix_ts_fight_start"]) / 1000

        result.append(death_entry)

    return result


def get_player_id_to_player_name_dict(data):
    tanks = data["data"]["reportData"]["report"]["playerDetails"]["data"]["playerDetails"]["tanks"]
    healers = data["data"]["reportData"]["report"]["playerDetails"]["data"]["playerDetails"]["healers"]
    dps = data["data"]["reportData"]["report"]["playerDetails"]["data"]["playerDetails"]["dps"]
    all_players = tanks + healers + dps
    result = {}

    for p in all_players:
        result[p["id"]] = p["name"]

    return result


def get_ability_data(data):
    data = data["data"]["reportData"]["report"]["masterData"]["abilities"]
    result = {}

    for d in data:
        result[d['gameID']] = d["name"]

    return result


def get_meta_data(data):
    ability_data = data["data"]["reportData"]["report"]["masterData"]["abilities"]
    ability_result = {}

    for a in ability_data:
        ability_result[a['gameID']] = a["name"]

    actor_data = data["data"]["reportData"]["report"]["masterData"]["actors"]
    actor_result = {}

    for b in actor_data:
        if not b['petOwner']:
            actor_result[b['id']] = b["name"]

    for c in actor_data:
        if c['petOwner']:
            actor_result[c['id']] = actor_result[c['petOwner']]

    return ability_result, actor_result


if __name__ == "__main__":
    # diff 5 is mythic
    # encounter 3014 is OAB, 3015 MugZee, 3016 Gallywix, etc
    final_result = []
    pulls_per_player = {}

    print("Found {} log(s).".format(len(log_ids)))

    for idx, log_id in enumerate(log_ids):
        print("Currently at log {}/{}.".format(idx + 1, len(log_ids)))

        try:
            # get fight id
            mythic_fight_ids_query_per_report = """query($code:String) {
            reportData{
                report(code:$code){
                    fights(difficulty: 5){
                        id
                        encounterID
                        startTime
                        friendlyPlayers
                    } 
                    startTime
                } } }
                """

            meta_data, fight_ids, players_in_log = get_report_meta_data(
                get_data_from_one_log(mythic_fight_ids_query_per_report, code=log_id))

            # get player names
            player_data_query = """query($code:String) {{
                reportData{{
                    report(code:$code){{
                        playerDetails(fightIDs: {}) }} }} }}
                """.format(fight_ids)

            character_data = get_player_id_to_player_name_dict(get_data_from_one_log(player_data_query, code=log_id))

            # get numbers of fights per player
            pulls_per_player_this_fight = {}

            for fight_entry in players_in_log:
                for i in fight_entry:
                    if character_data[i] in pulls_per_player_this_fight.keys():
                        pulls_per_player_this_fight[character_data[i]] = pulls_per_player_this_fight[
                                                                             character_data[i]] + 1
                    else:
                        pulls_per_player_this_fight[character_data[i]] = 1

            # get ability names
            ability_data_query = """query($code:String) {
                            reportData{
                                report(code:$code){
                                     masterData {
                                        abilities {
                                            gameID
                                            name
                                        } } } } }
                            """
            ability_name_data = get_ability_data(get_data_from_one_log(ability_data_query, code=log_id))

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

    # sorting by values
    # sorted_final_result = {k: v for k, v in sorted(final_result.items(), key=lambda item: item[1], reverse=True)}

    # export to csv
    keys = final_result[0].keys()

    with open('first_three_deaths.csv', 'w', newline='') as output_file:
        dict_writer = csv.DictWriter(output_file, keys)
        dict_writer.writeheader()
        dict_writer.writerows(final_result)

    with open('pulls.csv', 'w') as csv_file:
        writer = csv.writer(csv_file)
        writer.writerow(["Player", "Pulls"])
        for key, value in pulls_per_player.items():
            writer.writerow([key, value])

    print("Done.")
