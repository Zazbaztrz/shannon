"""The names Shannon knows: 1,402 stores, 413 restaurants, 610 other places, and what counts as something to buy.

Add your own lines anywhere. Write names in lower case without punctuation, and "&" as "and".
Every address was checked against a November 2026 list of the million busiest websites, or added by hand.

Sources: OpenStreetMap name-suggestion-index (BSD-3-Clause), Chrome UX Report top sites (CC BY-SA 4.0), Kagi bangs (MIT),
Shopify product taxonomy (MIT), NRF Top 100 Retailers 2026, Taskmaster and SLURP (CC BY 4.0). Notices are in CREDITS.md.
"""

# Stores with a search page Shannon can open directly: name -> (website, search address).
STORES = {
    "walmart": ("walmart.com", "https://www.walmart.com/search?q="),
    "target": ("target.com", "https://www.target.com/s?searchTerm="),
    "amazon": ("amazon.com", "https://www.amazon.com/s?k="),
    "costco": ("costco.com", "https://www.costco.com/s?keyword="),
    "sams club": ("samsclub.com", "https://www.samsclub.com/search?q="),
    "ebay": ("ebay.com", "https://www.ebay.com/sch/i.html?_nkw="),
    "etsy": ("etsy.com", "https://www.etsy.com/search?q="),
    "temu": ("temu.com", "https://www.temu.com/search_result.html?search_key="),
    "aliexpress": ("aliexpress.com", "https://www.aliexpress.com/wholesale?SearchText="),
    "harris teeter": ("harristeeter.com", "https://www.harristeeter.com/search?query="),
    "kroger": ("kroger.com", "https://www.kroger.com/search?query="),
    "heb": ("heb.com", "https://www.heb.com/search/?q="),
    "meijer": ("meijer.com", "https://www.meijer.com/shopping/search.html?text="),
    "best buy": ("bestbuy.com", "https://www.bestbuy.com/site/searchpage.jsp?st="),
    "newegg": ("newegg.com", "https://www.newegg.com/p/pl?d="),
    "micro center": ("microcenter.com", "https://www.microcenter.com/search/search_results.aspx?Ntt="),
    "b and h": ("bhphotovideo.com", "https://www.bhphotovideo.com/c/search?q="),
    "gamestop": ("gamestop.com", "https://www.gamestop.com/search/?q="),
    "apple store": ("apple.com", "https://www.apple.com/us/search/"),
    "dell": ("dell.com", "https://www.dell.com/en-us/search/"),
    "staples": ("staples.com", "https://www.staples.com/search?query="),
    "home depot": ("homedepot.com", "https://www.homedepot.com/s/"),
    "lowes": ("lowes.com", "https://www.lowes.com/search?searchTerm="),
    "ace hardware": ("acehardware.com", "https://www.acehardware.com/search?query="),
    "harbor freight": ("harborfreight.com", "https://www.harborfreight.com/search?q="),
    "menards": ("menards.com", "https://www.menards.com/main/search.html?search="),
    "tractor supply": ("tractorsupply.com", "https://www.tractorsupply.com/tsc/search/"),
    "wayfair": ("wayfair.com", "https://www.wayfair.com/keyword.php?keyword="),
    "ikea": ("ikea.com", "https://www.ikea.com/us/en/search/?q="),
    "west elm": ("westelm.com", "https://www.westelm.com/search/results.html?words="),
    "pottery barn": ("potterybarn.com", "https://www.potterybarn.com/search/results.html?words="),
    "williams sonoma": ("williams-sonoma.com", "https://www.williams-sonoma.com/search/results.html?words="),
    "macys": ("macys.com", "https://www.macys.com/shop/featured/"),
    "nordstrom": ("nordstrom.com", "https://www.nordstrom.com/sr?keyword="),
    "kohls": ("kohls.com", "https://www.kohls.com/search.jsp?search="),
    "uniqlo": ("uniqlo.com", "https://www.uniqlo.com/us/en/search?q="),
    "asos": ("asos.com", "https://www.asos.com/us/search/?q="),
    "nike": ("nike.com", "https://www.nike.com/w?q="),
    "adidas": ("adidas.com", "https://www.adidas.com/us/search?q="),
    "stockx": ("stockx.com", "https://stockx.com/search?s="),
    "poshmark": ("poshmark.com", "https://poshmark.com/search?query="),
    "mercari": ("mercari.com", "https://www.mercari.com/search/?keyword="),
    "depop": ("depop.com", "https://www.depop.com/search/?q="),
    "offerup": ("offerup.com", "https://offerup.com/search/?q="),
    "facebook marketplace": ("facebook.com/marketplace", "https://www.facebook.com/marketplace/search/?query="),
    "rei": ("rei.com", "https://www.rei.com/search?q="),
    "sephora": ("sephora.com", "https://www.sephora.com/search?keyword="),
    "ulta": ("ulta.com", "https://www.ulta.com/search?search="),
    "walgreens": ("walgreens.com", "https://www.walgreens.com/search/results.jsp?Ntt="),
    "cvs": ("cvs.com", "https://www.cvs.com/search?searchTerm="),
    "petsmart": ("petsmart.com", "https://www.petsmart.com/search/?q="),
    "petco": ("petco.com", "https://www.petco.com/shop/en/petcostore/search?query="),
    "chewy": ("chewy.com", "https://www.chewy.com/s?query="),
    "autozone": ("autozone.com", "https://www.autozone.com/searchresult?searchText="),
    "oreillys": ("oreillyauto.com", "https://www.oreillyauto.com/search?q="),
    "barnes and noble": ("barnesandnoble.com", "https://www.barnesandnoble.com/s/"),
    "thriftbooks": ("thriftbooks.com", "https://www.thriftbooks.com/browse/?b.search="),
    "michaels": ("michaels.com", "https://www.michaels.com/search?q="),
    "guitar center": ("guitarcenter.com", "https://www.guitarcenter.com/search?Ntt="),
    "sweetwater": ("sweetwater.com", "https://www.sweetwater.com/store/search.php?s="),
    "lego": ("lego.com", "https://www.lego.com/en-us/search?q="),
    "lego store": ("lego.com", "https://www.lego.com/en-us/search?q="),
    "doordash": ("doordash.com", "https://www.doordash.com/search/store/"),
    "grubhub": ("grubhub.com", "https://www.grubhub.com/search?queryText="),
    "ralphs": ("ralphs.com", "https://www.ralphs.com/search?query="),
    "king soopers": ("kingsoopers.com", "https://www.kingsoopers.com/search?query="),
    "smiths": ("smithsfoodanddrug.com", "https://www.smithsfoodanddrug.com/search?query="),
    "fred meyer": ("fredmeyer.com", "https://www.fredmeyer.com/search?query="),
    "qfc": ("qfc.com", "https://www.qfc.com/search?query="),
    "dillons": ("dillons.com", "https://www.dillons.com/search?query="),
    "marianos": ("marianos.com", "https://www.marianos.com/search?query="),
    "pick n save": ("picknsave.com", "https://www.picknsave.com/search?query="),
    "food 4 less": ("food4less.com", "https://www.food4less.com/search?query="),
    "frys food": ("frysfood.com", "https://www.frysfood.com/search?query="),
    "city market": ("citymarket.com", "https://www.citymarket.com/search?query="),
    "costco business center": ("costco.com", "https://www.costco.com/s?keyword="),
    "costco tire center": ("costco.com", "https://www.costco.com/s?keyword="),
    "frys food and drug": ("frysfood.com", "https://www.frysfood.com/search?query="),
    "frys marketplace": ("frysfood.com", "https://www.frysfood.com/search?query="),
    "h e b plus": ("heb.com", "https://www.heb.com/search/?q="),
    "king soopers marketplace": ("kingsoopers.com", "https://www.kingsoopers.com/search?query="),
    "kroger marketplace": ("kroger.com", "https://www.kroger.com/search?query="),
    "marianos fresh market": ("marianos.com", "https://www.marianos.com/search?query="),
    "walmart supercenter": ("walmart.com", "https://www.walmart.com/search?q="),
    "walmart photo center": ("walmart.com", "https://www.walmart.com/search?q="),
    "costco optical": ("costco.com", "https://www.costco.com/s?keyword="),
    "walmart vision center": ("walmart.com", "https://www.walmart.com/search?q="),
    "walmart wireless": ("walmart.com", "https://www.walmart.com/search?q="),
    "costco hearing aid center": ("costco.com", "https://www.costco.com/s?keyword="),
    "harbor freight tools": ("harborfreight.com", "https://www.harborfreight.com/search?q="),
    "walmart garden center": ("walmart.com", "https://www.walmart.com/search?q="),
    "pbteen": ("potterybarn.com", "https://www.potterybarn.com/search/results.html?words="),
    "pottery barn kids": ("potterybarn.com", "https://www.potterybarn.com/search/results.html?words="),
    "the home depot": ("homedepot.com", "https://www.homedepot.com/s/"),
    "tractor supply company": ("tractorsupply.com", "https://www.tractorsupply.com/tsc/search/"),
    "meijer express": ("meijer.com", "https://www.meijer.com/shopping/search.html?text="),
    "adidas originals": ("adidas.com", "https://www.adidas.com/us/search?q="),
    "hot topic": ("hottopic.com", "https://www.hottopic.com/search?q="),
    "nike clearance store": ("nike.com", "https://www.nike.com/w?q="),
    "nike community store": ("nike.com", "https://www.nike.com/w?q="),
    "nike factory store": ("nike.com", "https://www.nike.com/w?q="),
    "cvs pharmacy": ("cvs.com", "https://www.cvs.com/search?searchTerm="),
    "costco pharmacy": ("costco.com", "https://www.costco.com/s?keyword="),
    "fred meyer pharmacy": ("fredmeyer.com", "https://www.fredmeyer.com/search?query="),
    "h e b pharmacy": ("heb.com", "https://www.heb.com/search/?q="),
    "kroger pharmacy": ("kroger.com", "https://www.kroger.com/search?query="),
    "meijer pharmacy": ("meijer.com", "https://www.meijer.com/shopping/search.html?text="),
    "walmart pharmacy": ("walmart.com", "https://www.walmart.com/search?q="),
    "alibaba": ("alibaba.com", "https://www.alibaba.com/trade/search?SearchText="),
    "rakuten": ("rakuten.com", "https://www.rakuten.com/search?term="),
    "redbubble": ("redbubble.com", "https://www.redbubble.com/shop/?query="),
    "grainger": ("grainger.com", "https://www.grainger.com/search?searchQuery="),
    "letgo": ("offerup.com", "https://offerup.com/search/?q="),
    "craigslist": ("craigslist.org", "https://www.craigslist.org/search/sss?query="),
    "adafruit": ("adafruit.com", "https://www.adafruit.com/search?q="),
    "digikey": ("digikey.com", "https://www.digikey.com/en/products/result?keywords="),
    "swappa": ("swappa.com", "https://swappa.com/search?q="),
    "steam": ("store.steampowered.com", "https://store.steampowered.com/search/?term="),
    "pc part picker": ("pcpartpicker.com", "https://pcpartpicker.com/search/?q="),
    "amazon fashion": ("amazon.com", "https://www.amazon.com/s?k="),
    "target home": ("target.com", "https://www.target.com/s?searchTerm="),
    "iherb": ("iherb.com", "https://www.iherb.com/search?kw="),
    "vivino": ("vivino.com", "https://www.vivino.com/search/wines?q="),
    "bookshop": ("bookshop.org", "https://bookshop.org/search?keywords="),
    "jetpens": ("jetpens.com", "https://www.jetpens.com/search?q="),
    "reverb": ("reverb.com", "https://reverb.com/marketplace?query="),
    "discogs": ("discogs.com", "https://www.discogs.com/search/?q="),
    "michaels craft store": ("michaels.com", "https://www.michaels.com/search?q="),
    "revzilla": ("revzilla.com", "https://www.revzilla.com/search?query="),
    "chrono24": ("chrono24.com", "https://www.chrono24.com/search/index.htm?query="),
    "ticketmaster": ("ticketmaster.com", "https://www.ticketmaster.com/search?q="),
    "seatgeek": ("seatgeek.com", "https://seatgeek.com/search?search="),
    "yelp": ("yelp.com", "https://www.yelp.com/search?find_desc="),
}
# Every other store: name -> website. Their searches open as Google results from just that store.
STORES.update({name: (site, None) for name, site in {
    "bjs": "bjs.com", "qvc": "qvc.com", "hsn": "hsn.com", "dollar general": "dollargeneral.com", "dollar tree": "dollartree.com", "family dollar": "familydollar.com",
    "five below": "fivebelow.com", "big lots": "biglots.com", "ollies": "ollies.com", "overstock": "overstock.com", "publix": "publix.com", "food lion": "foodlion.com",
    "whole foods": "wholefoodsmarket.com", "trader joes": "traderjoes.com", "aldi": "aldi.us", "lidl": "lidl.com", "wegmans": "wegmans.com", "safeway": "safeway.com",
    "albertsons": "albertsons.com", "sprouts": "sprouts.com", "hy vee": "hy-vee.com", "giant eagle": "gianteagle.com", "shoprite": "shoprite.com",
    "stop and shop": "stopandshop.com", "winn dixie": "winndixie.com", "piggly wiggly": "pigglywiggly.com", "ingles": "ingles-markets.com",
    "fresh market": "thefreshmarket.com", "earth fare": "earthfare.com", "lowes foods": "lowesfoods.com", "winco": "wincofoods.com", "weis": "weismarkets.com",
    "raleys": "raleys.com", "market basket": "shopmarketbasket.com", "stater bros": "staterbros.com", "schnucks": "schnucks.com", "save a lot": "savealot.com",
    "grocery outlet": "groceryoutlet.com", "instacart": "instacart.com", "fresh direct": "freshdirect.com", "thrive market": "thrivemarket.com",
    "total wine": "totalwine.com", "office depot": "officedepot.com", "true value": "truevalue.com", "northern tool": "northerntool.com",
    "sherwin williams": "sherwin-williams.com", "home goods": "homegoods.com", "at home": "athome.com", "crate and barrel": "crateandbarrel.com",
    "container store": "containerstore.com", "bed bath and beyond": "bedbathandbeyond.com", "ashley furniture": "ashleyfurniture.com", "rooms to go": "roomstogo.com",
    "mattress firm": "mattressfirm.com", "restoration hardware": "rh.com", "nordstrom rack": "nordstromrack.com", "belk": "belk.com", "jcpenney": "jcpenney.com",
    "dillards": "dillards.com", "tj maxx": "tjmaxx.tjx.com", "marshalls": "marshalls.com", "ross": "rossstores.com", "burlington": "burlington.com",
    "saks": "saksfifthavenue.com", "neiman marcus": "neimanmarcus.com", "bloomingdales": "bloomingdales.com", "gap": "gap.com", "old navy": "oldnavy.gap.com",
    "banana republic": "bananarepublic.gap.com", "j crew": "jcrew.com", "h and m": "hm.com", "zara": "zara.com", "shein": "shein.com", "forever 21": "forever21.com",
    "urban outfitters": "urbanoutfitters.com", "anthropologie": "anthropologie.com", "american eagle": "ae.com", "aerie": "ae.com", "hollister": "hollisterco.com",
    "abercrombie": "abercrombie.com", "lululemon": "shop.lululemon.com", "athleta": "athleta.gap.com", "vuori": "vuoriclothing.com", "under armour": "underarmour.com",
    "puma": "us.puma.com", "new balance": "newbalance.com", "hoka": "hoka.com", "on running": "on.com", "crocs": "crocs.com", "skechers": "skechers.com",
    "foot locker": "footlocker.com", "finish line": "finishline.com", "jd sports": "jdsports.com", "zappos": "zappos.com", "dsw": "dsw.com",
    "famous footwear": "famousfootwear.com", "patagonia": "patagonia.com", "north face": "thenorthface.com", "ll bean": "llbean.com", "carhartt": "carhartt.com",
    "columbia": "columbia.com", "vineyard vines": "vineyardvines.com", "southern tide": "southerntide.com", "mens wearhouse": "menswearhouse.com",
    "jos a bank": "josbank.com", "brooks brothers": "brooksbrothers.com", "ralph lauren": "ralphlauren.com", "victorias secret": "victoriassecret.com",
    "coach": "coach.com", "kate spade": "katespade.com", "warby parker": "warbyparker.com", "sunglass hut": "sunglasshut.com", "kay jewelers": "kay.com",
    "pandora": "us.pandora.net", "grailed": "grailed.com", "dicks sporting goods": "dickssportinggoods.com", "dicks": "dickssportinggoods.com",
    "academy sports": "academy.com", "bass pro": "basspro.com", "cabelas": "cabelas.com", "scheels": "scheels.com", "golf galaxy": "golfgalaxy.com",
    "pga tour superstore": "pgatoursuperstore.com", "2nd swing": "2ndswing.com", "second swing": "2ndswing.com", "global golf": "globalgolf.com",
    "callaway": "callawaygolf.com", "titleist": "titleist.com", "taylormade": "taylormadegolf.com", "ping": "ping.com", "footjoy": "footjoy.com",
    "travis mathew": "travismathew.com", "peloton": "onepeloton.com", "fanatics": "fanatics.com", "bath and body works": "bathandbodyworks.com",
    "sally beauty": "sallybeauty.com", "gnc": "gnc.com", "vitamin shoppe": "vitaminshoppe.com", "advance auto parts": "advanceautoparts.com",
    "advance auto": "advanceautoparts.com", "napa": "napaonline.com", "discount tire": "discounttire.com", "books a million": "booksamillion.com",
    "hobby lobby": "hobbylobby.com", "party city": "partycity.com", "uber eats": "ubereats.com", "ubereats": "ubereats.com", "blinds to go": "blindstogo.com",
    "the shade store": "theshadestore.com", "bjs wholesale club": "bjs.com", "chefstore": "chefstore.com", "a lange and sohne": "alange-soehne.com",
    "audemars piguet": "audemarspiguet.com", "baume and mercier": "baume-et-mercier.com", "breguet": "breguet.com", "fossil": "fossil.com", "hublot": "hublot.com",
    "iwc": "iwc.com", "jaeger lecoultre": "jaeger-lecoultre.com", "longines": "longines.com", "movado": "movado.com", "panerai": "panerai.com",
    "patek philippe": "patek.com", "rado": "rado.com", "richard mille": "richardmille.com", "rolex": "rolex.com", "seiko": "seiko.co.jp", "swatch": "swatch.com",
    "tag heuer": "tagheuer.com", "tissot": "tissotwatches.com", "tudor": "tudorwatch.com", "vacheron constantin": "vacheron-constantin.com",
    "zenith": "zenith-watches.com", "disc replay": "discreplay.com", "daiso japan": "daiso-sangyo.co.jp", "don don donki": "donki.com", "miniso": "miniso.com",
    "ocean state job lot": "oceanstatejoblot.com", "ollies bargain outlet": "ollies.com", "popshelf": "popshelf.com", "roses": "rosesdiscountstores.com",
    "dyson": "dyson.com", "karcher": "kaercher.com", "american tire depot": "americantiredepot.com", "apollo tyres": "apollotyres.com", "belle tire": "belletire.com",
    "big brand tire and service": "bigbrandtire.com", "big o tires": "bigotires.com", "cooper tire and rubber company": "coopertire.com",
    "express oil change and tire engineers": "expressoil.com", "les schwab tire center": "lesschwab.com", "tire choice auto service center": "thetirechoice.com",
    "tire discounters": "tirediscounters.com", "tires plus": "tiresplus.com", "town fair tire": "townfairtire.com", "american girl": "americangirl.com",
    "bricks and minifigs": "bricksandminifigs.com", "build a bear workshop": "buildabear.com", "go games and toys": "goretailgroup.com", "pop mart": "popmart.com",
    "toys r us": "toysrus.com", "daltile": "daltile.com", "porcelanosa": "porcelanosa.com", "the tile shop": "tileshop.com", "c spire": "cspire.com",
    "centurylink": "centurylink.com", "dish": "dish.com", "optimum": "optimum.com", "spectrum": "spectrum.net", "telenor": "yettel.bg", "xfinity": "xfinity.com",
    "davidstea": "davidstea.com", "kusmi tea": "kusmitea.com", "twg tea": "twgtea.com", "leslies pool supplies": "lesliespool.com", "pinch a penny": "pinchapenny.com",
    "99 ranch market": "99ranch.com", "acme": "acmemarkets.com", "angelo caputos fresh markets": "shopcaputos.com", "bashas": "bashas.com",
    "berkots super foods": "berkotfoods.com", "big y": "bigy.com", "brookshire brothers": "brookshirebrothers.com", "brookshires": "brookshires.com",
    "c town supermarkets": "ctownsupermarkets.com", "cub foods": "cub.com", "dierbergs": "shop.dierbergs.com", "eataly": "eataly.com", "el super": "elsupermarkets.com",
    "family fare": "shopfamilyfare.com", "fareway": "fareway.com", "fiesta mart": "fiestamart.com", "food basics": "foodbasics.ca", "food city": "foodcity.com",
    "foodland": "foodlandgrocery.com", "foodmaxx": "foodmaxx.com", "foodtown": "shop.foodtown.com", "gelsons": "gelsons.com", "giant": "giantfoodstores.com",
    "gordon food service store": "gfsstore.com", "h mart": "hmart.com", "haggen": "haggen.com", "hannaford": "hannaford.com", "harps": "harpsfood.com",
    "jewel osco": "jewelosco.com", "key food": "keyfood.com", "la michoacana meat market": "lamichoacanameatmarket.com", "lowes market": "lowesmarket.com",
    "marcs": "marcs.com", "mitsuwa marketplace": "mitsuwa.com", "new seasons market": "newseasonsmarket.com", "northgate market": "northgatemarket.com",
    "patel brothers": "patelbros.com", "pavilions": "pavilions.com", "petes market": "petesfresh.com", "price chopper": "mypricechopper.com",
    "redners": "rednersmarkets.com", "rosauers": "rosauers.com", "rouses": "rouses.com", "ruler foods": "shop.rulerfoods.com", "save mart": "savemart.com",
    "shaws": "shaws.com", "shop n save": "shopnsavefood.com", "smart and final": "smartandfinal.com", "smart and final extra": "smartandfinal.com",
    "sprouts farmers market": "sprouts.com", "strack and van til": "strackandvantil.com", "super h mart": "hmart.com", "superior grocers": "superiorgrocers.com",
    "times supermarkets": "timessupermarkets.com", "tom thumb": "tomthumb.com", "tonys fresh market": "shop.tonysfreshmarket.com", "tops": "topsmarkets.com",
    "united grocery outlet": "myugo.com", "vallarta": "vallartasupermarkets.com", "vons": "vons.com", "whole foods market": "wholefoodsmarket.com",
    "winco foods": "wincofoods.com", "woodmans markets": "woodmans-food.com", "paper source": "papersource.com", "academy sports plus outdoors": "academy.com",
    "big 5 sporting goods": "big5sportinggoods.com", "champs sports": "champssports.com", "dicks house of sport": "dickssportinggoods.com",
    "dunhams sports": "dunhamssports.com", "hibbett sports": "hibbett.com", "johnson fitness and wellness": "johnsonfitness.com",
    "marathon sports": "marathonsports.com", "play it again sports": "playitagainsports.com", "pro image sports": "proimagesports.com", "penzeys spices": "penzeys.com",
    "allbirds": "allbirds.com", "allen edmonds": "allenedmonds.com", "arche": "arche.com", "asics": "asics.com", "bally": "bally.com", "birkenstock": "birkenstock.com",
    "call it spring": "callitspring.com", "clarks": "clarks.com", "cole haan": "colehaan.com", "converse": "converse.com", "deichmann": "deichmann.com",
    "dr martens": "drmartens.com", "ecco": "us.ecco.com", "fleet feet": "fleetfeet.com", "gh bass and co": "ghbass.com", "geox": "geox.com",
    "golden goose": "goldengoose.com", "havaianas": "havaianas.com.br", "house of hoops": "footlocker.com", "hush puppies": "hushpuppies.com",
    "jm weston": "eu.jmweston.com", "jimmy choo": "jimmychoo.com", "john fluevog shoes": "fluevog.com", "johnston and murphy": "johnstonmurphy.com",
    "journeys": "journeys.com", "journeys kidz": "journeys.com", "kids foot locker": "kidsfootlocker.com", "kurt geiger": "kurtgeiger.com", "mephisto": "mephisto.com",
    "merrell": "merrell.com", "naot": "tevanaot.co.il", "naturalizer": "naturalizer.com", "payless shoesource": "payless.com", "pom dapi": "pomdapi.fr",
    "rmwilliams": "rmwilliams.com.au", "rack room shoes": "rackroomshoes.com", "red wing": "redwingshoes.com", "road runner sports": "roadrunnersports.com",
    "rockport": "rockport.com", "salamander": "salamander.de", "salvatore ferragamo": "ferragamo.com", "sebago": "sebago.com", "shoe carnival": "shoecarnival.com",
    "shoe dept": "shoeshowmega.com", "shoe dept encore": "shoeshowmega.com", "shoe palace": "shoepalace.com", "shoe sensation": "shoesensation.com",
    "shoe show": "shoeshowmega.com", "shoe show mega": "shoeshowmega.com", "sperry": "sperry.com", "steve madden": "stevemadden.com", "stride rite": "striderite.com",
    "stuart weitzman": "stuartweitzman.com", "the walking company": "thewalkingcompany.com", "tradehome shoes": "tradehome.com", "ugg": "ugg.com", "vans": "vans.com",
    "wss": "shopwss.com", "2nd street": "2ndstreet.jp", "savers": "savers.com", "mister minit": "misterminit.eu", "mr handyman": "mrhandyman.com",
    "budget truck rental": "budgettruck.com", "enterprise truck rental": "enterprise.com", "penske truck rental": "pensketruckrental.com", "ryder": "ryder.com",
    "u haul": "uhaul.com", "phantom fireworks": "fireworks.com", "tnt fireworks": "tntfireworks.com", "mud bay": "mudbay.com", "pet food express": "petfood.express",
    "pet supermarket": "petsupermarket.com", "pet supplies plus": "petsuppliesplus.com", "orkin": "orkin.com", "diptyque": "diptyqueparis.com",
    "granado": "granado.com.br", "jo malone": "jomalone.com", "perfumania": "perfumania.com", "spirit halloween": "spirithalloween.com",
    "asian paints": "asianpaints.com", "benjamin moore": "benjaminmoore.com", "dulux paints": "dulux.co.uk", "dunn edwards paints": "dunnedwards.com",
    "jotun": "jotun.com", "eastern mountain sports": "ems.com", "fjallraven": "fjallraven.com", "mountain warehouse": "mountainwarehouse.com",
    "regatta great outdoors": "regatta.com", "sierra": "sierra.com", "sportsmans warehouse": "sportsmans.com", "yeti": "yeti.com",
    "americas best contacts and eyeglasses": "americasbest.com", "clarkson eyecare": "clarksoneyecare.com", "eyemart express": "eyemartexpress.com",
    "jcpenney optical": "jcpenney.com", "lenscrafters": "lenscrafters.com", "myeyedr": "myeyedr.com", "oakley": "oakley.com", "oakley vault": "oakley.com",
    "oliver peoples": "oliverpeoples.com", "opticalia": "opticalia.com", "pearle vision": "pearlevision.com", "ray ban": "ray-ban.com", "shopko optical": "shopko.com",
    "solstice sunglasses": "solsticesunglasses.com", "stanton optical": "stantonoptical.com", "svs vision": "svsvision.com", "target optical": "targetoptical.com",
    "visionworks": "visionworks.com", "super supplements": "vitaminshoppe.com", "the vitamin shoppe": "vitaminshoppe.com", "vitamin world": "vitaminworld.com",
    "music and arts": "musicarts.com", "fye": "fye.com", "harley davidson": "harley-davidson.com", "honda": "global.honda", "ktm": "ktm.com", "at and t": "att.com",
    "boost mobile": "boostmobile.com", "cricket wireless": "cricketwireless.com", "digicel": "digicelgroup.com", "huawei": "huawei.com",
    "metro by t mobile": "metrobyt-mobile.com", "oppo": "oppo.com", "t mobile us": "t-mobile.com", "verizon": "verizon.com", "vivo": "vivo.com", "xiaomi": "mi.com",
    "zagg": "zagg.com", "thermo fisher scientific": "thermofisher.com", "mcarthurglen designer outlet": "mcarthurglen.com", "tanger outlets": "tanger.com",
    "westfield": "westfield.com.au", "lamps plus": "lampsplus.com", "aigner": "aignermunich.de", "builders firstsource": "bldr.com", "gaggenau": "gaggenau.com",
    "585 gold": "zoloto585.ru", "alex and ani": "alexandani.com", "apm monaco": "apm.mc", "aristocrazy": "aristocrazy.com", "banter by piercing pagoda": "banter.com",
    "ben bridge": "benbridge.com", "bijou brigitte": "bijou-brigitte.com", "blue nile": "bluenile.com", "buccellati": "buccellati.com", "cartier": "cartier.com",
    "chaumet": "chaumet.com", "david yurman": "davidyurman.com", "dinh van": "dinhvan.com", "don roberto jewelers": "donrobertojewelers.com",
    "fred meyer jewelers": "fredmeyerjewelers.com", "gorjana": "gorjana.com", "h stern": "hstern.com.br", "helzberg diamonds": "helzberg.com",
    "james avery jewelry": "jamesavery.com", "jared": "jared.com", "joyalukkas": "joyalukkas.com", "kalyan jewellers": "kalyanjewellers.net",
    "kendra scott": "kendrascott.com", "malabar gold and diamonds": "malabargoldanddiamonds.com", "messika": "messika.com", "michael hill": "michaelhill.com.au",
    "mikimoto": "mikimoto.com", "na hoku": "nahoku.com", "piaget": "piaget.com", "shane co": "shaneco.com", "swarovski": "swarovski.com",
    "thomas sabo": "thomassabo.com", "tiffany and company": "tiffany.com", "zales": "zales.com", "h and m home": "hm.com", "homesense": "homesense.ca",
    "kirklands": "kirklands.com", "s strene grene": "sostrenegrene.com", "ten thousand villages": "tenthousandvillages.com", "world market": "worldmarket.com",
    "zara home": "zarahome.com", "le creuset": "lecreuset.com", "madame coco": "madamecoco.com", "sur la table": "surlatable.com", "tefal": "tefal.fr",
    "tescoma": "tescoma.cz", "the container store": "containerstore.com", "tuesday morning": "tuesdaymorning.com", "bang and olufsen": "bang-olufsen.com",
    "bose": "bose.com", "devialet": "devialet.com", "harman kardon": "harmankardon.com", "jbl": "jbl.com", "amplifon": "amplifon.com", "beltone": "beltone.com",
    "miracle ear": "miracle-ear.com", "aubuchon hardware": "hardwarestore.com", "do it best": "doitbest.com", "northern tool plus equipment": "northerntool.com",
    "tuff shed": "tuffshed.com", "cosmoprof": "cosmoprofbeauty.com", "saloncentric": "saloncentric.com", "trugreen": "trugreen.com",
    "american greetings": "americangreetings.com", "boxlunch": "boxlunch.com", "edible arrangements": "ediblearrangements.com", "hallmark": "hallmark.com",
    "harry and david": "harryanddavid.com", "hickory farms": "hickoryfarms.com", "spencers": "spencersonline.com", "the paper store": "thepaperstore.com",
    "warhammer": "warhammer.com", "aarons": "aarons.com", "arhaus": "arhaus.com", "ashley homestore": "ashleyfurniture.com", "bassett furniture": "bassettfurniture.com",
    "bobs discount furniture": "mybobs.com", "boconcept": "boconcept.com", "cabinets to go": "cabinetstogo.com", "california closets": "californiaclosets.com",
    "chateau dax": "chateau-dax.it", "cort furniture outlet": "cort.com", "cort furniture rental": "cort.com", "design within reach": "dwr.com",
    "ethan allen": "ethanallen.com", "farmers home furniture": "farmershomefurniture.com", "havertys": "havertys.com", "herman miller": "hermanmiller.com",
    "jeromes furniture": "jeromes.com", "jysk": "jysk.com", "la z boy": "la-z-boy.com", "ligne roset": "ligne-roset.com", "lovesac": "lovesac.com",
    "musterring": "musterring.com", "natuzzi": "natuzzi.com", "natuzzi italia": "natuzzi.com", "nitori": "nitori.co.jp", "poltrona frau": "poltronafrau.com",
    "raymour and flanigan": "raymourflanigan.com", "roche bobois": "roche-bobois.com", "rooms to go kids": "roomstogo.com", "z gallerie": "zgallerie.com",
    "floor and decor": "flooranddecor.com", "lumber liquidators": "lumberliquidators.com", "bottega veneta": "bottegaveneta.com",
    "brighton collectibles": "brighton.com", "bvlgari": "bulgari.com", "chilli beans": "loja.chillibeans.com.br", "claires": "claires.com",
    "dooney and bourke": "dooney.com", "guess accessories": "guess.com", "longchamp": "longchamp.com", "mcm": "us.mcmworldwide.com", "montblanc": "montblanc.com",
    "mulberry": "mulberry.com", "van cleef and arpels": "vancleefarpels.com", "abc warehouse": "abcwarehouse.com", "batteries plus bulbs": "batteriesplus.com",
    "bosch": "bosch.com", "brookstone": "brookstone.com", "la curacao": "icuracao.com", "lg": "lg.com", "p c richard and son": "pcrichard.com",
    "radioshack": "radioshack.com", "samsung": "samsung.com", "sony": "sony.com", "leroy merlin": "lemanapro.ru", "mccoys building supply": "mccoys.com",
    "american freight": "americanfreight.com", "bi mart": "bimart.com", "boscovs": "boscovs.com", "dds discounts": "ddsdiscounts.com", "forman mills": "formanmills.com",
    "kmart": "kmart.com", "muji": "ryohin-keikaku.jp", "navy exchange": "mynavyexchange.com", "runnings": "runnings.com", "saks fifth avenue": "saksfifthavenue.com",
    "sears": "sears.com", "stein mart": "steinmart.com", "boars head": "boarshead.com", "vomfass": "de.benetton.com", "hobbytown": "hobbytown.com",
    "woodcraft": "woodcraft.com", "atwoods": "atwoods.com", "blains farm and fleet": "farmandfleet.com", "bomgaars": "bomgaars.com", "c a l ranch": "calranch.com",
    "countrymax": "countrymax.com", "fleet farm": "fleetfarm.com", "grange co op": "grangecoop.com", "rural king": "ruralking.com", "theisens": "theisens.com",
    "aesop": "aesop.com", "aveda": "aveda.com", "bareminerals": "bareminerals.com", "bluemercury": "bluemercury.com", "bobbi brown": "bobbibrowncosmetics.com",
    "faberlic": "faberlic.com", "inglot": "inglot.pl", "kiehls": "kiehls.com", "kiko milano": "kikocosmetics.com", "ksisters": "ksisters.hu",
    "loccitane": "loccitane.com", "lush": "lush.com", "mac cosmetics": "maccosmetics.com", "malin plus goetz": "malinandgoetz.com",
    "merle norman cosmetics": "merlenorman.com", "morphe": "morphe.com", "nyx": "nyxcosmetics.com", "oriflame": "oriflame.com", "origins": "origins.com",
    "pupa milano": "pupa.it", "rituals": "rituals.com", "saje": "saje.com", "shiseido": "shiseido.com", "the body shop": "thebodyshop.com",
    "alphagraphics": "alphagraphics.com", "fedex office": "office.fedex.com", "7 eleven": "7-eleven.com", "buc ees": "buc-ees.com", "caltex": "caltex.com",
    "caseys general store": "caseys.com", "chevron": "chevron.com", "circle k": "circlek.com", "delta sonic": "deltasoniccarwash.com", "getgo": "getgocafe.com",
    "hucks food and fuel": "hucks.com", "kwik star": "kwiktrip.com", "kwik trip": "kwiktrip.com", "loves": "loves.com", "maverik": "shop.maverik.com",
    "mobil mart": "mobil.com", "oxxo": "oxxo.com", "quickchek": "quickchek.com", "quiktrip": "quiktrip.com", "racetrac": "racetrac.com",
    "red apple food mart": "kwikfill.com", "royal farms": "royalfarms.com", "rutters": "rutters.com", "sheetz": "sheetz.com", "shell": "shell.com",
    "speedway": "speedway.com", "stewarts shops": "stewartsshops.com", "sunoco": "sunoco.com", "valero": "valero.com", "wawa": "wawa.com",
    "and other stories": "stories.com", "511 tactical": "stories.com", "7 for all mankind": "7forallmankind.com", "abercrombie and fitch": "abercrombie.com",
    "aeropostale": "aeropostale.com", "agnes b": "agnesb.com", "alexander mcqueen": "alexandermcqueen.com", "alice plus olivia": "aliceandolivia.com",
    "allsaints": "allsaints.com", "altard state": "altardstate.com", "american eagle outfitters": "ae.com", "ann taylor": "anntaylor.com", "arcteryx": "arcteryx.com",
    "ardene": "ardene.com", "aritzia": "aritzia.com", "arket": "arket.com", "aubade": "aubade.com", "aw lab": "aw-lab.com", "ba and sh": "ba-sh.com",
    "babygap": "gapinc.com", "balenciaga": "balenciaga.com", "barbour": "barbour.com", "bershka": "bershka.com", "betty barclay": "bettybarclay.com",
    "bimba y lola": "bimbaylola.com", "body glove": "bodyglove.com", "boggi milano": "boggi.com", "bonobos": "bonobos.com", "boot barn": "bootbarn.com",
    "bras n things": "brasnthings.com", "brunello cucinelli": "shop.brunellocucinelli.com", "buck mason": "buckmason.com", "buckle": "buckle.com",
    "burberry": "us.burberry.com", "calida": "calida.com", "calliope": "calliope.style", "carhartt work in progress": "us.carhartt-wip.com", "carters": "carters.com",
    "catherines": "catherines.com", "celine": "celine.com", "celio": "celio.com", "champion": "champion.com", "chanel": "chanel.com",
    "charlotte russe": "charlotterusse.com", "christopher and banks": "christopherandbanks.com", "club monaco": "clubmonaco.com", "cotelac": "cotelac.fr",
    "cycle gear": "cyclegear.com", "davids bridal": "davidsbridal.com", "derimod": "derimod.com.tr", "desigual": "desigual.com", "diesel": "diesel.com",
    "dior": "dior.com", "dkny": "dkny.com", "dolce and gabbana": "dolcegabbana.com", "dress barn": "dressbarn.com", "dtlr": "dtlr.com", "du pareil au meme": "dpam.com",
    "duluth trading company": "duluthtrading.com", "dunhill": "dunhill.com", "dxl mens apparel": "dxl.com", "earthbound trading company": "earthboundtrading.com",
    "eddie bauer": "eddiebauer.com", "eileen fisher": "eileenfisher.com", "elena miro": "elenamiro.com", "elisabetta franchi": "elisabettafranchi.com",
    "emporio armani": "armani.com", "evereve": "evereve.com", "everything but water": "everythingbutwater.com", "express": "express.com", "express men": "express.com",
    "fabletics": "fabletics.com", "falconeri": "falconeri.com", "fendi": "fendi.com", "free people": "freepeople.com", "french connection": "frenchconnection.com",
    "fusalp": "fusalp.com", "g star raw": "g-star.com", "gabes": "gabesstores.com", "gap body": "gapinc.com", "gap factory": "gapinc.com", "gap kids": "gapinc.com",
    "gerry weber": "gerryweber.com", "giordano": "giordano.com", "giorgio armani": "armani.com", "givenchy": "givenchy.com", "gucci": "gucci.com",
    "gudrun sjoden": "gudrunsjoden.com", "guess": "guess.com", "gymboree": "gymboree.com", "haggar": "haggar.com", "halfprice": "halfprice.eu",
    "hanesbrands": "hanes.com", "happy socks": "happysocks.com", "helly hansen": "hellyhansen.com", "hermes": "hermes.com", "hugo boss": "hugoboss.com",
    "hurley": "hurley.com", "indochino": "indochino.com", "intimissimi": "intimissimi.com", "intimissimi uomo": "intimissimi.com", "izod": "izod.com",
    "j mclaughlin": "jmclaughlin.com", "jjill": "jjill.com", "jacadi": "jacadi.fr", "jack and jones": "jackjones.com", "janie and jack": "janieandjack.com",
    "jil sander": "jilsander.com", "jockey": "jockey.com", "johnny was": "johnnywas.com", "just over the top": "jott.com", "karl lagerfeld": "karllagerfeld.com",
    "kate spade new york": "katespade.com", "kenzo": "kenzo.com", "kiabi": "kiabi.com", "kig l": "kigili.com", "kookai": "kookai.fr", "la martina": "lamartina.com",
    "la vie en rose": "lavieenrose.com", "lacoste": "lacoste.com", "lane bryant": "lanebryant.com", "le coq sportif": "lecoqsportif.com", "lee cooper": "leecooper.com",
    "levis": "levi.com", "lids": "lids.com", "lilly pulitzer": "lillypulitzer.com", "liu jo": "liujo.com", "loft": "loft.com", "loro piana": "us.loropiana.com",
    "louis vuitton": "us.louisvuitton.com", "lucky brand": "luckybrand.com", "luisa spagnoli": "luisaspagnoli.com", "mackage": "mackage.com", "madewell": "madewell.com",
    "maidenform": "maidenform.com", "mango": "shop.mango.com", "marc cain": "marc-cain.com", "marc jacobs": "marcjacobs.com", "marc opolo": "marc-o-polo.com",
    "marine layer": "marinelayer.com", "massimo dutti": "massimodutti.com", "maurices": "maurices.com", "max mara": "us.maxmara.com", "mayoral": "mayoral.com",
    "michael kors": "michaelkors.com", "momoni": "momoni.it", "napapijri": "napapijri.com", "nautica": "nautica.com", "new york and company": "nyandcompany.com",
    "north sails": "northsails.com", "nudie jeans": "nudiejeans.com", "oneill": "us.oneill.com", "once upon a child": "onceuponachild.com",
    "oshkosh bgosh": "carters.com", "oysho": "oysho.com", "pacsun": "pacsun.com", "paul smith": "paulsmith.com", "pendleton": "pendleton-usa.com",
    "pepe jeans": "pepejeans.com", "peter millar": "petermillar.com", "pierre cardin": "pierrecardin.com", "pink": "victoriassecret.com",
    "platos closet": "platoscloset.com", "polo ralph lauren": "ralphlauren.com", "prada": "prada.com", "primark": "primark.com",
    "princesse tamtam": "princessetamtam.com", "promod": "promod.com", "pull and bear": "pullandbear.com", "puma outlet": "eu.puma.com", "quiksilver": "quiksilver.com",
    "rally house": "rallyhouse.com", "reebok": "reebok.com", "rip curl": "ripcurl.com", "riu paris": "riuparis.fr", "robert graham": "robertgraham.us",
    "roberto cavalli": "robertocavalli.com", "rodd and gunn": "roddandgunn.com", "rue21": "rue21.com", "saint laurent": "ysl.com", "salomon": "salomon.com",
    "scrubs and beyond": "scrubsandbeyond.com", "sezane": "sezane.com", "shiekh": "shiekh.com", "sinsay": "sinsay.com", "skims": "skims.com",
    "soft surroundings": "softsurroundings.com", "spanx": "spanx.com", "st john": "stjohnknits.com", "st john outlet": "stjohnknits.com",
    "state and liberty": "stateandliberty.com", "stella mccartney": "stellamccartney.com", "stradivarius": "stradivarius.com", "suitsupply": "suitsupply.com",
    "superdry": "superdry.com", "sweaty betty": "sweatybetty.com", "tally weijl": "tally-weijl.com", "tartine et chocolat": "tartine-et-chocolat.com",
    "ted baker": "tedbaker.com", "terranova": "terranovastyle.com", "tezenis": "tezenis.com", "the childrens place": "childrensplace.com",
    "thom browne": "thombrowne.com", "tillys": "tillys.com", "timberland": "timberland.com", "tom ford": "tomford.com", "tommy bahama": "tommybahama.com",
    "tommy hilfiger": "usa.tommy.com", "tommy hilfiger kids": "usa.tommy.com", "topshop": "topshop.com", "torrid": "torrid.com", "tory burch": "toryburch.com",
    "true religion": "truereligion.com", "us polo assn": "uspoloassn.com", "under armour youth": "underarmour.com", "untuckit": "untuckit.com",
    "valentino": "valentino.com", "van heusen": "vanheusen.com", "vanessa bruno": "vanessabruno.com", "vero moda": "veromoda.com", "versace": "versace.com",
    "vertbaudet": "vertbaudet.fr", "vince": "vince.com", "volcom": "volcom.com", "wacoal": "wacoal-america.com", "weekend max mara": "us.weekendmaxmara.com",
    "white house black market": "whitehouseblackmarket.com", "wilsons leather": "wilsonsleather.com", "windsor": "windsorstore.com", "womensecret": "womensecret.com",
    "xxi forever": "urban-planet.com", "zadig and voltaire": "zadig-et-voltaire.com", "zumiez": "zumiez.com", "fannie may": "fanniemay.com",
    "gertrude hawk chocolates": "gertrudehawkchocolates.com", "leonidas": "leonidas.com", "neuhaus": "neuhauschocolates.com", "good neighbor pharmacy": "mygnp.com",
    "rite aid": "riteaid.com", "goodwill": "goodwill.org", "habitat for humanity restore": "habitat.org", "the salvation army": "salvationarmy.org",
    "carquest": "carquest.com", "fleetpride": "fleetpride.com", "interstate batteries": "interstatebatteries.com", "lkq": "lkqcorp.com",
    "napa auto parts": "napaonline.com", "yankee candle": "yankeecandle.com", "leica": "leica-camera.com", "omaha steaks": "omahasteaks.com",
    "half price books": "hpb.com", "kinokuniya": "kinokuniya.co.jp", "rad power bikes": "radpowerbikes.com", "trek": "trekbikes.com", "casper": "casper.com",
    "mattress warehouse": "mattresswarehouse.com", "original mattress factory": "originalmattress.com", "tempur pedic": "tempurpedic.com",
    "tuft and needle": "tuftandneedle.com", "yatas bedding": "yatasbedding.com.tr", "kohler": "kohler.com", "coccinelle": "coccinelle.com", "kipling": "us.kipling.com",
    "samsonite": "shop.samsonite.com", "tumi": "tumi.com", "vera bradley": "verabradley.com", "yellowkorner": "yellowkorner.com",
    "appliance repair by asurion": "asurion.com", "bevmo": "bevmo.com", "binnys beverage depot": "binnys.com",
    "fine wine and good spirits": "finewineandgoodspirits.com", "new hampshire liquor and wine outlet": "liquorandwineoutlets.com", "specs": "specsonline.com",
    "twin liquors": "twinliquors.com", "virginia abc": "abc.virginia.gov", "brookshire brothers pharmacy": "brookshirebrothers.com",
    "brookshires pharmacy": "brookshires.com", "discount drug mart": "discount-drugmart.com", "giant eagle pharmacy": "gianteagle.com",
    "giant pharmacy": "giantfood.com", "hannaford pharmacy": "hannaford.com", "hy vee pharmacy": "hy-vee.com", "kinney drugs": "kinneydrugs.com",
    "marcs pharmacy": "marcs.com", "tops pharmacy": "topsmarkets.com", "wegmans pharmacy": "wegmans.com", "dhgate": "dhgate.com", "banggood": "banggood.com",
    "wish": "wish.com", "groupon": "groupon.com", "slickdeals": "slickdeals.net", "retailmenot": "retailmenot.com", "zulily": "zulily.com", "first dibs": "1stdibs.com",
    "chairish": "chairish.com", "society six": "society6.com", "uncommon goods": "uncommongoods.com", "uline": "uline.com", "webstaurant store": "webstaurantstore.com",
    "google store": "store.google.com", "tiktok shop": "shop.tiktok.com", "whatnot": "whatnot.com", "woot": "woot.com", "hautelook": "nordstromrack.com",
    "gilt": "gilt.com", "rue la la": "ruelala.com", "nextdoor": "nextdoor.com", "ebth": "ebth.com", "shop goodwill": "shopgoodwill.com", "adorama": "adorama.com",
    "crutchfield": "crutchfield.com", "monoprice": "monoprice.com", "mcmaster carr": "mcmaster.com", "back market": "backmarket.com", "gopro": "gopro.com",
    "garmin": "garmin.com", "fitbit": "store.google.com", "anker": "anker.com", "sonos": "sonos.com", "logitech": "logitech.com", "razer": "razer.com",
    "asus": "asus.com", "acer": "acer.com", "hp": "hp.com", "lenovo": "lenovo.com", "microsoft store": "microsoft.com", "nintendo": "nintendo.com",
    "playstation store": "store.playstation.com", "playstation": "playstation.com", "xbox": "xbox.com", "epic games": "store.epicgames.com",
    "humble bundle": "humblebundle.com", "tcgplayer": "tcgplayer.com", "card kingdom": "cardkingdom.com", "bricklink": "bricklink.com", "dji": "dji.com",
    "ring": "ring.com", "eufy": "eufy.com", "roborock": "us.roborock.com", "corsair": "corsair.com", "beats by dre": "beatsbydre.com", "skullcandy": "skullcandy.com",
    "oura": "ouraring.com", "whoop": "whoop.com", "fashion nova": "fashionnova.com", "revolve": "revolve.com", "farfetch": "farfetch.com", "ssense": "ssense.com",
    "mr porter": "mrporter.com", "net a porter": "net-a-porter.com", "shopbop": "shopbop.com", "stadium goods": "stadiumgoods.com", "thredup": "thredup.com",
    "the real real": "therealreal.com", "realreal": "therealreal.com", "vestiaire": "vestiairecollective.com", "rent the runway": "renttherunway.com",
    "princess polly": "us.princesspolly.com", "boohoo": "boohoo.com", "pretty little thing": "prettylittlething.us", "lulus": "lulus.com",
    "white fox": "whitefoxboutique.com", "edikted": "edikted.com", "everlane": "everlane.com", "rothys": "rothys.com", "gymshark": "gymshark.com",
    "alo yoga": "aloyoga.com", "alo": "aloyoga.com", "alphalete": "alphaleteathletics.com", "youngla": "youngla.com", "true classic": "trueclassictees.com",
    "faherty": "fahertybrand.com", "johnnie o": "johnnie-o.com", "chubbies": "chubbiesshorts.com", "duluth trading": "duluthtrading.com", "kuhl": "kuhl.com",
    "cotopaxi": "cotopaxi.com", "backcountry": "backcountry.com", "sierra trading post": "sierra.com", "abercrombie kids": "abercrombie.com",
    "the black tux": "theblacktux.com", "kith": "kith.com", "supreme": "supreme.com", "bape": "us.bape.com", "stussy": "stussy.com", "culture kings": "culturekings.com",
    "tecovas": "tecovas.com", "ariat": "ariat.com", "brooks running": "brooksrunning.com", "saucony": "saucony.com", "keen": "keenfootwear.com", "aldo": "aldoshoes.com",
    "hibbett": "hibbett.com", "city beats": "hibbett.com", "eastbay": "footlocker.com", "costa del mar": "costadelmar.com", "zenni": "zennioptical.com",
    "goodr": "goodr.com", "blenders": "blenderseyewear.com", "rock bottom golf": "rockbottomgolf.com", "golf discount": "golfdiscount.com",
    "carls golfland": "carlsgolfland.com", "golf avenue": "golfavenue.com", "vice golf": "vicegolf.com", "cobra golf": "cobragolf.com", "pxg": "pxg.com",
    "scotty cameron": "scottycameron.com", "lab golf": "labgolf.com", "bushnell golf": "bushnellgolf.com", "good good golf": "goodgoodgolf.com",
    "good good": "goodgoodgolf.com", "bad birdie": "badbirdiegolf.com", "rhoback": "rhoback.com", "greyson": "greysonclothiers.com", "sub seventy": "golfsub70.com",
    "arccos": "arccosgolf.com", "rapsodo": "rapsodo.com", "trackman": "trackman.com", "golf wrx": "golfwrx.com", "ping golf": "ping.com",
    "tennis warehouse": "tennis-warehouse.com", "tackle warehouse": "tacklewarehouse.com", "hockey monkey": "hockeymonkey.com", "soccer dot com": "soccer.com",
    "rogue fitness": "roguefitness.com", "rogue": "roguefitness.com", "bowflex": "bowflex.com", "nordictrack": "nordictrack.com", "tonal": "tonal.com",
    "wilson": "wilson.com", "rawlings": "rawlings.com", "osprey": "osprey.com", "big agnes": "bigagnes.com", "sportsmans guide": "sportsmansguide.com",
    "castlery": "castlery.com", "lulu and georgia": "luluandgeorgia.com", "rugs usa": "rugsusa.com", "ruggable": "ruggable.com", "purple mattress": "purple.com",
    "saatva": "saatva.com", "sleep number": "sleepnumber.com", "brooklinen": "brooklinen.com", "boll and branch": "bollandbranch.com", "stanley": "stanley1913.com",
    "rtic": "rticoutdoors.com", "owala": "owalalife.com", "hydro flask": "hydroflask.com", "blackstone": "blackstoneproducts.com", "traeger": "traeger.com",
    "weber": "weber.com", "kitchenaid": "kitchenaid.com", "keurig": "keurig.com", "instant pot": "instantpot.com", "sharkninja": "sharkninja.com",
    "irobot": "irobot.com", "roomba": "irobot.com", "all clad": "all-clad.com", "hexclad": "hexclad.com", "caraway": "carawayhome.com",
    "webstaurant": "webstaurantstore.com", "blinds dot com": "blinds.com", "ballard designs": "ballarddesigns.com", "grandin road": "grandinroad.com",
    "frontgate": "frontgate.com", "serena and lily": "serenaandlily.com", "living spaces": "livingspaces.com", "american furniture warehouse": "afw.com",
    "bobs furniture": "mybobs.com", "rh": "rh.com", "rent a center": "rentacenter.com", "pc richard": "pcrichard.com", "zoro": "zoro.com", "rockler": "rockler.com",
    "lee valley": "leevalley.com", "burpee": "burpee.com", "glossier": "glossier.com", "colourpop": "colourpop.com", "color pop": "colourpop.com",
    "fenty beauty": "fentybeauty.com", "fenty": "fentybeauty.com", "rare beauty": "rarebeauty.com", "kylie cosmetics": "kyliecosmetics.com",
    "dermstore": "dermstore.com", "dr squatch": "drsquatch.com", "harrys": "harrys.com", "dollar shave club": "us.dollarshaveclub.com", "manscaped": "manscaped.com",
    "fragrance net": "fragrancenet.com", "fragrancex": "fragrancex.com", "scentbird": "scentbird.com", "clinique": "clinique.com", "estee lauder": "esteelauder.com",
    "vitacost": "vitacost.com", "thorne": "thorne.com", "athletic greens": "drinkag1.com", "bodybuilding dot com": "shop.bodybuilding.com", "huel": "huel.com",
    "liquid iv": "liquid-iv.com", "goodrx": "goodrx.com", "one eight hundred contacts": "1800contacts.com", "1800 contacts": "1800contacts.com",
    "olaplex": "olaplex.com", "moroccan oil": "moroccanoil.com", "sallys beauty": "sallybeauty.com", "hello fresh": "hellofresh.com", "blue apron": "blueapron.com",
    "home chef": "homechef.com", "misfits market": "misfitsmarket.com", "hungryroot": "hungryroot.com", "butcher box": "butcherbox.com", "goldbelly": "goldbelly.com",
    "one eight hundred flowers": "1800flowers.com", "1800 flowers": "1800flowers.com", "ftd": "ftd.com", "proflowers": "proflowers.com", "nuts dot com": "nuts.com",
    "wine dot com": "wine.com", "reserve bar": "reservebar.com", "shipt": "shipt.com", "imperfect foods": "misfitsmarket.com", "crowd cow": "crowdcow.com",
    "trade coffee": "drinktrade.com", "swiss colony": "swisscolony.com", "the vermont country store": "vermontcountrystore.com", "bjs wholesale": "bjs.com",
    "costco same day": "sameday.costco.com", "the farmers dog": "thefarmersdog.com", "farmers dog": "thefarmersdog.com", "osh kosh": "carters.com",
    "childrens place": "childrensplace.com", "hanna andersson": "hannaandersson.com", "melissa and doug": "melissaanddoug.com", "build a bear": "buildabear.com",
    "fat brain toys": "fatbraintoys.com", "mattel": "shop.mattel.com", "funko": "funko.com", "pokemon center": "pokemoncenter.com", "disney store": "disneystore.com",
    "shop disney": "disneystore.com", "entertainment earth": "entertainmentearth.com", "big bad toy store": "bigbadtoystore.com", "graco": "gracobaby.com",
    "crate and kids": "crateandbarrel.com", "learning express": "learningexpress.com", "abebooks": "abebooks.com", "audible": "audible.com", "powells": "powells.com",
    "better world books": "betterworldbooks.com", "alibris": "alibris.com", "chegg": "chegg.com", "teachers pay teachers": "teacherspayteachers.com",
    "cricut": "cricut.com", "vistaprint": "vistaprint.com", "shutterfly": "shutterfly.com", "zazzle": "zazzle.com", "minted": "minted.com",
    "custom ink": "customink.com", "sticker mule": "stickermule.com", "office max": "officedepot.com", "musicians friend": "musiciansfriend.com",
    "zzounds": "zzounds.com", "fender": "fender.com", "gibson": "gibson.com", "moleskine": "moleskine.com", "oriental trading": "orientaltrading.com",
    "halloween costumes": "halloweencostumes.com", "blick": "dickblick.com", "dick blick": "dickblick.com", "rockauto": "rockauto.com", "tire rack": "tirerack.com",
    "car parts dot com": "carparts.com", "jegs": "jegs.com", "summit racing": "summitracing.com", "fcp euro": "fcpeuro.com", "americantrucks": "americantrucks.com",
    "j and p cycles": "jpcycles.com", "etrailer": "etrailer.com", "weathertech": "weathertech.com", "brilliant earth": "brilliantearth.com", "mejuri": "mejuri.com",
    "jomashop": "jomashop.com", "chrono twenty four": "chrono24.com", "bobs watches": "bobswatches.com", "tiffany": "tiffany.com", "tiffanys": "tiffany.com",
    "casio": "casio.com", "james avery": "jamesavery.com", "apmex": "apmex.com", "jm bullion": "jmbullion.com", "sd bullion": "sdbullion.com", "ysl": "ysl.com",
    "bottega": "bottegaveneta.com", "away luggage": "awaytravel.com", "bergdorf goodman": "bergdorfgoodman.com", "bergdorf": "bergdorfgoodman.com",
    "cars dot com": "cars.com", "cars com": "cars.com", "autotrader": "autotrader.com", "cargurus": "cargurus.com", "kelley blue book": "kbb.com", "kbb": "kbb.com",
    "truecar": "truecar.com", "edmunds": "edmunds.com", "carfax": "carfax.com", "carvana": "carvana.com", "rv trader": "rvtrader.com", "cycle trader": "cycletrader.com",
    "boat trader": "boattrader.com", "bring a trailer": "bringatrailer.com", "cars and bids": "carsandbids.com", "hemmings": "hemmings.com", "turo": "turo.com",
    "zillow": "zillow.com", "realtor dot com": "realtor.com", "realtor com": "realtor.com", "redfin": "redfin.com", "trulia": "trulia.com", "homes dot com": "homes.com",
    "apartments dot com": "apartments.com", "apartments com": "apartments.com", "zumper": "zumper.com", "hotpads": "hotpads.com", "rent dot com": "rent.com",
    "opendoor": "opendoor.com", "furnished finder": "furnishedfinder.com", "stubhub": "stubhub.com", "vivid seats": "vividseats.com", "gametime": "gametime.co",
    "live nation": "livenation.com", "tickpick": "tickpick.com", "fandango": "fandango.com", "eventbrite": "eventbrite.com", "atom tickets": "atomtickets.com",
    "telecharge": "telecharge.com",
}.items()})
# Nicknames, short names, and how names get misheard.
SAME_STORE = {
    "wally world": "walmart", "wal mart": "walmart", "wall mart": "walmart", "all mart": "walmart", "tar jay": "target", "tar get": "target", "tarjay": "target",
    "targets": "target", "sams": "sams club", "sam s club": "sams club", "bj s": "bjs", "public s": "publix", "publics": "publix", "pub licks": "publix",
    "public": "publix", "hairs teeter": "harris teeter", "harris teeters": "harris teeter", "harris theater": "harris teeter", "harris feeder": "harris teeter",
    "harris cheater": "harris teeter", "paris teeter": "harris teeter", "the teeter": "harris teeter", "krogers": "kroger", "crow girl": "kroger",
    "food line": "food lion", "whole food": "whole foods", "wholefoods": "whole foods", "trader joe s": "trader joes", "trader joe": "trader joes",
    "traitor joes": "trader joes", "aldis": "aldi", "all d": "aldi", "aldi s": "aldi", "little": "lidl", "lead all": "lidl", "leedle": "lidl", "h e b": "heb",
    "the pig": "piggly wiggly", "the piggly wiggly": "piggly wiggly", "pigly wigly": "piggly wiggly", "the fresh market": "fresh market", "insta cart": "instacart",
    "insta card": "instacart", "stack card": "instacart", "stack cart": "instacart", "instant cart": "instacart", "and stack card": "instacart", "best by": "best buy",
    "best bye": "best buy", "new egg": "newegg", "microcenter": "micro center", "game stop": "gamestop", "b h": "b and h", "bh photo": "b and h",
    "b and h photo": "b and h", "depot": "home depot", "the depot": "home depot", "home depo": "home depot", "loews": "lowes", "lows": "lowes", "lowe s": "lowes",
    "ace": "ace hardware", "way fair": "wayfair", "i kea": "ikea", "eye kea": "ikea", "ikeas": "ikea", "homegoods": "home goods", "macy s": "macys", "macies": "macys",
    "nordstroms": "nordstrom", "kohl s": "kohls", "coals": "kohls", "coles": "kohls", "calls": "kohls", "bulk": "belk", "j c penney": "jcpenney",
    "jc penney": "jcpenney", "jc penny": "jcpenney", "penneys": "jcpenney", "t j maxx": "tj maxx", "tj max": "tj maxx", "tjmaxx": "tj maxx", "t j max": "tj maxx",
    "ross dress for less": "ross", "the gap": "gap", "jcrew": "j crew", "hm": "h and m", "sheen": "shein", "she in": "shein", "she n": "shein", "timu": "temu",
    "tea moo": "temu", "tee moo": "temu", "lulu lemon": "lululemon", "lulu": "lululemon", "lou lou lemon": "lululemon", "viori": "vuori", "nikes": "nike",
    "adidas store": "adidas", "underarmor": "under armour", "under armor": "under armour", "footlocker": "foot locker", "stock x": "stockx",
    "the north face": "north face", "l l bean": "ll bean", "elbene": "ll bean", "car heart": "carhartt", "carhart": "carhartt", "carhartts": "carhartt",
    "dick s sporting goods": "dicks sporting goods", "dick s": "dicks", "dix": "dicks", "dixie sporting goods": "dicks sporting goods", "academy": "academy sports",
    "bass pro shops": "bass pro", "bass pro shop": "bass pro", "base pro": "bass pro", "pga superstore": "pga tour superstore", "the pga store": "pga tour superstore",
    "pga store": "pga tour superstore", "taylor made": "taylormade", "calloway": "callaway", "title list": "titleist", "tightlist": "titleist", "foot joy": "footjoy",
    "travis matthew": "travis mathew", "sephoras": "sephora", "the fora": "sephora", "ultra": "ulta", "ulta beauty": "ulta", "alta": "ulta",
    "bath and body": "bath and body works", "bath body works": "bath and body works", "wall greens": "walgreens", "c v s": "cvs", "g n c": "gnc", "g and c": "gnc",
    "q v c": "qvc", "r e i": "rei", "d s w": "dsw", "pet smart": "petsmart", "pet co": "petco", "auto zone": "autozone", "oreilly": "oreillys",
    "oreilly auto parts": "oreillys", "o reillys": "oreillys", "advanced auto": "advance auto parts", "advance auto part": "advance auto parts",
    "barnes noble": "barnes and noble", "barns and noble": "barnes and noble", "marketplace": "facebook marketplace", "market place": "facebook marketplace",
    "fb marketplace": "facebook marketplace", "door dash": "doordash", "grub hub": "grubhub", "uber eat": "uber eats", "your eats": "uber eats",
    "over eats": "uber eats", "hoover eats": "uber eats", "uber reads": "uber eats", "uber heats": "uber eats", "uberheats": "uber eats", "e bay": "ebay",
    "etzy": "etsy", "etsi": "etsy", "itsy": "etsy", "chewies": "chewy", "chewys": "chewy", "chewey": "chewy", "alto": "ulta", "temo": "temu", "teemu": "temu",
    "a key": "ikea", "a kia": "ikea", "food lions": "food lion", "told navy": "old navy", "old maybe": "old navy", "all navy": "old navy",
    "pea tour superstore": "pga tour superstore", "amazon prime": "amazon", "prime": "amazon", "amazon fresh": "amazon", "dicks sporting good": "dicks sporting goods",
    "second swing golf": "2nd swing", "old navies": "old navy", "vineyard vine": "vineyard vines", "jos a banks": "jos a bank", "joseph a bank": "jos a bank",
    "men s wearhouse": "mens wearhouse", "victoria secret": "victorias secret", "tarzhay": "target", "tar zhay": "target", "targay": "target", "wallyworld": "walmart",
    "wal martz": "walmart", "wallmart": "walmart", "super walmart": "walmart", "walmart plus": "walmart", "walmart grocery": "walmart", "costcos": "costco",
    "sam club": "sams club", "homey depot": "home depot", "hd": "home depot", "bb and b": "bed bath and beyond", "bed bath": "bed bath and beyond",
    "bath and body workz": "bath and body works", "dollar store": "dollar general", "the dollar store": "dollar tree", "teej maxx": "tj maxx", "t j": "tj maxx",
    "tjs": "trader joes", "nordy": "nordstrom", "nordys": "nordstrom", "the rack": "nordstrom rack", "neimans": "neiman marcus", "saks fifth": "saks",
    "a and f": "abercrombie", "urban": "urban outfitters", "anthro": "anthropologie", "vs": "victorias secret", "crate": "crate and barrel",
    "academy sports and outdoors": "academy sports", "academy outdoors": "academy sports", "field and stream": "dicks sporting goods",
    "pga tour store": "pga tour superstore", "golf superstore": "pga tour superstore", "pga super store": "pga tour superstore", "callaway golf": "callaway",
    "taylormade golf": "taylormade", "toys are us": "toys r us", "babies r us": "toys r us", "walgreen": "walgreens", "right aid": "rite aid", "petsmarts": "petsmart",
    "oreilly auto": "oreillys", "ashleys": "ashley furniture", "wholefood": "whole foods", "the whole foods": "whole foods", "bi lo": "food lion",
    "b and n": "barnes and noble", "barnes": "barnes and noble", "barnes and nobles": "barnes and noble", "books a millions": "books a million",
    "michaels crafts": "michaels", "joanns": "michaels", "hobby lobbies": "hobby lobby", "micro centers": "micro center", "bestbuys": "best buy", "bust buy": "best buy",
    "apple dot com": "apple store", "the apple store": "apple store", "under armour outlet": "under armour", "nike outlet": "nike", "adidas outlet": "adidas",
    "polo store": "ralph lauren", "sherwin": "sherwin williams", "sherman williams": "sherwin williams", "tsc": "tractor supply", "ace hardware store": "ace hardware",
    "sunglasses hut": "sunglass hut", "warby parkers": "warby parker", "vitamin shop": "vitamin shoppe", "sally": "sally beauty", "sallys": "sally beauty",
    "sephora at kohls": "sephora", "footlockers": "foot locker", "champs": "champs sports", "stockx dot com": "stockx", "goodwill store": "goodwill",
    "platos": "platos closet", "fb market place": "facebook marketplace", "fb market": "facebook marketplace", "craig list": "craigslist",
    "craigslist dot com": "craigslist", "alley express": "aliexpress", "alibabas": "alibaba", "she in dot com": "shein", "home good": "home goods",
    "homegood": "home goods", "lululemons": "lululemon", "vineyard vines store": "vineyard vines", "guitar centers": "guitar center", "discount tires": "discount tire",
    "tire place": "discount tire", "kay": "kay jewelers", "kays": "kay jewelers", "kay jewelry": "kay jewelers", "jareds": "jared", "zales jewelers": "zales",
    "bass pros": "bass pro", "cabelas store": "cabelas", "rei co op": "rei", "buckees": "buc ees", "bucky s": "buc ees", "buckys": "buc ees", "sticks": "dicks",
    "marshals": "marshalls", "marshall s": "marshalls", "apple": "apple store", "mens warehouse": "mens wearhouse", "men s warehouse": "mens wearhouse",
    "the mens warehouse": "mens wearhouse", "arrow postale": "aeropostale", "aero postal": "aeropostale", "abercrombie and finch": "abercrombie", "wegman s": "wegmans",
    "food line grocery": "food lion",
}
RESTAURANTS = {
    "mcdonalds": "mcdonalds.com", "chick fil a": "chick-fil-a.com", "wendys": "wendys.com", "burger king": "bk.com", "taco bell": "tacobell.com",
    "chipotle": "chipotle.com", "subway": "subway.com", "dominos": "dominos.com", "pizza hut": "pizzahut.com", "papa johns": "papajohns.com",
    "little caesars": "littlecaesars.com", "kfc": "kfc.com", "popeyes": "popeyes.com", "bojangles": "bojangles.com", "zaxbys": "zaxbys.com",
    "raising canes": "raisingcanes.com", "canes": "raisingcanes.com", "cookout": "cookout.com", "five guys": "fiveguys.com", "whataburger": "whataburger.com",
    "in n out": "in-n-out.com", "shake shack": "shakeshack.com", "culvers": "culvers.com", "sonic": "sonicdrivein.com", "arbys": "arbys.com",
    "jimmy johns": "jimmyjohns.com", "jersey mikes": "jerseymikes.com", "firehouse subs": "firehousesubs.com", "panera": "panerabread.com", "starbucks": "starbucks.com",
    "dunkin": "dunkindonuts.com", "krispy kreme": "krispykreme.com", "dairy queen": "dairyqueen.com", "waffle house": "wafflehouse.com", "ihop": "ihop.com",
    "cracker barrel": "crackerbarrel.com", "olive garden": "olivegarden.com", "texas roadhouse": "texasroadhouse.com", "outback": "outback.com",
    "longhorn": "longhornsteakhouse.com", "chilis": "chilis.com", "applebees": "applebees.com", "red lobster": "redlobster.com",
    "buffalo wild wings": "buffalowildwings.com", "wingstop": "wingstop.com", "panda express": "pandaexpress.com", "moes": "moes.com", "qdoba": "qdoba.com",
    "cava": "cava.com", "sweetgreen": "sweetgreen.com", "tropical smoothie": "tropicalsmoothiecafe.com", "smoothie king": "smoothieking.com",
    "crumbl": "crumblcookies.com", "insomnia cookies": "insomniacookies.com", "cheesecake factory": "thecheesecakefactory.com", "mcmenamins": "mcmenamins.com",
    "nobu": "noburestaurants.com", "romantik": "romantikhotels.com", "mrs fields": "mrsfields.com", "nothing bundt cakes": "nothingbundtcakes.com",
    "itsugar": "itsugar.com", "kilwins": "kilwins.com", "rocky mountain chocolate factory": "rmcf.com", "sees candies": "sees.com", "nespresso": "nespresso.com",
    "bakers delight": "bakersdelight.com.au", "cobs bread": "cobsbread.com", "delifrance": "delifrance.com", "great harvest bread company": "greatharvest.com",
    "ole and steen": "lagkagehuset.dk", "paris baguette": "paris.co.kr", "100 montaditos": "spain.100montaditos.com",
    "54th street grill and bar": "54thstreetrestaurants.com", "aladdins eatery": "aladdins.com", "anthonys coal fired pizza": "acfp.com", "bc pizza": "bc.pizza",
    "barros pizza": "barrospizza.com", "bartaco": "bartaco.com", "beef obradys": "beefobradys.com", "benihana": "benihana.com", "black angus": "blackangus.com",
    "black bear diner": "blackbeardiner.com", "bob evans": "bobevans.com", "bonefish grill": "bonefishgrill.com", "boston pizza": "bostonpizza.com",
    "bubba gump shrimp company": "bubbagump.com", "bubbas 33": "bubbas33.com", "buca di beppo": "dineatbuca.com", "buffalo wings and rings": "wingsandrings.com",
    "cafe rio": "caferio.com", "california pizza kitchen": "cpk.com", "carrabbas italian grill": "carrabbas.com", "cheddars": "cheddars.com",
    "chuck e cheese": "chuckecheese.com", "chuys": "chuys.com", "cicis": "cicis.com", "coco ichibanya": "ichibanya.co.jp", "condado tacos": "condadotacos.com",
    "coopers hawk": "chwinery.com", "cotton patch cafe": "cottonpatch.com", "country pride": "ta-petro.com", "davannis": "davannis.com",
    "dave and busters": "daveandbusters.com", "del friscos double eagle steakhouse": "delfriscos.com", "dennys": "dennys.com", "dickeys barbecue pit": "dickeys.com",
    "din tai fung": "dintaifung.com.tw", "donatos pizza": "donatos.com", "eatn park": "eatnpark.com", "eggs up grill": "eggsupgrill.com",
    "famous daves": "famousdaves.com", "first watch": "firstwatch.com", "flemings": "flemingssteakhouse.com", "fogo de chao": "fogodechao.com.br",
    "fords garage": "fordsgarageusa.com", "foxs pizza den": "foxspizza.com", "fuddruckers": "fuddruckers.com", "gattis pizza": "mrgattispizza.com",
    "gen korean bbq": "genkoreanbbq.com", "giordanos pizzeria": "giordanos.com", "godfathers pizza": "godfathers.com", "golden corral": "goldencorral.com",
    "grimaldis pizzeria": "grimaldispizzeria.com", "gringos mexican kitchen": "gringostexmex.com", "happys pizza": "happyspizza.com",
    "hard rock cafe": "shop.hardrock.com", "hawksmoor": "thehawksmoor.com", "hooters": "hooters.com", "hosss steak and sea house": "hosss.com",
    "huddle house": "huddlehouse.com", "huhot": "huhot.com", "il fornaio": "ilfornaio.com", "ippudo": "ippudo.com", "iron skillet": "ta-petro.com",
    "j alexanders": "jalexanders.com", "jack astors": "jackastors.com", "jasons deli": "jasonsdeli.com", "jets pizza": "jetspizza.com", "jim n nicks": "jimnnicks.com",
    "johns incredible pizza": "johnspizza.com", "kekes breakfast cafe": "kekes.com", "kona grill": "konagrill.com", "larosas pizzeria": "larosas.com",
    "lazy dog": "lazydogrestaurants.com", "ledo pizza": "ledopizza.com", "legal sea foods": "legalseafoods.com", "logans roadhouse": "logansroadhouse.com",
    "lou malnatis pizzeria": "loumalnatis.com", "lubys": "lubys.com", "lucilles smokehouse bbq": "lucillesbbq.com", "lupe tortilla": "tex-mex.com",
    "maggianos little italy": "maggianos.com", "marie callenders": "mariecallenders.com", "marks pizzeria": "markspizzeria.com", "mazzios": "mazzios.com",
    "mcalisters deli": "mcalistersdeli.com", "mccormick and schmicks": "mccormickandschmicks.com", "mellow mushroom": "mellowmushroom.com",
    "mendocino farms": "mendocinofarms.com", "metro diner": "metrodiner.com", "millers ale house": "millersalehouse.com", "mimis cafe": "mimiscafe.com",
    "mission bbq": "mission-bbq.com", "monicals pizza": "monicals.com", "mortons the steakhouse": "mortons.com", "mountain mikes": "mountainmikespizza.com",
    "ninety nine restaurant and pub": "99restaurants.com", "noodles and company": "noodles.com", "north italia": "northitalia.com", "old chicago": "oldchicago.com",
    "ono hawaiian bbq": "onohawaiianbbq.com", "pf changs": "pfchangs.com", "pancheros mexican grill": "pancheros.com", "papa ginos": "papaginos.com",
    "pei wei": "peiwei.com", "peter piper pizza": "peterpiperpizza.com", "piada italian street food": "mypiada.com", "pizza factory": "pizzafactory.com",
    "pizza ranch": "pizzaranch.com", "quaker steak and lube": "thelube.com", "rainforest cafe": "rainforestcafe.com", "red robin": "redrobin.com",
    "ribcrib": "ribcrib.com", "round table pizza": "roundtablepizza.com", "ruby tuesday": "rubytuesday.com", "ruths chris steak house": "ruthschris.com",
    "saizeriya": "saizeriya.co.jp", "saltgrass steak house": "saltgrass.com", "salvatores old fashioned pizzeria": "salvatores.com", "seasons 52": "seasons52.com",
    "shakeys": "shakeys.com", "silver diner": "silverdiner.com", "sizzler": "sizzler.com", "skyline chili": "skylinechili.com",
    "snappy tomato pizza": "snappytomato.com", "sonnys bbq": "sonnysbbq.com", "stoney river": "stoneyriver.com", "sunset grill": "sunsetgrill.ca",
    "teds montana grill": "tedsmontanagrill.com", "the cheesecake factory": "thecheesecakefactory.com", "the chopped leaf": "choppedleaf.ca",
    "the melting pot": "meltingpot.com", "the old spaghetti factory": "osf.com", "toppers pizza": "toppers.com", "true food kitchen": "truefoodkitchen.com",
    "twin peaks": "twinpeaksrestaurant.com", "uno pizzeria and grill": "unos.com", "village inn": "villageinn.com", "wagamama": "wagamama.com",
    "yard house": "yardhouse.com", "zippys": "zippys.com", "brewdog": "brewdog.com", "the brass tap": "brasstapbeerbar.com", "andys frozen custard": "eatandys.com",
    "baskin robbins": "baskinrobbins.com", "ben and jerrys": "benjerry.com", "brusters ice cream": "brusters.com", "cold stone creamery": "coldstonecreamery.com",
    "graeters": "graeters.com", "haagen dazs": "icecream.com", "handels homemade ice cream": "handelsicecream.com", "jenis splendid ice cream": "jenis.com",
    "jeremiahs italian ice": "jeremiahsice.com", "llaollao": "llaollaoweb.com", "menchies": "menchies.com", "ritas italian ice": "ritasice.com",
    "salt and straw": "saltandstraw.com", "a and w": "awrestaurants.com", "allantico vinaio": "allanticovinaio.com", "american deli": "americandeli.com",
    "auntie annes": "auntieannes.com", "bafang dumpling": "8way.com.tw", "bill miller bar b q": "billmillerbbq.com", "biscuitville": "biscuitville.com",
    "blackjack pizza": "blackjackpizza.com", "boston market": "bostonmarket.com", "braums": "braums.com", "brueggers bagels": "brueggers.com",
    "bubbakoos burritos": "bubbakoos.com", "buona": "buona.com", "burgerfuel": "burgerfuel.com", "cafe zupas": "cafezupas.com",
    "california fish grill": "cafishgrill.com", "capriottis": "capriottis.com", "captain ds": "captainds.com", "carls jr": "carlsjr.com",
    "charleys philly steaks": "charleys.com", "chicken express": "chickene.com", "chicken salad chick": "chickensaladchick.com", "chopt": "choptsalad.com",
    "churchs chicken": "juicipattiesusa.com", "cinnabon": "cinnabon.com", "costa vida": "costavida.com", "costco food court": "costco.com",
    "cottage inn pizza": "cottageinn.com", "daves hot chicken": "daveshotchicken.com", "del taco": "deltaco.com", "dibellas subs": "dibellas.com",
    "dog haus": "doghaus.com", "dq grill and chill": "dairyqueen.com", "duck donuts": "duckdonuts.com", "east of chicago pizza": "eastofchicago.com",
    "einstein bros bagels": "einsteinbros.com", "el pollo loco": "elpolloloco.com", "farmer boys": "farmerboys.com", "fatburger": "fatburger.com",
    "fazolis": "fazolis.com", "fireaway pizza": "fireaway.co.uk", "freddys": "freddys.com", "gioninos pizzeria": "gioninos.com", "golden chick": "goldenchick.com",
    "great american cookies": "greatamericancookies.com", "guthries": "guthrieschicken.com", "habit burger and grill": "habitburger.com", "hardees": "hardees.com",
    "hesburger": "hesburger.fi", "honey baked ham": "honeybaked.com", "hopdoddy burger bar": "hopdoddy.com", "hungry howies": "hungryhowies.com",
    "hunt brothers pizza": "huntbrotherspizza.com", "ikes love and sandwiches": "ikessandwich.com", "ikea bistro": "ikea.com", "ikea restaurant": "ikea.com",
    "imos pizza": "imospizza.com", "in n out burger": "in-n-out.com", "itsu": "itsu.com", "jack in the box": "jackinthebox.com", "jamba": "jamba.com",
    "jersey mikes subs": "jerseymikes.com", "jollibee": "jollibee.com.ph", "kineya mugimaru": "gourmet-kineya.co.jp",
    "krispy krunchy chicken": "locations.krispykrunchy.com", "krystal": "krystal.com", "kura sushi": "kurasushi.co.jp", "l and l drive inn": "hawaiianbarbecue.com",
    "l and l hawaiian barbecue": "hawaiianbarbecue.com", "laynes chicken fingers": "layneschickenfingers.com", "lees famous recipe chicken": "leesfamousrecipe.com",
    "lees sandwiches": "leesandwiches.com", "long john silvers": "ljsilvers.com", "lotteria": "lotteeatz.com", "marcos pizza": "marcos.com",
    "marrybrown": "marrybrown.com", "meson sandwiches": "elmesonsandwiches.com", "moes southwest grill": "moes.com", "mooyah": "mooyah.com", "mr hero": "mrhero.com",
    "nick the greek": "nickthegreek.com", "oakberry acai bowls": "oakberry.com", "p terrys": "pterrys.com", "papa murphys": "papamurphys.com",
    "pepper lunch": "pepperlunch.com", "philly pretzel factory": "phillypretzelfactory.com", "pizza bolis": "pizzabolis.com", "pizza hut delivery": "pizzahut.com",
    "pizza hut express": "pizzahut.com", "pizza inn": "pizzainn.com", "pizza nova": "pizzanova.com", "playa bowls": "playabowls.com", "pollo campero": "us.campero.com",
    "pollo tropical": "pollotropical.com", "portillos": "portillos.com", "potato corner": "potatocorner.com", "potbelly": "potbelly.com",
    "pressed juicery": "pressed.com", "primohoagies": "primohoagies.com", "quiznos": "quiznos.com", "rosatis pizza": "myrosatis.com", "rubios": "rubios.com",
    "sarku japan": "sarkujapan.com", "sbarro": "sbarro.com", "schlotzskys": "schlotzskys.com", "shahs halal food": "shahshalalfood.com",
    "shipley do nuts": "shipleydonuts.com", "slim chickens": "slimchickens.com", "smashburger": "smashburger.com", "snarfs sandwiches": "eatsnarfs.com",
    "sourdough and co": "sourdoughandco.com", "speedy cafe": "speedway.com", "steak n shake": "steaknshake.com", "taco bell cantina": "locations.tacobell.com",
    "taco bueno": "tacobueno.com", "taco cabana": "tacocabana.com", "taco casa": "tacocasatexas.com", "taco johns": "tacojohns.com", "taco palenque": "tacopalenque.com",
    "taco time": "tacotime.com", "taco time northwest": "tacotimenw.com", "telepizza": "telepizza.es", "teriyaki madness": "teriyakimadness.com",
    "thai express": "thaiexpress.ca", "tkk fried chicken": "tkkinc.com.tw", "torchys tacos": "torchystacos.com", "tropical smoothie cafe": "tropicalsmoothiecafe.com",
    "tudors biscuit world": "tudorsbiscuitworld.com", "urban plates": "urbanplates.com", "velvet taco": "velvettaco.com", "vocelli pizza": "vocellipizza.com",
    "voodoo doughnut": "voodoodoughnut.com", "wayback burgers": "waybackburgers.com", "wetzels pretzels": "wetzels.com", "white castle": "whitecastle.com",
    "wienerschnitzel": "wienerschnitzel.com", "yoshinoya": "yoshinoya.com", "zambrero": "zambrero.com.au", "85 c bakery cafe": "85cafe.com",
    "aroma espresso bar": "aroma.co.il", "aroma joes": "aromajoes.com", "better buzz coffee": "betterbuzzcoffee.com", "biggby coffee": "biggby.com",
    "black rock coffee": "br.coffee", "blank street coffee": "blankstreet.com", "blue bottle coffee": "bluebottlecoffee.com", "cafe coffee day": "cafecoffeeday.com",
    "cafe du monde": "shop.cafedumonde.com", "cafe joyeux": "cafejoyeux.com", "caffe nero": "caffenero.com", "caribou coffee": "cariboucoffee.com",
    "columbus cafe": "columbuscafe.com", "corner bakery": "cornerbakerycafe.com", "dutch bros coffee": "dutchbros.com", "el and n": "elnlondon.com",
    "ellianos coffee": "ellianos.com", "hteao": "hteao.com", "joe and the juice": "joejuice.com", "kung fu tea": "kungfutea.com",
    "la colombe coffee roasters": "lacolombe.com", "lavazza": "lavazza.com", "le pain quotidien": "lepainquotidien.com", "macu tea": "macutea.com.tw",
    "mccafe": "mcdonalds.com", "nanas green tea": "nanasgreentea.com", "peets coffee": "peets.com", "philz coffee": "philzcoffee.com",
    "scooters coffee": "scooterscoffee.com", "segafredo": "segafredo.it", "starbucks reserve": "starbucksreserve.com",
    "stumptown coffee roasters": "stumptowncoffee.com", "tatte bakery and cafe": "tattebakery.com", "the coffee bean and tea leaf": "coffeebean.com",
    "the human bean": "thehumanbean.com", "tim hortons": "timhortons.com", "wild bean cafe": "bp.com", "bar louie": "barlouie.com", "gopuff": "gopuff.com",
    "opentable": "opentable.com", "resy": "resy.com", "toast tab": "toasttab.com", "seamless": "seamless.com", "postmates": "postmates.com", "caviar": "trycaviar.com",
    "ezcater": "ezcater.com", "chownow": "chownow.com",
}
SAME_RESTAURANT = {
    "mickey ds": "mcdonalds", "mickey d s": "mcdonalds", "mcdonald s": "mcdonalds", "chick filet": "chick fil a", "chick fila": "chick fil a",
    "chickfila": "chick fil a", "chicken filet": "chick fil a", "chick fillet": "chick fil a", "chick fill a": "chick fil a", "chickfill a": "chick fil a",
    "check fil a": "chick fil a", "chick for lay": "chick fil a", "chic fil a": "chick fil a", "chick a fil a": "chick fil a", "wendy s": "wendys",
    "chipotles": "chipotle", "chipolte": "chipotle", "domino s": "dominos", "domino s pizza": "dominos", "dominos pizza": "dominos", "papa john s": "papa johns",
    "papa john": "papa johns", "little caesar s": "little caesars", "little caesar": "little caesars", "little seizures": "little caesars", "popeye s": "popeyes",
    "bow jangles": "bojangles", "barge angles": "bojangles", "bo jangles": "bojangles", "beau jangles": "bojangles", "bojangle s": "bojangles", "zaxby s": "zaxbys",
    "zacks bees": "zaxbys", "zack s bees": "zaxbys", "raising cane s": "raising canes", "raising cane": "raising canes", "raising kings": "raising canes",
    "raisin canes": "raising canes", "raisin cane": "raising canes", "cane s": "canes", "cook out": "cookout", "what a burger": "whataburger",
    "water burger": "whataburger", "in and out": "in n out", "in and out burger": "in n out", "arby s": "arbys", "jimmy john s": "jimmy johns",
    "jersey mike s": "jersey mikes", "jersey mike": "jersey mikes", "panera bread": "panera", "dunkin donuts": "dunkin", "dunkins": "dunkin", "dunking": "dunkin",
    "dunkin s": "dunkin", "dq": "dairy queen", "i hop": "ihop", "outback steakhouse": "outback", "longhorn steakhouse": "longhorn", "chili s": "chilis",
    "applebee s": "applebees", "b dubs": "buffalo wild wings", "bdubs": "buffalo wild wings", "wing stop": "wingstop", "moe s": "moes", "crumble cookies": "crumbl",
    "crumbl cookies": "crumbl", "crumbl cookie": "crumbl", "starbuck s": "starbucks", "mcdonald": "mcdonalds", "mac donalds": "mcdonalds",
    "mcdonald s restaurant": "mcdonalds", "mickey dees": "mcdonalds", "micky ds": "mcdonalds", "mcd s": "mcdonalds", "golden arches": "mcdonalds",
    "chick fil le": "chick fil a", "chick fil": "chick fil a", "chic filet": "chick fil a", "chick filla": "chick fil a", "chik fil a": "chick fil a",
    "god s chicken": "chick fil a", "wendy": "wendys", "b k": "burger king", "bk": "burger king", "taco hell": "taco bell", "tbell": "taco bell", "t bell": "taco bell",
    "chipotle mexican grill": "chipotle", "kentucky fried chicken": "kfc", "popeyes chicken": "popeyes", "bo s": "bojangles", "bos": "bojangles",
    "bojangle": "bojangles", "zaxby": "zaxbys", "zacks bys": "zaxbys", "raising canes chicken": "raising canes", "cookout restaurant": "cookout", "5 guys": "five guys",
    "five guy": "five guys", "starbuck": "starbucks", "sbux": "starbucks", "starbies": "starbucks", "dunkies": "dunkin", "waho": "waffle house",
    "awful house": "waffle house", "the waffle house": "waffle house", "international house of pancakes": "ihop", "cracker barrels": "cracker barrel",
    "the olive garden": "olive garden", "red lobsters": "red lobster", "bww": "buffalo wild wings", "b w w": "buffalo wild wings", "b wild wings": "buffalo wild wings",
    "wild wings": "buffalo wild wings", "wing stops": "wingstop", "panda": "panda express", "smoothie kings": "smoothie king", "firehouse": "firehouse subs",
    "aunt annie s": "auntie annes", "aunt annies": "auntie annes", "krispy cream": "krispy kreme", "crispy cream": "krispy kreme", "crispy creme": "krispy kreme",
    "chuckie cheese": "chuck e cheese", "chucky cheese": "chuck e cheese", "chuck e cheeses": "chuck e cheese", "church s": "churchs chicken",
    "carl s junior": "carls jr", "carls junior": "carls jr", "steak and shake": "steak n shake", "steak n shakes": "steak n shake",
    "ruth s chris": "ruths chris steak house", "ruth chris": "ruths chris steak house", "ruths chris": "ruths chris steak house", "pf chang": "pf changs",
    "peet s": "peets coffee", "peets": "peets coffee", "dutch brothers": "dutch bros coffee", "dutch bros": "dutch bros coffee", "marcos": "marcos pizza",
    "mcalister s": "mcalisters deli", "mcalisters": "mcalisters deli", "ruby tuesdays": "ruby tuesday", "red robins": "red robin", "logans": "logans roadhouse",
    "carrabba s": "carrabbas italian grill", "carrabbas": "carrabbas italian grill", "bonefish": "bonefish grill", "nothing bunt cakes": "nothing bundt cakes",
    "nothing but cakes": "nothing bundt cakes", "nothing bundt cake": "nothing bundt cakes", "insomnia cookie": "insomnia cookies", "cold stone": "cold stone creamery",
    "coldstone": "cold stone creamery", "baskin robins": "baskin robbins", "cinnabons": "cinnabon", "jamba juice": "jamba", "jack in the boxes": "jack in the box",
    "white castles": "white castle", "whataburgers": "whataburger", "in an out": "in n out", "tim horton": "tim hortons", "einsteins": "einstein bros bagels",
    "einstein bagels": "einstein bros bagels", "bruegger s": "brueggers bagels", "daves": "daves hot chicken", "wayback": "wayback burgers",
    "golden corrals": "golden corral", "the melting pots": "the melting pot", "duncan donuts": "dunkin", "duncan s": "dunkin", "chick fella": "chick fil a",
    "chick flay": "chick fil a", "chick for a": "chick fil a", "chick file a": "chick fil a", "chick philly": "chick fil a", "chick phil a": "chick fil a",
    "pop eye": "popeyes", "bow jingles": "bojangles", "bode jangles": "bojangles", "zack sbys": "zaxbys", "zags bees": "zaxbys", "crispy cremes": "krispy kreme",
}
# Banks, hotels, gyms, car makers, travel and housing sites.
PLACES = {
    "lego discovery center": "legolanddiscoverycentre.com", "legoland": "legoland.com", "legoland discovery center": "legolanddiscoverycentre.com",
    "six flags": "sixflags.com", "econo lodge": "ihg.com", "hometowne studios": "redroof.com", "motel 6": "motel6.com", "rodeway inn": "choicehotels.com",
    "super 8": "wyndhamhotels.com", "ascend hotel collection": "choicehotels.com", "banyan tree": "banyantree.com", "baymont": "wyndhamhotels.com",
    "belmond": "belmond.com", "best western": "bestwestern.com", "bulgari": "bulgari.com", "bw premier collection": "bestwestern.com",
    "bw signature collection": "bestwestern.com", "cambria hotel": "choicehotels.com", "candlewood suites": "ihg.com", "clarion": "choicehotels.com",
    "clarion pointe": "choicehotels.com", "club wyndham": "wyndhamhotels.com", "comfort inn": "choicehotels.com", "comfort inn and suites": "choicehotels.com",
    "comfort suites": "choicehotels.com", "country inn and suites": "radissonhotels.com", "curio collection by hilton": "hilton.com", "days inn": "wyndhamhotels.com",
    "doubletree": "hilton.com", "drury inn and suites": "druryhotels.com", "easyhotel": "easyhotel.com", "embassy suites": "hilton.com",
    "eurostars": "eurostarshotels.com", "everhome suites": "choicehotels.com", "executive residency": "bestwestern.com",
    "extended stay america": "extendedstayamerica.com", "fairfield inn": "marriott.com", "fairfield inn and suites": "marriott.com", "fairmont": "fairmont.com",
    "four seasons": "fourseasons.com", "garner hotels": "ihg.com", "h10 hotels": "h10hotels.com", "hampton": "hilton.com", "hampton inn and suites": "hilton.com",
    "hawthorn suites": "wyndhamhotels.com", "hilton garden inn": "hilton.com", "hilton grand vacations": "hiltongrandvacations.com",
    "holiday inn club vacations": "ihg.com", "home2 suites": "hilton.com", "homewood suites": "hilton.com", "hyatt": "hyatt.com", "hyatt centric": "hyatt.com",
    "hyatt house": "hyatt.com", "hyatt place": "hyatt.com", "iberostar hotels and resorts": "iberostar.com", "ibis": "ibis.accor.com", "ibis budget": "ibis.accor.com",
    "ibis styles": "ibis.accor.com", "innside by melia": "melia.com", "intercontinental": "ihg.com", "jw marriott": "marriott.com", "kempinski": "kempinski.com",
    "kimpton": "ihg.com", "la quinta inn": "wyndhamhotels.com", "la quinta inn and suites": "wyndhamhotels.com", "lotte hotel": "lottehotel.com",
    "mainstay suites": "choicehotels.com", "mandarin oriental hotel": "mandarinoriental.com", "marriott": "marriott.com", "meininger": "meininger-hotels.com",
    "mercure": "mercure.accor.com", "mgallery": "mgallery.accor.com", "microtel": "wyndhamhotels.com", "microtel inn and suites": "wyndhamhotels.com",
    "motel one": "motel-one.com", "motto by hilton": "hilton.com", "movenpick": "movenpick.accor.com", "nh collection hotels": "nh-hotels.com",
    "outrigger hotels and resorts": "outrigger.com", "oyo": "oyorooms.com", "pan pacific": "panpacific.com", "quality inn": "choicehotels.com",
    "quality inn and suites": "choicehotels.com", "radisson": "radissonhotels.com", "raffles": "raffles.com", "red roof inn": "redroof.com",
    "relais and chateaux": "relaischateaux.com", "rosewood": "rosewoodhotels.com", "signia by hilton": "hilton.com", "six senses": "sixsenses.com",
    "sleep inn": "choicehotels.com", "sleep inn and suites": "choicehotels.com", "sofitel": "sofitel.accor.com", "sonesta": "sonesta.com",
    "sonesta es suites": "sonesta.com", "sonesta select": "sonesta.com", "sonesta simply suites": "sonesta.com", "spark by hilton": "hilton.com",
    "studio 6": "studio6.com", "suburban studios": "choicehotels.com", "surestay": "bestwestern.com", "surestay collection": "bestwestern.com",
    "surestay plus": "bestwestern.com", "surestay studio": "bestwestern.com", "swiss belhotel": "swiss-belhotel.com", "tapestry collection by hilton": "hilton.com",
    "tempo by hilton": "hilton.com", "the hoxton": "thehoxton.com", "the langham": "langhamhotels.com", "the ritz carlton": "ritzcarlton.com",
    "trademark collection": "wyndhamhotels.com", "travelodge": "wyndhamhotels.com", "unbound collection": "hyatt.com", "waldorf astoria": "hilton.com",
    "wingate": "wyndhamhotels.com", "woodspring suites": "woodspring.com", "worldhotels": "worldhotels.com", "worldmark": "worldmark.wyndhamdestinations.com",
    "wyndham": "wyndhamhotels.com", "wyndham garden": "wyndhamhotels.com", "wyndham grand": "wyndhamhotels.com", "yotel": "yotel.com", "koa holiday": "koa.com",
    "koa journey": "koa.com", "koa kampground": "koa.com", "koa resort": "koa.com", "loves rv hookup": "loves.com", "thousand trails": "thousandtrails.com",
    "yogi bears jellystone park": "campjellystone.com", "american automobile association": "aaa.com", "expedia cruises": "expediacruises.com",
    "turkish airlines": "turkishairlines.com", "ducati": "ducati.com", "kawasaki": "kawasaki.com", "polaris": "polaris.com", "suzuki": "globalsuzuki.com",
    "vespa": "vespa.com", "yamaha": "yamaha-motor.com", "elements massage": "elementsmassage.com", "hand and stone massage and facial spa": "handandstone.com",
    "massage envy": "massageenvy.com", "cost cutters": "costcutters.com", "drybar": "drybarshops.com", "fantastic sams": "fantasticsams.com",
    "floyds 99 barbershop": "floydsbarbershop.com", "great clips": "greatclips.com", "hair cuttery": "haircuttery.com", "qb house": "qbhouse.co.jp",
    "saint algue": "saint-algue.com", "smartstyle": "smartstyle.com", "sport clips": "sportclips.com", "supercuts": "supercuts.com",
    "the salon at ulta beauty": "ulta.com", "the salon by instyle": "instyle.com", "camping world": "campingworld.com", "fun town rv": "funtownrv.com",
    "bosch car service": "boschcarservice.com", "brakes plus": "brakesplus.com", "caliber collision": "caliber.com", "carglass": "carglass.fr",
    "christian brothers automotive": "cbac.com", "gerber collision and glass": "gerbercollision.com", "goodyear": "goodyear.com", "jiffy lube": "jiffylube.com",
    "maaco": "maaco.com", "mavis discount tire": "mavis.com", "mavis tires and brakes": "mavis.com", "meineke": "meineke.com", "midas": "midas.com",
    "monro muffler brake": "monro.com", "motrio": "motrio.fr", "mr tire": "mrtire.com", "napa autocare center": "napaonline.com", "oil changers": "oilchangers.com",
    "pep boys": "pepboys.com", "point s": "points.fr", "rivian service center": "rivian.com", "safelite autoglass": "safelite.com", "sears auto center": "sears.com",
    "strickland brothers": "sboilchange.com", "sullivan tire": "sullivantire.com", "take 5 oil change": "take5.com", "valvoline": "vioc.com",
    "vip tires and service": "vipauto.com", "walmart auto care center": "walmart.com", "ziebart": "ziebart.com", "acura": "acura.com", "aixam": "aixam.com",
    "audi": "audi.com", "bentley": "bentleymotors.com", "buick": "buick.com", "byd": "byd.com", "cadillac": "cadillac.com", "chery": "cheryinternational.com",
    "chevrolet": "chevrolet.com", "chrysler": "chrysler.com", "cupra": "cupra.com", "dacia": "renaultgroup.com", "daihatsu": "daihatsu.com", "dodge": "dodge.com",
    "fiat": "fiat.com", "ford": "ford.com", "geely": "geely.com", "genesis": "genesis.com", "gmc": "gmc.com", "hyundai": "hyundai.com", "isuzu": "isuzu.co.jp",
    "jaguar": "jaguar.com", "jeep": "jeep.com", "kia": "kia.com", "koenigsegg": "koenigsegg.com", "lada": "lada.ru", "lamborghini": "lamborghini.com",
    "land rover": "landrover.com", "lincoln": "lincoln.com", "lotus": "lotuscars.com", "lucid": "lucidmotors.com", "lynk and co": "lynkco.com",
    "mahindra and mahindra": "mahindra.com", "maserati": "maserati.com", "mazda": "mazda.com", "mercedes benz": "mercedes-benz.com", "mg": "mg.co.uk",
    "mitsubishi": "mitsubishi-motors.com", "nio house": "nio.com", "nissan": "nissan-global.com", "polestar": "polestar.com", "porsche": "porsche.com",
    "ram": "ramtrucks.com", "range rover": "rangerover.com", "renault": "renaultgroup.com", "rolls royce": "rolls-roycemotorcars.com", "skoda": "skoda-auto.com",
    "ssangyong": "kg-mobility.com", "tesla": "tesla.com", "toyota": "global.toyota", "vauxhall": "vauxhall.co.uk", "volkswagen": "vw.com", "xpeng": "xpeng-auto.es",
    "americas car mart": "car-mart.com", "autonation": "autonation.com", "avis car sales": "avis.com", "carmax": "carmax.com", "drivetime": "drivetime.com",
    "enterprise car sales": "enterprisecarsales.com", "hertz car sales": "hertzcarsales.com", "nio space": "nio.com", "rivian": "rivian.com",
    "marinemax": "marinemax.com", "west marine": "westmarine.com", "benefit brow bar": "benefitcosmetics.com", "european wax center": "waxcenter.com",
    "guinot": "guinot.com", "laseraway": "laseraway.com", "madison reed color bar": "madison-reed.com", "milan laser hair removal": "milanlaser.com",
    "my salon suite": "mysalonsuite.com", "palm beach tan": "palmbeachtan.com", "restore hyper wellness": "restore.com", "sola salons": "solasalonstudios.com",
    "sun tan city": "suntancity.com", "the lash lounge": "thelashlounge.com", "the skin bar at ulta beauty": "ulta.com", "waxing the city": "waxingthecity.com",
    "sky zone": "skyzone.com", "urban air": "urbanair.com", "aqua tots swim schools": "aqua-tots.com", "goldfish swim school": "goldfishswimschool.com",
    "hapik": "hapik.fr", "ifly": "iflyworld.co.uk", "k1 speed": "k1speed.com", "topgolf": "topgolf.com", "x golf": "playxgolf.com", "ikea smaland": "ikea.com",
    "go ape": "goape.co.uk", "24 hour fitness": "24hourfitness.com", "24 hour fitness sport": "24hourfitness.com", "24 hour fitness super sport": "24hourfitness.com",
    "anytime fitness": "anytimefitness.com", "barre3": "barre3.com", "barrys": "barrys.com", "club pilates": "clubpilates.com", "corepower yoga": "corepoweryoga.com",
    "crossfit": "crossfit.com", "crunch fitness": "crunch.com", "equinox": "equinox.com", "f45 training": "f45training.com", "golds gym": "goldsgym.com",
    "hotworx": "hotworx.net", "jazzercise": "jazzercise.com", "john reed fitness": "johnreed.fitness", "kidstrong": "kidstrong.com", "la fitness": "lafitness.com",
    "life time": "lifetime.life", "orangetheory fitness": "orangetheory.com", "planet fitness": "planetfitness.com", "pure barre": "purebarre.com",
    "retro fitness": "retrofitness.com", "snap fitness": "snapfitness.com", "soulcycle": "soul-cycle.com", "stretch zone": "stretchzone.com",
    "the edge fitness club": "theedgefitnessclubs.com", "the picklr": "thepicklr.com", "vasa fitness": "vasafitness.com", "workout anytime": "workoutanytime.com",
    "escapology": "escapology.com", "kamp k9": "koa.com", "fred astaire dance studios": "fredastaire.com", "bowlero": "bowlero.com", "round1": "round1.co.jp",
    "zero latency vr": "zerolatencyvr.com", "athletico physical therapy": "athletico.com", "jenny craig": "jennycraig.com", "ww studio": "weightwatchers.com",
    "the joint chiropractic": "thejoint.com", "banfield pet hospital": "banfield.com", "bluepearl": "bluepearlvet.com", "vca animal hospitals": "vcahospitals.com",
    "devry university": "devry.edu", "ecpi university": "ecpi.edu", "rasmussen university": "rasmussen.edu", "strayer university": "strayer.edu",
    "university of phoenix": "phoenix.edu", "code ninjas": "codeninjas.com", "empire beauty schools": "empire.edu", "golftec": "golftec.com",
    "paul mitchell schools": "paulmitchell.com", "boys and girls club": "bgca.org", "mathnasium": "mathnasium.com", "sylvan": "sylvanlearning.com", "dhl": "dhl.com",
    "fedex ship center": "fedex.com", "the ups store": "theupsstore.com", "fedex": "fedex.com", "ups": "ups.com", "school of rock": "schoolofrock.com",
    "eaglerider": "eaglerider.com", "moneygram": "moneygram.com", "western union": "westernunion.com", "ccrls": "catalog.ccrls.org", "berlitz": "berlitz.com",
    "sentara healthcare": "sentara.com", "air liquide": "airliquide.com", "bjs gas": "bjs.com", "bp": "bp.com", "costco gasoline": "costco.com",
    "diamond shamrock": "valero.com", "h e b fuel": "heb.com", "hy vee gas": "hy-vee.com", "ingles gas express": "ingles-markets.com", "intermarche": "intermarche.com",
    "kwik fill": "kwikfill.com", "mobil": "mobil.com", "neste": "neste.com", "petrol ofisi": "petrolofisi.com.tr", "petrolimex": "petrolimex.com.vn",
    "petronas": "petronas.com", "repsol": "repsol.com", "safeway fuel station": "safeway.com", "weis gas n go": "weismarkets.com", "rediclinic": "rediclinic.com",
    "sutter walk in care": "sutterhealth.org", "walgreens healthcare clinic": "walgreens.com", "aspen dental": "aspendental.com", "comfort dental": "comfortdental.com",
    "western dental": "westerndental.com", "western dental kids": "westerndental.com", "advocate health care": "advocatehealth.com", "carbon health": "carbonhealth.com",
    "gohealth urgent care": "gohealthuc.com", "lasikplus": "lasikplus.com", "md now urgent care": "mymdnow.com", "northwestern medicine": "nm.org",
    "rrh urgent care": "rochesterregional.org", "sutter surgery center": "sutterhealth.org", "touchstone imaging": "touchstoneimaging.com",
    "ur medicine urgent care": "urmc.rochester.edu", "wellnow urgent care": "wellnow.com", "alamo drafthouse cinema": "drafthouse.com", "amc": "amctheatres.com",
    "b and b theatres": "bbtheatres.com", "caribbean cinemas": "caribbeancinemas.com", "cinemark": "cinemark.com", "cinepolis": "cinepolis.com",
    "harkins theatres": "harkins.com", "ipic theaters": "ipic.com", "landmark theatres": "landmarktheatres.com", "marcus cinema": "marcustheatres.com",
    "regal cinemas": "regmovies.com", "showcase cinemas": "showcasecinemas.com", "caliber car wash": "calibercarwash.com",
    "delta sonic car wash": "deltasoniccarwash.com", "imo car wash": "imocarwash.com", "mister car wash": "mistercarwash.com", "modwash": "modwash.com",
    "speedway speedy wash": "speedway.com", "super star car wash": "superstarcarwashaz.com", "take 5 car wash": "take5.com",
    "tidal wave auto spa": "tidalwaveautospa.com", "tommys express": "tommys-express.com", "alamo": "alamo.com", "avis": "avis.com", "budget": "budget.com",
    "dollar car rental": "dollar.com", "enterprise": "enterprise.com", "europcar": "europcar.com", "hertz": "hertz.com", "localiza": "localiza.com",
    "payless": "paylesscar.com", "sixt": "sixt.com", "thrifty": "thrifty.com", "abound credit union": "aboundcu.com", "amegy bank": "amegybank.com",
    "america first credit union": "americafirst.com", "american eagle financial credit union": "americaneagle.org", "ameris bank": "amerisbank.com",
    "apple bank": "applebank.com", "arvest bank": "arvest.com", "associated bank": "associatedbank.com", "atlantic union bank": "atlanticunionbank.com",
    "austin bank": "austinbank.com", "bangkok bank": "bangkokbank.com", "bank of america": "bankofamerica.com", "bank of baroda": "bankofbaroda.bank.in",
    "bank of hawaii": "boh.com", "bank of oklahoma": "bankofoklahoma.com", "bank ozk": "ozk.com", "banner bank": "bannerbank.com", "barclays": "home.barclays",
    "becu": "becu.org", "blue federal credit union": "bluefcu.com", "bni": "bni.co.id", "bnp paribas": "group.bnpparibas", "bok financial": "bokfinancial.com",
    "busey bank": "busey.com", "byline bank": "bylinebank.com", "caisse depargne": "caisse-epargne.fr", "camden national bank": "camdennational.bank",
    "canandaigua national bank and trust": "cnbank.com", "capital one": "capitalone.com", "cathay bank": "cathaybank.com", "centennial bank": "my100bank.com",
    "chase": "chase.com", "cibc bank usa": "us.cibc.com", "citibank": "citi.com", "citizens bank": "citizensbank.com", "city national bank": "cnb.com",
    "columbia bank": "columbiabank.com", "community first credit union": "communityfirstfl.org", "credit mutuel": "creditmutuel.fr", "credit union of texas": "cutx.org",
    "denizbank": "denizbank.com", "deutsche bank": "db.com", "digital federal credit union": "dcu.org", "dollar bank": "dollar.bank",
    "east west bank": "eastwestbank.com", "eastern bank": "easternbank.com", "ecobank": "ecobank.com", "esl federal credit union": "esl.org",
    "farmers national bank": "farmersbankgroup.com", "fidelity bank": "fidelitybanknc.com", "fifth third bank": "53.com", "first american bank": "firstambank.com",
    "first citizens bank": "firstcitizens.com", "first commonwealth bank": "fcbanking.com", "first community credit union": "myfirstccu.org",
    "first convenience bank": "1stnb.com", "first financial bank": "bankatfirst.com", "first hawaiian bank": "fhb.com", "first horizon bank": "firsthorizon.com",
    "first interstate bank": "firstinterstatebank.com", "first national bank": "fnb-online.com", "first national bank alaska": "fnbalaska.com",
    "first national bank texas": "1stnb.com", "first security bank": "fsbank.com", "first tech federal credit union": "firsttechfed.com",
    "first united bank": "firstunitedbank.com", "flagstar bank": "flagstar.com", "fnbo": "fnbo.com", "frost bank": "frostbank.com", "fulton bank": "fultonbank.com",
    "garanti bbva": "garantibbva.com.tr", "golden 1 credit union": "golden1.com", "greenstate credit union": "greenstate.org", "gte financial": "gtefinancial.org",
    "hancock whitney": "hancockwhitney.com", "hanmi bank": "hanmi.com", "heartland bank": "hbtbank.com", "hsbc": "hsbc.com", "huntington bank": "huntington.com",
    "ibc bank": "ibc.com", "icbc": "icbc.com.cn", "intesa sanpaolo": "intesasanpaolo.com", "keybank": "key.com", "lake michigan credit union": "lmcu.org",
    "landmark credit union": "landmarkcu.com", "maybank": "maybank.com", "midfirst bank": "midfirst.com", "mountain america credit union": "macu.com",
    "nasa federal credit union": "nasafcu.com", "national bank of kuwait": "nbk.com", "navy federal credit union": "navyfederal.org", "nbt bank": "nbtbank.com",
    "nicolet national bank": "nicoletbank.com", "northwest bank": "northwest.bank", "nusenda": "nusenda.org", "occu": "myoccu.org",
    "old national bank": "oldnational.com", "old second national bank": "oldsecond.com", "onpoint": "onpointcu.com", "oregon state credit union": "oregonstatecu.com",
    "penfed credit union": "penfed.org", "pennsylvania state employees credit union": "psecu.com", "peoples bank": "peoplesbancorp.com", "pinnacle bank": "pnfp.com",
    "pnc bank": "pnc.com", "prosperity bank": "prosperitybankusa.com", "provident bank": "provident.bank", "rcb bank": "rcbbank.bank", "regions bank": "regions.com",
    "republic bank": "republicbank.com", "rockland trust": "rocklandtrust.com", "rogue credit union": "roguecu.org", "s and t bank": "stbank.com",
    "salem five bank": "salemfive.com", "san diego county credit union": "sdccu.com", "santander": "santanderbank.com", "sberbank": "sberbank.ru",
    "scotiabank": "scotiabank.com", "security first bank": "security1stbank.com", "security service federal credit union": "ssfcu.org",
    "self help credit union": "self-help.org", "shinhan bank": "shinhan.com", "shore united bank": "shoreunitedbank.com", "simmons bank": "simmonsbank.com",
    "southern bank": "bankwithsouthern.com", "southside bank": "southside.com", "southstate bank": "southstatebank.com", "space coast credit union": "sccu.com",
    "standard chartered": "sc.com", "state employees credit union": "secumd.org", "synovus": "synovus.com", "td bank": "td.com",
    "tompkins community bank": "tompkinsbank.com", "truist": "truist.com", "trustco bank": "trustcobank.com", "trustmark bank": "trustmark.com", "us bank": "usbank.com",
    "ubs": "ubs.com", "umb bank": "umb.com", "united community bank": "ucbi.com", "united federal credit union": "unitedfcu.com",
    "university federal credit union": "ufcu.org", "usaa": "usaa.com", "uw credit union": "uwcu.org", "verabank": "verabank.com", "wafd bank": "wafdbank.com",
    "websterbank": "websterbank.com", "wells fargo": "wellsfargo.com", "wesbanco": "wesbanco.com", "westconsin credit union": "westconsincu.org",
    "woodforest national bank": "woodforest.com", "wsfs bank": "wsfsbank.com", "zions bank": "zionsbank.com", "dogtopia": "dogtopia.com", "expedia": "expedia.com",
    "hotels dot com": "hotels.com", "hotels com": "hotels.com", "priceline": "priceline.com", "hotwire": "hotwire.com", "travelocity": "travelocity.com",
    "orbitz": "orbitz.com", "skyscanner": "skyscanner.com", "kayak": "kayak.com", "booking dot com": "booking.com", "booking com": "booking.com", "vrbo": "vrbo.com",
    "verbo": "vrbo.com", "airbnb": "airbnb.com", "air b and b": "airbnb.com", "united airlines": "united.com", "southwest": "southwest.com",
    "southwest airlines": "southwest.com", "jetblue": "jetblue.com", "frontier airlines": "flyfrontier.com", "allegiant": "allegiantair.com",
    "breeze airways": "flybreeze.com", "alaska airlines": "alaskaair.com", "american airlines": "aa.com", "delta airlines": "delta.com", "amtrak": "amtrak.com",
    "greyhound": "greyhound.com", "megabus": "us.megabus.com", "enterprise rent a car": "enterprise.com", "budget rental": "budget.com",
    "national car rental": "nationalcar.com", "carnival cruise": "carnival.com", "royal caribbean": "royalcaribbean.com", "norwegian cruise line": "ncl.com",
    "disney world": "disneyworld.disney.go.com", "universal orlando": "universalorlando.com", "teeoff": "teeoff.com", "golfnow": "golfnow.com",
    "supreme golf": "supremegolf.com", "recreation gov": "recreation.gov", "alltrails": "alltrails.com", "hopper": "hopper.com", "uber": "m.uber.com",
    "lyft": "lyft.com", "hotel tonight": "hoteltonight.com",
}
# Everyday words that are also names. Only believed right after "at" or "from", or with a capital letter.
ORDINARY = set("""
a key|a kia|academy|ace|acer|acme|aerie|aldo|all d|all navy|allegiant|alo|alta|alto|apple|asus|at home|audi|b k|barnes|bed bath|best by|big lots|big y|bk|blackstone
blenders|bo s|bos|bp|buckle|budget|bulk|burlington|cadillac|call it spring|calls|canes|casio|casper|caviar|champion|champs|chase|chevrolet|chrysler|city beats|city market
clarion|coach|coals|coles|columbia|cook out|country pride|crate|cricket wireless|crocs|daves|dell|depot|dicks|diesel|discount tire|dish|dix|do it best|dodge|dollar store
dollar tree|dunking|eataly|enterprise|equinox|expedia|express|fairmont|fender|fine wine and good spirits|finish line|firehouse|food line|food lions|fresh market|gap
genesis|giant|gibson|gilt|gmc|good good|guess|hampton|hd|hm|hoka|honda|hopper|hurley|hyundai|in and out|instant cart|iron skillet|itsy|jaguar|jared|jareds|jeep|joanns
journeys|just over the top|kay|kays|keen|key food|kith|kuhl|lego|letgo|lids|life time|lincoln|little|loft|logans|logitech|longhorn|lotus|loves|lows|lulu|lush|mango|marcos
market basket|market place|marketplace|marriott|marshals|mazda|mcdonald|mg|midas|mitsubishi|moe s|moes|mulberry|naturalizer|new balance|nintendo|nissan|old chicago
old maybe|on running|optimum|origins|outback|panda|pandora|patagonia|pavilions|peloton|ping|pink|playstation|point s|polaris|polo store|porsche|prime|public|public s
publics|puma|ram|reverb|revolve|rh|ring|rockport|rogue|roses|ross|sally|sallys|sams|samsung|savers|seamless|she in|she n|sheen|shell|sherwin|sierra|smiths|sonic|specs
spectrum|speedy cafe|sprouts|stanley|staples|steam|sticks|sub seventy|subway|sunset grill|supreme|suzuki|t j|tar get|target|the body shop|the brass tap|the dollar store
the edge fitness club|the fora|the paper store|the rack|the walking company|thrifty|tire place|tjs|tonal|tops|toyota|trek|true value|twin peaks|ultra|unbound collection
ups|urban|urban air|verizon|vince|volkswagen|vs|weber|weis|wendy|whoop|wild wings|wilson|wingate|wish|woodcraft|xbox|yamaha
""".replace("\n", "|").strip("|").split("|"))
# Names that turn into everyday phrases when they come out as two words: "good will", "open door".
SPLIT = set("goodwill subway opentable opendoor athome overstock hotwire offerup letgo allclad gametime teeoff freepeople".split())
# Real places that sound like a store or a site. Heard right, so they aren't Bose, Starbucks or Applebee's heard wrong.
REAL_PLACES = {place.replace(" ", "") for place in """
aktobe|al hillah|alexandria|aligarh|allentown|alpharetta|altus|american canyon|americus|andorra|ankang|ankara|ankeny|annaba|anqing|antalya
antelope|arches|awendaw|bahir dar|baise|bali|ballari|bamenda|banqiao|baoshan|bareilly|barinas|barnstable|bartow|bavaria|bay city|bayan nur
bayside|bayville|beale street|beirut|bello|belton|belvidere|benicia|benin|benito juarez|benoni|bethany|bhatara|bhayandar|bhilai|bhopal
bien hoa|binzhou|biscayne|bloomingdale|boca del mar|boise|bordeaux|bothell|bouake|boulder city|bozhou|brockton|brookfield|brookings|broomfield
bruges|buckeye|buckhall|buckhead|bulawayo|bulgaria|bunia|buraydah|burke|burlingame|busan|bustleton|cabimas|cabuyao|calamba|calhoun
calumbo|cambria heights|campinas|can tho|canberra|cancun|cankaya|canoas|cape town|caracas|carapicuiba|cardiff|castle rock|caucaia|cave spring
cedar park|cedar point|cedar rapids|celaya|celina|chalmette|champlin|chanda|channelview|chelyabinsk|chennai|chiclayo|chimoio|chipata|chizhou
chongqing|chuzhou|cicero|cirebon|ciudad victoria|clayton|cloverleaf|cobbs creek|cohoes|colombo|columbia heights|columbine|conakry|conda
conyers|coppell|cordoba|coronado|costa rica|cottage lake|covina|crest hill|crowfield|crystal lake|cucuta|cudahy|culver city|cumberland|cypress
da nang|dalian|dalles|dalton|dandong|danvers|daqing|darlington|davao|dazhou|de pere|defiance|delmas|denton|des moines|desoto|diepsloot
djibouti|dongguan|dongying|dracut|dresden|duarte|dunedin|durban|dyer|easley|east moline|east naples|ecuador|edinburg|edmonton|el obeid
ellendale|emporia|enid|eskisehir|euclid|euless|evans|evaton|fair lawn|fairhope|farmington|ferguson|ferry pass|foley|fords|fortaleza|gallup
galt|garden city|gardner|glacier|gladstone|golden|golden gate|golden glades|goleta|granada|grenada|guayaquil|guernsey|haikou|halifax
hamptons|hanford|haverhill|hayward|hefei|heyuan|high point|highview|hohhot|hollis|homewood|honcho|hoover|huaian|huber heights
huntington park|ibague|ikeja|iloilo|inkster|irapuato|iselin|jalandhar|janesville|jersey city|jhansi|joliet|jollyville|jundiai|juneau|kadapa
kalyan|kaneohe|karbala|kaysville|keller|kennesaw|killeen|kirkland|kissimmee|kollam|koln|kolwezi|kom ombo|kowloon|kozhikode|kryvyy rih
kuantan|kukatpally|kunming|la quinta|la vista|laconia|lakeland|landover|laos|lauderhill|lawndale|leisure city|lekki|lhoka|liaoyang|lincolnia
lockport|longyan|lowell|lutz|luzhou|maceio|madera|madinah|maianga|makurdi|mammoth cave|managua|manizales|maputo|mardan|marion oaks
markham|marrakesh|marrero|marshall|mason|mastic|matadi|matola|mattoon|mayotte|mcalester|medellin|meizhou|merion|milpitas|miyazaki|mobile
montauk|morton|mount pleasant|nampa|nanded|nantucket|nanuet|nasiriyah|nassau|natchez|natick|natore|navarre|nexton|niteroi|niu valley
noe valley|north chicago|north lawndale|north royalton|northdale|novato|oak harbor|oakville|ocoee|olympia|ondo|oran|orcutt|orel|orinda|otsu
overland|oxon hill|palmira|panama|panihati|park city|parkside|passaic|payson|pebble beach|penn hills|pennsauken|pereira|perris|perry|peru
philippines|pine hills|pinecrest|pitcairn|plainville|plantation|pohang|poinciana|poland|pooler|port angeles|port said|porterville|pottstown
prescott valley|preston|prichard|punasa|putian|puyang|qingyang|qingyuan|qinzhou|qionghai|rahway|ras al khaimah|recife|redan|redding|rialto
richfield|riyadh|rizhao|rockford|rockledge|rocklin|rogers|roodepoort|rutland|saint cloud|salisbury|san clemente|san jose|san luis|santo andre
sao paulo|sapporo|sawtelle|seagoville|seaport|searcy|seatac|sedona|sequoia|serra|sevilla|shantou|sharjah|shekhupura|shively|shiyan
shuozhou|south burlington|soyapango|st charles|st johns|stafford|stamford|statue of liberty|suisun|suitland|sumter|sun prairie|suqian|surabaya
suzano|sylvania|tacony|tahlequah|taicang|taizhou|tallinn|tando allahyar|tantou|tartus|taunton|tavares|terre haute|tetouan|texas city|tianjin
tongling|torrington|tremont|tualatin|tuckahoe|tuen mun|tullahoma|tupelo|tybee island|udaipur|ukiah|ulan ude|umuahia|upper arlington|urbana
uruguay|uskudar|valley glen|valley station|van nuys|vero beach|vestal|viet tri|villa nueva|virginia beach|vladimir|voyageurs|wahiawa|waialae
waipahu|warsaw|washington heights|waterbury|wenatchee|west bend|westford|westport|wharton|winder|windham|windhoek|woodburn|wyandotte|wyckoff
xiamen|xiangtan|yantai|zachary|zaozhuang|zaria|zarqa|zhoukou|zhoushan|zibo|zunyi
""".strip().replace("\n", "|").split("|")}
# The best-known names. A garbled name is only ever matched to one of these.
FAMOUS = list("""
2nd street|2nd swing|aarons|abebooks|abercrombie|abercrombie and fitch|abercrombie kids|academy sports|academy sports plus outdoors|ace hardware|adidas|advance auto
advance auto parts|aerie|albertsons|aldi|alex and ani|alibaba|aliexpress|allsaints|alo yoga|altard state|amazon|amazon fashion|american eagle|american eagle outfitters
american furniture warehouse|american girl|americantrucks|americas best contacts and eyeglasses|anker|ann taylor|anthropologie|apartments com|apartments dot com|apmex
apple store|applebees|appliance repair by asurion|arbys|arcteryx|ardene|arhaus|ariat|aritzia|ashley furniture|ashley homestore|asics|asos|at and t|at home|athleta|atwoods
audible|autotrader|autozone|away luggage|b and h|back market|backcountry|balenciaga|banana republic|barnes and noble|bass pro|bath and body works|bed bath and beyond|belk
benjamin moore|bergdorf|bergdorf goodman|best buy|better world books|big bad toy store|big lots|birkenstock|bjs|bjs wholesale|bjs wholesale club|blains farm and fleet
blick|bloomingdales|bobs discount furniture|bobs furniture|bojangles|bomgaars|boohoo|books a million|bookshop|boost mobile|boot barn|boscovs|bose|bottega|boxlunch
bricklink|brilliant earth|bring a trailer|brooks brothers|brooks running|buffalo wild wings|build a bear|build a bear workshop|burger king|burlington|butcher box|cabelas
calida|callaway|canes|car parts dot com|card kingdom|carfax|cargurus|carhartt|cars com|cars dot com|carters|cartier|carvana|caseys general store|catherines|cava|chairish
champs sports|chanel|cheesecake factory|chewy|chick fil a|childrens place|chilis|chilli beans|chipotle|chrono twenty four|chrono24|coach|cole haan|color pop|colourpop
columbia|container store|converse|cookout|corsair|cosmoprof|costco|costco business center|costco hearing aid center|costco optical|costco pharmacy|costco same day
costco tire center|cotopaxi|cracker barrel|craigslist|crate and barrel|crate and kids|cricut|crocs|crumbl|crutchfield|culvers|custom ink|cvs|cvs pharmacy|cycle gear
cycle trader|dairy queen|david yurman|dell|depop|derimod|dhgate|dick blick|dicks|dicks house of sport|dicks sporting goods|digikey|dillards|dior|discogs|discount tire
disney store|dji|dollar general|dollar tree|dominos|dooney and bourke|doordash|dr martens|dsw|dtlr|duluth trading|duluth trading company|dunhams sports|dunkin|dyson
earth fare|eastbay|ebay|ebth|eddie bauer|edikted|edmunds|enterprise truck rental|entertainment earth|epic games|etrailer|etsy|eufy|eventbrite|evereve|everlane|express men
fabletics|facebook marketplace|family dollar|famous footwear|fanatics|fandango|farfetch|fashion nova|fcp euro|fedex office|finish line|firehouse subs|first dibs|fitbit
five below|five guys|fjallraven|fleet farm|floor and decor|food lion|foot locker|footjoy|forever 21|fossil|fragrance net|fragrancex|fred meyer|fred meyer pharmacy
free people|fresh direct|fresh market|funko|furnished finder|gamestop|gap|garmin|giant eagle|global golf|gnc|goldbelly|golf galaxy|goodrx|goodwill|google store|grailed
grainger|granado|grocery outlet|groupon|grubhub|gucci|guitar center|gymshark|h and m|h e b pharmacy|h e b plus|hallmark|hanna andersson|harbor freight
harbor freight tools|harris teeter|harry and david|hautelook|heb|hemmings|hermes|hexclad|hibbett|hibbett sports|hobby lobby|hoka|hollister|home depot|home goods
homes dot com|hot topic|hp|hsn|humble bundle|hy vee|hy vee pharmacy|iherb|ihop|ikea|in n out|ingles|insomnia cookies|instacart|j and p cycles|j crew|james avery
james avery jewelry|janie and jack|jbl|jcpenney|jcpenney optical|jd sports|jegs|jersey mikes|jetpens|jewel osco|jimmy johns|jjill|jm bullion|jomashop|jos a bank
journeys kidz|joyalukkas|kate spade|kay jewelers|kbb|kelley blue book|kendra scott|keurig|kfc|kinokuniya|kirklands|kitchenaid|kohls|krispy kreme|kroger|kroger marketplace
kroger pharmacy|la z boy|lamps plus|lane bryant|le creuset|lego|lego store|lenovo|lenscrafters|lidl|little caesars|live nation|living spaces|ll bean|longhorn|lowes
lowes foods|lucky brand|lululemon|lulus|mac cosmetics|macys|malabar gold and diamonds|marc jacobs|market basket|marshalls|mattel|mattress firm|maurices|mcdonalds
mcmaster carr|meijer|meijer express|meijer pharmacy|mejuri|menards|mens wearhouse|mercari|merrell|metro by t mobile|michael kors|michaels|michaels craft store
micro center|microsoft store|minted|moes|mountain warehouse|musicians friend|napa|napa auto parts|navy exchange|neiman marcus|net a porter|new balance|newegg|nextdoor
nike|nike community store|nordstrom|nordstrom rack|north face|northern tool|northern tool plus equipment|nuts dot com|oakley|oakley vault|ocean state job lot|offerup
office depot|office max|old navy|olive garden|ollies|ollies bargain outlet|omaha steaks|on running|oreillys|oriental trading|osh kosh|oura|outback|overstock|owala
p c richard and son|pacsun|panda express|pandora|panera|papa johns|party city|patagonia|pbteen|pc part picker|pc richard|peloton|petco|petsmart|pga tour superstore
piggly wiggly|ping|pizza hut|playstation store|pokemon center|popeyes|poshmark|pottery barn|pottery barn kids|prada|princess polly|publix|puma|qdoba|qvc|rack room shoes
raising canes|rakuten|raleys|rally house|ralph lauren|ray ban|raymour and flanigan|razer|realreal|realtor com|realtor dot com|red lobster|red wing|redbubble|redfin|reebok
rei|rent a center|rent dot com|restoration hardware|retailmenot|revzilla|rockauto|rockler|rolex|rooms to go|rooms to go kids|ross|rothys|rue la la|rural king|rv trader
safeway|saint laurent|saks|saks fifth avenue|sally beauty|sallys beauty|salomon|sams club|saucony|save a lot|scentbird|scheels|schnucks|sd bullion|seatgeek|second swing
seiko|sephora|sezane|shake shack|sharkninja|shein|sherwin williams|shipt|shoe carnival|shoe dept|shoe dept encore|shoe show|shoe show mega|shop disney|shop goodwill
shopbop|shoprite|shutterfly|sierra trading post|skechers|skims|sleep number|slickdeals|smoothie king|soccer dot com|soft surroundings|sonic|sonos|sony|southern tide
spencers|sperry|spirit halloween|sportsmans guide|sportsmans warehouse|sprouts|staples|starbucks|stater bros|steve madden|sticker mule|stockx|stop and shop|stubhub|stussy
subway|summit racing|sunglass hut|super supplements|swappa|swarovski|sweetgreen|sweetwater|swiss colony|t mobile us|tackle warehouse|taco bell|target|target home
taylormade|tcgplayer|teachers pay teachers|temu|tennis warehouse|texas roadhouse|the childrens place|the container store|the home depot|the real real|the vitamin shoppe
thermo fisher scientific|thorne|thredup|thriftbooks|thrive market|ticketmaster|tiffany|tiffanys|tiktok shop|tillys|timberland|tire rack|titleist|tj maxx|tommy bahama
torrid|tory burch|total wine|tractor supply|tractor supply company|trader joes|travis mathew|tropical smoothie|true religion|true value|trulia|turo|u haul|uber eats
ubereats|ugg|uline|ulta|uncommon goods|under armour|uniqlo|urban outfitters|van cleef and arpels|vans|vera bradley|versace|vestiaire|victorias secret|vineyard vines
vistaprint|vitamin shoppe|vivid seats|vivino|vuori|waffle house|walgreens|walmart|walmart garden center|walmart pharmacy|walmart photo center|walmart supercenter
walmart vision center|walmart wireless|warby parker|warhammer|wayfair|weathertech|webstaurant|webstaurant store|wegmans|weis|wendys|west elm|whataburger|whatnot|white fox
whole foods|whole foods market|williams sonoma|winco|wingstop|winn dixie|woot|world market|wss|xfinity|xxi forever|yankee candle|yelp|yeti|youngla|ysl|zales|zappos|zara
zaxbys|zazzle|zenni|zillow|zoro|zzounds
""".replace("\n", "|").strip("|").split("|"))
# Shops that carry many brands: "Walmart TVs" means the ones at Walmart.
RETAILERS = set("""
2nd swing|academy sports|ace hardware|advance auto parts|albertsons|aldi|aliexpress|amazon|ashley furniture|asos|at home|autozone|b and h|barnes and noble|bass pro
bed bath and beyond|belk|best buy|big lots|bjs|books a million|burlington|cabelas|chewy|container store|costco|crate and barrel|cvs|dicks|dicks sporting goods|dillards
dollar general|dollar tree|dsw|ebay|etsy|facebook marketplace|family dollar|finish line|five below|food lion|foot locker|gamestop|golf galaxy|goodwill|guitar center
harbor freight|harris teeter|heb|hobby lobby|home depot|home goods|hsn|ikea|instacart|jcpenney|kmart|kohls|kroger|lidl|lowes|macys|marshalls|meijer|menards|mercari
michaels|micro center|newegg|nordstrom|nordstrom rack|office depot|ollies|oreillys|party city|petco|petsmart|pga tour superstore|poshmark|pottery barn|publix|qvc|rei
rite aid|rooms to go|ross|safeway|sams club|sears|second swing|sephora|shein|sierra|sprouts|staples|sweetwater|target|temu|tj maxx|tractor supply|trader joes|ulta
walgreens|walmart|wayfair|wegmans|west elm|whole foods|williams sonoma|world market|zappos
""".replace("\n", "|").strip("|").split("|"))

# Learned by playing every name in hundreds of different voices and writing down what the speech model heard:
# what it hears -> (the name, what kind, whether it's safe to believe on its own).
HEARD = {

}

# Things you'd buy (one of each).
PRODUCTS = set("""
abacus abaya absinthe accordion activewear advil aftershave airbrush airfryer airpod alcohol almond aloe altoid amaranth amari amplifier anklet antacid antifreeze
antihistamine antiseptic aperitif apparel appetizer apple appliance apricot apron aquarium aquavit arak armband armchair armoire arracacha artichoke arugula ascot ashtray
asparagus aspirin asprin atemoya avocado ayran babaco babydoll bacanora backboard backpack bacon badge bag bagel bagpipe baijiu bakery bakeware baklava balaclava balloon
banana bandage bandaid bandana banjo banquette barbell barrette barstool baseball basil basketball bassinet bassoon bathrobe bathtub batter batteries bead bean beanbag
beanie beany bed bedding bedsheet beef beer beeswax beet belt beret bermuda berry beverage bib bible bicycle bidet bike bikini biltong bin binder binoculars birdhouse
birdseed biscotti biscuit blackberry blanket blazer bleach blender blimp blind bloomer blouse blower blueberry blush boardshort bobblehead bodysuit bonbon bonnet book
bookbag bookcase bookend bookshelf boombox boomerang boot borage bottle bouquet bourbon bowtie boxer boyshort bra bracelet brake brandy bratwurst bread breadfruit
breadmaker breadstick briefcase brining brisket broccoli broccolini brooch broom broth brownie brush bubblegum bucket buckwheat bulb bulgur bun bungee burger burkini
burrito bustier butter buttercream buttermilk cabbage cabinet cake calculator camcorder camera camisole camo candied candle candlestick candy candybar canned cannoli
canoe canopy cantaloupe cantuccini cap cape caper capri carafe caramel carburetor carcharger cardigan cardoon cardstock carpet carrot carseat casserole catfish catfood
cauliflower caulk celery cereal chaa chainsaw chair chaise chalkboard champagne chandelier chapstick charcoal chard charger cheese cheesecake cheongsam cherimoya cherry
chicken chickpea chicory chifforobe chillum chino chip chisel chive chocolate choker chopstick christma chutney cider cilantro cinnamon citron clair clarinet cleanser
cleat clementine clipboard clipper clog closet clothe clothes clothing coaster coat coatrack cobbler cocoa coconut coffee coffeemaker coke colander coldcut collagen
collar cologne colorbook comb comforter commode compost computer concealer concrete condiment conditioner cookie cooktop cookware coolant cooler cornbread cornmeal
corsage corset cosmetic couch countertop couscous coverall crab cracker cranberry crate cravat crayon creamer creatine crewneck crib croc crockpot croissant cropop
croquet crouton cucumber cufflink cummerbund cupcake curler curtain cushion cutlery daifuku dandruff dartboard dashiki daybed deadbolt decal decoration dehumidifier
dehydrator denim denture deodorant desk dessert detergent diaper dill dinnerware dipstick dirndl dishcloth dishrag dishwasher disinfectant dogfood doll dollhouse donut
doogh doorbell doorknob doormat dorito dough doughnut drapes dress dresser dressing drill drone drumstick dryer drywall duffel dukkah dumbbell dumpling dupatta durag
durian dustpan duvet dvr dye earbud earbuds earmuff earplug earpod earring easel ebike edamame egg eggnog eggplant elderberry electrolyte envelope epoxy eraser espadrille
espresso ethernet eyeglass eyelash eyeliner eyepatch eyeshadow eyewear facemask fairway fan farro fascinator faucet fedora feijoa fern fertilizer feta fezz figurine
firepit fireplace firewood firework fish fishbowl fishstick fitbit flannel flashlight flask flatscreen flatware flavored fleece flipflop flipflops floormat floss flour
flower flowerpot flute foil fondant foosball footbag football footboard footrest footstool footwear formula foundation fragrance freekeh freezer fridge frisbee frosting
fryer frypan fudge furikake furniture futon gadget gaiter garland garlic garter gatorade gauze gazebo gelatin gelato gemstone gene ghee gift gin ginger gingerbread glide
glitter glove gloves glucose goggle golfcart gourd gown granola grape grapefruit grapeseed grater gravy griddle grill grinder grit groceries grocery grout guacamole guava
guitar gum gumball gummy gutter hacksaw hairband hairbrush hairclip hairdryer hairspray halibut ham hammer hammock hanbok handbag handcream handkerchief handsoap hanger
harddrive harmonica hashbrown hassock hat headband headboard headcover headdress headlamp headlight headphone headphones headrest headset headty headwear heater heel
helmet herb herbal highchair highlighter hinge hoagie hoagy hoe hollandaise hominy honey hoodie hoody horseradish hosiery hotdog houseplant hoverboard humidifier hummus
humus hutch hydrangea ibuprofen icecream icing incense inhaler ink insecticide insulation ipad iphone jacket jackfruit jacuzzi jalapeno jam jean jeans jegging jello jelly
jerkey jerky jersey jewelry jicama jigsaw jilbab jockstrap jogger jordan joystick juice jumperoo jumprope jumpsuit kaftan kaki kale kaleidoscope kayak kefir kennel
kerosene ketchup kettle kettlebell keurig keyboard keychain khaki kicks kielbasa kilt kimchi kimono kite kiwi kleenex knapsack kneepad knife knitwear knive kohlrabi
kombucha kotatsu kufi kulfi kumquat kurta laban ladder ladle lambchop lamp lampshade lantern lanyard laptop lard lasagna lassi latte lattice lawnmower leash leek legging
leggings lego lehenga lemon lemonade lens lentil leotard lettuce lightbulb lime limequat linen linens lingerie lipgloss lipstick liqueur liquor litter loafer lobster
lockbox locker lollipop longan loofah loquat lotion lounger loungewear loveseat lozenge lubriderm luggage lumber lunchable lunchbox lunchmeat lychee macaroni macbook
magnet mailbox makeup malanga mamey mandarin mandolin mango mangoe mangosteen marble margarine marinade marionette marshmallow mascara mask massager matcha mattress mayo
mayonnaise mead meat meatball meatloaf medication medicine megaphone melatonin melon mezcal microgreen microphone microwave milk milkshake millet minaudiere minifridge
mint mirror miso mitten moccasin moisturizer molasses monitor mooncake mop mortar motorcycle motoroil mouse mousepad mouthguard mouthwash mower muesli muffin mug mulch
mushroom mustard muzzle naan nacho nail nailclipper nailer nailpolish namkeen napkin natto nebulizer necklace necktie neckty nectar nectarine neosporin nightgown
nightlight nightstand noodle notepad nugget nut nutella nutmeg nyquil oar oat oatmeal oboe octopus ointment okra olive omelet omelette onesie onesy onion orange orchid
oregano oreo organizer ornament ottoman outerwear outfit ouzo oven overalls overcoat overshirt oxford oxfords oyster pacifier paddle paddleboard padlock paint paintball
paintbrush pajama pajamas pancake panettone pant pantry pants panty pantyhose pantyliner papaya papertowel paprika parasol parka parsley parsnip pasta pastry pea peach
peanut pear pearl pecan pectin pedialyte peeler pen pencil pendant pepper pepperoni pepsi percolator perfume persimmon pesticide pesto petticoat pettipant phone physali
piano pickax pickle pickleball pie pillow pillowcase pinata pineapple pinecone pingpong pistachio pita pitahaya pizza placemat planner plant plantain plate playdoh
playhouse playpen playset playstation plier plinth plum plumcot plunger plywood pocketknife poinsettia polenta polo pomade pomegranate pomelo poncho popcorn popsicle
poptart pork porridge potato potatoe potholder potpourri pottery pouf poultry powerbank present pretzel primer printer probiotic produce projector propane prosciutto
protein ps5 pudding pullup pumpkin puppet puree purifier purse putter putty puzzle quesadilla queso quich quiche quilt quince quinoa racket radish rainboots raincoat
raisin rake rambutan ramen rangefinder raspberry ravioli razor rebar recliner refrigerator relish rhubarb rib ribbon ribeye rice ring roast robe rollerblade rollerblades
rollerskate romaine romper roomba rosemary rosin router rug rum rutabaga sack saffron salad salami salmon salsa sandal sandbox sandpaper sandwich sangria sanitizer
sapodillo sapote sardine sari sash sauce saucepan sauerkraut sauna sausage saxophone scallop scarf scarve scissor scone scooter screw screwdriver scrub scrubber
scrubbrush scrunchy seafood sealant seasoning seaweed sectional seitan seltzer sesame shake shaker shallot shampoo shapewear shaver shawl sheetrock shelf shelve shelving
sherbet shingle shirt shochu shoe shoelace shoes short shortening shorts shotglass shovel showerhead shredder shrimp shutter sideboard silverware simulator sippycup
sirloin skateboard skewer ski skillet skirt skirtini skort slack sled sleepwear slime slipper smartphone smartwatch smoker smoothie smoothy snack sneaker sneakers snorkel
snowblower snowboard snowboot snowpant snowsuit soap soccer sock socks sod soda sofa softball soil soju sombrero sorbet sorghum sotol soundbar soup soursop souvenir
spackle spade spaghetti spatula speaker speakerphone spearmint spice spinach sponge sprinkle sprinkler sprite sprout spur squash squeegee ssd stain stanley stapler
starfruit steak steamer stencil stepstool stereo sterilizer stethoscope sticker stiletto stilt stocking stockings stockpot stopwatch stove strainer strawberry
stringcheese stroller strudel subwoofer sudoku suit suitcase sultana sunbed sunblock sunchoke sundress sunflower sunglass sunglasses sunhat sunlounger sunscreen
supplement surfboard sushi suspender swaddling sweatband sweater sweatpant sweatshirt sweetener swimsuit swimtrunk swimwear swingset sword syrup tabasco tablecloth tablet
tableware taco tahini tamarillo tamarindo tampon tangelo tangerine tankini tanktop tapenade taquito tarp tarpaulin tart tea teapot tee tees teff telescope television
tempeh tender tenderloin tent tequila textbook thermometer thermos thermostat thesaurus thigh thong thyme tiara tie tight tinsel tire tissue toaster toboggan toffee tofu
toilet toiletry tomato tomatoe toner tonic toolbox toothbrush toothpaste toothpick topi tortilla tostada tote tourniquet towel toy trainer trampoline trashbag trashcan
tread treadmill treat trestle tricycle trilby trimmer tripod trombone trouser trowel truffle trumpet trunk tshirt tubing tumbler tuna tunic tupperware turban turkey
turmeric turnip turnover turtleneck tutu tux tuxedo tv tweezer twine tylenol ukulele umbrella undercap underpant underscarve undershirt undershort underwear uniform
unitard upholstery utensil vacuum vanilla vanity vase vaseline veal vegetable veggie veggy velcro vest videogame vinegar vinyl violin visor vitamin vitamix vodka wader
waffle wagon wakeboard wallet wallpaper walnut wardrobe warmer washcloth washer watch waterbottle watercraft watercress watergun watermelon webcam wedges weedeater
weedkiller weight wetsuit wheatgrass wheelbarrow wheelchair whisk whiskey whistle whiteboard wig windbreaker windchime windshield wine wing wipe wiper wok wood wool
workbench workboot workwear wreath wrench wristband wristwatch xbox xylophone yam yarn yeast yeti yogamat yogurt yoyo yuba yukata yuzu zucchini
""".split())
# These only count as goods in the plural: "slacks", "irons".
PLURAL_ONLY = set("blinds bottoms boxers briefs chips cleats clubs drinks favors flats glasses greens grits heels irons jeans kicks scrubs shades shorts slacks stamps subs tights trunks vans weights woods".split())
# Could be something to buy, could be anything: "table", "case", "light".
UNCLEAR = set("""
accessories accessory art ball balls band bands bar barrel basket bat battery bell bells bit bits blade blades board boards bottom bottoms bow bowl bows box boxes bundle
cable cables card cart case cases chain clip clips club clubs console consoles controller controllers cord corn costume cover covers cream cup cups deck decks dish door
doors drink drinks driver drivers equipment figure figures filter filters flag flags food frame frames fruit fuel game games gas gear generator glass grip grips guard
guards holder holders hood hoods hook hooks horn hose hybrid ice iron irons key keys kit kits label labels light lights line liner lock locks machine machines marker
markers mat mats merch merchandise meter mix model models motor mount mounts net nets notebook notebooks oil pad pads pan panel panels pans paper part parts party pass
passes patch patches piece pieces pop portfolio poster posters pot pots print prints product products pump pumps rack racks ranch remote remotes roll rolls rope salt saw
screen screens seat seats seed seeds sensor sensors set sets shade shades sheet sheets sign signs spring springs stamp stamps stand stands stick sticks stool stools strip
strips stuff sugar supplies switch table tables tank tanks tape tool tools top tops trailer trailers trap traps tray trays trim trophy tube tubes water wax wedge wheat
wire wrap
""".split())
BRANDS = set("""
4runner|accord|adidas|advil|air force|air forces|air jordan|air jordans|air max|air pods|airpod|airpods|airtag|airtags|altima|apple pencil|apple watch|aquaphor|bandaids
barbie|barbies|benadryl|birkenstocks|birks|bmw|bronco|bushnell rangefinder|callaway driver|callaways|camaro|camry|carhartts|celsius|cerave|cetaphil|chapstick|charmin
cheerios|cheetos|cheez its|cheezits|chevy|chromebook|chromecast|civic|claritin|clorox|coke|cokes|colgate|corolla|corvette|cottonelle|crayola|crock pot|crockpot|crocs
crosstrek|cx-5|cx5|cybertruck|dayquil|doritos|dr pepper|dunks|dyson|echo dot|eggos|elantra|f-150|f150|febreze|fire stick|firestick|fitbit|foamposites|foot joys|footjoys
forester|fritos|funkos|galaxy buds|galaxy phone|galaxy watch|gatorade|goldfish crackers|google pixel|gopro|hdmi|highlander|hokas|hot wheels|huggies|hydro flask|hydroflask
imac|impreza|instant pot|instapot|ipad|ipads|iphone|iphones|jetta|jordans|keurig|keurigs|kindle|kindles|kit kat|kit kats|kitchenaid|kitkats|kleenex|labubu|labubus|lacroix
lego|legos|levis|lexus|liquid death|liquid iv|listerine|lululemons|luvs|lysol|macbook|macbooks|magic eraser|malibu|maxima|mercedes|meta quest|miata|monopoly|motrin
mountain dew|mtn dew|mucinex|mustang|neosporin|nerf|nespresso|nest thermostat|new balances|nikes|nintendo|nintendo switch|nutella|nyquil|oakleys|odyssey|odyssey putter
olipop|on clouds|oreo|oreos|owala|owalas|pampers|passat|pedialyte|peloton|pepsi|pixel phone|play doh|playdoh|playstation|pokemon|pop tarts|poppi|poptarts|post its
powerade|pringles|prius|pro v|pro v1|pro v1s|prov|prov ones|prov1|prov1s|ps4|ps5|ps6|pyrex|qtips|quest headset|rav4|ray ban|ray bans|raybans|red bull|redbull|reeses
reeses cups|ring camera|ring doorbell|roku|roomba|roombas|sambas|samsung galaxy|scotty cameron|scrabble|sensodyne|sentra|sharpie|sharpies|sienna|silverado|skittles
snapple|snickers|sonata|spider putter|sprite|squishmallow|squishmallows|sriracha|stanley cup|stanley cups|stanley tumbler|starburst|steam deck|subaru|swiffer|swiffers
tacoma|tahoe|takis|taylormade driver|tesla|tide pods|tiguan|timberlands|timbs|titleist driver|titleists|tostitos|toyota|traeger|tucson|tundra|tupperware|twinkies|twix
tylenol|ugg boots|uggs|uncrustables|vaseline|velcro|velveeta|vitamix|vokey wedge|vokey wedges|windex|wrangler|wranglers|wrx|xbox|yeezy|yeezys|yeti cooler|yeti cup
yeti tumbler|yetis|ziploc|ziplocs|zyrtec
""".replace("\n", "|").strip("|").split("|"))
# Food to eat now, so it opens the map instead of a store.
DISHES = set("""
acai bowl|appetizer|asian food|bar food|barbecue|barbeque|bbq|big mac|biscuits and gravy|boba|breakfast|brunch|bubble tea|burger|burrito|burrito bowl|cajun food|calzone
cappuccino|carry out|carryout|cheese steak|cheeseburger|cheesesteak|chicken and waffles|chicken finger|chicken sandwich|chicken strip|chicken tender|chili dog|chinese
chinese food|cold brew|comfort food|corn dog|crab legs|cuban food|curry|dessert|dinner|donut|doughnut|dumpling|egg roll|espresso|falafel|fast food|frappuccino|french fry
fried chicken|fried rice|froyo|frozen yogurt|good food|greek food|gyro|hamburger|happy meal|hoagie|hot food|iced coffee|indian food|italian|italian food|japanese food
kebab|korean food|latte|lo mein|lobster roll|low country boil|lunch|macchiato|mcflurry|mediterranean food|mexican|mexican food|milkshake|mocha|nachos|omelet|omelette
pad thai|pancake|philly cheesesteak|pho|pizza|poke|poke bowl|pulled pork|quesadilla|ramen|rice bowl|sandwich|seafood boil|shawarma|shrimp and grits|slice of pizza
smoothie|soul food|southern food|spring roll|steak dinner|stromboli|supper|sushi|taco|take out|take-out|takeout|thai food|vegan food|vietnamese food|whopper|wing
wing dinner
""".replace("\n", "|").strip("|").split("|"))
# Goods whose last word is unclear on its own: last word -> the words that go in front.
_PHRASES = {
    "a": "motor_vehicle vitamin",
    "ac": "portable",
    "accessory": (
        "accessibility_equipment action_figure activity_monitor air_conditioner air_fryer air_hammer air_purifier airbrush animal_trap antenna athletic_cup audio "
        "automotive_alarm baby_carrier baby_mobile baby_stroller baby_transport bakeware ball_pit ball_pump band_saw bassoon bathroom bathtub battery battle_top "
        "bed_frame bicycle bicycle_bag bicycle_basket bicycle_cleat bicycle_computer bicycle_rack bicycle_stem bidet binder bird_cage book bowling_shoe bra "
        "brass_instrument breadmaker breast_pump bridal brush bulletin_board cable_tray calculator camera_flash camera_lens camping_hammock canoe card_game carrier "
        "cassette_player cat_furniture chainsaw chair charger childrens_clothing chopstick circuit_board clarinet clothing coffee_grinder communication_radio "
        "computer computer_monitor cooking_thermometer cookware costume cradle crate cricket_bat cricket_helmet cricket_shoe deep_fryer dehumidifier disc_golf "
        "dishwasher dive_computer dollhouse drawing_instrument driver dryer electric_kettle electric_knife electric_razor electronics english_horn espresso_machine "
        "essential_oil exercise_bench exercise_bike extension_cord eye_wash eyewear facial_sauna false_eyelash fan faucet fax_machine film_scanning fish_finder "
        "fishing_net fishing_reel fishing_rod fishing_spear fishing_trap flash flashlight flute flying_toy foam_roller food_dehydrator food_mixer food_processor "
        "food_storage free_weight freezer gadget game_controller garbage_disposal garden_shredder gardening gardening_tool gas_detector gate gazebo generator "
        "golf_bag gps graphics_tablet grinder grow_light guitar gutter hair hair_dryer hair_iron hammer hammock hand_dryer handheld_device hard_drive hardware "
        "harmonica headset hearing_aid highland_wear hiking_pole home_fragrance hospitality household_appliance humidifier hunting_blind ice_maker ice_screw "
        "industrial_storage input_device insulin_pump iron jigsaw jigsaw_puzzle karaoke_system kayak kayak_rack kitchen_appliance landscape_fabric laundry_appliance "
        "lawn_mower lawn_vacuum leaf_blower leg_guard life_jacket light_meter lighting lingerie luggage mailbox marine_radar mask massager measuring_scale "
        "medical_thermometer memory microphone microwave_oven mini_trampoline mobility_scooter model_train modem mount music_stand musical_keyboard nail_drill "
        "nebulizer office_chair office_furniture optic orchestra outdoor_furniture outdoor_grill oxygen_tanks paint_roller paint_tool pasta_maker patch_panel "
        "patio_heater pda pet_bed pet_door pet_gate pickleball play_vehicle playset pole_saw pond pool_cover popcorn_maker pos_terminal power power_supply "
        "pressure_washer projector puppet puppet_theater radar_detector range range_hood rangefinder recorder refrigerator riding_toy roller_skating router "
        "rugby_post run satellite_phone satellite_radio sauna saw saxophone scale_model scanner screwdriver security_safe security_uniform seed_starting sensor "
        "shaver shelving shoe shot_put sight simulator sink sled sleeping_pad smart_phone snow_blower snowboard_goggle snowboard_rack soccer_goal soda_maker sofa "
        "softball_base spa space_heater speaker specialty_audio spice_grinder sports_fan sports_toy sprinkler squash_cleaning squash_racket steam_cleaner "
        "steam_inhaler steam_press steam_table string_instrument surveillance_camera suspension_training table table_saw tablet_computer telephone telescope "
        "tennis_racket tent thermal_optic throw_pillow toaster toddler_bed tool toothbrush track_lighting traditional_clothing training_bag trampoline treadmill "
        "tree_stand tricycle trimmer ups vacuum video video_conferencing video_receiver volleyball_net waffle_iron walking_aid wallet watch water_cooler "
        "water_heater wax_warmer weed_trimmer welding wheelchair wig wildlife_house window_treatment wine_fridge wok wood_stove yogurt_maker "),
    "acid": "amino food omega_fatty",
    "adapter": (
        "ball_pump bicycle_brake bicycle_cleat bluetooth bluetooth_network hard_drive memory_card pipe power power_connector rf travel_plug usb video_cable "),
    "advertisement": "vintage",
    "agent": "anti_allergy cleaning",
    "aid": (
        "band basketball_shooting basketball_training child_swimming cricket_training dressing field_training first focusing golf_training hearing hockey_training "
        "kool pet_first pet_training rugby_training sleep sleeping soccer_training sock softball_training squash_training tennis_training training "
        "volleyball_training walking wrestling_training "),
    "aircraft": "light model",
    "airplane": "toy",
    "alarm": "bite earthquake fire fishing_bite motorcycle pool vehicle",
    "album": "photo",
    "ale": "ginger",
    "alternative": "cheese egg meat seafood",
    "anchor": "bicycle_ground drywall furniture soccer_goal suspension_training tent",
    "animal": "live stuffed",
    "antenna": "drone gps satellite satellite_phone satellite_radio tv wifi",
    "arc": "soccer_passing",
    "arch": "garden",
    "arm": "american_football boom control cricket microphone_boom mobile monitor shower volleyball wiper",
    "armor": "rugby_body",
    "array": "hard_drive",
    "art": "creative martial wall",
    "artwork": "arcade_cabinet visual",
    "ata": "pi",
    "atm": "toy",
    "attachment": (
        "bed bench brush brush_mower fruit_press grinder leaf_blower mobile pole_saw power_broom power_rack snow_blower squeegee strainer weed_trimmer whisk "),
    "audio": "marine mobile_phone specialty",
    "b": "vitamin",
    "back": "camera_digital",
    "background": "aquarium studio",
    "bag": "beach bean diaper duffel freezer garbage garment gift golf gym lunch makeup punching sandwich sleeping tote trash ziploc",
    "ball": (
        "ball_pit beach bowling cotton cricket cricket_training disco dual_grip exercise field_hockey foosball gel golf hockey kids_exercise laundry massage "
        "medicine platform_tennis reaction replacement rugby soccer soft softball_training squash street_hockey stress tee tennis therapy vehicle_antenna wall "
        "water_polo "),
    "balm": "lip",
    "band": (
        "activity_monitor apple_watch brake chair drive exercise field_resistance flat_resistance hair resistance rubber support watch wedding wrestling_resistance "),
    "bank": "fishing power",
    "bar": (
        "candy cereal chainsaw chocolate dessert energy granola ice_cream jump light meal_replacement monitor_light nutrition outdoor parallel protein pull_down "
        "pull_up push_up safety_grab sound towel track "),
    "barrel": "clarinet fishing rain traffic",
    "barrier": "auto cargo_area crowd_control door skin vehicle_pet window",
    "base": "adjustable bag bathtub charging electric_kettle foam_roller lamp_post outdoor_umbrella panel platform shower softball stove table vanity",
    "basket": (
        "air_fryer alcohol_gift bicycle closet deep_fryer disc_golf dishwasher_utensil easter flower_girl food_gift food_service freezer gift hiking_pole "
        "household_storage laundry outdoor_grill picnic sewing steamer strainer tennis_ball toy_gift tricycle "),
    "bass": "double",
    "bat": "baseball cricket jump mini_cricket softball softball_training",
    "bath": "bird bubble ice stop",
    "battery": (
        "bicycle_computer camera car controller cordless_phone drone e_scooter electric_razor electric_vehicle general_purpose hearing_aid laptop marine "
        "mobile_phone pda power_tool satellite_phone tablet_computer toothbrush ups vacuum video_camera watch "),
    "beam": "balance",
    "bean": "black coffee green kidney",
    "bear": "teddy",
    "bearing": "bicycle_headset engine fishing_reel foosball_table hub skateboard wheel",
    "bed": "bunk dog",
    "beef": "ground",
    "beer": "craft light root",
    "bell": "adjustable bicycle call clarinet collar decorative desk door fire_alarm fishing hand pet standard tricycle",
    "bench": (
        "adjustable_exercise backed basket bedroom corner counter_height dining exercise flat_weight hook l_shaped locker mobile_work music ottoman outdoor picnic "
        "shoe_storage shower sit_up storage swing team transfer vanity weight work "),
    "bend": "tube",
    "bike": "exercise",
    "bin": "storage",
    "binding": "alpine_ski ski snowboard wakeboard water_ski",
    "bit": "edge_forming flush_trim router screwdriver straight twist_drill",
    "bite": "ice_cream",
    "blade": (
        "art artificial_fishing circular_saw clipper craft_knife fan hockey_stick horse_clipper jigsaw lawn_mower razor replacement saw tool weed_trimmer wiper "),
    "blank": "key",
    "blanket": "electric throw weighted",
    "blend": "essential_oil",
    "block": "building concrete craft_wood foam knife long musical short stamp track_starting wooden",
    "blower": "leaf",
    "board": (
        "balance basketball_coaching bulletin cake camera_circuit circuit computer_circuit craft_scoring cutting development digital_a dishwasher_circuit display "
        "diving drain dryer_circuit foam foil hockey_balance hockey_slide ir ironing keyboard_circuit led_circuit logic mounting pencil poster printed_circuit "
        "range_circuit refrigerator_circuit scanner_circuit spa_circuit special_shape swim t_con television_circuit television_main transfer "),
    "boat": "gravy motor racing_row remote_control row toy utility_row vehicle",
    "bolt": "barrel bicycle_cleat climbing",
    "bomb": "bath hot_chocolate",
    "book": "coloring comic cook note text",
    "boot": "cowboy hiking rain snow work",
    "booth": "acoustic dj photo",
    "booty": "surfing",
    "border": "garden wallpaper",
    "bottle": "water",
    "bottom": "childrens loungewear wetsuit",
    "bow": "compound hair pet soft youth youth_compound",
    "bowl": "camping decorative dog feeding fire mixing pet punch serving sugar travel yarn",
    "box": (
        "bakery bread cable_management cardboard cash cat_litter chocolate_gift craft_storage direct dry electrical_mount espresso_knock file gift hat jewelry light "
        "lunch mount moving music musical musical_jewelry outdoor_storage photo_storage recipe_card ring sewing shadow shipping tackle thread tool truck_tool "
        "tv_converter watch watch_storage "),
    "bra": "sports",
    "brace": "ankle back knee",
    "bracket": "air_conditioner bicycle_bottom flash mount shelf window",
    "breast": "chicken",
    "bridge": "garden network",
    "brief": "boxer swim",
    "brush": "makeup paint toilet",
    "buffer": "floor nail",
    "building": "seasonal_village",
    "bulb": "light",
    "bullet": "fishing",
    "bumper": "crib foosball_table mesh_crib",
    "bundle": "studio_recording training",
    "burner": "grill",
    "buse": "city coach school",
    "butter": "peanut",
    "button": "camera_replacement mobile_phone push tablet_computer",
    "c": "vitamin",
    "cab": "snow_blower",
    "cable": (
        "antenna bicycle brake charging component_video composite_video data_transfer dc_power ethernet extension fiber_optic firewire flex hardware hdmi instrument "
        "jumper laptop_replacement mini_sas mouse_replacement network optic_replacement optical_audio power printer printer_replacement rca smartwatch_charging "
        "speaker telephone ups_communication usb usb_c video watercraft_steering "),
    "caddy": "shower",
    "cage": "bicycle bicycle_bottle bicycle_storage bird plant",
    "calendar": "desk wall",
    "call": "wildlife",
    "cam": "bow climbing dash",
    "camera": "security",
    "can": "diaper_trash diesel fireplace_fuel garbage gas kerosene portable_fuel trash",
    "candle": "birthday",
    "cannon": "foam",
    "canva": "painting plastic printable",
    "cap": "baseball",
    "car": "classic drag_racing electric formula gt hybrid police race railroad_freight rally rc remote_control stock touring toy toy_race",
    "card": (
        "advice audio baseball birthday blank_id business collectible_phone collectible_trading computer_interface educational_flash entertainment ethernet fiber "
        "firewire_interface flash_memory gaming gift graphics greeting index magnetic_stripe memory network note o parallel penalty phone place playing pokemon post "
        "prayer prepaid_phone response sd sim sports_trading storage_controller thank_you trading tv_tuner usb_expansion video video_capture "),
    "care": (
        "after_sun back bassoon brass_instrument burn clarinet contact_lens ear flute foot hair health hockey_stick horse nail oboe oral outdoor_furniture personal "
        "post_wax recorder respiratory saxophone shoe skin softball_glove string_instrument vision watercraft "),
    "carrier": "baby backpack beverage firewood hip in_wall pet plate soft_structured wrap",
    "cart": (
        "av ball_carrying bar book cleaning crash emergency_crash file firewood fishing food_service game golf golf_bag isolation_crash kayak kitchen ladder laundry "
        "mail medical mobile_workstation office outdoor_grill pediatric_crash shopping storage tennis_ball utility waste_collection waste_container watercraft "),
    "cartridge": "cleaning combination ink inkjet maintenance spa_filter water_filter",
    "case": (
        "accessory adapter bassoon battery battery_phone bicycle_computer bicycle_top brass_instrument business_card camera_hard card chainsaw charger_protective "
        "charging_cable chopstick clarinet connector contact_lens conversion_kit craft_machine denture_storage dj_flight double_bow drone drum drum_set dvd "
        "electric_knife empty eyewear fax_carrying flute gps guitar harmonica headphone_carrying headset hearing_aid karaoke_carrying key laptop_hard mask memory "
        "mobile_phone multiple_bow needle oboe pda pencil phone pillow portfolio projector protective radio_carrying rangefinder record_storage recorder "
        "retail_display retainer road satellite_phone saxophone scanner_carrying server simulator_carrying single_bow snowboard_goggle surfboard tablet thermometer "
        "tool toothbrush_travel train training travel_jewelry tray umbrella watch_protective water_ski "),
    "cassette": "bicycle blank_audio",
    "catch": "cabinet",
    "cave": "aquarium",
    "cd": "blank",
    "ceiling": "in",
    "cell": "ev_battery fuel",
    "cement": "dental filling_dental temporary_dental",
    "center": "activity entertainment",
    "certificate": "award",
    "chain": "anchor bicycle chainsaw climbing_daisy eyewear fan_pull gold pull rain silver timing tractor_tire training wallet",
    "chair": "beach camping deck desk dining gaming high lawn office patio rocking",
    "charger": "car phone",
    "charm": "bag collar drink id_tag mobile_phone nail",
    "chart": "color_calibration growth",
    "cheese": "cottage cream goat mac_and shredded string",
    "chemical": "laboratory photographic",
    "chest": "bicycle blanket flatware hope ice motorcycle storage toy",
    "chip": "corn potato tortilla",
    "chocolate": "hot",
    "chop": "pork",
    "chuck": "drill",
    "circuit": "integrated interface_integrated memory_integrated",
    "clay": "air_dry polymer",
    "cleaner": (
        "all_purpose brass_instrument carburetor carpet craft_pipe denture dishwasher drain electric_brush electronics eye fence floor furniture glass grill grout "
        "handheld handheld_steam hockey_equipment humidifier iron jewelry_steam multi_surface oil_based oven pipe pool power roof slide stainless_steel steam stylus "
        "surface tank tile toilet_bowl tub tube upholstery vacuum valve vehicle_glass washing_machine water_based watercraft wheel "),
    "cleaning": "bicycle fishing_reel hearing_aid jewelry printer snowboard_goggle vehicle",
    "client": "zero",
    "clip": (
        "bag bicycle_toe binder bow cable camping hair hair_curler hanger label locking microphone money mounting pacifier paper plant pool_cover sheet_music "
        "swimming_nose tablecloth tie tube "),
    "clipper": "fingernail hair nail",
    "clock": "alarm attendance desk floor shelf wall",
    "closer": "door",
    "cloth": "conditioning drop eyewear_cleaning grill ground pastry pee",
    "clothe": "baby",
    "club": "golf weighted",
    "coat": "sport sports winter",
    "coating": "protective",
    "cocktail": "beer_based sangria spirit_based wine_based",
    "coin": "collectible fishing flip rare",
    "coke": "diet",
    "collectible": "sports",
    "collector": "data juice",
    "color": "hair",
    "column": "shower steering",
    "combo": "reel washer_dryer",
    "component": (
        "audio automation_control circuit_protection computer drain drive electrical engine_timing fiber_optic passive_circuit raw_structural speaker water_cooling "),
    "compound": "joint thermal",
    "compressor": "air",
    "concentrate": "coffee",
    "conditioner": "air",
    "conditioning": "air",
    "condo": "cat",
    "conferencing": "video",
    "connector": "butt chain electronics_component mobile_phone pipe shower speaker suspension_training tablet_computer",
    "console": "game handheld_game home_game treadmill video_game",
    "container": (
        "chemical_waste dust food_storage fuel hazardous_waste household_storage ice lunch pet_food pharmaceutical_waste portable_water recycling sharps shipping "
        "storage take_out waste_toner water "),
    "control": (
        "bleeding camera_remote disease drone_remote fan_remote heater insect karaoke_remote motor_vehicle pest remote sprinkler studio_lighting treadmill_remote "
        "tv_remote universal_remote wall_socket watercraft_engine weight "),
    "controller": (
        "analog_temperature aquarium_temperature battery_charge digital_temperature dj electronic_speed fan flight_simulator game joystick keyboard led_pixel midi "
        "motion motor pad sound_activated special_effects stream timer video_game video_wall "),
    "converter": "audio connector lens media power scan standing_desk step_down step_up travel travel_voltage video",
    "cooker": "pressure rice slow",
    "cooky": "holiday sandwich",
    "cord": "ac_power bungee climbing_accessory extension laptop_power power replacement swim_resistance tv_power utility",
    "core": "bicycle_valve heater magnetic",
    "corn": "canned",
    "costume": "halloween pet television",
    "cotton": "printable",
    "couch": "velvet",
    "counter": "bar bill kitchen modular pitch pop_up portable trade_show",
    "cover": (
        "air_conditioner automotive_storage baby_carrier back base bicycle bicycle_cleat bicycle_helmet bicycle_shoe book boot can car_seat changing_mat "
        "changing_tray childrens_diaper computer computer_tower console cooktop_burner crib_rail cricket_bat dash drain dust duvet engine_valve exercise_bike "
        "first_day fishing_reel foam_roller food_container foosball_table futon golf_bag high_chair lawn_mower light log_rack luggage mailbox menu monitor "
        "motorcycle_storage neck nursing nursing_pillow outdoor_furniture outdoor_grill outdoor_umbrella outlet patio_heater pci_slot plug_socket pool protective "
        "report rope rug sandbox seat shoe snow_blower snowboard_goggle sofa_cushion squash_racket steering_wheel stroller_rain tennis_racket toaster toe "
        "toilet_seat toilet_tank toothbrush tractor tray treadmill tv vehicle vehicle_storage watercraft_storage weather webcam "),
    "cradle": "pda",
    "crate": "dog",
    "cream": "cc cooking double eye foot fresh hair hand heavy ice light massage plant_based shaving sour whipped",
    "creamer": "coffee",
    "crop": "riding",
    "cube": "ottoman",
    "culture": "cheese_starter jun kefir_starter starter yogurt_starter",
    "cup": "athletic camping egg measuring plastic putting sand solo tea wall",
    "curtain": "blackout shower",
    "cushion": "seat",
    "cut": "die",
    "cutting": "craft",
    "cylinder": "brake_master graduated master wheel",
    "d": "vitamin",
    "deck": "skateboard stage steam treadmill",
    "decor": "aquarium home roof vehicle wall",
    "desk": "gaming standing",
    "desktop": "gaming",
    "detector": "carbon_monoxide flood gas handheld_metal heat metal radar smoke",
    "detergent": "laundry",
    "developer": "film paper",
    "device": (
        "camera_focus climbing_protection compression_therapy ems_facial firewall gps gps_tracking handheld input monitoring storage surge_protection "
        "toll_collection "),
    "dial": "clock",
    "dictionary": "electronic",
    "dip": "cheese vegetable",
    "disc": "cutting disc_golf flip flying snowboard_binding swim",
    "dish": "butter casserole jewelry satellite side soap water",
    "disk": "blank_floppy",
    "display": "bicycle_computer holiday_ornament interactive medal menu modular pen pop_up trade_show transparent_box video_wall",
    "disposal": "garbage",
    "distribution": "marine_power",
    "dock": "charging hard_drive mouse_charging satellite_phone satellite_radio tablet_computer",
    "dog": "corn hot",
    "dome": "hearing_aid",
    "door": (
        "cabinet closet coin door_mounted double electronic_automatic fuel garage home mailbox_replacement pet sectional_garage shower wall_mounted window_mounted "),
    "down": "button",
    "drain": "floor oil_filter shower sink",
    "dress": "wedding",
    "dressing": "ranch salad",
    "drill": "power",
    "drink": "almond baby energy fruit_flavored meal_replacement mixed_nut nut nutrition oat pea pre_workout rice sports toddler_nutrition vinegar",
    "drive": "adjustable_speed belt chain direct external_optical flash hard internal_optical optical solid_state tape thumb usb_flash",
    "driver": "golf impact socket speaker",
    "drop": "cough ear eye pet_eye water_purifier",
    "drum": "bass brake concert_bass electronic frame hand printer talking",
    "dryer": "hair",
    "duty": "heavy",
    "dvd": "blank",
    "e": "vitamin",
    "earbud": "wireless",
    "eater": "weed",
    "edge": "straight",
    "effect": "special",
    "egg": "deviled",
    "electronic": "marine motor_vehicle",
    "element": "water_heater",
    "enclosure": "battery blade_server golf_cart hard_drive mailbox portable_raid power_supply privacy speaker waste_container",
    "end": "bicycle_cable",
    "enforcement": "law",
    "engine": "complete crate motor_vehicle small watercraft",
    "equipment": (
        "accessibility activity air_hockey arcade dance_training diagnostic field_dressing general_exercise honey_extraction hunting_dog laboratory medical "
        "medical_teaching office outdoor_play outdoor_power physical_therapy processing production recovery rescue sim_racing squash_fitness stage tennis_fitness "
        "vehicle_safety water_play watercraft_safety "),
    "essential": "feeding",
    "ev": "electric_vehicles",
    "exhaust": "motor_vehicle",
    "expansion": "telephone",
    "extension": "drill_bit hair pet_leash",
    "extinguisher": "fire",
    "extract": "perfume vanilla",
    "eye": "screw",
    "fabric": "hunting_blind landscape linen printable upholstery",
    "face": "target",
    "fan": "box ceiling",
    "farm": "ant",
    "favor": "party",
    "feed": "bee cattle chicken horse livestock pig power sheep wildlife",
    "feeder": "bird",
    "feet": "chair rubber sewing_machine",
    "fence": "border electronic_invisible",
    "fi": "television_wi wi",
    "fiber": "cloud fleece hair_building top",
    "figure": "action animal bobblehead interactive_gaming toy",
    "file": "card foot nail snowboard_diamond tool",
    "filling": "chocolate fruit pastry",
    "film": "camera color_negative electronics floor_protection infrared instant slide special_effects white window",
    "filter": (
        "air air_conditioner air_printer air_purifier all_pass aquarium band_pass band_stop coffee countertop_water deep_fryer dehumidifier dsl electric_kettle "
        "electronic engine_air faucet_water fuel gravity_water high_pass humidifier internal_aquarium laptop_privacy lens lighting low_pass monitor_privacy oil "
        "ozone_printer pop portable_water printer privacy projector_air range_hood refrigerator_water shower_water spa sponge_aquarium toner_printer transmission "
        "water watercraft_fuel wine_fridge "),
    "fin": "paddle split surfboard swim swimming training wakeboard",
    "finder": "circuit fish stud",
    "finding": "jewelry",
    "finger": "volleyball",
    "fitting": "garden_hose guitar hose plumbing watercraft_fuel",
    "fixture": "cabinet_light ceiling_light emergency_light light lighting pendant_light plumbing track_lighting wall_light",
    "flag": "corner decorative golf mailbox penalty soccer_corner tricycle vehicle_display",
    "flash": "camera",
    "flashing": "roof step valley",
    "flat": "bicycle",
    "flavor": "baking",
    "float": "bull fishing hand pool",
    "flop": "flip",
    "fluid": "bicycle_brake brake correction lighter record_cleaning transmission vehicle vehicle_brake vehicle_transmission vehicle_windshield",
    "flux": "rosin",
    "fly": "artificial_fishing hammock_rain horse rain",
    "foam": "craft",
    "foil": "aluminum",
    "folder": "file flip pocket",
    "food": (
        "artificial baby bird bird_cage cat dog dry_fish fish freeze_dried frozen live pet play prepared prescription_cat prescription_dog small_animal snack "
        "toddler "),
    "fork": "appetizer bicycle bicycle_suspension cocktail dessert dinner fish gardening hair oyster plastic salad serving tuning",
    "form": "business dress nail pillow",
    "formula": "baby",
    "fountain": "absinthe drinking water",
    "frame": (
        "a bed bicycle cold digital_photo door drain floral folding_bicycle futon gazebo laundry_wash motor_vehicle mountain_bike mounting photo picture "
        "picture_window road_bike structural tablet_computer toilet_safety tv_decorative window "),
    "frequency": "variable",
    "front": "bicycle",
    "fruit": "candied chocolate_covered dried dried_tropical frozen passion stone",
    "fryer": "air",
    "fuel": "cooking_gel oil_lamp",
    "furniture": "patio",
    "game": "basketball_arcade board card cup drinking hook indoor lawn outdoor party pool portable_electronic tile video",
    "gate": "baby garden logic noise pet security swing walk_through",
    "gateway": "voip",
    "gauge": "ball_pressure depth field_wind pressure rain temperature textile_art",
    "gear": (
        "aircraft_protective basketball_protective camera cricket_protective dance_protective fishing_reel hockey_protective logging_protective "
        "motorcycle_protective paintball_protective rugby_protective shooting_protective soccer_protective softball_protective steering volleyball_protective "
        "wrestling_protective "),
    "gel": "antiseptic dental energy hair nutrition oral",
    "gem": "tooth",
    "generator": "portable",
    "gift": "christmas",
    "giving": "gift",
    "glass": "beer brandy champagne cocktail float safety shot smart window wine",
    "globe": "antique desktop floor kids snow world",
    "gloss": "lip",
    "glove": "baseball golf",
    "glue": "super wood",
    "gnome": "garden",
    "goal": "field_hockey hockey mini_hockey soccer water_polo",
    "goggle": "ski",
    "golf": "disc",
    "good": "sporting",
    "green": "beet mustard",
    "greenhouse": "lean_to mini",
    "grid": "filter sink",
    "grill": "charcoal gas pellet",
    "grinder": "coffee",
    "grip": (
        "battery camera cricket_bat finger golf_club hand heel hiking_pole hockey_stick mobile_phone paddle_tennis pliers shoe shoulder single softball_bat strap "
        "tennis_racket thumb wrist "),
    "guard": (
        "batters_leg bell blade brass_instrument corner cricket_chest cricket_leg cricket_thigh face finger_button hockey_neck hub motorcycle_hand paintball_chest "
        "racing_chest racing_impact rib rugby_arm slide softball_leg thigh throat toe valve wax weather weed_trimmer wrist "),
    "guide": "angle drill finger height knife wire yarn",
    "gun": "caulk glue heat hot_glue nail nerf screw squirt water",
    "gym": "bird jungle play",
    "habitat": "small_animal",
    "half": "half_and",
    "hand": "clock softball",
    "handle": (
        "beer_tap cross door faucet fishing_net fishing_reel foam_roller foosball_table freezer_door gardening_tool hammer joystick mop pan refrigerator_door "
        "suspension tripod wakeboard waste_container wheelbarrow wing "),
    "handling": "material money paper",
    "hanger": "clothes",
    "hardware": "bra cabinet door drum_kit installation mounting plumbing_fixture skateboard_mounting snowboard_binding video_editing wakeboard window",
    "hat": "bucket cowboy golf sun",
    "hay": "horse",
    "head": (
        "bass_drum broom cylinder drum fixed_shower gardening_tool grip hammer handheld_shower mop scrub_brush shower soccer sprinkler tom_drum "
        "toothbrush_replacement weed_trimmer "),
    "header": "pin socket",
    "headset": "gaming vr",
    "health": "baby dental horse joint",
    "heater": "space water",
    "helicopter": "remote_control toy",
    "hockey": "air field",
    "hold": "indoor_climbing",
    "holder": (
        "battery bicycle_cup candle chopstick coaster cord earring eyewear facial_tissue firewood fishing_rod gps harmonica ice_screw id_card incense jewelry "
        "kitchen_utensil knife mobile napkin neck needle paper_towel pass passport pen place_card pot regular_pad ring stand stroller_cup table_cup toilet_brush "
        "toilet_paper toothbrush toothpick towel water_bottle wine_bottle "),
    "hood": "baby_carrier camera_sun lens monitor range sun surfing wetsuit",
    "hook": (
        "boat button double_fishing dough fishing flyer hammock holiday_ornament iron_on locker log massage purse robe single_fishing storage stroller training "
        "triple_fishing utility window "),
    "horn": "air alto double_french english fire_alarm french party shoe single_french",
    "horse": "hobby saw",
    "hose": (
        "ac air_conditioner ball_pump bicycle_brake brake dehumidifier extension garden gas grill laundry_appliance patio_heater plumbing pool_cleaner pressure "
        "watercraft_exhaust "),
    "house": "bat bee bounce butterfly dog outdoor_cat screen wildlife",
    "housing": "bicycle_cable laptop mobile_phone oil_filter tablet_computer water_filter",
    "hub": "bicycle ethernet firewire",
    "hull": "rice",
    "hybrid": "golf",
    "i": "motherboard",
    "ic": "power_management",
    "idle": "lawn_mower",
    "indicator": "fishing_bite",
    "ingredient": "baking bubble_tea cosmetic_raw fragrance",
    "ink": "printer",
    "insect": "live",
    "insert": "arrow bag bicycle_tire breast_enhancing clock shoe synthetic_tissue tool_box",
    "instrument": "brass drawing electronic_musical medical musical office string wind",
    "interface": "audio data",
    "iron": "curling flat golf tire waffle",
    "island": "pool_floating",
    "item": "food religious",
    "jack": "barbell bottle data ethernet floor phone scissor toy wall",
    "jacket": "bomber jean leather life puffer rain ski suit",
    "jar": "cookie decorative honey money",
    "jet": "body dental_water large light long_range mid_size shower very_light",
    "john": "boys_long girls_long long mens_long",
    "joint": "ball cv water_sport",
    "journal": "weight_loss",
    "juice": "apple cranberry orange",
    "jump": "tire",
    "k": "vitamin",
    "kate": "lazy",
    "kernel": "popcorn",
    "key": "drum keyboard tension_drum tool treadmill",
    "keyboard": "gaming mechanical",
    "killer": "ant weed",
    "kit": (
        "accessory acoustic_drum allergy_test anchor backup_power balloon bass_drum bug_collecting candle_making canopy_anchor car_cleaning carpet clarinet_care "
        "coffee_making computer_starter conversion cookie_decorating cooktop_cleaning craft crib_conversion denture_repair detective diaper diaper_bag "
        "diaper_changing doll_making drink_tube drum dry_cleaning electronic_drum elevation embroidery emergency emergency_food energy_management extension "
        "eyewear_repair fabric_repair fan_mounting faucet_repair fax_cleaning first_aid fishing_tackle flute_care flyer fuel_system gazebo_enclosure hair_care "
        "headphone_cleaning herb_growing home_automation incense_making jazz_drum jewelry_making kayak keyboard led_light lighting lighting_control lighting_system "
        "lip_makeup maintenance makeup mead_making motor mounting mushroom_growing nail_art oboe_care painting party_supply perfume_making pipe_repair plant_growing "
        "plumbing_repair pole pool_deck printer_maintenance record_cleaning rock_drum roller_maintenance row_boat rubber_ring satellite_tv sauna saxophone_care "
        "scale_model scanner_cleaning scanner_roller security server_rail sewing shaving shoe_care simulator skin_care snowboard_tuning soil_test solar_energy "
        "spa_maintenance sperm_test starter surfboard_repair suspension suspension_lift tie_dye tire_repair toilet_repair tom_tom toy_craft trauma travel_diaper "
        "vehicle wader_repair watch_repair wheels_replacement windshield_repair wine_making zip_line "),
    "kitchen": "outdoor play toy",
    "knee": "motorcycle soccer",
    "knob": "door",
    "label": "address beverage care custom logo memory_card name shipping size waste_container",
    "lamp": "desk floor lava salt table",
    "lance": "spray",
    "laptop": "gaming",
    "layer": "cycling_base",
    "lcd": "tablet_computer",
    "lead": "horse pencil slip tennis_racket",
    "leader": "fishing",
    "leash": "dog",
    "leather": "fruit",
    "leave": "table",
    "leg": "sink sofa table",
    "lense": (
        "camera contact daily_contact eyeglass goggle monthly_contact paintball_goggle projector quarterly_contact snowboard_goggle sunglass surveillance_camera "
        "video_camera weekly_contact yearly_contact "),
    "level": "automatic box bubble dot_laser handheld_sight i_beam laser rotary_laser sight tripod_sight",
    "lid": "deep_fryer electric_kettle glass gravy_boat pan replacement_drink waste_container wok",
    "lift": "bath boom heel mobile patient personnel scissor vehicle",
    "light": (
        "bicycle bicycle_helmet book camping christmas dive fog grill in_ground laser led led_grow life_jacket music_stand night outdoor_umbrella picture pool ring "
        "rope safe_interior security sport_safety spot string studio tail trailer video_camera work "),
    "lighter": "gas metal",
    "lighting": "ambient aquarium emergency grow motor_vehicle sauna seasonal_village soccer_goal special_effects track watercraft",
    "line": "anchor brake construction faucet_supply fishing fly_fishing fuel guy oil_cooler supply throw toilet_supply watercraft_fuel weed_trimmer",
    "link": "bicycle_chain steering_drag",
    "liquid": "antiseptic e prep",
    "litter": "cat",
    "living": "outdoor",
    "locator": "rebar",
    "lock": (
        "baby_safety bicycle bicycle_cable bicycle_chain bicycle_disc bicycle_folding bicycle_ring bicycle_u bicycle_wheel cabinet cam computer_security door key "
        "mailbox parking vehicle_door watercraft_motor "),
    "log": "compressed_fire",
    "loss": "weight",
    "lotion": "body",
    "lounge": "pool",
    "lure": "fishing",
    "machine": (
        "answering banking basketball_shooting bath_bubble binding bingo bubble cotton_candy cricket_bowling electric_binding electric_stencil espresso exercise fax "
        "field_marking filling fog karaoke manual_binding manual_stencil mechanical_sewing packaging paper_folding pickleball_ball record_cleaning sewing slot smith "
        "sound squash_ball stencil sticker swimming tennis_ball textile_craft volleyball_ball washing white_noise wrapping "),
    "machinery": "agriculture heavy hybrid",
    "maintenance": "vehicle",
    "maker": (
        "bun coffee cr_pe craft_decoration cupcake donut dry_ice frozen_drink hot_chocolate hot_drink ice ice_cream label noise pasta pizza popcorn pretzel sandwich "
        "soda tea vacuum_coffee yogurt "),
    "making": "model wine",
    "management": "cable",
    "map": "cycling fishing hunting planet snowboard_trail winter_trail",
    "marker": "cable_identification court_boundary cricket_bowling floor golf_ball knitting row",
    "mask": "airsoft face sheet",
    "mat": (
        "ab baking bar basketball_training bath beach blocking brush_cleaning car chair changing cricket_pitch cutting dance door exercise_equipment fire floor "
        "floor_protection garage_floor golf golf_hitting golf_putting grid_blocking grill gym heat hockey_training interactive_musical kids_yoga office pet_bowl "
        "play puzzle record_cleaning shooting sink sushi tent trunk wrestling yoga "),
    "match": "safety",
    "material": "building candle_making clothing_sewing incense_making mesh packing reference",
    "mattress": "air crib",
    "meal": "prepared",
    "measure": "field_tape tape",
    "measuring": "craft",
    "meat": "deli lunch",
    "mechanism": "coin locking",
    "medal": "metal ribbon",
    "media": "blank growing printer spa_filter",
    "medicine": "allergy cold cough",
    "medium": "paint",
    "memory": "cache flash printer video",
    "mesh": "wire",
    "meter": (
        "air_quality blood_glucose digital_ph distance flow gas_flow light liquid_flow moisture pet_glucose ph pin_type postage satellite_signal sound uv_light "
        "watercraft_fuel "),
    "milk": "almond oat",
    "mill": "food grain water",
    "mine": "paintball",
    "mineral": "wildlife",
    "mint": "spear",
    "mirror": "full_length hand makeup",
    "mix": (
        "baking cake coating cocktail concrete dip fruit hot_chocolate ice_cream lemonade mortar nut pancake party_snack salad snack sports_drink sprinkle stick "
        "trail vegetable "),
    "mixer": "audio cement concrete dj food hand handheld_cement handheld_power salad_dressing stand stand_cement",
    "mobile": "baby ceiling crib stroller",
    "model": "scale solar_system synthetic_tissue",
    "modem": "cable cellular satellite",
    "module": (
        "amplifier automation_control cleaning_head climate_control control electronic_drum ev_battery gps motor_driver sensor sound switch_fan treadmill_bluetooth "
        "treadmill_wifi trigger wireless_communication "),
    "mold": "candy cheese concrete craft dumpling gelatin ice ice_pop kitchen metal_casting pasta sand_castle sushi",
    "money": "play",
    "monitor": "baby",
    "mop": "steam",
    "motherboard": "laptop tablet_computer",
    "motor": "blower electric electrical induction treadmill universal wiper",
    "mount": (
        "antenna bathroom_accessory bicycle_computer bicycle_helmet bicycle_phone brush_holder ceiling engine fish_finder gps headrest kayak lamp_post lens "
        "microphone_shock monitor overhead pda phone printer projector radio satellite_radio seat sun_visor suspension_training telephone tom training transmission "
        "tv wall watercraft_motor windshield "),
    "mouse": "gaming wireless",
    "movement": "clock",
    "mower": "lawn",
    "mug": "coffee",
    "neck": "saxophone water",
    "necklace": "ellipsis pearl",
    "needle": "ball_pump circular_knitting cutting_surgical hand_sewing knitting medical replacement sewing_machine surgical",
    "negative": "photo",
    "net": (
        "aquarium_fish ball_carrying basketball boxing_ring car_window casting cricket dip fishing golf golf_practice hair hockey_goal landing pickleball "
        "platform_tennis practice roof_cargo scoop shrimp soccer_goal sock softball_hitting standard tennis tennis_rebound trunk_cargo volleyball "),
    "networking": "marine",
    "note": "sticky",
    "notebook": "pocket",
    "notion": "sewing",
    "novelty": "ice_cream",
    "number": "house paint_by",
    "oil": (
        "avocado body camping canola coconut conditioning conventional_motor cooking corn cricket_bat essential fish fragrance hair home_heating lip massage motor "
        "oil_pulling olive peanut perfume popcorn sesame sunflower synthetic_motor vegetable vehicle_motor "),
    "ointment": "antibiotic",
    "on": "eyewear_clip",
    "one": "frames_in",
    "opener": "bottle can garage_door",
    "opening": "mobile_phone",
    "organization": "craft",
    "ornament": "christmas",
    "outlet": "floor pop_up power wall",
    "oven": "pizza toaster",
    "overall": "bib",
    "pack": "12 6 climbing cold ev_battery fanny ice shell six twelve variety",
    "packaging": "cosmetic",
    "pad": (
        "balance barbell basketball_pole bed belly bicycle_brake bicycle_knee bicycle_protective bra_strap brake camping_seat climbing_crash climbing_knee column "
        "crash desk diaper_changing dog_diaper drone_landing easel eyewear_nose false_eyelash floor_cleaning futon gaming gel gel_heel grip heating hockey_shooting "
        "hockey_shoulder ink laptop_cooling leg macro maternity mattress memo mouse nursing overnight paintball paintball_knee pet_heating pet_training practice "
        "regular roller_skating rug safety_knee scrub shoulder signature_capture sleeping speaker_isolation surfing_tail thai thigh toe training training_punch "
        "volleyball_knee wall wrestling_knee "),
    "paint": "acrylic house spray wall",
    "pair": "matched",
    "palm": "sewing",
    "pan": "bed bread cake cr_pe frying grill oil pastry pizza quiche steam_table water_heater",
    "panel": (
        "acoustic blank canvas closet control decorative door ethernet_patch fence interactive_flat mesh patch privacy quarter rack security side solar switch "
        "video_patch "),
    "pant": "cargo dress golf sweat yoga",
    "paper": "binder construction copy cover craft painting parchment photographic printer rice tissue toilet transfer wall wax wrapping",
    "park": "water",
    "part": (
        "aircraft arrow audio_replacement bassoon bassoon_small bicycle bicycle_brake bicycle_fork bicycle_headset bicycle_helmet bicycle_hub bicycle_pump "
        "bicycle_small bicycle_trailer bicycle_wheel body boxing_ring camera chair_replacement clarinet clarinet_small clock closet desk dishwasher distributor "
        "e_scooters eyewear_replacement fin flute flute_small foosball_table golf_club gps_replacement hammock headphone_replacement heavy_machinery hockey_stick "
        "horse_clipper joystick kick_scooter laptop massage_chair motor_vehicle motorcycle_helmet mouse_replacement oboe oboe_small recorder repair replacement "
        "roller_ski saxophone saxophone_small shower sight skateboard skateboard_small ski_binding snowboard_binding speaker suspension tablet_computer television "
        "tent_pole tractor trainer_replacement treadmill_replacement valve vehicle wakeboard watch watercraft watercraft_engine watercraft_exhaust "
        "watercraft_steering wheelbarrow wing yo_yo "),
    "partition": "wire",
    "partner": "golf_putting",
    "paste": "bean cooking sugar tomato",
    "patch": "acne activity_monitor clothing ear fabric military sleep",
    "pattern": "accessory_sewing clothing_sewing digital_sewing knitting sewing",
    "pc": "gaming",
    "pe": "cr",
    "permanent": "hair",
    "pick": "bar_ice cocktail dental_floss ear finger guitar jazz nut thumb",
    "pickup": "acoustic_guitar electric_guitar",
    "piece": "childrens_one furniture_set maternity_one one television_set wetsuit",
    "pillow": "body neck throw travel",
    "pin": "award bobby bowling hair landscape_fabric roller safety shelf straight t",
    "pipe": "drain hand musical plumbing reed supply water",
    "pit": "ball fire high_jump pole_vault",
    "plan": "digital_meal field_training",
    "plane": "bench block remote_control router",
    "plant": "fake house",
    "plate": "hot paper",
    "platform": "hunting_blind loading work",
    "player": "audio cassette dj_cd foosball_table handheld home_media portable_cassette portable_cd portable_dvd record under_dash v vcr_combo video",
    "playing": "role",
    "plug": "artificial_fishing dust ear glow oil_drain spark",
    "pocket": "stage_floor",
    "pod": "balance coffee office paintball",
    "point": "field wireless_access",
    "pointer": "laser",
    "pole": "boxing_ring canopy dance fishing hiking house iv ski tent",
    "polish": "instrument nail pet_nail shoe string_instrument watercraft",
    "polo": "golf",
    "pool": "above_ground swimming",
    "pop": "ice",
    "port": "charging desk",
    "post": "end fence line mailbox rugby screw shelf volleyball",
    "poster": "four",
    "pot": "camping clay_cooking coffee crock flower hose instant plant stock",
    "potatoe": "sweet",
    "powder": "baking body charcoal cocoa face glitter hair protein root_concealer",
    "power": "motor_vehicle",
    "preparation": "fruit_mix spice_mix",
    "present": "christmas",
    "press": "bow cookie drill french garlic grill steam",
    "privacy": "desk",
    "probe": "fiber_optic replacement voltage",
    "processing": "game",
    "processor": "computer digital_sound effects food signal video",
    "product": "dairy floor_cleaning household_cleaning household_paper paper vegetarian",
    "program": "event",
    "protection": "bicycle_frame shooting_eye shooting_hearing",
    "protector": "screen surge",
    "prototype": "sports",
    "pull": "boot",
    "pump": (
        "ball bicycle bicycle_shock breast drain drum electric_bicycle electric_breast floor_bicycle fountain fuel hardware heat home_appliance insulin "
        "irrigation_system manual_breast mini_bicycle oil pond pool pool_cover sleeping_pad steering transfer utility water water_filter watercraft_fuel well "),
    "punch": "center fruit hole pin",
    "purifier": "air",
    "put": "field_shot shot",
    "rack": (
        "air_fryer ball_storage barbell_storage bicycle_front bicycle_rear boat_storage bowling_ball clothing_display coat computer cooling cup dish dishwasher dj "
        "dumbbell glass half_power hat hockey_stick kettlebell kitchen_utensil log luggage magazine outdoor_grill pot power rear scooter shoe snowboard "
        "snowboard_storage steering storage test_tube thread toaster towel umbrella vehicle_bicycle vehicle_boat vehicle_cargo watercraft_storage wine "),
    "racket": "tennis",
    "radar": "marine speed",
    "radio": "amateur cb clock communication emergency fm internet marine satellite two_way weather",
    "rail": "baby_safety bed bed_safety fuel rack_mount shelf speed track_lighting treadmill",
    "rangefinder": "golf",
    "razor": "electric",
    "reader": "e_book electronic_card memory_card",
    "receiver": "cable_tv marine_ais satellite video wireless wireless_mouse",
    "record": "vinyl",
    "recorder": "alto bass digital_video field great_bass network_video vhs_combo voice",
    "recreation": "outdoor",
    "reed": "bassoon clarinet filed handmade machine_made oboe saxophone",
    "reel": "badge electric_fishing fishing fly_fishing hose ice_fishing pool_cover",
    "register": "cash toy_cash",
    "relay": "specialty",
    "release": "quick",
    "relief": "allergy anxiety pain",
    "reliever": "pain",
    "remedy": "flower_essence",
    "remote": "game garage_door",
    "removal": "hair snow",
    "remover": "stain",
    "repair": "golf_club jewelry tent vehicle vehicle_tire",
    "rest": "arrow iron mouse_wrist shooting tripod_shooting",
    "rim": "automotive basketball bicycle_wheel motor_vehicle motorcycle",
    "ring": "ear engagement nose pilates promise toe wedding",
    "road": "off",
    "robot": "remote_control",
    "rock": "aquarium",
    "rocket": "high_power model multi_stage single_stage water",
    "rod": (
        "closet crab_fishing curtain drain extension fishing flute_cleaning fly_fishing foosball_table ice_fishing pole_fishing pull screw_fishing shower "
        "steering_tie surf_fishing threaded window "),
    "roll": "brush canvas chain cinnamon egg jewelry plastic_canvas swiss",
    "roller": "ab foam hot_dog lawn massage mini paint printer push_lawn skin_care standard texture treadmill",
    "root": "celery ginger horseradish lotus parsley",
    "rope": "battle boxing_ring climbing cricket_boundary hockey_jump jump light marine throw training wakeboard water_ski",
    "rug": "area throw",
    "run": "dog",
    "runner": "floor_protection table",
    "safe": "data floor portable security toy wall",
    "safety": "baby gas kayak vehicle",
    "sail": "kayak shade",
    "salt": "bath epsom",
    "sample": "perfume",
    "sanitizer": "hand",
    "sauce": "apple bbq hot pasta soy tomato",
    "saver": "clarinet_pad saxophone_pad tennis_ball",
    "saw": "arrow back band camping chain circular cut_off hand handheld_circular hole panel scroll see table tile",
    "scale": "body_fat body_weight bow coffee digital kitchen measuring mechanical",
    "scanner": "book check drum film id_card overhead_book photo portable radio vehicle_diagnostic",
    "scoop": "coffee cookie cotton_candy ice ice_cream ice_maker pet_food popcorn",
    "screen": "acoustic camera_replacement fireplace insect laptop_replacement mobile_phone privacy projection tablet_computer window",
    "sculpture": "garden",
    "seal": "door envelope window",
    "seat": (
        "bath bicycle_child bidet booster canoe car convertible_car exercise_bike front gardening hook_on infant_car kayak lawn_mower raised_toilet rear shower "
        "stadium swim toddler_car toilet tractor window "),
    "seating": "motor_vehicle outdoor",
    "security": "home network",
    "seed": "bird ear",
    "sensor": (
        "camera_image coolant_temperature fuel_level glass_break knock light marine motion motor_vehicle oil_pressure oxygen parking pressure rain security_system "
        "speed stud temperature treadmill_speed window "),
    "serum": "face hair",
    "server": "cake coffee computer dip print video",
    "service": "food",
    "set": (
        "animal_care attachment baby baby_gift bakeware bakeware_combo bathroom_accessory bathroom_furniture bathroom_vanity bedding bedroom_furniture "
        "bedroom_vanity bicycle_brake bicycle_wheel bingo blackjack body_gift bowling camera_accessory camping_cookware camping_utensil chair coffee "
        "computer_accessory conditioner cookware cosmetic costume craps cricket_equipment croquet dental_tool dice dining dining_furniture dinnerware discovery "
        "dj_studio drum drum_grater equipment exploration flatware free_weight furniture general_purpose gift golf_accessory golf_club golf_iron hand_tool holder "
        "iron jewelry karaoke kitchen_linens kitchen_utensil knife kurta lawn_bowling lingerie loungewear lunch_box marble_track marker mechanic_tool mouse "
        "office_furniture outdoor_furniture outfit paddle_ball paint patio pencil pickleball play_dough play_money pub_table sand_toy scrub seasonal_village shaker "
        "socket stamp_pad suit suitcase_travel swing tea tie toddler_furniture tool toothbrush track train weighted_vest "),
    "shade": "lamp sun",
    "shadow": "cream_eye eye glitter_eye",
    "shaft": "arrow drive golf_club hockey_stick",
    "shape": "craft craft_wood full_body plastic_canvas",
    "sheet": "baking bassinet bed cookie craft_wood crib dress dryer face fitted flat food_dehydrator plastic_canvas scanner_calibration slide stamp",
    "shelf": "cubicle pantry",
    "shell": "hockey_pant taco",
    "shelter": "ice_fishing storm",
    "shield": "breast face heat microphone_isolation o rugby_tackle strike",
    "shirt": "dress golf polo t tee",
    "shock": "bicycle_rear",
    "shoe": "dress golf gym running tennis",
    "short": "golf",
    "shot": "fishing_drop fishing_split",
    "shower": "mixer portable power",
    "side": "potato",
    "sign": (
        "address business_hour closed digital electric exit facility_identification led neon novelty parking policy sale security traffic warning yard "),
    "signal": "turn",
    "silk": "printable",
    "sim": "mobile_phone",
    "simulator": "golf",
    "single": "essential_oil",
    "sink": "bathroom double drop_in heat portable utility vessel",
    "skating": "figure roller",
    "skiing": "water",
    "skillet": "cast_iron",
    "skin": "dj game_controller headphone laptop mobile_phone mouse replacement snowboard_climbing tofu",
    "sleeve": "bottle cable card cup drink fishing_rod laptop long memory monitor photo_storage record umbrella wrestling_leg",
    "slide": "guitar pool_water",
    "slip": "pottery womens_underwear",
    "slot": "mail",
    "smoke": "combination",
    "snake": "stage",
    "snap": "fishing",
    "soap": "car_wash dish hand",
    "socket": "tool",
    "soda": "baking club",
    "softener": "fabric",
    "soil": "potting",
    "solution": "anti_fog brush_cleaning bubble_blowing car_wash cleaning contact contact_lens eye_irrigation eye_wash jewelry_cleaning steam_inhaler",
    "spa": "in_ground swim",
    "speaker": "bluetooth",
    "spear": "fishing pole",
    "spoke": "bicycle",
    "sport": "water winter",
    "spray": (
        "anti_static body breath bug cold dental disinfectant electrical_freeze grip hair horse_coat maintenance makeup_finishing pet_training root_concealer sleep "),
    "spring": "bicycle_shock box compression extension hammock joystick leaf",
    "square": "framing pocket speed try",
    "stack": "water_heater",
    "staff": "bo",
    "stake": "canopy plant tent",
    "stamp": "address date decorative office passport pasta postage seal signature single vintage",
    "stand": (
        "aquarium ball_display band_saw banner bassoon bicycle bicycle_floor bicycle_repair book boom box_frame brass_instrument business_card c cabinet cake "
        "charging christmas_tree climbing_tree column computer_monitor computer_tower cradle desktop_microphone dj double_tank drill exercise_bike game_controller "
        "gravy_boat guitar hanging_chair headphone hunting_dog jewelry ladder_tree laptop light microphone mobile_phone music musical_keyboard pet_bowl phone pipe "
        "plant printer projection_screen punch_bowl saw speaker studio table_saw tool training treadmill_laptop tree tripod_tree tv tv_replacement umbrella vehicle "
        "watch_display water_cooler water_heater x_style z_style "),
    "starter": "camping_fire compost fire motor vehicle_jump",
    "station": "charging cocktail eye_wash power total wash",
    "stay": "collar",
    "stem": "bicycle",
    "step": "anti_slip balance boxing_ring cat dock first pet pool",
    "stick": (
        "arcade beverage climbing coaching cotton_candy craft_wood devil dressing drum field_hockey food golf_alignment hockey lacrosse massage meat selfie sesame "
        "shooting streaming throwing walking "),
    "stock": "sheet",
    "stone": "acrylic aquarium_air disc_air garden glass loose massage memorial natural pizza sauna standard_air tube_air wall_air",
    "stool": "bar",
    "stop": "door",
    "storage": "closet equipment food garden_hose industrial photo slide tool vehicle",
    "straightener": "hair",
    "strap": (
        "bag bassoon belt bicycle_toe bill bra brass_instrument camera camping_accessory chest clarinet eyewear foam_roller goggle golf_bag guitar hammock hand "
        "life_jacket luggage neck oboe paintball_goggle pull quick_release safety saxophone shoulder ski_binding snowboard_goggle spur suspension tie tie_down "
        "total_body wrist yoga_mat "),
    "strike": "deadbolt door",
    "string": "acoustic_guitar bass_guitar bow classical_guitar electric_guitar g guitar putting spray tennis_racket",
    "strip": "bicycle_rim channel power test v",
    "structure": "outdoor",
    "stud": "button replacement",
    "stuffer": "stocking",
    "sugar": "brown cotton_candy floss icing",
    "suit": "bathing",
    "suite": "bathroom",
    "supply": (
        "aquarium_cleaning aquatic binding bird cake_decorating cat cleaning computer_power dog electrical eye_wash general_office hospitality hotel household "
        "household_cleaning laboratory laundry maintenance medical memorial_ceremony office packaging party pet photo_mounting power presentation school shipping "
        "small_animal stable surgical switch_power veterinary wedding_ceremony well "),
    "support": "arch bath bowling_wrist hand immune plant pot racing_neck shoulder sofa",
    "supporter": "athletic",
    "surround": "shower",
    "susan": "cabinet_lazy lazy",
    "swab": "cotton",
    "swatter": "fly",
    "swift": "yarn",
    "swing": "baby hammock_therapeutic platform_therapeutic play therapeutic tube_therapeutic",
    "switch": (
        "brake_light component_video electrical keyboard light limit managed modular pressure rca single_pole smart specialty_electrical three_way timer "),
    "syrup": "cough maple",
    "system": (
        "alert automotive_alarm basketball_return battery_management central_vacuum diaper_disposal distribution dj electrical field_stopwatch gate gps_navigation "
        "home_alarm home_theater in_dash irrigation karaoke livestock_monitoring locking medical_alarm mesh mesh_wifi milk network_storage public_address rack "
        "smart_farming stereo tower travel video_conferencing watercraft_fuel windshield_wiper wiper "),
    "t": "p",
    "tab": "finger folder",
    "table": (
        "accent activity air_hockey bar camping card changing chess coffee conference_room console dining dining_room dressing end examination fire_pit folding "
        "foosball game interactive_kids kids kitchen manual_examination massage multi_game outdoor outdoor_foosball picnic ping_pong pool powered_examination router "
        "sand side sofa steam surgical water "),
    "tackle": "fishing",
    "tag": "gift luggage medical_alert medical_identification pet_id shipping",
    "talkie": "walkie",
    "tank": (
        "developing diving expansion fish fuel fuel_transfer gravity_fed hot_water oxygen paintball_air pressure_assisted propane remote_control storage toilet "
        "watercraft_fuel "),
    "tap": "straight_flute",
    "tape": (
        "athletic blank_vhs body breast_lift build caution climbing correction corsage cricket_bat decorative duct electrical field_marking floral foam hardware "
        "hockey_stick invisible label landscape_fabric marking measuring medical mouse_grip mouth office packing pet_medical scotch seed skateboard_grip "
        "squash_protective stem tennis_racket transparent tuning "),
    "target": "basketball_passing basketball_rim foam hockey_shooting shooting soccer_goal volleyball_serving wrestling_practice",
    "tattoo": "temporary",
    "tea": "green ice iced sweet",
    "tee": "golf graphic",
    "tenni": "beach paddle",
    "terminal": "battery credit_card pos ring spade wire",
    "test": "drug flu hiv medical pregnancy",
    "testing": "vision",
    "theater": "puppet",
    "therapy": "cold hand horse",
    "thread": "sewing upholstery",
    "throw": "sofa",
    "ticket": "event",
    "tie": "bow hair",
    "tile": "ceiling foam synthetic_ice wall",
    "timer": "analog baby_care cooking digital game lighting sauna shot water",
    "tin": "muffin popcorn_gift",
    "tip": "chisel eyewear_temple felt headphone hiking_pole nail replacement_charger",
    "tom": "concert_tom electronic_tom tom",
    "tool": (
        "bead bicycle bicycle_chain bicycle_multi brick cable_hand calibration camping candle_making coating_removal color_mixing cosmetic craft_scoring dental "
        "electrical_testing emergency exercise fireplace first_aid garden gardening grout_cleaning hair_extension ice_climbing incense_making jewelry_cleaning "
        "kitchen logging magnetic_pickup maintenance makeup manual_massage marking measuring mixing modeling multi_pull nail paint perfume_making pet_nail pickup "
        "power removal routing skateboard skin_care snow_study snowboard_tuning specialty tire_changing toy training watch wood_burning yarn "),
    "top": (
        "activewear base_layer battle childrens clothing corset costume crop gazebo loungewear maternity nursing_tank school_uniform scrub spray surf swimwear table "
        "tank vehicle_soft wetsuit "),
    "topper": "mattress",
    "tot": "tater",
    "towel": "bath beach dish golf paper",
    "tower": "beer_tap learning power",
    "toy": "cat dog",
    "track": "curtain",
    "tracker": "bluetooth vehicle_gps",
    "tractor": "compact garden high_crop lawn row_crop sub_compact track utility",
    "trailer": "bicycle bicycle_cargo boat cargo child_bicycle livestock motor_vehicle pet_bicycle travel",
    "train": "freight model passenger toy",
    "training": "bowling",
    "transfer": "printable",
    "transmission": "motor_vehicle",
    "transport": "baby",
    "trap": "animal bass body_grip crab electric fishing live lobster mouse pest_control plumbing plunger scissor snap",
    "tray": (
        "baking bracelet cable changing cord_storage decorative flatware food_dehydrator garden_pot high_chair ice_cube jewelry keyboard litter necklace paint paper "
        "print ring seed serving utensil wheelbarrow "),
    "treat": "dog",
    "treatment": "acne acne_spot anti_fog aquarium_water bacterial hair hair_loss nail patch shoe snowboard_skin spot water window",
    "tree": "artificial boot cat christmas fruit hall mug shoe weight_plate",
    "triangle": "musical",
    "trim": "bulletin_board lace toilet",
    "trimmer": "beard",
    "truck": "classic convertible_hand dump electric fire hand hybrid lift monster police racing skateboard toy",
    "tub": "bath beverage bus hot portable_hot",
    "tube": "bicycle e_scooter float leaf_blower milk oil_pickup resistance snow test vacuum wheelbarrow",
    "tuner": "antenna electronic satellite_radio snowboard_edge",
    "tv": "smart",
    "umbrella": "beach golf",
    "unit": (
        "digital_zoom fuel_sending laundry_combo manual_zoom marine_radar microphone optical_zoom power_control power_distribution sectional_sofa speaker window "),
    "up": "button cover push tattoo_cover",
    "vac": "shop",
    "vacuum": "robot",
    "valuable": "golf",
    "valve": "ball bicycle_tire check garden_hose gate globe plumbing pressure_relief sleeping_pad sprinkler wing",
    "van": "classic electric hybrid police",
    "vehicle": (
        "all_terrain classic commercial construction electric_riding emergency hybrid military motor motor_sports non_electric play police recreational utility "),
    "voice": "portable",
    "volume": "speaker",
    "walk": "dog",
    "walker": "baby knee",
    "wall": "back gazebo_side shower side squash_practice",
    "wash": "body eye face wax",
    "washer": "pressure",
    "waste": "plumbing",
    "watch": "apple smart",
    "water": "bottled coconut enhanced flat_mineral flavored sparkling spring tonic",
    "wax": "car coconut gel hard hockey_stick palm raw_candle shoe skateboard snowboard snowboard_glide snowboard_grip strip surfboard vehicle",
    "wear": "childrens_protective",
    "wedge": "exercise gap golf hammer_handle lob pitching sand tool_handle",
    "wheel": (
        "ab bicycle bicycle_front bicycle_rear bicycle_training craft_scoring dough drive e_scooter game_racing lawn_mower log_rack measuring roulette skateboard "
        "steering tractor walker waste_container watercraft_steering wheelbarrow wind yoga "),
    "white": "egg",
    "window": "bay double_hung picture",
    "wine": "red white",
    "wipe": "baby",
    "wire": "blocking craft electrical fishing flexible_blocking floral french jump lace_blocking memory soft_flex straight_blocking tiger_tail utility",
    "wiring": "trailer",
    "worm": "live soft_plastic",
    "wrap": "arrow battery beeswax bubble food gift hair horse_leg leg nail plastic saran vehicle",
    "wrapping": "gift",
    "wrench": "allen",
    "yard": "play",
    "yo": "yo",
}
PHRASES = {f"{front.replace('_', ' ')} {last}" for last, fronts in _PHRASES.items() for front in fronts.split()}
# Everyday words. One of these on its own is never taken for a misheard name: "release" isn't Chili's.
EVERYDAY = set("""
terrain aerial bicycling elevation topography
aaron abbey abbreviations abc ability able about above abraham abs absolute absolutely abstract abuse academic accelerate acceleration accent accept acceptable acceptance
accepted accepts access accessibility accessible accident accidents accommodate accommodation accommodations accord according accordingly account accounting accounts
accuracy accurate accurately achieve acid acquire acronym across act acting action actions activate active activities activity actor actors actress acts actual actually
acute adam adama adams add addams added adding addison addition additional address addressed addresses adds adele adequate adjacent adjective adjectives adjust adjustment
admin administration administrative admission adoption ads adult adults advance advanced advantage adventure adventurous adverb adverbs advertise advertisement
advertising advice advise advisor advisory affairs affect affiliate affiliates afford affordable afraid africa african after afternoon afterwards again against age aged
agencies agency agenda agent agents ages aggregate aggressive ago agree agreed agreement agrees ahead ahh aid aids aim aint air airline airlines airplane airport airports
aisle ala alabama alameda alan alarm alarms alaska albania albany albert album albums albuquerque alcohol alcoholic ale alert alerts alex alexa alexander alexanders
alfred alfredo algebraic algorithm alias alice alien aligned alignment alike alinea alita alive all allan allen allergic allergy alley alliance allison alliteration allow
allowance allowed allows allright allston almond almost aloha alone along alpha alphabet alphabetic alphabetical alphabetically alphabets alphanumeric alpine already
alright alrighty also alter alternate alternative alternatives although altima altogether always amanda amarillo amateur amazing ambassador amber ambiance ambience
ambient amd amended amenities america american americana americano americans amex among amongst amount amounts amy ana anagram anagrams anaheim analogy analysis analyst
analyze anchor anchovies anchovy and anderson andrea andreas andrew andrews android andy angel angela angeles angelina angels anger angie angle angled angles angry animal
animals animate animated animation ann anna anne annex annie anniversary annotated announcements annoying annual annuity anonymous another answer answered answering
answers ant antecedent antenna anthony anthonys anti antonio antonym antonyms anxiety any anybody anymore anyone anything anytime anyway anyways anywhere aol apache apart
apartment apartments api apollo apologies apologize app apparently appeal appeals appear appearance appeared appearing appears appetizer appetizers apple apples
applicable applicant application applications applied applies apply applying appoint appointed appointment appointments appreciate appreciated approach appropriate
appropriately approval approve approved approx approximate approximately apps appt april aqua aquaman aquarium arabic arbitrary arbor arc arcade arcadia arcata arch
architecture archive archives arclight arctic arden are area areas arena arent argument arguments arise arithmetic arizona arkansas arlington arm arms army arnold around
arrange arranged arrangement arrangements arranging array arrays arrested arrival arrive arrived arrives arriving arrow arrowhead art arthur artichoke artichokes article
articles artificial artist artistic artists arts arugula asada asap ascending ascii ash ashley asia asian aside ask asked asking asks aspect aspects aspen assemble
assembling assembly assess assessment assets assign assigned assignment assist assistance assistant assisting associate associated associates association assume assumed
assuming assumptions assure asterisks ate athens athletes athletic atlanta atlantic atlas atm atmosphere atom atomic attached attachment attack attacks attempt attend
attendance attending attention attire attitude attorney attractions attribute attributes auburn auction auctions audience audiobook audit aug august aunt aurora aus
austin australia australian authentic author authority authors auto automated automatic automatically automation automobile automotive availability available avatar ave
avengers aventura avenue average avocado avoid award awards aware away awesome awful awhile aww axis axle azul babe baby babysitter bachelor back backed backend
background backup backward backwards bacon bad badly bag bagel bags bailey bake baked baker bakersfield bakery baking baklava balance balanced balcony ball ballet balloon
ballpark balls baltimore ban banana bananas band bands bang bangkok bangor bank banking banks banned banner baptist bar barbara barbecue barbeque barcelona barely barista
barn barre barrel barrington barry bars barton base baseball based bases basic basically basil basin basis basket basketball bass bat batch bath bathroom bathrooms batman
baton battery battle battlefield bay bbc bbq beach beacon beam bean beans bear bears beast beat beatles beats beaujolais beaumont beautiful beauty beaver became because
beck becky become becomes bed bedford bedroom bee beef been beer beers before beforehand began begin beginning begins behavior behaviour behind beholden beijing being
belarus believe bell bella belle belleville bellevue bells belly belong belongs below belt ben bench bend beneath benefit benefits benjamin bennett bento benz beppo
berkeley berlin berns berry besides best bet beta beth better betty between beverage beverages beverly beyond bianco bias biased bible bids bieber big bigger biggest bike
bill billing billion bills billy binary binding bingo bio biography birchwood bird birdie birds birmingham birth birthday birthdays biryani bishop bistro bit bite bites
bits bizrate black blade blanding blank blanks blast blaze blend blended blessed blind block blocks blog blogger bloggers blogs blond blonde blondies blood bloomington
blow blt blue blueberry blues bluetooth blvd bmw board boards boardwalk boat bob bobby bobs body bogey bohemian boil boise bold bolded bolivia bomb bombay bombshell bond
bonds bone boneless bones bonus book booked booking books bookstore boolean boost booster boot booth booths boots booze border borders bored boring born bosses boston
both bother bottle bottles bottom bought boulder boulevard bound bourbon bout bow bowie bowl bowling bowls box boxes boy boyfriend boys brackets brad bradley brain brake
brakes braking branch brand brando brandon brands brandymore brass brasserie brazil brazilian brea bread breads breadsticks break breakdown breakfast breaking breaks
breast breath breeding breeds brew brewed brewery brewing brian brick bridal bridge bridgeport bridges brief briefing briefly bright brighten brighter brightness brighton
brilliant bring bringing brings brisbane brisket bristol british britney broad broadcast broadway broccoli broderick broke broken broker brokerage broly bronx bronze
brook brooklyn brooks bros brother brothers brought brown brownie brownies browns browse browser bruce brul brulee brunch brunswick brush bryan bryant bubble buca buck
buckhorn bucks buddy buffalo buffer buffet buffets bug bugs build building buildings built bull bullet bum bumblebee bummer bumper bun bunch bunker burbank bureau burger
burgers burma burn burning burrito burritos burton bus buses bush business businesses busy but butter butterfly button buttons butts buy buyer buying buys buzz bye byob
bytes cab cabin cable cad caesar caesars caf cafe cafeteria caff caffe caffeine cage cajun cake cakes cal calabasas calculate calculated calculation calculator calendar
cali california call called calling calm calorie calories cambridge came camel camera cameras cameron camino camp campaign campbell campus camry can canada canadian canal
cancel cancellation cancelled cancer candidate candidates candle candles candy cane cannolis cannot cans cant canton canvas canyon cap capacity capital capitalization
capitalize capitalized capitals capitol cappuccino cappucino caps captain caption captions capture captures car caramel caravan carbon card cards care career careers
careful carefully carey caribbean carl carlos carmel carmike carmines carne carnival carnivore carol carolina carpet carrie carried carrier carries carrots carry carrying
carryout cars carson cart carter cartesian cartoon casa case cases caseys cash casino casinos caspian cast casting castle castleton castro casual cat catalog catch
catching categories categorize category catering catherine cats cattle caught cause caused causes causing cbs ceasars cedar ceiling celebrate celebrating celebration
celebrities celebrity cell cellphone cells celsius cemetery cent center centers centimeters central centre cents century cerritos certain certainly certificate certified
cgi chad chai chain chains chair chairs challenge chamber chambers champagne champaign championship chan chance chances change changed changes changing changs channel
channels chao chapel chapter char character characteristic characteristics characters charge charged charger charges charity charles charleston charlie charlotte chart
charter charts chat cheap cheaper cheapest check checked checking checkout checks checkup cheddar cheer cheers cheese cheeseburger cheeseburgers cheesecake cheeses
cheesesteak cheesy chef chefs chelsea chemical chemistry chen cheque cherokee cherry chess chester chestnut chet chevy cheyenne chez chi chicago chick chicken chico chief
child childhood children childrens childs chile chili chill chilli china chinatown chinese chino chip chips chocolate choice choices choose choosing chop chophouse
chopped chops chorizo chorus chose chosen chow chowder chris christian christine christmas christopher chronological chronologically chuck church ciao cigarette
cincinnati cindy cinema cinemas cinnamon cipher circle circuit circumstances cited cities citizen citizens citrus city civic civil claim claims clam clams claremont
clarify clarity clark clarksville class classes classic classical classics classification classified classifieds classify classifying classy clauses clay clean cleaner
cleaners cleaning clear cleared clearing clearly clerk cleveland click clicking client clients cliff clifton climate clinic clinical clinton clip clips clock clockwise
close closed closely closer closes closest closet closing cloth clothes clothing cloud cloudy clown club clubs clue clues clunking cluster clutch cnn coal coast coastal
coat coated cobalt cobb coca cocktail cocktails coconut coconutmilk code codes coding coffe coffee coffees coherent coin coins coke cokes cola cold cole coleman coleslaw
colin collapse colleagues collect collection college collins colombia colonial color colorado colored colors colour colours columbus column columns com combination
combinations combine combined combines combining combo comcast come comedies comedy comes comfort comfortable comic comics coming comma command commander commands commas
comment comments commerce commercial commission commit committed committee common commonly commons commonsense commonwealth communication communications communities
community commute compact companies companion company companys comparable compare compared comparison compatible competition competitive compile complain complaint
complaints complement complementary complete completed completely completes completing completion complex compliance complicated component components compose composed
composer composition compound compounds comprehensive compress compressed compute computer computers computing con concatenate concatenating concatenation concept
concepts concern concerned concerning concert concerts concise conclude conclusion concord condition conditioner conditioning conditions condo conduct conducting
conference confidence configuration confirm confirmation confirmed confirming conflict confused confusion congress conjunction connect connected connecticut connecting
connection connections connectors conroe cons consecutive consecutively consequence consequences consider consideration considered considering consist consistently
consisting consists console constant constantly constraints construct constructed construction consulting consumer contact contacted contacts contain contained container
containing contains contemporary content contents context contextually contiguous continent continental continuation continue continued continues continuous contract
contracts contradict contradictory contradicts contrast contribute contributed control controlled controls convenience convenient convention conversation conversations
conversion convert converted converter converting converts convey conveyed conveys cook cooked cookie cookies cooking cool coolant cooler cooling cooper coordinate
coordinates copied copies copper copy copyright coral cord cordusio core corn cornell corner corners corolla corporate corporation corps correct corrected correction
corrections correctly correlation corresponding corresponds corvette cosine cosmetic cost costa costs cottage could couldnt council count countdown counter counting
countries country counts county couple couples coupon coupons course courses court courtesy cousin cove cover coverage covered covers covina cow cowboy coworker coworkers
coyotes cozy crab crack cracked cracker crackers craft craig crap crash craving crazy cream creamy create created creates creating creation creative creativity credit
credits creed creek creeks creepy creme creole crepes crest cricket crime crimes criminal crisp crispy criteria criterion critic critical critics croissant crop cross
crossing crossroads crowd crowded crown cruise crunchy crush crust crusts crusty cruz cruze crv cry crystal cst cube cucamonga cuisine cuisines cultural culture culver
cup cups curious currencies currency current currently curry curtis custom customer customers customize customized cut cute cuts cutting cuz cycle cylinder cynthia dab
dad daddy daily dairy dakota dale dallas dam damage damaged damn damon dan dance dancing dang dangerous daniel daniels danish danny dans dare dark darn darwin dash
dashboard data database dataset date dates dating daughter daughters dave david davidson davis dawn day days dayton dbox dead deadline deal dealer dealership deals dean
dear death debate debating debit debt debug debut decade decaf decatur december decent decide decided deciding decimal decision decisions deck declaration declarative
decline decode decor decrease decreased decreasing dedicated deep deeper deer def default defeat defence defense define defined defines definitely definition definitions
degree degrees del delaware delay delayed delays delete deleted delhi deli delicatessen delicious delight delimiter deliver delivered delivering delivers delivery delta
deluxe demand den denial denmark dennis density dental dentist denver depart department departments departure depend dependent depending depends deploy deposit depth
deputy derek derivative des descending describe described describes describing description descriptions desert deserve design designated designed designer designs desire
desired desk desktop desperate despite dessert desserts destination destinations destiny detail detailed details detect detected detective determination determine
determined determines determining detroit develop developed developer developing development deviation device devices devil devon dew dfw diabetes diagnose diagnosis
diagnostic dial dialog dialogue diamond diana diane dick dictionary did didnt die died diedre diego dies diet dietary differ difference differences different difficult
difficulty digit digital digits dim dimensional dimensions din dine diner diners dining dinner dip dipping direct directed direction directions directly director
directors directory dirt dirty disable disabled disagree disappointing disaster disc disclaimer disco disconnected discount discounted discounts discover discovered
discuss discussed discusses discussing discussion discussions disease diseases disguise dishes disk disney disneyland display displayed displays distance distinct
distribution district disturbed dive diverse divide divided dividend divine divisible division divisor divisors divorce dna doable dock doctor doctors document
documentaries documentary documentation documents doe does doesn doesnt dog dogs doing doke dokie dolby dolce dolittle doll dollar dollars domain domains domestic
dominant dominoes don donald donation donations done donna dont donuts doolittle door doors doppio dos dose dot double doubt dough douglas down downey download downloaded
downloading downloads downstairs downton downtown dozen draft drafthouse drag dragon dragons drainage drama drats draw drawing drawn dream dress dressed dressing dried
drink drinking drinks drip drive driven driver drivers drives driveway driving drizzle drop dropoff dropped dropping drops drove drug drugs drunk drunken dry dubai dublin
duck dude due dumbo dump dumplings duncan duo duplicate duplicates durango duration durham during dust dutch duty dying dylan each eagle ear earl earlier earliest early
earn earnings ears earth earthquake ease easier easiest easily east easter eastern easton easy eat eaten eatery eating ebooks echo eclipse economic economical economics
economy eddie eden edge edinburgh edit edited edition editor editorial edmond education educational edward edwards effect effective effects efficient efficiently effort
efforts egg eggnog eggplant eggs egypt egyptian eight eighteen eighth eighty either elantra elder elderly election elections electric electrical electricity electronic
electronics elegant element elements elephant eleven eligible elizabeth ella ellen ellis elm else elsewhere elton elvis email emailed emails embassy emerald emergency
emily eminem emissions emma emoji emotion emotional emotions emphasis empire employed employee employees employment empty enable enabled enchilada enchiladas enclosed
encoded encoding encounter encrypted end ended endgame ending ends enemies energy engage engaged engagement engine engineering england englewood english enhance enhanced
enjoy enjoyed enjoying enlarge enough ensure entails enter entertain entertaining entertainment entire entirely entities entitled entity entr entrance entree entrees
entries entry environment environmental epic episode episodes equal equally equals equation equations equipment equity equivalent erase eric erica eriks errands error
errors escape especially espresso essay essence essential essex est established establishment estate estates estimate estimated estimates estimation eta etc ethical
ethiopian ethnic euclidean eugene eureka euro europe european euros evaluate evaluation evans evanston eve even evening evenly event events eventually ever everest every
everybody everyday everyone everything everytime everywhere evidence evil exact exactly exam examine example examples exceed excel excellent except exception excerpt
exchange excited exciting exclamation exclamatory excluding exclusive excuse execute executed executive exercise exercises exhausted exhibition exhibitions exist existing
exists exit exotic expanding expansion expect expectations expected expecting expense expenses expensive experience experiences experiment experimental expert experts
expiration expires explain explains explanation explore explorer exposure expressed expresses expression expressions extended extension extensions extensive exterior
external extra extract extracting extraordinary extras extreme extremely eye eyes fabulous face facebook faces facial facilities facility facing fact factor factorial
factors factory facts factual factually faculty fahrenheit fail failed failure fair fairfax fairfield fairly fairview fairway fairy faith fajitas fake fall fallen falling
falls false fame familiar families family famous fan fancier fancy fans fantastic fantasy far fare fares fargo farm farmers farms fashion fashioned fast faster fastest
fat fate father fats fault favor favorite favorites favourite favourites fayetteville fear feature featured features featuring feb february fed federal fee feed feedback
feeding feeds feel feeling feelings feels fees feet fell fellow felt female fence fenway ferrari ferry festival festivals feta fetch fettuccine few fewer fewest fibonacci
fiction fictional fiduciary field fields fiesta fifteen fifteenth fifth fifty fight fighting figure figured figures fiji fil file filed files filipino fill filled filling
film films filter filters fin final finalize finally finance finances financial find finder finding findings finds fine finger fingers finish finished finishing fire
fired firefly fireplace firestone firm first fish fisheries fishermans fishing fist fit fitness fits fitting five fix fixed fixing flag flash flashing flat flavor
flavored flavoring flavors flexible flick flight flights flint flip float floating flood floor florence florentine florida flow flower flowers floyd fluid fly flying foam
focus focused fog fogo folder folk folks follow followed following follows folsom font food foods foot football foothill for force forced forces forecast foreign forest
forever forget forgot forgotten fork form formal format formats formatted formed former forms formula fort forth fortune forty forum forums forward forwards foster found
foundation founder fountain four fourteen fourteenth fourth fox fraction fractions fragment fragments frame framework fran france franchise francis francisco frank
frankfort frankies franklin franks frap frappachino frappacino frappe frappuccino frappucino fraud fred frederick free freedom freeway freezing french frequency frequent
frequently fresh freshly fresno friday fridays fried friend friendly friends fries friscos fro frog from front frontend frontier frozen fruit fruits frustrating fry fuel
fuji full fully fulton fun function functional functionality functions fund funding funds funeral funniest funny furniture further fusion future futures gadgets gaga gain
gained gainesville galaxy galleria galleries gallery gallon game games gaming gamma gang garage garbage garcia garden gardens garlic gary gas gate gates gateway gather
gathering gauge gave gcd gdp gear gee geez gemini gems gender gene general generally generate generated generates generating generation geneva genius genome genre genres
gentlemen geo geographic geographical geography geometric geometrical geometry george georgia german germantown germany get gets getting ghost gift gifts gina ginger
gingerbread ginos giovannis girl girlfriend girlfriends girls give given gives giving glad glasgow glass glasses glen glendale glenn global gloria gloves gluten gmail
goal goals goat god gods goes going gold golden golf gone gonna goo good goodbye goodness goodnight goods google gordon gorgeous gosh gospel got gotcha gotta gotten gouda
gourmet government gps grab grabbing grace grade grades graduate graduation graham grain gram grammar grammatical grammaticality grammatically grams grand grande grandma
grandrapids grant graph graphic graphics grass grateful gratiot gratis gravenstein gravity gray great greater greatest greatly greece greek green greens greensboro
greenwood greg gregory greta grey grid grill grille grilled grinch grinding groceries grocery gross ground group groups grove grow growing grown growth grudge guacamole
guadalajara guarantee guaranteed guessing guest guests guide guidelines guides guild guitar gulf gun guy guys gym gyro gyros habits had haha hahaha hai hair halal haley
half hall halloween halves ham hamburger hamburgers hamilton hammer hampshire hand handicap handicapped handle handled handling hands handy hang hanging hankering hanks
hannah happen happened happening happens happiness happy harbor harbour hard harder hardly hardware harkins harley harm harris harrisburg harrison harry hart hartford
harvard harvest has hash hashtags hasnt hat hatchback hate havana have haven havent having hawaii hawaiian hawaiin hawk hawthorne hazard hazelnut head headache headed
header headers heading headlight headlights headline headlines headphones headquarters heads headset health healthcare healthy hear heard hearing heart hearts heat heated
heaters heather heating heaven heaviest heavy heck hectic hedge hedgehog hedging height heights held helen hell hellboy hello help helped helpful helping helps henderson
henry her herald herb here heres heritage hero heroes hes hey hibachi hickory hidden hide high highchair higher highest highland highlander highlight highlighted
highlights highly highway hill hills hillview hilton him himself hint hints hip hire his hispanic historic historical history hit hits hitting hmmm hmmmm hobby hoboken
hockey hold holder holders holding holds hole holes holiday holidays holland holly hollywood holmes holy home homemade homepage hon honest honestly honey hong honolulu
honor hood hook hop hope hopefully hoping hopkins horizon horizontal horn horrible horror horse hospital host hostels hosting hot hotdogs hotel hotels hotmail hottest
hour hourly hours house houses housing houston how howard howdy however howies hows html hub hudson huge hugh huh hum human humor hunan hundred hungry hunt hunting
huntington huntsville huron hurricane hurry hurt husband husbands hush hut hwy hybrid hyperbole hypothesis iam ian ice iced icon idaho idea ideal ideally ideas identical
identification identified identifier identify identifying identity idiom idle idling ignore ill illegal illinois image images imaginary imagination imagine imax immediate
immediately impact impala imperative imperial implausible implement implementation implemented implementing implied implies impolite import importance important imports
impossible impress impression impressive impreza improve improved improvement inanimate inbox inch inches incidence incident include included includes including inclusive
income incoming incomplete incorrect increase increased increasing incredible indeed independence independent index india indian indiana indianapolis indicate indicated
indicates indicator indices indie indirect individual individuals indonesia indoor indoors indulgent industrial industries industry inexpensive inferred infinite
infinitive infinity infix inflation influenced info inform informal information informative informed ing ingredient ingredients initial initiate injury inn input inputs
inputted inquire inquiry ins insensitive insert inside insight inspected inspection inspector inspired instagram install installation installed instance instances instant
instead institute institution institutions instruction instructions instruments insurance int intact integer integers integrated integration intel intellect intellectual
intelligence intelligent intend intended intensity interaction interactive interest interested interesting interests interface interior intermediate internal
international internet interpret interpretation interrogative intersection interstate interval intervals interview intimate into intolerant intriguing introduced
introduces introducing introduction invalid inventory invest investigation investing investment invisible invitation invite invited invoice involved ion iowa iphone
ireland irish iron irony irvine irving ish island isle isnt iso israel issue issued issues ist italian italiano italy itd item items ithaca itll its itself itunes ive
ivory jack jacket jackie jacks jackson jacksonville jacob jail jaime jake jalape jalapeno jalapenos jalepenos jam jamaica jambalaya james jamie jan jane janet janice
january japan japanese jason java javascript jay jazz jean jeans jeez jeff jefferson jeffrey jen jenkintown jenna jennifer jenny jeremy jerry jersey jesse jessica jesus
jet jets jewelry jewels jfk jill jim jimmy jims jingle joan job jobs jodhpur joe joel joes joey joeys john johnny johns johnson join joined joining joint jojo joke joker
jokes joking jolie jolla jon jonathan jones jordan jose joseph josh joshua journal journey joy json juan judge judy juice juices juicy julia julie julios july jumanji
jumbled jumbo jump junction june jungle junior juniper junk just justice justin kai kansas karen karl karma karri kate kathy katie katrina katy keanu kebab keep keeping
keeps keith kelly ken kendall kennedy kenneth kenny kent kentucky kept ketchup kevin key keyboard keys keyword keywords kick kid kidding kidney kids kill killer killers
killing kilometers kim kind kinda kindly kinds king kingdom kings kiss kitchen klein knew knife knight knives knocking knots know knowing knowledge known knows knoxville
kobe kong korea korean kosher kruger kth kung label labeled labels labor laboratory lack lactose ladies lady lafayette lagos laguardia laguna laid lake lakeline lakes
lakewood lamar lamb lamp lamps lancaster land landed landing landmark landmarks lands landscape lane language languages laptop large larger larges largest larrupin larry
larrys las lasagna lasagne lasalle laser last lastly late lately later latest latin latina latitude latte latter lattes lauderdale laugh laughs launch launches laundry
laura laurel lauren law lawn lawrence laws lawyer lax lay layer lazy lbs lcs lead leader leaders leadership leading leads leaf league leak leaking leaks lean leaning leap
learn learned learning least leather leave leaves leaving led ledger lee leeds left leftovers leg legacy legal legend legends legislation legs lemmatize lemon lemonade
length lengths leo leon les less lesson let lets letter letters letting lettuce level levels lewis lexicographical lexicographically lexington lexus lia liberty libraries
library libs licence license lie lies life lifesaver lift light lighter lighting lights like liked likely likes limit limited limits limo linda line linear lines linguine
link linked linking links lion lions liquid liquor lis lisa list listed listen listened listening listing listings lists lit lite liter literally literature liters litre
live lived lively liverpool lives living liz load loaded loads loaf loan loaner loans lobby lobster local locally locate located location locations lock locked locks
lodge log logan logged logic logical logically login logo logout lol lola london lonely long longer longest look looked looking looks lookup loop loose lopez lord los
lose losing loss lost lot lots lottery lou loud louder loudly louies louis louise louisiana louisville lounge love loved lovely lover lovers low lower lowercase ltd lucas
lucia luck lucky lucy luggage luigis luis luna lunas lunch lunchtime luther lux luxurious luxury lynn lyric lyrics maam mac macaroni macchiato machiato machiatto machine
machines mad madam made madea madison madonna madrid magazine magazines maggianos maggie magic maid mail mailed mailing mails main maine mainly mainstream maintain
maintaining maintenance major make maker makes makeup making male maleficent malibu mall mama mammal man manage managed management manager managers manchester mandarin
mandatory manga manhattan manner manor manual manufacturer manufacturers manufacturing many map maple maps mar marathon marc march marcus marcy margaret margarita
margaritas margherita margin maria marie marina marinara marine mario mark marked marker market marketing markets marking marks marriage married mars marshall mart martha
martial martin marvel mary maryland marys marysville masala mashed mason mass massachusetts massive master mastercard masters match matcha matched matches matching mate
mateo material materials math mathematical mathematics matinee matrices matrix matt matter matters matthew mature maui max maximum may maya maybe mayo mayonnaise mcallen
mccarthy mckinney meadows meal meals mean meaning meaningful meanings means meant meantime measure measurement measurements measures meat meatball meatballs meats
mechanic mechanical mechanics med media median medical medication medicine medieval mediterranean medium mediums meet meeting meetings meets mega megaplex mein melbourne
melissa mellow melrose melting member members membership memo memorial memories memory memphis men mendocino mens mental mention mentioned mentions menu menus mercado
mercedes merchant mercury merely merge meridian merit mesa mess message messages messed messenger met metal metallic metallica meter meters method methods metreon metric
metro metropolitan mexican mexico mhm miami mice michael michelin michelle michigan micro microphone microsoft microwave mid middle midnight midpoint midrange midtown
midway might migration mike mikes mikuni milan mild mile mileage miles military milk milks mill millennium miller milliliters million millions mills milton milwaukee min
mind mine mineral minestrone minh mini minimal minimize minimum minister ministry minneapolis minnesota minor mins mint minus minute minutes mirror mirrors miscellaneous
miso miss missed missing mission mississippi missoula missouri misspelled mistake mistakes mistress mitchell mix mixed mixture mkay mlk mmm moana mobiles mocha mochas mod
mode model modeling models moderate moderately modern modified modify module moines mom moment moms mona monaco monday mondays money monica monitor monitoring monkey
monroe monster montana monte montgomery month monthly months monument moo mood moon moore moral more morgan morning morocco morristown morse mortgage mortons moscow most
mostly motel mother mothers motion motivation motor motorola mound mount mountain mountains mounted mounting mouse moussaka mouth move moved movement moves movie movies
moving mozzarella mph mrs much muffin muffins muffler mulan mule multi multimedia multiple multiplex multiplication mumbai murder murphy murphys museum mushroom mushrooms
music musical musician musicians must mustang mustard mute mutual muze myers myrtle myself myspace mystery naan nachos nah nail nails naked nam name named names nancy
nano nap naperville napkins naples narrative narrow nasdaq nashville nathan nation national nations native natural naturally nature naval navigate navigation navy nba nbc
near nearby nearest nearly neat nebraska necessarily necessary neck need needed needing needle needles needs negative neighborhood neil neither nelson nephews nervous net
netflix netherlands network networking networks neutral nevada never nevermind new newark newbie newcastle newer newest newly newport news newsletter newsletters
newspaper newton next nextel nice nicer nick nicks nicole niece nieces nigeria night nights nine nineteen nineties ninety ninos ninth nitro noah noble nobody node nodes
noise noises noisy non none nonfat noodle noodles noon nopalito nope nor norfolk normal normalize normally norman norris north northeast northern northgate northpark
northwest norwalk nose not notation note notebook noted notes nothing notice noticed notification notifications notified notify noun nouns novel november now npr nth
nuclear null num number numbered numbers numeral numerals numeric numerical nums nursery nursing nut nutrition nutritional nuts nyc oak oakland oaks oasis oat oatmeal
obama obituaries object objective objects observation obtain obtained obtuse obvious obviously ocala occasion occasionally occupation occurred occurrence occurrences
occurring occurs ocean oceanside oclock october octopus odd oder odyssey off offensive offer offered offering offerings offers office officer offices official officially
officials often ohare ohh ohhh ohio oil oils okay okey okie oklahoma old older oldest olive oliver olives ollie olly olympic omaha omelette omg once one ones ongoing
onion onions online only ons ontario onto onward ooh ooo oooh oops open opened opening openings opens opera operate operating operation operational operations operator
operators opinion opinions opportunities opportunity opposed opposite opry opt optical optimal option optional options oracle oral orange orchard order ordered ordering
orders ordinal ordinary oregano oregon organic organization organizations organize organized oriental orientation oriented origin original originally orlando orleans
oscar other others otherwise ottawa ouch ounce ounces our ourselves out outcome outcomes outdoor outdoors outer outlet outline outlook output outputs outputting outside
outstanding oven over overall overhead overheating overlap overlooking overnight overseas overview owe own owned owner owners oxford oxnard oyster oysters pace pacific
pack package packages packed packet packets packing packs pad pads paesanos page pages paid pain paint painted painting pair pairs paisanos pal palace palindrome
palindromic palm palmer palo pam pamela pan pancakes panel panic panini panna panther pants pao papa paper paperback papers parade paradise paragraph paragraphs paraguay
parallel parallelogram parameter parameters paramount paramus paraphrase parasite parent parentheses parents paris park parked parker parking parks parkway parliament
parlor parm parmesan parse part partial partially participant participants particular particularly parties partition partner partners partnership parts party pasadena
paso pass passage passages passed passenger passengers passes passing passion passive password passwords past pasta pastrami pastries pat patch path paths patient
patients patio patrick pats pattern patterns paul pause pavilion pawel paxton pay payday paying payment payments paypal payroll pdas pdf peace peach peachtree peak peanut
peanuts pearl pearls pedal peeing peking pembroke pen pencil pending peninsula penn pennsylvania penny people peoples peoria peperoni pepper peppermint pepperoni
pepperonis peppers pepporoni pepsi pepsis per percent percentage perfect perfectly perform performance performed performing perhaps perimeter period periodic periodically
periods permission permitted permutation permutations perry person personal personality personalized personally personnel persons personx perspective persuasive peruvian
pesos pest pesto pet petaluma pete peter petersburg peterson petes pets pharmacy phase phd phenomenon phil philadelphia philips phillips philly philosophy phipps pho
phoenix phone phones photo photograph photography photos phrase phrases physical physically physics piano piatti pick picked picking pickle pickles picks pickup picky
picnic picture pictures pie piece pieces pier pierce pies pig pike pikes pikeville pilot pin pine pineapple pineapples pines pinto pioneer pipe pipeline pistos pit pitch
pitched pitt pittsburgh pizza pizzaria pizzas pizzeria pkwy place placed places placing plain plaines plains plan plane planet planets planing planned planning plano
plans plant plants plastic plate plates platform platforms platinum platter plausible play playback played player players playing playlist playoffs plays plaza pleasant
please pleased pleasure plenty plot pls plug plugin plural plus plymouth pocket podcast podcasts poem poems poetry point pointe pointing poke poker polar polarity pole
police policies policy polish polite political politics polls polo polygon polynomial pontiac pool pools poor pop popcorn poppins pops popular popularity population
populations porch pork port portable portal portfolio portion portions portland portrait ports portuguese pos position positions positive possession possibilities
possibility possible possibly post postal posted poster posters postfix posting posts pot potato potatoes potential potter pound pounds pour powder powell power powered
powerful powers practical practice practices prague prairie praise praline prayer pre preceding precipitation precise precisely predict prediction prefer preferable
preferably preference preferences preferrably preferred prefers prefix premier premiere premises premium prepaid preparation prepare prepared preparing preposition
prepositions presence present presentation presented presents preserving president presidential press pressure pretty pretzel prevent preview previews previous previously
prey price priced prices pricey pricing pride primarily primary prince princess princeton principal principle principles print printable printer printing prints prior
priority prison prius privacy private prix prize pro probability probable probably problem problems procedure procedures proceed proceeding process processes processing
prodigy produce produced produces product production products profanity profession professional professionals professor profile profiles profit program programme
programmes programming programs progress progression project projects promenade promise promised promising promo promote promotion promotions prompt pronoun pronouns
proof proper properly properties property proportion proposal proposed pros prosciutto prospect prot protagonist protect protected protection protein proteins protest
protocol provide provided providence provider providers provides providing provisions provolone prussia pst psychological pub publication publications published publisher
publishing pubs puente puerto pull pulled pulling pulls pulse pump pumpkin pumps punctuation pupils puppies puppy purchase purchased purchasing pure purple purpose
purposes pursuit push pushed pushing put putter putting puzzle python quad quadrant quadratic qualification qualifications qualify quality quantitative quantities
quantity quantum quarter quarterly quarters que queen queens query quesadilla quesadillas quest question questions queue quick quicker quickest quickly quiet quieter
quinn quit quite quizzes quotation quote quotes rabbit race rachel racing rack racks radar radical radio radius rail railroad rain rainbow raining rainy raise raised
raleigh ralph rambo ramen ran ranch rancho randall random randomly range ranger ranges rank ranked ranking rap rapid rapids rare raspberry rate rated rates rather rating
ratings ratio rational rats rattle rattling rav ravioli raw ray raymond rays rccg rdx reach reached reaches reaction read reader readers reading readings reads ready real
realistic reality realize realized really realty rear rearrange rearrangement rearranging reason reasonable reasonably reasoning reasons rebecca rebel recall receipt
receipts receive received receiving recent recently reciept recipe recipes recipient recliner reclining recognize recommend recommendation recommendations recommended
recommends reconstruct record recorded recording records recovery recreation rectangle rectangles rectangular recurring recycling red reddit redeem reduce reduced
reducing redwood reed reeves refer reference referenced references referencing referred referring refers refine refined reflection reflects refresh refried refund refuse
reg regal regard regarding regards regency regex reggae region regional register registered registration regression regular regularly regulations relate related relating
relation relations relationship relationships relative relatively relax relaxed relaxing relay release released releases relevance relevant relief religion religious
relish remain remainder remaining remains remake remarks remedies remember remembered remembering remind reminded reminder reminders reminding remote remove removed
removing renaissance renee reno rent rental rentals reorder reordering repair repaired repairs repeat repeated repeating rephrase replace replaced replacement replacing
replay replied replies reply repo report reported reporting reports repository represent representation representations representative represented representing represents
republic reputation request requested requesting requests require required requirement requirements requires reschedule research reservation reservations reserve reserved
reserving reset residence residential residents resolution resolve resolved resort resource resources respect respective respectively respond responded respondent
response responses responsibility responsible rest restaraunt restart restaurant restaurants restraunt restrictions restroom restuarant resturant result resultant
resulting results resume retail retain retaining retirement retrieve return returned returning returns reunion revenge revenue reverse reversed review reviewed reviewer
reviews revolution reward rewards rewrite rey reynolds rhapsody rhode rhyme rhythm rib ribbon ribs ricardo rice rich richard richardson richmond rick rico ricotta rid
ride rider riders rides rideshare ridge ridiculous riding rigatoni right rights righty ringtones rio rip rise rising risk risks ristorante river rivers riverside
riverview road roadhouse roads roast roasted rob robert roberts robin robinson robot robust rochester rock rockefeller rocket rocks rockville rocky rod rodeo roger rogers
role roles roll rolled roller rolling rolls rom roma roman romance romantic rome ron ronald ronnies roof rooftop room rooms roosevelt root roots rosa rose roseville
rotate rotated rotation rotten rouge rough roughly round rounded route routes routine row rows roy royal rpm rpx rubber rubbing ruby rude rule rules run runner running
runs runtime rupee rupees rural rush russell russia russian ruth ruths ryan rye sacramento sad safe safely safety sage said saigon saint sake salad salads salami salary
sale salem sales salmon sals salsa salt salted sam samantha same samosa samosas sample samples san sanchez sand sanders sandra sandwich sandwiches sandy sanitary santa
sara sarah sarahs saras sarcastic sat satellite satisfied satisfies satisfy saturday saturdays saturn sauce sauces sauerkraut sausage sausages sausalito savannah save
saved saver saves saving savings savory savoy saw say saying says scale scallops scan scared scary scenario scenarios scene scenes scenic schaumburg schedule scheduled
schedules scheduling scheme school schools sci science sciences scientific scientist scion scone score scored scores scoring scotia scotland scott scottsdale scrambled
scratch screeching screen screening screenings screens screenshot screw script sea seafood seal sean search searched searches searching season seasonal seasoned seasoning
seasons seat seated seating seats seattle sebastopol sec second secondary seconds secret secretary secrets section sections sector secure security sedan see seed seeds
seeing seeking seem seemed seems seen sees segment segments select selected selecting selection selections self sell seller sellers selling sells semantically sematary
semetary semi semoran senate send sender senders sending senior seniors sense sensitive sensitivity sensor sent sentence sentences sentiment separate separated separately
separation september sequel sequence sequences sequential sequentially serenity series serious seriously serve served server servers serves service serviced services
serving servings sesame session sessions set sets setting settings settle setup seven seventeen seventh seventy several severe sex sfo shack shade shadows shake shakes
shaking shakira shall shame shanghai shape shapes share shared shares sharing shark sharon sharp shaved shaw shazam she shed sheep sheet sheila shelby shelter sheraton
sheridan shes shift shine ship shipment shipped shipping ships shirt shirts shit shock shoe shoes shogun shoot shop shopping shops shore short shortbread shorten shorter
shortest shortly shorts shot shots should shouldnt show showcase showed shower showing showings shown showplace shows showtime showtimes shrimp shucks shuffle shut
shuttered shuttle siblings sicilian sick side sides sienna sign signal signals signature signed significant signs signup silence silent silicon silly silver silverspot
similar similarity simmons simon simple simpler simplified simplify simply simpson simultaneously sin since sing singapore singer singh singing single singly sings
singular sink sir siri sirius sister sisters sit site sites sitting situation situations six sixteen size sized sizes ski skiing skill skills skim skimmed skin skinny
skip sky skywalker slaw sleep sleeve slice sliced slices slide slides slight slightly slim slipping slope slot slots slow slowly sluggish small smaller smallest smart
smell smile smith smoke smoked smoking smooth smoothie smoothies snack snacks snake snakes snap snippet snow snowing soccer social society socket socks soda sodas sodium
sofa soft softball software sold soldier soldiers sole solely solid solo solomon solution solutions solve solved solving som some somebody somehow someone someones
someplace something somethings sometime sometimes somewhat somewhere son song songs sons soon sooner soonest sorento sorry sort sorted sorting sorts soul sound sounded
sounding sounds soundtrack soup soups sour source sources sourdough south southeast southern southgate southland souvlaki soy spa space spaces spaghetti spain spam span
spanakopita spanish spare spark spartanburg speak speaker speakers speaking speaks spears special speciality specialize specialized specializes specially specials
specialties specialty species specific specifically specifications specified specify spectacular speech speed speeds spell spelled spelling spencer spend spending spent
spice spicy spider spiderman spiderverse spies spinach spirit splash splenda splendas split splurge spokane spoke spoken sponsor sponsored sport sporting sports spot
spotify spotlight spots spouse spray spread spreadsheet spring springfield springs springtown sprinkle sprinkles sprite sprites spruce sputters spy sql square squares
squeak squeaking squealing squeeze stack stacy stadium staff stage stake stall stalled stalling stalls stan stand standard standards standing star starring stars start
started starter starters starting starts startup starving stat state stated statement statements staten states statesboro statesville stating station stations statistics
stats statue status stay staying stays stdin stdout ste steak steakhouse steakhouses steaks steal steamed steel steep steering stella stellas stem step stephanie stephen
steps sterling steve steven stevens stevia stewart stick sticker sticks still stinks stock stocks stockton stolen stomach stone stoneyford stony stop stoplight stopped
stopping stops stopwords storage store stored stores stories storm story str straight strand stranded strange strangers strategic strategies strategy straw stream
streamwood street streets strength stress stretch strictly strike striking string strings strip stroke strong stronger struck structure structured stuart stuck student
students studies studio studios study studying stuff stuffed stupid style sub subarray subaru subject subjective subjects sublime sublist submit submitted subs subscribe
subscription subsequence subsequences subsequent subset subsets substance substitute substitution substitutions substring substrings subtraction suburban success
successful successfully such suck sucks sudden suddenly sue suffering sufficient sugar sugars suggest suggested suggestion suggestions suit suitable suitcases suite
suites suits sum summarize summarizes summary summer summit sums sun sunday sundays sundried sunglasses sunny sunrise sunscreen sunset sunshine super superb superhero
superior supervision supper supplied supplies supply support supported supporting supports suppose supposed sur sure surf surface surgery surname surprise surprised
surrey surround surrounding survey susan sushi suspect suspense suspenseful suspension sussex suv suzy swap sweden sweet sweetened sweetener swift swim swimming swing
swiss switch switches switching switzerland sydney syllables symantec symbol symbols symptoms synonym synonyms synopsis syntax synthetic syracuse syria syrup syrups
system systems tab table tables tablespoons tabs tac tackle taco tacoma tacos tag tagged tags tahoe tai tail taiwan take takeaway taken takeout takes taking tale talent
talk talked talking talks tall taller tallest talulas tampa tandoori tank tap tapas tape taqueria tar task tasked tasks taste tastes tasting tasty taught taurus tavern
tax taxes taxi taylor tea teach teacher teachers teaching team teams teas teaspoons tech technical technique techniques techno technologies technology ted teen teens
teeth telegraph telephone television tell telling tells temp temperature temperatures template temple temporary ten tend tends tennessee tennis tense tenses tension tenth
tequila teriyaki term terminal terminator terms terrace terrible terrific terrorism terry test testing tests tex texas text texted texts textual thai than thank thanks
thanksgiving thankyou that thatd thatll thats the theater theaters theatre theatres theft their them theme themes themselves then theory therapy there therefore therell
theres these thesis theta they theyd theyll theyre theyve thick thin thing things think thinking thinks third thirsty thirteen thirteenth thirty this thomas thompson
those though thought thoughts thousand thousands thread threats three thriller through throughout throw thrown thru thumbs thursday thus thx thy tic ticket tickets tie
tied ties tiger tight tikka till tim timber time timeline timer times timing timings timothy tinseltown tip tips tiramisu tire tired tires titanic title titled titles
toast toasted today todays todd toddler toe together togo togos tokenize tokens tokyo told toledo tolerance toll tom tomato tomatoes tommorow tommy tommys tomorrow
tomorrows toms ton tone tones tongue tonight tonights tonite tons tony tonys too took tool tools top topic topics topped toppers topping toppings tori torn toronto
torrance tortilla tossed total totally touch tough tour tourism tourist tournament tours tow toward towards towed tower towers town township toy toys track tracking
tracks tracy trade trademarks trader trading traditional traditions traffic trail trailer trailers train trained training trains trance transaction transcribe transcript
transfer transform transit translate translation transmission transport transportation trap trash trattoria travel traveler traveling travelling traverse tray treasure
treasury treat treating treatment treatments tree trees tremendous trend trending trends trendy trenta tri trial triangle tribal tribute trick tried tries trinidad
trinity trio trip triple trips trivia trolls tropical trouble troubles truck trucks true truffle truly trumbull trump trumps trunk trust trustee truth try trying tsos
tucson tuesday tuesdays tulsa tuna tune tuned tuner tunes tuneup tuning tunisia tunnel turbo turk turkey turkish turn turned turner turning turns tvs tweet tweets twelfth
twelve twelveth twentieth twenty twice twin twins twist twisted twitter two tyler type types typical typically typos tzatziki uberblack uberpool uberxl ugh uhm ultimate
ultraplex umbrella umm ummm unable unavailable unchanged uncle uncomfortable uncut undefined under underground underline underlined underneath understand understanding
understands understood undo unexpected unfinished unfortunate unfortunately unhealthy uniform union unique unit united units universal universe university unknown unless
unlikely unlimited unlock unmute unnecessary unplanned unread unrelated unsafe unscramble unsigned unsorted until unto unusual upbeat upcoming update updated updates
upgrade upload upon upper uppercase upscale upside upstairs uptown urgent url usa usage usd use used useful user username users uses using usual usually utah vacation
vacuum valentine valentines valet valid valley valuable value valued values vampire van vancouver vanilla variable variables variation variety various vary vector vectors
veg vega vegan vegas vegetable vegetables vegetarian vegetarians veggie veggies vehicle vehicles vendor venice vente venti ventura venture venue ver verb verbal verbs
verde verified verify vermont vernon versa verse version versions versus vertical very vessel veterans via vibe vibrating vic vice victor victoria victorian victorville
video videos vienna vietnam vietnamese view viewed viewing views villa village vine vinegar vintage violation violence violent violet vip viral virgin virginia virtual
virus viruses visa visalia vision visit visited visiting visitors vista visual vitos vocabulary voice void volatility volt volume volvo vote voters votes vowel vowels
wacky wait waited waiting wake wal wales walk walked walker walking wall wallace wallet walls walnut walt wan wanna want wanted wanting wants war ward warm warming warner
warning warnings warranty warren warrington warriors wars was wash washing washington wasnt waste watch watched watches watching water waterboy waterfront waters watson
watt wav wave wax way wayne ways weak wear wearing weather weathers web webpage website websites webster wed wedding wedge wednesday week weekday weekend weekends weekly
weeks weight weighted weights weird welcome well wellington wells wemo went were west western westgate westheimer westland westminster westwood wet weve whale wharf what
whatever whatevers whats wheat wheaton wheel wheelchair wheels when whenever whens where whereas wheres wherever whether which whichever while whip whipped white whites
whitespace whittier who whoa whole wholesale whom whos whose why wichita wide wider widget width wife wifes wifi wiki wikipedia wild wilkes will william williams
williamsburg willing willis wilmington win wind window windows windshield windy wine wines wing wings winner winners winning wins winston winter winters wipers wire
wireless wisconsin wise wishes witch with withdrawal within without witness woah wok wolf woman women womens won wonder wonderful wondering wont wonton wood wooden
woodfield woodhaven woodland woodlands woodstock woodstocks wooster word words work worked worker workers working workout workplace works workshop world worlds worldwide
worn worried worries worry worrying worse worst worth worthy would wouldnt wow wrangler wrap wrapped wreck wright wrigley write writer writers writing written wrong wrote
wyoming xml xxx xxxx yah yahoo yale yap yard yaris yay yea yeah yeap year years yellow yen yep yes yesterday yesterdays yet yield yields yikes yoga york you youd youll
young younger your youre yours yourself youth youtube youve yukon yum yummy yup yyyy zero zip ziti zocalo zoccolis zombieland zone zoo zoom
""".split())
