from main import *
import csv

log_ids = [
    "YghJAWCzrfX2THkb",
    "Xg9CMHk6rtNdzjax"
]

BOSS_NAME = "L'ura"

EVENT_START_TS_IN_FIGHT = 190000  # lura intermission 3:10
EVENT_END_TS_IN_FIGHT = 220000  # lura intermission 3:40
# ----
#EVENT_START_TS_IN_FIGHT = 251700  # lura p2 Galvanize 1 4:11.7
#EVENT_END_TS_IN_FIGHT = 252200  # lura p2 Galvanize 1 4:12.2
#EVENT_START_TS_IN_FIGHT = 281600  # lura p2 Galvanize 2 4:41.6
#EVENT_END_TS_IN_FIGHT = 282000  # lura p2 Galvanize 2 4:42
#EVENT_START_TS_IN_FIGHT = 311700  # lura p2 Galvanize 3 5:11.7
#EVENT_END_TS_IN_FIGHT = 312200  # lura p2 Galvanize 3 5:12.2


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
    query = """query($code:String, $fightIDs:[Int], $eventStart:Float, $eventEnd:Float) {
            reportData{
                report(code:$code){
                    events(fightIDs: $fightIDs, includeResources: true, startTime:$eventStart, endTime:$eventEnd, limit: 10000, dataType: All) {
                        data
                    }
                } } }
    """
    return get_data_from_one_log(query, code=l_id, fightIDs=f_ids, eventStart=fight_start_ts + EVENT_START_TS_IN_FIGHT,
                                 eventEnd=fight_start_ts + EVENT_END_TS_IN_FIGHT)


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
        meta_data, fight_ids, players_per_pull, character_data = get_report_meta_data(log_id, [3183])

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
                    received_event_data = get_all_events_during_timeframe(log_id, fight_id, meta_data[fight_id][
                        "relative_fight_start_ts"])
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
