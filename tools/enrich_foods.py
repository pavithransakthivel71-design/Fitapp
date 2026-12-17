"""
Builds static/foods.json: tags the original foods and adds regional Indian dishes.

Each row: [name, serving, kcal, protein, carbs, fat, category, region, tags, unit]
  region  All India | South | North | Bengali | Gujarati | Maharashtrian | North-East
  tags    v veg, e contains egg, n meat/fish, g vegan, o onion/garlic as usually cooked,
          r root vegetables, f suits Hindu vrat fasts, h high glycaemic, l low glycaemic, c caffeine
  unit    k katori dish, r roti, d drink in a glass, c cooked rice in a cup, '' pieces/other
Values are estimates for a typical home serving (restaurant portions are larger).
They are not taken from the IFCT tables, whose licence does not allow copying them here.
Run: python tools/enrich_foods.py  (reads tools/foods_base.json, writes static/foods.json)
"""
import json, re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
base = json.loads((ROOT / "tools" / "foods_base.json").read_text(encoding="utf-8"))

def has(n, pat):
    return re.search(pat, n, re.I) is not None

NONVEG = r"chicken|mutton|fish|prawn|tuna|keema|meat|shawarma"
EGG = r"\begg|omelette"
DAIRY = (r"milk|paneer|curd|dahi|yogurt|lassi|chaas|buttermilk|ghee|butter|cheese|kheer|whey|ice cream|rasgulla|"
         r"gulab jamun|kadhi|makhani|naan|cornflakes|muesli|chai|coffee with|pizza|pasta|sandwich|burger|biscuit|"
         r"protein bar|protein shake|dark chocolate|besan ladoo|pav bhaji")
ONION = (r"dal tadka|makhani|rajma|chole|sambar|rasam|palak|butter masala|matar paneer|paneer bhurji|aloo gobi|bhindi|"
         r"bharta|mixed veg|aloo sabzi|soya chunks curry|curry|biryani|pulao|poha|upma|masala dosa|uttapam|medu vada|"
         r"chilla|kachumber|samosa|pakora|bhel|pani puri|pav bhaji|vada pav|burger|pizza|momos|shawarma|noodles|fried rice|"
         r"manchurian|paneer tikka|chicken tikka|tandoori|butter chicken|egg bhurji|omelette|kachori|aloo paratha")
ROOT_VEG = r"aloo|potato|sweet potato|samosa|vada pav|pav bhaji|french fries|chips|masala dosa|pani puri|bhel|kachori"
VRAT = (r"banana|apple|orange|mango|papaya|watermelon|grapes|pomegranate|guava|chikoo|pear|dates|^milk|curd|greek yogurt|"
        r"buttermilk|sweet lassi|paneer$|low-fat paneer|almonds|walnuts|cashews|peanuts|makhana|sweet potato|coconut water|"
        r"cucumber")
HIGH = (r"white rice|jeera rice|veg pulao|lemon rice|white bread|naan|bhatura|puri|cornflakes|poha|idli|plain dosa|rava dosa|"
        r"upma|instant noodles|aloo|jalebi|gulab jamun|rasgulla|sugarcane|cola|watermelon|orange juice|chips|french fries|"
        r"kheer|ladoo|biryani|sweet lassi|pav bhaji|vada pav|samosa|kachori|ice cream|beer|fried rice|hakka|pizza|burger")
LOW = (r"toor dal|moong dal|dal tadka|rajma|chole|sprouts|soya|paneer|egg|chicken|fish|mutton|prawn|tuna|almonds|walnuts|"
       r"peanuts|chia|flax|curd|greek yogurt|milk|apple|pear|guava|orange$|salad|cucumber|boiled vegetables|chilla|"
       r"roasted chana|buttermilk|tofu|whey")
CAFF = r"chai|coffee|green tea|cola"

REGION = {
    "South": r"idli|dosa|uttapam|medu vada|pongal|sambar|rasam|curd rice|lemon rice|upma",
    "North": r"paratha|naan|bhatura|chole|rajma|makhani|butter chicken|butter masala|palak paneer|matar paneer|"
             r"bharta|chicken tikka|tandoori|kachori|lassi|kadhi|paneer tikka",
    "Gujarati": r"thepla|dhokla",
    "Maharashtrian": r"poha|vada pav|pav bhaji|bhel",
    "Bengali": r"rasgulla",
    "North-East": r"momos",
}

def unit_for(name, serving, cat):
    s = serving.lower()
    if has(name, r"roti|phulka|chapati|paratha|thepla|bhakri|rotla") and not has(name, r"aloo|paneer|gobi|methi"):
        return "r"
    if s.startswith("1 katori"):
        return "k"
    if s.startswith("1 glass"):
        return "d"
    if cat == "Breads & rice" and s.startswith("1 cup"):
        return "c"
    return ""

def auto_tags(name, cat):
    t = set()
    if cat == "Non-veg" or has(name, NONVEG):
        t.add("n")
    elif has(name, EGG):
        t.add("e")
    else:
        t.add("v")
        if not has(name, DAIRY):
            t.add("g")
    if has(name, ONION) or "n" in t:
        t.add("o")
    if has(name, ROOT_VEG):
        t.add("r")
    if "v" in t and "o" not in t and has(name, VRAT) and not has(name, r"chips|fries|aloo sabzi|aloo gobi|aloo paratha|rice|thali|meals|raita|kadhi|lassi"):
        t.add("f")
    if has(name, HIGH) and not has(name, r"brown rice"):
        t.add("h")
    elif has(name, LOW):
        t.add("l")
    if has(name, CAFF):
        t.add("c")
    return "".join(sorted(t))

out, seen = [], set()
for n, s, k, p, c, f, cat in base:
    reg = next((r for r, pat in REGION.items() if has(n, pat)), "All India")
    out.append([n, s, k, p, c, f, cat, reg, auto_tags(n, cat), unit_for(n, s, cat)])
    seen.add(n.lower())

# name | serving | kcal | protein | carbs | fat | category | region | tags
NEW = """
Ragi dosa|1|120|3|22|2|Breakfast|South|vg
Neer dosa|1|90|2|19|1|Breakfast|South|vgh
Pesarattu|1|150|8|20|4|Breakfast|South|vgol
Set dosa|1|110|3|21|2|Breakfast|South|vgh
Appam|1|120|2|24|2|Breakfast|South|vgh
Idiyappam|2 pieces|150|3|33|1|Breakfast|South|vgh
Puttu|1 piece (100 g)|170|3|36|2|Breakfast|South|vg
Kerala parotta|1|290|5|38|13|Breads & rice|South|vh
Rava idli|2 pieces|180|5|28|5|Breakfast|South|v
Kuzhi paniyaram|5 pieces|200|5|30|7|Breakfast|South|vgo
Adai|1|190|9|26|5|Breakfast|South|vgol
Akki roti|1|180|3|34|4|Breakfast|South|vgo
Mangalore buns|1|210|4|32|8|Breakfast|South|vh
Bisi bele bath|1 bowl (250 g)|330|10|52|9|Breads & rice|South|vo
Vangi bath|1 cup|250|5|40|8|Breads & rice|South|vgoh
Puliyogare / tamarind rice|1 cup|280|5|45|9|Breads & rice|South|vgh
Coconut rice|1 cup|290|5|40|12|Breads & rice|South|vgh
Tomato rice|1 cup|250|5|42|7|Breads & rice|South|vgoh
Sambar rice|1 bowl (250 g)|300|9|52|6|Breads & rice|South|vgo
Rasam rice|1 bowl (250 g)|250|5|48|4|Breads & rice|South|vgoh
Avial|1 katori|180|4|14|12|Dal & curries|South|vr
Poriyal (beans or cabbage)|1 katori|110|3|9|7|Veg & salads|South|vgl
Kootu|1 katori|160|7|18|7|Dal & curries|South|vgl
Thoran|1 katori|120|3|10|8|Veg & salads|South|vgl
Andhra pappu (dal with greens)|1 katori|170|9|22|5|Dal & curries|South|vgol
Sundal (chickpea)|1 katori (100 g)|170|8|24|4|Snacks|South|vgl
Ragi mudde|1 ball (150 g)|180|4|38|1|Breads & rice|South|vg
Ragi malt|1 glass|150|5|26|3|Drinks|South|v
Coconut chutney|2 tbsp (30 g)|70|1|3|6|Veg & salads|South|vg
Tomato chutney|2 tbsp (30 g)|30|1|4|1|Veg & salads|South|vgo
Chicken 65|6 pieces (150 g)|330|28|10|20|Non-veg|South|no
Chettinad chicken curry|1 katori|280|24|8|17|Non-veg|South|no
Kerala fish curry|1 katori|220|22|6|12|Non-veg|South|nol
Hyderabadi chicken biryani|1 plate (350 g)|600|28|70|22|Non-veg|South|noh
Hyderabadi mutton biryani|1 plate (350 g)|650|30|68|28|Non-veg|South|noh
Kerala egg roast|2 eggs with gravy|260|14|10|18|Non-veg|South|eo
Rava kesari|1 katori (100 g)|300|3|45|12|Sweets|South|vh
Semiya payasam|1 katori|230|6|35|7|Sweets|South|vh
Mysore pak|1 piece (30 g)|160|2|15|10|Sweets|South|vh
Banana chips|30 g|160|1|17|10|Snacks|South|vgh
Murukku|30 g|150|3|18|8|Snacks|South|vgh
Filter coffee|1 tumbler (150 ml)|70|2|9|3|Drinks|South|vc
Chole bhature|1 plate (2 bhature)|650|18|80|30|Eating out|North|voh
Amritsari kulcha|1|320|8|48|10|Breads & rice|North|vorh
Sarson ka saag|1 katori|160|5|10|11|Veg & salads|North|vol
Makki ki roti|1|160|3|26|5|Breads & rice|North|vg
Rajma chawal|1 plate|420|14|70|8|Breads & rice|North|vgo
Kadhi chawal|1 plate|380|10|58|11|Breads & rice|North|vh
Dal baati|2 baati with dal|600|16|70|28|Breads & rice|North|vo
Gatte ki sabzi|1 katori|220|8|16|14|Dal & curries|North|vo
Laal maas|1 katori|330|24|6|23|Non-veg|North|no
Rogan josh|1 katori|300|24|6|20|Non-veg|North|no
Aloo puri|1 plate (2 puri)|450|8|55|22|Breakfast|North|vgorh
Paneer tikka masala|1 katori|300|14|12|22|Dal & curries|North|vo
Kadai paneer|1 katori|290|14|12|21|Dal & curries|North|vo
Shahi paneer|1 katori|330|13|13|25|Dal & curries|North|vo
Malai kofta|1 katori (2 kofta)|350|8|20|26|Dal & curries|North|vor
Dum aloo|1 katori|230|4|26|13|Dal & curries|North|vgorh
Aloo methi|1 katori|170|3|20|9|Veg & salads|North|vgor
Panchmel dal|1 katori|190|10|25|6|Dal & curries|North|vgol
Kala chana curry|1 katori|200|10|28|6|Dal & curries|North|vgol
Lobia curry|1 katori|180|10|26|4|Dal & curries|North|vgol
Bedmi puri|1|130|3|14|7|Breakfast|North|vgh
Methi paratha|1|200|5|28|8|Breads & rice|North|vg
Gobi paratha|1|270|6|38|11|Breads & rice|North|vg
Missi roti|1|140|5|22|4|Breads & rice|North|vgl
Bajra roti|1 (40 g)|140|4|26|2|Breads & rice|North|vgl
Jowar roti / bhakri|1 (40 g)|130|4|27|1|Breads & rice|Maharashtrian|vgl
Tandoori roti|1|150|5|30|1|Breads & rice|North|vg
Salted lassi|1 glass|120|6|10|5|Drinks|North|vfl
Rabri|1 katori (100 g)|280|8|30|14|Sweets|North|vh
Gajar halwa|1 katori (100 g)|260|4|32|13|Sweets|North|vrh
Moong dal halwa|1 katori (100 g)|400|8|40|24|Sweets|North|vh
Kulfi|1 stick (60 g)|160|4|18|8|Sweets|North|vh
Chicken tikka masala|1 katori|300|24|10|18|Non-veg|North|no
Keema matar|1 katori|300|22|10|19|Non-veg|North|no
Lucknowi mutton biryani|1 plate (350 g)|620|28|70|25|Non-veg|North|noh
Paneer kathi roll|1|420|16|45|20|Eating out|North|vo
Dahi bhalla|1 plate (2 vada)|300|10|38|11|Snacks|North|vh
Aloo tikki chaat|1 plate|350|6|45|16|Snacks|North|vorh
Raj kachori|1|450|10|55|21|Snacks|North|vorh
Papdi chaat|1 plate|330|7|40|15|Snacks|North|vorh
Machher jhol|1 katori|200|20|6|10|Non-veg|Bengali|nor
Shorshe ilish|1 piece with gravy (150 g)|330|22|4|25|Non-veg|Bengali|n
Chingri malai curry|1 katori|300|20|8|21|Non-veg|Bengali|no
Kosha mangsho|1 katori|340|24|8|23|Non-veg|Bengali|no
Doi maach|1 katori|260|22|6|16|Non-veg|Bengali|no
Kolkata fish fry|1 piece|280|15|18|16|Non-veg|Bengali|neo
Aloo posto|1 katori|220|4|22|13|Veg & salads|Bengali|vgr
Shukto|1 katori|150|4|14|9|Veg & salads|Bengali|vr
Cholar dal|1 katori|200|9|26|6|Dal & curries|Bengali|vgl
Begun bhaja|2 slices|150|1|8|13|Veg & salads|Bengali|vg
Luchi|1 (25 g)|110|2|12|6|Breads & rice|Bengali|vgh
Bengali khichuri|1 bowl (250 g)|320|10|48|9|Breads & rice|Bengali|v
Labra|1 katori|140|3|16|7|Veg & salads|Bengali|vgr
Mochar ghonto|1 katori|170|4|18|9|Veg & salads|Bengali|vr
Chhanar dalna|1 katori|260|13|12|18|Dal & curries|Bengali|vr
Ghugni|1 katori|200|9|28|6|Snacks|Bengali|vgol
Jhalmuri|1 cone (50 g)|200|5|30|7|Snacks|Bengali|vgo
Chicken kathi roll|1|450|22|45|20|Eating out|Bengali|no
Egg roll|1|380|13|40|19|Eating out|Bengali|eo
Mishti doi|1 katori (100 g)|160|4|25|4|Sweets|Bengali|vh
Sandesh|1 piece (30 g)|110|3|15|4|Sweets|Bengali|v
Rasmalai|1 piece with milk|180|5|22|8|Sweets|Bengali|vh
Patishapta pitha|1|150|3|22|6|Sweets|Bengali|vh
Khandvi|6 pieces (100 g)|160|6|16|8|Snacks|Gujarati|vl
Khaman|4 pieces (100 g)|170|6|24|5|Snacks|Gujarati|vg
Handvo|1 piece (100 g)|200|7|26|8|Snacks|Gujarati|v
Undhiyu|1 katori|250|6|24|15|Veg & salads|Gujarati|vgr
Gujarati dal|1 katori|150|7|22|3|Dal & curries|Gujarati|vg
Gujarati kadhi|1 katori|120|4|12|6|Dal & curries|Gujarati|v
Sev tameta nu shaak|1 katori|200|4|16|13|Veg & salads|Gujarati|vgo
Bajra rotla|1 (60 g)|200|6|38|3|Breads & rice|Gujarati|vgl
Khakhra|1 (20 g)|80|2|13|2|Snacks|Gujarati|vg
Fafda|50 g|260|6|24|16|Snacks|Gujarati|vgh
Dabeli|1|300|6|42|12|Snacks|Gujarati|vgrh
Patra|4 pieces (100 g)|180|5|22|8|Snacks|Gujarati|vg
Muthia, steamed|4 pieces (100 g)|170|5|25|5|Snacks|Gujarati|vg
Sev khamani|1 plate|250|9|30|10|Snacks|Gujarati|vgo
Shrikhand|1 katori (100 g)|250|6|35|9|Sweets|Gujarati|vh
Basundi|1 katori (100 g)|280|8|32|13|Sweets|Gujarati|vh
Mohanthal|1 piece (40 g)|180|3|18|11|Sweets|Gujarati|vh
Gujarati thali|1 thali|750|20|110|25|Thalis|Gujarati|vorh
Misal pav|1 plate (2 pav)|480|16|60|18|Eating out|Maharashtrian|vgoh
Matki usal|1 katori|180|10|24|5|Dal & curries|Maharashtrian|vgol
Thalipeeth|1|220|7|30|8|Breakfast|Maharashtrian|vgol
Zunka|1 katori|200|9|16|11|Dal & curries|Maharashtrian|vgo
Pithla bhakri|1 plate|360|13|52|11|Breads & rice|Maharashtrian|vgo
Puran poli|1|290|6|52|7|Sweets|Maharashtrian|vh
Ukadiche modak|1 piece|110|1|18|4|Sweets|Maharashtrian|vh
Batata vada|1|180|3|22|9|Snacks|Maharashtrian|vgorh
Sol kadhi|1 glass|90|1|6|7|Drinks|Maharashtrian|vgo
Varan bhaat|1 plate|380|12|68|5|Breads & rice|Maharashtrian|vh
Bharli vangi|1 katori|210|4|14|15|Veg & salads|Maharashtrian|vgo
Amti|1 katori|160|8|22|4|Dal & curries|Maharashtrian|vgl
Kothimbir vadi|4 pieces|200|6|22|10|Snacks|Maharashtrian|vg
Pav|1|120|4|22|2|Breads & rice|Maharashtrian|vh
Kolhapuri chicken|1 katori|300|24|8|19|Non-veg|Maharashtrian|no
Malvani fish curry|1 katori|230|21|7|13|Non-veg|Maharashtrian|nol
Bombil fry|2 pieces|220|18|10|12|Non-veg|Maharashtrian|no
Kokum sharbat|1 glass|90|0|22|0|Drinks|Maharashtrian|vgh
Masor tenga (sour fish curry)|1 katori|180|20|6|8|Non-veg|North-East|nol
Khar|1 katori|120|3|14|6|Veg & salads|North-East|vgr
Aloo pitika|1 katori (100 g)|150|2|20|7|Veg & salads|North-East|vgorh
Pork with bamboo shoot|1 katori|320|22|6|23|Non-veg|North-East|no
Smoked pork|100 g|360|20|0|31|Non-veg|North-East|n
Axone pork|1 katori|330|23|6|23|Non-veg|North-East|no
Veg thukpa|1 bowl|300|9|48|7|Eating out|North-East|vgo
Chicken thukpa|1 bowl|360|22|44|9|Eating out|North-East|no
Jadoh|1 plate|520|22|60|20|Non-veg|North-East|no
Eromba|1 katori|110|5|12|4|Veg & salads|North-East|nor
Chak-hao kheer|1 katori|230|6|36|7|Sweets|North-East|v
Til pitha|1|130|2|20|5|Sweets|North-East|vgh
Bamboo shoot curry|1 katori|120|3|10|7|Veg & salads|North-East|vgo
Red rice, cooked|1 cup (160 g)|210|5|44|1|Breads & rice|North-East|vg
Joha rice, cooked|1 cup (160 g)|205|4|45|0|Breads & rice|North-East|vgh
Sel roti|1|180|3|28|6|Snacks|North-East|vgh
Shapale|1|250|11|26|11|Non-veg|North-East|no
Sabudana khichdi|1 bowl (200 g)|380|4|60|14|Fasting (vrat)|Maharashtrian|vrfh
Sabudana vada|2 pieces|260|3|32|13|Fasting (vrat)|Maharashtrian|vgrfh
Sabudana kheer|1 katori|230|5|38|7|Fasting (vrat)|All India|vfh
Kuttu ki roti|1|150|5|28|3|Fasting (vrat)|North|vgf
Kuttu ki puri|1|130|3|14|7|Fasting (vrat)|North|vgfh
Singhara atta halwa|1 katori (100 g)|300|3|40|15|Fasting (vrat)|North|vfh
Rajgira paratha|1|160|5|26|5|Fasting (vrat)|North|vgf
Rajgira ladoo|1|120|2|18|4|Fasting (vrat)|North|vf
Samak rice khichdi|1 bowl (200 g)|260|6|46|6|Fasting (vrat)|All India|vgrf
Samak rice, cooked|1 cup (160 g)|180|4|38|1|Fasting (vrat)|All India|vgf
Vrat aloo (sendha namak)|1 katori|200|3|26|10|Fasting (vrat)|All India|vgrfh
Makhana kheer|1 katori|220|8|28|8|Fasting (vrat)|All India|vf
Fruit chaat|1 bowl|120|2|30|0|Fasting (vrat)|All India|vgf
Sweet potato chaat|1 bowl|180|2|40|1|Fasting (vrat)|All India|vgrf
Peanut chikki|1 piece (30 g)|150|5|14|9|Fasting (vrat)|All India|vgf
Lauki sabzi (vrat)|1 katori|100|2|10|6|Fasting (vrat)|All India|vfl
Arbi fry (vrat)|1 katori|200|3|24|10|Fasting (vrat)|All India|vgrf
Banana shake|1 glass|230|8|38|6|Fasting (vrat)|All India|vfh
Feni with milk|1 bowl|330|8|40|15|Sweets|North|vh
Mathri|2 pieces|220|3|22|13|Snacks|North|vg
Haleem|1 katori (200 g)|350|24|22|18|Non-veg|South|no
Nihari|1 katori|360|25|8|25|Non-veg|North|no
Seekh kebab|2 pieces (100 g)|240|18|4|17|Non-veg|North|no
Shami kebab|2 pieces|260|16|10|17|Non-veg|North|neo
Mutton korma|1 katori|380|24|8|28|Non-veg|North|no
Sheer khurma|1 katori|300|8|38|13|Sweets|All India|vh
Phirni|1 katori (100 g)|200|5|30|7|Sweets|North|vh
Rose syrup with milk|1 glass|220|8|32|7|Drinks|All India|vh
Dates milkshake|1 glass|260|9|42|6|Drinks|All India|vfh
Foxtail millet, cooked|1 cup (160 g)|180|5|36|2|Breads & rice|South|vgl
Little millet, cooked|1 cup (160 g)|180|4|36|2|Breads & rice|South|vgl
Ragi roti|1|120|3|22|2|Breads & rice|South|vgl
Oats idli|2 pieces|150|6|24|3|Breakfast|South|vl
Cauliflower rice|1 cup|40|3|8|0|Veg & salads|All India|vgl
Multigrain roti|1 (40 g)|115|4|20|2|Breads & rice|All India|vgl
Chana dal|1 katori|190|10|26|5|Dal & curries|All India|vgl
Masoor dal|1 katori|170|10|24|3|Dal & curries|All India|vgol
Urad dal|1 katori|190|10|24|6|Dal & curries|North|vgol
Grilled fish|100 g|140|22|0|5|Non-veg|All India|nl
Steel-cut oats with water|1 bowl (40 g dry)|150|5|27|3|Breakfast|All India|vgl
Tea without sugar|1 cup|50|2|4|3|Drinks|All India|vcl
Jamun|1 cup|60|1|15|0|Fruits|All India|vgfl
Aloo bhujia|30 g|160|4|12|11|Snacks|All India|vgrh
Namkeen mixture|30 g|160|4|14|10|Snacks|All India|vgh
Rusk|2 pieces|110|3|20|2|Snacks|All India|vh
Glucose biscuits|4 (25 g)|115|2|19|4|Snacks|All India|vh
Malted milk drink|1 glass|200|8|30|5|Drinks|All India|vh
Nimbu pani with sugar|1 glass|70|0|18|0|Drinks|All India|vgfh
Nimbu pani without sugar|1 glass|10|0|3|0|Drinks|All India|vgfl
Jaljeera|1 glass|30|0|7|0|Drinks|North|vg
Mango lassi|1 glass|250|7|42|6|Drinks|North|vfh
Thandai|1 glass|260|8|32|11|Drinks|North|vfh
Aam panna|1 glass|120|0|30|0|Drinks|North|vgh
Badam milk|1 glass|220|9|25|10|Drinks|All India|vfh
Tomato soup|1 bowl|90|2|14|3|Veg & salads|All India|vgo
Sweet corn soup|1 bowl|120|3|20|3|Eating out|All India|vgo
Boondi raita|1 katori|120|5|10|6|Dairy|All India|v
Cucumber raita|1 katori|80|5|7|4|Dairy|All India|vfl
Mango pickle|1 tbsp|40|0|2|4|Veg & salads|All India|vg
Papad, roasted|1|40|3|7|0|Snacks|All India|vg
Papad, fried|1|70|3|7|4|Snacks|All India|vg
Pineapple|1 cup|80|1|22|0|Fruits|All India|vgf
Muskmelon|1 cup|55|1|13|0|Fruits|All India|vgf
Mosambi (sweet lime)|1|70|1|17|0|Fruits|All India|vgfl
Litchi|10 pieces|65|1|16|0|Fruits|All India|vgfh
Sitaphal (custard apple)|1 (100 g)|95|2|24|0|Fruits|All India|vgfh
Jackfruit|1 cup|155|3|38|1|Fruits|South|vgfh
Amla|1|15|0|3|0|Fruits|All India|vgfl
Plum|1|30|0|8|0|Fruits|All India|vgfl
Kiwi|1|45|1|11|0|Fruits|All India|vgfl
Strawberries|1 cup|50|1|12|0|Fruits|All India|vgfl
Palak, cooked|1 katori|60|4|6|3|Veg & salads|All India|vgl
Lauki sabzi|1 katori|90|2|10|5|Veg & salads|All India|vgol
Karela sabzi|1 katori|110|2|10|7|Veg & salads|All India|vgol
Cabbage sabzi|1 katori|100|2|10|6|Veg & salads|All India|vgl
Beans sabzi|1 katori|100|3|10|6|Veg & salads|All India|vgl
Mushroom masala|1 katori|150|5|10|10|Veg & salads|All India|vgol
Soya chaap curry|1 katori|260|18|14|15|Dal & curries|North|vo
Boiled chana|1 cup|270|15|45|4|Protein|All India|vgl
Boiled rajma|1 cup|225|15|40|1|Protein|All India|vgl
Sprouts chaat|1 bowl|150|10|24|1|Snacks|All India|vgol
Fried egg|1|90|6|0|7|Protein|All India|e
Tofu bhurji|150 g|220|20|6|13|Protein|All India|vgol
Chicken keema|1 katori|260|24|5|16|Non-veg|All India|nol
Mutton keema|1 katori|300|22|5|21|Non-veg|All India|no
Rohu fish curry|1 katori|210|21|5|12|Non-veg|Bengali|nol
Prawn fry|100 g|220|20|8|12|Non-veg|South|no
Bread omelette|1 (2 slices, 2 eggs)|330|16|30|16|Breakfast|All India|eoh
Semiya upma|1 bowl (200 g)|250|6|40|7|Breakfast|South|vgoh
Dalia upma|1 bowl (200 g)|220|7|38|5|Breakfast|All India|vgol
Sweet dalia with milk|1 bowl|250|9|40|6|Breakfast|All India|v
Ragi porridge|1 bowl|180|6|30|4|Breakfast|South|v
Paneer sandwich|1|330|15|32|15|Breakfast|All India|v
South Indian meals (rice, sambar, rasam, poriyal, curd)|1 thali|750|20|120|20|Thalis|South|voh
North Indian thali (2 roti, dal, sabzi, rice, curd)|1 thali|800|25|115|25|Thalis|North|vo
Office canteen veg thali|1 thali|700|20|105|22|Thalis|All India|vo
Chicken thali|1 thali|900|40|100|35|Thalis|All India|no
"""

for line in NEW.strip().splitlines():
    n, s, k, p, c, f, cat, reg, tags = [x.strip() for x in line.split("|")]
    if n.lower() in seen:
        continue
    seen.add(n.lower())
    out.append([n, s, int(k), int(p), int(c), int(f), cat, reg, tags, unit_for(n, s, cat)])

(ROOT / "static" / "foods.json").write_text(
    "[\n" + ",\n".join(json.dumps(r, ensure_ascii=False) for r in out) + "\n]\n", encoding="utf-8")
from collections import Counter
print(len(out), "foods;", dict(Counter(r[7] for r in out)))
