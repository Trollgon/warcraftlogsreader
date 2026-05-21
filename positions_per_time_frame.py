from main import *
import config
import csv

client_id = config.client_id
client_secret = config.client_secret
token_url = "https://www.warcraftlogs.com/oauth/token"
public_url = "https://www.warcraftlogs.com/api/v2/client"
log_ids = [
    "K4y6wVB9cJDtW3jr"
]

BOSS_NAME = 'Dimensius'


def get_actor_name(provided_id, character_data, boss_id):
    if provided_id == boss_id:
        return BOSS_NAME

    if provided_id in character_data.keys():
        return character_data[provided_id]

    return "Unknown"


def get_boss_id(data, name):
    actor_data = data["data"]["reportData"]["report"]["masterData"]["actors"]
    for a in actor_data:
        if a['name'] == name:
            return a["id"]

    return None


def get_all_events_during_timeframe(l_id, f_ids, fight_start_ts):
    """
    event_id:
    NKS
    1  - beam_set 1:                00:12-00:17
    2  - beam_set 2:                00:52-00:56
    3  - beam_set 3:                01:31-01:37
    # fixme: start from p3
    4  - starkiller swing set 1:    05:30-05:32
    5  - starkiller swing set 2:    05:45-05:47
    6  - starkiller swing set 3:    06:25-06:27
    7  - starkiller swing set 4:    06:40-06:42
    8  - starkiller swing set 5:    07:20-07:22
    9  - starkiller swing set 6:    07:35-07:37
    Dimmy
    11 - puddle drop:               01:13-01:15
    12 - puddle drop:               01:59-02:01
    """
    event_id = 12
    event_start_timestamps = {
        1:  fight_start_ts +  12000,
        2:  fight_start_ts +  52000,
        3:  fight_start_ts +  91000,
        4:  fight_start_ts + 330000,
        5:  fight_start_ts + 345000,
        6:  fight_start_ts + 385000,
        7:  fight_start_ts + 400000,
        8:  fight_start_ts + 420000,
        9:  fight_start_ts + 435000,
        # dimmy
        11: fight_start_ts +  73000,
        12: fight_start_ts + 119000
    }
    event_end_timestamps = {
        1:  fight_start_ts +  17000,
        2:  fight_start_ts +  56000,
        3:  fight_start_ts +  97000,
        4:  fight_start_ts + 332000,
        5:  fight_start_ts + 347000,
        6:  fight_start_ts + 387000,
        7:  fight_start_ts + 402000,
        8:  fight_start_ts + 422000,
        9:  fight_start_ts + 437000,
        # dimmy
        11: fight_start_ts +  75000,
        12: fight_start_ts + 121000
    }

    query = """query($code:String, $fightIDs:[Int], $eventStart:Float, $eventEnd:Float) {
            reportData{
                report(code:$code){
                    events(fightIDs: $fightIDs, includeResources: true, startTime:$eventStart, endTime:$eventEnd, limit: 10000, dataType: All) {
                        data
                    }
                } } }
    """
    return get_data_from_one_log(query, code=l_id, fightIDs=f_ids, eventStart=event_start_timestamps[event_id],
                                 eventEnd=event_end_timestamps[event_id])


if __name__ == "__main__":
    with open('avg_positions.csv', 'w', newline='') as output_file:
        keys = ["date", "fight", "actor", "event_set", "timestamp", "x", "y"]
        dict_writer = csv.DictWriter(output_file, keys, extrasaction='ignore')
        dict_writer.writeheader()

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

        # get meta data
        meta_data, fight_ids, players_per_pull, character_data = get_report_meta_data(log_id)

        # remove all fights that are not nexus king (encounterID: 3134)
        for key, m in meta_data.items():
            if m["encounterID"] != 3135:
                fight_ids.remove(key)

        # get boss actor id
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
        boss_actor_id = get_boss_id(get_data_from_one_log(boss_actor_id_query, code=log_id), BOSS_NAME)

        for fight_id in fight_ids:
            try:
                for event_set in [11]:
                    received_event_data = get_all_events_during_timeframe(log_id, fight_id, meta_data[fight_id]["relative_fight_start_ts"])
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
                                        "date": meta_data[list(meta_data.keys())[0]]["date"],
                                        "fight": fight_ids.index(fight_id) + 1,
                                        "event_set": event_set,
                                        "actor": get_actor_name(actor, character_data, boss_actor_id),
                                        "timestamp": e["timestamp"] - meta_data[fight_id]["relative_fight_start_ts"],
                                        "x": e["x"],
                                        "y": e["y"],
                                    }

                                    if entry["actor"] != "Unknown":
                                        event_data.append(entry)

                    # write data
                    with open('avg_positions.csv', 'a', newline='') as output_file:
                        keys = ["date", "fight", "actor", "event_set", "timestamp", "x", "y"]
                        dict_writer = csv.DictWriter(output_file, keys, extrasaction='ignore')
                        dict_writer.writerows(event_data)
            except Exception as e:
                print("Unable to get data for fight {} event set {}:".format(fight_ids.index(fight_id) + 1, event_set))
                print(e)
