"""Native full-catalogue checks used by qualify_game_frontend --catalogue-check."""
import json
from character_appearance import CATALOGUE_FIELDS, FIELDS, selected_parts
from qualify_world_input_os import wait


def exercise(click, menu, screenshot, folder):
    evidence=[]
    def applied():
        state=menu()
        if not state['preview_ready']: return False
        appearance=state['appearance']
        expected=set(selected_parts([appearance[k] for k in FIELDS]+appearance['parts']))
        heroes=state['modular_heroes']
        return state if any(hero['appearance']==appearance and set(hero['visible_parts'])==expected for hero in heroes) else False
    for body in range(2):
        click(f'Appearance(0, {body})')
        # Every slot's highest valid value requires the previously absent meshes.
        for field, definition in enumerate(CATALOGUE_FIELDS):
            if field in (0,4,5): continue
            category=definition['category']
            click(f'Category({category})')
            count=len(definition['parts'][body])
            click(f'Appearance({field}, {count-1})')
            state=wait(applied,45)
            values=[state['appearance'][k] for k in FIELDS]+state['appearance']['parts']
            assert values[field]==count-1,(body,field,values[field])
            evidence.append(dict(body=body,field=field,value=count-1,parts=selected_parts(values)))
            if field in (1,2,3,7,8,17,18,21,28): screenshot(f'catalogue-{body}-{field}.png')
            # Leave each head choice visible independently of earlier coverings.
            if field in (1,18):
                click(f'Appearance({field}, 0)')
                wait(applied,45)
        screenshot(f'catalogue-{body}-complete.png')
    # Explicit helmet suppression/restoration using native clicks and actual visible meshes.
    click('Appearance(0, 0)')
    click('Category(Hair)');click('Appearance(2, 38)')
    click('Category(Features)');click('Appearance(3, 18)')
    for covering in (1,12,16,0,28):
        click('Category(Headwear)');click(f'Appearance(18, {covering})')
        state=wait(applied,45)
        assert state['appearance']['hair']==38 and state['appearance']['facial_hair']==18
        screenshot(f'covering-{covering}.png')
    (folder/'catalogue-check.json').write_text(json.dumps(evidence,indent=2)+'\n')
