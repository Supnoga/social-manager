"""Ktoré voľné modely sú v knižnici: meno súboru | meno v knižnici (prázdne = rovnaké) | opis pre AI | skutočná dĺžka v m | druh.
Druh: swim = pláva (chvost do strán), swimv = chvost hore-dole, walk = chodí, drive = jazdí, ship = pláva na hladine, rail = koľajové, - = stojí."""
ROWS = """
dolphin||grey dolphin|2.5|swimv
fish_salmon|salmon|salmon|.8|swim
fish_blue_tang|blue_tang|blue tang reef fish|.3|swim
fish_clown|clownfish|orange clownfish with white stripes|.1|swim
manta_ray||manta ray|5|swimv
shark||great white shark|5|swim
toy_anglerfish|anglerfish|deep-sea anglerfish with teeth and a lamp on its head, big eyes|.5|swim
toy_betta|betta_fish|blue and red betta fish, big eyes|.07|swim
toy_blobfish|blobfish|pink blobfish, big eyes|.3|swim
toy_butterflyfish|butterflyfish|yellow striped butterflyfish|.2|swim
toy_goblin_shark|goblin_shark|goblin shark, big eyes|3.5|swim
toy_goldfish|goldfish|goldfish|.15|swim
toy_koi|koi|red and white koi carp|.6|swim
toy_lionfish|lionfish|lionfish with venomous spines|.35|swim
toy_moorish_idol|moorish_idol|black and yellow striped reef fish|.2|swim
toy_parrotfish|parrotfish|colourful parrotfish|.5|swim
toy_piranha|piranha|piranha with sharp teeth|.3|swim
toy_pufferfish|pufferfish|pufferfish with spikes|.4|swim
toy_sunfish|sunfish|ocean sunfish (mola), round and flat|3|swim
toy_swordfish|swordfish|swordfish|3|swim
toy_tuna|tuna|tuna|2|swim
toy_flatfish|flatfish|brown flatfish|.4|swim
fishing_rod||fishing rod standing upright|2.5|-
fishing_lure||red and white fishing lure with hooks|.1|-
dock||wooden dock on posts|12|-
worm||purple worm|.1|-
alpaca||brown alpaca|2|walk
bull||black bull|2.6|walk
cow_brown||brown cow|2.4|walk
deer||deer|1.8|walk
donkey||donkey|1.9|walk
fox||red fox|1.1|walk
horse||brown horse|2.4|walk
horse_white||white horse|2.4|walk
dog_husky|husky|husky dog|1.1|walk
dog_shiba|dog|brown shiba dog|.8|walk
stag||stag with big antlers|2.3|walk
wolf||grey wolf|1.6|walk
cow||black and white cow|2.4|walk
llama||llama|1.9|walk
pig||pink pig|1.6|walk
dog_pug|pug|pug dog|.6|walk
sheep||sheep|1.4|walk
zebra||zebra|2.4|walk
apatosaurus||long-necked dinosaur|23|walk
parasaurolophus||duck-billed dinosaur with a crest|9|walk
stegosaurus||stegosaurus|9|walk
trex||tyrannosaurus rex|12|walk
triceratops||triceratops|9|walk
velociraptor||velociraptor|2|walk
police_car||police car|4.8|drive
car_sedan||light blue car|4.6|drive
car_suv||white SUV|4.7|drive
car_sport||orange sports car|4.4|drive
taxi||yellow taxi|4.6|drive
wooden_boat||old wooden boat without a crew|4|ship
small_sailboat|old_sailboat|old wooden boat with a sail|8|ship
cruise_ship|ferry|white ferry|150|ship
lifeboat||red inflatable life raft|4|ship
sailing_ship|tall_ship|old three-masted wooden sailing ship|50|ship
viking_ship||viking longship with a striped sail|25|ship
bus|city_bus|blue city bus|12|drive
school_bus||yellow school bus|12|drive
bicycle||red bicycle|1.8|drive
traffic_light||traffic light on a pole|4|-
stop_sign||red stop sign without text|2.5|-
toy_beaver|beaver|beaver, cute blocky toy|1|walk
toy_bee|bee|bee, cute blocky toy|.015|walk
toy_beetle|beetle|purple beetle, cute blocky toy|.03|walk
toy_bunny|rabbit|rabbit, cute blocky toy|.4|walk
toy_cat|cat|grey cat, cute blocky toy|.5|walk
toy_caterpillar|caterpillar|green caterpillar, cute blocky toy|.05|walk
toy_chick|chick|yellow chick, cute blocky toy|.1|walk
toy_eagle|eagle|bald eagle, cute blocky toy|.9|walk
toy_elephant|elephant|elephant, cute blocky toy|6|walk
toy_giraffe|giraffe|giraffe, cute blocky toy|5|walk
toy_goat|goat|white goat, cute blocky toy|1.4|walk
toy_hamster|hamster|hamster, cute blocky toy|.15|walk
toy_hog|wild_boar|wild boar, cute blocky toy|1.5|walk
toy_koala|koala|koala, cute blocky toy|.8|walk
toy_lion|lion|lion, cute blocky toy|2|walk
toy_duck|duck|wild duck, cute blocky toy|.5|walk
toy_monkey|monkey|monkey, cute blocky toy|.6|walk
toy_mouse|mouse|grey mouse, cute blocky toy|.1|walk
toy_panda|panda|panda, cute blocky toy|1.6|walk
toy_parrot|parrot|red parrot, cute blocky toy|.4|walk
toy_polar_bear|polar_bear|polar bear, cute blocky toy|2.4|walk
toy_raccoon|raccoon|raccoon, cute blocky toy|.7|walk
toy_skunk|skunk|skunk, cute blocky toy|.6|walk
toy_squirrel|squirrel|squirrel, cute blocky toy|.25|walk
toy_tiger|tiger|tiger, cute blocky toy|2.5|walk
toy_axolotl|axolotl|pink axolotl, cute blocky toy|.25|walk
toy_dragon|dragon|green dragon, cute blocky toy|10|walk
ambulance||ambulance|6|drive
fire_truck||fire truck|8|drive
garbage_truck||green garbage truck|8|drive
delivery_truck||green delivery truck|7|drive
race_car||red formula race car|5|drive
tractor||tractor|4|drive
bulldozer||green bulldozer with a blade|5|drive
pickup_truck||green pickup truck|5.3|drive
van||blue van|5|drive
traffic_cone||orange traffic cone|.7|-
cardboard_box||cardboard box|.5|-
airboat||airboat with a big fan|5|ship
houseboat||houseboat|12|ship
speedboat||blue speedboat|7|ship
tugboat||red tugboat|25|ship
cargo_ship|container_ship|big container ship, black and yellow|300|ship
ocean_liner||old ocean liner with four funnels (Titanic)|269|ship
steam_locomotive||green steam locomotive|15|rail
passenger_carriage||old passenger train car|20|rail
diesel_locomotive||yellow diesel locomotive|18|rail
bullet_train||bullet train|25|rail
subway_train||subway train|20|rail
tram||blue tram|18|rail
coal_wagon||train wagon full of coal|14|rail
tank_wagon||red tank wagon|14|rail
container_wagon||train wagon with a red container|14|rail
railroad_track||piece of railway track|10|-
"""


def things():
    out = {}
    for r in ROWS.strip().splitlines():
        f, n, d, m, k = r.split("|")
        out[n or f] = {"d": d, "model": f, "real": float(m), **{"swim": {"flex": .8, "mid": 1}, "swimv": {"flex": -.7, "mid": 1}, "walk": {"go": "walk"}, "drive": {"go": "drive"},
                                                              "rail": {"go": "drive"}, "ship": {"float": .16}}.get(k, {})}
    out["anglerfish"]["glow"] = ["#95dfe7"]
    return out
