# Asset patterns

Every game the Anno Toolbox reads has a reference sheet for its assets. A sheet says which property blocks the assets of
one kind carry, what they link to, and which assets, blocks and scenes take part in one system of the game. Each
sheet is read from that game's files alone and never holds the games against one another, so each section below stands for itself.
The sheets help in [the Assets app](../apps/asset-editor.md): a new asset of a kind starts with the blocks the game's own
assets of that kind have.

## What a pattern is

A **kind** is a group of one game's assets. The Toolbox groups them by template and, where a template covers several
things, by name (a building's warehouse, a ship's buff, a notification). The **pattern** of a kind is one file. It says
the following, read from the installed game:

- **components**: the property blocks of the kind's assets, with how many assets carry each block and three example GUIDs;
- **links**: for each field path, what the field points to (an asset by template, a file by its type, a text line, a
  sound), with the targets counted by kind and a few examples;
- **template defaults**: the blocks the template gives every asset anyway. They are listed apart, so an asset that doesn't
  list one isn't missing it.

A block is **core** to a kind when at least nine in ten of its assets carry it. It is an **addition** when fewer than two
in a hundred do. Links come from the game's schema where it has one (the type of every field), and otherwise from the
shape of the value.

A **system** is one mechanic as a whole (incidents, faith, the heat of a region, a space port). Its file lists:

- the feature assets the system is made of,
- the scenes that show it,
- the tags of other assets that take part in it,
- the Lua classes its panels read, where the game has them, and
- a few facts that say how it works.

[System patterns](system-patterns.md) describes each of Anno 117's systems in prose.

The stored files are plain JSON under `gamedata/data/patterns/<game>/kinds/<kind>.json` and
`gamedata/data/patterns/<game>/systems/<system>.json`. Each carries the build of the install it was read from.

## The command

```
anno-toolbox patterns <game> show   [--kind NAME] [--system NAME]
anno-toolbox patterns <game> update --src <install> [--kind NAME] [--system NAME]
anno-toolbox patterns <game> check  --src <install> [--kind NAME] [--system NAME]
```

`<game>` is `117`, `2070`, `1800` or `2205`.

- `show` lists the stored kinds and systems and needs no install.
- `update` rewrites the stored files from an install.
- `check` prints what drifted (blocks, links and tags that are new or gone, and the counts). It exits with 1 on a drift,
  which is how a game update shows.

`--kind` and `--system` take a name or an area and limit the command to those. If you give one of them alone, the command
leaves the other out. `--src` is the install folder, or the environment variable `ANNO117_DIR`, `ANNO2070_DIR`,
`ANNO1800_DIR` or `ANNO2205_DIR`. The command reads the systems' Lua class lists from [the Lua API list](../formats/lua-api.md)
when the checkout has it.

A kind or a system is a module of the package. The package finds it by its folder, so adding one needs no other file to
change.

## Anno 117: Pax Romana

83 kinds (83 with assets, 18,192 assets) and 28 systems, stored from the install `zz_patchfiles_302.rda`.

### The kinds

| Area | Kinds | Assets |
|---|---|---|
| actors | `actor-bird`, `actor-building-group`, `actor-inhabitant`, `actor-land-animal`, `actor-narrative-character`, `actor-pamsy-base`, `actor-third-person`, `actor-traffic-unit`, `actor-unit-class`, `effect-dummy`, `effect-effect`, `effect-visual-config`, `sequence-sequence`, `sequence-speech-bubble`, `sound-audio-spot`, `sound-visual-emitter` | 10,191 |
| buildings | `building-farm`, `building-field`, `building-harbor-yard`, `building-institution`, `building-kontor`, `building-monument`, `building-ornament`, `building-production`, `building-public`, `building-quay`, `building-repair`, `building-residence`, `building-slot-factory`, `building-street`, `building-tower`, `building-trader-harbor`, `building-warehouse`, `building-wonder`, `building-work-area` | 415 |
| goods | `goods-chain`, `goods-need`, `goods-population-group`, `goods-population-level`, `goods-product`, `item-effect`, `item-quest`, `item-target-pool`, `item-ui` | 1,264 |
| quests | `icon`, `notification`, `quest-entry`, `quest-infolayer`, `quest-objective-delivery`, `quest-objective-destroy`, `quest-objective-goto`, `quest-objective-pickup`, `quest-pool`, `quest-reward-pool`, `quest-storyline`, `quest-trigger`, `quest-trigger-level`, `text-pool` | 5,162 |
| units | `unit-attack-modifier`, `unit-attack-type`, `unit-land`, `unit-naval-object`, `unit-naval-ship`, `unit-ship-buff`, `unit-ship-configuration`, `unit-ship-element` | 354 |
| world | `world-difficulty-preset`, `world-fertility`, `world-fertility-set`, `world-island-gamedata`, `world-island-info`, `world-island-rd3d`, `world-map-template`, `world-map-type`, `world-participant-pirate`, `world-participant-rival`, `world-participant-trader`, `world-random-island`, `world-region`, `world-session`, `world-template-editor`, `world-template-gamedata`, `world-template-info` | 806 |

### The systems

| System | Area | What it is |
|---|---|---|
| `aqueducts` | aqueducts | Aqueducts: the feature, the producers, distributors and connectors, the slots, the ornamental aqueduct and the consumers |
| `city-status` | workforce | City status: the 105 levels a city reaches, what each does to the attributes, the incident intervals and the military takeover, and what reads the level |
| `construction-ai` | ai | Construction AI: how the rival builds its cities (the global balancing of placement scores, the construction categories and stamps, the rival's own rules) |
| `crafting` | items | Crafting: the units and ship modules that are built over time (a crafting time), the counter that counts them |
| `diplomacy` | diplomacy | Diplomacy: the states and treaties between participants, the actions a player or an AI takes, the reasons and impacts that move a relation, the conversations and the reputation |
| `diplomacy-ai` | ai | Diplomacy AI: the blocks of participants and diplomacy actions that decide how the computer players answer (the diplomacy block, the rival behaviours of an action, the participant groups) |
| `economy` | economy | The economy: money, the upkeep and the land tax, the income categories, the settlement rights, the statistics and the balance (starting credits, bankruptcy) |
| `faith` | faith | Faith: the belief attribute, the patrons and their devotion, the temples, the religion panel and the quests that set a religion |
| `festivals` | festivals | Festivals: the festival assets, the decisions taken at one, the parades and the wagons, and the festival lists of the beliefs |
| `incidents` | incidents | Incidents (fire, unrest, disease, tremors), the infections they spread, the city institutions that resolve them and the volcano's phases |
| `irrigation` | aqueducts | Irrigation: the feature, the propagation sources (land and marsh), the consumers and the buffs |
| `item-sockets` | items | Item sockets and storages: the objects that hold items (villas and guest houses with sockets, ships with slots, the island's item storage), what a buff adds, and the pickups that carry an item |
| `items` | items | Items: the item assets (specialists, captains, letters, resource packs, quest items, the profile's trophies), their rarity and niche, the effect they give, the action list of those with a panel, and the pools that hand them out |
| `military` | military | The military, land and naval: troops and ships, their attack types and elements, the ship modules and configurations, recruitment, camps, towers and walls, the buffs and the AI's asset groups |
| `military-ai` | ai | Military AI: the strength levels, attack targets and fleets of the participants that fight (the rival, the traders, the pirate, the emperors, the human's own land troops) |
| `notifications` | quests | Notifications: the messages the game shows (character, main, side, major banners, on-screen text), their types, tones, topics and archive, and who raises them |
| `participants` | ai | Participants: the profile assets of everyone who plays or owns something (the human, the rival, the traders, the pirate, the emperors, the narrative characters), their blocks and their colours |
| `population-needs` | population | Population and needs: the levels and groups of inhabitants, the residences, the needs a level asks for and the attributes they give, the buffs and conditions that touch them |
| `production` | production | Production: the factory buildings of every template, the chains that group them, the goods, the fertility and free areas they work on and the buffs that change their cycle |
| `quest-objectives` | quests | Quest objectives: the components a quest asks the player to complete (deliver, go to, destroy, select up, select, hold a status, set a religion), their conditions, rewards, starters and interaction windows |
| `quest-sequences` | quests | Quest sequences: the timed steps (a cue, a camera, a speech, a character notification, an action) of a story line, and the narrative sequence scene that plays them |
| `research-and-techs` | research | Research and techs: the tech tree and its categories, the feature unlocks that gate buildings, needs and options, and the conditions and actions that quests, triggers and buffs use to ask for or give an unlock |
| `romanization` | romanization | Romanization: the Roman against the native way of a region, what buildings and patrons add to it and the choice scene |
| `seasons` | seasons | Seasons and weather: the dry and flood seasons, their pool and the region's season config, the wind, and the ambient and rain fields a season shares with the volcano's phases |
| `storage-logistics` | production | Storage and logistics: the warehouses and harbour warehouses, the logistic node every goods building carries, the transporters, the distribution, the overflow storage and the storage panel |
| `story-lines` | quests | Story lines and quest pools: the graph that runs a quest (story line, quest line, quest entry), the pools that start story lines, the triggers that fire them and what they unlock |
| `trade-routes` | trade | Trade routes: the routes of the player's ships between stations, the trade piers and kontors, the traders of the participants (the active trade) and the goods that sell by themselves (the passive trade) |
| `workforce` | workforce | Workforce: the goods that are people, how a population level connects to one, the buildings that need it, the buffs that change it and the panel's display order |

## Anno 2070

99 kinds (99 with assets, 6,276 assets) and 14 systems, stored from the install `patch9`.

### The kinds

| Area | Kinds | Assets |
|---|---|---|
| ai | `ai-character`, `ai-faction`, `ai-player-profile`, `ai-resident-profile` | 64 |
| ark | `ark-ark`, `ark-ghost`, `ark-item`, `ark-upgrade` | 20 |
| buildings | `building-academy`, `building-eco`, `building-factory`, `building-farm`, `building-field`, `building-harbor`, `building-market`, `building-military`, `building-monument`, `building-ornament`, `building-propaganda`, `building-public`, `building-residence`, `building-simple`, `building-street`, `building-task-production`, `building-third-party`, `building-warehouse` | 320 |
| diplomacy | `diplomacy-action`, `diplomacy-choice`, `diplomacy-offer`, `diplomacy-world-patron` | 93 |
| disasters | `disaster-component`, `disaster-disaster`, `disaster-weather` | 70 |
| effects | `effect-ambient`, `effect-feedback-object`, `effect-flotsam`, `effect-infolayer`, `effect-target`, `effect-video` | 139 |
| items | `item-channel`, `item-combat`, `item-discovery-pool`, `item-economy`, `item-island`, `item-island-upgrade`, `item-quest`, `item-research`, `item-senate`, `item-stealth`, `item-vehicle`, `upgrade-global`, `upgrade-world-patron` | 1,173 |
| metagame | `meta-achievement`, `meta-cost`, `meta-daily-mission`, `meta-profile`, `meta-shop`, `meta-survey` | 746 |
| quests | `quest-chapter`, `quest-decision`, `quest-delivery`, `quest-escort`, `quest-explorer`, `quest-helper`, `quest-hunt`, `quest-island`, `quest-item`, `quest-mail`, `quest-mapping`, `quest-mission`, `quest-puzzle`, `quest-race`, `quest-reaction`, `quest-recovery`, `quest-relation`, `quest-rescue`, `quest-reward`, `quest-scenario` | 2,675 |
| texts | `text-character-audio`, `text-line`, `text-mail-body`, `text-tooltip` | 525 |
| units | `unit-aircraft`, `unit-animal`, `unit-projectile`, `unit-quest-roamer`, `unit-resident`, `unit-simple`, `unit-submarine`, `unit-trading-ship`, `unit-treasure-hunter`, `unit-warship` | 332 |
| world | `world-balancing`, `world-escort-station`, `world-explorable`, `world-introduction`, `world-nature`, `world-object`, `world-resource` | 119 |

### The systems

| System | Area | What it is |
|---|---|---|
| `ark` | ark | The Ark: the player's floating headquarters, its looks and slots, the holds and sockets, the goods import, the quests held at it and the faction career that unlocks its upgrades |
| `council` | council | Council: the Senate's votes and effects, the propaganda buildings and their channels, the World Council's patron actions and the balancing of the vote multipliers and the morale blockers |
| `diplomacy` | diplomacy | Diplomacy: the treaty of war and peace, the characters' action lists and diplomacy points, the 46 paid actions and their choices, the rivals' wars, the take-over of towns, the quests that declare war or offer peace and the reactions of the third parties |
| `disasters` | disasters | Disasters: the disaster assets and their components, the storms, the tornado and the tsunami, the balancing that starts them, the buildings that fight or cause them and the items that change the odds |
| `eco-balance` | eco-balance | Eco balance: the island's environment account, the borders of its states, the buildings, items and disasters that change it, the fertility and pollution it drives and the setup's island mix |
| `energy` | energy | Energy: the island's energy account, the shortage curve of the balancing, the plants and transmitters that make it, the buildings that draw it and the items that change both |
| `factions-licenses` | factions | Factions and licenses: the three factions as levels and leaders, what a faction needs and unlocks, the faction joins, the license currency in every price and reward, and the Kontor warehouse chain |
| `meta-game` | metagame | Meta game: the achievements and their counters, the profile's portraits, titles and colours, the surveys, the shop, the daily missions, the world events with their worldwide progress and the conquest chapters |
| `military` | military | Military: the war ships, submarines and flying units, the military buildings and turrets, the airfields and their fuel, the projectiles, the fleet cap and the items that fight, shield, hide, board or mine |
| `population-needs` | population | Population and needs: the homes and their resident counts, the demand per ware and need category, the city sizes and quotas, the morale caps, the taxes and the channels, public buildings and items that change them |
| `quests` | quests | Quests: the quest frame and its twenty families, the characters' quest groups, the schedule and the rewards of the balancing, the reward assets and pools, the missions, the chapters and the mails |
| `research-academy` | research | Research and the academy: the three research buildings and what their assortments sell, the research projects and the discovery pools they draw from, the cost block every item carries and the upgrades that speed it up |
| `trade` | trade | Trade: the base prices and their limits, the trade slots of a warehouse, the third-party traders with their percentages and stock, the merchant fleets of the leaders, the black market trader and the Raider, the ship sales and the diplomacy that changes a price |
| `underwater` | underwater | Underwater: the world layer and clime, the underwater twins of the warehouse, the streets and the energy transmitter, the submarines that dive and found them, the underwater production buildings and resources, the black smokers and the camera's submerged values |

## Anno 1800

109 kinds (109 with assets, 96,102 assets) and 26 systems, stored from the install `build 4be99e011301` (the checksum of its asset list).

### The kinds

| Area | Kinds | Assets |
|---|---|---|
| meta | `account-reward`, `achievement`, `cosmetic`, `game-setup`, `participant-profile`, `scenario` | 1,049 |
| texts | `audio-line`, `error-message`, `help-topic`, `sound-config`, `text-line` | 67,144 |
| effects | `buff-festival`, `buff-forward`, `buff-guildhouse`, `buff-harbor-office`, `buff-other`, `buff-townhall`, `buff-vehicle`, `effect-container` | 1,018 |
| buildings | `building-culture`, `building-dockland`, `building-factory`, `building-farm`, `building-field`, `building-free-area`, `building-harbor`, `building-heater`, `building-institution`, `building-irrigation`, `building-module`, `building-ornament`, `building-permit`, `building-powerplant`, `building-residence`, `building-service`, `building-simple`, `building-street`, `building-work-area` | 2,035 |
| expeditions | `expedition-decision`, `expedition-event`, `expedition-expedition`, `expedition-option`, `expedition-other` | 4,039 |
| features | `feature-config`, `feature-construction`, `feature-economy`, `feature-engine`, `feature-infrastructure`, `feature-military`, `feature-research`, `feature-trade` | 638 |
| units | `feedback-object`, `unit-airship`, `unit-animal`, `unit-feedback`, `unit-projectile`, `unit-resident`, `unit-specialist`, `unit-trade-ship`, `unit-vehicle`, `unit-war-ship` | 2,166 |
| economy | `fertility`, `good-product`, `monument-event`, `population-group`, `progress-unlock`, `recipe` | 1,415 |
| incidents | `incident-config`, `incident-incident` | 51 |
| items | `item-active`, `item-config`, `item-culture`, `item-fluff`, `item-guildhouse`, `item-harbor-office`, `item-quest`, `item-table`, `item-townhall`, `item-vehicle` | 2,300 |
| newspaper | `newspaper-article`, `newspaper-config`, `newspaper-image`, `newspaper-tracker` | 908 |
| quests | `quest-decision`, `quest-delivery`, `quest-diving-bell`, `quest-object`, `quest-objective-other`, `quest-quest`, `quest-reward`, `quest-sea`, `quest-state`, `quest-trigger`, `quest-tutorial` | 9,627 |
| ui | `ui-config`, `ui-cursor`, `ui-icon`, `ui-notification`, `ui-object-menu`, `ui-popup`, `ui-scene` | 1,661 |
| world | `world-blocker`, `world-camera`, `world-effect`, `world-island`, `world-map`, `world-object`, `world-season`, `world-session` | 2,051 |

### The systems

| System | Area | What it is |
|---|---|---|
| `airships` | airships | Airships: the airships and war airships with their bombarder and item replacer, the airship platform with its post, item transfer and workforce transfer modules, the points and the military feature |
| `attractiveness` | tourism | Attractiveness: the island's score from its buildings, nature and events, the named levels, the buffs that raise it and everything that reads it |
| `build-permits` | permits | Build permits: the buildings that stay locked until a permit is earned, their groups, sources and the places that hand them out |
| `diving-bell` | diving | The diving bell: the ship that dives, the treasure objects it selects up, the sonar that finds them and the quest lines that use them |
| `eco-balance` | eco | Eco balance: the balancing of the three qualities, the providers on buildings and ruins, the monoculture of the farms, the buffs and items that change it, the counters, the incident and the look, and the panel |
| `electricity` | electricity | Electricity: the power plants and their range, the buildings that are electrified, the wires and poles, the upgrades and the warnings |
| `expeditions` | expeditions | Expeditions: the feature, the expeditions and their slots, events and event pools, decisions, options and map options, threats, bribes and trades, the attributes of ships and items that decide them and the overview |
| `fertilities-and-lodes` | lodes | Fertilities and lodes: the goods an island's ground supports, the sets that assign fertilities and mine slots to an island, the regions' allowed lists and the buildings' needs |
| `harbors` | harbors | Harbors: the warehouses, landing stages and depots with their loading piers, the docklands and their modules, the shipyard, the visitor piers, the harbor office and the scenes |
| `heat` | heat | Heat: the heater and its range, the buildings and homes that need warmth, the heat pipes, the upgrades and the warnings |
| `hostile-takeover` | influence | The hostile takeover: buying shares of an island with influence, the price terms, the AI's behaviour, the military takeover beside it |
| `influence` | influence | Influence: the capacity a player earns from buildings, the costs ships, modules and offices spend, and the category buffs the spent influence gives |
| `irrigation` | water | Irrigation: the feature, the sources and the fertilizer base, the pipes, the farms and fields that need water, the buffs, the quests that count it and the water a city building needs |
| `items-by-building` | items | Items by building: the items of the guild house, town hall, culture buildings, harbor office and ships, the active items, the item sets and tables, and the upgrade blocks each carries |
| `monument-events` | monuments | Monument events: the timed exhibitions a finished monument hosts, their goods and workforce, the attractiveness they build and the rewards (build permits) it buys |
| `monuments` | monuments | Monuments: the multi-phase buildings that take goods and workforce, their construction news and the places where they count (victory, AI, quests) |
| `newspaper` | newspaper | Newspaper: the balancing, the articles and special editions, their pictures and effect icons, the needs satisfaction news, the trackers and the article list, and what quests and incidents say to it |
| `palace` | influence | The palace: the unique building with its modules, its five ministries with their attractiveness-gated effects, paragon levels and decrees |
| `participants-and-diplomacy` | participants | Participants and diplomacy: the profile templates of every kind of participant, the message sets that speak for them, the diplomacy configuration and the AI blocks |
| `pollution` | pollution | The older pollution: a flag on heavy buildings, the happiness it costs and the conditions and cards that read it |
| `railway-and-buses` | railway | Railway and buses: the railway feature, the freight station and the rails, the bus stop, the buildings and the goods that a bus supplies, and the quests and the construction AI that know them |
| `research-centre` | research | Research centre and item crafting: the research feature, its subcategories and Godlike tiers, the centre and the crafters, the craftable items and their costs, the research and the crafting scenes |
| `scenarios-and-campaign` | scenarios | Scenarios and the campaign: the scenario descriptions and their milestone, badge and victory triggers, the workshop, the campaign's chapters, objects and unlocks |
| `tourism` | tourism | Tourism: the visitors an attractive island draws, the visitor pier, the specialists they bring, and the restaurants, malls and hotel |
| `treasure-maps` | diving | Treasure maps: the items that start a treasure quest in a session, the map's quality and hint, and the quest kind that shows the dig |
| `workforce` | workforce | Workforce: the goods that are people, how a population level produces them, the buildings that need them, the buffs that change it, the transfer between islands and the menu that spreads it |

## Anno 2205

113 kinds (113 with assets, 28,448 assets) and 32 systems, stored from the install `1.8.3741.13270 data18`.

### The kinds

| Area | Kinds | Assets |
|---|---|---|
| audio | `audio-bank`, `audio-music`, `audio-sound`, `audio-text`, `audio-text-pool`, `audio-video` | 14,107 |
| buildings | `building-connection`, `building-distribution`, `building-energy`, `building-factory`, `building-module`, `building-ornament`, `building-public`, `building-residence`, `building-shield`, `building-slot`, `building-slot-factory`, `building-spaceport`, `building-storage`, `building-street`, `building-third-party` | 569 |
| economy | `economy-balancing`, `economy-espionage`, `economy-fertility`, `economy-module-pool`, `goods-goods`, `goods-need`, `goods-population-group`, `goods-population-level` | 204 |
| events | `event-object`, `event-session`, `event-stationary` | 87 |
| items | `item-crafting`, `item-fleet`, `item-package`, `item-trade-route-vehicle` | 49 |
| metagame | `meta-achievement`, `meta-counter-pool`, `meta-decision`, `meta-dominance`, `meta-profile`, `meta-progress`, `meta-store`, `meta-target`, `meta-trigger`, `meta-vote` | 825 |
| military | `military-difficulty`, `military-group`, `military-rules` | 125 |
| orbit | `orbit-building` | 20 |
| quests | `quest-counter-measure`, `quest-dominance`, `quest-event`, `quest-main`, `quest-object-pool`, `quest-optional`, `quest-other`, `quest-pool`, `quest-reward-pool`, `quest-session-story`, `quest-session-story-line` | 1,878 |
| questobjects | `questobject-collectable`, `questobject-destructible`, `questobject-draggable`, `questobject-project`, `questobject-scanner`, `questobject-visual` | 526 |
| reactor | `reactor-central-tech` | 16 |
| scenery | `scenery-area`, `scenery-camera`, `scenery-feedback-object`, `scenery-prop`, `scenery-sound-emitter` | 452 |
| science | `science-building-effect`, `science-dominance-effect`, `science-effect`, `science-research`, `science-sector-effect`, `science-upgrade-pool` | 420 |
| sessions | `session-earth`, `session-marker`, `session-meta`, `session-moon`, `session-orbit`, `session-polar`, `session-region`, `session-sector`, `session-spawn-area` | 352 |
| actions | `special-action`, `special-action-upgrade`, `status-effect` | 116 |
| testdata | `test-error`, `test-object` | 32 |
| texts | `text-line`, `text-no-loca`, `text-pool` | 7,235 |
| ui | `ui-cursor`, `ui-feedback`, `ui-frame`, `ui-icon`, `ui-info-tip`, `ui-infolayer-icon`, `ui-interaction-feedback`, `ui-minimap-dot`, `ui-notification` | 1,034 |
| units | `unit-animal`, `unit-attacker`, `unit-inhabitant`, `unit-projectile`, `unit-quest-giver`, `unit-simple-vehicle`, `unit-support`, `unit-upgrade` | 401 |

### The systems

| System | Area | What it is |
|---|---|---|
| `achievements-store` | interface | Achievements and the store: the achievements with their points and triggers, the reward tiers, the Ubisoft account's actions, products and rewards |
| `building-modules` | modules | Building modules and their limits: the modules a factory grows by, the pools they are offered from, the slots and the levels that open them |
| `central-tech-unit` | orbit | The Moon's central tech unit: four stages of one structure and six reactors that are restored by quests |
| `difficulty` | corporations | Difficulty: the settings with a level each, the presets that select the levels, the points a level costs and the permission to raise a setting during a game |
| `distribution-centers` | ports | Distribution centers: the free base supply of a session (Credits, Energy, Workforce by supply level), its logistic base and its shield |
| `dominance` | dominance | Dominance: the industry a corporation holds, the effects that dominance gives, the difficulty switches and the quests that win or lose it |
| `economic-warfare` | dominance | Economic warfare: the share market, the corporation's levels, the influence it earns and the scaling of the AI corporations |
| `energy` | energy | Energy: the Energy good, the plants and projects that make it, the buildings that pay it, the session's balance and the signs of a shortage |
| `energy-transfer` | energy | Energy transfer: the energy routes between sessions, the space port that allows them, the interface of a route and the limits |
| `espionage` | dominance | Espionage: the agents, the security levels of a corporation and the five actions the player can run against it |
| `event-sessions` | events | Event sessions: the sector that offers them, the session per difficulty, the win conditions and rewards, the quests and the objects that live only in them |
| `goods-economy` | goods | Goods and the economy of a session: the goods and their trade values, the storage buildings and the logistic coverage, the central storage of a region, the corporation-wide goods and the world market |
| `military` | military | Military: the enemy groups, the difficulty pools that choose them, the military in a session and the goods a raid steals |
| `notifications-feedback-tips` | interface | Notifications, the traffic feedback of a city, info tips and the icons of the info layer |
| `orbit` | orbit | The orbital station: the base, the modules, the laboratories that turn astronauts into knowledge, the heat they give off and the configuration that places them |
| `other-corporations` | corporations | The other corporations: the profiles and their levels, the share market, the bidding factors and the decision tables that choose an auction or an attack |
| `population-needs` | population | Population and needs: the levels and groups of residents, the homes, the basic and the consumption needs, the satisfaction levels and what the residents give |
| `quest-logic` | quests | Quest conditions and actions: the templates a pre-condition list, a win condition and an action list are made of, and the triggers that run them |
| `quest-objects` | quests | Quest objects: what a quest puts on the map (visible, hidden, walking, to collect, to drag, to destroy, to scan), the quest givers and the beacons |
| `quest-pools` | quests | Quest pools: the pools that choose which quest is offered, the pools of rewards and of objects, and the pools of spawn areas |
| `quests` | quests | Quests: the quest families, the Quest, QuestOptional and Reward blocks, the starters and the messages |
| `science` | science | Science: the researches by industry and tier, their corporation, building and vehicle effects and the pools an effect works on |
| `sector-effects` | sectors | Sector effects: the permanent and the temporary effects of a sector, the military ones, and the upgrades and conditions they carry |
| `sector-projects` | sectors | Sector projects: the balance, pickup and ornamental projects a story quest hands over, and the states of an ornamental one |
| `sectors` | sectors | Sectors: the places of the world map, the sessions each may be played in, what it starts with and its warehouse limit |
| `session-story` | quests | Session story: the story quests of a session (with a place on the map), their quest lines and what they hand over |
| `spaceports` | ports | Space ports: the port of a session in its levels, what an upgrade costs, which sessions it may send to and the sector that starts with one |
| `special-actions` | military | Special actions: the actions of an event fleet, their upgrades and charges, the status effects and the vehicle and projectile upgrades |
| `trade-routes` | trade | Trade routes of goods: the traders of the world market, the route vehicles and their items, the route feedback of a session, the duration and the limits of a route |
| `unlocks-progress` | unlocks | Unlocks and progress: the Locked block, the progress levels, the intermediate levels and the corporation's, the triggers that unlock assets and the unlock tree |
| `voting` | voting | Voting: the five voting options, the permits of the voting modules, the world market and cost effects of a vote and the bribes |
| `workforce` | energy | Workforce: the Workforce good, the residents that make it, the buildings that pay it and the session's balance |

## Limits

- A pattern says what the game's own assets look like. It doesn't say that the engine accepts an asset that follows it.
  Only the game can tell you that.
- A sheet is read from one install at one build. A game without a DLC has fewer assets in the same kinds. Run `check`
  after an update to see what moved.
- A system lists what takes part in a mechanic, not every value of it. Its facts are short notes in plain words, not a
  complete rule set.
- The kinds of a game are a grouping of its templates. `show` lists the groups, and the sheet leaves out a template that
  is in no kind.

Next: [File formats](../formats/README.md). See also: [The Assets app](../apps/asset-editor.md), [The Toolbox: a user's guide](../start/suite.md).
