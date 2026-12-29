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
man_casual|man|man in a T-shirt|1.8|walk
man_farmer|farmer|farmer|1.8|walk
man_king|king|king in armour|1.85|walk
man_suit|businessman|man in a black suit|1.8|walk
man_spacesuit|space_explorer|man in a spacesuit|1.85|walk
woman_adventurer|explorer|woman explorer with a backpack|1.75|walk
woman_suit|businesswoman|woman in a suit|1.75|walk
woman_witch|witch|witch|1.8|walk
toy_astronaut|astronaut|astronaut, blocky toy|1.8|walk
toy_alien|alien|green alien, blocky toy|1.6|walk
planet_earthlike|earth|planet Earth, stylised|12742000|-
planet_moon|moon|the Moon with craters|3474000|-
planet_gas_giant|jupiter|striped gas giant (Jupiter)|139820000|-
planet_ringed|saturn|planet with rings (Saturn)|250000000|-
planet_ice||ice planet|50000000|-
planet_lava||black planet with glowing cracks|12000000|-
geodesic_dome||glass dome|20|-
radar_dish||radar dish|10|-
solar_panel||solar panel|2|-
space_rover||space rover|4|drive
spaceship_round||round yellow spaceship|10|-
spaceship_fighter||orange space fighter|15|-
satellite_dish||big satellite dish|15|-
meteor||rocky meteor|10|-
apple||red apple|.08|-
avocado||avocado|.12|-
banana||banana|.2|-
wooden_barrel||wooden barrel with a tap|1|-
ketchup||ketchup bottle|.2|-
soup_bowl||bowl of soup|.2|-
bread_slice||slice of bread|.12|-
broccoli||broccoli|.2|-
burger||hamburger|.12|-
birthday_cake||birthday cake with candles|.3|-
food_can||red food can|.11|-
carrot||carrot|.25|-
milk_carton||milk carton|.24|-
cheese||slice of cheese|.12|-
cherries||cherries|.05|-
chocolate||chocolate bar|.15|-
coconut||coconut|.15|-
corn||corn cob|.25|-
croissant||croissant|.15|-
donut||pink donut|.1|-
egg||egg|.06|-
fried_egg||fried egg|.12|-
fries||french fries|.15|-
grapes||purple grapes|.15|-
honey_jar||jar of honey|.12|-
hot_dog||hot dog|.18|-
ice_cream||ice cream cone|.18|-
lemon||lemon|.09|-
baguette||baguette|.6|-
mushroom||brown mushroom|.08|-
mussel||open mussel|.07|-
onion||onion|.08|-
orange||orange|.08|-
pineapple||pineapple|.35|-
pizza||pizza|.32|-
stew_pot||pot of stew|.3|-
soda_can||soda can|.12|-
strawberry||strawberry|.04|-
sushi||salmon sushi|.06|-
tomato||tomato|.07|-
roast_turkey||roast turkey|.4|-
watermelon||watermelon|.3|-
wine_bottle||wine bottle|.3|-
frying_pan||frying pan|.45|-
fork||fork|.2|-
kitchen_knife||kitchen knife|.3|-
bathtub||bathtub|1.7|-
bed_double|bed|double bed|2|-
books||books|.25|-
cardboard_box_open|open_box|open cardboard box|.5|-
chair||wooden chair|1|-
office_chair||office chair|1.1|-
desk||desk|1.5|-
fridge||fridge|1.9|-
microwave||microwave|.5|-
stove||stove|.9|-
table_lamp||table lamp|.5|-
laptop||laptop|.35|-
sofa||red sofa|2.1|-
radio||old radio|.3|-
table||wooden table|1.6|-
tv_modern|tv|flat TV|1.2|-
tv_vintage|old_tv|old TV|.6|-
toilet||toilet|.75|-
trash_can||trash can|.7|-
washing_machine||washing machine|.85|-
house_family||family house with a green roof|14|-
apartment_block||apartment block|40|-
skyscraper_tall||very tall skyscraper|300|-
office_building||office building|40|-
factory||factory with tanks|60|-
power_plant||power plant with chimneys|80|-
factory_chimney||factory chimney|100|-
water_tower||water tower|40|-
wind_turbine||wind turbine|120|-
storage_tank||huge storage tank|40|-
cactus||cactus|3|-
log_stack||stack of logs|2|-
mushrooms_red||red mushrooms|.1|-
tree_oak|tree|round tree|12|-
palm_tree||palm tree|10|-
pine_tree||pine tree|20|-
stone_column||stone column|8|-
obelisk||obelisk|20|-
canoe||canoe|5|-
tent_red|tent|red tent|2.5|-
oil_barrel||red oil barrel|.9|-
glass_bottle||green bottle with a cork|.3|-
bucket||metal bucket|.35|-
campfire||campfire logs|.6|-
axe||axe|.7|-
hammer||hammer|.3|-
pickaxe||pickaxe|.9|-
shovel||shovel|1.2|-
anvil||anvil on a stand|.8|-
glasses||glasses|.15|-
defibrillator||defibrillator with a heart|.3|-
suitcase||blue suitcase|.6|-
wheelchair||wheelchair|1|-
sword||sword|1|-
shield||round shield|.8|-
"""


def things():
    out = {}
    for r in ROWS.strip().splitlines():
        f, n, d, m, k = r.split("|")
        out[n or f] = {"d": d, "model": f, "real": float(m), **{"swim": {"flex": .8, "mid": 1}, "swimv": {"flex": -.7, "mid": 1}, "walk": {"go": "walk"}, "drive": {"go": "drive"},
                                                              "rail": {"go": "drive"}, "ship": {"float": .16}}.get(k, {})}
    out["anglerfish"]["glow"] = ["#95dfe7"]
    for n in ("planet_lava",):
        out[n]["glow"] = ["#d13e2e"]
    return out
