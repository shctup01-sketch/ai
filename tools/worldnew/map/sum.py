import json
for p in 'ABC':
    i=json.load(open(__import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)),f'plan{p}.json'))); print(p,i['walk_km2'],i['land_km2'],i['border_on_land_form'],'cut',i['cut_off_ha'],i['road_km'],[k for k,v in i['reach'].items() if not v],{r['n']:r['ha'] for r in i['regions']})
