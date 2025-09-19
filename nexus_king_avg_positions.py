from main import *
import config
import csv, sqlite3

client_id = config.client_id
client_secret = config.client_secret
token_url = "https://www.warcraftlogs.com/oauth/token"
public_url = "https://www.warcraftlogs.com/api/v2/client"
log_ids = [
    "fCpnFDBNgM92cPYR",
]


def get_actor_name(provided_id, character_data, boss_id):
    if provided_id == boss_id:
        return 'Nexus-King Salhadaar'

    if provided_id in character_data.keys():
        return character_data[provided_id]

    return "Unknown"


def get_boss_id(data, name):
    actor_data = data["data"]["reportData"]["report"]["masterData"]["actors"]
    for a in actor_data:
        if a['name'] == name:
            return a["id"]

    return None


def get_all_events_during_timeframe(l_id, f_ids, fight_start_ts, beam_event_id):
    """
    beam_event_id: 1-3
    1: 00:12-00:17
    2: 00:52-00:56
    3: 01:31-01:37
    """
    event_start_timestamps = {
        1: fight_start_ts + 12000,
        2: fight_start_ts + 52000,
        3: fight_start_ts + 91000,
    }
    event_end_timestamps = {
        1: fight_start_ts + 17000,
        2: fight_start_ts + 56000,
        3: fight_start_ts + 97000,
    }

    query = """query($code:String, $fightIDs:[Int], $eventStart:Float, $eventEnd:Float) {
            reportData{
                report(code:$code){
                    events(fightIDs: $fightIDs, includeResources: true, startTime:$eventStart, endTime:$eventEnd, limit: 10000, dataType: All) {
                        data
                    }
                } } }
    """
    return get_data_from_one_log(query, code=l_id, fightIDs=f_ids, eventStart=event_start_timestamps[beam_event_id],
                                 eventEnd=event_end_timestamps[beam_event_id])


if __name__ == "__main__":
    for log_id in log_ids:
        # get meta data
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

        # remove all fights that are not nexus king (encounterID: 3134)
        for key, m in meta_data.items():
            if m["encounterID"] != 3134:
                fight_ids.remove(key)

        # get boss actor id 'Nexus-King Salhadaar'
        boss_actor_id_query = """query($code:String) {
                                reportData{
                                    report(code:$code){
                                         masterData {
                                            actors {
                                                id
                                                name
                                            }
                                             } } } }
                                """
        boss_actor_id = get_boss_id(get_data_from_one_log(boss_actor_id_query, code=log_id), 'Nexus-King Salhadaar')

        # get player names
        player_data_query = """query($code:String) {{
            reportData{{
                report(code:$code){{
                    playerDetails(fightIDs: {}) }} }} }}
            """.format(fight_ids)

        character_data = get_player_id_to_player_name_dict(get_data_from_one_log(player_data_query, code=log_id))

        with open('nks_avg_positions.csv', 'w', newline='') as output_file:
            keys = ["fight", "actor", "beam_set", "timestamp", "x", "y"]
            dict_writer = csv.DictWriter(output_file, keys, extrasaction='ignore')
            dict_writer.writeheader()

        for fight_id in fight_ids:
            try:
                for beam_set in [1, 2, 3]:
                    received_event_data = get_all_events_during_timeframe(log_id, fight_id, meta_data[fight_id]["relative_fight_start_ts"], beam_set)
                    prepared_event_data = received_event_data["data"]["reportData"]["report"]["events"]["data"]
                    event_data = []

                    for e in prepared_event_data:
                        allowed_events = [
                            "damage",
                            "cast",
                            "heal",
                            "begincast",
                        ]

                        if e["type"] in allowed_events:
                            if e["sourceID"] in character_data.keys() or e["sourceID"] == boss_actor_id:
                                if "x" in e.keys() and "resourceActor" in e.keys():
                                    actor = e["sourceID"] if e["resourceActor"] == 1 else e["targetID"]

                                    entry = {
                                        "fight": fight_ids.index(fight_id) + 1,
                                        "beam_set": beam_set,
                                        "actor": get_actor_name(actor, character_data, boss_actor_id),
                                        "timestamp": e["timestamp"] - meta_data[fight_id]["relative_fight_start_ts"],
                                        "x": e["x"],
                                        "y": e["y"],
                                    }

                                    if entry["actor"] != "Unknown":
                                        event_data.append(entry)

                    # write data
                    with open('nks_avg_positions.csv', 'a', newline='') as output_file:
                        keys = ["fight", "actor", "beam_set", "timestamp", "x", "y"]
                        dict_writer = csv.DictWriter(output_file, keys, extrasaction='ignore')
                        dict_writer.writerows(event_data)
            except Exception as e:
                print("Unable to get data for fight {} beam set {}:".format(fight_ids.index(fight_id) + 1, beam_set))
                print(e)
