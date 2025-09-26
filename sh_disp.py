from main import *
from util import get_actor_data

log_ids = [
    "pN2PBhb41yfrCKkH",
]


def get_all_dispels(l_id, f_ids):
    query = """query($code:String, $fightIDs:[Int]) {
            reportData{
                report(code:$code){
                    events(fightIDs: $fightIDs, dataType: Dispels) {
                        data
                    }
                } } }
    """
    return get_data_from_one_log(query, code=l_id, fightIDs=f_ids)


def get_all_debuffs_per_fight(l_id, f_ids):
    query = """query($code:String, $fightIDs:[Int]) {
            reportData{
                report(code:$code){
                    events(fightIDs: $fightIDs, dataType: Debuffs, abilityID: 1222232) {
                        data
                    }
                } } }
    """
    return get_data_from_one_log(query, code=l_id, fightIDs=f_ids)


if __name__ == "__main__":
    for log_id in log_ids:
        # get meta data
        meta_data, fight_ids, players_per_pull, character_data = get_report_meta_data(log_id)

        # get ability data
        ability_name_data = get_ability_data(log_id)

        # get actor data
        actor_data = get_actor_data(log_id)

        # get debuff timings
        debuffs = []
        for f in fight_ids:
            debuffs_result = get_all_debuffs_per_fight(log_id, f)
            debuffs = debuffs + debuffs_result['data']['reportData']['report']['events']['data']

        # populate debuff data
        for db in debuffs:
            # targetID
            if not db['targetID'] in character_data.keys():
                character_data[db['targetID']] = actor_data[db['targetID']]
                # get object with matching id
                # save id and name to character_data
            db['targetID'] = character_data[db['targetID']]

            del db['sourceID']
            if 'sourceMarker' in db.keys():
                del db['sourceMarker']
            if 'abilityGameID' in db.keys():
                del db['abilityGameID']

        # get dispel data
        dispels = get_all_dispels(log_id, fight_ids)
        dispels = dispels['data']['reportData']['report']['events']['data']

        # populate dispel data
        for d in dispels:
            # sourceID
            if not d['sourceID'] in character_data.keys():
                character_data[d['sourceID']] = actor_data[d['sourceID']]
                # get object with matching id
                # save id and name to character_data
            d['sourceID'] = character_data[d['sourceID']]

            # targetID
            if not d['targetID'] in character_data.keys():
                character_data[d['targetID']] = actor_data[d['targetID']]
                # get object with matching id
                # save id and name to character_data
            d['targetID'] = character_data[d['targetID']]

            d['extraAbilityGameID'] = ability_name_data[d['extraAbilityGameID']]

            del d['isBuff']
            del d['abilityGameID']
            del d['type']

            if 'sourceMarker' in db.keys():
                del db['sourceMarker']
            if 'targetMarker' in db.keys():
                del db['targetMarker']

    # determine new carrier
    for dispel in dispels:
        dispel_ts = dispel['timestamp']
        new_carrier = "Unable to determine"
        found_new_carrier = False

        for idx, debuff in enumerate(debuffs):
            if debuff['timestamp'] == dispel_ts:
                found_new_carrier = True
                new_carrier = debuffs[idx + 1]['targetID']
                break

        # try again with different approach
        if not found_new_carrier:
            for idx, debuff in enumerate(debuffs):
                if debuff['timestamp'] > dispel_ts:
                    if debuff['type'] == 'removedebuff':
                        new_carrier = debuffs[idx + 1]['targetID']
                        found_new_carrier = True
                        break
                    elif debuffs[idx - 1]['type'] == 'removedebuff':
                        new_carrier = debuff['targetID']
                        found_new_carrier = True
                        break

        # debug
        if not found_new_carrier:
            breakpoint()

        dispel['new_carrier'] = new_carrier

    # export to csv
    keys = dispels[0].keys()

    with open('sh_dispels.csv', 'w', newline='') as output_file:
        dict_writer = csv.DictWriter(output_file, keys, extrasaction='ignore')
        dict_writer.writeheader()
        dict_writer.writerows(dispels)
