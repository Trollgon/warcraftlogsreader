import requests
import config
from datetime import datetime

"""
Get Data from https://wago.tools/db2/DungeonEncounter
"""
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
encounter_ids_to_boss_name_undermine = {
    3009: "Vexie",
    3010: "Cauldron",
    3011: "Rik",
    3012: "Stix",
    3013: "Sprocket",
    3014: "OAB",
    3015: "Mugzee",
    3016: "Gallywix",
}
encounter_ids_to_boss_name_omega = {
    3122: "The Soul Hunters",
    3129: "Plexus Sentinel",
    3130: "Soulbinder Naazindhri",
    3131: "Loom'ithar",
    3132: "Forgeweaver Araz",
    3133: "Fractillus",
    3134: "Nexus-King Salhadaar",
    3135: "Dimensius",
}
encounter_ids_to_boss_name_vs_dr_moq = {
    3176: "Imperator Averzian",
    3177: "Vorasius",
    3178: "Vaelgor & Ezzorak",
    3179: "Fallen-King Salhadaar",
    3180: "Lightblinded Vanguard",
    3181: "Crown of the Cosmos",
    3182: "Belo'ren, Child of Al'ar",
    3183: "Midnight Falls",
    3306: "Chimaerus the Undreamt God"
}
ENCOUNTER_IDS_TO_NAME = {
    "TWW_1": encounter_ids_to_boss_name_nerubar,
    "TWW_2": encounter_ids_to_boss_name_undermine,
    "TWW_3": encounter_ids_to_boss_name_omega,
    "MN_1": encounter_ids_to_boss_name_vs_dr_moq
}

client_id = config.client_id
client_secret = config.client_secret
token_url = "https://www.warcraftlogs.com/oauth/token"
public_url = "https://www.warcraftlogs.com/api/v2/client"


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


def get_report_meta_data(log_id, permitted_boss_ids):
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

    data = get_data_from_one_log(mythic_fight_ids_query_per_report, code=log_id)

    log_start_as_unix_ts = data["data"]["reportData"]["report"]["startTime"]
    data = data["data"]["reportData"]["report"]["fights"]

    result = {}

    players_per_pull = []

    for d in data:
        fight_dict = {
            "encounterID": (d["encounterID"]),
            "relative_fight_start_ts": d["startTime"],
            "unix_ts_log_start": log_start_as_unix_ts,
            "unix_ts_fight_start": log_start_as_unix_ts + d["startTime"],
            "date": datetime.fromtimestamp(int(log_start_as_unix_ts / 1000)).strftime("%d-%m-%Y")
        }

        if fight_dict["encounterID"] in permitted_boss_ids:
            result[d["id"]] = fight_dict
            players_per_pull.append(d["friendlyPlayers"])

    fight_ids = list(result.keys())

    character_data = get_player_id_to_player_name_dict(fight_ids, log_id)

    return result, fight_ids, players_per_pull, character_data


def get_player_id_to_player_name_dict(fight_ids, log_id):
    # get player names
    player_data_query = """query($code:String) {{
                    reportData{{
                        report(code:$code){{
                            playerDetails(fightIDs: {}) }} }} }}
                    """.format(fight_ids)

    data = get_data_from_one_log(player_data_query, code=log_id)

    tanks = data["data"]["reportData"]["report"]["playerDetails"]["data"]["playerDetails"]["tanks"]
    healers = data["data"]["reportData"]["report"]["playerDetails"]["data"]["playerDetails"]["healers"]
    dps = data["data"]["reportData"]["report"]["playerDetails"]["data"]["playerDetails"]["dps"]
    all_players = tanks + healers + dps
    result = {}

    for p in all_players:
        result[p["id"]] = p["name"]

    return result


def get_ability_data(log_id):
    ability_data_query = """query($code:String) {
                    reportData{
                        report(code:$code){
                             masterData {
                                abilities {
                                    gameID
                                    name
                                } } } } }
                    """

    data = get_data_from_one_log(ability_data_query, code=log_id)
    data = data["data"]["reportData"]["report"]["masterData"]["abilities"]
    result = {}

    for d in data:
        result[d['gameID']] = d["name"]

    return result


def get_actor_data(log_id):
    ability_data_query = """query($code:String) {
                    reportData{
                        report(code:$code){
                             masterData {
                                actors {
                                    id
                                    name
                                    petOwner
                                }
                                 } } } }
                    """
    data = get_data_from_one_log(ability_data_query, code=log_id)

    actor_data = data["data"]["reportData"]["report"]["masterData"]["actors"]
    actor_result = {}

    for b in actor_data:
        if not b['petOwner']:
            actor_result[b['id']] = b["name"]

    for c in actor_data:
        if c['petOwner']:
            actor_result[c['id']] = actor_result[c['petOwner']]

    return actor_result
