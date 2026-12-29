"""Stand-ins for the island balance: a balancing file, 2070 assets, a GUID allocator and a buff source."""

from __future__ import annotations

from annotoolbox.sources.assetdb import SAsset

BALANCING = """<X><Balancing>
<Energy><Groups><Item><Buildings /></Item></Groups></Energy>
<Energy><WarningLevel>110</WarningLevel><CooldownLevel>100</CooldownLevel><MaxEffectLevel>30</MaxEffectLevel>
<ShortageMaxProductivityFactor>25</ShortageMaxProductivityFactor><ShortageMinProductivityFactor>100</ShortageMinProductivityFactor>
<ProductivityPercentPerSecond>4096</ProductivityPercentPerSecond><ShortageMaxProductionTimeFactor>500</ShortageMaxProductionTimeFactor></Energy>
<EcoBalance><EnvironmentalStateBorders /><Pollution /></EcoBalance>
<EcoBalance><EnvironmentalStateBorders>
<Neutral><MinEcoBalance>-24</MinEcoBalance></Neutral><Outstanding><MaxEcoBalance>499</MaxEcoBalance><MinEcoBalance>50</MinEcoBalance></Outstanding>
<Alarming><MaxEcoBalance>-200</MaxEcoBalance><MinEcoBalance>-499</MinEcoBalance></Alarming>
<Perfect><MaxEcoBalance>999</MaxEcoBalance><MinEcoBalance>500</MinEcoBalance></Perfect>
<Disastrous><MaxEcoBalance>-500</MaxEcoBalance><MinEcoBalance>-999</MinEcoBalance></Disastrous>
<Promising><MaxEcoBalance>49</MaxEcoBalance><MinEcoBalance>1</MinEcoBalance></Promising>
<Critical><MaxEcoBalance>-25</MaxEcoBalance><MinEcoBalance>-199</MinEcoBalance></Critical>
</EnvironmentalStateBorders>
<EnvironmentalStateFactor><Big><Factor>4096</Factor></Big><Medium><Factor>4096</Factor></Medium></EnvironmentalStateFactor>
<FertilityCorruption><EcoFertility><Values>
<Item><EcoBalance>-499</EcoBalance><Productivity>25</Productivity></Item>
<Item><EcoBalance>-24</EcoBalance><Productivity>100</Productivity></Item><Item><Productivity>100</Productivity></Item>
<Item><EcoBalance>500</EcoBalance><Productivity>175</Productivity></Item></Values></EcoFertility>
<TycoonFertility><Values><Item><EcoBalance>-500</EcoBalance><Productivity>50</Productivity></Item></Values></TycoonFertility>
</FertilityCorruption>
<Pollution><Item><pollution>4096</pollution><ecoBalance>-100</ecoBalance></Item><Item><pollution>2048</pollution></Item>
<Item><pollution>40</pollution><ecoBalance>100</ecoBalance></Item></Pollution>
<MinOverlapFactor>35</MinOverlapFactor><PollutionFadeTime>30000</PollutionFadeTime>
<FertilityBehaviour><Rice><corruption>TycoonFertility</corruption></Rice></FertilityBehaviour>
</EcoBalance>
<TaxData><Ecos1><TaxPerMinuteAnd100Residents /><DemandQuoteEcoFactor>
<Perfect><Factor>2867</Factor></Perfect><Outstanding><Factor>3072</Factor></Outstanding><Disastrous><Factor>6553</Factor></Disastrous>
</DemandQuoteEcoFactor></Ecos1></TaxData>
</Balancing></X>"""

NEWS_TEXTS = {
    2000000: '<div class="newsheader"><div class="newsname">Electricity shortage</div></div><div class="newsbody">'
    "Electricity shortage on following Islands:<br />[LOW_ENERGY_ISLAND_LIST]</div>",
    2000010: '<div class="newsname">Climbing Ecobalance</div><div class="newsbody">Improved: [MSGQUEUE_CITYNAME]</div>',
}


def balance_asset(guid, template, maintenance=None, **values):
    """A 2070 building asset with a ``MaintenanceCost`` block."""
    vals = {"MaintenanceCost": maintenance or {}, **values}
    return SAsset(guid=guid, name=f"a{guid}", template=template, group=(), values=vals, source="x")


class FakeGuids:
    """A GUID allocator that numbers new keys one after another."""

    def __init__(self):
        self.mapping, self._next = {}, 2070009000

    def get(self, key, is_listed=True):
        if key not in self.mapping:
            self.mapping[key], self._next = self._next, self._next + 1
        return self.mapping[key]
