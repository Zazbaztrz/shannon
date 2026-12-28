"""What Shannon knows about companies: who makes what, who runs what, and every stock and fund on the US exchanges by name.

"A chart of the company that makes Ozempic" is Novo Nordisk, and "Taco Bell" is Yum Brands. All of it works offline.
The stocks and funds come from the exchanges' own lists, as of December 2026. The rest is written by hand.
"""

import re
from collections import namedtuple
from functools import lru_cache

Known = namedtuple("Known", "symbol who")  # symbol is None for a company with no stock


def table(text):
    """"NVO|ozempic,wegovy" -> {"ozempic": "NVO", "wegovy": "NVO"}."""
    return {name: line.split("|")[0] for line in text.strip().splitlines() for name in line.split("|")[1].split(",")}


MAKES = """
AAL|american airlines
AAP|advance auto,advance auto parts
AAPL|airpods,app store,apple music,apple tv,apple tv plus,apple watch,beats,beats by dre,beats headphones,carplay,facetime,icloud,imac,ipad,iphone,itunes,mac mini,macbook,macbooks,siri,vision pro
ABBV|allergan,botox,humira,juvederm,rinvoq,skyrizi,vraylar
ABNB|air bnb,airbnb
ABT|cologuard,ensure,exact sciences,freestyle libre,pedialyte,similac
ACI|acme markets,albertsons,jewel osco,safeway,shaws supermarket,tom thumb,vons
ADBE|acrobat,adobe creative cloud,creative cloud,illustrator,lightroom,photoshop,premiere pro
ADDYY|adidas,yeezy,yeezys
ADRNY|food lion,giant food,hannaford,stop and shop
ADSK|autocad,autodesk
AEO|aerie,american eagle,american eagle outfitters
AFRM|affirm
AGCO|fendt,massey ferguson
ALGN|invisalign
ALGT|allegiant,sun country,sun country airlines
ALK|alaska airlines,hawaiian airlines
ALL|allstate
AMD|epyc,radeon,ryzen,xilinx
AMGN|enbrel,prolia,repatha
AMT|american tower
AMZN|alexa,amazon prime,amazon web services,audible,aws,fire tv,goodreads,imdb,james bond,kindle,mgm studios,one medical,prime video,ring,ring doorbell,ring doorbells,thursday night football,twitch,whole foods,whole foods market,zappos,zoox
ANCTF|circle k,couche tard
ANF|abercrombie,abercrombie and fitch,hollister
ANT|anthropic,claude,claude ai
APO|apollo,athene
AS|amer sports,arc teryx,arcteryx,louisville slugger,salomon,wilson,wilson sporting goods
ASCCY|asics,onitsuka tiger
ASO|academy sports,academy sports and outdoors
AVGO|vmware
AXON|taser,tasers
AZN|astrazeneca,farxiga,tagrisso
AZO|auto zone,autozone
BA|boeing
BABA|ali express,alibaba,aliexpress
BAC|bank of america,merrill,merrill edge,merrill lynch
BATRA|atlanta braves,braves,the braves
BAYRY|aleve,alka seltzer,bayer aspirin,claritin,miralax,monsanto,one a day vitamins,roundup
BBW|build a bear,build a bear workshop
BBWI|bath and body works
BBY|best buy,geek squad
BC|bayliner,boston whaler,mercury marine,sea ray
BEN|franklin templeton,legg mason
BF.B|jack daniels,old forester,woodford reserve
BIDU|baidu
BIRK|birkenstock,birkenstocks,birks
BJ|bjs wholesale,bjs wholesale club
BKNG|agoda,booking,bookingcom,kayak,open table,opentable,priceline
BLDR|builders firstsource
BLK|blackrock,ishares
BLMN|bonefish grill,carrabbas,outback,outback steakhouse
BMBL|bumble
BMWKY|bmw,mini cooper
BMY|bristol myers,cobenfy,eliquis,opdivo
BP|amoco,bp
BRBR|dymatize,premier protein
BRDCY|bridgestone,firestone
BRK.B|benjamin moore,berkshire,berkshire hathaway,bnsf,bnsf railway,brooks,brooks running,brooks shoes,business wire,clayton homes,dairy queen,duracell,fruit of the loom,geico,nebraska furniture mart,netjets,pampered chef,pilot,pilot flying j,sees candies
BROS|dutch bros
BTI|american spirit,camel cigarettes,newport cigarettes,vuse
BUD|anheuser busch,bud light,budweiser,busch,busch light,goose island,michelob,michelob ultra,natty light,natural light,stella,stella artois
BURBY|burberry
BURL|burlington,burlington coat factory
BX|blackstone
BYDDY|b y d,byd
BYND|beyond meat
C|citi,citibank
CAG|birds eye,duncan hines,healthy choice,hunts,marie callenders,orville redenbacher,pam cooking spray,reddi wip,slim jim,slim jims,vlasic
CAKE|cheesecake factory,the cheesecake factory
CALY|callaway,callaway golf,odyssey putters,ogio,travis mathew,travismathew
CAR|avis,budget rental car,zipcar
CARR|carrier,carrier air conditioning
CART|insta cart,instacart
CASY|caseys,caseys general store
CAVA|cava
CBRL|cracker barrel
CBRS|cerebras
CCJ|cameco,westinghouse
CCL|carnival cruise,carnival cruise line,carnival cruises,holland america,princess cruises
CEG|calpine,constellation energy,three mile island
CELH|alani,alani nu,celsius,celsius energy,celsius energy drinks,rockstar energy
CFRUY|cartier,montblanc,richemont,van cleef
CHD|arm and hammer,batiste,hero patches,mighty patch,nair,orajel,oxiclean,therabreath,trojan,trojan condoms,vitafusion,waterpik
CHH|choice hotels,comfort inn,comfort suites,econo lodge,quality inn,sleep inn
CHTR|spectrum,spectrum cable,spectrum internet
CHWY|chewy
CI|cigna,express scripts
CL|colgate,fabuloso,hills science diet,irish spring,palmolive,science diet,softsoap,speed stick,toms of maine
CLX|brita,burts bees,clorox,fresh step,glad,glad bags,hidden valley,hidden valley ranch,kingsford,kingsford charcoal,pine sol
CMCSA|despicable me,dreamworks,nbc,nbc news,nbc sports,peacock,saturday night live,sky sports,telemundo,universal pictures,universal studios,xfinity
CME|chicago mercantile exchange,cme group
CMG|chipotle
CNH|case ih,new holland
CNK|cinemark
COF|capital one,discover,discover card
COIN|coinbase
COLM|columbia jackets,columbia sportswear,sorel
COMP|century 21,coldwell banker,compass real estate,corcoran,sothebys realty
COST|costco,kirkland,kirkland signature
COTY|cover girl,covergirl,kylie cosmetics,rimmel,sally hansen
COUR|coursera,udemy
CPB|campbells,campbells soup,goldfish,goldfish crackers,kettle brand,pepperidge farm,prego,raos,snyders of hanover,swanson,v8
CPRI|jimmy choo,michael kors
CRCL|usdc
CRM|informatica,mulesoft,slack,tableau
CROX|crocs,hey dude,hey dudes,heydude
CRSR|corsair,elgato
CRWV|core weave,coreweave
CSCO|cisco,splunk,webex
CSGP|apartmentscom,costar,homescom
CTAS|cintas
CVNA|carvana
CVS|aetna,caremark,cvs,cvs caremark
CVX|chevron,hess,texaco
CWH|camping world
CZR|caesars,caesars palace,harrahs
DAL|delta,delta air lines,delta airlines
DANOY|activia,dannon,danone,evian,international delight,oikos,silk milk
DASH|deliveroo,door dash,doordash,wolt
DBX|drop box,dropbox
DDS|dillards
DE|deere,john deere
DECK|hoka,hokas,teva sandals,tevas,ugg,ugg boots,uggs
DELL|alienware
DEO|baileys,bulleit,captain morgan,casamigos,crown royal,don julio,guinness,johnnie walker,ketel one,smirnoff,tanqueray
DG|dollar general
DGX|quest diagnostics
DHI|d r horton,dr horton
DHLGY|dhl
DIN|applebees,dine brands,ihop
DIS|abc,abc news,avatar,disney plus,disney world,disneyland,espn,hulu,lucasfilm,marvel,marvel studios,national geographic,pixar,star wars,the avengers,the simpsons,walt disney world
DJT|trump media,trumps company,trumps stock,truth social
DKNG|draft kings,draftkings
DKS|dicks,dicks sporting goods,foot locker,footlocker,golf galaxy
DLR|digital realty
DLTR|dollar tree
DNUT|krispy kreme
DOCU|docu sign,docusign
DPZ|dominos,dominos pizza
DRI|capital grille,cheddars,chuys,longhorn,longhorn steakhouse,olive garden,ruths chris,the capital grille,yard house
DRPRY|porsche
DUK|duke energy,duke power
DUOL|duo lingo,duolingo
DXCM|dexcom
EADSY|airbus
EAT|chilis,maggianos
EFX|equifax
EL|aveda,bobbi brown,clinique,estee lauder,jo malone,la mer,mac cosmetics,the ordinary
ELF|e l f,elf cosmetics,rhode,rhode skin
ELV|anthem,anthem blue cross
ENR|armor all,energizer
EPC|banana boat,hawaiian tropic,playtex,schick
EQIX|equinix
ESLOY|lenscrafters,oakley,oakleys,ray ban,ray bans,sunglass hut,supreme
ETSY|etsy
EXPE|expedia,hotelscom,hotwire,orbitz,travelocity,vrbo
EXR|extra space,extra space storage
F|bronco,f 150,f150,ford,ford bronco,ford mustang,lincoln motor,mustang
FBIN|master lock,moen
FDXF|fedex freight
FIG|figma
FISV|clover,fiserv
FIVE|five below
FIZZ|faygo,la croix,lacroix
FLO|daves killer bread,natures own,tastykake,wonder bread
FLUT|fan duel,fanduel,flutter,paddy power,pokerstars
FNKO|funko pop,funko pops
FOXA|fox business,fox news,fox sports,roku,tubi
FRPT|freshpet
FUJHY|subaru
FUN|carowinds,cedar fair,cedar point,kings island,knotts berry farm,six flags
FWONK|f1,formula 1,formula one,motogp
FWRG|first watch
GAP|athleta,banana republic,gap,old navy,the gap
GD|general dynamics,gulfstream
GDDY|go daddy,godaddy
GEHC|ge healthcare
GEV|ge vernova
GIL|gildan,hanes,maidenform
GIS|annies mac and cheese,betty crocker,blue buffalo,cheerios,chex,chex mix,cinnamon toast crunch,cocoa puffs,haagen dazs,lucky charms,nature valley,old el paso,pillsbury,pizza rolls,totinos,trix,wheaties
GM|buick,cadillac,camaro,chevrolet,chevy,corvette,escalade,gmc,silverado
GME|game stop,gamestop
GO|grocery outlet
GOLF|acushnet,foot joy,footjoy,pro v1,pro v1s,scotty cameron,titleist,vokey
GOOGL|android,chrome,chromebook,chromebooks,deepmind,fitbit,gemini,gmail,google,google chrome,google cloud,google maps,google pixel,nest,pixel,pixel phones,waymo,waze,youtube,youtube tv
GPC|napa,napa auto parts
GPN|global payments,worldpay
GPRO|go pro,gopro
GRMN|garmin
GS|goldman,goldman sachs
GSK|advair,shingrix
GT|goodyear
GWW|grainger
H|andaz,grand hyatt,hyatt,park hyatt
HAS|dungeons and dragons,magic the gathering,monopoly,my little pony,nerf,nerf guns,peppa pig,play doh,transformers
HD|home depot,the home depot
HEINY|dos equis,heineken
HELE|hydro flask,osprey backpacks,oxo
HESAY|birkin,birkin bags,hermes
HII|newport news shipbuilding
HIMS|hers,hims,hims and hers
HLN|advil,centrum,chapstick,emergen c,excedrin,flonase,sensodyne,theraflu,tums
HLT|doubletree,embassy suites,hampton inn,hilton,hilton garden inn,homewood suites,waldorf astoria
HMC|acura,honda,honda civic
HNST|honest company,the honest company
HOG|harley,harley davidson
HONA|honeywell aerospace
HPE|hewlett packard enterprise,juniper networks
HPQ|hewlett packard,hp,hyperx
HRB|h and r block,h r block
HRL|applegate,jennie o,planters,skippy,spam
HSY|hershey,hersheys,hersheys kisses,ice breakers,jolly rancher,jolly ranchers,kit kat,kit kats,reeses,reeses cups,skinny pop,skinnypop,twizzlers
HTZ|hertz
IBKR|interactive brokers
ICE|new york stock exchange,nyse,the new york stock exchange
IHG|candlewood suites,crowne plaza,holiday inn,holiday inn express,intercontinental,kimpton
INTU|credit karma,mailchimp,quickbooks,turbo tax,turbotax
IONQ|ion q
ISRG|da vinci robot,da vinci surgical robot
IVZ|invesco
JACK|jack in the box
JBLU|jet blue,jetblue
JMKE|jersey mikes
JNJ|acuvue,darzalex,johnson and johnson,stelara,tremfya
JPM|chase,chase bank,first republic,jp morgan chase
KDP|7up,a and w root beer,canada dry,dr pepper,green mountain coffee,k cups,keurig,motts,seven up,snapple
KHC|a1 sauce,capri sun,heinz,heinz ketchup,jell o,jello,kool aid,kraft,kraft mac and cheese,lunchables,maxwell house,ore ida,oscar mayer,philadelphia cream cheese,velveeta
KKR|kkr
KLAR|klarna
KMB|aveeno,band aid,band aids,benadryl,cottonelle,depends,huggies,johnsons baby,johnsons baby shampoo,kenvue,kleenex,kotex,listerine,motrin,neutrogena,nicorette,pull ups diapers,rogaine,scott toilet paper,sudafed,tylenol,visine,zyrtec
KMX|car max,carmax
KO|body armor,bodyarmor,coca cola,coke,coke zero,dasani,diet coke,fairlife,fanta,minute maid,powerade,simply orange,smart water,smartwater,sprite,topo chico,vitamin water,vitaminwater
KR|dillons,food 4 less,fred meyer,frys food,harris teeter,king soopers,kroger,marianos,ralphs,smiths food
KSS|kohls
KTB|helly hansen,lee jeans,wrangler
LCID|lucid,lucid motors
LEN|lennar
LEVI|levi strauss,levis
LH|labcorp
LII|lennox
LLY|cialis,eli lilly,foundayo,mounjaro,prozac,trulicity,zepbound
LMND|lemonade,lemonade insurance
LMT|lockheed,lockheed martin,sikorsky
LNVGY|lenovo
LOGI|logitech
LOW|lowes
LRLCY|cerave,garnier,kiehls,la roche posay,lancome,loreal,maybelline,nyx cosmetics,redken,urban decay
LTH|life time fitness,lifetime fitness
LUCK|amf bowling,lucky strike,lucky strike bowling
LULU|lulu lemon,lululemon
LUV|southwest,southwest airlines
LVMUY|bulgari,celine,christian dior,dior,dom perignon,fendi,givenchy,hennessy,hublot,louis vuitton,lvmh,moet,moet and chandon,sephora,tag heuer,tiffany,tiffany and co,tiffanys,veuve clicquot
LVS|las vegas sands,marina bay sands
LYFT|lyft
LYV|live nation,ticketmaster
M|bloomingdales,bluemercury,macys
MANU|man u,man united,manchester united
MAR|courtyard by marriott,fairfield inn,marriott,marriott bonvoy,residence inn,ritz carlton,sheraton,springhill suites,st regis,the ritz,the ritz carlton,westin
MAS|behr,behr paint,delta faucet
MAT|american girl,barbie,barbies,fisher price,hot wheels,matchbox,uno
MBGYY|mercedes,mercedes benz
MCD|big mac,mcdonalds,mickey ds
MDLZ|cadbury,chips ahoy,clif bar,clif bars,nutter butter,oreo,oreos,ritz,ritz crackers,sour patch kids,swedish fish,toblerone,trident gum,triscuit,triscuits,wheat thins
META|facebook,facebook messenger,instagram,messenger,meta quest,oculus,threads,whatsapp
MGDDY|michelin
MGM|aria,bellagio,bet mgm,betmgm,mandalay bay,mgm grand,mgm resorts,the bellagio
MICC|ben and jerrys,breyers,good humor,klondike,klondike bars,magnum ice cream,popsicle,popsicles,talenti
MKC|cholula,franks red hot,franks redhot,frenchs,frenchs mustard,lawrys,mccormick,old bay
MKTAY|makita
MMM|3m,command strips,post it notes,post its,scotch brite,scotch tape
MNST|bang energy,monster,monster energy,monster energy drinks
MO|altria,marlboro,marlboros
MPC|marathon petroleum
MRK|gardasil,januvia,keytruda
MRNA|moderna
MS|e trade,eaton vance,etrade,morgan stanley
MSFT|activision,activision blizzard,azure,bethesda,bing,blizzard,call of duty,candy crush,diablo,github,halo,linkedin,microsoft excel,microsoft office,microsoft teams,minecraft,onedrive,outlook,overwatch,skype,skyrim,surface,windows,world of warcraft,xbox
MSGE|madison square garden,radio city music hall,the rockettes
MSGK|knicks,new york knicks,the knicks
MSGR|new york rangers
MSTR|microstrategy,strategy
MTCH|hinge,matchcom,okcupid,plenty of fish,tinder
MTN|breckenridge,epic pass,park city mountain,the epic pass,vail,vail resorts
MUSA|murphy usa
MZDAY|mazda
NCLH|norwegian cruise line,norwegian cruise lines
NDAQ|the nasdaq exchange
NEE|florida power and light,nextera
NFLX|netflix
NKE|air force ones,air jordan,air jordans,converse,jordan brand,jordans,nike
NOC|northrop
NSANY|infiniti,nissan
NSRGY|coffee mate,digiorno,gerber,hot pockets,lean cuisine,nescafe,nespresso,nesquik,nestle,perrier,purina,san pellegrino,stouffers,toll house
NTDOY|mario kart,nintendo,nintendo switch,super mario,zelda
NU|nubank
NVDA|cuda,geforce,geforce now
NVO|novo nordisk,ozempic,rybelsus,saxenda,wegovy
NWL|coleman,crock pot,elmers,elmers glue,graco,mr coffee,paper mate,rubbermaid,sharpie,sharpies,yankee candle
NWSA|barrons,dow jones newswires,harpercollins,marketwatch,new york post,realtorcom,the wall street journal,wall street journal,wsj
NXH|bed bath and beyond,buybuy baby,overstock
NYT|new york times,the athletic,the new york times,wirecutter,wordle
O|realty income
OLLI|ollies,ollies bargain outlet
ONON|on cloud,on cloud shoes,on clouds,on holding,on running,on shoes
OPEN|open door,opendoor
ORCL|cerner,java,netsuite
ORLY|o reilly auto parts,oreilly auto parts,oreillys
OTIS|otis elevator,otis elevators
OTLY|oatly
PANW|cyberark,palo alto
PDD|pinduoduo,temu
PEP|aquafina,cheetos,doritos,frito lay,fritos,gatorade,lays,lays chips,mountain dew,pepsi,poppi,quaker,quaker oats,ruffles,starry,tostitos
PFE|lipitor,paxlovid,pfizer,prevnar,viagra
PG|bounty,bounty paper towels,braun,cascade,charmin,crest,dawn,dawn dish soap,dayquil,downy,febreze,gain detergent,gillette,head and shoulders,metamucil,mr clean,native deodorant,nyquil,olay,old spice,oral b,pampers,pantene,pepto bismol,swiffer,tampax,tide,tide pods,vicks
PGR|progressive,progressive insurance
PHM|centex,del webb,pulte,pulte homes
PII|polaris
PINS|pinterest
PLAY|dave and busters
PLNT|planet fitness
PLTR|foundry,palantir
PM|iqos,philip morris,zyn,zyns
PODD|omnipod
POOL|pool corp
POST|fruity pebbles,grape nuts,honey bunches of oats
PPRUY|balenciaga,bottega veneta,gucci,kering,saint laurent,yves saint laurent
PRDSY|miu miu,prada,versace
PRKS|busch gardens,sea world,seaworld
PRNDY|absolut,absolut vodka,chivas regal,jameson,malibu rum
PSA|public storage
PSNY|polestar
PSX|phillips 66
PTON|peloton
PUMSY|cobra,cobra golf,puma
PVH|calvin klein,tommy hilfiger
PYPL|paypal,venmo
PZZA|papa johns
QCOM|qualcomm,snapdragon
QSR|burger king,firehouse subs,popeyes,tim hortons
RACE|ferrari
RBGLY|airborne,durex,enfamil,lysol,mucinex
RBLX|roblox
RCL|celebrity cruises,icon of the seas,royal caribbean
RDDT|reddit
REAX|re max,remax
RGR|ruger
RH|restoration hardware
RIVN|rivian
RKT|mr cooper,quicken loans,redfin,rocket money,rocket mortgage
RL|polo ralph lauren,ralph lauren
ROL|orkin,rollins
ROOT|root insurance
ROST|ross,ross dress for less
RRGB|red robin
RTO|terminix
RTX|collins aerospace,pratt and whitney,raytheon
RYCEY|rolls royce
SAM|angry orchard,boston beer,dogfish head,sam adams,samuel adams,truly,twisted tea
SAP|sap
SATS|boost mobile,dish,dish network,hughesnet,sling,sling tv
SBUX|starbucks
SCHW|charles schwab,td ameritrade,think or swim,thinkorswim
SE|garena,sea limited,shopee
SFM|sprouts,sprouts farmers market
SG|sweet green,sweetgreen
SGI|mattress firm,sealy,tempur pedic,tempurpedic
SHAK|shake shack
SHEL|jiffy lube,pennzoil,shell,shell oil
SHOO|steve madden
SHW|krylon,minwax,sherwin williams,valspar
SIEGY|siemens
SIG|blue nile,jared,kay jewelers,zales
SIRI|pandora radio,sirius,siriusxm
SJM|cafe bustelo,ding dongs,folgers,hostess,jif,meow mix,milk bone,smuckers,twinkie,twinkies,uncrustables
SKYD|adult swim,animal planet,batman,bet,bleacher report,cartoon network,cbs,cbs news,cbs sports,cnn,comedy central,dc comics,discovery channel,discovery plus,food network,harry potter,hbo,hbo max,hgtv,mtv,nickelodeon,paramount,paramount pictures,paramount plus,pluto tv,showtime,skydance,south park,spongebob,superman,tbs,tlc,tnt,top gun,warner bros,warner bros discovery,warner brothers,warner brothers discovery,yellowstone
SMG|miracle gro,ortho,scotts lawn care,scotts miracle gro
SMPL|atkins,quest bars,quest nutrition
SN|ninja,ninja blenders,shark,shark ninja,shark vacuums
SNAP|snap chat,snapchat
SNDK|san disk,sandisk
SNY|dupixent,lantus,sanofi
SO|georgia power,southern company
SONO|sonos
SONY|bungie,columbia pictures,crunchyroll,play station,playstation,ps 5,ps5
SPCX|elon musks ai company,elon musks rocket company,elons ai company,elons rocket company,elons space company,falcon 9,grok,space x,spacex,starlink,starship,twitter,x ai,xai
SPG|simon malls,simon property
SPHR|sphere,the las vegas sphere,the sphere
SSNLF|samsung
STLA|alfa romeo,chrysler,dodge,fiat,jeep,maserati,ram trucks,stellantis
STT|state street
STX|seagate
STZ|corona,corona beer,modelo,pacifico
SUN|sunoco
SVNDY|7 eleven,seven eleven,speedway gas
SWBI|smith and wesson
SWK|black and decker,craftsman,dewalt,stanley tools
T|at and t,cricket wireless
TAP|blue moon,coors,coors light,keystone light,miller light,miller lite,molson
TCEHY|league of legends,riot games,tencent,wechat
TDOC|better help,betterhelp,teladoc
TEAM|atlassian,confluence,jira,loom,trello
TGT|shipt,target
THO|airstream,jayco,thor motor coach
TJX|home goods,homegoods,marshalls,sierra trading post,t j maxx,tj maxx,tjmaxx
TKO|the ufc,ufc,wrestlemania,wwe
TM|4runner,camry,corolla,lexus,prius,tacoma,toyota
TMUS|metro by t mobile,mint mobile,sprint,t mobile
TOL|toll brothers
TOST|toast
TPR|coach,kate spade
TREX|trex
TRIP|trip advisor,tripadvisor,viator
TRU|transunion
TSCO|petsense,tractor supply,tractor supply company
TSLA|cybertruck,elon musks car company,elons car company,model 3,model s,model y,optimus,powerwall,robotaxi,superchargers
TSN|ball park franks,ball park hot dogs,hillshire farm,jimmy dean,tyson,tyson chicken
TT|trane
TTC|exmark,toro
TTNDY|hoover,milwaukee tool,milwaukee tools,ryobi
TTWO|borderlands,grand theft auto,gta,gta 6,gta six,nba 2k,red dead redemption,rockstar games,zynga
TXRH|texas roadhouse
UAA|under armor,under armour
UAL|united airlines
UBER|postmates,uber,uber eats,ubereats
UHAL|u haul,uhaul
UL|axe,axe body spray,degree deodorant,dermalogica,dove,dove soap,hellmanns,hellmans,knorr,liquid i v,liquid iv,nutrafol,tresemme,vaseline
ULCC|frontier airlines
ULTA|ulta,ulta beauty
UNH|optum,united healthcare,unitedhealthcare
UPS|the ups store
URBN|anthropologie,free people,nuuly,urban outfitters
URI|united rentals
VFC|altra,north face,smartwool,the north face,timberland,timberlands,v f corp,v f corporation,vans,vf corp,vf corporation
VICI|vici
VIK|viking cruises,viking river cruises
VITL|vital farms
VRTX|trikafta
VSNT|cnbc,fandango,golf channel,golf now,golfnow,ms now,msnbc,rotten tomatoes,syfy,the golf channel,usa network
VSXY|victorias secret
VWAGY|audi,bentley,ducati,lamborghini,volkswagen,vw
VZ|fios,frontier internet,straight talk,tracfone,verizon fios
W|wayfair
WDC|western digital
WELL|welltower
WEN|wendys
WGO|winnebago
WH|days inn,la quinta,ramada,super 8,wyndham
WHR|amana,kitchenaid,maytag,whirlpool
WING|wing stop,wingstop
WM|waste management
WMG|atlantic records,warner music
WMT|sams,sams club,vizio,walmart
WOOF|petco
WRBY|warby parker
WSM|pottery barn,west elm,williams sonoma
WU|western union
WW|weight watchers,weightwatchers
WWW|merrell,saucony,wolverine boots
WYNN|encore las vegas,wynn las vegas
XOM|exxon,exxon mobil,exxonmobil,mobil
XYZ|afterpay,cash app,cashapp,square,tidal
YELP|yelp
YETI|yeti,yeti coolers
YUM|habit burger,kentucky fried chicken,kfc,taco bell
Z|streeteasy,trulia,zillow
"""
RUNS = """
AAPL|john ternus,steve jobs,tim cook
ABNB|brian chesky
AMD|lisa su
AMZN|andy jassy,bezos,jeff bezos
ANT|daniela amodei,dario amodei
ARKK|cathie wood
AVGO|hock tan
BAC|brian moynihan
BLK|larry fink
BRK.B|buffett,charlie munger,greg abel,warren buffet,warren buffett
BX|stephen schwarzman,steve schwarzman
C|jane fraser
CMG|steve ells
COIN|brian armstrong
CRM|marc benioff
DELL|michael dell
DIS|josh damaro,walt disney
DJT|donald trump,trump
ELF|hailey bieber
F|henry ford,jim farley
GM|mary barra
GME|ryan cohen
GOOGL|larry page,sergey brin,sundar pichai
GS|david solomon
HOOD|vlad tenev
INTC|lip bu tan
IONQ|niccolo de masi
JPM|dimon,jamie dimon
META|mark zuckerberg,zuck,zuckerberg
MS|ted pick
MSFT|bill gates,satya nadella
MSTR|michael saylor,saylor
NFLX|reed hastings,ted sarandos
NKE|elliott hill,phil knight
NVDA|jensen,jensen huang
ORCL|larry ellison
PLTR|alex karp,peter thiel
RIVN|r j scaringe,rj scaringe
SBUX|brian niccol,howard schultz
SHOP|tobi lutke
SKYD|david ellison
SMCI|charles liang
SPOT|daniel ek
TKO|dana white,vince mcmahon
TSLA|elon,elon musk,musk
UBER|dara khosrowshahi
WMT|sam walton,the walton family,the waltons
XYZ|jack dorsey
"""
THEMES = """
AGG|aggregate bonds,bond market,core bonds,the agg
AIQ|ai etf,ai stocks,artificial intelligence etf
ARGT|argentina,argentina etf
ARKG|ark genomic,ark genomics
ARKK|ark,ark innovation,ark innovation etf
ARKW|ark next generation internet
AVUV|avantis small cap value
BALT|defined wealth shield,innovator defined wealth shield
BAPR|april buffer,buffer april,innovator april buffer
BAUG|august buffer,buffer august,innovator august buffer
BDEC|buffer december,december buffer,innovator december buffer
BFEB|buffer february,february buffer,innovator february buffer
BIL|t bills,treasury bills
BJAN|buffer january,innovator january buffer,january buffer
BJUL|buffer july,innovator july buffer,july buffer
BJUN|buffer june,innovator june buffer,june buffer
BLOK|blockchain etf,blockchain stocks
BMAR|buffer march,innovator march buffer,march buffer
BMAY|buffer may,innovator may buffer,may buffer
BND|total bond market,vanguard total bond
BNOV|buffer november,innovator november buffer,november buffer
BOCT|buffer october,innovator october buffer,october buffer
BOTZ|robotics,robotics etf,robotics stocks
BSEP|buffer september,innovator september buffer,september buffer
BUFD|laddered deep buffer,laddered deep buffer etf
BUFF|innovator laddered buffer,laddered power buffer,laddered power buffer etf
BUFR|buffer etf,buffer etfs,first trust laddered buffer,ft vest laddered buffer,laddered buffer,laddered buffer etf
CALF|small cap cash cows
CIBR|cyber security stocks,cybersecurity,cybersecurity etf,cybersecurity stocks
COPX|copper miners
COWZ|cash cows,pacer cash cows
DAPR|april deep buffer,deep buffer april,first trust april deep buffer,first trust deep buffer april,ft vest april deep buffer,ft vest deep buffer april
DAUG|august deep buffer,deep buffer august,first trust august deep buffer,first trust deep buffer august,ft vest august deep buffer,ft vest deep buffer august
DBA|agriculture,agriculture etf
DBC|commodities,commodities etf,commodity etf
DDEC|december deep buffer,deep buffer december,first trust december deep buffer,first trust deep buffer december,ft vest december deep buffer,ft vest deep buffer december
DFAC|dfa us core
DFEB|deep buffer february,february deep buffer,first trust deep buffer february,first trust february deep buffer,ft vest deep buffer february,ft vest february deep buffer
DIA|dow etf
DJAN|deep buffer january,first trust deep buffer january,first trust january deep buffer,ft vest deep buffer january,ft vest january deep buffer,january deep buffer
DJUL|deep buffer july,first trust deep buffer july,first trust july deep buffer,ft vest deep buffer july,ft vest july deep buffer,july deep buffer
DJUN|deep buffer june,first trust deep buffer june,first trust june deep buffer,ft vest deep buffer june,ft vest june deep buffer,june deep buffer
DMAR|deep buffer march,first trust deep buffer march,first trust march deep buffer,ft vest deep buffer march,ft vest march deep buffer,march deep buffer
DMAY|deep buffer may,first trust deep buffer may,first trust may deep buffer,ft vest deep buffer may,ft vest may deep buffer,may deep buffer
DNOV|deep buffer november,first trust deep buffer november,first trust november deep buffer,ft vest deep buffer november,ft vest november deep buffer,november deep buffer
DOCT|deep buffer october,first trust deep buffer october,first trust october deep buffer,ft vest deep buffer october,ft vest october deep buffer,october deep buffer
DSEP|deep buffer september,first trust deep buffer september,first trust september deep buffer,ft vest deep buffer september,ft vest september deep buffer,september deep buffer
EEM|emerging market stocks,emerging markets
EFA|eafe
EIS|israel
EMB|emerging market bonds
EPOL|poland
ETHA|ethereum etf
EWA|australia
EWC|canada
EWG|germany,germany etf
EWI|italy
EWJ|japan,japan etf,japanese stocks
EWL|switzerland
EWP|spain
EWQ|france
EWT|taiwan,taiwan etf
EWU|the uk,uk etf,united kingdom
EWW|mexico,mexico etf
EWY|korea,korea etf,south korea
EWZ|brazil,brazil etf,brazilian stocks
FAPR|first trust april buffer,first trust buffer april,ft april buffer,ft vest april buffer,ft vest buffer april
FAUG|first trust august buffer,first trust buffer august,ft august buffer,ft vest august buffer,ft vest buffer august
FBTC|fidelity bitcoin etf
FDEC|first trust buffer december,first trust december buffer,ft december buffer,ft vest buffer december,ft vest december buffer
FFEB|first trust buffer february,first trust february buffer,ft february buffer,ft vest buffer february,ft vest february buffer
FINX|fintech etf,fintech stocks
FJAN|first trust buffer january,first trust january buffer,ft january buffer,ft vest buffer january,ft vest january buffer
FJUL|first trust buffer july,first trust july buffer,ft july buffer,ft vest buffer july,ft vest july buffer
FJUN|first trust buffer june,first trust june buffer,ft june buffer,ft vest buffer june,ft vest june buffer
FMAR|first trust buffer march,first trust march buffer,ft march buffer,ft vest buffer march,ft vest march buffer
FMAY|first trust buffer may,first trust may buffer,ft may buffer,ft vest buffer may,ft vest may buffer
FNOV|first trust buffer november,first trust november buffer,ft november buffer,ft vest buffer november,ft vest november buffer
FOCT|first trust buffer october,first trust october buffer,ft october buffer,ft vest buffer october,ft vest october buffer
FSEP|first trust buffer september,first trust september buffer,ft september buffer,ft vest buffer september,ft vest september buffer
FXI|china,china etf,china large caps,chinese stocks
GAPR|april moderate buffer,first trust april moderate buffer,ft vest april moderate buffer,moderate buffer april
GAUG|august moderate buffer,first trust august moderate buffer,ft vest august moderate buffer,moderate buffer august
GBTC|grayscale bitcoin
GDEC|december moderate buffer,first trust december moderate buffer,ft vest december moderate buffer,moderate buffer december
GDX|gold miners,gold miners etf,gold mining stocks,gold stocks
GDXJ|junior gold miners,junior miners
GFEB|february moderate buffer,first trust february moderate buffer,ft vest february moderate buffer,moderate buffer february
GJAN|first trust january moderate buffer,ft vest january moderate buffer,january moderate buffer,moderate buffer january
GJUL|first trust july moderate buffer,ft vest july moderate buffer,july moderate buffer,moderate buffer july
GJUN|first trust june moderate buffer,ft vest june moderate buffer,june moderate buffer,moderate buffer june
GLD|gold etf
GMAR|first trust march moderate buffer,ft vest march moderate buffer,march moderate buffer,moderate buffer march
GMAY|first trust may moderate buffer,ft vest may moderate buffer,may moderate buffer,moderate buffer may
GNOV|first trust november moderate buffer,ft vest november moderate buffer,moderate buffer november,november moderate buffer
GOCT|first trust october moderate buffer,ft vest october moderate buffer,moderate buffer october,october moderate buffer
GREK|greece
GSEP|first trust september moderate buffer,ft vest september moderate buffer,moderate buffer september,september moderate buffer
HYG|high yield,high yield bonds,high yield etf,junk bonds
IBB|ishares biotech
IBIT|bitcoin etf,ishares bitcoin
ICLN|clean energy,clean energy etf
IEF|intermediate treasuries,seven to ten year treasuries
IGV|software etf,software sector,software stocks
IJH|mid cap stocks,mid caps
INDA|india,india etf,indian stocks
ITA|aerospace and defense,defense etf,defense stocks
ITB|ishares home construction
IVV|ishares s and p 500
IWM|russell 2000 etf,small cap etf
JEPI|jepi,jp morgan equity premium income
JEPQ|jepq,jp morgan nasdaq equity premium income
JETS|airline etf,airline stocks,airlines,airlines etf
KAPR|april small cap power buffer,innovator april small cap power buffer,small cap power buffer april
KAUG|august small cap power buffer,innovator august small cap power buffer,small cap power buffer august
KBE|bank etf,banks
KDEC|december small cap power buffer,innovator december small cap power buffer,small cap power buffer december
KFEB|february small cap power buffer,innovator february small cap power buffer,small cap power buffer february
KJAN|innovator january small cap power buffer,january small cap power buffer,small cap power buffer january
KJUL|innovator july small cap power buffer,july small cap power buffer,small cap power buffer july
KJUN|innovator june small cap power buffer,june small cap power buffer,small cap power buffer june
KMAR|innovator march small cap power buffer,march small cap power buffer,small cap power buffer march
KMAY|innovator may small cap power buffer,may small cap power buffer,small cap power buffer may
KNOV|innovator november small cap power buffer,november small cap power buffer,small cap power buffer november
KOCT|innovator october small cap power buffer,october small cap power buffer,small cap power buffer october
KRE|regional bank etf,regional banks,regional banks etf
KSA|saudi arabia
KSEP|innovator september small cap power buffer,september small cap power buffer,small cap power buffer september
KWEB|china internet,china tech,chinese internet stocks
LIT|lithium,lithium etf,lithium stocks
LQD|corporate bonds,investment grade,investment grade bonds
MAGS|mag 7,mag seven,magnificent seven,the mag 7,the mag seven,the magnificent seven
MBB|mortgage backed securities
MOAT|moat etf,wide moat
MSOS|cannabis etf,cannabis stocks,marijuana stocks,weed stocks
MTUM|momentum etf,momentum stocks
MUB|muni bonds,municipal bonds,munis
NLR|nuclear energy,nuclear etf,nuclear stocks
NVDL|leveraged nvidia,two x nvidia
OIH|oil service stocks,oil services
PAPR|april power buffer,innovator april power buffer,innovator power buffer april,power buffer april
PAUG|august power buffer,innovator august power buffer,innovator power buffer august,power buffer august
PAVE|infrastructure etf,infrastructure stocks
PDEC|december power buffer,innovator december power buffer,innovator power buffer december,power buffer december
PFEB|february power buffer,innovator february power buffer,innovator power buffer february,power buffer february
PFF|preferred stocks,preferreds
PJAN|innovator january power buffer,innovator power buffer january,january power buffer,power buffer january
PJUL|innovator july power buffer,innovator power buffer july,july power buffer,power buffer july
PJUN|innovator june power buffer,innovator power buffer june,june power buffer,power buffer june
PMAR|innovator march power buffer,innovator power buffer march,march power buffer,power buffer march
PMAY|innovator may power buffer,innovator power buffer may,may power buffer,power buffer may
PNOV|innovator november power buffer,innovator power buffer november,november power buffer,power buffer november
POCT|innovator october power buffer,innovator power buffer october,october power buffer,power buffer october
PSEP|innovator power buffer september,innovator september power buffer,power buffer september,september power buffer
QQQ|invesco qqq,nasdaq 100 etf,nasdaq etf,the qs,triple qs
QQQM|qqqm
QTUM|quantum computing etf,quantum computing stocks,quantum etf,quantum stocks
QUAL|quality etf,quality stocks
QYLD|nasdaq covered call etf
REMX|rare earth metals,rare earth stocks,rare earths
RSP|equal weight,equal weight s and p,equal weight s and p 500,equal weighted s and p 500
SCHD|dividend etf,dividend stocks,schwab dividend etf
SCHG|schwab growth
SGOV|zero to three month treasuries
SH|inverse s and p,inverse s and p 500,short s and p
SHY|short term bonds,short term treasuries
SIL|silver miners,silver mining stocks,silver stocks
SKYY|cloud computing etf,cloud stocks
SLV|silver etf
SLX|steel stocks
SMH|chip etf,chip stocks,chips,semiconductor etf,semiconductor stocks,semiconductors,semis
SOXL|leveraged semis,three x semis,triple leveraged semis
SOXX|ishares semiconductor etf,soxx
SPXL|three x s and p,triple leveraged s and p
SPXS|spxs
SPXU|three x inverse s and p,triple inverse s and p
SPYI|neos s and p high income,spyi
SPYM|spym
SQQQ|inverse nasdaq,three x inverse nasdaq,triple inverse nasdaq
TAN|solar etf,solar stocks
TIP|inflation protected bonds,tips etf
TLT|20 year bond etf,20 year treasuries,20 year treasury etf,long bond etf,long bonds,long term bonds,long term treasuries,treasury bonds,twenty year bond etf,twenty year treasuries,twenty year treasury etf
TQQQ|leveraged nasdaq,three x nasdaq,triple leveraged nasdaq
TSLL|leveraged tesla,two x tesla
TUR|turkey
UAPR|april ultra buffer,innovator april ultra buffer,innovator ultra buffer april,ultra buffer april
UAUG|august ultra buffer,innovator august ultra buffer,innovator ultra buffer august,ultra buffer august
UDEC|december ultra buffer,innovator december ultra buffer,innovator ultra buffer december,ultra buffer december
UFEB|february ultra buffer,innovator february ultra buffer,innovator ultra buffer february,ultra buffer february
UFO|space etf,space stocks
UJAN|innovator january ultra buffer,innovator ultra buffer january,january ultra buffer,ultra buffer january
UJUL|innovator july ultra buffer,innovator ultra buffer july,july ultra buffer,ultra buffer july
UJUN|innovator june ultra buffer,innovator ultra buffer june,june ultra buffer,ultra buffer june
UMAR|innovator march ultra buffer,innovator ultra buffer march,march ultra buffer,ultra buffer march
UMAY|innovator may ultra buffer,innovator ultra buffer may,may ultra buffer,ultra buffer may
UNG|nat gas etf,natural gas etf
UNOV|innovator november ultra buffer,innovator ultra buffer november,november ultra buffer,ultra buffer november
UOCT|innovator october ultra buffer,innovator ultra buffer october,october ultra buffer,ultra buffer october
UPRO|upro
URA|uranium,uranium etf,uranium stocks
USEP|innovator september ultra buffer,innovator ultra buffer september,september ultra buffer,ultra buffer september
USMV|low volatility,low volatility etf,min vol
USO|oil etf
UUP|dollar etf
UVXY|leveraged vix,uvxy
VEA|developed markets
VGK|europe,europe etf,european stocks
VNM|vietnam
VNQ|reit etf,vanguard real estate
VOO|vanguard s and p,vanguard s and p 500
VT|total world stock,vanguard total world
VTI|total market,total stock market,vanguard total stock market
VTV|value etf,value stocks
VUG|growth etf,growth stocks
VWO|vanguard emerging markets
VXUS|international stocks,total international,vanguard total international
VXX|vix etf,volatility etf
VYM|high dividend,vanguard high dividend
XAPR|april enhance and moderate buffer,ft vest april enhance and moderate buffer
XAUG|august enhance and moderate buffer,ft vest august enhance and moderate buffer
XBI|biotech,biotech etf,biotech stocks,biotechs
XDEC|december enhance and moderate buffer,ft vest december enhance and moderate buffer
XFEB|february enhance and moderate buffer,ft vest february enhance and moderate buffer
XHB|home builders,homebuilder stocks,homebuilders
XJAN|ft vest january enhance and moderate buffer,january enhance and moderate buffer
XJUL|ft vest july enhance and moderate buffer,july enhance and moderate buffer
XJUN|ft vest june enhance and moderate buffer,june enhance and moderate buffer
XLB|basic materials,materials sector
XLC|communication services,communications sector
XLE|energy etf,energy sector,energy stocks,oil stocks
XLF|bank stocks,financial sector,financial stocks,financials
XLI|industrial sector,industrial stocks,industrials
XLK|big tech,tech etf,tech sector,tech stocks,technology sector,the tech etf
XLP|consumer staples,consumer staples sector,staples sector
XLRE|real estate sector,real estate stocks,reits
XLU|utilities,utilities sector,utility stocks
XLV|health care sector,health care stocks,healthcare etf,healthcare sector,healthcare stocks
XLY|consumer discretionary,consumer discretionary sector,discretionary sector
XMAR|ft vest march enhance and moderate buffer,march enhance and moderate buffer
XMAY|ft vest may enhance and moderate buffer,may enhance and moderate buffer
XNOV|ft vest november enhance and moderate buffer,november enhance and moderate buffer
XOCT|ft vest october enhance and moderate buffer,october enhance and moderate buffer
XOP|oil and gas,oil and gas etf
XRT|retail etf,retail sector,retail stocks
XSEP|ft vest september enhance and moderate buffer,september enhance and moderate buffer
XYLD|s and p covered call etf
"""
NAMES = """
A|Agilent Technologies
AA|Alcoa
AACG|ATA Creativity Global
AADX|Applied Aerospace & Defense
AAL|American Airlines Group
AAME|Atlantic American
AAMI|Acadian Asset Management
AAOI|Applied Optoelectronics
AAON|AAON
AAP|Advance Auto Parts
AAPG|Ascentage Pharma Group International
AAPL|Apple
AARD|Aardvark Therapeutics
AASE|Agassi Sports Entertainment
AAT|American Assets
AAUC|Allied Gold
ABAT|American Battery Technology
ABBV|AbbVie
ABCB|Ameris
ABCL|AbCellera Biologics
ABEO|Abeona Therapeutics
ABEV|Ambev
ABG|Asbury Automotive Group
ABLV|Able View Global
ABM|ABM Industries
ABNB|Airbnb
ABOS|Acumen Pharmaceuticals
ABR|Arbor Realty
ABSI|Absci
ABT|Abbott Laboratories
ABTC|American Bitcoin
ABTS|Abits Group
ABUS|Arbutus Biopharma
ABVC|ABVC BioPharma
ABVX|Abivax
ABX|Abacus Global Management
ACAD|ACADIA Pharmaceuticals
ACB|Aurora Cannabis
ACCL|Acco Group Holdings
ACCO|Acco Brands
ACCS|ACCESS Newswire
ACCV|Accelevation Holdings
ACDC|ProFrac Holding
ACEL|Accel Entertainment
ACET|Adicet Bio
ACFN|Acorn Energy
ACGL|Arch Capital Group
ACHC|Acadia Healthcare
ACHR|Archer Aviation
ACI|Albertsons
ACIC|American Coastal Insurance
ACIU|AC Immune
ACIW|ACI Worldwide
ACLS|Axcelis Technologies
ACM|AECOM
ACMR|ACM Research
ACN|Accenture
ACNB|ACNB
ACNT|Ascent Industries
ACOG|Alpha Cognition
ACON|Aclarion
ACP|abrdn Income Credit Strategies Fund
ACR|ACRES Commercial Realty
ACRE|Ares Commercial Real Estate
ACRS|Aclaris Therapeutics
ACRV|Acrivon Therapeutics
ACT|Enact Holdings
ACTG|Acacia Research
ACTU|Actuate Therapeutics
ACU|Acme United
ACV|Virtus Diversified Income & Convertible Fund
ACXP|Acurx Pharmaceuticals
AD|Array Digital Infrastructure
ADAG|Adagene
ADAM|Adamas
ADBE|Adobe
ADBT|Advasa Holdings
ADC|Agree Realty
ADCT|ADC Therapeutics
ADDYY|Adidas
ADEA|Adeia
ADGM|Adagio Medical Holdings
ADI|Analog Devices
ADIG|ADI Global Distribution
ADM|Archer-Daniels-Midland
ADMA|ADMA Biologics
ADNT|Adient
ADP|Automatic Data Processing
ADPT|Adaptive Biotechnologies
ADRNY|Ahold Delhaize
ADRX|ADARx Pharmaceuticals
ADSE|ADS-TEC Energy
ADSK|Autodesk
ADT|ADT
ADTN|ADTRAN Holdings
ADUR|Aduro Clean Technologies
ADUS|Addus HomeCare
ADV|Advantage Solutions
ADVB|Advanced Biomed
ADX|Adams Diversified Equity Fund
ADXN|Addex Therapeutics
AEBI|Aebi Schmidt Holding
AEC|Anfield Energy
AEE|Ameren
AEF|abrdn Emerging Markets ex-China Fund
AEG|Aegon Ltd. New York
AEHL|Antelope Enterprise Holdings
AEHR|Aehr Test Systems
AEI|Alset
AEIS|Advanced Energy Industries
AEM|Agnico Eagle Mines
AEMD|Aethlon Medical
AENT|Alliance Entertainment Holding
AEO|American Eagle Outfitters
AEON|AEON Biopharma
AEP|American Electric Power
AER|AerCap Holdings
AERO|Grupo Aeromexico
AERT|Aeries Technology
AESI|Atlas Energy Solutions
AETR|Aetherion Technologies
AEVA|Aeva Technologies
AEYE|AudioEye
AFB|AllianceBernstein National Municipal Income Fund
AFCG|Advanced Flower Capital
AFG|American Financial Group
AFL|AFLAC
AFRI|Forafric Global
AFRM|Affirm Holdings
AFYA|Afya
AG|First Majestic Silver
AGBK|AGI
AGCC|Agencia Comercial Spirits
AGCO|AGCO
AGD|abrdn Global Dynamic Dividend Fund
AGEN|Agenus
AGI|Alamos Gold
AGIG|Abundia Global Impact Group
AGIO|Agios Pharmaceuticals
AGL|agilon health
AGLT|Agility Robotics
AGM|Federal Agricultural Mortgage
AGMB|AgomAb Therapeutics
AGMH|AGM Group Holdings
AGNC|AGNC Investment
AGNT|AGNT
AGO|Assured Guaranty
AGPU|Axe Compute
AGRO|Adecoagro
AGRZ|Agroz
AGX|Argan
AGXI|Ace Green Holdings
AGYS|Agilysys
AHCO|AdaptHealth
AHG|Akso Health Group
AHMA|Ambitions Enterprise Management Co. L.L.C
AHR|American Healthcare
AHRT|AH Realty
AI|C3.ai
AIAI|AIAI Holdings
AIB|AIB Data Centers
AIBZ|Bitzero Holdings
AIDX|20/20 Biolabs
AIFA|All In FutureTech Alliance
AIFC|AI Financial
AIFF|Firefly Neuroscience
AIFU|AIFU
AIG|American International Group
AII|American Integrity Insurance Group
AIIO|Robo.ai
AIIR|Air Global
AIM|AIM ImmunoTech
AIMD|Ainos
AIN|Albany International
AIO|Virtus Artificial Intelligence & Technology Opportunities Fund
AIOK|AI OKTO
AIOS|AIOS Tech
AIOT|PowerFleet
AIP|Arteris
AIR|AAR
AIRE|reAlpha Tech
AIRG|Airgain
AIRI|Air Industries Group
AIRJ|AirJoule Technologies
AIRO|AIRO Group Holdings
AIRS|AirSculpt Technologies
AIRT|Air T
AISP|Airship AI Holdings
AIT|Applied Industrial Technologies
AIV|Apartment Investment and Management
AIXI|XIAO-I
AIZ|Assurant
AJG|Arthur J. Gallagher
AKA|a.k.a. Brands Holding
AKAM|Akamai Technologies
AKAN|Akanda
AKBA|Akebia Therapeutics
AKO.A|Embotelladora Andina
AKR|Acadia Realty
AKTS|Aktis Oncology
AKTX|Akari Therapeutics
ALAB|Astera Labs
ALAR|Alarum Technologies
ALB|Albemarle
ALC|Alcon
ALCO|Alico
ALDX|Aldeyra Therapeutics
ALEC|Alector
ALG|Alamo Group
ALGM|Allegro MicroSystems
ALGN|Align Technology
ALGS|Aligos Therapeutics
ALGT|Allegiant Travel
ALH|Alliance Laundry Holdings
ALHC|Alignment Healthcare
ALIT|Alight
ALK|Alaska Air Group
ALKS|Alkermes
ALKT|Alkami Technology
ALL|Allstate
ALLE|Allegion
ALLO|Allogene Therapeutics
ALLR|Allarity Therapeutics
ALLT|Allot
ALLY|Ally Financial
ALM|Almonty Industries
ALMR|Alamar Biosciences
ALMS|Alumis
ALMU|Aeluma
ALNT|Allient
ALNY|Alnylam Pharmaceuticals
ALOV|Aldabra 4 Liquidity Opportunity Vehicle
ALOY|REalloys
ALP|Alpha Compute
ALPS|ALPS Group
ALRM|Alarm.com Holdings
ALRS|Alerus Financial
ALSN|Allison Transmission Holdings
ALT|Altimmune
ALTG|Alta Equipment Group
ALTI|AlTi Global
ALTO|Alto Ingredients
ALV|Autoliv
ALVO|Alvotech
ALX|Alexander's
ALXO|ALX Oncology Holdings
ALZN|Alzamend Neuro
AM|Antero Midstream
AMAL|Amalgamated Financial
AMAT|Applied Materials
AMBA|Ambarella
AMBO|Ambow Education Holding
AMBP|Ardagh Metal Packaging
AMBQ|Ambiq Micro
AMBR|Amber International Holding
AMC|AMC Entertainment Holdings
AMCI|AMC Robotics
AMCR|Amcor
AMCX|AMC Global Media
AMD|Advanced Micro Devices
AME|AMETEK
AMG|Affiliated Managers Group
AMGN|Amgen
AMH|American Homes 4 Rent
AMIX|Autonomix Medical
AMKR|Amkor Technology
AMLX|Amylyx Pharmaceuticals
AMN|AMN Healthcare Services
AMOD|Alpha Modus Holdings
AMP|Ameriprise Financial
AMPG|Amplitech Group
AMPH|Amphastar Pharmaceuticals
AMPL|Amplitude
AMPX|Amprius Technologies
AMPY|Amplify Energy
AMR|Alpha Metallurgical Resources
AMRC|Ameresco
AMRN|Amarin
AMRO|Amaero
AMRX|Amneal Pharmaceuticals
AMRZ|Amrize
AMS|American Shared Hospital Services
AMSC|American Superconductor
AMSF|AMERISAFE
AMSS|AMASS Brands
AMST|Amesite
AMT|American Tower
AMTB|Amerant
AMTD|AMTD IDEA Group
AMTM|Amentum Holdings
AMTX|Aemetis
AMWL|American Well
AMX|America Movil
AMZN|Amazon.com
AN|AutoNation
ANAB|AnaptysBio
ANCTF|Alimentation Couche-Tard
ANDE|Andersons
ANDG|Andersen Group
ANET|Arista Networks
ANF|Abercrombie & Fitch
ANGH|Anghami
ANGI|Angi
ANGO|AngioDynamics
ANGX|Angel Studios
ANIK|Anika Therapeutics
ANIP|ANI Pharmaceuticals
ANIX|Anixa Biosciences
ANL|Adlai Nortye Group
ANNA|AleAnna
ANNX|Annexon
ANPA|Rich Sparkle Holdings
ANRO|Alto Neuroscience
ANT|Anthropic
ANTA|Antalpha Platform Holding
ANTX|AN2 Therapeutics
ANVS|Annovis Bio
AOD|abrdn Total Dynamic Dividend Fund
AOMC|American Ocean Minerals
AOMR|Angel Oak Mortgage
AON|Aon
AORT|Artivion
AOS|A.O. Smith
AOSL|Alpha and Omega Semiconductor
AOUT|American Outdoor Brands
AP|Ampco-Pittsburgh
APA|APA
APAM|Artisan Partners Asset Management
APC|ARKO Petroleum
APD|Air Products and Chemicals
APEI|American Public Education
APG|APi Group
APH|Amphenol
API|Agora
APLD|Applied Digital
APLE|Apple Hospitality
APLM|Apollomics
APMD|Apnimed
APO|Apollo Global Management
APOG|Apogee Enterprises
APP|Applovin
APPF|AppFolio
APPN|Appian
APPS|Digital Turbine
APRE|Aprea Therapeutics
APT|Alpha Pro Tech
APTV|Aptiv
APUR|Aperture AC
APUS|Apimeds Pharmaceuticals US
APVO|Aptevo Therapeutics
APWC|Asia Pacific Wire & Cable
APXC|Apex Critical Metals
APXT|Apex Treasury
APYX|Apyx Medical
AQB|AquaBounty Technologies
AQMS|Aqua Metals
AQN|Algonquin Power & Utilities
AQST|Aquestive Therapeutics
AR|Antero Resources
ARAI|Arrive AI
ARAY|Accuray
ARBB|ARB IOT Group
ARBE|Arbe Robotics
ARBK|Argo Blockchain
ARCB|ArcBest
ARCC|Ares Capital
ARCI|Archimedes Tech SPAC Partners III
ARCO|Arcos Dorados Holdings
ARCT|Arcturus Therapeutics Holdings
ARDC|Ares Dynamic Credit Allocation Fund
ARDT|Ardent Health
ARDX|Ardelyx
ARE|Alexandria Real Estate Equities
AREC|American Resources
ARES|Ares Management
ARGX|argenx
ARHS|Arhaus
ARIS|Aris Mining
ARKK|ARK Innovation ETF
ARKO|ARKO
ARKR|Ark Restaurants
ARL|American Realty Investors
ARLO|Arlo Technologies
ARLP|Alliance Resource Partners
ARM|Arm Holdings
ARMK|Aramark
ARMP|Armata Pharmaceuticals
AROC|Archrock
AROW|Arrow Financial
ARQ|Arq
ARQQ|Arqit Quantum
ARQT|Arcutis Biotherapeutics
ARR|ARMOUR Residential
ARRY|Array Technologies
ARTL|Artelo Biosciences
ARTNA|Artesian Resources
ARTV|Artiva Biotherapeutics
ARTW|Art's-Way Manufacturing
ARVN|Arvinas
ARW|Arrow Electronics
ARWR|Arrowhead Pharmaceuticals
ARX|Accelerant Holdings
ARXS|Arxis
AS|Amer Sports
ASA|ASA Gold and Precious Metals
ASAN|Asana
ASB|Associated Banc-Corp
ASBH|American Savings Bank N.A
ASBP|Aspire-Lakewood Holdings
ASC|Ardmore Shipping
ASCCY|Asics
ASG|Liberty All-Star Growth Fund
ASGI|abrdn Global Infrastructure Income Fund
ASH|Ashland
ASIC|Ategrity Specialty Insurance Company Holdings
ASIX|AdvanSix
ASLE|AerSale
ASM|Avino Silver & Gold Mines
ASMB|Assembly Biosciences
ASML|ASML Holding N.V. New York
ASND|Ascendis Pharma
ASO|Academy Sports and Outdoors
ASPE|Aspen Neuroscience
ASPI|ASP Isotopes
ASPN|Aspen Aerogels
ASPS|Altisource Portfolio Solutions
ASR|Grupo Aeroportuario del Sureste S.A. de C.V
ASRV|AmeriServ Financial
ASST|Strive
ASTC|Astrotech
ASTE|Astec Industries
ASTH|Astrana Health
ASTI|Ascent Solar Technologies
ASTL|Algoma Steel Group
ASTS|AST SpaceMobile
ASUR|Asure Software
ASX|ASE Technology Holding
ASYS|Amtech Systems
ATAT|Atour Lifestyle Holdings
ATCX|Atlas Critical Minerals
ATEC|Alphatec Holdings
ATEN|A10 Networks
ATER|Aterian
ATEX|Anterix
ATGL|Alpha Technology Group
ATHE|Alterity Therapeutics
ATHM|Autohome
ATHR|Aether Holdings
ATI|ATI
ATLC|Atlanticus Holdings
ATLO|Ames National
ATLX|Atlas Lithium
ATMU|Atmus Filtration Technologies
ATNI|ATN International
ATNM|Actinium Pharmaceuticals
ATO|Atmos Energy
ATOM|Atomera
ATOS|Atossa Therapeutics
ATPC|Agape ATP
ATR|AptarGroup
ATRA|Atara Biotherapeutics
ATRC|AtriCure
ATRO|Astronics
ATS|ATS
ATTO|Attovia Therapeutics
ATTT|Atlas Trinity Tech
ATXG|Addentax Group
ATYR|aTyr Pharma
AU|AngloGold Ashanti
AUB|Atlantic Union Bankshares
AUBN|Auburn National
AUC|ATIF Holdings
AUDC|AudioCodes
AUGO|Aura Minerals
AUID|authID
AUNA|Auna
AUPH|Aurinia Pharmaceuticals
AUR|Aurora Innovation
AURA|Aura Biosciences
AURE|Aurelion
AUST|Austin Gold
AUTL|Autolus Therapeutics
AUUD|Auddia
AUXX|Gold X2 Mining
AVA|Avista
AVAH|Aveanna Healthcare Holdings
AVAT|Avalanche Treasury
AVAV|AeroVironment
AVBC|Avidia
AVBH|Avidbank Holdings
AVBP|ArriVent BioPharma
AVD|American Vanguard
AVEX|AEVEX
AVGO|Broadcom
AVIR|Atea Pharmaceuticals
AVK|Advent Convertible and Income Fund
AVLN|Avalyn Pharma
AVNT|Avient
AVNW|Aviat Networks
AVO|Mission Produce
AVPT|AvePoint
AVR|Anteris Technologies Global
AVRX|Avere Therapeutics
AVT|Avnet
AVTR|Avantor
AVTX|Avalo Therapeutics
AVX|Avax One Technology
AVXL|Anavex Life Sciences
AVY|Avery Dennison
AVZO|Avenzo Therapeutics
AWF|Alliancebernstein Global High Income Fund
AWI|Armstrong World Industries
AWK|American Water Works
AWP|abrdn Global Premier Properties Fund
AWR|American States Water
AWX|Avalon Holdings
AX|Axos Financial
AXG|Solowin Holdings
AXGN|Axogen
AXIL|AXIL Brands
AXNX|Axonex AI Group
AXON|Axon Enterprise
AXP|American Express
AXR|AMREP
AXS|Axis Capital Holdings
AXSM|Axsome Therapeutics
AXTA|Axalta Coating Systems
AXTI|AXT
AYA|Aya Gold & Silver
AYI|Acuity
AYTU|Aytu BioPharma
AZ|A2Z Cust2Mate Solutions
AZI|Autozi Internet Technology (Global)
AZIO|Azio AI Holdings
AZN|AstraZeneca
AZO|AutoZone
AZR|Azora Therapeutics
AZTA|Azenta
AZTR|Azitra
AZUL|Azul
AZZ|AZZ
B|Barrick Mining
BA|Boeing
BABA|Alibaba Group Holding
BAC|Bank of America
BAER|Bridger Aerospace Group Holdings
BAFN|BayFirst Financial
BAH|Booz Allen Hamilton Holding
BAK|Braskem
BALL|Ball
BALY|Bally's
BAM|Brookfield Asset Management
BANC|Banc of California
BAND|Bandwidth
BANF|BancFirst
BANL|CBL International
BANR|Banner
BANX|ArrowMark Financial
BAOS|Baosheng Media Group Holdings
BAP|Credicorp
BARK|BARK
BATL|Battalion Oil
BATRA|Atlanta Braves Holdings
BAX|Baxter International
BAYRY|Bayer
BB|BlackBerry
BBAI|BigBear.ai
BBAR|Banco BBVA Argentina
BBCI|Bradbury Capital
BBCP|Concrete Pumping Holdings
BBD|Banco Bradesco
BBDC|Barings BDC
BBGI|Beasley Broadcast Group
BBIO|BridgeBio Pharma
BBLG|Bone Biologics
BBN|BlackRock Taxable Municipal Bond
BBNX|Beta Bionics
BBOT|BridgeBio Oncology Therapeutics
BBSI|Barrett Business Services
BBT|Beacon Financial
BBTX|Bambusa Therapeutics
BBUC|Brookfield Business
BBVA|Banco Bilbao Vizcaya Argentaria
BBW|Build-A-Bear Workshop
BBWI|Bath & Body Works
BBY|Best Buy
BC|Brunswick
BCAL|California
BCAT|BlackRock Capital Allocation Term
BCAX|Bicara Therapeutics
BCBP|BCB
BCC|Boise Cascade L.L.C
BCDA|BioCardia
BCE|BCE
BCG|Binah Capital Group
BCH|Banco De Chile
BCHT|Birchtech
BCIC|BCP Investment
BCML|BayCom
BCO|Brinks
BCPC|Balchem
BCRX|BioCryst Pharmaceuticals
BCS|Barclays
BCSF|Bain Capital Specialty Finance
BCSS|Bain Capital GSS Investment
BCTX|BriaCell Therapeutics
BCV|Bancroft Fund
BCX|BlackRock Resources
BCYC|Bicycle Therapeutics
BDAI|Biddance AI Systems
BDC|Belden
BDCI|BTC Development
BDJ|Blackrock Enhanced Equity Dividend
BDL|Flanigan's Enterprises
BDMD|Baird Medical Investment Holdings
BDN|Brandywine Realty
BDRX|Biodexa Pharmaceuticals
BDSX|Biodesix
BDTX|Black Diamond Therapeutics
BDX|Becton Dickinson and
BE|Bloom Energy
BEAM|Beam Therapeutics
BEAT|Heartbeam
BEBE|TGE Value Creative Solutions
BEEM|Beam Global
BEEP|Mobile Infrastructure
BEKE|KE Holdings
BELFB|Bel Fuse
BEN|Franklin Templeton
BENF|Beneficient
BEP|Brookfield Renewable Partners
BEPC|Brookfield Renewable Corporation Brookfield Renewable
BESS|Bimergen Energy
BETA|Beta Technologies
BETR|Better Home & Finance Holding
BF.B|Brown Forman
BFAM|Bright Horizons Family Solutions
BFC|Bank First
BFH|Bread Financial Holdings
BFLY|Butterfly Network
BFRG|Bullfrog AI Holdings
BFRI|Biofrontera
BFS|Saul Centers
BFST|Business First Bancshares
BG|Bunge
BGB|Blackstone Strategic Credit 2027 Term Fund
BGC|BGC Group
BGDE|Big Digital Energy
BGH|Barings Global Short Duration High Yield Fund
BGIN|Bgin Blockchain
BGL|Blue Gold
BGLC|BioNexus Gene Lab
BGM|BGM Group
BGMS|Bio Green Med Solution
BGR|BlackRock Energy and Resources
BGS|B&G Foods
BGSF|BGSF
BGSI|Boyd Group Services
BGT|BlackRock Floating Rate Income
BGX|Blackstone Long Short Credit Income Fund
BGY|Blackrock Enhanced International Dividend
BH|Biglari Holdings
BHB|Bar Harbor Bankshares
BHC|Bausch Health
BHE|Benchmark Electronics
BHF|Brighthouse Financial
BHK|Blackrock Core Bond
BHM|Bluerock Homes
BHP|BHP Group
BHR|Braemar Hotels & Resorts
BHRB|Burke & Herbert Financial Services
BHST|BioHarvest Sciences
BHV|BlackRock Virginia Municipal Bond
BHVN|Biohaven
BIAF|bioAffinity Technologies
BIDU|Baidu
BIIB|Biogen
BILI|Bilibili
BILL|BILL Holdings
BIO|Bio-Rad Laboratories
BIOA|BioAge Labs
BIOT|Instinct Bio Technical Company Holdings
BIOX|Bioceres Crop Solutions
BIP|Brookfield Infrastructure Partners
BIRD|Smartbird
BIRK|Birkenstock Holding
BIT|BlackRock Multi-Sector Income
BITA|The iShares Bitcoin Premium Income ETF
BIVI|BioVie
BIYA|Baiya International Group
BJ|BJ's Wholesale Club Holdings
BJDX|Bluejay Diagnostics
BJRI|BJ's Restaurants
BKD|Brookdale Senior Living
BKE|Buckle
BKKT|Bakkt
BKNG|Booking Holdings
BKR|Baker Hughes
BKSY|BlackSky Technology
BKT|BlackRock Income
BKTI|BK Technologies
BKU|BankUnited
BKV|BKV
BKYI|BIO-key International
BL|BlackLine
BLBD|Blue Bird
BLCO|Bausch + Lomb
BLDP|Ballard Power Systems
BLDR|Builders FirstSource
BLIN|Bridgeline Digital
BLIV|BeLive Holdings
BLK|BlackRock
BLKB|Blackbaud
BLLN|BillionToOne
BLMN|Bloomin' Brands
BLND|Blend Labs
BLNE|Beeline Holdings
BLNK|Blink Energy
BLRX|BioLineRx
BLSH|Bullish
BLSM|BlossomHill Therapeutics
BLTE|Belite Bio
BLW|Blackrock Limited Duration Income
BLX|Bladex Inc. Class E
BLZE|Backblaze
BMA|Banco Macro
BMBL|Bumble
BME|Blackrock Health Sciences
BMEA|Biomea Fusion
BMEZ|BlackRock Health Sciences Term
BMGL|Basel Medical Group
BMHL|Bluemount Holdings
BMI|Badger Meter
BMM|Blue Moon Metals
BMMX|Black Mammoth Metals
BMN|BlackRock 2037 Municipal Target Term
BMNR|BitMine Immersion Technologies
BMO|Bank Of Montreal
BMR|Beamr Imaging
BMRA|Biomerica
BMRC|Bank of Marin
BMRN|BioMarin Pharmaceutical
BMWKY|BMW
BMY|Bristol-Myers Squibb
BN|Brookfield
BNAI|Brand Engagement Network
BNC|BNB Standard
BNED|Barnes & Noble Education
BNGO|Bionano Genomics
BNKK|Bonk
BNL|Broadstone Net Lease
BNR|Burning Rock Biotech
BNS|Bank Nova Scotia Halifax Pfd 3
BNTC|Benitec Biopharma
BNTX|BioNTech
BNY|The Bank of New York Mellon
BOBS|Bob's Discount Furniture
BOC|Boston Omaha
BODI|The Beachbody
BOE|Blackrock Enhanced Global Dividend
BOF|BranchOut Food
BOH|Bank of Hawaii
BOKF|BOK Financial
BOLD|Boundless Bio
BOLT|Bolt Biotherapeutics
BON|Bon Natural Life
BOOM|DMC Global
BOOT|Boot Barn Holdings
BORR|Borr Drilling
BOSC|B.O.S. Better Online Solutions
BOT|RoboStrategy
BOTJ|Bank of the James Financial Group
BOX|Box
BOXL|Boxlight
BP|BP
BPRE|Bluerock Private Real Estate Fund
BPRN|Princeton
BQ|Boqii Holding
BR|Broadridge Financial Solutions
BRAG|Bragg Gaming Group
BRAI|Braiin
BRBI|BRBI BR Partners S.A. ADSs
BRBR|BellRing Brands
BRBS|Blue Ridge Bankshares
BRC|Brady
BRCB|Black Rock Coffee Bar
BRCC|BRC
BRDCY|Bridgestone
BRFH|Barfresh Food Group
BRIA|BrilliA
BRID|Bridgford Foods
BRK.B|Berkshire Hathaway
BRKR|Bruker
BRLS|Borealis Foods
BRLT|Brilliant Earth Group
BRN|Barnwell Industries
BRNX|BrenX
BRO|Brown & Brown
BROS|Dutch Bros
BRSL|Brightstar Lottery
BRSP|BrightSpire Capital
BRT|BRT Apartments
BRTM|B&R Technology Merger
BRTX|BioRestorative Therapies
BRUN|Boost Run
BRVE|Braveheart Bio
BRW|Saba Capital Income & Opportunities Fund SBI
BRX|Brixmor Property Group
BRZE|Braze
BSAC|Banco Santander - Chile
BSBK|Bogota Financial
BSBR|Banco Santander Brasil
BSEM|BioStem Technologies
BSET|Bassett Furniture Industries
BSIN|Big Sky Industrial
BSL|Blackstone Senior Floating Rate 2027 Term Fund
BSM|Black Stone Minerals
BSP|Bending Spoons
BSRR|Sierra
BST|BlackRock Science and Technology
BSTZ|BlackRock Science and Technology Term
BSVN|Bank7
BSX|Boston Scientific
BSY|Bentley Systems
BTBD|BT Brands
BTBT|Bit Digital
BTCS|BTCS
BTCT|BTC Digital
BTDR|Bitdeer Technologies Group
BTE|Baytex Energy
BTG|B2Gold
BTGO|BitGo Holdings
BTI|British American Tobacco Industries
BTLN|Brightline Interactive
BTMD|Biote
BTO|John Hancock Financial Opportunities Fund
BTOC|Armlogi Holding
BTQ|BTQ Technologies
BTSG|BrightSpring Health Services
BTT|BlackRock Municipal 2030 Target Term
BTTC|Black Titan
BTU|Peabody Energy
BTX|BlackRock Technology and Private Equity Term
BTZ|BlackRock Credit Allocation Income
BUD|Anheuser-Busch Inbev
BUDA|Buda Juice
BUI|BlackRock Utility Infrastructure & Power Opportunities
BULL|Webull
BUR|Burford Capital
BURBY|Burberry
BURL|Burlington Stores
BUSE|First Busey
BUUU|BUUU Group
BV|BrightView Holdings
BVC|BitVentures
BVFL|BV Financial
BVN|Buenaventura Mining
BVS|Bioventus
BW|Babcock & Wilcox Enterprises
BWA|BorgWarner
BWAY|BrainsWay
BWB|Bridgewater Bancshares
BWEN|Broadwind
BWFG|Bankwell Financial Group
BWG|BrandywineGLOBAL Global Income Opportunities Fund
BWIN|The Baldwin Insurance Group
BWLP|BW LPG
BWMX|Betterware de Mexico S.A.P.I. de C.V
BWXT|BWX Technologies
BX|Blackstone
BXBL|BOXABL
BXC|Bluelinx Holdings
BXDC|Blackstone Digital Infrastructure
BXMT|Blackstone Mortgage
BXP|BXP
BXSL|Blackstone Secured Lending Fund
BY|Byline
BYAH|Park Ha Biological Technology
BYD|Boyd Gaming
BYDDY|BYD
BYFC|Broadway Financial
BYND|Beyond Meat
BYRN|Byrna Technologies
BYSI|BeyondSpring
BZ|KANZHUN
BZAI|Blaize Holdings
BZFD|BuzzFeed
BZUN|Baozun
C|Citigroup
CAAP|Corporacion America Airports
CAAS|China Automotive Systems
CABA|Cabaletta Bio
CABO|Cable One
CABR|Caring Brands
CAC|Camden National
CACC|Credit Acceptance
CACI|CACI International
CADL|Candel Therapeutics
CAE|CAE
CAES|Cantor Equity Partners VII
CAF|Morgan Stanley China A Share Fund
CAG|ConAgra Brands
CAH|Cardinal Health
CAI|Caris Life Sciences
CAKE|Cheesecake Factory
CAL|Caleres
CALC|CalciMedica
CALM|Cal-Maine Foods
CALX|Calix
CALY|Callaway Golf
CAMP|CAMP4 Therapeutics
CAMT|Camtek
CAN|Canaan
CANF|Can-Fite Biopharma
CANG|Cango
CAPL|CrossAmerica Partners
CAPR|Capricor Therapeutics
CAPS|Capstone Holding
CAR|Avis Budget Group
CARE|Carter Bankshares
CARG|CarGurus
CARL|Carlsmed
CARR|Carrier Global
CARS|Cars.com
CART|Maplebear
CASH|Pathward Financial
CASK|Sempreon
CASS|Cass Information Systems
CAST|FreeCast
CASY|Casey's General Stores
CAT|Caterpillar
CATO|Cato
CATX|Perspective Therapeutics
CATY|Cathay General
CAVA|CAVA Group
CB|Chubb
CBAN|Colony Bankcorp
CBAT|CBAK Energy Technology
CBC|Central Bancompany
CBFV|CB Financial Services
CBIO|Crescent Biopharma
CBK|Commercial Bancgroup
CBL|CBL & Associates Properties
CBLL|CeriBell
CBNA|Chain Bridge
CBNK|Capital
CBRE|CBRE Group
CBRL|Cracker Barrel Old Country Store
CBRS|Cerebras Systems
CBSH|Commerce Bancshares
CBT|Cabot
CBU|Community Financial System
CBUS|Cibus
CC|Chemours
CCAP|Crescent Capital BDC
CCB|Coastal Financial
CCBG|Capital City Bank Group
CCC|CCC Intelligent Solutions Holdings
CCCC|C4 Therapeutics
CCCT|Columbus Circle Capital Corp III
CCD|Calamos Dynamic Convertible & Income Fund
CCEC|Capital Clean Energy Carriers
CCEL|Cryo-Cell International
CCEP|Coca-Cola Europacific Partners
CCG|Cheche Group
CCI|Crown Castle
CCIF|Carlyle Credit Income Fund
CCJ|Cameco
CCK|Crown Holdings
CCL|Carnival
CCLD|CareCloud
CCM|Concord Medical Services Holdings
CCNE|CNB Financial
CCOI|Cogent Communications Holdings
CCS|Century Communities
CCSI|Consensus Cloud Solutions
CCTG|CCSC Technology International Holdings
CCU|Compania Cervecerias Unidas
CCZ|Comcast Holdings ZONES
CD|Chaince Digital Holdings
CDE|Coeur Mining
CDIO|Cardio Diagnostics Holdings
CDLR|Cadeler
CDLX|Cardlytics
CDNA|CareDx
CDNL|Cardinal Infrastructure Group
CDNS|Cadence Design Systems
CDP|COPT Defense Properties
CDRE|Cadre Holdings
CDRO|Codere Online Luxembourg
CDT|CDT Equity
CDTG|CDT Environmental Technology Investment Holdings
CDW|CDW
CDXS|Codexis
CDZI|CADIZ
CE|Celanese
CECO|CECO Environmental
CEE|The Central and Eastern Europe Fund
CEG|Constellation Energy
CELC|Celcuity
CELH|Celsius Holdings
CELU|Celularity
CELZ|Creative Medical Technology Holdings
CENN|Cenntro
CENTA|Central Garden & Pet
CENX|Century Aluminum
CEPF|Cantor Equity Partners IV
CEPL|Capstone Energy Plus
CEPO|Cantor Equity Partners I
CEPS|Cantor Equity Partners VI
CEPU|Central Puerto
CEPV|Cantor Equity Partners V
CERS|Cerus
CERT|Certara
CET|Central Securities
CETX|Cemtrex
CETY|Clean Energy Technologies
CEV|Eaton Vance California Municipal Income
CEVA|CEVA
CF|CF Industries Holdings
CFBK|CF Bankshares
CFFI|C&F Financial
CFFN|Capitol Federal Financial
CFG|Citizens Financial Group
CFND|C1 Fund
CFR|Cullen/Frost Bankers
CFRUY|Richemont
CG|The Carlyle Group
CGAU|Centerra Gold
CGBD|Carlyle Secured Lending
CGC|Canopy Growth
CGCF|Cartesian Growth Corporation IV
CGEM|Cullinan Therapeutics
CGEN|Compugen
CGNT|Cognyte Software
CGNX|Cognex
CGO|Calamos Global Total Return Fund
CGON|CG Oncology
CGTL|Creative Global Technology Holdings
CGTX|Cognition Therapeutics
CHA|Chagee Holdings
CHAI|Core AI Holdings
CHCI|Comstock Holding
CHCO|City Holding
CHCT|Community Healthcare
CHD|Church & Dwight
CHDN|Churchill Downs
CHE|Chemed
CHEF|The Chefs' Warehouse
CHGA|Change Agents
CHGG|Chegg
CHH|Choice Hotels International
CHI|Calamos Convertible Opportunities and Income Fund
CHKP|Check Point Software Technologies
CHMG|Chemung Financial
CHMI|Cherry Hill Mortgage Investment
CHNR|China Natural Resources
CHOW|ChowChow Cloud International Holdings
CHPT|ChargePoint Holdings
CHR|Cheer Holding
CHRD|Chord Energy
CHRN|ChronoScale Holdings
CHRS|Coherus Oncology
CHRW|C.H. Robinson Worldwide
CHSN|Chanson International Holding
CHT|Chunghwa Telecom
CHTR|Charter Communications
CHW|Calamos Global Dynamic Income Fund
CHWM|Chilwa Minerals
CHWY|Chewy
CHY|Calamos Convertible and High Income Fund
CHYM|Chime Financial
CI|The Cigna Group
CIB|Grupo Cibest
CIEN|Ciena
CIFR|Cipher Digital
CIG.C|Comp En De Mn Cemig
CIGI|Colliers International Group
CIGL|Concorde International Group
CII|BlackRock Enhanced Large Cap Core Fund
CIIT|Tianci International
CIK|UBS Asset Management Income Fund
CIM|Chimera Investment
CINF|Cincinnati Financial
CING|Cingulate
CINT|CI&T
CION|CION Investment
CIRC|Circle8 Group
CISO|CISO Global
CISS|C3is
CITR|CitroTech
CIVB|Civista Bancshares
CIX|CompX International
CJMB|Callan JMB
CKX|CKX Lands
CL|Colgate-Palmolive
CLAR|Clarus
CLB|Core Laboratories
CLBK|Columbia Financial
CLBT|Cellebrite DI
CLDI|Calidi Biotherapeutics
CLDT|Chatham Lodging
CLDX|Celldex Therapeutics
CLF|Cleveland-Cliffs
CLFD|Clearfield
CLH|Clean Harbors
CLIK|Click Holdings
CLIR|ClearSign Technologies
CLLS|Cellectis
CLM|Cornerstone Strategic Investment Fund
CLMB|Climb Global Solutions
CLMT|Calumet
CLNE|Clean Energy Fuels
CLNN|Clene
CLOV|Clover Health Investments
CLPR|Clipper Realty
CLPS|CLPS Incorporation
CLPT|ClearPoint Neuro
CLRB|Cellectar Biosciences
CLRO|ClearOne
CLS|Celestica
CLSK|CleanSpark
CLST|Catalyst
CLVT|Clarivate
CLW|Clearwater Paper
CLWT|Euro Tech Holdings
CLX|Clorox
CLYD|Clywedog Therapeutics Holdings
CLYM|Climb Bio
CM|Canadian Imperial Bank of Commerce
CMBT|CMB.TECH
CMC|Commercial Metals
CMCL|Caledonia Mining
CMCM|Cheetah Mobile
CMCO|Columbus McKinnon
CMCSA|Comcast
CMCT|Creative Media & Community
CMDB|Costamare Bulkers Holdings
CME|CME Group
CMG|Chipotle Mexican Grill
CMI|Cummins
CMMB|Chemomab Therapeutics
CMND|Clearmind Medicine
CMP|Compass Minerals Intl
CMPR|Cimpress
CMPS|COMPASS Pathways
CMPX|Compass Therapeutics
CMRC|Commerce.com Inc. Series 1
CMRE|Costamare
CMS|CMS Energy
CMT|Core Molding Technologies
CMTG|Claros Mortgage
CMTL|Comtech Telecommunications
CMTV|Community
CNA|CNA Financial
CNC|Centene
CNCK|Coincheck Group
CNDT|Conduent
CNET|ZW Data Action Technologies
CNEY|CN Energy Group
CNF|CNFinance Holdings
CNH|CNH Industrial
CNI|Canadian National Railway
CNK|Cinemark Holdings Inc Cinemark Holdings
CNL|Collective Mining
CNM|Core & Main
CNMD|CONMED
CNNE|Cannae Holdings
CNO|CNO Financial Group
CNOB|ConnectOne
CNP|CenterPoint Energy
CNQ|Canadian Natural Resources
CNR|Core Natural Resources
CNS|Cohen & Steers
CNSP|CNS Pharmaceuticals
CNSY|Cerenome
CNTB|Connect Biopharma Holdings
CNTN|Canton Strategic Holdings
CNTX|Context Therapeutics
CNTY|Century Casinos
CNVS|Cineverse
CNX|CNX Resources
CNXC|Concentrix
CNXN|PC Connection
CNXU|Conexeu Sciences
COAG|Hemab Therapeutics Holdings
COCH|Envoy Medical
COCO|The Vita Coco
COCP|Cocrystal Pharma
CODA|Coda Octopus Group
CODI|Compass Diversified Holdings
CODX|Co-Diagnostics
COE|51Talk Online Education Group
COF|Capital One Financial
COFS|ChoiceOne Financial Services
COGT|Cogent Biosciences
COHN|Cohen
COHR|Coherent
COHU|Cohu
COIN|Coinbase Global
COKE|Coca-Cola Consolidated
COLB|Columbia Banking System
COLD|Americold Realty
COLL|Collegium Pharmaceutical
COLM|Columbia Sportswear
COMP|Compass
CON|Concentra Group Holdings Parent
COO|The Cooper
COOK|Traeger
COOT|Australian Oilseeds Holdings
COP|ConocoPhillips
COPR|Idaho Copper
COR|Cencora
CORT|Corcept Therapeutics
CORZ|Core Scientific
COSM|Cosmos Health
COSO|CoastalSouth Bancshares
COST|Costco Wholesale
COTY|Coty
COUR|Coursera
COYA|Coya Therapeutics
CP|Canadian Pacific Kansas City
CPA|Copa Holdings
CPAC|Cementos Pacasmayo S.A.A
CPAY|Corpay
CPB|The Campbell's
CPBI|Central Plains Bancshares
CPF|Central Pacific Financial
CPHC|Canterbury Park Holding Corporation 'New'
CPHI|China Pharma Holdings
CPIX|Cumberland Pharmaceuticals
CPK|Chesapeake Utilities
CPNG|Coupang
CPOP|Pop Culture Group
CPRI|Capri Holdings
CPRT|Copart
CPS|Cooper-Standard Holdings
CPSH|CPS Technologies
CPSS|Consumer Portfolio Services
CPT|Camden Property
CPZ|Calamos Long/Short Equity & Dynamic Income
CQP|Cheniere Energy Partners
CR|Crane
CRAI|CRA International
CRBG|Corebridge Financial
CRBP|Corbus Pharmaceuticals Holdings
CRBU|Caribou Biosciences
CRC|California Resources
CRCL|Circle Internet Group
CRCT|Cricut
CRD.A|Crawford
CRDF|Cardiff Oncology
CRDL|Cardiol Therapeutics
CRDO|Credo Technology Group Holding
CRE|Cre8 Enterprise
CRESY|Cresud S.A.C.I.F. y A
CREX|Creative Realities
CRF|Cornerstone Total Return Fund
CRGO|Freightos
CRGY|Crescent Energy
CRH|CRH
CRI|Carter's
CRIS|Curis
CRK|Comstock Resources
CRL|Charles River Laboratories International
CRM|Salesforce
CRMD|CorMedix
CRML|Critical Metals
CRMN|Skyline Builders Group Holding
CRNC|Cerence
CRNT|Ceragon Networks
CRON|Cronos Group
CROX|Crocs
CRS|Carpenter Technology
CRSP|CRISPR Therapeutics
CRSR|Corsair Gaming
CRT|Cross Timbers Royalty
CRTO|Criteo
CRUS|Cirrus Logic
CRVL|CorVel
CRVO|CervoMed
CRVS|Corvus Pharmaceuticals
CRWD|CrowdStrike Holdings
CRWS|Crown Crafts
CRWV|CoreWeave
CSAI|Cloudastructure
CSBR|Champions Oncology
CSCO|Cisco Systems
CSGP|CoStar Group
CSHR|CoinShares
CSIQ|Canadian Solar
CSL|Carlisle
CSPI|CSP
CSQ|Calamos Strategic Total Return
CSQR|Csquare
CSR|Centerspace
CSTE|Caesarstone
CSTL|Castle Biosciences
CSTM|Constellium
CSV|Carriage Services
CSW|CSW Industrials
CSWC|Capital Southwest
CSX|CSX
CTAS|Cintas
CTBI|Community
CTEV|Claritev
CTGO|Contango Silver & Gold
CTKB|Cytek Biosciences
CTM|Castellum
CTMX|CytomX Therapeutics
CTNM|Contineum Therapeutics
CTNT|Cheetah Net Supply Chain Service
CTO|CTO Realty Growth
CTOR|Citius Oncology
CTOS|Custom Truck One Source
CTRE|CareTrust
CTRI|Centuri Holdings
CTRM|Castor Maritime
CTRN|Citi Trends
CTS|CTS
CTSH|Cognizant Technology Solutions
CTSO|Cytosorbents
CTVA|Corteva
CTW|CTW
CTXR|Citius Pharmaceuticals
CTY|City Therapeutics
CUB|Lionheart Holdings
CUBE|CubeSmart
CUBI|Customers
CUE|Cue Biopharma
CULP|Culp
CUPR|Cuprina Holdings (Cayman)
CURB|Curbline Properties
CURI|CuriosityStream
CURR|Currenc Group
CURV|Torrid Holdings
CURX|Curanex Pharmaceuticals
CUVL|Clinuvel Pharmaceuticals
CUZ|Cousins Properties
CV|CapsoVision
CVBF|CVB Financial
CVE|Cenovus Energy
CVEO|Civeo
CVGI|Commercial Vehicle Group
CVI|CVR Energy
CVKD|Cadrenal Therapeutics
CVLG|Covenant Logistics Group
CVLT|Commvault Systems
CVM|Cel-Sci
CVNA|Carvana
CVR|Chicago Rivet & Machine
CVRX|CVRx
CVS|CVS Health
CVSA|Covista
CVU|CPI Aerostructures
CVV|CVD Equipment
CVX|Chevron
CW|Curtiss-Wright
CWBC|Community West Banc
CWCO|Consolidated Water
CWD|CaliberCos
CWEN|Clearway Energy
CWH|Camping World Holdings
CWK|Cushman & Wakefield
CWST|Casella Waste Systems
CWT|Watermark Utilities
CX|Cemex
CXAI|CXApp
CXDO|Crexendo
CXII|Churchill Capital Corp XII
CXM|Sprinklr
CXT|Crane NXT
CXW|CoreCivic
CYAB|Cyabra
CYCU|Cycurion
CYD|China Yuchai International
CYH|Community Health Systems
CYN|Cyngn
CYPH|Cypherpunk Technologies
CYRX|CryoPort
CYTK|Cytokinetics
CZFS|Citizens Financial Services
CZNC|Citizens & Northern
CZR|Caesars Entertainment
CZWI|Citizens Community
CZZL|Cizzle Brands
D|Dominion Energy
DAC|Danaos
DAIC|CID HoldCo
DAIO|Data I/O
DAKT|Daktronics
DAL|Delta Air Lines
DAN|Dana
DANOY|Danone
DAO|Youdao
DAR|Darling Ingredients
DARE|Dare Bioscience
DASH|DoorDash
DAVA|Endava
DAVE|Dave
DAVI|Davion Healthcare
DB|Deutsche Bank
DBD|Diebold Nixdorf
DBGI|Digital Brands Group
DBI|Designer Brands
DBL|DoubleLine Opportunistic Credit Fund
DBVT|DBV Technologies
DBX|Dropbox
DC|Dakota Gold
DCBO|Docebo
DCGO|DocGo
DCH|Dauch
DCI|Donaldson
DCM|DeFi Capital Markets
DCO|Ducommun
DCOM|Dime Commercial Bancshares
DCOY|Decoy Therapeutics
DCTH|Delcath Systems
DCX|Digital Currency X Technology
DD|DuPont de Nemours
DDC|DDC Enterprise
DDD|3D Systems
DDI|DoubleDown Interactive
DDL|Dingdong (Cayman)
DDOG|Datadog
DDS|Dillard's
DE|Deere
DEA|Easterly Government Properties
DEC|Diversified Energy
DECK|Deckers Outdoor
DEFT|Defi Technologies
DEI|Douglas Emmett
DELL|Dell Technologies
DEO|Diageo
DERM|Journey Medical
DETX|Liberty Defense Holdings
DFDV|DeFi Development
DFH|Dream Finders Homes
DFIN|Donnelley Financial Solutions
DFLI|Dragonfly Energy Holdings
DFNS|T3 Defense
DFSC|DEFSEC Technologies
DFTX|Definium Therapeutics
DG|Dollar General
DGICA|Donegal Group
DGII|Digi International
DGNX|Diginex
DGX|Quest Diagnostics
DGXX|Digi Power X
DH|Definitive Healthcare
DHC|Diversified Healthcare
DHF|BNY Mellon High Yield Strategies Fund
DHI|D.R. Horton
DHLGY|DHL
DHR|Danaher
DHT|DHT Holdings
DHX|DHI Group
DHY|UBS Asset Management High Yield Credit Fund
DIBS|1stdibs.com
DIN|Dine Brands Global
DINO|HF Sinclair
DIOD|Diodes
DIS|Disney
DIT|AMCON Distributing
DJCO|Daily Journal
DJT|Trump Media & Technology Group
DK|Delek US Holdings
DKI|DarkIris
DKL|Delek Logistics Partners
DKNG|DraftKings
DKS|Dick's Sporting Goods
DLB|Dolby Laboratories
DLHC|DLH Holdings
DLNG|Dynagas LNG Partners
DLO|DLocal
DLPN|Dolphin Entertainment
DLR|Digital Realty
DLTH|Duluth Holdings
DLTR|Dollar Tree
DLX|Deluxe
DLXY|Delixy Holdings
DLY|DoubleLine Yield Opportunities Fund
DMA|Destra Multi-Alternative Fund
DMAC|DiaMedica Therapeutics
DMB|BNY Mellon Municipal Bond Infrastructure Fund
DMC|Del Monte
DMII|Drugs Made In America Acquisition II
DMLP|Dorchester Minerals
DMO|Western Asset Mortgage Opportunity Fund
DMRA|Damora Therapeutics
DMRC|Digimarc
DNA|Ginkgo Bioworks Holdings
DNLI|Denali Therapeutics
DNMX|Dynamix Corporation III
DNN|Denison Mines
DNOW|DNOW
DNP|DNP Select Income Fund
DNTH|Dianthus Therapeutics
DNUT|Krispy Kreme
DOC|Healthpeak Properties
DOCN|DigitalOcean Holdings
DOCS|Doximity
DOCU|DocuSign
DOGZ|Dogness (International)
DOLE|Dole
DOMH|Dominari Holdings
DOO|BRP Inc. Common
DORM|Dorman Products
DOUG|Douglas Elliman
DOV|Dover
DOW|Dow
DOX|Amdocs
DOYU|DouYu International Holdings
DPC|DPC Holdings
DPG|Duff & Phelps Utility and Infrastructure Fund
DPRO|Draganfly
DPU|Nexpu
DPZ|Domino's Pizza
DQ|DAQO New Energy
DRD|DRDGOLD
DRH|Diamondrock Hospitality
DRI|Darden Restaurants
DRIO|DarioHealth
DRK|DarkHorse Technologies
DRPRY|Porsche
DRS|Leonardo DRS
DRTS|Alpha Tau Medical
DRUG|Bright Minds Biosciences
DRVN|Driven Brands Holdings
DSC|DSC Holdings
DSGN|Design Therapeutics
DSGX|Descartes Systems Group
DSL|DoubleLine Income Solutions Fund
DSM|BNY Mellon Strategic Municipal Bond Fund
DSP|Viant Technology
DSS|DSS
DSU|Blackrock Debt Strategies Fund
DSWL|Deswell Industries
DSX|Diana Shipping
DSY|Big Tree Cloud Holdings
DT|Dynatrace
DTCX|Datacentrex
DTE|DTE Energy
DTF|DTF Tax-Free Income 2028 Term Fund
DTI|Drilling Tools International
DTIL|Precision BioSciences
DTM|DT Midstream
DTSS|Datasea Intelligent Technology
DTST|Data Storage
DUK|Duke Energy
DUKR|DUKE Robotics
DUO|Fangdd Network Group
DUOL|Duolingo
DUOT|Duos Technologies Group
DVA|DaVita
DVN|Devon Energy
DWSN|Dawson Geophysical
DWTX|Dogwood Therapeutics
DX|Dynex Capital
DXC|DXC Technology
DXCM|DexCom
DXF|Eason Technology
DXLG|Destination XL Group
DXPE|DXP Enterprises
DXR|Daxor
DXST|Decent Holding
DXYZ|Destiny Tech100
DY|Dycom Industries
DYAI|Dyadic International
DYN|Dyne Therapeutics
DYOR|Insight Digital Partners II
E|ENI
EAD|Allspring Income Opportunities Fund
EADSY|Airbus
EAF|GrafTech International
EARN|Ellington Credit
EAT|Brinker International
EBAY|eBay
EBC|Eastern Bankshares
EBF|Ennis
EBON|Ebang International Holdings
EBS|Emergent BioSolutions
EC|Ecopetrol
ECAT|BlackRock ESG Capital Allocation Term
ECBK|ECB
ECC|Eagle Point Credit
ECF|Ellsworth Growth and Income Fund
ECG|Everus Construction Group
ECHO|EchoStar
ECL|Ecolab
ECO|Okeanis Eco Tankers
ECOR|electroCore
ECPG|Encore Capital Group
ECVT|Ecovyst
ECX|ECARX Holdings
ED|Consolidated Edison
EDBL|Edible Garden
EDD|Morgan Stanley Emerging Markets Domestic Debt Fund
EDF|Virtus Stone Harbor Emerging Markets Income Fund
EDHL|Everbright Digital Holding
EDIT|Editas Medicine
EDN|Empresa Distribuidora Y Comercializadora Norte
EDRY|EuroDry
EDSA|Edesa Biotech
EDTK|Skillful Craftsman Education Technology
EDU|New Oriental Education & Technology Group
EDUC|Educational Development
EDVA|Endovia Health Sciences
EE|Excelerate Energy
EEA|The European Equity Fund
EEFT|Euronet Worldwide
EEIQ|EpicQuest Education Group International
EFC|Ellington Financial
EFOI|Energy Focus
EFOR|Everforth
EFR|Eaton Vance Senior Floating-Rate Fund
EFSC|Enterprise Financial Services
EFSI|Eagle Financial Services
EFT|Eaton Vance Floating Rate Income
EFX|Equifax
EFXT|Enerflex
EG|Everest Group
EGAN|eGain
EGBN|Eagle
EGG|Enigmatig
EGHT|8x8
EGO|Eldorado Gold
EGP|EastGroup Properties
EGY|VAALCO Energy
EH|EHang Holdings
EHC|Encompass Health
EHGO|Eshallgo International
EHI|Western Asset Global High Income Fund
EHLD|Euroholdings
EHTH|eHealth
EIC|Eagle Point Income
EIG|Employers Holdings
EIKN|Eikon Therapeutics
EIM|Eaton Vance Municipal Bond Fund
EIX|Edison International
EJH|E-Home Household Service Holdings
EL|Estee Lauder
ELA|Envela
ELAB|PMGC Holdings
ELAN|Elanco Animal Health
ELBM|Electra Battery Materials
ELDN|Eledon Pharmaceuticals
ELE|Elemental Royalty
ELF|e.l.f. Beauty
ELLO|Ellomay Capital
ELMD|Electromed
ELMT|The Elmet Group
ELOG|Eastern International
ELOX|Eloxx Pharmaceuticals
ELPC|Companhia Paranaense de Energia
ELPW|Elong Power Holding
ELRY|Elroy Air
ELS|Equity Lifestyle Properties
ELTK|Eltek
ELTX|Elicio Therapeutics
ELUT|Elutia
ELV|Elevance Health
ELVA|Electrovaya
ELVN|Enliven Therapeutics
ELVR|Elevra Lithium
ELWT|Elauwit Connection
EMA|Emera
EMAT|Evolution Metals & Technologies
EMBC|Embecta
EMBJ|Embraer
EMD|Western Asset Emerging Markets Debt Fund
EME|EMCOR Group
EMF|Templeton Emerging Markets Fund
EML|Eastern
EMN|Eastman Chemical
EMO|ClearBridge Energy Midstream Opportunity Fund
EMPD|Empery Digital
EMR|Emerson Electric
ENB|Enbridge
ENGN|enGene Therapeutics
ENGS|Energys Group
ENHA|Enhanced Group
ENIC|Enel Chile
ENLT|Enlight Renewable Energy
ENLV|Enlivex
ENOV|Enovis
ENPH|Enphase Energy
ENR|Energizer Holdings
ENRD|Einride
ENS|EnerSys
ENSC|Ensysce Biosciences
ENSG|The Ensign Group
ENTA|Enanta Pharmaceuticals
ENTG|Entegris
ENTX|Entera Bio
ENVA|Enova International
ENVB|Enveric Biosciences
ENVX|Enovix
EOCN|Eocene
EOD|Allspring Global Dividend Opportunity Fund
EOG|EOG Resources
EOI|Eaton Vance Enhance Equity Income Fund Eaton Vance Enhanced Equity Income Fund
EOLS|Evolus
EONR|EON Resources
EOS|Eaton Vance Enhance Equity Income Fund II
EOSE|Eos Energy Enterprises
EOT|Eaton Vance Municipal Income Trust EATON VANCE NATIONAL MUNICIPAL OPPORTUNITIES
EP|Empire Petroleum
EPAC|Enerpac Tool Group
EPAM|EPAM Systems
EPC|Edgewell Personal Care
EPD|Enterprise Products Partners
EPM|Evolution Petroleum
EPR|EPR Properties
EPRT|Essential Properties Realty
EPRX|Eupraxia Pharmaceuticals
EPSM|Epsium Enterprise
EPSN|Epsilon Energy
EQ|Equillium
EQBK|Equity Bancshares
EQH|Equitable Holdings
EQIX|Equinix
EQNR|Equinor
EQPT|EquipmentShare.com
EQS|Equus Total Return
EQT|EQT
EQX|Equinox Gold
ERAS|Erasca
ERC|Allspring Multi-Sector Income Fund
ERH|Allspring Utilities and High Income Fund
ERIC|Ericsson
ERIE|Erie Indemnity
ERII|Energy Recovery
ERNA|Ernexa Therapeutics
ERO|Ero Copper
EROC|ERock
EROK|EagleRock Land
ES|Eversource Energy
ESAB|ESAB
ESE|ESCO Technologies
ESEA|Euroseas
ESI|Element Solutions
ESLA|Estrella Immunopharma
ESLOY|EssilorLuxottica
ESLT|Elbit Systems
ESNT|Essent Group
ESOA|Energy Services of America
ESP|Espey Mfg. & Electronics
ESQ|Esquire Financial Holdings
ESRT|Empire State Realty
ESS|Essex Property
ESTA|Establishment Labs Holdings
ESTC|Elastic
ESYN|EnerSyn Global
ET|Energy Transfer
ETB|Eaton Vance Tax-Managed Buy-Write Income Fund Eaton Vance Tax-Managed Buy-Write Income Fund
ETD|Ethan Allen Interiors
ETG|Eaton Vance Tax-Advantaged Global Dividend Income Fund
ETHA|iShares Ethereum Trust ETF
ETHB|iShares Staked Ethereum Trust ETF Shares of Fractional Undivided
ETJ|Eaton Vance Risk-Managed Diversified Equity Income Fund
ETN|Eaton
ETO|Eaton Vance Tax-Advantage Global Dividend Opp
ETON|Eton Pharmaceuticals
ETOR|eToro Group
ETR|Entergy
ETRA|Electra Therapeutics
ETS|Elite Express Holding
ETSS|Energy Transition Special Opportunities
ETSY|Etsy
ETV|Eaton Vance Corporation Eaton Vance Tax-Managed Buy-Write Opportunities Fund
ETW|Eaton Vance Corporation Eaton Vance Tax-Managed Global Buy-Write Opportunites Fund
ETX|Eaton Vance Municipal Income 2028 Term
ETY|Eaton Vance Tax-Managed Diversified Equity Income Fund
EU|enCore Energy
EUDA|EUDA Health Holdings
EVAX|Evaxion
EVC|Entravision Communications
EVCM|EverCommerce
EVER|EverQuote
EVEX|Eve Holding
EVF|Eaton Vance Senior Income
EVG|Eaton Vance Short Diversified Income Fund Eaton Vance Short Duration Diversified Income Fund
EVGN|Evogene
EVGO|EVgo
EVH|Evolent Health
EVI|EVI Industries
EVLV|Evolv Technologies Holdings
EVMN|Evommune
EVN|Eaton Vance Municipal Income
EVO|Evotec
EVR|Evercore
EVRG|Evergy
EVRL|Everli Global Holdings
EVT|Eaton Vance Tax Advantaged Dividend Income Fund
EVTC|Evertec
EVTL|Vertical Aerospace
EVV|Eaton Vance Limited Duration Income Fund
EW|Edwards Lifesciences
EWBC|East West
EWTX|Edgewise Therapeutics
EXC|Exelon
EXE|Expand Energy
EXEL|Exelixis
EXFY|Expensify
EXG|Eaton Vance Tax-Managed Global Diversified Equity Income Fund
EXK|Endeavour Silver
EXLS|ExlService Holdings
EXOD|Exodus Movement
EXOZ|eXoZymes
EXP|Eagle Materials
EXPD|Expeditors International of Washington
EXPE|Expedia Group
EXPO|Exponent
EXR|Extra Space Storage
EXTR|Extreme Networks
EXYN|Exyn Technologies
EYE|National Vision Holdings
EYPT|EyePoint
EZGO|EZGO Technologies
EZPW|EZCORP
F|Ford Motor
FA|First Advantage
FABC|Fabric.AI
FAC|Factorial Energy
FAF|First American
FAMI|Farmmi
FANG|Diamondback Energy
FAST|Fastenal
FATE|Fate Therapeutics
FATN|FatPipe
FAX|abrdn Asia-Pacific Income Fund
FBDT|First Breach
FBGL|FBS Global
FBIN|Fortune Brands Innovations
FBIO|Fortress Biotech
FBIZ|First Business Financial Services
FBK|FB Financial
FBLA|FB
FBLG|FibroBiologics
FBLL|Football Manager SPAC
FBP|First
FBRT|Franklin BSP Realty
FBYD|Falcon's Beyond Global
FC|Franklin Covey
FCAP|First Capital
FCBC|First Community Bankshares
FCBM|First Carolina Financial Services
FCCO|First Community
FCDH|Forcendra Holding
FCEL|FuelCell Energy
FCF|First Commonwealth Financial
FCFS|FirstCash Holdings
FCHL|Fitness Champs Holdings
FCN|FTI Consulting
FCNCA|First Citizens BancShares
FCPT|Four Corners Property
FCUV|Focus Universal
FCX|Freeport-McMoRan
FDBC|Fidelity D & D
FDMT|4D Molecular Therapeutics
FDS|FactSet Research Systems
FDSB|Fifth District
FDUS|Fidus Investment
FDVS|Foodverse Holding
FDX|FedEx
FDXF|FedEx Freight Holding
FE|FirstEnergy
FEAM|5E Advanced Materials
FEBO|Fenbo Holdings
FEDU|Four Seasons Education (Cayman)
FEIM|Frequency Electronics
FELE|Franklin Electric
FEMY|Femasys
FENC|Fennec Pharmaceuticals
FENG|Phoenix New Media
FER|Ferrovial
FERG|Ferguson Enterprises
FET|Forum Energy Technologies
FF|FutureFuel
FFA|First Trust Enhanced Equity Income Fund
FFAI|Faraday Future Intelligent Electric
FFBC|First Financial
FFIN|First Financial Bankshares
FFIV|F5
FFR|FF EAI Robotics Ecosystem
FFTT|Masonglory
FG|F&G Annuities & Life
FGBI|First Guaranty Bancshares
FGC|FG Communities Holdings
FGI|FGI Industries
FGL|Founder Group
FHB|First Hawaiian
FHI|Federated Hermes
FHN|First Horizon
FHTX|Foghorn Therapeutics
FIBK|First Interstate BancSystem
FICO|Fair Isaac
FIEE|FiEE
FIG|Figma
FIGR|Figure Technology Solutions
FIGS|FIGS
FINS|Angel Oak Financial Strategies Income Term
FINV|FinVolution Group
FINW|FinWise
FIP|FTAI Infrastructure
FIRY|Firy
FIS|Fidelity National Information Services
FISI|Financial Institutions
FISN|Deep Fission
FISV|Fiserv
FITB|Fifth Third
FIVE|Five Below
FIVN|Five9
FIX|Comfort Systems USA
FIZZ|National Beverage
FJET|Starfighters Space
FKWL|Franklin Wireless
FLC|Flaherty & Crumrine Total Return Fund
FLD|Fold Holdings
FLEX|Flex
FLG|Flagstar Bank N.A
FLGT|Fulgent Genetics
FLL|Full House Resorts
FLNA|Filana Therapeutics
FLNC|Fluence Energy
FLNG|FLEX LNG
FLNT|Fluent
FLO|Flowers Foods
FLOC|Flowco Holdings
FLR|Fluor
FLS|Flowserve
FLUT|Flutter Entertainment
FLUX|Flux Power Holdings
FLWS|1-800-FLOWERS.COM
FLX|BingEx
FLXS|Flexsteel Industries
FLY|Firefly Aerospace
FLYE|Fly-E Group
FLYW|Flywire
FLYX|flyExclusive
FMAO|Farmers & Merchants
FMBH|First Mid Bancshares
FMBM|F&M Bank
FMC|FMC
FMFC|Kandal M Venture
FMN|Federated Hermes Premier Municipal Income Fund
FMNB|Farmers National Banc
FMND|Formind Group
FMS|Fresenius Medical Care
FMST|Foremost Clean Energy
FMX|Fomento Economico Mexicano
FMY|First Trust Mortgage Income Fund
FN|Fabrinet
FNB|F.N.B.
FND|Floor & Decor Holdings
FNF|Fidelity National Financial
FNKO|Funko
FNRN|First Northern Community
FNUC|Frontier Nuclear and Minerals
FNV|Franco-Nevada
FNWB|First Northwest
FNWD|Finward
FOA|Finance of America
FOCL|EDAP TMS
FOF|Cohen & Steers Closed-End Opportunity Fund
FOFO|Hang Feng Technology Innovation
FOIL|Londian Wason New Energy Tech
FOR|Forestar Group
FORM|FormFactor Inc. FormFactor
FORR|Forrester Research
FORTY|Formula Systems (1985)
FOSL|Fossil Group
FOUR|Shift4 Payments
FOXA|Fox
FOXF|Fox Factory Holding
FOXX|Foxx Development Holdings
FPH|Five Point Holdings
FPI|Farmland Partners
FPS|Forgent Power Solutions
FR|First Industrial Realty
FRA|Blackrock Floating Rate Income Strategies Fund
FRAF|Franklin Financial Services
FRBA|First Bank
FRBT|Forbright
FRD|Friedman Industries
FRGT|Freight Technologies
FRHC|Freedom Holding
FRME|First Merchants
FRMEP|First Merchants Corporation Depository
FRMI|Fermi
FRMM|Forum Markets
FRNM|Freenome
FRO|Frontline
FROG|JFrog
FRPH|FRP Holdings
FRPT|Freshpet
FRSH|Freshworks
FRST|Primis Financial
FRSX|Foresight Autonomous Holdings
FRT|Federal Realty Investment
FRTT|Fort Technology
FRVO|Fervo Energy
FSBC|Five Star
FSBW|FS
FSCO|FS Credit Opportunities
FSI|Flexible Solutions International
FSK|FS KKR Capital
FSLR|First Solar
FSLY|Fastly
FSM|Fortuna Mining
FSP|Franklin Street Properties
FSS|Federal Signal
FSSL|FS Specialty Lending Fund
FSTR|L.B. Foster
FSUN|FirstSun Capital
FSV|FirstService
FT|Franklin Universal
FTAI|FTAI Aviation
FTCI|FTC Solar
FTDR|Frontdoor
FTEK|Fuel Tech
FTF|Franklin Limited Duration Income
FTFT|Future FinTech Group
FTH|Faeth Therapeutics
FTHY|First Trust High Yield Opportunities 2027 Term Fund
FTI|TechnipFMC
FTK|Flotek Industries
FTLF|FitLife Brands
FTNT|Fortinet
FTRE|Fortrea Holdings
FTS|Fortis
FTV|Fortive
FTW|Presidio Production
FUBO|FuboTV
FUFU|BitFuFu
FUJHY|Subaru
FUL|H. B. Fuller
FULT|Fulton Financial
FUN|Six Flags Entertainment
FUNC|First United
FUND|Sprott Focus
FURY|Fury Gold Mines
FUSB|First US Bancshares
FUSE|Fusemachines
FUTU|Futu Holdings
FVCB|FVCBankcorp
FVR|FrontView
FVRR|Fiverr International
FWDI|Forward Industries
FWONK|Liberty Media
FWRD|Forward Air
FWRG|First Watch Restaurant Group
FXHO|UTime
FXNC|First National
G|Genpact
GAB|Gabelli Equity
GABC|German American
GAIA|Gaia
GAIN|Gladstone Investment Corporation Business Development
GALT|Galectin Therapeutics
GAM|General American Investors
GAME|GameSquare Holdings
GANX|Gain Therapeutics
GAP|Gap
GASS|StealthGas
GATX|GATX
GAU|Galiano Gold
GAUZ|Gauzy
GAVA|Grayscale Avalanche Staking ETF
GBAB|Guggenheim Taxable Municipal Bond & Investment Grade Debt
GBC|Georgia Banking
GBCI|Glacier
GBDC|Golub Capital BDC
GBFH|GBank Financial Holdings
GBLI|Global Indemnity Group
GBR|New Concept Energy
GBX|Greenbrier
GCBC|Greene
GCGR|General Catalyst Global Resilience Merger
GCL|GCL Global Holdings
GCMG|GCM Grosvenor
GCO|Genesco
GCT|GigaCloud Technology
GCTS|GCT Semiconductor Holding
GCV|Gabelli Convertible and Income Securities Fund
GD|General Dynamics
GDC|GD Culture Group
GDDY|GoDaddy
GDEV|GDEV
GDHG|Golden Heaven Group Holdings
GDL|GDL Fund The
GDO|Western Asset Global Corporate Opportunity Fund
GDOT|Green Dot
GDRX|GoodRx Holdings
GDS|GDS Holdings
GDTC|CytoMed Therapeutics
GDV|Gabelli Dividend & Income
GDYN|Grid Dynamics Holdings
GE|GE Aerospace
GECC|Great Elm Capital
GEF.B|Greif
GEG|Great Elm Group
GEHC|GE HealthCare Technologies
GEL|Genesis Energy
GELS|Gelteq
GEMI|Gemini Space Station
GEN|Gen Digital
GENB|Generate Biomedicines
GENC|Gencor Industries
GENI|Genius Sports
GENK|GEN Restaurant Group
GEO|Geo Group
GEOS|Geospace Technologies
GERN|Geron
GEV|GE Vernova
GEVO|Gevo
GF|New Germany Fund
GFAI|Guardforce AI
GFF|Griffon
GFI|Gold Fields
GFL|GFL Environmental
GFR|Greenfire Resources
GFS|GlobalFoundries
GFUZ|General Fusion Group
GGAL|Grupo Financiero Galicia
GGB|Gerdau
GGN|GAMCO Global Gold Natural Resources & Income
GGR|Gogoro
GGT|Gabelli Multi-Media
GGZ|Gabelli Global Small and Mid Cap Value
GH|Guardant Health
GHC|Graham Holdings
GHG|GreenTree Hospitality Group
GHM|Graham
GHRS|GH Research
GHXI|Gores Holdings XI
GHY|PGIM Global High Yield Fund
GIB|CGI
GIBO|GIBO Holdings
GIC|Global Industrial
GIFT|Giftify
GIGM|GigaMedia
GIII|G-III Apparel Group
GIL|Gildan Activewear
GILD|Gilead Sciences
GILT|Gilat Satellite Networks
GIPR|Generation Income Properties
GIS|General Mills
GITS|Global Interactive Technologies
GIW|GigCapital8
GIX|GigCapital9
GIXI|Gix Internet
GJO|Synthetic Fixed-Income Securities Inc. on behalf of STRATS(SM) Trust for Wal-Mart Stores Inc. Securities Series 2004-5
GJP|Synthetic Fixed-Income Securities Inc. on behalf of STRATS (SM) Trust for Dominion Resources Inc. Securities Series 2005-6 Floating Rate Structured Repackaged Asset-Backed Trust Securities (STRATS) Certificates
GJR|Synthetic Fixed-Income Securities Inc. STRATS Trust for Procter&Gamble Securities Series 2006-1
GJS|Goldman Sachs Group Securities STRATS Trust for Goldman Sachs Group Securities Series 2006-2
GJT|Synthetic Fixed-Income Securities Inc. Floating Rate Structured Repackaged Asset-Backed Trust Securities Certificates Series 2006-3
GKOS|Glaukos
GL|Globe Life
GLAD|Gladstone Capital
GLAS|Glass House Brands
GLBE|Global-E Online
GLBS|Globus Maritime
GLDG|GoldMining
GLDI|UBS AG ETRACS Gold Shares Covered Call ETNs due February 2 2033
GLE|Global Engine Group Holding
GLIBK|Liberty Capital
GLND|Greenland Energy
GLNG|Golar Lng
GLO|Clough Global Opportunities Fund
GLOB|Globant
GLOO|Gloo Holdings
GLP|Global Partners
GLPI|Gaming and Leisure Properties
GLQ|Clough Global Equity Fund Clough Global Equity Fund
GLRE|Greenlight Capital Re
GLSI|Greenwich LifeSciences
GLU|Gabelli Global Utility
GLUE|Monte Rosa Therapeutics
GLV|Clough Global Dividend and Income Fund
GLW|Corning
GLXG|Galaxy Payroll Group
GLXY|Galaxy Digital
GM|General Motors
GMAB|Genmab
GME|GameStop
GMED|Globus Medical
GMEX|GMEX ROBOTICS
GMHS|Gamehaus Holdings
GMM|Global Mofy AI
GMRS|GMR Solutions
GMTL|Guardian Metal Resources
GNE|Genie Energy
GNK|Genco Shipping & Trading
GNL|Global Net Lease
GNLN|Greenlane Holdings
GNLX|Genelux
GNPX|Genprex
GNRC|Generac Holdlings
GNS|Genius Group
GNSS|Genasys
GNT|GAMCO Natural Resources Gold & Income
GNTX|Gentex
GNW|Genworth Financial
GO|Grocery Outlet Holding
GOAI|Eva Live
GOF|Guggenheim Strategic Opportunities Fund
GOGO|Gogo
GOLD|Gold.com
GOLF|Acushnet Holdings
GOOD|Gladstone Commercial Corporation Real Estate Investment
GOOGL|Alphabet
GOOS|Canada Goose Holdings
GORO|Goldgroup Mining
GOSS|Gossamer Bio
GOTU|Gaotu Techedu
GOVX|GeoVax Labs
GOW|GOWell Energy Technology
GP|GreenPower Motor
GPC|Genuine Parts
GPCR|Structure Therapeutics
GPGI|GPGI
GPI|Group 1 Automotive
GPK|Graphic Packaging Holding
GPN|Global Payments
GPOR|Gulfport Energy
GPRE|Green Plains
GPRK|Geopark
GPRO|GoPro
GPUS|Hyperscale Data
GRAB|Grab Holdings
GRAL|GRAIL
GRAN|Grande Group
GRBK|Green Brick Partners
GRC|Gorman-Rupp
GRCE|Grace Therapeutics
GRDN|Guardian Pharmacy Services
GRDX|GridAI Power
GRF|Eagle Capital Growth Fund
GRFS|Grifols
GRI|GRI Bio
GRML|Greenland Mines
GRMN|Garmin
GRND|Grindr
GRNQ|Greenpro Capital
GRNT|Granite Ridge Resources
GRO|Brazil Potash
GROV|Grove Collaborative Holdings
GROW|U.S. Global Investors
GROY|Gold Royalty
GRPN|Groupon
GRRR|Gorilla Technology Group
GRSD|Grandstand
GRVY|GRAVITY
GRWG|GrowGeneration
GRX|The Gabelli Healthcare & Wellness
GS|Goldman Sachs Group
GSAT|Globalstar
GSBC|Great Southern
GSBD|Goldman Sachs BDC
GSHD|Goosehead Insurance
GSIT|GSI Technology
GSIW|Garden Stage
GSK|GSK
GSL|Global Ship Lease
GSM|Ferroglobe
GSUN|Golden Sun Technology Group
GT|The Goodyear Tire & Rubber
GTBP|GT Biopharma
GTE|Gran Tierra Energy
GTEC|Greenland Technologies Holding
GTEN|Gores Holdings X
GTES|Gates Industrial
GTIM|Good Times Restaurants
GTLB|GitLab
GTM|ZoomInfo Technologies
GTN|Gray Media
GTX|Garrett Motion
GTY|Getty Realty
GUER|Guerrilla RF
GUG|Guggenheim Active Allocation Fund
GUNN|Gunnison Copper
GURE|Gulf Resources
GUT|Gabelli Utility
GUTS|Fractyl Health
GVA|Granite Construction
GVAI|Goodvision AI Holding
GVH|Globavend Holdings
GWAV|Greenwave Technology Solutions
GWRE|Guidewire Software
GWRS|Global Water Resources
GWW|W.W. Grainger
GXAI|Gaxos.ai
GXO|GXO Logistics
GYGY|Game Your Game
GYRE|Gyre Therapeutics
GYRO|Gyrodyne
H|Hyatt Hotels
HAE|Haemonetics
HAFC|Hanmi Financial
HAFN|Hafnia
HAIN|Hain Celestial Group
HAL|Halliburton
HALO|Halozyme Therapeutics
HAO|Haoxi Health Technology
HAPN|Happen Bank
HAS|Hasbro
HASI|HA Sustainable Infrastructure Capital
HAWK|HawkEye 360
HAYW|Hayward Holdings
HBAN|Huntington Bancshares
HBB|Hamilton Beach Brands Holding
HBCP|Home
HBIO|Harvard Bioscience
HBM|Hudbay Minerals
HBNB|Hotel101 Global Holdings
HBNC|Horizon
HBR|Canary HBAR ETF
HBT|HBT Financial
HCA|HCA Healthcare
HCAI|Huachen AI Parking Management Technology Holding
HCAT|Health Catalyst
HCC|Warrior Met Coal
HCI|HCI Group
HCIC|Hennessy Capital Investment Corp. VIII
HCKT|Hackett Group
HCM|HUTCHMED (China)
HCSG|Healthcare Services Group
HCWB|HCW Biologics
HD|Home Depot
HDB|HDFC Bank
HDL|SUPER HI INTERNATIONAL HOLDING
HDRN|Hadron Energy
HDSN|Hudson Technologies
HE|Hawaiian Electric Industries
HEI|Heico
HEINY|Heineken
HELE|Helen of Troy
HELP|Helus Pharma
HEPS|D-Market Electronic Services & Trading
HEQ|John Hancock Diversified Income Fund
HERE|Here Group
HERZ|Herzfeld Credit Income Fund
HESAY|Hermes
HESM|Hess Midstream
HFBL|Home Federal Bancorp Inc. of Louisiana
HFFG|HF Foods Group
HFRO|Highland Opportunities and Income Fund
HFWA|Heritage Financial
HG|Hamilton Insurance Group
HGBL|Heritage Global
HGLB|Highland Global Allocation Fund
HGTY|Hagerty
HGV|Hilton Grand Vacations
HHH|Howard Hughes Holdings
HHS|Harte Hanks
HIFS|Hingham Institution for Savings
HIG|The Hartford Insurance Group
HIHO|Highway Holdings
HII|Huntington Ingalls Industries
HIMS|Hims & Hers Health
HIMX|Himax Technologies
HIND|Vyome Holdings
HIO|Western Asset High Income Opportunity Fund
HIPO|Hippo Holdings
HIT|Health In Tech
HITI|High Tide
HIVE|HIVE Digital Technologies
HIW|Highwoods Properties
HIX|Western Asset High Income Fund II
HKD|AMTD Digital
HKPD|Cellyan Biotechnology
HL|Hecla Mining
HLF|Herbalife
HLI|Houlihan Lokey
HLIO|Helios Technologies
HLIT|Harmonic
HLLY|Holley
HLMN|Hillman Solutions
HLN|Haleon
HLNE|Hamilton Lane
HLP|Hongli Group
HLT|Hilton Worldwide Holdings
HMC|Honda Motor
HMH|HMH Holding
HMN|Horace Mann Educators
HMR|Heidmar Maritime Holdings
HMY|Harmony Gold Mining
HNGE|Hinge Health
HNI|HNI
HNNA|Hennessy Advisors
HNRG|Hallador Energy
HNST|The Honest
HNVR|Hanover
HOFT|Hooker Furnishings
HOG|Harley-Davidson
HOLO|MicroCloud Hologram
HOMB|Home BancShares
HON|Honeywell International
HONA|Honeywell Aerospace
HOOD|Robinhood Markets
HOPE|Hope
HOS|Hornbeck Offshore Services
HOST|Host Digital
HOUR|Hour Loop
HOV|Hovnanian Enterprises
HOVNP|Hovnanian Enterprises Inc Dep Shr Srs A Pfd
HOVR|New Horizon Aircraft
HOWL|Werewolf Therapeutics
HP|Helmerich & Payne
HPAI|Helport AI
HPE|Hewlett Packard Enterprise
HPF|John Hancock Pfd Income Fund II Pfd Income Fund II
HPK|HighPeak Energy
HPP|Hudson Pacific Properties
HPQ|HP
HQ|Horizon Quantum Holdings
HQH|abrdn Healthcare Investors
HQI|HireQuest
HQL|abrdn Life Sciences Investors
HQY|HealthEquity
HR|Healthcare Realty
HRB|H&R Block
HRI|Herc Holdings
HRL|Hormel Foods
HRMY|Harmony Biosciences Holdings
HROW|Harrow
HRTG|Heritage Insurance Holdings
HRTX|Heron Therapeutics
HRZN|Horizon Technology Finance
HSAI|Hesai Group
HSBC|HSBC Holdings
HSCS|HeartSciences
HSDT|Solana
HSHP|Himalaya Shipping
HSIC|Henry Schein
HSLV|Highlander Silver
HST|Host Hotels & Resorts
HSTM|HealthStream
HSY|The Hershey
HTB|HomeTrust Bancshares
HTCO|High-Trend International Group
HTCR|Heartcore Enterprises
HTD|John Hancock Tax Advantaged Dividend Income Fund
HTFL|Heartflow
HTGC|Hercules Capital
HTH|Hilltop Holdings
HTHT|H World Group
HTLD|Heartland Express
HTLM|HomesToLife
HTO|H2O America
HTOO|Fusion Fuel Green
HTT|High Templar Tech
HTZ|Hertz Global Holdings
HUBB|Hubbell
HUBC|Hub Cyber Security
HUBG|Hub Group
HUBS|HubSpot
HUCK|Huckleberry.ai
HUDI|Huadi International Group
HUHU|HUHUTECH International Group
HUIZ|Huize Holding
HUM|Humana
HUMA|Humacyte
HUN|Huntsman
HURA|TuHURA Biosciences
HURC|Hurco
HURN|Huron Consulting Group
HUT|Hut 8
HUYA|HUYA
HVMC|Highview Merger
HVT|Haverty Furniture
HWBK|Hawthorn Bancshares
HWC|Hancock Whitney
HWKN|Hawkins
HWM|Howmet Aerospace
HXHX|Haoxin Holdings
HXL|Hexcel
HY|Hyster-Yale
HYFM|Hydrofarm Holdings Group
HYFT|MindWalk Holdings
HYI|Western Asset High Yield Opportunity Fund
HYLN|Hyliion Holdings
HYMC|Hycroft Mining Holding
HYNE|Hoyne
HYPD|Hyperion DeFi
HYPG|Grayscale Hyperliquid Staking ETF
HYPR|Hyperfine
HYT|Blackrock Corporate High Yield Fund
HZN|Bright Horizon Energy
IA|Innovative Solutions and Support
IAF|abrdn Australia Equity Fund
IAG|Iamgold
IAM|Iambic Therapeutics
IART|Integra LifeSciences Holdings
IAUX|i-80 Gold
IBCP|Independent Bank
IBEX|IBEX
IBG|Innovation Beverage Group
IBIO|iBio
IBIT|iShares Bitcoin Trust ETF
IBKR|Interactive Brokers Group
IBM|International Business Machines
IBN|ICICI Bank
IBOC|International Bancshares
IBP|Installed Building Products
IBRX|ImmunityBio
IBTA|Ibotta
ICCC|ImmuCell
ICCM|IceCure Medical
ICE|Intercontinental Exchange
ICFI|ICF International
ICG|Intchains Group
ICHR|Ichor Holdings
ICL|ICL Group
ICLR|ICON
ICMB|Investcorp Credit Management BDC
ICON|Icon Energy
ICU|SeaStar Medical Holding
ICUI|ICU Medical
IDA|IDACORP
IDAI|T Stamp
IDCC|InterDigital
IDE|Voya Infrastructure Industrials and Materials Fund
IDN|Intellicheck
IDR|Idaho Strategic Resources
IDT|IDT
IDXG|Interpace Biosciences
IDXX|IDEXX Laboratories
IDYA|IDEAYA Biosciences
IE|Ivanhoe Electric
IEP|Icahn Enterprises
IESC|IES Holdings
IEX|IDEX
IFBD|Infobird
IFF|International Flavors & Fragrances
IFN|Aberdeen India Fund
IFRX|InflaRx
IFS|Intercorp Financial Services
IGA|Voya Global Advantage and Premium Opportunity Fund
IGC|IGC Pharma
IGD|Voya Global Equity Dividend and Premium Opportunity Fund
IGI|Western Asset Investment Grade Opportunity
IGIC|International General Insurance Holdings
IGR|CBRE Global Real Estate Income Fund
IH|iHuman
IHG|Intercontinental Hotels Group
IHRT|iHeartMedia
IHS|IHS Holding
IHT|InnSuites Hospitality
IIF|Morgan Stanley India Investment Fund
III|Information Services Group
IIIN|Insteel Industries
IIIV|i3 Verticals
IIM|Invesco Value Municipal Income
IIPR|Innovative Industrial Properties
IKT|Inhibikase Therapeutics
ILAG|Intelligent Living Application Group
ILMN|Illumina
ILPT|Industrial Logistics Properties
IMA|ImageneBio
IMAX|Imax
IMC|IMC Rare Earths
IMCC|IM Cannabis
IMCR|Immunocore Holdings
IMDX|Insight Molecular Diagnostics
IMKTA|Ingles Markets
IMMP|Immutep
IMMR|Immersion
IMMX|Immix Biopharma
IMNM|Immunome
IMNN|Imunon
IMO|Imperial Oil
IMOS|ChipMOS TECHNOLOGIES
IMPP|Imperial Petroleum
IMRN|Immuron
IMRX|Immuneering
IMSR|Terrestrial Energy
IMTE|Integrated Media Technology
IMTX|Immatics
IMUX|Immunic
IMVT|Immunovant
IMXI|International Money Express
INAB|IN8bio
INBK|First Internet
INBS|Intelligent Bio Solutions
INBX|Inhibrx Biosciences
INCR|Intercure
INCY|Incyte
INDB|Independent Bank
INDI|indie Semiconductor
INDO|Indonesia Energy
INDP|Indaptus Therapeutics
INEO|INNEOVA Holdings
INFQ|Infleqtion
INFU|InfuSystems Holdings
INFY|Infosys
ING|ING Group
INGM|Ingram Micro Holding
INGN|Inogen
INGR|Ingredion
INHD|Inno Holdings
INIO|INNIO
INJC|Canary Staked INJ ETF
INKT|MiNK Therapeutics
INLF|INLIF
INLX|Intellinetics
INMB|INmune Bio
INMD|InMode
INN|Summit Hotel Properties
INNV|InnovAge Holding
INO|Inovio Pharmaceuticals
INOD|Innodata
INR|Infinity Natural Resources
INSE|Inspired Entertainment
INSG|Inseego
INSM|Insmed
INSP|Inspire Medical Systems
INSW|International Seaways
INTA|Intapp
INTC|Intel
INTG|Intergroup
INTJ|Intelligent Group
INTR|Inter
INTS|Intensity Therapeutics
INTT|inTest
INTU|Intuit
INTZ|Intrusion
INUV|Inuvo
INVA|Innoviva
INVE|INVE Technologies
INVH|Invitation Homes
INVX|Innovex International
INVZ|Innoviz Technologies
IOND|Ionic Digital
IONQ|IonQ
IONR|ioneer
IONS|Ionis Pharmaceuticals
IOR|Income Opportunity Realty Investors
IOSP|Innospec
IOT|Samsara
IOTR|iOThree
IOVA|Iovance Biotherapeutics
IP|International Paper
IPAR|Interparfums
IPDN|Professional Diversity Network
IPGP|IPG Photonics
IPHA|Innate Pharma
IPI|Intrepid Potash
IPM|Intelligent Protection Management
IPSC|Century Therapeutics
IPST|IP Strategy Holdings
IPVV|InterPrivate Investment Partners V
IPW|iPower
IPWR|Ideal Power
IPX|IperionX
IQ|iQIYI
IQI|Invesco Quality Municipal Income
IQMX|IQM Quantum Computers
IQST|iQSTEL
IQV|IQVIA Holdings
IR|Ingersoll Rand
IRD|Opus Genetics
IRDM|Iridium Communications
IREN|IREN
IRHO|Iron Horse Acquisitions II
IRIX|IRIDEX
IRLA|IRulya Therapeutics
IRM|Iron Mountain
IRMD|iRadimed
IRON|Disc Medicine
IRS|IRSA Inversiones Y Representaciones S.A. Global
IRT|Independence Realty
IRTC|iRhythm Holdings
IRWD|Ironwood Pharmaceuticals
ISBA|Isabella Bank
ISD|PGIM High Yield Bond Fund
ISOU|IsoEnergy
ISPC|iSpecimen
ISPR|Ispire Technology
ISRG|Intuitive Surgical
ISTR|Investar Holding
IT|Gartner
ITG|ITG
ITIC|Investors Title
ITOC|iTonic Holdings
ITP|IT Tech Packaging
ITRG|Integra Resources
ITRI|Itron
ITRN|Ituran Location and Control
ITT|ITT
ITUB|Itau Unibanco Banco Holding
ITW|Illinois Tool Works
IVA|Inventiva
IVAI|Ives Ultra AI Opportunities
IVDA|Iveda Solutions
IVF|INVO Fertility
IVR|INVESCO MORTGAGE CAPITAL
IVT|InvenTrust Properties
IVVD|Invivyd
IVZ|Invesco
IX|ORIX
IXHL|Incannex Healthcare
IZEA|IZEA Worldwide
IZM|ICZOOM Group
J|Jacobs Solutions
JACK|Jack In The Box
JAGU|Jaguar Uranium
JAGX|Jaguar Health
JAKK|JAKKS Pacific
JAN|Janus Living
JANX|Janux Therapeutics
JAZZ|Jazz Pharmaceuticals
JBGS|JBG SMITH Properties
JBHT|J.B. Hunt Transport Services
JBI|Janus International Group
JBIO|Jade Biosciences
JBL|Jabil
JBLU|JetBlue Airways
JBS|JBS
JBSS|John B. Sanfilippo & Son
JBTM|JBT Marel
JCAP|Jefferson Capital
JCE|Nuveen Core Equity Alpha Fund
JCI|Johnson Controls International
JCSE|JE Cleantech Holdings
JCTC|Jewett-Cameron Trading
JD|JD.com
JDZG|JIADE
JEF|Jefferies Financial Group
JELD|JELD-WEN Holding
JEM|707 Cayman Holdings
JF|J and Friends Holdings
JFIN|Jiayin Group
JFR|Nuveen Floating Rate Income Fund
JG|Aurora Mobile
JGH|Nuveen Global Credit Income Fund
JHI|John Hancock Investors
JHS|John Hancock Income Securities
JHX|James Hardie Industries
JILL|J. Jill
JJSF|J & J Snack Foods
JKHY|Jack Henry & Associates
JKS|Jinko Holdings
JL|J-Long Group
JLHL|Julong Holding
JLL|Jones Lang LaSalle
JLS|Nuveen Mortgage and Income Fund
JMIA|Jumia Technologies
JMKE|Jersey Mike's Subs
JMM|Nuveen Multi-Market Income Fund
JMSB|John Marshall
JNJ|Johnson & Johnson
JOB|GEE Group
JOBY|Joby Aviation
JOE|St. Joe
JOF|Japan Smaller Capitalization Fund
JONE|Jones Ventures INTL Acquisition1
JOUT|Johnson Outdoors
JOYY|JOYY
JPM|JP Morgan Chase
JQC|Nuveen Credit Strategies Income Fund
JRI|Nuveen Real Asset Income and Growth Fund
JRS|Nuveen Real Estate Income Fund
JRSH|Jerash Holdings (US)
JRVR|James River Group Holdings
JSPR|Jasper Therapeutics
JTAI|Jet.AI
JUNS|Jupiter Neurosciences
JVA|Coffee Holding
JWEL|Jowell Global
JXG|JX Luxventure Group
JXN|Jackson Financial
JYD|Jayud Global Logistics
JYNT|The Joint
JZ|Jianzhi Education Technology Group
JZXN|Jiuzi Holdings
KAI|Kadant
KALA|KALA BIO
KALU|Kaiser Aluminum
KAPA|Kairos Pharma
KARD|Kardigan
KARO|Karooooo
KB|KB Financial Group
KBDC|Kayne Anderson BDC
KBH|KB Home
KBON|Karbon Capital Partners
KBR|KBR
KBSX|FST
KC|Kingsoft Cloud Holdings
KD|Kyndryl Holdings
KDK|Kodiak AI
KDP|Keurig Dr Pepper
KE|Kimball Electronics
KEEL|Keel Infrastructure
KELYA|Kelly Services
KEN|Kenon Holdings
KEP|Korea Electric Power
KEQU|Kewaunee Scientific
KEX|Kirby
KEY|KeyCorp
KEYS|Keysight Technologies
KF|Korea Fund
KFFB|Kentucky First Federal
KFRC|Kforce
KFY|Korn Ferry
KG|Kestrel Group
KGC|Kinross Gold
KGEI|Kolibri Global Energy
KGS|Kodiak Gas Services
KHC|The Kraft Heinz
KIDS|OrthoPediatrics
KIDZ|KIDZ AI
KIM|Kimco Realty
KINS|Kingstone
KIO|KKR Income Opportunities Fund
KITT|Nauticus Robotics
KKR|KKR
KLAC|KLA
KLAR|Klarna Group
KLC|KinderCare Learning
KLIC|Kulicke and Soffa Industries
KLRA|Kailera Therapeutics
KLRS|Kalaris Therapeutics
KLTR|Kaltura
KLXE|KLX Energy Services Holdings
KMB|Kimberly-Clark
KMDA|Kamada
KMI|Kinder Morgan
KMPR|Kemper
KMRK|K-Tech Solutions
KMT|Kennametal
KMTS|Kestra Medical Technologies
KMX|CarMax
KN|Knowles
KNDI|Kandi Technologies Group
KNF|Knife Riv Holding
KNOP|KNOT Offshore Partners
KNSA|Kiniksa Pharmaceuticals International
KNSL|Kinsale Capital Group
KNTK|Kinetik Holdings
KNX|Knight-Swift Transportation Holdings
KO|Coca-Cola
KOD|Kodiak Sciences
KODK|Eastman Kodak Company Common New
KOF|Coca Cola Femsa
KOP|Koppers Holdings
KOPN|Kopin
KOS|Kosmos Energy
KOSS|Koss
KPET|KPET Ultra Paceline
KPLT|Katapult Holdings
KPRX|Kiora Pharmaceuticals
KR|Kroger
KRC|Kilroy Realty
KREF|KKR Real Estate Finance
KRG|Kite Realty Group
KRKR|36Kr Holdings
KRMD|KORU Medical Systems
KRMN|Karman Holdings
KRNT|Kornit Digital
KRNY|Kearny Financial
KRO|Kronos Worldwide
KROS|Keros Therapeutics
KRP|Kimbell Royalty Partners
KRRO|Korro Bio
KRSA|Korsana Biosciences
KRT|Karat Packaging
KRUS|Kura Sushi USA
KRYS|Krystal Biotech
KSCP|Knightscope
KSPI|Joint Stock Company Kaspi.kz
KSS|Kohl's
KT|KT
KTB|Kontoor Brands
KTCC|Key Tronic
KTOS|Kratos Defense & Security Solutions
KTTA|Pasithea Therapeutics
KULR|KULR Technology Group
KURA|Kura Oncology
KUST|Kustom Entertainment
KVHI|KVH Industries
KVYO|Klaviyo
KWR|Quaker Houghton
KWY|Kingsway
KXIN|Kaixin Holdings
KYIV|Kyivstar Group
KYMR|Kymera Therapeutics
KYN|Kayne Anderson Energy Infrastructure Fund
KYNB|Kyntra Bio
KYTX|Kyverna Therapeutics
KZIA|Kazia Therapeutics
L|Loews
LABT|Lakewood-Amedex Biotherapeutics
LAC|Lithium Americas
LAD|Lithia Motors
LADR|Ladder Capital
LAES|SEALSQ
LAKE|Lakeland Industries
LAMR|Lamar Advertising
LAND|Gladstone Land
LANV|Lanvin Group Holdings
LAR|Lithium Argentina
LARK|Landmark
LASE|LASE
LASR|nLIGHT
LAUR|Laureate Education
LAW|CS Disco
LAZ|Lazard
LB|LandBridge
LBGJ|Li Bang International
LBRT|Liberty Energy
LBRX|LB Pharmaceuticals
LBTYA|Liberty Global
LCCC|Lakeshore Acquisition III
LCFY|Locafy
LCID|Lucid Group
LCII|LCI Industries
LCLN|Lincoln International
LCNB|LCNB
LCTX|Lineage Cell Therapeutics
LCU|Lion Copper
LCUT|Lifetime Brands
LDI|loanDepot
LDOS|Leidos Holdings
LE|Lands' End
LEA|Lear
LECO|Lincoln Electric Holdings
LEDS|SemiLEDS
LEE|Lee Enterprises
LEGH|Legacy Housing
LEGN|Legend Biotech
LEGO|Legato Merger Corp. IV
LEN|Lennar
LENZ|LENZ Therapeutics
LEO|BNY Mellon Strategic Municipals
LEU|Centrus Energy
LEVI|Levi Strauss
LEXX|Lexaria Bioscience
LFCR|Lifecore Biomedical
LFMD|LifeMD
LFS|LEIFRAS
LFST|LifeStance Health Group
LFT|Lument Finance
LFTO|Liftoff Mobile
LFUS|Littelfuse
LFVN|Lifevantage
LFWD|Lifeward
LGCL|Lucas GC
LGCY|Legacy Education
LGHL|Lion Group Holding
LGI|Lazard Global Total Return and Income Fund
LGIH|LGI Homes
LGL|LGL Group
LGN|Legence
LGND|Ligand Pharmaceuticals
LGO|Largo
LGPS|LogProstyle
LGVN|Longeveron
LH|Labcorp Holdings
LHAI|Linkhome Holdings
LHSW|Lianhe Sowell International Group
LHX|L3Harris Technologies
LI|Li Auto
LICN|Lichen International
LIDR|AEye
LIEN|Chicago Atlantic BDC
LIF|Life360
LIFE|Ethos Technologies
LII|Lennox International
LILAK|Liberty Latin America
LIME|Neutron Holdings
LIMN|Liminatus Pharma
LIN|Linde
LINC|Lincoln Educational Services
LIND|Lindblad Expeditions Holdings
LINE|Lineage
LINK|Interlink Electronics
LION|Lionsgate Studios
LIQT|LiqTech International
LITB|LightInTheBox Holding
LITE|Lumentum Holdings
LITS|Lite Strategy
LIVE|Live Ventures
LIVN|LivaNova
LKFN|Lakeland Financial
LKFT|Lakefront Biotherapeutics
LKQ|LKQ
LLY|Eli Lilly
LLYVA|Liberty Live Holdings
LMAT|LeMaitre Vascular
LMB|Limbach Holdings
LMND|Lemonade
LMNR|Limoneira
LMRI|Lumexa Imaging Holdings
LMT|Lockheed Martin
LNC|Lincoln National
LND|Brasilagro Brazilian Agric Real Estate
LNG|Cheniere Energy
LNKS|Linkers Industries
LNN|Lindsay
LNSR|LENSAR
LNT|Alliant Energy
LNTH|Lantheus Holdings
LNVGY|Lenovo
LNZA|LanzaTech Global
LOAN|Manhattan Bridge Capital
LOAR|Loar Holdings
LOB|Live Oak Bancshares
LOBO|LOBO TECHNOLOGIES
LOCL|Local Bounti
LOCO|El Pollo Loco Holdings
LODE|Comstock
LOGI|Logitech International
LOMA|Loma Negra Compania Industrial Argentina Sociedad Anonima
LONA|LeonaBio
LOOP|Loop Industries
LOPE|Grand Canyon Education
LOT|Lotus Technology
LOVE|The Lovesac
LOW|Lowe's
LPA|Logistic Properties of the Americas
LPCN|Lipocine
LPG|Dorian LPG
LPL|LG Display
LPLA|LPL Financial Holdings
LPTH|LightPath Technologies
LPX|Louisiana-Pacific
LQDA|Liquidia
LQDT|Liquidity Services
LRCX|Lam Research
LRE|Lead Real Estate
LRLCY|L'Oreal
LRMR|Larimar Therapeutics
LRN|Stride
LSAK|Lesaka Technologies
LSBK|Lake Shore
LSCC|Lattice Semiconductor
LSE|Leishen Energy Holding
LSF|Laird Superfood
LSPD|Lightspeed Commerce
LSTA|Lisata Therapeutics
LSTR|Landstar System
LTBR|Lightbridge
LTC|LTC Properties
LTCC|Canary Litecoin ETF
LTGO|Latigo Biotherapeutics
LTGR|Long Table Growth
LTH|Life Time Group Holdings
LTM|LATAM Airlines Group
LTRN|Lantern Pharma
LTRX|Lantronix
LU|Lufax Holding
LUCD|Lucid Diagnostics
LUCK|Lucky Strike Entertainment
LUCY|Innovative Eyewear
LUD|Luda Technology Group
LULU|lululemon athletica
LUMN|Lumen Technologies
LUNG|Pulmonx
LUNR|Intuitive Machines
LUV|Southwest Airlines
LUXE|LuxExperience
LVLU|Lulu's Fashion Lounge Holdings
LVMUY|LVMH
LVO|LiveOne
LVS|Las Vegas Sands
LVWR|LiveWire Group
LW|Lamb Weston Holdings
LWAY|Lifeway Foods
LWLG|Lightwave Logic
LX|LexinFintech Holdings
LXEH|Lixiang Education Holding
LXEO|Lexeo Therapeutics
LXRX|Lexicon Pharmaceuticals
LXU|LSB Industries
LYB|LyondellBasell Industries
LYCA|Lycia Therapeutics
LYEL|Lyell Immunopharma
LYFT|Lyft
LYG|Lloyds Banking Group
LYNX|Lyntris
LYTS|LSI Industries
LYV|Live Nation Entertainment
LZ|LegalZoom.com
LZB|La-Z-Boy
LZM|Lifezone Metals
LZMH|LZ Technology Holdings
M|Macy's
MA|Mastercard
MAA|Mid-America Apartment Communities
MAAS|Maase
MAC|Macerich
MAGN|Magnera
MAIA|MAIA Biotechnology
MAIN|Main Street Capital
MAIR|Madison Air Solutions
MAKO|Mako Mining
MAMA|Mama's Creations
MAMO|Massimo Group
MAN|ManpowerGroup
MANE|Veradermics
MANH|Manhattan Associates
MANU|Manchester United
MAR|Marriott International
MARA|MARA Holdings
MAS|Masco
MASK|3 E Network Technology Group
MASS|908 Devices
MAT|Mattel
MATH|Metalpha Technology Holding
MATV|Mativ Holdings
MATW|Matthews International
MATX|Matson
MAX|MediaAlpha
MAYS|J. W. Mays
MAZE|Maze Therapeutics
MB|MasterBeef Group
MBAI|MBody AI
MBBC|Marathon
MBC|MasterBrand
MBGL|Mobility Global
MBGYY|Mercedes-Benz
MBI|MBIA
MBIN|Merchants
MBIO|Mustang Bio
MBLY|Mobileye Global
MBOT|Microbot Medical
MBRX|Moleculin Biotech
MBUU|Malibu Boats
MBWM|Mercantile Bank
MBX|MBX Biosciences
MC|Moelis
MCAH|Mountain Crest Acquisition 6
MCB|Metropolitan Bank Holding
MCBS|MetroCity Bankshares
MCD|McDonald's
MCFT|MasterCraft Boat Holdings
MCHB|Mechanics
MCHP|Microchip Technology
MCHX|Marchex
MCI|Barings Corporate Investors
MCK|McKesson
MCN|XAI Madison Equity Premium Income Fund
MCO|Moody's
MCRB|Seres Therapeutics
MCRI|Monarch Casino & Resort
MCRP|Micropolis AI Robotics
MCS|Marcus
MCY|Mercury General
MD|Pediatrix Medical Group
MDA|MDA Space
MDAI|Spectral AI
MDB|MongoDB
MDBH|MDB Capital Holdings
MDCX|Medicus Pharma
MDGL|Madrigal Pharmaceuticals
MDIA|Mediaco Holding
MDLN|Medline
MDLZ|Mondelez International
MDRN|Modern Mining Technology
MDRR|Medalist Diversified
MDT|Medtronic
MDU|MDU Resources Group
MDWD|MediWound
MDXG|MiMedx Group
MDXH|MDxHealth
MEC|Mayville Engineering
MED|MEDIFAST
MEDP|Medpace Holdings
MEDS|DataMeds AI
MEGI|NYLIM CBRE Global Infrastructure Megatrends Term Fund
MEGL|Magic Empire Global
MEI|Methode Electronics
MELI|MercadoLibre
MENS|Jyong Biotech
MEOH|Methanex
MESO|Mesoblast
MET|MetLife
META|Meta
METC|Ramaco Resources
MF|MindForge
MFA|MFA Financial
MFC|Manulife Financial
MFG|Mizuho Financial Group Inc. Sponosred
MFI|mF International
MFIC|MidCap Financial Investment
MFIN|Medallion Financial
MFM|Aberdeen Municipal Income Fund
MFP|Midera Food Processing
MG|Mistras Group
MGA|Magna International
MGDDY|Michelin
MGEE|MGE Energy
MGF|Aberdeen Government Markets Income Fund
MGIH|Millennium Group International Holdings
MGLD|The Marygold
MGM|MGM Resorts International
MGN|Megan Holdings
MGNI|Magnite
MGNX|MacroGenics
MGRC|McGrath RentCorp
MGRT|Mega Fortune
MGRX|Mangoceuticals
MGTX|MeiraGTx Holdings
MGX|Metagenomi Therapeutics
MGY|Magnolia Oil & Gas
MGYR|Magyar
MH|McGraw Hill
MHD|Blackrock MuniHoldings Fund
MHF|Western Asset Municipal High Income Fund
MHH|Mastech Digital
MHK|Mohawk Industries
MHO|M/I Homes
MI|NFT
MIAX|Miami International Holdings
MICC|The Magnum Ice Cream
MIDD|Middleby
MIN|Aberdeen Intermediate Income Fund
MIND|MIND Technology
MINE|Mayfair Gold
MIR|Mirion Technologies
MIRA|MIRA Pharmaceuticals
MIRM|Mirum Pharmaceuticals
MIST|Milestone Pharmaceuticals
MITK|Mitek Systems
MITQ|Moving iMage Technologies
MITT|TPG Mortgage Investment
MIY|Blackrock MuniYield Michigan Quality Fund
MKC|McCormick
MKC.V|McCormick
MKDW|MKDWELL Tech
MKL|Markel Group
MKSI|MKS
MKTAY|Makita
MKTW|MarketWise
MKTX|MarketAxess Holdings
MKZR|MacKenzie Realty Capital
MLAB|Mesa Laboratories
MLCI|Mount Logan Capital
MLCO|Melco Resorts & Entertainment
MLGO|MicroAlgo
MLI|Mueller Industries
MLKN|MillerKnoll
MLM|Martin Marietta Materials
MLP|Maui Land & Pineapple
MLR|Miller Industries
MLSS|Milestone Scientific
MLTX|MoonLake Immunotherapeutics
MLYS|Mineralys Therapeutics
MMA|Mixed Martial Arts Group
MMD|NYLIM MacKay DefinedTerm Muni Opportunities Fund
MMED|MiniMed Group
MMI|Marcus & Millichap
MMLP|Martin Midstream Partners
MMM|3M
MMS|Maximus
MMSI|Merit Medical Systems
MMT|Aberdeen Multi-Market Income Fund
MMU|Western Asset Managed Municipals Fund
MMYT|MakeMyTrip
MNDO|MIND C.T.I.
MNDR|Mobile-health Network Solutions
MNDY|monday.com
MNKD|MannKind
MNOV|Medicinova
MNPR|Monopar Therapeutics
MNR|Mach Natural Resources
MNRO|Monro
MNSB|MainStreet Bancshares
MNSO|MINISO Group Holding
MNST|Monster Beverage
MNTK|Montauk Renewables
MNTN|MNTN
MNTS|Momentus
MNY|MoneyHero
MO|Altria Group
MOB|Mobilicom
MOBI|Mobia Medical
MOBX|Mobix Labs
MOD|Modexus Solutions
MODD|Modular Medical
MOG.B|Moog
MOGU|MOGU
MOH|Molina Healthcare
MOLN|Molecular Partners
MOMO|Hello Group
MORN|Morningstar
MOS|Mosaic
MOV|Movado Group
MOVE|Corvex
MP|MP Materials
MPA|Blackrock MuniYield Pennsylvania Quality Fund
MPAA|Motorcar Parts of America
MPB|Mid Penn
MPC|Marathon Petroleum
MPLT|MapLight Therapeutics
MPLX|MPLX
MPT|Medical Properties
MPTI|M-tron Industries
MPU|Mega Matrix
MPV|Barings Participation Investors
MPWR|Monolithic Power Systems
MQ|Marqeta
MQY|Blackrock MuniYield Quality Fund
MRAM|Everspin Technologies
MRBK|Meridian
MRCY|Mercury Systems
MRDN|Meridian Holdings
MREO|Mereo BioPharma Group
MRK|Merck
MRKR|Marker Therapeutics
MRLN|Merlin
MRM|MEDIROM Healthcare Technologies
MRNA|Moderna
MRNO|Murano Global Investments
MRP|Millrose Properties
MRSH|Marsh
MRT|Marti Technologies
MRTN|Marten Transport
MRVI|Maravai LifeSciences Holdings
MRVL|Marvell Technology
MRX|Marex Group
MS|Morgan Stanley
MSA|MSA Safety
MSAI|MultiSensor AI Holdings
MSB|Mesabi
MSBI|Midland States
MSC|Studio City International Holdings
MSCI|MSCI
MSD|Morgan Stanley Emerging Markets Debt Fund
MSDL|Morgan Stanley Direct Lending Fund
MSEX|Middlesex Water
MSFT|Microsoft
MSGE|Madison Square Garden Entertainment
MSGK|MSG Knickerbockers
MSGM|Motorsport Games
MSGR|MSG Rangers
MSI|Motorola Solutions
MSIF|MSC Income Fund
MSLE|Satellos Bioscience
MSM|MSC Industrial Direct
MSN|Emerson Radio
MSS|Maison Solutions
MSTR|Strategy
MT|Arcelor Mittal NY
MTA|Metalla Royalty & Streaming
MTB|M&T Bank
MTC|MMTec
MTCH|Match Group
MTD|Mettler-Toledo International
MTDR|Matador Resources
MTEK|Maris-Tech
MTEN|Mingteng International
MTEX|Mannatech
MTG|MGIC Investment
MTH|Meritage Homes
MTLS|Materialise
MTN|Vail Resorts
MTNB|Matinas Biopharma Holdings
MTNE|CH4 Natural Solutions
MTR|Mesa Royalty
MTRI|Mentari Therapeutics
MTRN|Materion
MTRX|Matrix Service
MTSI|MACOM Technology Solutions Holdings
MTUS|Metallus
MTVA|MetaVia
MTW|Manitowoc
MTX|Minerals Technologies
MTZ|MasTec
MU|Micron Technology
MUA|Blackrock MuniAssets Fund
MUC|Blackrock MuniHoldings California Quality Fund
MUFG|Mitsubishi UFJ Financial Group
MUJ|Blackrock MuniHoldings New Jersey Quality Fund
MUR|Murphy Oil
MUSA|Murphy USA
MUX|McEwen
MVBF|MVB Financial
MVIS|MicroVision
MVST|Microvast Holdings
MWA|MUELLER WATER PRODUCTS
MWC|Micware
MWG|Multi Ways Holdings
MWH|SOLV Energy
MWYN|Marwynn Holdings
MX|Magnachip Semiconductor
MXC|Mexco Energy
MXCT|MaxCyte
MXE|Mexico Equity and Income Fund
MXF|Mexico Fund
MXL|MaxLinear
MYE|Myers Industries
MYFW|First Western Financial
MYGN|Myriad Genetics
MYI|Blackrock MuniYield Quality Fund III
MYN|Blackrock MuniYield New York Quality Fund
MYND|Mynd.ai
MYO|Myomo
MYPS|PLAYSTUDIOS
MYRG|MYR Group
MYSE|Myseum.AI
MYSZ|My Size
MZDAY|Mazda
MZTI|The Marzetti
NA|Nano Labs
NAAS|NaaS Technology
NABL|N-able
NAC|Nuveen California Quality Municipal Income Fund
NACB|National Capital
NAD|Nuveen Municipal Income Fund
NAGE|Niagen Bioscience
NAII|Natural Alternatives International
NAK|Northern Dynasty Minerals
NAKA|Nakamoto
NAMI|Jinxin Technology Holding
NAMM|Namib Minerals
NAMS|NewAmsterdam Pharma
NAN|Nuveen New York Quality Municipal Income Fund
NANO|Forge Nano Holdings
NARA|Narragansett
NAT|Nordic American Tankers
NATL|NCR Atleos
NATR|Nature's Sunshine Products
NAUT|Nautilus Biotechnology
NAVI|Navient Holdings
NAVN|Navan
NAZ|Nuveen Arizona Quality Municipal Income Fund
NB|NioCorp Developments
NBB|Nuveen Taxable Municipal Income Fund
NBBK|NB
NBH|Neuberger Municipal Fund
NBHC|National Bank Holdings
NBIS|Nebius Group
NBIX|Neurocrine Biosciences
NBN|Northeast Bank
NBP|NovaBridge Biosciences
NBR|Nabors Industries
NBTB|NBT
NBTX|Nanobiotix
NBXG|Neuberger Next Generation Connectivity Fund
NC|NACCO Industries
NCA|Nuveen California Municipal Income Fund
NCDL|Nuveen Churchill Direct Lending
NCEL|NewcelX
NCEW|New Century Logistics (BVI)
NCI|Neo-Concept International Group Holdings
NCIQ|Hashdex Nasdaq CME Crypto Index ETF
NCLH|Norwegian Cruise Line Holdings
NCMI|National CineMedia
NCNA|NuCana
NCNO|nCino
NCO|Southern Cross Acquisition I
NCPL|Netcapital
NCRA|Nocera
NCT|Intercont (Cayman)
NCTY|The9
NCV|Virtus Convertible & Income Fund
NCZ|Virtus Convertible & Income Fund II
NDAQ|Nasdaq
NDLS|Noodles
NDMO|Nuveen Dynamic Municipal Opportunities Fund
NDRA|ENDRA Life Sciences
NDSN|Nordson
NE|Noble Corporation plc A
NEA|Nuveen AMT-Free Municipal Income Fund
NECB|NorthEast Community
NEE|NextEra Energy
NEGG|Newegg Commerce
NEM|Newmont
NEO|NeoGenomics
NEOG|Neogen
NEON|Neonode
NEOV|NeoVolta
NEPH|Nephros
NERV|Minerva Neurosciences
NESR|National Energy Services Reunited
NET|Cloudflare
NEU|NewMarket
NEUP|Neuphoria Therapeutics
NEWP|New Pacific Metals
NEWT|NewtekOne
NEXA|Nexa Resources
NEXM|NexMetals Mining
NEXN|Nexxen International
NEXR|Nexera Technologies
NEXT|NextDecade
NFE|New Fortress Energy
NFG|National Fuel Gas
NFGC|New Found Gold
NFJ|Virtus Dividend Interest & Premium Strategy Fund
NFLX|Netflix
NG|NovaGold
NGEN|NervGen Pharma
NGG|National Grid Transco PLC National Grid
NGL|NGL ENERGY PARTNERS
NGNE|Neurogene
NGS|Natural Gas Services Group
NGVC|Natural Grocers by Vitamin Cottage
NGVT|Ingevity
NHC|National HealthCare
NHI|National Health Investors
NHIV|NewHold Investment Corp IV
NHP|National Healthcare Properties
NHS|Neuberger High Yield Strategies Fund
NHTC|Natural Health Trends
NI|NiSource
NIC|Nicolet Bankshares
NICE|NICE
NICM|Nicola Mining
NIE|Virtus Equity & Convertible Income Fund
NIKI|Niki BioSolutions
NIM|Nuveen Select Maturities Municipal Fund
NINE|Nine Energy Service
NIO|NIO
NIPG|NIP Group
NIQ|NIQ Global Intelligence
NIU|Niu Technologies
NIVF|NewGenIvf Group
NIXX|Nixxy
NJR|NewJersey Resources
NKE|Nike
NKLR|Terra Innovatum Global
NKSH|National Bankshares
NKTR|Nektar Therapeutics
NKTX|Nkarta
NKX|Nuveen California AMT-Free Quality Municipal Income Fund
NL|NLI Holdings
NLOP|Net Lease Office Properties
NLST|Netlist
NLY|Annaly Capital Management
NMAD|Nomad Power Solutions
NMAI|Nuveen Multi-Asset Income Fund
NMAX|Newsmax
NMCO|Nuveen Municipal Credit Opportunities Fund
NMFC|New Mountain Finance
NMG|Nouveau Monde Graphite
NMI|Nuveen Municipal High Income Fund
NMIH|NMI Holdings
NML|Neuberger Energy Infrastructure and Income Fund
NMM|Navios Maritime Partners
NMR|Nomura Holdings
NMRA|Neumora Therapeutics
NMRK|Newmark Group
NMS|Nuveen Minnesota Quality Municipal Income Fund
NMT|Nuveen Massachusetts Quality Municipal Income Fund
NMTC|NeuroOne Medical Technologies
NMZ|Nuveen Municipal High Income Opportunity Fund
NN|NextNav
NNDM|Nano Dimension
NNE|Nano Nuclear Energy
NNI|Nelnet
NNN|NNN
NNNN|Anbio Biotechnology
NNOX|NANO-X IMAGING
NNVC|NanoViricides
NNY|Nuveen New York Municipal Income Fund
NOA|North American Construction Group
NOAH|Noah Holdings
NOC|Northrop Grumman
NODK|NI Holdings
NOEM|CO2 Energy Transition
NOG|Northern Oil and Gas
NOK|Nokia
NOMA|NOMADAR
NOMD|Nomad Foods
NORD|Nordicus Partners
NOV|NOV
NOVT|Novanta
NOW|ServiceNow
NP|Neptune Insurance Holdings
NPB|Northpointe Bancshares
NPCE|Neuropace
NPCT|Nuveen Credit and Impact Bond Fund
NPK|National Presto Industries
NPKI|NPK International
NPO|Enpro
NPSCY|Nippon Steel
NPT|Texxon Holding
NPV|Nuveen Virginia Quality Municipal Income Fund
NPWR|NET Power
NRC|NRC Health
NRDS|NerdWallet
NRDY|Nerdy
NREF|NexPoint Real Estate Finance
NRG|NRG Energy
NRGV|Energy Vault Holdings
NRIM|Northrim
NRIX|Nurix Therapeutics
NRK|Nuveen New York AMT-Free Quality Municipal Income Fund
NRO|Neuberger Real Estate Securities Income Fund
NRP|Natural Resource Partners
NRSN|NeuroSense Therapeutics
NRT|North European Oil Royality
NRXP|NRX Pharmaceuticals
NRXS|Neuraxis
NSANY|Nissan
NSC|Norfolk Southern
NSIT|Insight Enterprises
NSLR|Neostellar Capital
NSP|Insperity
NSPR|InspireMD
NSRGY|Nestle
NSRX|Nasus Pharma
NSSC|NAPCO Security Technologies
NSTR|NorthStar Earth & Space Enterprises
NSYS|Nortech Systems
NTAP|NetApp
NTB|Bank of N.T. Butterfield & Son
NTCL|NETCLASS TECHNOLOGY
NTCT|NetScout Systems
NTDOY|Nintendo
NTES|NetEase
NTGR|NETGEAR
NTH|Nth Cycle Holdings
NTHI|NeOnc Technologies Holdings
NTIC|Northern Technologies International
NTIP|Network-1 Technologies
NTLA|Intellia Therapeutics
NTNX|Nutanix
NTR|Nutrien
NTRA|Natera
NTRB|Nutriband
NTRP|NextTrip
NTRS|Northern
NTSK|Netskope
NTST|NetSTREIT
NTWK|NetSol Technologies
NU|Nu Holdings
NUAI|New Era Energy & Digital
NUCL|Eagle Nuclear Energy
NUE|Nucor
NUR|Nuran Wireless
NUS|Nu Skin Enterprises
NUTX|Nutex Health
NUV|Nuveen Municipal Value Fund
NUVB|Nuvation Bio
NUW|Nuveen AMT-Free Municipal Value Fund
NUWE|Nuwellis
NVA|Nova Minerals
NVAX|Novavax
NVCR|NovoCure
NVCT|Nuvectis Pharma
NVDA|NVIDIA
NVEC|NVE
NVG|Nuveen AMT-Free Municipal Credit Income Fund
NVGS|Navigator Gas
NVMI|Nova
NVNO|enVVeno Medical
NVO|Novo Nordisk
NVR|NVR
NVRI|Enviri
NVS|Novartis
NVST|Envista Holdings
NVT|nVent Electric
NVTS|Navitas Semiconductor
NVX|NOVONIX
NWBI|Northwest Bancshares
NWCL|newcleo
NWFL|Norwood Financial
NWG|NatWest Group
NWGL|CL Workshop Group
NWL|Newell Brands
NWN|Northwest Natural Holding
NWPX|NWPX Infrastructure
NWSA|News Corp
NWTG|Newton Golf
NX|Quanex Building Products
NXAT|Nexus Advanced Technologies
NXB|NextBoat Inc. Common Stcok
NXDR|Nextdoor Holdings
NXDT|NexPoint Diversified Real Estate
NXE|Nexgen Energy
NXG|NXG NextGen Infrastructure Income Fund
NXGL|NexGel
NXH|Neighborhood Intelligence, which owns Bed Bath & Beyond
NXL|Nexalin Technology
NXP|Nuveen Select Tax Free Income Portfolio
NXPI|NXP Semiconductors
NXPL|NextPlat
NXRT|NexPoint Residential
NXST|Nexstar Media Group
NXT|Nextpower
NXTS|Nexentis Technologies
NXTT|Next Technology Holding
NYAX|Nayax
NYC|American Strategic Investment
NYT|New York Times
NYXH|Nyxoah
NZF|Nuveen Municipal Credit Income Fund
O|Realty Income
OABI|OmniAb
OBAI|Our Bond
OBDC|Blue Owl Capital
OBE|Obsidian Energy
OBIO|Orchestra BioMed Holdings
OBK|Origin Bancorp
OBMT|Opportunity
OBT|Orange County
OBTC|Osprey Bitcoin
OBX|Obsidian Therapeutics
OC|Owens Corning
OCC|Optical Cable
OCCI|OFS Credit
OCFC|OceanFirst Financial
OCG|Oriental Culture Holding
OCGN|Ocugen
OCS|Oculis Holding
OCSL|Oaktree Specialty Lending
OCTV|Octave Intelligence
OCUL|Ocular Therapeutix
ODC|Oil-Dri Corporation Of America
ODD|ODDITY Tech
ODFL|Old Dominion Freight Line
ODTX|Odyssey Therapeutics
ODYS|Odysight.ai
OEC|Orion
OESX|Orion Energy Systems
OFAL|OFA Group
OFG|OFG
OFIX|Orthofix Medical
OFLX|Omega Flex
OFRM|Once Upon a Farm
OFS|OFS Capital
OGC|OceanaGold
OGE|OGE Energy
OGEN|Oragenics
OGG|Osisko Gold Group
OGI|Organigram Global
OGS|ONE Gas
OHI|Omega Healthcare Investors
OI|O-I Glass
OIA|Invesco Municipal Income Opportunities
OIG|Orion180 Insurance Group
OII|Oceaneering International
OIO|OIO Group
OIS|Oil States International
OKE|ONEOK
OKLO|Oklo
OKTA|Okta
OKUR|OnKure Therapeutics
OKYO|OKYO Pharma
OLB|The OLB Group
OLED|Universal Display
OLLI|Ollie's Bargain Outlet Holdings
OLMA|Olema Oncology
OLN|Olin
OLOX|Olenox Industries
OLP|One Liberty Properties
OM|Outset Medical
OMAB|Grupo Aeroportuario del Centro Norte
OMC|Omnicom Group
OMCL|Omnicell
OMDA|Omada Health
OMER|Omeros
OMF|OneMain Holdings
OMSE|OMS Energy Technologies
OMSW|Ohmyswift
ON|ON Semiconductor
ONB|Old National
ONC|BeOne Medicines
ONCO|Onconetix
ONCY|Oncolytics Biotech
ONDS|Ondas
ONEG|OneConstruction Group
ONEN|ONE Nuclear Energy
ONEW|OneWater Marine
ONFO|Onfolio Holdings
ONIT|Onity Group
ONL|Orion Properties
ONMD|OneMedNet
ONON|On Holding
ONT|Onterris
ONTO|Onto Innovation
OOMA|Ooma
OPAD|Offerpad Solutions
OPAL|OPAL Fuels
OPBK|OP
OPCH|Option Care Health
OPEN|Opendoor Technologies
OPFI|OppFi
OPHC|OptimumBank Holdings
OPHI|OptiPhi Computing
OPI|Office Properties Income
OPK|OPKO Health
OPLN|OPENLANE
OPNW|OpenWorld
OPP|RiverNorth/DoubleLine Strategic Opportunity Fund
OPRA|Opera
OPRT|Oportun Financial
OPRX|OptimizeRx
OPTH|Optimi Health
OPTT|Ocean Power Technologies
OPTU|Optimum Communications
OPTX|Syntec Optics Holdings
OPXS|Optex Systems Holdings
OPY|Oppenheimer Holdings
OR|OR Royalties
ORA|Ormat Technologies
ORBS|Eightco Holdings
ORC|Orchid Island Capital
ORCL|Oracle
ORGO|Organogenesis Holdings
ORI|Old Republic International
ORIC|Oric Pharmaceuticals
ORIO|Orion Digital
ORIQ|Origin Investment Corp I
ORKA|Oruka Therapeutics
ORKT|Orangekloud Technology
ORLY|O'Reilly Automotive
ORMP|Oramed Pharmaceuticals
ORN|Orion Group Holdings Inc. Common
ORRF|Orrstown Financial Services
OSBC|Old Second
OSCR|Oscar Health
OSG|Octave Specialty Group
OSIS|OSI Systems
OSK|Oshkosh
OSPN|OneSpan
OSS|One Stop Systems
OSTX|OS Therapies
OSUR|OraSure Technologies
OSW|OneSpaWorld Holdings
OTEX|Open Text
OTF|Blue Owl Technology Finance
OTIS|Otis Worldwide
OTLK|Outlook Therapeutics
OTLY|Oatly Group
OTTR|Otter Tail
OUST|Ouster
OUT|OUTFRONT Media
OVBC|Ohio Valley Banc
OVID|Ovid Therapeutics
OVLY|Oak Valley
OVV|Ovintiv
OWL|Blue Owl Capital
OWLS|OBOOK Holdings
OWLT|Owlet
OXBR|Oxbridge Re Holdings
OXLC|Oxford Lane Capital
OXM|Oxford Industries
OXSQ|Oxford Square Capital
OXY|Occidental Petroleum
OZK|Bank OZK
P|Everpure
PAA|Plains All American Pipeline
PAAI|Paradium.AI
PAAS|Pan American Silver
PAC|Grupo Aeroportuario Del Pacifico S.A. B. de C.V. Grupo Aeroportuario Del Pacifico S.A. de C.V
PACB|Pacific Biosciences of California
PACK|Ranpak Holdings
PACS|PACS Group
PAG|Penske Automotive Group
PAGP|Plains GP Holdings
PAGS|PagSeguro Digital
PAHC|Phibro Animal Health
PAI|Western Asset Investment Grade Income Fund
PAL|Proficient Auto Logistics
PALI|Palisade Bio
PAM|Pampa Energia
PAMT|PAMT
PANL|Pangaea Logistics Solutions
PANW|Palo Alto Networks
PAR|PAR Technology
PARA|Parabolic Technologies
PARK|Park Dental Partners
PARR|Par Pacific Holdings
PASW|Ping An Biomedical
PATH|UiPath
PATK|Patrick Industries
PAVM|PAVmed
PAVS|Paranovus Entertainment Technology
PAX|Patria Investments
PAXS|PIMCO Access Income Fund
PAY|Paymentus Holdings
PAYC|Paycom Software
PAYO|Payoneer Global
PAYP|PayPay
PAYS|Paysign
PAYX|Paychex
PB|Prosperity Bancshares
PBA|Pembina Pipeline
PBAM|Private Bancorp of America
PBF|PBF Energy
PBFS|Pioneer
PBH|Prestige Consumer Healthcare
PBHC|Pathfinder
PBI|Pitney Bowes
PBLS|Parabilis Medicines
PBM|Psyence Biomedical
PBR|Petroleo Brasileiro S.A. Petrobras
PBT|PBT Land and Minerals
PBYI|Puma Biotechnology
PCAR|PACCAR
PCB|PCB
PCF|High Income Securities Fund
PCG|Pacific Gas & Electric
PCLA|PicoCELA
PCM|PCM Fund
PCN|Pimco Corporate & Income Strategy Fund
PCOR|Procore Technologies
PCQ|PIMCO California Municipal Income Fund
PCSA|Processa Pharmaceuticals
PCT|PureCycle Technologies
PCTY|Paylocity Holding
PCVX|Vaxcyte
PCYO|Pure Cycle
PD|PagerDuty
PDC|Perpetuals.com
PDCC|Pearl Diver Credit
PDD|PDD Holdings
PDEX|Pro-Dex
PDFS|PDF Solutions
PDI|PIMCO Dynamic Income Fund
PDLB|Ponce Financial Group
PDM|Piedmont Realty
PDO|PIMCO Dynamic Income Opportunities Fund
PDS|Precision Drilling
PDSB|PDS Biotechnology
PDT|John Hancock Premium Dividend Fund
PDX|PIMCO Dynamic Income Strategy Fund
PDYN|Palladyne AI
PEB|Pebblebrook Hotel
PEBK|Peoples Bancorp of North Carolina
PEBO|Peoples
PECO|Phillips Edison
PED|Pedevco
PEG|Public Service Enterprise Group
PEGA|Pegasystems
PEN|Penumbra
PENG|Penguin Solutions
PENN|PENN Entertainment
PEO|Adams Natural Resources Fund
PEP|PepsiCo
PEPG|PepGen
PERI|Perion Network
PESI|Perma-Fix Environmental Services
PETS|PetMed Express
PETZ|TDH Holdings
PEW|GrabAGun Digital Holdings
PFAI|Pinnacle Food Group
PFE|Pfizer
PFG|Principal Financial Group
PFGC|Performance Food Group
PFIS|Peoples Financial Services
PFL|PIMCO Income Strategy Fund
PFLT|PennantPark Floating Rate Capital
PFN|PIMCO Income Strategy Fund II
PFS|Provident Financial Services
PFSA|Profusa
PFSI|PennyMac Financial Services
PFX|PhenixFIN
PG|Procter & Gamble
PGC|Peapack-Gladstone Financial
PGEN|Precigen
PGNY|Progyny
PGP|Pimco Global StocksPlus & Income Fund
PGR|Progressive
PGY|Pagaya Technologies
PGZ|Principal Real Estate Income Fund
PH|Parker-Hannifin
PHAR|Pharming Group
PHAT|Phathom Pharmaceuticals
PHG|Koninklijke Philips N.V. NY
PHI|PLDT
PHIN|PHINIA
PHIO|Phio Pharmaceuticals
PHK|Pimco High Income Fund
PHM|PulteGroup
PHOE|Phoenix Asia Holdings
PHOS|First Phosphate
PHR|Phreesia
PHUN|Phunware
PHVS|Pharvaris
PI|Impinj
PICS|PicS
PII|Polaris
PIII|P3 Health Partners
PIM|Franklin Master Intermediate Income
PINE|Alpine Income Property
PINS|Pinterest
PIPR|Piper Sandler
PJT|PJT Partners
PK|Park Hotels & Resorts
PKBK|Parke
PKE|Park Aerospace
PKG|Packaging Corporation of America
PKOH|Park-Ohio Holdings
PKX|POSCO HOLDINGS
PL|Planet Labs
PLAB|Photronics
PLAG|Planet Green Holdings
PLAY|Dave & Buster's Entertainment
PLBC|Plumas
PLBL|Polibeli Group
PLBY|Playboy
PLCI|Pelican Acquisition II
PLD|Prologis
PLG|Platinum Group Metals
PLGO|Pelagos Insurance Capital
PLMR|Palomar Holdings
PLNT|Planet Fitness
PLOW|Douglas Dynamics
PLPC|Preformed Line Products
PLRX|Pliant Therapeutics
PLRZ|Polyrizon
PLSE|Pulse Biosciences
PLSM|Pulsenmore
PLTK|Playtika Holding
PLTR|Palantir Technologies
PLUG|Plug Power
PLUR|Pluri
PLUS|ePlus
PLUT|Plutus Financial Group
PLX|Protalix BioTherapeutics
PLXS|Plexus
PLYX|Polaryx Therapeutics
PM|Philip Morris International
PMA|PMA Graphene Technology Group
PMAX|Powell Max
PMCB|PharmaCyte Biotech
PMEC|Primech Holdings
PMI|Picard Medical
PML|Pimco Municipal Income Fund II
PMM|Franklin Managed Municipal Income
PMN|ProMIS Neurosciences
PMO|Franklin Municipal Opportunities
PMT|PennyMac Mortgage Investment
PMTS|CPI Card Group
PMVP|PMV Pharmaceuticals
PN|PN Smart Energy
PNBK|Patriot National
PNC|PNC Financial Services Group
PNFP|Pinnacle Financial Partners
PNI|Pimco New York Municipal Income Fund II
PNNT|PennantPark Investment
PNR|Pentair
PNRG|PrimeEnergy Resources
PNTG|The Pennant Group
PNW|Pinnacle West Capital
POAS|Phaos Technology Holdings (Cayman)
POCI|Precision Optics
PODC|PodcastOne
PODD|Insulet
POET|POET Technologies
POLA|Polar Power
POM|POMDOCTOR
PONO|Pono Capital Four
PONY|Pony AI
POOL|Pool
POR|Portland General Electric
POST|Post Holdings
POWB|PowerBank
POWI|Power Integrations
POWL|Powell Industries
POWW|Outdoor Holding
PPBT|Purple Biotech
PPC|Pilgrim's Pride
PPCB|Propanc Biopharma
PPG|PPG Industries
PPHC|Public Policy Holding
PPIH|Perma-Pipe International Holdings
PPL|PPL
PPRUY|Kering
PPSI|Pioneer Power Solutions
PPT|Franklin Premier Income
PPTA|Perpetua Resources
PR|Permian Resources
PRAA|PRA Group
PRAX|Praxis Precision Medicines
PRCH|Porch Group
PRCT|PROCEPT BioRobotics
PRDO|Perdoceo Education
PRDSY|Prada
PRE|Prenetics Global
PRFX|PRF Technologies
PRG|PROG Holdings
PRGO|Perrigo
PRGS|Progress Software
PRHI|Presurance Holdings
PRI|Primerica
PRIM|Primoris Services
PRK|Park National
PRKS|United Parks & Resorts
PRLB|Proto Labs
PRLD|Prelude Therapeutics
PRM|Perimeter Group
PRMB|Primo Brands
PRME|Prime Medicine
PRNDY|Pernod Ricard
PROF|Profound Medical
PROK|ProKidney
PROP|Prairie Operating
PROV|Provident Financial Holdings
PRPL|Purple Innovation
PRPO|Precipio
PRQR|ProQR Therapeutics
PRSO|Peraso
PRSU|Pursuit Attractions and Hospitality
PRTA|Prothena
PRTH|Priority Technology Holdings
PRTS|CarParts.com
PRU|Prudential Financial
PRVA|Privia Health Group
PRZO|ParaZero Technologies
PS|Pershing Square
PSA|Public Storage
PSBD|Palmer Square Capital BDC
PSEC|Prospect Capital
PSFE|Paysafe
PSHG|Performance Shipping
PSIG|PS International Group
PSIX|Power Solutions International
PSMT|PriceSmart
PSN|Parsons
PSNY|Polestar Automotive Holding UK
PSO|Pearson
PSQL|Pasqal Holding
PSTL|Postal Realty
PSUS|Pershing Square USA
PSX|Phillips 66
PTC|PTC
PTCT|PTC Therapeutics
PTEN|Patterson-UTI Energy
PTGX|Protagonist Therapeutics
PTHS|Pelthos Therapeutics
PTIV|Pineapple Financial
PTLO|Portillo's
PTN|Palatin Technologies
PTON|Peloton Interactive
PTRN|Pattern Group
PTY|Pimco Corporate & Income Opportunity Fund
PUBM|PubMatic
PUK|Prudential Public
PULM|Pulmatrix
PUMP|ProPetro Holding
PUMSY|Puma
PURR|Hyperliquid Strategies
PUSA|Powerus
PVH|PVH
PVLA|Palvella Therapeutics
PW|Power
PWCM|PowerCompute
PWP|Perella Weinberg Partners
PWR|Quanta Services
PWRL|Powerlaw
PXED|Phoenix Education Partners
PXLW|Pixelworks
PXS|Pyxis Tankers
PYPD|PolyPid
PYPL|PayPal Holdings
PYT|PPlus Tr GSC-2 Tr Ctf Fltg Rate
PYXS|Pyxis Oncology
PZG|Paramount Gold Nevada
PZZA|Papa John's International
Q|Qnity Electronics
QBTS|D-Wave Quantum
QCLS|Q/C Technologies
QCOM|QUALCOMM
QCRH|QCR Holdings
QDEL|QuidelOrtho
QFIN|Qfin Holdings
QGEN|Qiagen
QH|Quhuo
QLYS|Qualys
QMCO|Quantum
QMLS|QumulusAI
QNBC|QNB
QNC|Quantum eMotion
QNME|Quanome Technologies
QNRX|Quoin Pharmaceuticals
QNST|QuinStreet
QNT|Quantinuum
QNTM|Quantum Biopharma
QQQX|Nuveen NASDAQ 100 Dynamic Overwrite Fund
QRHC|Quest Resource Holding
QS|QuantumScape
QSI|Quantum-Si
QSPC|Quantum Space
QSR|Restaurant Brands International
QTEX|QTREX Quantum
QTI|QT Imaging Holdings
QTRX|Quanterix
QTTB|Q32 Bio
QTWO|Q2 Holdings
QUAD|Quad Graphics
QUBT|Quantum Computing
QUCY|Quantum Cyber
QUIK|QuickLogic
QUIT|Achieve Life Sciences
QURE|uniQure
QVCG|QVC Group
QXL|Quantum X Labs
QXO|QXO
R|Ryder System
RA|Brookfield Real Assets Income Fund
RACC|Research Alliance Corporation III
RACD|Research Alliance Corporation IV
RACE|Ferrari
RACV|Research Alliance Corporation V
RADX|Radiopharm Theranostics
RAIL|FreightCar America
RAIN|Rain Enhancement Technologies Holdco
RAL|Ralliant
RAND|Rand Capital
RANI|Rani Therapeutics Holdings
RAPP|Rapport Therapeutics
RARE|Ultragenyx Pharmaceutical
RAVE|Rave Restaurant Group
RAYA|Erayak Power Solution Group
RBA|RB Global
RBB|RBB
RBBN|Ribbon Communications
RBC|RBC Bearings
RBCAA|Republic
RBGLY|Reckitt
RBKB|Rhinebeck
RBLX|Roblox
RBNE|Robin Energy
RBRK|Rubrik
RC|Ready Capital
RCAT|Red Cat Holdings
RCBC|River City Bank
RCEL|Avita Medical
RCG|RENN Fund
RCI|Rogers Communication
RCKT|Rocket Pharmaceuticals
RCKY|Rocky Brands
RCL|Royal Caribbean Cruises
RCMT|RCM Technologies
RCON|Recon Technology
RCS|PIMCO Strategic Income Fund
RCT|RedCloud Holdings
RCUS|Arcus Biosciences
RDCM|Radcom
RDDT|Reddit
RDGT|Ridgetech
RDHL|Redhill Biopharma
RDI|Reading International
RDN|Radian Group
RDNT|RadNet
RDNW|RideNow Group
RDVT|Red Violet
RDW|Redwire
RDWR|Radware
RDY|Dr. Reddy's Laboratories
RDZN|Roadzen
REA|Rare Earths Americas
REAL|The RealReal
REAX|Real REMAX Group
REBN|Reborn Coffee
RECT|Rectitude Holdings
REED|Reed's
REF|Reformation
REFI|Chicago Atlantic Real Estate Finance
REG|Regency Centers
REGN|Regeneron Pharmaceuticals
REI|Ring Energy
REKR|Rekor Systems
RELL|Richardson Electronics
RELX|RELX
RELY|Remitly Global
RENT|Rent the Runway
RENX|RenX Enterprises
REPL|Replimune Group
REPX|Riley Exploration Permian
RERE|ATRenew
RES|RPC
RETO|ReTo Eco-Solutions
REVB|Revelation Biosciences
REX|REX American Resources
REXR|Rexford Industrial Realty
REYN|Reynolds Consumer Products
REZI|Resideo Technologies
RF|Regions Financial
RFI|Cohen & Steers Total Return Realty Fund
RFIL|RF Industries
RFL|Rafael Holdings
RFM|RiverNorth Flexible Municipal Income Fund
RFMZ|RiverNorth Flexible Municipal Income Fund II
RGA|Reinsurance Group of America
RGC|Regencell Bioscience Holdings
RGCO|RGC Resources
RGEN|Repligen
RGLD|Royal Gold
RGNT|Regentis Biomaterials
RGNX|REGENXBIO
RGP|Resources Connection
RGR|Sturm Ruger
RGS|Regis
RGT|Royce Global
RGTI|Rigetti Computing
RH|RH
RHI|Robert Half
RHLD|Resolute Holdings Management
RHP|Ryman Hospitality Properties
RICK|RCI Hospitality Holdings
RIG|Transocean
RIGL|Rigel Pharmaceuticals
RILY|BRC Group Holdings
RIME|Algorhythm Holdings
RIO|Rio Tinto
RIOT|Riot Platforms
RITM|Rithm Capital
RITR|Reitar Logtech Holdings
RIV|RiverNorth Opportunities Fund
RIVN|Rivian Automotive
RJET|Republic Airways Holdings
RJF|Raymond James Financial
RKDA|Arcadia Biosciences
RKLB|Rocket Lab
RKT|Rocket
RKTO|Rocket One
RL|Ralph Lauren
RLAY|Relay Therapeutics
RLGT|Radiant Logistics
RLI|RLI
RLJ|RLJ Lodging
RLMD|Relmada Therapeutics
RLTY|Cohen & Steers Real Estate Opportunities and Income Fund
RLX|RLX Technology
RM|Regional Management
RMBI|Richmond Mutual
RMBS|Rambus
RMCF|Rocky Mountain Chocolate Factory
RMCO|Royalty Management Holding
RMD|ResMed
RMI|RiverNorth Opportunistic Municipal Income Fund
RMIX|Suncrete
RML|Resolution Minerals
RMM|RiverNorth Managed Duration Municipal Income Fund
RMMZ|RiverNorth Managed Duration Municipal Income Fund II
RMNI|Rimini Street
RMR|The RMR Group
RMSG|Real Messenger
RMT|Royce Micro-Cap
RMTI|Rockwell Medical
RMTX|Remix Therapeutics
RNA|Atrium Therapeutics
RNAC|Cartesian Therapeutics
RNAZ|TransCode Therapeutics
RNG|RingCentral
RNGR|Ranger Energy Services
RNR|RenaissanceRe Holdings
RNST|Renasant
RNTX|Rein Therapeutics
RNTZ|Rantizo
RNW|ReNew Energy Global
RNXT|RenovoRx
ROAD|Construction Partners
ROC|Rank One Computing
ROCK|Gibraltar Industries
ROG|Rogers
ROIV|Roivant Sciences
ROK|Rockwell Automation
ROL|Rollins
ROLR|High Roller Technologies
ROMA|Roma Green Finance
ROOT|Root
ROP|Roper Technologies
ROST|Ross Stores
RPAY|Repay Holdings
RPC|Ridgepost Capital
RPD|Rapid7
RPGL|Republic Power Group
RPM|RPM International
RPRX|Royalty Pharma
RPT|Rithm Property
RQI|Cohen & Steers Quality Income Realty Fund
RR|Richtech Robotics
RRBI|Red River Bancshares
RRC|Range Resources
RRGB|Red Robin Gourmet Burgers
RRR|Red Rock Resorts
RRX|Regal Rexnord
RS|Reliance
RSF|RiverNorth Capital and Income Fund
RSG|Republic Services
RSI|Rush Street Interactive
RSKD|Riskified
RSSS|Research Solutions
RSVR|Reservoir Media
RTB|RTB Digital
RTO|Rentokil Initial
RTSN|Retension Pharmaceuticals
RTX|RTX
RUBI|Rubico
RUM|RUM Group
RUN|Sunrun
RUSHA|Rush Enterprises
RVI|Robinhood Ventures Fund I
RVII|Robinhood Ventures Fund II
RVLV|Revolve Group
RVMD|Revolution Medicines
RVP|Retractable Technologies
RVSB|Riverview
RVSN|Rail Vision
RVT|Royce Small-Cap
RVTY|Revvity
RWAY|Runway Growth Finance
RWT|Redwood
RXO|RXO
RXRX|Recursion Pharmaceuticals
RXST|RxSight
RXT|Rackspace Technology
RY|Royal Bank Of Canada
RYAAY|Ryanair Holdings
RYAM|Rayonier Advanced Materials
RYAN|Ryan Specialty Holdings
RYCEY|Rolls-Royce Holdings
RYDE|Ryde Group
RYM|RYTHM
RYN|Rayonier
RYOJ|rYojbaba
RYTM|Rhythm Pharmaceuticals
RYZ|Ryerson Holding
RZAI|Roze AI
RZLT|Rezolute
RZLV|Rezolve AI
S|SentinelOne
SA|Seabridge Gold
SABA|Saba Capital Income & Opportunities Fund II
SABR|Sabre
SABS|SAB Biotherapeutics
SACH|Sachem Capital
SAEN|Genenta Science
SAFE|Safehold
SAFT|Safety Insurance Group
SAGT|SAGTEC GLOBAL
SAH|Sonic Automotive
SAIA|Saia
SAIC|Science Applications International
SAIH|SAIHEAT
SAIL|SailPoint
SAIQ|WISeSat.Space Holdings
SAM|Boston Beer
SAMG|Silvercrest Asset Management Group
SAN|Banco Santander
SANA|Sana Biotechnology
SANG|Sangoma Technologies
SANM|Sanmina
SAP|SAP
SAR|Saratoga Investment
SARO|StandardAero
SATL|Satellogic
SATS|Strive Inc. 15%
SB|Safe Bulkers
SBAC|SBA Communications
SBC|SBC Medical Group Holdings
SBCF|Seacoast Banking Corporation of Florida
SBET|Sharplink
SBFG|SB Financial Group
SBFM|Sunshine Biopharma
SBGI|Sinclair
SBH|Sally Beauty Holdings
SBI|Western Asset Intermediate Muni Fund
SBLK|Star Bulk Carriers
SBMT|Silver Bow Mining
SBR|Sabine Royalty
SBRA|Sabra Health Care
SBS|Companhia de saneamento Basico Do Estado De Sao Paulo - Sabesp
SBSI|Southside Bancshares
SBSW|Sibanye-Stillwater
SBUX|Starbucks
SBXE|SilverBox Corp V
SCAG|Scage Future
SCAT|Southern Cross Acquisition II
SCCO|Southern Copper
SCD|LMP Capital and Income Fund
SCHL|Scholastic
SCHW|Charles Schwab
SCI|Service Corporation International
SCL|Stepan
SCLX|Scilex Holding
SCM|Stellus Capital Investment
SCNI|Scinai Immunotherapeutics
SCNX|Scienture Holdings
SCOR|comScore
SCPQ|Social Commerce Partners
SCSC|ScanSource
SCTX|Scribe Therapeutics
SCWO|374Water
SCYX|SCYNEXIS
SCZM|Santacruz Silver Mining
SD|SandRidge Energy
SDA|SunCar Technology Group
SDEV|Stablecoin Development
SDGR|Schrodinger
SDHC|Smith Douglas Homes
SDHY|PGIM Short Duration High Yield Opportunities Fund
SDOT|Sadot Group
SDRL|Seadrill
SE|Sea
SEAT|Vivid Seats
SEB|Seaboard
SECZ|Securitize
SEDG|SolarEdge Technologies
SEED|Origin Agritech
SEER|Seer
SEG|Seaport Entertainment Group
SEGG|Sports Entertainment Gaming Global
SEI|Solaris Energy Infrastructure
SEIC|SEI Investments
SELF|Global Self Storage
SENEA|Seneca Foods
SENS|Senseonics Holdings
SEPN|Septerna
SER|Serina Therapeutics
SERA|Sera Prognostics
SERV|Serve Robotics
SES|SES AI
SEV|Aptera Motors
SEVN|Seven Hills Realty
SEZL|Sezzle
SF|Stifel Financial
SFBC|Sound Financial
SFBS|ServisFirst Bancshares
SFD|Smithfield Foods
SFHG|Samfine Creation Holdings Group
SFIX|Stitch Fix
SFL|SFL
SFM|Sprouts Farmers Market
SFNC|Simmons First National
SFST|Southern First Bancshares
SFWL|Shengfeng Development
SG|Sweetgreen
SGA|Saga Communications
SGC|Superior Group of
SGHC|Super Group (SGHC)
SGHT|Sight Sciences
SGI|Somnigroup International
SGLD|Scorpio Gold
SGLY|Compower
SGML|Sigma Lithium
SGMT|Sagimet Biosciences
SGP|SpyGlass Pharma
SGRX|SANGRIX
SGRY|Surgery Partners
SGU|Star Group
SHAK|Shake Shack
SHAZ|SharonAI Holdings
SHBI|Shore Bancshares
SHC|Sotera Health
SHEL|Shell
SHEN|Shenandoah Telecommunications
SHG|Shinhan Financial Group
SHIM|Shimmick
SHIP|Seanergy Maritime Holdings
SHLS|Shoals Technologies Group
SHMD|SCHMID Group
SHO|Sunstone Hotel Investors Inc. Sunstone Hotel Investors
SHOE|Shoe Station Group
SHOO|Steven Madden
SHOP|Shopify
SHOT|RMG ML Sports Holdings
SHPH|Shuttle Pharmaceuticals Holdings
SHW|Sherwin-Williams
SI|Shoulder Innovations
SIBN|SI-BONE
SID|Companhia Siderurgica Nacional
SIDU|Sidus Space
SIEB|Siebert Financial
SIEGY|Siemens
SIF|SIFCO Industries
SIFY|Sify Technologies
SIG|Signet Jewelers
SIGA|SIGA Technologies
SIGI|Selective Insurance Group
SII|Sprott
SILC|Silicom
SILO|Silo Pharma
SIM|Grupo Simec
SIMO|Silicon Motion Technology
SIND|Sinda
SINT|SiNtx Technologies
SION|Sionna Therapeutics
SIRI|SiriusXM Holdings
SITE|SiteOne Landscape Supply
SITM|SiTime
SJ|Scienjoy Holding
SJM|The J.M. Smucker
SJT|San Juan Basin Royalty
SKE|Skeena Resources
SKHY|SK hynix
SKIL|Skillsoft
SKIN|SkinHealth Systems
SKM|SK Telecom
SKT|Tanger
SKWD|Skyward Specialty Insurance Group
SKY|Champion Homes
SKYA|SkyAI
SKYD|Skydance
SKYE|Skye Bioscience
SKYH|Sky Harbour Group
SKYQ|Sky Quarry
SKYW|SkyWest
SKYX|SKYX Platforms
SLAB|Silicon Laboratories
SLB|SLB
SLBT|SL Science Holding
SLDB|Solid Biosciences
SLDE|Slide Insurance Holdings
SLDP|Solid Power
SLF|Sun Life Financial
SLG|SL Green Realty
SLGB|Smart Logistics Global
SLGL|Sol-Gel Technologies
SLGN|Silgan Holdings
SLI|Standard Lithium
SLM|SLM
SLMT|Solmate Infrastructure Public
SLN|Silence Therapeutics
SLND|Southland Holdings
SLNG|Stabilis Solutions
SLNH|Soluna Holdings
SLQT|SelectQuote
SLRC|SLR Investment
SLS|SELLAS Life Sciences Group
SLSN|Solesence
SLSR|Solaris Resources
SLTE|Slate Medicines
SLVM|Sylvamo
SLVO|UBS AG ETRACS Silver Shares Covered Call ETNs due April 21 2033
SLXN|Silexion Therapeutics
SM|SM Energy
SMA|SmartStop Self Storage
SMBC|Southern Missouri
SMBK|SmartFinancial
SMC|Summit Midstream
SMCI|Super Micro Computer
SMDS|DS Smith
SMFG|Sumitomo Mitsui Financial Group Inc Un
SMG|Scotts Miracle-Gro
SMHI|SEACOR Marine Holdings
SMID|Smith-Midland
SMJF|SMJ International Holdings
SMMT|Summit Therapeutics
SMP|Standard Motor Products
SMPL|The Simply Good Foods
SMR|NuScale Power
SMRT|SmartRent
SMSI|Smith Micro Software
SMTC|Semtech
SMTI|Sanara MedTech
SMTK|SmartKem
SMWB|Similarweb
SMX|SMX (Security Matters) Public
SMXT|Solarmax Technology
SN|SharkNinja
SNA|Snap-On
SNAL|Snail
SNAP|Snap
SND|Smart Sand
SNDA|Sonida Senior Living
SNDK|Sandisk
SNDL|SNDL
SNDR|Schneider National
SNDX|Syndax Pharmaceuticals
SNES|SenesTech
SNEX|StoneX Group
SNFCA|Security National Financial
SNGX|Soligenix
SNN|Smith & Nephew SNATS
SNOA|Sonoma Pharmaceuticals
SNOW|Snowflake
SNPS|Synopsys
SNSC|SunScout Holding
SNT|Senstar Technologies
SNTG|Sentage Holdings
SNTI|Senti Biosciences Holdings
SNWV|SANUWAVE Health
SNX|TD SYNNEX
SNY|Sanofi
SO|Southern
SOAR|SOAR AI
SOBO|South Bow
SOC|Sable Offshore
SOFI|SoFi Technologies
SOGP|Sound Group
SOHU|Sohu.com
SOLC|Canary Marinade Solana ETF
SOLS|Solstice Advanced Materials
SOLV|Solventum
SON|Sonoco Products
SONM|DNA X
SONO|Sonos
SONY|Sony Group
SOPH|SOPHiA GENETICS
SOR|Source Capital Inc. Cmn Shs of BI
SORA|AsiaStrategy
SOS|SOS
SOTK|Sono-Tek
SOUN|SoundHound AI
SOWG|Sow Good
SPAI|Safe Pro Group
SPB|Spectrum Brands Holdings
SPCB|SuperCom
SPCE|Virgin Galactic Holdings
SPCX|SpaceX
SPE|Special Opportunities Fund
SPFI|South Plains Financial
SPG|Simon Property Group
SPGI|S&P Global
SPH|Suburban Propane Partners
SPHL|Springview Holdings
SPHR|Sphere Entertainment
SPIR|Spire Global
SPMC|Sound Point Meridian Capital
SPNT|SiriusPoint
SPOK|Spok Holdings
SPOT|Spotify Technology
SPPL|SIMPPLE
SPRB|Spruce Biosciences
SPRC|SciSparc
SPRO|Spero Therapeutics
SPRU|Spruce Power Holding
SPRY|ARS Pharmaceuticals
SPSC|SPS Commerce
SPT|Sprout Social
SPTX|Seaport Therapeutics
SPWH|Sportsman's Warehouse Holdings
SPWR|SunPower
SPXC|SPX Technologies
SPXX|Nuveen S&P 500 Dynamic Overwrite Fund
SQFT|Presidio Property
SQM|Sociedad Quimica y Minera
SQNS|Sequans Communications
SR|Spire
SRAD|Sportradar Group
SRBK|SR
SRCE|1st Source
SRE|Sempra
SRFM|Surf Air Mobility
SRG|Seritage Growth Properties
SRI|Stoneridge
SRL|Scully Royalty
SRPT|Sarepta Therapeutics
SRRK|Scholar Rock Holding
SRTA|Strata Critical Medical
SRTM|Stratum Holdings
SRTS|Sensus Healthcare
SRV|NXG Cushing Midstream Energy Fund
SRXH|SRX Global
SRZN|Surrozen
SSB|SouthState Bank
SSBI|Summit State Bank
SSD|Simpson Manufacturing
SSII|SS Innovations International
SSL|Sasol
SSM|Sono Group
SSMR|Sunshine Silver Mining & Refining
SSNC|SS&C Technologies Holdings
SSNLF|Samsung
SSP|E.W. Scripps
SSRM|SSR Mining
SSTK|Shutterstock
SSYS|Stratasys
ST|Sensata Technologies Holding
STAA|STAAR Surgical
STAG|Stag Industrial
STAK|STAK
STBA|S&T
STC|Stewart Information Services
STDN|Standard Nuclear
STE|STERIS
STEP|StepStone Group
STEW|SRH Total Return Fund
STEX|Streamex
STFS|Star Fashion Culture Holdings
STG|Sunlands Technology Group
STGW|Stagwell
STHO|Star Holdings
STI|Solidion Technology
STIM|Neuronetics
STK|Columbia Seligman Premium Technology Growth Fund
STKE|Sol Strategies
STKH|Steakholder Foods
STKS|The ONE Group Hospitality
STLA|Stellantis
STLD|Steel Dynamics
STLN|Starling Oncology
STM|STMicroelectronics
STN|Stantec
STNE|StoneCo
STNG|Scorpio Tankers
STOK|Stoke Therapeutics
STRA|Strategic Education
STRL|Sterling Infrastructure
STRO|Sutro Biopharma
STRR|Star Equity Holdings
STRT|STRATTEC SECURITY
STRW|Strawberry Fields
STRZ|Starz Entertainment
STT|State Street
STTK|Shattuck Labs
STUB|StubHub Holdings
STVN|Stevanato Group
STWD|STARWOOD PROPERTY TRUST INC. Starwood Property
STX|Seagate Technology Holdings
STXS|Stereotaxis
STZ|Constellation Brands
SU|Suncor Energy
SUGP|SU Group Holdings
SUI|Sun Communities
SUIG|Sui Group Holdings
SUIS|Canary Staked SUIS ETF
SUJA|Suja Life
SUN|Sunoco
SUNB|Sunbelt Rentals Holdings
SUNC|SunocoCorp
SUNE|SUNation Energy
SUNS|Sunrise Realty
SUPA|Superplanet
SUPN|Supernus
SUPV|Grupo Supervielle
SUPX|SuperX AI Technology
SURG|SurgePays
SUZ|Suzano
SVC|Service Properties
SVCC|Stellar V Capital
SVCO|Silvaco Group
SVIA|Silvia
SVM|Silvercorp Metals
SVNDY|Seven & i
SVRA|Savara
SVRE|SaverOne 2014
SVRN|SVRN
SVV|Savers Value Village
SW|Smurfit WestRock
SWAG|Stran
SWBI|Smith & Wesson Brands
SWIM|Latham Group
SWK|Stanley Black & Decker
SWKS|Skyworks Solutions
SWMR|Swarmer
SWRD|Stewards
SWVL|Swvl Holdings
SWX|Southwest Gas Holdings
SWZ|Total Return Securities Fund
SXC|SunCoke Energy
SXI|Standex International
SXT|Sensient Technologies
SXTC|China SXT Pharmaceuticals
SXTP|60 Degrees Pharmaceuticals
SY|So-Young International
SYBT|Stock Yards
SYF|Synchrony Financial
SYK|Stryker
SYM|Symbotic
SYNA|Synaptics
SYNX|Silynxcom
SYPR|Sypris Solutions
SYRE|Spyre Therapeutics
SYY|Sysco
T|AT&T
TAC|TransAlta
TACT|TransAct Technologies
TAK|Takeda Pharmaceutical
TAL|TAL Education Group
TALO|Talos Energy
TANH|Tantech Holdings
TAOP|Taoping
TAOX|Tao Synergies
TAP|Molson Coors Beverage
TARA|Protara Therapeutics
TARS|Tarsus Pharmaceuticals
TASK|TaskUs
TATT|TAT Technologies
TAYD|Taylor Devices
TBBB|BBB Foods
TBBK|The
TBCH|Turtle Beach
TBCV|Thunder Bridge Capital Partners V
TBI|TrueBlue
TBLA|Taboola.com
TBLD|Thornburg Income Builder Opportunities
TBN|Tamboran Resources
TC|Token Cat
TCBK|TriCo Banc
TCBS|Texas Community Bancshares
TCBX|Third Coast Bancshares
TCEHY|Tencent
TCI|Transcontinental Realty Investors
TCMD|Tactile Systems Technology
TCOM|Trip.com Group
TCPC|BlackRock TCP Capital
TCRT|Alaunos Therapeutics
TCRX|TScan Therapeutics
TCX|Tucows
TD|Toronto Dominion Bank
TDAY|USA TODAY
TDC|Teradata
TDF|Templeton Dragon Fund
TDG|Transdigm Group
TDIC|Dreamland
TDOC|Teladoc Health
TDOG|21Shares Dogecoin ETF
TDOT|21shares Polkadot Staking ETF
TDS|Telephone and Data Systems
TDTH|Trident Digital Tech Holdings
TDUP|ThredUp
TDW|Tidewater
TDY|Teledyne Technologies
TE|T1 Energy
TEAM|Atlassian
TECK|Teck Resources
TECX|Tectonic Therapeutic
TEI|Templeton Emerging Markets Income Fund
TEL|TE Connectivity
TELA|TELA Bio
TELO|Telomir Pharmaceuticals
TEM|Tempus AI
TEN|Tsakos Energy Navigation
TENB|Tenable Holdings
TENX|Tenax Therapeutics
TEO|Telecom Argentina
TER|Teradyne
TEVA|Teva Pharmaceutical Industries
TEX|Terex
TFC|Truist Financial
TFII|TFI International
TFIN|Triumph Financial
TFPM|Triple Flag Precious Metals
TFSL|TFS Financial
TFX|Teleflex
TG|Tredegar
TGB|Trekor Metals
TGE|The Generation Essentials Group
TGEN|Tecogen
TGLS|Tecnoglass Holdings
TGS|Transportadora de Gas del Sur SA TGS
TGT|Target
TGTX|TG Therapeutics
TH|Target Hospitality
THC|Tenet Healthcare
THCH|TH International
THFF|First Financial
THG|Hanover Insurance Group
THH|TryHard Holdings
THM|International Tower Hill Mines
THO|Thor Industries
THQ|abrdn Healthcare Opportunities Fund
THRM|Gentherm
THRY|Thryv Holdings
THW|abrdn World Healthcare Fund
THYP|21shares Hyperliquid Staking ETF
TIC|TIC Solutions
TIGO|Millicom International Cellular
TIGR|UP Fintech Holding
TII|Titan Mining
TIL|Instil Bio
TILE|Interface
TIMB|TIM
TIPT|Tiptree
TITN|Titan Machinery
TJX|TJX
TK|Teekay
TKC|Turkcell Iletisim Hizmetleri AS
TKLF|Tokyo Lifestyle
TKNO|Alpha Teknova
TKO|TKO Group Holdings
TKR|Timken
TLF|Tandy Leather Factory
TLIH|Ten-League International Holdings
TLK|PT Telekomunikasi Indonesia Tbk
TLN|Talen Energy
TLNC|Talon Capital
TLPH|Talphera
TLRY|Tilray Brands
TLS|Telos
TLSA|Tiziana Life Sciences
TLSI|TriSalus Life Sciences
TLWR|Talawar Tx
TLX|Telix Pharmaceuticals
TLYS|Tilly's
TM|Toyota
TMC|TMC the metals
TMCI|Treace Medical Concepts
TMCR|The Metals Royalty
TMDE|TMD Energy
TMDX|TransMedics Group
TME|Tencent Music Entertainment Group
TMO|Thermo Fisher Scientific
TMP|Tompkins Financial
TMQ|Trilogy Metals
TMS|Teamshares
TMUS|T-Mobile
TNC|Tennant
TNDM|Tandem Diabetes Care
TNET|TriNet Group
TNGX|Tango Therapeutics
TNK|Teekay Tankers
TNL|Travel Leisure
TNMG|TNL Mediagene
TNON|Tenon Medical
TNXP|Tonix Pharmaceuticals Holding
TNYA|Tenaya Therapeutics
TOL|Toll Brothers
TOMZ|TOMI Environmental Solutions
TONT|Graf Global
TONX|TON Strategy
TOON|Kartoon Studios
TOP|TOP Financial Group
TOPP|Toppoint Holdings
TOPS|TOP Ships
TORO|Toro
TOST|Toast
TOUR|Tuniu
TOVX|Theriva Biologics
TOWN|TowneBank
TOYO|TOYO
TP|Ticketplus
TPB|Turning Point Brands
TPC|Tutor Perini
TPCS|TechPrecision
TPET|Trio Petroleum
TPG|TPG
TPL|Texas Pacific Land
TPR|Tapestry
TPST|Tempest Therapeutics
TPVG|TriplePoint Venture Growth BDC
TR|Tootsie Roll Industries
TRAK|ReposiTrak
TRAW|Traws Pharma
TRAX|First Tracks Biotherapeutics
TRBG|TurboGen
TRC|Tejon Ranch
TRDA|Entrada Therapeutics
TREE|LendingTree
TREO|Tactical Resources
TREX|Trex
TRGP|Targa Resources
TRGS|TRG Latin America Acquisitions
TRI|Thomson Reuters
TRIB|Trinity Biotech
TRIN|Trinity Capital
TRIP|TripAdvisor
TRLN|Treeline Biosciences
TRLV|Trulieve Cannabis
TRMB|Trimble
TRMD|TORM
TRMK|Trustmark
TRN|Trinity Industries
TRNO|Terreno Realty
TRNR|Interactive Strength
TRNS|Transcat
TRON|Tron
TROW|T. Rowe Price Group
TROX|Tronox Holdings
TRP|TC Energy
TRS|TriMas
TRSG|Tungray Technologies
TRST|TrustCo Bank Corp NY
TRT|Trio-Tech International
TRTX|TPG RE Finance
TRU|TransUnion
TRUG|TruGolf Holdings
TRUP|Trupanion
TRV|The Travelers
TRVG|trivago
TRVI|Trevi Therapeutics
TRX|TRX Gold
TRXB|TRex Bio
TS|Tenaris
TSAT|Telesat
TSBK|Timberland
TSCO|Tractor Supply
TSEM|Tower Semiconductor
TSGB|Treasure Global
TSHA|Taysha Gene Therapies
TSI|TCW Strategic Income Fund
TSLA|Tesla
TSLX|Sixth Street Specialty Lending
TSM|Taiwan Semiconductor Manufacturing
TSN|Tyson Foods
TSQ|Townsquare Media
TSSI|TSS
TSUI|21Shares Sui Staking ETF
TT|Trane Technologies
TTAM|Titan America
TTAN|ServiceTitan
TTC|Toro
TTD|The Trade Desk
TTE|TotalEnergies
TTEC|TTEC Holdings
TTEK|Tetra Tech
TTGT|TechTarget
TTI|Tetra Technologies
TTMI|TTM Technologies
TTNDY|Techtronic Industries
TTRX|Turn Therapeutics
TTWO|Take-Two Interactive Software
TU|Telus
TULP|Bloomia Holdings
TURB|Turbo Energy
TUSK|Mammoth Energy Services
TUYA|Tuya
TV|Grupo Televisa S.A.B
TVE|Tennessee Valley Authority
TVGN|Tevogen
TVRD|Tvardi Therapeutics
TVTX|Travere Therapeutics
TW|Tradeweb Markets
TWAV|TaoWeave
TWFG|TWFG
TWG|Top Wealth Group Holding
TWI|Titan International
TWIN|Twin Disc
TWLO|Twilio
TWLV|Twelve Seas Investment Company III
TWN|Taiwan Fund
TWST|Twist Bioscience
TX|Ternium S.A. Ternium
TXCP|Texas Capital Bancshares
TXG|10x Genomics
TXMD|TherapeuticsMD
TXN|Texas Instruments
TXNM|TXNM Energy
TXO|TXO Partners
TXR|Torex Resources
TXRH|Texas Roadhouse
TXT|Textron
TY|Tri Continental
TYG|Tortoise Energy Infrastructure
TYGO|Tigo Energy
TYL|Tyler Technologies
TYRA|Tyra Biosciences
TZOO|Travelzoo
U|Unity Software
UAA|Under Armour
UAL|United Airlines Holdings
UAMY|United States Antimony
UAN|CVR Partners
UAVS|AgEagle Aerial Systems
UBCP|United
UBER|Uber Technologies
UBS|UBS Group AG Registered
UBSI|United Bankshares
UCAR|U Power
UCB|United Community Banks
UCL|uCloudlink Group
UCTT|Ultra Clean Holdings
UDR|UDR
UE|Urban Edge Properties
UEC|Uranium Energy
UEIC|Universal Electronics
UFCS|United Fire Group
UFG|Uni-Fuels Holdings
UFI|Unifi
UFPI|UFP Industries
UFPT|UFP Technologies
UG|United-Guardian
UGI|UGI
UGP|Ultrapar Participacoes
UHAL|U-Haul Holding
UHAL.B|U-Haul Holding Company Series N Non
UHS|Universal Health Services
UHT|Universal Health Realty Income
UI|Ubiquiti
UIS|Unisys Corporation New
UK|Ucommune International
UL|Unilever
ULBI|Ultralife
ULCC|Frontier Group Holdings
ULH|Universal Logistics Holdings
ULS|UL Solutions
ULTA|Ulta Beauty
UMAC|Unusual Machines
UMBF|UMB Financial
UMC|United Microelectronics
UMH|UMH Properties
UNB|Union Bankshares
UNCY|Unicycive Therapeutics
UNF|Unifirst
UNFI|United Natural Foods
UNH|UnitedHealth Group
UNIT|Uniti Group
UNM|Unum Group
UNP|Union Pacific
UNTY|Unity
UONE|Urban One
UONEK|Urban One Inc. Class D
UP|Wheels Up Experience
UPB|Upstream Bio
UPBD|Upbound Group
UPC|Universe Pharmaceuticals
UPLD|Upland Software
UPS|United Parcel Service
UPST|Upstart Holdings
UPWK|Upwork
UPXI|Upexi
URBN|Urban Outfitters
URG|Ur Energy
URGN|UroGen Pharma
URI|United Rentals
UROY|Uranium Royalty
USA|Liberty All-Star Equity Fund
USAC|USA Compression Partners
USAR|USA Rare Earth
USAS|Americas Gold and Silver
USAU|U.S. Gold
USB|U.S. Bancorp
USBC|USBC
USCB|USCB Financial Holdings
USDE|StablecoinX
USEA|United Maritime
USFD|US Foods Holding
USGO|U.S. GoldMining
USIO|Usio
USLM|United States Lime & Minerals
USNA|USANA Health Sciences
USOI|UBS AG ETRACS Crude Oil Shares Covered Call ETNs due April 24 2037
USPH|U.S. Physical Therapy
UTF|Cohen & Steers Infrastructure Fund
UTG|Reaves Utility Income Fund
UTHR|United Therapeutics
UTI|Universal Technical Institute
UTL|UNITIL
UTMD|Utah Medical Products
UTSI|UTStarcom Holdings
UUUU|Energy Fuels
UVE|UNIVERSAL INSURANCE HOLDINGS
UVSP|Univest Financial
UVV|Universal
UWMC|UWM Holdings
UXIN|Uxin
UZX|Linkage Global
V|Visa
VABK|Virginia National Bankshares
VAC|Marriott Vacations Worldwide
VAI|Valor Energy
VALE|VALE
VALN|Valneva
VALU|Value Line
VANI|Vivani Medical
VATE|INNOVATE
VAVX|VanEck Avalanche ETF
VBF|Invesco Bond Fund
VBIO|Valion Bio
VBNB|VanEck BNB ETF
VC|Visteon
VCEL|Vericel
VCIG|VCI Global
VCRE|Vicore Pharma Holding
VCTR|Victory Capital Holdings
VCV|Invesco California Value Municipal Income
VCX|Fundrise Innovation Fund
VCYT|Veracyte
VECO|Veeco Instruments
VEEA|Veea
VEEE|Twin Vee PowerCats
VEEV|Veeva Systems
VEL|Velocity Financial
VELO|Velo3D
VENU|Venu Holding
VEON|VEON
VERA|Vera Therapeutics
VERI|Veritone
VERU|Veru
VERX|Vertex
VESI|Vesicor Therapeutics Holdings
VET|Vermilion Energy Inc. Common
VFC|VF Corp
VFF|Village Farms International
VFS|VinFast Auto
VG|Venture Global
VGAS|Verde Clean Fuels
VGI|Virtus Global Multi-Sector Income Fund
VGM|Invesco Trust for Investment Grade Municipals
VGNT|Versigent
VGZ|Vista Gold
VHC|VirnetX Holding
VHCP|Vine Hill Capital Investment Corp. II
VHI|Valhi
VHUB|VenHub Global
VIA|Via Transportation
VIAV|Viavi Solutions
VICI|VICI Properties
VICR|Vicor
VIDA|VIDA Global
VIK|Viking Holdings
VINP|Vinci Compass Investments
VIOT|Viomi Technology
VIP|Vulcan Infrastructure and Power
VIPS|Vipshop Holdings
VIR|Vir Biotechnology
VIRC|Virco Manufacturing
VIRT|Virtu Financial
VISN|Vistance Networks
VIST|Vista Energy
VITL|Vital Farms
VIV|Telefonica Brasil
VIVK|Vivakor
VIVO|VivoPower
VIVS|VivoSim Labs
VJET|Flyte Aviation
VKI|Invesco Advantage Municipal Income Trust II
VKQ|Invesco Municipal
VKTX|Viking Therapeutics
VLGEA|Village Super Market
VLN|Valens Semiconductor
VLO|Valero Energy
VLRS|Controladora Vuela Compania de Aviacion
VLT|Invesco High Income Trust II
VLTO|Veralto
VLY|Valley National
VMAR|Vision Marine Technologies
VMC|Vulcan Materials
VMD|Viemed Healthcare
VMET|Versamet Royalties
VMI|Valmont Industries
VMO|Invesco Municipal Opportunity
VMRK|Vivmark Residential
VNCE|Vince Holding
VNDA|Vanda Pharmaceuticals
VNET|VNET Group
VNO|Vornado Realty
VNOM|Viper Energy
VNRX|VolitionRX
VNT|Vontier
VNTG|Vantage
VOD|Vodafone Group
VOGX|Vogenx
VOR|Vor Biopharma
VOXR|Vox Royalty
VOYA|Voya Financial
VOYG|Voyager Technologies
VPG|Vishay Precision Group
VPV|Invesco Pennsylvania Value Municipal Income
VRA|Vera Bradley
VRAX|Virax Biolabs Group
VRCA|Verrica Pharmaceuticals
VRDN|Viridian Therapeutics
VREX|Varex Imaging
VRM|Vroom
VRNS|Varonis Systems
VRRM|Verra Mobility
VRSA|Versa
VRSK|Verisk Analytics
VRSN|VeriSign
VRT|Vertiv Holdings
VRTS|Virtus Investment Partners
VRTX|Vertex Pharmaceuticals
VRXA|Veraxa Biotech
VS|Versus Systems
VSA|VisionSys AI
VSAT|ViaSat
VSEC|VSE
VSH|Vishay Intertechnology
VSNT|Versant Media Group
VSOL|VanEck Solana ETF
VST|Vistra
VSTM|Verastem
VSTS|Vestis
VSXY|Victorias Secret
VTEX|VTEX
VTGN|Vistagen Therapeutics
VTIX|Virtuix Holdings
VTMX|Corporacion Inmobiliaria Vesta
VTN|Invesco Trust for Investment Grade New York Municipals
VTOL|Bristow Group
VTR|Ventas
VTRS|Viatris
VTS|Vitesse Energy
VTSI|VirTra
VTVT|vTv Therapeutics
VUZI|Vuzix
VVR|Invesco Senior Income
VVV|Valvoline
VVVV|vVARDIS Holding
VVX|V2X
VWAGY|Volkswagen
VWAV|VisionWave Holdings
VYGR|Voyager Therapeutics
VYLR|Vylor
VYX|NCR Voyix
VZ|Verizon Communications
VZLA|Vizsla Silver
W|Wayfair
WAB|Westinghouse Air Brake Technologies
WABC|Westamerica
WAFD|WaFd
WAFU|Wah Fu Education & Technology Group
WAL|Western Alliance
WASH|Washington
WAT|Waters
WATR|Air Water Ventures
WATT|Energous
WAVE|Eco Wave Power Global
WAY|Waystar Holding
WB|Weibo
WBI|WaterBridge Infrastructure
WBTN|WEBTOON Entertainment
WBUY|WEBUY GLOBAL
WBX|Wallbox
WCC|WESCO International
WCCB|West Coast Community
WCN|Waste Connections
WCT|Wellchange Holdings
WD|Walker & Dunlop
WDAY|Workday
WDC|Western Digital
WDFC|WD-40
WDH|Waterdrop
WDI|Western Asset Diversified Income Fund
WDS|Woodside Energy Group
WEA|Western Asset Bond Fund Share of
WEC|WEC Energy Group
WELL|Welltower
WEN|Wendy's
WENC|West Enclave Merger
WERN|Werner Enterprises
WES|Western Midstream Partners
WEST|Westrock Coffee
WETH|Wetouch Technology
WETO|Wetour Robotics
WEX|WEX
WEYS|Weyco Group
WF|Woori Financial Group
WFC|Wells Fargo
WFCF|Where Food Comes From
WFF|WF Holding
WFG|West Fraser Timber
WFRD|Weatherford International
WGO|Winnebago Industries
WGS|GeneDx Holdings
WH|Wyndham Hotels & Resorts
WHD|Cactus
WHF|WhiteHorse Finance
WHG|Westwood Holdings Group
WHK|WhiteHawk Minerals
WHLR|Wheeler Real Estate Investment
WHR|Whirlpool
WHWK|Whitehawk Therapeutics
WIA|Western Asset Inflation-Linked Income Fund
WIMI|WiMi Hologram Cloud
WINA|Winmark
WING|Wingstop
WIT|Wipro
WIW|Western Asset Inflation-Linked Opportunities & Income Fund
WIX|Wix.com
WK|Workiva
WKC|World Kinect
WKHS|Workhorse Group
WKSP|Worksport
WLCO|Wilco 63
WLDN|Willdan Group
WLDS|Wearable Devices
WLFC|Willis Lease Finance
WLK|Westlake
WLKP|Westlake Chemical Partners
WLTH|Wealthfront
WLY|John Wiley & Sons
WM|Waste Management
WMB|Williams
WMG|Warner Music Group
WMK|Weis Markets
WMS|Advanced Drainage Systems
WMT|Walmart
WNC|Wabash National
WNEB|Western New England
WNW|Meiwu Technology
WOK|WORK Medical Technology Group
WOLF|Wolfspeed
WOOF|Petco Health and Wellness
WOR|Worthington Enterprises
WORX|SCWorx
WPC|W. P. Carey
WPM|Wheaton Precious Metals
WPP|WPP
WQEY|WISeQey
WRAP|Wrap Technologies
WRB|W.R. Berkley
WRBY|Warby Parker
WRD|WeRide
WRLD|World Acceptance
WRN|Western Copper and Gold
WS|Worthington Steel
WSBC|WesBanco
WSBF|Waterstone Financial
WSBK|Winchester
WSC|WillScot Holdings
WSE|Wise Group
WSFS|WSFS Financial
WSHP|WeShop Holdings
WSM|Williams-Sonoma
WSO|Watsco
WST|West Pharmaceutical Services
WT|WisdomTree
WTBA|West
WTF|Waton Financial
WTFC|Wintrust Financial
WTI|W&T Offshore
WTM|White Mountains Insurance Group
WTRG|Essential Utilities
WTS|Watts Water Technologies
WTTR|Select Water Solutions
WTW|Willis Towers Watson Public
WU|Western Union
WULF|TeraWulf
WVE|Wave Life Sciences
WVVI|Willamette Valley Vineyards
WW|WW International
WWB|Windward Bio Group
WWD|Woodward
WWR|Westwater Resources
WWW|Wolverine World Wide
WXM|WF International
WY|Weyerhaeuser
WYFI|WhiteFiber
WYHG|Wing Yip Food Holdings Group
WYNN|Wynn Resorts
WYY|WidePoint
XAIR|Beyond Air
XBIO|Xenetic Biosciences
XBIT|XBiotech
XBP|XBP Global Holdings
XCH|XCHG
XCUR|Exicure
XE|X-Energy
XEL|Xcel Energy
XELB|Xcel Brands
XENE|Xenon Pharmaceuticals
XERS|Xeris Biopharma Holdings
XFLH|XFLH Capital
XFLT|XAI Floating Rate & Alternative Income
XFOR|X4 Pharmaceuticals
XGN|Exagen
XGPU|Reliance Global Group
XHG|XChange TEC.INC
XHLD|TEN Holdings
XHR|Xenia Hotels & Resorts
XIFR|XPLR Infrastructure
XIII|Churchill Capital Corp XIII
XLAB|Exascale Labs Holdings
XLO|Xilio Therapeutics
XMAX|XMAX
XMTR|Xometry
XNCR|Xencor
XNDU|Xanadu Quantum Technologies
XNET|Xunlei
XOM|ExxonMobil Holdings
XOS|Xos
XPEL|XPEL
XPER|Xperi
XPEV|XPeng
XPL|Solitario Resources
XPO|XPO
XPOF|Xponential Fitness
XPON|Expion Energy
XPRO|Expro
XRAY|DENTSPLY SIRONA
XRN|Chiron Real Estate
XRPC|Canary XRP ETF
XRPN|Evernorth Holdings
XRTX|XORTX Therapeutics
XRX|Xerox Holdings
XSLL|Xsolla SPAC 1
XTER|Xterax Corporation II
XTIA|XTI Aerospace
XTLB|XTL Biopharmaceuticals
XTND|Xtend AI Robotics
XTNT|Xtant Medical Holdings
XWEL|XWELL
XXI|Twenty One Capital
XXII|22nd Century Group
XYF|X Financial
XYL|Xylem
XYZ|Block
XZO|Exzeo Group
YAAS|Youxin Technology
YALA|Yalla Group
YARW|Yarrow Bioscience
YB|Yuanbao
YCBD|cbdMD
YDDL|One and One Green Technologies.
YDES|YD Bio
YDKG|Yueda Digital Holding
YELP|Yelp
YETI|YETI Holdings
YEXT|Yext
YFOR|YYForce
YHC|LQR House
YHGJ|Yunhong Green CTI
YIBO|Planet Image International
YICC|Yorkville International Capital
YJ|Yunji
YMAT|J-Star Holding
YMM|Full Truck Alliance
YMT|Yimutian
YORW|York Water
YOU|Clear Secure
YOUL|Youlife Group
YPF|YPF Sociedad Anonima
YQ|17 Education & Technology Group
YRD|Yiren Digital
YSAG|Texas Precious Metals Trust Y'all Street Physical Silver ETF
YSAU|Texas Precious Metals Trust Y'all Street Physical Gold ETF
YSG|Yatsen Holding
YSS|York Space Systems
YSWY|Yesway
YSXT|YSX Tech.
YTRA|Yatra Online
YUM|Yum! Brands
YUMC|Yum China Holdings
YXT|YXT.COM GROUP HOLDING
YYAI|AiRWA
Z|Zillow Group
ZBAO|Zhibao Technology
ZBH|Zimmer Biomet Holdings
ZBIO|Zenas BioPharma
ZBRA|Zebra Technologies
ZCMD|Zhongchao
ZD|Ziff Davis
ZDAI|DirectBooking Technology
ZDGE|Zedge
ZENA|ZenaTech
ZEO|Zeo Energy
ZEPP|Zepp Health
ZETA|Zeta Global Holdings
ZG|Zillow Group
ZGN|Ermenegildo Zegna
ZH|Zhihu
ZIM|ZIM Integrated Shipping Services
ZION|Zions Bancorporation N.A
ZIP|ZipRecruiter
ZJK|ZJK Industrial
ZJYL|JIN MEDICAL INTERNATIONAL
ZKH|ZKH Group
ZKIN|ZK International Group
ZLAB|Zai Lab
ZM|Zoom Communications
ZNB|Zeta Network Group
ZNTL|Zentalis Pharmaceuticals
ZOAR|Zoar
ZONE|Zone Frontier
ZOOZ|ZOOZ Strategy
ZS|Zscaler
ZSQR|Z Squared
ZSTK|ZeroStack
ZTG|Zenta Group
ZTO|ZTO Express (Cayman)
ZTR|Virtus Total Return Fund
ZTS|Zoetis
ZUMZ|Zumiez
ZURA|Zura Bio
ZVIA|Zevia
ZVRA|Zevra Therapeutics
ZWS|Zurn Elkay Water Solutions
ZYBT|Zhengye Biotechnology Holding
ZYME|Zymeworks
ZYMX|JBDI Holdings
ZYN|PTL
"""
SHORT = """
AAL|american
AG|first majestic
AI|c3,c3 ai,c three,c three ai,see three ai
MTB|m and t
AAOI|applied opto
AAPG|ascentage
ABCL|abcellera
ACHR|archer
ADI|analog
ADM|archer daniels
AEHR|aehr
AEM|agnico,agnico eagle
AGI|alamos
AGLT|agility
ALGM|allegro
ALK|alaska,alaska airlines
ALSN|allison
AMAT|applied
AMBQ|ambiq
AQN|algonquin
ARE|alexandria
ARIS|aris
ARW|arrow,arrow electronics
ASTS|ast,ast space mobile,a s t space mobile
ATAT|atour
ATMU|atmus
AU|anglogold
AUR|aurora
AVY|avery
AWI|armstrong
AXTA|axalta
B|barrick,barrick gold
BA|spirit aero,spirit aerosystems
BAH|booz,booz allen
BBAI|bigbear,big bear,bigbear ai,big bear ai,bigbearai
BCC|boise
BDX|becton,becton dickinson
BIRD|allbirds,all birds
BKD|brookdale
BKR|baker
BMNR|bitmine,bit mine
BMY|bristol,bristol myers
BRSL|brightstar
BUD|anheuser
CAI|caris
CATY|cathay
CCI|crown
CDE|coeur
CECO|ceco,ceco environmental
CEG|constellation
CFG|citizens,citizens bank
CFR|frost,frost bank,cullen frost
CGAU|centerra
CHDN|churchill,churchill downs
CHPT|chargepoint,charge point
CIFR|cipher,cipher mining
CLBT|cellebrite
CLF|cleveland cliffs,cliffs
CLOV|clover health
COLM|columbia
CON|concentra
COP|conoco,conoco phillips
CPT|camden
CRDO|credo
CRGY|crescent
CRK|comstock
CRUS|cirrus
CW|curtiss,curtiss wright
CWK|cushman,cushman and wakefield
CWST|casella
DAR|darling
DBD|diebold
DDS|dillards,dillard s
DNN|denison
DRS|leonardo
ECG|everus
EGO|eldorado
EL|estee
ELAN|elanco
ELF|elf,elf cosmetics,e l f,e l f cosmetics
EMN|eastman
ENLT|enlight
EPD|enterprise,enterprise products
EQX|equinox
ERIE|erie,erie insurance
ESS|essex
ET|energy transfer
EW|edwards
EXE|chesapeake,chesapeake energy
EXK|endeavour
EXTR|extreme networks
FCX|freeport
FITB|comerica,comerica bank
FLY|firefly
FMS|fresenius
FND|floor and decor
FNV|franco,franco nevada
FOUR|shift 4,shift four
FTAI|ftai
FUBO|fubo
GEN|gen,norton,lifelock,avast
GLNG|golar
GLXY|galaxy
GSHD|goosehead
HAPN|happen bank,lendingclub,lending club
HBM|hudbay
HE|hawaiian,hawaiian electric
HL|hecla
HLI|houlihan
HP|helmerich
HPE|juniper,juniper networks
HURN|huron
HWC|hancock,hancock whitney
HYMC|hycroft
IART|integra
IBM|confluent
IBOC|ibc bank,ibc,international bancshares
IMKTA|ingles
IMO|imperial,imperial oil
INGM|ingram,ingram micro
ISRG|intuitive
ITUB|itau
JBTM|marel
KEY|keybank,key bank
KFY|korn
KGC|kinross
KLIC|kulicke
KMB|kimberly
KMI|kinder
KNX|knight swift,swift transportation
KODK|kodak,eastman kodak
KTOS|kratos
LAMR|lamar
LEGN|legend biotech
LION|lionsgate,lions gate
LNC|lincoln,lincoln financial
LNG|cheniere
LPG|dorian
LSPD|lightspeed
LTM|latam
LYG|lloyds,lloyds bank
MAIN|main street,main street capital
MDA|mda
MFG|mizuho
MGY|magnolia
MH|mcgraw
MLCO|melco
MNR|mach
MPWR|monolithic
MT|arcelor
MTD|mettler
MTG|mgic
MTH|meritage
MTSI|macom
MUFG|mitsubishi
NCLH|norwegian,norwegian cruise
NE|noble
NPSCY|us steel,u s steel,united states steel,nippon steel
NSC|norfolk
NVO|novo
NVT|nvent
O|realty income,realty
OBK|origin bank,origin bancorp
OC|owens
ON|on semi,onsemi
ONTO|onto,onto innovation
P|pure storage
PAG|penske
PANW|palo
PBA|pembina
PBI|pitney
PBR|petrobras,petro bras
PEB|pebblebrook
PH|parker
PIPR|piper
PL|planet
PONY|pony,pony ai
PPC|pilgrims
PRAX|praxis
PRCT|procept
PRDO|perdoceo
PS|pershing,pershing square
PTEN|patterson
REG|regency
REXR|rexford
REYN|reynolds
RHP|ryman
RJF|raymond
RKLB|rocketlab
RL|ralph
ROIV|roivant
RRC|range
RUM|rumble
SAN|santander
SBRA|sabra
SBSW|sibanye
SEI|solaris
SHW|sherwin
SIG|signet
SITE|siteone,site one
SMG|scotts
SMR|nuscale,new scale,nu scale
SNDR|schneider
SOUN|soundhound,sound hound,soundhound ai
SPCE|virgin,virgin galactic
SPG|simon
STAA|staar
STAG|stag
STLD|steel dynamics
STM|stmicro,st micro
STRL|sterling
STWD|starwood
SUNC|sunococorp,sunoco corp
SVM|silvercorp
SVV|savers
SW|smurfit
SWK|stanley,black and decker
SWKS|qorvo
TD|td bank
TEM|tempus
TEVA|teva
TMO|thermo
TNDM|tandem
TR|tootsie
TRI|thomson
TSLX|sixth street
TW|tradeweb
TWST|twist
TXCP|texas capital,texas capital bancshares,texas capital bank
UAL|united
URBN|urban
USAC|usa compression
USB|us bank,u s bank
VECO|veeco
VFC|vf
VFS|vinfast
VRSK|verisk
VSH|vishay
VZLA|vizsla
WFC|wells
WMK|weis
WPM|wheaton
WTW|willis
WWW|wolverine
YOU|clear
ZBH|zimmer
ZD|ziff
ZION|zions,zions bank
ZWS|zurn
"""  # what people call them for short, and a few that aren't on the New York or Nasdaq lists. By hand
PRIVATE = """
aldi|aldi
alo yoga|alo,alo yoga
anduril|anduril
anytime fitness|anytime fitness
arbys|arbys
arizona iced tea|arizona iced tea
associated press|associated press
bacardi|bacardi,grey goose,patron
barnes and noble|barnes and noble
barstool|barstool,barstool sports
baskin robbins|baskin robbins
best western|best western
bloomberg|bloomberg
bojangles|bojangles
bose|bose
bridgewater|bridgewater
buc ees|buc ees,bucees
buffalo trace|buffalo trace,fireball,pappy van winkle
buffalo wild wings|b dubs,buffalo wild wings
canva|canva
cargill|cargill
carhartt|carhartt
chanel|chanel
chick fil a|chic fil a,chick fil,chick fil a,chick filet,chick filet a,chick fillet,chick phil a,chickfila
citadel|citadel
crayola|crayola
crossfit|crossfit
culvers|culvers
databricks|databricks
deloitte|deloitte
dennys|dennys
directv|direct tv,directv
discord|discord
dunkin|dunkin,dunkin donuts
dyson|dyson
ea|apex legends,battlefield,ea,ea sports,electronic arts,madden,the sims
enterprise rent a car|enterprise car rental,enterprise rent a car
epic games|epic games,fortnite,rocket league,unreal engine
equinox|equinox fitness,equinox gym
ernst and young|ernst and young
fanatics|fanatics
fender|fender
fidelity|fidelity
five guys|five guys
four seasons|four seasons
gibson guitars|gibson guitars
golds gym|golds gym
grammarly|grammarly
h e b|h e b,heb
hallmark|hallmark
high noon|high noon
hobby lobby|hobby lobby
huawei|huawei
ikea|ikea
in n out|in n out,in n out burger
jcpenney|jc penney,jcpenney
jimmy johns|jimmy johns
kalshi|kalshi
koch industries|koch industries
kohler|kohler
kpmg|kpmg
kraken|kraken
lego|lego,legos
liberty mutual|liberty mutual
lidl|lidl
liquid death|liquid death
little caesars|little caesars
ll bean|l l bean,ll bean
loves travel stops|loves travel stops
mars|butterfinger,cheez it,cheez its,eggo,ferrero rocher,froot loops,frosted flakes,kelloggs,m and ms,mars,milky way,nutella,pop tarts,poptarts,pringles,rice krispies,skittles,snickers,starburst,twix
mckinsey|mckinsey
michaels|michaels
midjourney|midjourney
motel 6|motel 6
nationwide insurance|nationwide insurance
neiman marcus|neiman marcus
new balance|new balance
nordstrom|nordstrom
notion|notion
openai|chat gpt,chatgpt,open ai,openai,sora
orangetheory|orangetheory
oura|oura,oura ring
owala|owala
panera|panera,panera bread
patagonia|patagonia
perplexity|perplexity
petsmart|pet smart,petsmart
piggly wiggly|piggly wiggly
ping golf|ping,ping golf
pizza hut|pizza hut
polymarket|polymarket
publix|publix
pwc|pwc
pxg|pxg
quiktrip|quiktrip
raising canes|canes,raising canes
red bull|red bull
reebok|reebok
regal cinemas|regal,regal cinemas
ripple labs|ripple labs
rite aid|rite aid
rolex|rolex
roomba|irobot,roomba
saks|saks,saks fifth avenue
sheetz|sheetz
shein|shein
signal|signal
skechers|skechers
skims|skims
sonic|sonic,sonic drive in
soulcycle|soulcycle
squarespace|squarespace
stanley cups|stanley cup tumblers,stanley cups
staples|staples
state farm|state farm
stihl|stihl
stripe|stripe
subaru of america|subaru of america
subway|subway
taylormade|taylor made,taylormade
telegram|telegram
tiktok|bytedance,tik tok,tiktok
titos|titos,titos vodka
topgolf|top golf,topgolf
trader joes|trader joes
twitter blue|twitter blue
usaa|usaa
valve|steam,valve
vanguard|vanguard
vuori|vuori
waffle house|waffle house
walgreens|walgreens
wawa|wawa
wegmans|wegmans
whataburger|whataburger
white claw|white claw
whoop|whoop
windex|glade,off bug spray,raid,s c johnson,windex,ziploc
x games|x games
zaxbys|zaxbys
"""
VENTURES = {  # what the people behind private companies run
    "sam altman": "OpenAI",
    "mark cuban": "Mark Cuban's companies",
    "ken griffin": "Citadel",
    "ray dalio": "Bridgewater",
    "kim kardashian": "Skims",
    "dave portnoy": "Barstool Sports",
    "gabe newell": "Valve",
    "tim sweeney": "Epic Games",
}
STOCKS = """
A|agilent,agilent technologies
AA|alcoa,alcoa corporation
AACG|ata creativity global
AADX|applied aerospace and defense
AAL|american airlines group
AAME|atlantic american,atlantic american corporation
AAMI|acadian asset management
AAOI|applied optoelectronics
AAON|aaon
AAPG|ascentage pharma,ascentage pharma group,ascentage pharma group international
AAPL|apple
AARD|aardvark therapeutics
AASE|agassi sports entertainment,agassi sports entertainment corp
AAT|american assets,american assets trust
AAUC|allied gold,allied gold corporation
ABAT|american battery technology,american battery technology company
ABBV|abbvie
ABCB|ameris,ameris bancorp
ABCL|abcellera biologics
ABEO|abeona therapeutics
ABEV|ambev
ABG|asbury automotive,asbury automotive group
ABLV|able view global
ABM|abm,abm industries
ABOS|acumen pharmaceuticals
ABR|arbor realty,arbor realty trust
ABSI|absci,absci corporation
ABT|abbott,abbott laboratories
ABTC|american bitcoin,american bitcoin corp
ABTS|abits group
ABUS|arbutus,arbutus biopharma,arbutus biopharma corporation
ABVC|abvc biopharma
ABVX|abivax
ABX|abacus global management
ACAD|acadia pharmaceuticals
ACB|aurora cannabis
ACCL|acco group holdings,acco group holdings limited
ACCO|acco,acco brands,acco brands corporation
ACCS|access newswire
ACCV|accelevation,accelevation holdings,accelevation holdings corp
ACDC|profrac,profrac holding,profrac holding corp
ACEL|accel,accel entertainment
ACET|adicet bio
ACFN|acorn energy
ACGL|arch,arch capital,arch capital group
ACHC|acadia healthcare,acadia healthcare company
ACHR|archer aviation
ACI|albertsons companies
ACIC|american coastal insurance,american coastal insurance corporation
ACIU|ac immune
ACIW|aci,aci worldwide
ACLS|axcelis,axcelis technologies
ACM|aecom
ACMR|acm research
ACN|accenture
ACNB|acnb,acnb corporation
ACNT|ascent industries,ascent industries co
ACOG|alpha cognition
ACON|aclarion
ACP|abrdn income credit strategies fund
ACR|acres commercial realty,acres commercial realty corp
ACRE|ares commercial real estate,ares commercial real estate corporation
ACRS|aclaris,aclaris therapeutics
ACRV|acrivon therapeutics
ACT|enact,enact holdings
ACTG|acacia research,acacia research corporation
ACTU|actuate therapeutics
ACU|acme united,acme united corporation
ACV|virtus diversified income and convertible fund
ACXP|acurx pharmaceuticals
AD|array digital infrastructure
ADAG|adagene
ADAM|adamas,adamas trust
ADBE|adobe
ADBT|advasa holdings
ADC|agree realty,agree realty corporation
ADCT|adc therapeutics
ADEA|adeia
ADGM|adagio medical holdings
ADI|analog devices
ADIG|adi global distribution
ADM|archer daniels midland,archer daniels midland company
ADMA|adma biologics
ADNT|adient
ADP|automatic data,automatic data processing
ADPT|adaptive biotechnologies,adaptive biotechnologies corporation
ADRX|adarx,adarx pharmaceuticals
ADSE|ads tec,ads tec energy
ADT|adt
ADTN|adtran,adtran holdings
ADUR|aduro clean technologies
ADUS|addus homecare,addus homecare corporation
ADV|advantage solutions
ADVB|advanced biomed
ADX|adams diversified equity fund
ADXN|addex therapeutics
AEBI|aebi schmidt,aebi schmidt holding
AEC|anfield energy
AEE|ameren,ameren corporation
AEF|abrdn emerging markets ex china fund
AEG|aegon ltd,aegon ltd new york
AEHL|antelope enterprise holdings,antelope enterprise holdings limited
AEHR|aehr test,aehr test systems
AEI|alset
AEIS|advanced energy,advanced energy industries
AEM|agnico eagle,agnico eagle mines,agnico eagle mines limited
AEMD|aethlon medical
AENT|alliance entertainment holding,alliance entertainment holding corporation
AEON|aeon biopharma
AEP|american electric,american electric power,american electric power company
AER|aercap,aercap holdings
AERO|grupo aeromexico,grupo aeromexico sab de cv
AERT|aeries technology
AESI|atlas,atlas energy,atlas energy solutions
AETR|aetherion technologies
AEVA|aeva,aeva technologies
AEYE|audioeye
AFB|alliancebernstein national municipal income fund
AFCG|advanced flower capital
AFG|american financial,american financial group
AFL|aflac
AFRI|forafric,forafric global
AFRM|affirm holdings
AFYA|afya,afya limited
AG|first majestic silver,first majestic silver corp
AGBK|agi
AGCC|agencia comercial spirits
AGCO|agco,agco corporation
AGD|abrdn global dynamic dividend fund
AGEN|agenus
AGI|alamos gold
AGIG|abundia global impact group
AGIO|agios,agios pharmaceuticals
AGL|agilon,agilon health
AGLT|agility robotics
AGM|federal agricultural mortgage,federal agricultural mortgage corporation
AGMB|agomab therapeutics
AGMH|agm group holdings
AGNC|agnc investment,agnc investment corp
AGNT|agnt
AGO|assured guaranty
AGPU|axe compute
AGRO|adecoagro
AGRZ|agroz
AGX|argan
AGXI|ace green,ace green holdings
AGYS|agilysys
AHCO|adapthealth,adapthealth corp
AHG|akso,akso health,akso health group
AHMA|ambitions enterprise management co llc
AHR|american healthcare,american healthcare reit
AHRT|ah realty,ah realty trust
AI|c3ai
AIAI|aiai holdings,aiai holdings corporation
AIB|aib data centers
AIBZ|bitzero holdings
AIDX|20 20 biolabs
AIFA|all in futuretech alliance
AIFC|ai financial,ai financial corporation
AIFF|firefly neuroscience
AIFU|aifu
AIG|american international,american international group
AII|american integrity insurance,american integrity insurance group
AIIO|roboai
AIIR|air global
AIM|aim immunotech
AIMD|ainos
AIN|albany,albany international,albany international corporation
AIO|virtus artificial intelligence and technology opportunities fund
AIOK|ai okto,ai okto corp
AIOS|aios tech
AIOT|powerfleet
AIP|arteris
AIR|aar,aar corp
AIRE|realpha tech,realpha tech corp
AIRG|airgain
AIRI|air industries group
AIRJ|airjoule technologies,airjoule technologies corporation
AIRO|airo group holdings
AIRS|airsculpt technologies
AIRT|air t
AISP|airship ai holdings
AIT|applied industrial,applied industrial technologies
AIV|apartment investment and management,apartment investment and management company
AIXI|xiao i,xiao i corporation
AIZ|assurant
AJG|arthur j,arthur j gallagher,arthur j gallagher and co
AKA|aka brands holding,aka brands holding corp
AKAM|akamai,akamai technologies
AKAN|akanda,akanda corp
AKBA|akebia therapeutics
AKO.A|embotelladora andina
AKR|acadia realty,acadia realty trust
AKTS|aktis oncology
AKTX|akari therapeutics
ALAB|astera,astera labs
ALAR|alarum technologies
ALB|albemarle,albemarle corporation
ALC|alcon
ALCO|alico
ALDX|aldeyra therapeutics
ALEC|alector
ALG|alamo,alamo group
ALGM|allegro microsystems
ALGN|align,align technology
ALGS|aligos therapeutics
ALGT|allegiant travel,allegiant travel company
ALH|alliance laundry,alliance laundry holdings
ALHC|alignment,alignment healthcare
ALIT|alight
ALK|alaska air,alaska air group
ALKS|alkermes
ALKT|alkami,alkami technology
ALL|allstate corporation
ALLE|allegion
ALLO|allogene therapeutics
ALLR|allarity therapeutics
ALLT|allot
ALLY|ally,ally financial
ALM|almonty,almonty industries
ALMR|alamar,alamar biosciences
ALMS|alumis
ALMU|aeluma
ALNT|allient
ALNY|alnylam,alnylam pharmaceuticals
ALOV|aldabra 4 liquidity opportunity vehicle
ALOY|realloys
ALP|alpha compute,alpha compute corp
ALPS|alps group
ALRM|alarmcom,alarmcom holdings
ALRS|alerus,alerus financial,alerus financial corporation
ALSN|allison transmission,allison transmission holdings
ALT|altimmune
ALTG|alta equipment group
ALTI|alti global
ALTO|alto ingredients
ALV|autoliv
ALVO|alvotech
ALX|alexanders
ALXO|alx oncology holdings
ALZN|alzamend neuro
AM|antero midstream,antero midstream corporation
AMAL|amalgamated,amalgamated financial,amalgamated financial corp
AMAT|applied materials
AMBA|ambarella
AMBO|ambow education holding
AMBP|ardagh metal packaging
AMBQ|ambiq micro
AMBR|amber international holding,amber international holding limited
AMC|amc,amc entertainment,amc entertainment holdings
AMCI|amc robotics,amc robotics corporation
AMCR|amcor
AMCX|amc global,amc global media
AMD|advanced micro,advanced micro devices
AME|ametek
AMG|affiliated managers,affiliated managers group
AMGN|amgen
AMH|american homes,american homes 4 rent
AMIX|autonomix medical
AMKR|amkor,amkor technology
AMLX|amylyx,amylyx pharmaceuticals
AMN|amn,amn healthcare,amn healthcare services
AMOD|alpha modus holdings
AMP|ameriprise,ameriprise financial
AMPG|amplitech group
AMPH|amphastar,amphastar pharmaceuticals
AMPL|amplitude
AMPX|amprius,amprius technologies
AMPY|amplify energy,amplify energy corp
AMR|alpha metallurgical,alpha metallurgical resources
AMRC|ameresco
AMRN|amarin,amarin corporation
AMRO|amaero
AMRX|amneal,amneal pharmaceuticals
AMRZ|amrize
AMS|american shared hospital services
AMSC|american superconductor,american superconductor corporation
AMSF|amerisafe
AMSS|amass brands
AMST|amesite
AMT|american tower corporation
AMTB|amerant,amerant bancorp
AMTD|amtd idea group
AMTM|amentum,amentum holdings
AMTX|aemetis
AMWL|american well,american well corporation
AMX|america movil,america movil sab de cv
AMZN|amazoncom
AN|autonation
ANAB|anaptysbio
ANDE|andersons
ANDG|andersen,andersen group
ANET|arista,arista networks
ANF|abercrombie and fitch company
ANGH|anghami
ANGI|angi
ANGO|angiodynamics
ANGX|angel studios
ANIK|anika therapeutics
ANIP|ani,ani pharmaceuticals
ANIX|anixa biosciences
ANL|adlai nortye,adlai nortye group
ANNA|aleanna
ANNX|annexon
ANPA|rich sparkle holdings,rich sparkle holdings limited
ANRO|alto neuroscience
ANT|anthropic pbc
ANTA|antalpha platform holding,antalpha platform holding company
ANTX|an2 therapeutics
ANVS|annovis bio
AOD|abrdn total dynamic dividend fund
AOMC|american ocean minerals,american ocean minerals corporation
AOMR|angel oak mortgage,angel oak mortgage reit
AON|aon
AORT|artivion
AOS|ao smith,ao smith corporation
AOSL|alpha and omega,alpha and omega semiconductor,alpha and omega semiconductor limited
AOUT|american outdoor brands
AP|ampco pittsburgh,ampco pittsburgh corporation
APA|apa,apa corporation
APAM|artisan partners asset management
APC|arko petroleum,arko petroleum corp
APD|air products,air products and chemicals
APEI|american public education
APG|api,api group,api group corporation
APH|amphenol,amphenol corporation
API|agora
APLD|applied digital,applied digital corporation
APLE|apple hospitality,apple hospitality reit
APLM|apollomics
APMD|apnimed
APO|apollo global,apollo global management
APOG|apogee,apogee enterprises
APP|applovin,applovin corporation
APPF|appfolio
APPN|appian,appian corporation
APPS|digital turbine
APRE|aprea therapeutics
APT|alpha pro tech
APTV|aptiv
APUR|aperture ac
APUS|apimeds pharmaceuticals us
APVO|aptevo therapeutics
APWC|asia pacific wire and cable,asia pacific wire and cable corporation
APXC|apex critical metals,apex critical metals corp
APXT|apex treasury,apex treasury corporation
APYX|apyx medical,apyx medical corporation
AQB|aquabounty technologies
AQMS|aqua metals
AQN|algonquin power and utilities,algonquin power and utilities corp
AQST|aquestive,aquestive therapeutics
AR|antero,antero resources,antero resources corporation
ARAI|arrive ai
ARAY|accuray
ARBB|arb iot group,arb iot group limited
ARBE|arbe robotics
ARBK|argo blockchain
ARCB|arcbest,arcbest corporation
ARCC|ares,ares capital,ares capital corporation
ARCI|archimedes tech spac partners iii,archimedes tech spac partners iii co
ARCO|arcos dorados,arcos dorados holdings
ARCT|arcturus therapeutics holdings
ARDC|ares dynamic credit allocation fund
ARDT|ardent,ardent health
ARDX|ardelyx
ARE|alexandria real estate equities
AREC|american resources,american resources corporation
ARES|ares management,ares management corporation
ARGX|argenx,argenx se
ARHS|arhaus
ARIS|aris mining,aris mining corporation
ARKO|arko,arko corp
ARKR|ark restaurants,ark restaurants corp
ARL|american realty investors
ARLO|arlo,arlo technologies
ARLP|alliance resource,alliance resource partners
ARM|arm,arm holdings
ARMK|aramark
ARMP|armata pharmaceuticals
AROC|archrock
AROW|arrow,arrow financial,arrow financial corporation
ARQ|arq
ARQQ|arqit quantum
ARQT|arcutis,arcutis biotherapeutics
ARR|armour residential,armour residential reit
ARRY|array,array technologies
ARTL|artelo biosciences
ARTNA|artesian,artesian resources,artesian resources corporation
ARTV|artiva biotherapeutics
ARTW|arts way manufacturing,arts way manufacturing co
ARVN|arvinas
ARW|arrow electronics
ARWR|arrowhead,arrowhead pharmaceuticals
ARX|accelerant,accelerant holdings
ARXS|arxis
ASA|asa gold and precious metals,asa gold and precious metals limited
ASAN|asana
ASB|associated banc corp
ASBH|american savings bank na
ASBP|aspire lakewood holdings
ASC|ardmore shipping,ardmore shipping corporation
ASG|liberty all star growth fund
ASGI|abrdn global infrastructure income fund
ASH|ashland
ASIC|ategrity specialty insurance company,ategrity specialty insurance company holdings
ASIX|advansix
ASLE|aersale,aersale corporation
ASM|avino silver and gold mines
ASMB|assembly biosciences
ASML|asml holding,asml holding nv new york
ASND|ascendis,ascendis pharma,ascendis pharma a s
ASPE|aspen neuroscience
ASPI|asp isotopes
ASPN|aspen aerogels
ASPS|altisource portfolio solutions
ASR|grupo aeroportuario del sureste sa de cv
ASRV|ameriserv financial
ASST|strive
ASTC|astrotech,astrotech corporation
ASTE|astec,astec industries
ASTH|astrana,astrana health
ASTI|ascent solar technologies
ASTL|algoma steel,algoma steel group
ASTS|ast spacemobile
ASUR|asure,asure software
ASX|ase,ase technology,ase technology holding,ase technology holding co
ASYS|amtech systems
ATAT|atour lifestyle,atour lifestyle holdings,atour lifestyle holdings limited
ATCX|atlas critical minerals,atlas critical minerals corporation
ATEC|alphatec,alphatec holdings
ATEN|a10,a10 networks
ATER|aterian
ATEX|anterix
ATGL|alpha technology group,alpha technology group limited
ATHE|alterity therapeutics,alterity therapeutics limited
ATHM|autohome
ATHR|aether holdings
ATI|ati
ATLC|atlanticus,atlanticus holdings,atlanticus holdings corporation
ATLO|ames national,ames national corporation
ATLX|atlas lithium,atlas lithium corporation
ATMU|atmus filtration,atmus filtration technologies
ATNI|atn,atn international
ATNM|actinium pharmaceuticals
ATO|atmos,atmos energy,atmos energy corporation
ATOM|atomera
ATOS|atossa therapeutics
ATPC|agape atp,agape atp corporation
ATR|aptargroup
ATRA|atara biotherapeutics
ATRC|atricure
ATRO|astronics,astronics corporation
ATS|ats,ats corporation
ATTO|attovia,attovia therapeutics
ATTT|atlas trinity tech,atlas trinity tech limited
ATXG|addentax group,addentax group corp
ATYR|atyr pharma
AU|anglogold ashanti
AUB|atlantic union bankshares,atlantic union bankshares corporation
AUBN|auburn national,auburn national bancorporation
AUC|atif holdings,atif holdings limited
AUDC|audiocodes
AUGO|aura minerals
AUID|authid
AUNA|auna
AUPH|aurinia,aurinia pharmaceuticals
AUR|aurora innovation
AURA|aura,aura biosciences
AURE|aurelion
AUST|austin gold,austin gold corp
AUTL|autolus therapeutics
AUUD|auddia
AUXX|gold x2 mining
AVA|avista,avista corporation
AVAH|aveanna,aveanna healthcare,aveanna healthcare holdings
AVAT|avalanche treasury,avalanche treasury corporation
AVAV|aerovironment
AVBC|avidia,avidia bancorp
AVBH|avidbank,avidbank holdings
AVBP|arrivent,arrivent biopharma
AVD|american vanguard,american vanguard corporation
AVEX|aevex,aevex corp
AVGO|broadcom
AVIR|atea,atea pharmaceuticals
AVK|advent convertible and income fund
AVLN|avalyn,avalyn pharma
AVNT|avient,avient corporation
AVNW|aviat networks
AVO|mission produce
AVPT|avepoint
AVR|anteris,anteris technologies,anteris technologies global,anteris technologies global corp
AVRX|avere therapeutics
AVT|avnet
AVTR|avantor
AVTX|avalo,avalo therapeutics
AVX|avax one technology
AVXL|anavex life sciences,anavex life sciences corp
AVY|avery dennison,avery dennison corporation
AVZO|avenzo,avenzo therapeutics
AWF|alliancebernstein global high income fund
AWI|armstrong world,armstrong world industries
AWK|american water,american water works,american water works company
AWP|abrdn global premier properties fund
AWR|american states water,american states water company
AWX|avalon holdings,avalon holdings corporation
AX|axos,axos financial
AXG|solowin holdings
AXGN|axogen
AXIL|axil brands
AXNX|axonex ai group,axonex ai group limited
AXON|axon,axon enterprise
AXP|american express,american express company
AXR|amrep,amrep corporation
AXS|axis,axis capital,axis capital holdings,axis capital holdings limited
AXSM|axsome,axsome therapeutics
AXTA|axalta coating,axalta coating systems
AXTI|axt
AYA|aya gold and silver
AYI|acuity
AYTU|aytu biopharma
AZ|a2z cust2mate solutions,a2z cust2mate solutions corp
AZI|autozi internet technology global
AZIO|azio ai holdings
AZR|azora therapeutics
AZTA|azenta
AZTR|azitra
AZUL|azul
AZZ|azz
B|barrick mining,barrick mining corporation
BA|boeing company
BABA|alibaba group,alibaba group holding,alibaba group holding limited
BAC|bank of america corporation
BAER|bridger aerospace group holdings
BAFN|bayfirst financial,bayfirst financial corp
BAH|booz allen,booz allen hamilton,booz allen hamilton holding,booz allen hamilton holding corporation
BAK|braskem
BALL|ball,ball corporation
BALY|ballys,ballys corporation
BAM|brookfield asset,brookfield asset management
BANC|banc of california
BAND|bandwidth
BANF|bancfirst,bancfirst corporation
BANL|cbl international,cbl international limited
BANR|banner,banner corporation
BANX|arrowmark financial,arrowmark financial corp
BAOS|baosheng media group holdings,baosheng media group holdings limited
BAP|credicorp
BARK|bark
BATL|battalion oil,battalion oil corporation
BATRA|atlanta braves holdings
BAX|baxter,baxter international
BB|blackberry,blackberry limited
BBAI|bigbearai
BBAR|banco bbva argentina
BBCI|bradbury capital
BBCP|concrete pumping,concrete pumping holdings
BBD|banco bradesco
BBDC|barings bdc
BBGI|beasley broadcast group
BBIO|bridgebio,bridgebio pharma
BBLG|bone biologics,bone biologics corp
BBN|blackrock taxable municipal bond,blackrock taxable municipal bond trust
BBNX|beta bionics
BBOT|bridgebio oncology therapeutics
BBSI|barrett business,barrett business services
BBT|beacon,beacon financial,beacon financial corporation
BBTX|bambusa,bambusa therapeutics
BBUC|brookfield business,brookfield business corporation
BBVA|banco bilbao,banco bilbao vizcaya argentaria
BBY|best buy co
BC|brunswick,brunswick corporation
BCAL|california bancorp
BCAT|blackrock capital allocation term,blackrock capital allocation term trust
BCAX|bicara,bicara therapeutics
BCBP|bcb,bcb bancorp
BCC|boise cascade llc
BCDA|biocardia
BCE|bce
BCG|binah capital group
BCH|banco de,banco de chile
BCHT|birchtech,birchtech corp
BCIC|bcp investment,bcp investment corporation
BCML|baycom,baycom corp
BCO|brinks,brinks company
BCPC|balchem,balchem corporation
BCRX|biocryst,biocryst pharmaceuticals
BCS|barclays
BCSF|bain capital specialty finance
BCSS|bain capital gss investment,bain capital gss investment corp
BCTX|briacell therapeutics,briacell therapeutics corp
BCV|bancroft fund
BCX|blackrock resources
BCYC|bicycle therapeutics
BDAI|biddance ai systems
BDC|belden
BDCI|btc development,btc development corp
BDJ|blackrock enhanced equity dividend,blackrock enhanced equity dividend trust
BDL|flanigans enterprises
BDMD|baird medical investment holdings
BDN|brandywine,brandywine realty,brandywine realty trust
BDRX|biodexa pharmaceuticals
BDSX|biodesix
BDTX|black diamond therapeutics
BDX|becton dickinson,becton dickinson and,becton dickinson and company
BE|bloom,bloom energy,bloom energy corporation
BEAM|beam,beam therapeutics
BEAT|heartbeam
BEBE|tge value creative solutions,tge value creative solutions corp
BEEM|beam global
BEEP|mobile infrastructure,mobile infrastructure corporation
BEKE|ke holdings
BELFB|bel fuse
BENF|beneficient
BEP|brookfield renewable partners
BEPC|brookfield renewable corporation brookfield renewable,brookfield renewable corporation brookfield renewable corporation
BESS|bimergen energy,bimergen energy corporation
BETA|beta technologies
BETR|better home and finance holding,better home and finance holding company
BF.B|brown forman,brown forman corporation
BFAM|bright horizons family,bright horizons family solutions
BFC|bank first,bank first corporation
BFH|bread,bread financial,bread financial holdings
BFLY|butterfly,butterfly network
BFRG|bullfrog ai holdings
BFRI|biofrontera
BFS|saul centers
BFST|business first bancshares
BG|bunge,bunge limited
BGB|blackstone strategic credit 2027 term fund
BGC|bgc,bgc group
BGDE|big digital energy
BGH|barings global short duration high yield fund
BGIN|bgin blockchain,bgin blockchain limited
BGL|blue gold,blue gold limited
BGLC|bionexus gene lab,bionexus gene lab corp
BGM|bgm group
BGMS|bio green med solution
BGR|blackrock energy and,blackrock energy and resources,blackrock energy and resources trust
BGS|b and g,b and g foods
BGSF|bgsf
BGSI|boyd,boyd group,boyd group services
BGT|blackrock floating rate income,blackrock floating rate income trust
BGX|blackstone long short credit income fund
BGY|blackrock enhanced international dividend,blackrock enhanced international dividend trust
BH|biglari,biglari holdings
BHB|bar harbor bankshares
BHC|bausch,bausch health,bausch health companies
BHE|benchmark electronics
BHF|brighthouse,brighthouse financial
BHK|blackrock core bond,blackrock core bond trust
BHM|bluerock homes,bluerock homes trust
BHP|bhp,bhp group,bhp group limited
BHR|braemar hotels and resorts
BHRB|burke and herbert,burke and herbert financial services,burke and herbert financial services corp
BHST|bioharvest sciences
BHV|blackrock virginia municipal bond,blackrock virginia municipal bond trust
BHVN|biohaven
BIAF|bioaffinity technologies
BIIB|biogen
BILI|bilibili
BILL|bill,bill holdings
BIO|bio rad,bio rad laboratories
BIOA|bioage labs
BIOT|instinct bio technical company holdings
BIOX|bioceres crop solutions,bioceres crop solutions corp
BIP|brookfield infrastructure,brookfield infrastructure partners
BIRD|smartbird
BIRK|birkenstock holding
BIT|blackrock multi sector income,blackrock multi sector income trust
BITA|the ishares bitcoin premium income etf
BIVI|biovie
BIYA|baiya international group
BJ|bjs wholesale club holdings
BJDX|bluejay diagnostics
BJRI|bjs restaurants
BKD|brookdale senior living
BKE|buckle
BKKT|bakkt
BKNG|booking holdings
BKR|baker hughes,baker hughes company
BKSY|blacksky,blacksky technology
BKT|blackrock income,blackrock income trust
BKTI|bk technologies,bk technologies corporation
BKU|bankunited
BKV|bkv,bkv corporation
BKYI|bio key international
BL|blackline
BLBD|blue bird,blue bird corporation
BLCO|bausch lomb,bausch lomb corporation
BLDP|ballard power,ballard power systems
BLIN|bridgeline digital
BLIV|belive holdings
BLKB|blackbaud
BLLN|billiontoone
BLMN|bloomin,bloomin brands
BLND|blend labs
BLNE|beeline holdings
BLNK|blink energy,blink energy co
BLRX|biolinerx
BLSH|bullish
BLSM|blossomhill,blossomhill therapeutics
BLTE|belite bio
BLW|blackrock limited duration income,blackrock limited duration income trust
BLX|bladex inc class e
BLZE|backblaze
BMA|banco macro
BME|blackrock health sciences,blackrock health sciences trust
BMEA|biomea fusion
BMEZ|blackrock health sciences term,blackrock health sciences term trust
BMGL|basel medical group
BMHL|bluemount holdings,bluemount holdings limited
BMI|badger meter
BMM|blue moon metals
BMMX|black mammoth metals,black mammoth metals corporation
BMN|blackrock 2037 municipal target term,blackrock 2037 municipal target term trust
BMNR|bitmine immersion,bitmine immersion technologies
BMO|bank of montreal
BMR|beamr imaging
BMRA|biomerica
BMRC|bank of marin,bank of marin bancorp
BMRN|biomarin,biomarin pharmaceutical
BMY|bristol myers squibb,bristol myers squibb company
BN|brookfield,brookfield corporation
BNAI|brand engagement network
BNC|bnb standard,bnb standard corporation
BNED|barnes and noble education
BNGO|bionano genomics
BNKK|bonk
BNL|broadstone net lease
BNR|burning rock biotech,burning rock biotech limited
BNS|bank nova,bank nova scotia halifax pfd 3
BNTC|benitec biopharma
BNTX|biontech,biontech se
BNY|the bank,the bank of new york mellon,the bank of new york mellon corporation
BOBS|bobs discount furniture
BOC|boston omaha,boston omaha corporation
BODI|the beachbody,the beachbody company
BOE|blackrock enhanced global dividend,blackrock enhanced global dividend trust
BOF|branchout food
BOH|bank of hawaii,bank of hawaii corporation
BOKF|bok,bok financial,bok financial corporation
BOLD|boundless bio
BOLT|bolt biotherapeutics
BON|bon natural life,bon natural life limited
BOOM|dmc global
BOOT|boot barn,boot barn holdings
BORR|borr drilling,borr drilling limited
BOSC|bos better online solutions
BOT|robostrategy
BOTJ|bank of the james financial group
BOX|box
BOXL|boxlight,boxlight corporation
BPRE|bluerock private real estate fund
BPRN|princeton,princeton bancorp
BQ|boqii holding,boqii holding limited
BR|broadridge,broadridge financial,broadridge financial solutions
BRAG|bragg gaming group
BRAI|braiin,braiin limited
BRBI|brbi br partners sa adss
BRBR|bellring,bellring brands
BRBS|blue ridge bankshares
BRC|brady,brady corporation
BRCB|black rock coffee bar
BRCC|brc
BRFH|barfresh food group
BRIA|brillia
BRID|bridgford foods,bridgford foods corporation
BRKR|bruker,bruker corporation
BRLS|borealis foods
BRLT|brilliant earth group
BRN|barnwell industries
BRNX|brenx
BRO|brown and,brown and brown
BRSL|brightstar lottery
BRSP|brightspire,brightspire capital
BRT|brt apartments,brt apartments corp
BRTM|b and r technology merger,b and r technology merger corp
BRTX|biorestorative therapies
BRUN|boost run
BRVE|braveheart bio
BRW|saba capital income and opportunities fund sbi
BRX|brixmor property,brixmor property group
BRZE|braze
BSAC|banco santander chile
BSBK|bogota financial,bogota financial corp
BSBR|banco santander brasil
BSEM|biostem technologies
BSET|bassett furniture industries
BSIN|big sky industrial
BSL|blackstone senior floating rate 2027 term fund
BSM|black stone minerals
BSP|bending spoons,bending spoons spa
BSRR|sierra,sierra bancorp
BST|blackrock science and,blackrock science and technology,blackrock science and technology trust
BSTZ|blackrock science and technology term,blackrock science and technology term trust
BSVN|bank7,bank7 corp
BSX|boston scientific,boston scientific corporation
BSY|bentley systems
BTBD|bt brands
BTBT|bit digital
BTCS|btcs
BTCT|btc digital
BTDR|bitdeer,bitdeer technologies,bitdeer technologies group
BTE|baytex,baytex energy,baytex energy corp
BTG|b2gold,b2gold corp
BTGO|bitgo,bitgo holdings
BTI|british american,british american tobacco,british american tobacco industries
BTLN|brightline interactive
BTMD|biote,biote corp
BTO|john hancock financial opportunities fund
BTOC|armlogi holding,armlogi holding corp
BTQ|btq technologies,btq technologies corp
BTSG|brightspring,brightspring health,brightspring health services
BTT|blackrock municipal 2030 target term,blackrock municipal 2030 target term trust
BTTC|black titan,black titan corporation
BTU|peabody,peabody energy,peabody energy corporation
BTX|blackrock technology and private equity term,blackrock technology and private equity term trust
BTZ|blackrock credit allocation income,blackrock credit allocation income trust
BUD|anheuser busch inbev
BUDA|buda juice
BUI|blackrock utility infrastructure and power opportunities,blackrock utility infrastructure and power opportunities trust
BULL|webull,webull corporation
BUR|burford,burford capital,burford capital limited
BURL|burlington stores
BUSE|first busey,first busey corporation
BUUU|buuu,buuu group,buuu group limited
BV|brightview,brightview holdings
BVC|bitventures,bitventures limited
BVFL|bv financial
BVN|buenaventura mining,buenaventura mining company
BVS|bioventus
BW|babcock and wilcox,babcock and wilcox enterprises
BWA|borgwarner
BWAY|brainsway
BWB|bridgewater bancshares
BWEN|broadwind
BWFG|bankwell,bankwell financial,bankwell financial group
BWG|brandywineglobal global income opportunities fund
BWIN|the baldwin insurance,the baldwin insurance group
BWLP|bw lpg,bw lpg limited
BWMX|betterware de mexico sapi de cv
BWXT|bwx,bwx technologies
BXBL|boxabl
BXC|bluelinx,bluelinx holdings
BXDC|blackstone digital infrastructure,blackstone digital infrastructure trust
BXMT|blackstone mortgage,blackstone mortgage trust
BXP|bxp
BXSL|blackstone secured lending fund
BY|byline,byline bancorp
BYAH|park ha biological technology,park ha biological technology co
BYD|boyd gaming,boyd gaming corporation
BYFC|broadway financial,broadway financial corporation
BYRN|byrna technologies
BYSI|beyondspring
BZ|kanzhun,kanzhun limited
BZAI|blaize holdings
BZFD|buzzfeed
BZUN|baozun
C|citigroup
CAAP|corporacion america airports
CAAS|china automotive systems
CABA|cabaletta bio
CABO|cable one
CABR|caring brands
CAC|camden national,camden national corporation
CACC|credit acceptance,credit acceptance corporation
CACI|caci,caci international
CADL|candel therapeutics
CAE|cae
CAES|cantor equity partners vii
CAF|morgan stanley china a share fund
CAG|conagra,conagra brands
CAH|cardinal,cardinal health
CAI|caris life sciences
CAL|caleres
CALC|calcimedica
CALM|cal maine,cal maine foods
CALX|calix
CALY|callaway golf company
CAMP|camp4,camp4 therapeutics,camp4 therapeutics corporation
CAMT|camtek
CAN|canaan
CANF|can fite biopharma
CANG|cango
CAPL|crossamerica,crossamerica partners
CAPR|capricor therapeutics
CAPS|capstone holding,capstone holding corp
CAR|avis budget,avis budget group
CARE|carter bankshares
CARG|cargurus
CARL|carlsmed
CARR|carrier global,carrier global corporation
CARS|carscom
CART|maplebear
CASH|pathward,pathward financial
CASK|sempreon
CASS|cass information,cass information systems
CAST|freecast
CASY|caseys general,caseys general stores
CAT|caterpillar
CATO|cato,cato corporation
CATX|perspective therapeutics
CATY|cathay general,cathay general bancorp
CAVA|cava group
CB|chubb,chubb limited
CBAN|colony bankcorp
CBAT|cbak energy technology,cbak energy technology limited
CBC|central bancompany
CBFV|cb financial services
CBIO|crescent biopharma
CBK|commercial bancgroup
CBL|cbl and associates,cbl and associates properties
CBLL|ceribell
CBNA|chain bridge,chain bridge bancorp
CBNK|capital bancorp
CBRE|cbre,cbre group
CBRL|cracker barrel old country store
CBRS|cerebras systems
CBSH|commerce,commerce bancshares
CBT|cabot,cabot corporation
CBU|community financial,community financial system
CBUS|cibus
CC|chemours,chemours company
CCAP|crescent capital bdc
CCB|coastal,coastal financial,coastal financial corporation
CCBG|capital city,capital city bank,capital city bank group
CCC|ccc intelligent,ccc intelligent solutions,ccc intelligent solutions holdings
CCCC|c4 therapeutics
CCCT|columbus circle capital corp iii
CCD|calamos dynamic convertible and income fund
CCEC|capital clean energy carriers,capital clean energy carriers corp
CCEL|cryo cell international
CCEP|coca cola europacific,coca cola europacific partners
CCG|cheche group
CCI|crown castle
CCIF|carlyle credit income fund
CCJ|cameco corporation
CCK|crown,crown holdings
CCL|carnival,carnival corporation
CCLD|carecloud
CCM|concord medical services holdings,concord medical services holdings limited
CCNE|cnb,cnb financial,cnb financial corporation
CCOI|cogent communications holdings
CCS|century communities
CCSI|consensus cloud,consensus cloud solutions
CCTG|ccsc technology international holdings,ccsc technology international holdings limited
CCU|compania cervecerias unidas
CCZ|comcast holdings,comcast holdings zones
CD|chaince digital,chaince digital holdings
CDE|coeur mining
CDIO|cardio diagnostics holdings
CDLR|cadeler
CDLX|cardlytics
CDNA|caredx
CDNL|cardinal infrastructure group
CDNS|cadence design,cadence design systems
CDP|copt defense,copt defense properties
CDRE|cadre,cadre holdings
CDRO|codere online luxembourg
CDT|cdt equity
CDTG|cdt environmental technology investment holdings,cdt environmental technology investment holdings limited
CDW|cdw,cdw corporation
CDXS|codexis
CDZI|cadiz
CE|celanese,celanese corporation
CEE|the central and eastern europe fund
CEG|constellation energy corporation
CELC|celcuity
CELH|celsius holdings
CELU|celularity
CELZ|creative medical technology holdings
CENN|cenntro
CENTA|central garden and pet,central garden and pet company
CENX|century aluminum,century aluminum company
CEPF|cantor equity partners iv
CEPL|capstone energy plus
CEPO|cantor equity partners i
CEPS|cantor equity partners vi
CEPU|central puerto
CEPV|cantor equity partners v
CERS|cerus,cerus corporation
CERT|certara
CET|central securities,central securities corporation
CETX|cemtrex
CETY|clean energy technologies
CEV|eaton vance california municipal income,eaton vance california municipal income trust
CEVA|ceva
CF|cf industries,cf industries holdings
CFBK|cf bankshares
CFFI|c and f,c and f financial,c and f financial corporation
CFFN|capitol federal,capitol federal financial
CFG|citizens financial,citizens financial group
CFND|c1 fund
CG|the carlyle,the carlyle group
CGAU|centerra gold
CGBD|carlyle secured lending
CGC|canopy growth,canopy growth corporation
CGCF|cartesian growth corporation iv
CGEM|cullinan,cullinan therapeutics
CGEN|compugen
CGNT|cognyte,cognyte software
CGNX|cognex,cognex corporation
CGO|calamos global total return fund
CGON|cg oncology
CGTL|creative global technology holdings,creative global technology holdings limited
CGTX|cognition therapeutics
CHA|chagee,chagee holdings,chagee holdings limited
CHAI|core ai holdings
CHCI|comstock holding,comstock holding companies
CHCO|city holding,city holding company
CHCT|community healthcare,community healthcare trust
CHD|church and,church and dwight,church and dwight company
CHDN|churchill downs
CHE|chemed,chemed corp
CHEF|the chefs warehouse
CHGA|change agents,change agents corporation
CHGG|chegg
CHH|choice hotels international
CHI|calamos convertible opportunities and income fund
CHKP|check point,check point software,check point software technologies
CHMG|chemung,chemung financial,chemung financial corp
CHMI|cherry hill mortgage investment,cherry hill mortgage investment corporation
CHNR|china natural resources
CHOW|chowchow cloud international holdings,chowchow cloud international holdings limited
CHPT|chargepoint holdings
CHR|cheer holding
CHRD|chord,chord energy,chord energy corporation
CHRN|chronoscale,chronoscale holdings,chronoscale holdings corporation
CHRS|coherus oncology
CHRW|ch robinson,ch robinson worldwide
CHSN|chanson international holding
CHT|chunghwa telecom,chunghwa telecom co
CHTR|charter,charter communications
CHW|calamos global dynamic income fund
CHWM|chilwa minerals,chilwa minerals limited
CHY|calamos convertible and high income fund
CHYM|chime,chime financial
CI|the cigna,the cigna group
CIB|grupo cibest
CIEN|ciena,ciena corporation
CIFR|cipher digital
CIG.C|comp en de mn cemig
CIGI|colliers,colliers international,colliers international group
CIGL|concorde international group
CII|blackrock enhanced large cap core fund
CIIT|tianci international
CIK|ubs asset management income fund
CIM|chimera investment,chimera investment corporation
CINF|cincinnati,cincinnati financial,cincinnati financial corporation
CING|cingulate
CINT|ci and t
CION|cion investment,cion investment corporation
CIRC|circle8 group
CISO|ciso global
CISS|c3is
CITR|citrotech
CIVB|civista,civista bancshares
CIX|compx,compx international
CJMB|callan jmb
CKX|ckx lands
CL|colgate palmolive,colgate palmolive company
CLAR|clarus,clarus corporation
CLB|core laboratories
CLBK|columbia,columbia financial
CLBT|cellebrite di
CLDI|calidi biotherapeutics
CLDT|chatham lodging,chatham lodging trust
CLDX|celldex,celldex therapeutics
CLF|cleveland cliffs
CLFD|clearfield
CLH|clean harbors
CLIK|click holdings,click holdings limited
CLIR|clearsign technologies,clearsign technologies corporation
CLLS|cellectis
CLM|cornerstone strategic investment fund
CLMB|climb,climb global,climb global solutions
CLMT|calumet
CLNE|clean energy fuels,clean energy fuels corp
CLNN|clene
CLOV|clover health investments,clover health investments corp
CLPR|clipper realty
CLPS|clps incorporation
CLPT|clearpoint neuro
CLRB|cellectar biosciences
CLRO|clearone
CLS|celestica
CLSK|cleanspark
CLST|catalyst,catalyst bancorp
CLVT|clarivate
CLW|clearwater paper,clearwater paper corporation
CLWT|euro tech holdings,euro tech holdings company,euro tech holdings company limited
CLX|clorox company
CLYD|clywedog therapeutics holdings
CLYM|climb bio
CM|canadian imperial,canadian imperial bank of commerce
CMBT|cmbtech
CMC|commercial metals,commercial metals company
CMCL|caledonia mining,caledonia mining corporation
CMCM|cheetah mobile
CMCO|columbus mckinnon,columbus mckinnon corporation
CMCSA|comcast,comcast corporation
CMCT|creative media and community,creative media and community trust,creative media and community trust corporation
CMDB|costamare bulkers,costamare bulkers holdings,costamare bulkers holdings limited
CME|cme
CMG|chipotle mexican,chipotle mexican grill
CMI|cummins
CMMB|chemomab therapeutics
CMND|clearmind medicine
CMP|compass minerals,compass minerals intl
CMPR|cimpress
CMPS|compass pathways
CMPX|compass therapeutics
CMRC|commercecom inc series 1
CMRE|costamare
CMS|cms,cms energy,cms energy corporation
CMT|core molding technologies
CMTG|claros mortgage,claros mortgage trust
CMTL|comtech telecommunications,comtech telecommunications corp
CMTV|community bancorp
CNA|cna,cna financial,cna financial corporation
CNC|centene,centene corporation
CNCK|coincheck group
CNDT|conduent
CNET|zw data action technologies
CNEY|cn energy group
CNF|cnfinance holdings,cnfinance holdings limited
CNH|cnh industrial
CNI|canadian national,canadian national railway,canadian national railway company
CNK|cinemark holdings inc cinemark,cinemark holdings inc cinemark holdings
CNL|collective mining
CNM|core and main
CNMD|conmed,conmed corporation
CNNE|cannae,cannae holdings
CNO|cno,cno financial,cno financial group
CNOB|connectone,connectone bancorp
CNP|centerpoint,centerpoint energy
CNQ|canadian natural,canadian natural resources,canadian natural resources limited
CNR|core natural,core natural resources
CNS|cohen and steers
CNSP|cns pharmaceuticals
CNSY|cerenome
CNTB|connect biopharma holdings,connect biopharma holdings limited
CNTN|canton strategic holdings
CNTX|context therapeutics
CNTY|century casinos
CNVS|cineverse,cineverse corp
CNX|cnx,cnx resources,cnx resources corporation
CNXC|concentrix,concentrix corporation
CNXN|pc connection
CNXU|conexeu sciences
COAG|hemab,hemab therapeutics,hemab therapeutics holdings
COCH|envoy medical
COCO|the vita coco,the vita coco company
COCP|cocrystal pharma
CODA|coda octopus group
CODI|compass diversified,compass diversified holdings
CODX|co diagnostics
COE|51talk online education group
COF|capital one financial,capital one financial corporation
COFS|choiceone,choiceone financial services
COGT|cogent,cogent biosciences
COHN|cohen,cohen and company
COHR|coherent,coherent corp
COHU|cohu
COIN|coinbase global
COKE|coca cola consolidated
COLB|columbia banking,columbia banking system
COLD|americold,americold realty,americold realty trust
COLL|collegium,collegium pharmaceutical
COLM|columbia sportswear company
COMP|compass
CON|concentra group holdings parent
COO|the cooper,the cooper companies
COOK|traeger
COOT|australian oilseeds holdings,australian oilseeds holdings limited
COP|conocophillips
COPR|idaho copper,idaho copper corporation
COR|cencora
CORT|corcept,corcept therapeutics
CORZ|core scientific
COSM|cosmos health
COSO|coastalsouth bancshares
COST|costco wholesale,costco wholesale corporation
COTY|coty
COYA|coya therapeutics
CP|canadian pacific,canadian pacific kansas city,canadian pacific kansas city limited
CPA|copa,copa holdings
CPAC|cementos pacasmayo saa
CPAY|corpay
CPB|the campbells,the campbells company
CPBI|central plains bancshares
CPF|central pacific,central pacific financial,central pacific financial corp
CPHC|canterbury park holding corporation new
CPHI|china pharma holdings
CPIX|cumberland pharmaceuticals
CPK|chesapeake utilities,chesapeake utilities corporation
CPNG|coupang
CPOP|pop culture group,pop culture group co
CPRI|capri,capri holdings,capri holdings limited
CPRT|copart
CPS|cooper standard holdings
CPSH|cps technologies,cps technologies corp
CPSS|consumer portfolio services
CPT|camden property,camden property trust
CPZ|calamos long short equity and dynamic income,calamos long short equity and dynamic income trust
CQP|cheniere energy partners
CR|crane,crane company
CRAI|cra,cra international
CRBG|corebridge,corebridge financial
CRBP|corbus pharmaceuticals holdings
CRBU|caribou biosciences
CRC|california resources,california resources corporation
CRCL|circle internet,circle internet group
CRCT|cricut
CRD.A|crawford,crawford and company
CRDF|cardiff oncology
CRDL|cardiol therapeutics
CRDO|credo technology,credo technology group,credo technology group holding
CRE|cre8 enterprise,cre8 enterprise limited
CRESY|cresud sacif y a
CREX|creative realities
CRF|cornerstone total return fund
CRGO|freightos,freightos limited
CRGY|crescent energy,crescent energy company
CRH|crh
CRI|carters
CRIS|curis
CRK|comstock resources
CRL|charles river,charles river laboratories,charles river laboratories international
CRM|salesforce
CRMD|cormedix
CRML|critical metals,critical metals corp
CRMN|skyline builders group holding,skyline builders group holding limited
CRNC|cerence
CRNT|ceragon networks
CRON|cronos,cronos group
CRS|carpenter,carpenter technology,carpenter technology corporation
CRSP|crispr,crispr therapeutics
CRSR|corsair gaming
CRT|cross timbers royalty,cross timbers royalty trust
CRTO|criteo
CRUS|cirrus logic
CRVL|corvel,corvel corp
CRVO|cervomed
CRVS|corvus,corvus pharmaceuticals
CRWD|crowdstrike,crowdstrike holdings
CRWS|crown crafts
CSAI|cloudastructure
CSBR|champions oncology
CSCO|cisco systems
CSGP|costar group
CSHR|coinshares
CSIQ|canadian solar
CSL|carlisle,carlisle companies
CSPI|csp
CSQ|calamos strategic total return
CSQR|csquare
CSR|centerspace
CSTE|caesarstone
CSTL|castle,castle biosciences
CSTM|constellium,constellium se
CSV|carriage,carriage services
CSW|csw industrials
CSWC|capital southwest,capital southwest corporation
CSX|csx,csx corporation
CTAS|cintas corporation
CTBI|community trust,community trust bancorp
CTEV|claritev,claritev corporation
CTGO|contango silver and gold
CTKB|cytek,cytek biosciences
CTM|castellum
CTMX|cytomx,cytomx therapeutics
CTNM|contineum,contineum therapeutics
CTNT|cheetah net supply chain service
CTO|cto realty growth
CTOR|citius oncology
CTOS|custom truck one source
CTRE|caretrust,caretrust reit
CTRI|centuri,centuri holdings
CTRM|castor maritime
CTRN|citi trends
CTS|cts,cts corporation
CTSH|cognizant,cognizant technology,cognizant technology solutions,cognizant technology solutions corporation
CTSO|cytosorbents,cytosorbents corporation
CTVA|corteva
CTW|ctw
CTXR|citius pharmaceuticals
CTY|city therapeutics
CUB|lionheart,lionheart holdings
CUBE|cubesmart
CUBI|customers bancorp
CUE|cue biopharma
CULP|culp
CUPR|cuprina holdings cayman,cuprina holdings cayman limited
CURB|curbline,curbline properties,curbline properties corp
CURI|curiositystream
CURR|currenc group
CURV|torrid holdings
CURX|curanex pharmaceuticals
CUVL|clinuvel pharmaceuticals,clinuvel pharmaceuticals limited
CUZ|cousins,cousins properties
CV|capsovision
CVBF|cvb,cvb financial,cvb financial corporation
CVE|cenovus,cenovus energy
CVEO|civeo,civeo corporation
CVGI|commercial vehicle group
CVI|cvr energy
CVKD|cadrenal therapeutics
CVLG|covenant logistics,covenant logistics group
CVLT|commvault,commvault systems
CVM|cel sci,cel sci corporation
CVNA|carvana co
CVR|chicago rivet and machine,chicago rivet and machine co
CVRX|cvrx
CVS|cvs health,cvs health corporation
CVSA|covista
CVU|cpi aerostructures
CVV|cvd equipment,cvd equipment corporation
CVX|chevron corporation
CW|curtiss wright,curtiss wright corporation
CWBC|community west banc
CWCO|consolidated water,consolidated water co
CWD|calibercos
CWEN|clearway,clearway energy
CWH|camping world holdings
CWK|cushman and wakefield
CWST|casella waste,casella waste systems
CWT|watermark utilities
CX|cemex,cemex sab de cv
CXAI|cxapp
CXDO|crexendo
CXII|churchill capital corp xii
CXM|sprinklr
CXT|crane nxt,crane nxt co
CXW|corecivic
CYAB|cyabra
CYCU|cycurion
CYD|china yuchai,china yuchai international,china yuchai international limited
CYH|community health systems
CYN|cyngn
CYPH|cypherpunk technologies
CYRX|cryoport
CYTK|cytokinetics
CZFS|citizens financial services
CZNC|citizens and northern,citizens and northern corp
CZR|caesars entertainment
CZWI|citizens community,citizens community bancorp
CZZL|cizzle brands,cizzle brands corporation
D|dominion,dominion energy
DAC|danaos,danaos corporation
DAIC|cid holdco
DAIO|data i o,data i o corporation
DAKT|daktronics
DAL|delta air
DAN|dana
DAO|youdao
DAR|darling ingredients
DARE|dare bioscience
DAVA|endava
DAVE|dave
DAVI|davion healthcare
DB|deutsche,deutsche bank
DBD|diebold nixdorf
DBGI|digital brands group
DBI|designer brands
DBL|doubleline opportunistic credit fund
DBVT|dbv,dbv technologies
DC|dakota gold,dakota gold corp
DCBO|docebo
DCGO|docgo
DCH|dauch,dauch corporation
DCI|donaldson,donaldson company
DCM|defi capital markets
DCO|ducommun
DCOM|dime commercial,dime commercial bancshares
DCOY|decoy therapeutics
DCTH|delcath,delcath systems
DCX|digital currency x technology
DD|dupont de,dupont de nemours
DDC|ddc enterprise,ddc enterprise limited
DDD|3d systems,3d systems corporation
DDI|doubledown,doubledown interactive,doubledown interactive co
DDL|dingdong cayman,dingdong cayman limited
DDOG|datadog
DE|deere and company
DEA|easterly government,easterly government properties
DEC|diversified energy,diversified energy company
DECK|deckers outdoor,deckers outdoor corporation
DEFT|defi technologies
DEI|douglas emmett
DELL|dell,dell technologies
DEO|diageo
DERM|journey medical,journey medical corporation
DETX|liberty defense holdings
DFDV|defi development,defi development corp
DFH|dream finders homes
DFIN|donnelley,donnelley financial,donnelley financial solutions
DFLI|dragonfly energy holdings,dragonfly energy holdings corp
DFNS|t3 defense
DFSC|defsec technologies
DFTX|definium,definium therapeutics
DG|dollar general corporation
DGICA|donegal,donegal group
DGII|digi,digi international
DGNX|diginex,diginex limited
DGXX|digi power x
DH|definitive healthcare,definitive healthcare corp
DHC|diversified healthcare,diversified healthcare trust
DHF|bny mellon high yield strategies fund
DHR|danaher,danaher corporation
DHT|dht,dht holdings
DHX|dhi group
DHY|ubs asset management high yield credit fund
DIBS|1stdibscom
DIN|dine,dine brands global
DINO|hf sinclair,hf sinclair corporation
DIOD|diodes
DIS|walt disney company
DIT|amcon distributing,amcon distributing company
DJCO|daily journal,daily journal corp
DJT|trump media and technology,trump media and technology group,trump media and technology group corp
DK|delek us,delek us holdings
DKI|darkiris
DKL|delek logistics,delek logistics partners
DKS|dicks sporting
DLB|dolby,dolby laboratories
DLHC|dlh holdings,dlh holdings corp
DLNG|dynagas lng partners
DLO|dlocal,dlocal limited
DLPN|dolphin entertainment
DLR|digital realty trust
DLTH|duluth holdings
DLX|deluxe,deluxe corporation
DLXY|delixy holdings,delixy holdings limited
DLY|doubleline yield opportunities fund
DMA|destra multi alternative fund
DMAC|diamedica,diamedica therapeutics
DMB|bny mellon municipal bond infrastructure fund
DMC|del monte,del monte corporation
DMII|drugs made in america acquisition ii,drugs made in america acquisition ii corp
DMLP|dorchester minerals
DMO|western asset mortgage opportunity fund
DMRA|damora,damora therapeutics
DMRC|digimarc,digimarc corporation
DNA|ginkgo bioworks,ginkgo bioworks holdings
DNLI|denali,denali therapeutics
DNMX|dynamix corporation iii
DNN|denison mines,denison mines corp
DNOW|dnow
DNP|dnp select income fund
DNTH|dianthus,dianthus therapeutics
DOC|healthpeak,healthpeak properties
DOCN|digitalocean,digitalocean holdings
DOCS|doximity
DOGZ|dogness international,dogness international corporation
DOLE|dole
DOMH|dominari holdings
DOO|brp inc common
DORM|dorman,dorman products
DOUG|douglas elliman
DOV|dover,dover corporation
DOW|dow
DOX|amdocs,amdocs limited
DOYU|douyu international holdings,douyu international holdings limited
DPC|dpc,dpc holdings
DPG|duff and phelps utility and infrastructure fund
DPRO|draganfly
DPU|nexpu
DQ|daqo new,daqo new energy,daqo new energy corp
DRD|drdgold,drdgold limited
DRH|diamondrock hospitality,diamondrock hospitality company
DRI|darden restaurants
DRIO|dariohealth,dariohealth corp
DRK|darkhorse technologies
DRS|leonardo drs
DRTS|alpha tau,alpha tau medical
DRUG|bright minds,bright minds biosciences
DRVN|driven,driven brands,driven brands holdings
DSC|dsc holdings
DSGN|design,design therapeutics
DSGX|descartes,descartes systems,descartes systems group
DSL|doubleline income solutions fund
DSM|bny mellon strategic municipal bond fund
DSP|viant,viant technology
DSS|dss
DSU|blackrock debt strategies fund
DSWL|deswell industries
DSX|diana shipping
DSY|big tree cloud holdings,big tree cloud holdings limited
DT|dynatrace
DTCX|datacentrex
DTE|dte,dte energy,dte energy company
DTF|dtf tax free income 2028 term fund
DTI|drilling tools international,drilling tools international corporation
DTIL|precision biosciences
DTM|dt midstream
DTSS|datasea intelligent technology
DTST|data storage,data storage corporation
DUK|duke,duke energy corporation
DUKR|duke robotics,duke robotics corp
DUO|fangdd network group
DUOT|duos technologies group
DVA|davita
DVN|devon,devon energy,devon energy corporation
DWSN|dawson geophysical,dawson geophysical company
DWTX|dogwood therapeutics
DX|dynex,dynex capital
DXC|dxc,dxc technology,dxc technology company
DXF|eason technology,eason technology limited
DXLG|destination xl group
DXPE|dxp,dxp enterprises
DXR|daxor,daxor corporation
DXST|decent holding
DXYZ|destiny tech100
DY|dycom,dycom industries
DYAI|dyadic international
DYN|dyne,dyne therapeutics
DYOR|insight digital partners ii
E|eni,eni spa
EAD|allspring income opportunities fund
EAF|graftech international
EARN|ellington credit,ellington credit company
EAT|brinker,brinker international
EBAY|ebay
EBC|eastern bankshares
EBF|ennis
EBON|ebang international holdings
EBS|emergent biosolutions
EC|ecopetrol
ECAT|blackrock esg capital allocation term,blackrock esg capital allocation term trust
ECBK|ecb,ecb bancorp
ECC|eagle point credit,eagle point credit company
ECF|ellsworth growth and income fund
ECG|everus construction,everus construction group
ECHO|echostar,echostar corporation
ECL|ecolab
ECO|okeanis eco tankers,okeanis eco tankers corp
ECOR|electrocore
ECPG|encore,encore capital,encore capital group
ECVT|ecovyst
ECX|ecarx,ecarx holdings
ED|consolidated edison
EDBL|edible garden
EDD|morgan stanley emerging markets domestic debt fund
EDF|virtus stone harbor emerging markets income fund
EDHL|everbright digital holding,everbright digital holding limited
EDIT|editas medicine
EDN|empresa distribuidora y comercializadora norte
EDRY|eurodry
EDSA|edesa biotech
EDTK|skillful craftsman education technology,skillful craftsman education technology limited
EDU|new oriental education,new oriental education and technology,new oriental education and technology group
EDUC|educational development,educational development corporation
EDVA|endovia health sciences
EE|excelerate,excelerate energy
EEA|the european equity fund
EEFT|euronet,euronet worldwide
EEIQ|epicquest education group international,epicquest education group international limited
EFC|ellington,ellington financial
EFOI|energy focus
EFOR|everforth
EFR|eaton vance senior floating rate fund
EFSC|enterprise financial services,enterprise financial services corporation
EFSI|eagle financial services
EFT|eaton vance floating rate income,eaton vance floating rate income trust
EFXT|enerflex
EG|everest,everest group
EGAN|egain,egain corporation
EGBN|eagle,eagle bancorp
EGG|enigmatig,enigmatig limited
EGHT|8x8
EGO|eldorado gold,eldorado gold corporation
EGP|eastgroup,eastgroup properties
EGY|vaalco,vaalco energy
EH|ehang holdings,ehang holdings limited
EHC|encompass,encompass health,encompass health corporation
EHGO|eshallgo international
EHI|western asset global high income fund
EHLD|euroholdings
EHTH|ehealth
EIC|eagle point income,eagle point income company
EIG|employers,employers holdings
EIKN|eikon therapeutics
EIM|eaton vance municipal bond fund
EIX|edison,edison international
EJH|e home household service holdings,e home household service holdings limited
EL|estee lauder companies
ELA|envela,envela corporation
ELAB|pmgc holdings
ELAN|elanco animal,elanco animal health
ELBM|electra battery materials,electra battery materials corporation
ELDN|eledon pharmaceuticals
ELE|elemental royalty,elemental royalty corporation
ELF|elf beauty
ELLO|ellomay capital
ELMD|electromed
ELMT|the elmet,the elmet group,the elmet group co
ELOG|eastern international
ELOX|eloxx pharmaceuticals
ELPC|companhia paranaense de energia
ELPW|elong power holding,elong power holding limited
ELRY|elroy air
ELS|equity lifestyle,equity lifestyle properties
ELTK|eltek
ELTX|elicio therapeutics
ELUT|elutia
ELV|elevance,elevance health
ELVA|electrovaya
ELVN|enliven,enliven therapeutics
ELVR|elevra lithium,elevra lithium limited
ELWT|elauwit connection
EMA|emera
EMAT|evolution metals,evolution metals and technologies,evolution metals and technologies corp
EMBC|embecta,embecta corp
EMBJ|embraer
EMD|western asset emerging markets debt fund
EME|emcor,emcor group
EMF|templeton emerging markets fund
EML|eastern company
EMN|eastman chemical,eastman chemical company
EMO|clearbridge energy midstream opportunity fund
EMPD|empery digital
EMR|emerson electric,emerson electric company
ENB|enbridge
ENGN|engene therapeutics
ENGS|energys group,energys group limited
ENHA|enhanced group
ENIC|enel chile
ENLT|enlight renewable,enlight renewable energy
ENLV|enlivex
ENOV|enovis,enovis corporation
ENPH|enphase,enphase energy
ENR|energizer holdings
ENRD|einride
ENS|enersys
ENSC|ensysce biosciences
ENSG|the ensign,the ensign group
ENTA|enanta pharmaceuticals
ENTG|entegris
ENTX|entera bio
ENVA|enova,enova international
ENVB|enveric biosciences
ENVX|enovix,enovix corporation
EOCN|eocene
EOD|allspring global dividend opportunity fund
EOG|eog,eog resources
EOI|eaton vance enhance equity income fund eaton vance enhanced equity income fund
EOLS|evolus
EONR|eon resources
EOS|eaton vance enhance equity income fund ii
EOSE|eos,eos energy,eos energy enterprises
EOT|eaton vance municipal income trust eaton vance national municipal opportunities,eaton vance municipal income trust eaton vance national municipal opportunities trust
EP|empire petroleum,empire petroleum corporation
EPAC|enerpac tool,enerpac tool group,enerpac tool group corp
EPAM|epam,epam systems
EPC|edgewell personal care,edgewell personal care company
EPD|enterprise products,enterprise products partners
EPM|evolution petroleum,evolution petroleum corporation
EPR|epr,epr properties
EPRT|essential properties,essential properties realty,essential properties realty trust
EPRX|eupraxia pharmaceuticals
EPSM|epsium enterprise,epsium enterprise limited
EPSN|epsilon energy
EQ|equillium
EQBK|equity bancshares
EQH|equitable,equitable holdings
EQNR|equinor
EQPT|equipmentsharecom
EQS|equus total return
EQT|eqt,eqt corporation
EQX|equinox gold,equinox gold corp
ERAS|erasca
ERC|allspring multi sector income fund
ERH|allspring utilities and high income fund
ERIC|ericsson
ERIE|erie indemnity,erie indemnity company
ERII|energy recovery
ERNA|ernexa therapeutics
ERO|ero copper,ero copper corp
EROC|erock
EROK|eaglerock land
ES|eversource,eversource energy
ESAB|esab,esab corporation
ESE|esco,esco technologies
ESEA|euroseas
ESI|element,element solutions
ESLA|estrella immunopharma
ESLT|elbit,elbit systems
ESNT|essent,essent group
ESOA|energy services of america,energy services of america corporation
ESP|espey mfg and electronics,espey mfg and electronics corp
ESQ|esquire,esquire financial,esquire financial holdings
ESRT|empire state,empire state realty,empire state realty trust
ESS|essex property,essex property trust
ESTA|establishment,establishment labs,establishment labs holdings
ESTC|elastic
ESYN|enersyn global
ETB|eaton vance tax managed buy write income fund eaton vance tax managed buy write income fund
ETD|ethan allen interiors
ETG|eaton vance tax advantaged global dividend income fund
ETHA|ishares ethereum trust etf
ETHB|ishares staked ethereum trust etf shares of fractional undivided
ETJ|eaton vance risk managed diversified equity income fund
ETN|eaton,eaton corporation
ETO|eaton vance tax advantage global dividend opp
ETON|eton,eton pharmaceuticals
ETOR|etoro,etoro group
ETR|entergy,entergy corporation
ETRA|electra,electra therapeutics
ETS|elite express holding
ETSS|energy transition special opportunities
ETV|eaton vance corporation eaton vance tax managed buy write opportunities fund
ETW|eaton vance corporation eaton vance tax managed global buy write opportunites fund
ETX|eaton vance municipal income 2028 term,eaton vance municipal income 2028 term trust
ETY|eaton vance tax managed diversified equity income fund
EU|encore energy,encore energy corp
EUDA|euda health holdings,euda health holdings limited
EVAX|evaxion,evaxion a s
EVC|entravision,entravision communications,entravision communications corporation
EVCM|evercommerce
EVER|everquote
EVEX|eve,eve holding
EVF|eaton vance senior income,eaton vance senior income trust
EVG|eaton vance short diversified income fund eaton vance short duration diversified income fund
EVGN|evogene
EVGO|evgo
EVH|evolent,evolent health
EVI|evi industries
EVLV|evolv,evolv technologies,evolv technologies holdings
EVMN|evommune
EVN|eaton vance municipal income,eaton vance municipal income trust
EVO|evotec,evotec se
EVR|evercore
EVRG|evergy
EVRL|everli global holdings
EVT|eaton vance tax advantaged dividend income fund
EVTC|evertec
EVTL|vertical aerospace
EVV|eaton vance limited duration income fund
EW|edwards lifesciences,edwards lifesciences corporation
EWBC|east west,east west bancorp
EWTX|edgewise,edgewise therapeutics
EXC|exelon,exelon corporation
EXE|expand,expand energy,expand energy corporation
EXEL|exelixis
EXFY|expensify
EXG|eaton vance tax managed global diversified equity income fund
EXK|endeavour silver,endeavour silver corporation
EXLS|exlservice,exlservice holdings
EXOD|exodus movement
EXOZ|exozymes
EXP|eagle materials
EXPD|expeditors international,expeditors international of washington
EXPE|expedia group
EXPO|exponent
EXTR|extreme networks
EXYN|exyn technologies
EYE|national vision,national vision holdings
EYPT|eyepoint
EZGO|ezgo technologies
EZPW|ezcorp
F|ford motor,ford motor company
FA|first advantage,first advantage corporation
FABC|fabricai
FAC|factorial,factorial energy
FAF|first american,first american corporation
FAMI|farmmi
FANG|diamondback,diamondback energy
FAST|fastenal,fastenal company
FATE|fate therapeutics
FATN|fatpipe
FAX|abrdn asia pacific income fund
FBDT|first breach
FBGL|fbs global,fbs global limited
FBIN|fortune brands innovations
FBIO|fortress biotech
FBIZ|first business financial services
FBK|fb financial,fb financial corporation
FBLA|fb bancorp
FBLG|fibrobiologics
FBLL|football manager spac
FBP|first bancorp
FBRT|franklin bsp,franklin bsp realty,franklin bsp realty trust
FBYD|falcons beyond,falcons beyond global
FC|franklin covey,franklin covey company
FCAP|first capital
FCBC|first community bankshares
FCBM|first carolina,first carolina financial services
FCCO|first community corporation
FCDH|forcendra holding,forcendra holding limited
FCEL|fuelcell,fuelcell energy
FCF|first commonwealth,first commonwealth financial,first commonwealth financial corporation
FCFS|firstcash,firstcash holdings
FCHL|fitness champs holdings,fitness champs holdings limited
FCN|fti consulting
FCNCA|first citizens,first citizens bancshares
FCPT|four corners property,four corners property trust
FCUV|focus universal
FCX|freeport mcmoran
FDBC|fidelity d and d,fidelity d and d bancorp
FDMT|4d molecular,4d molecular therapeutics
FDS|factset research,factset research systems
FDSB|fifth district,fifth district bancorp
FDUS|fidus investment,fidus investment corporation
FDVS|foodverse holding,foodverse holding limited
FDX|fedex,fedex corporation
FDXF|fedex freight holding,fedex freight holding company
FE|firstenergy,firstenergy corp
FEAM|5e advanced materials
FEBO|fenbo holdings,fenbo holdings limited
FEDU|four seasons education cayman
FEIM|frequency electronics
FELE|franklin electric,franklin electric co
FEMY|femasys
FENC|fennec,fennec pharmaceuticals
FENG|phoenix new media,phoenix new media limited
FER|ferrovial
FERG|ferguson,ferguson enterprises
FET|forum,forum energy,forum energy technologies
FF|futurefuel,futurefuel corp
FFA|first trust enhanced equity income fund
FFAI|faraday future intelligent electric
FFBC|first financial,first financial bancorp
FFIN|first financial bankshares
FFIV|f5
FFR|ff eai robotics ecosystem
FFTT|masonglory,masonglory limited
FG|f and g annuities and life
FGBI|first guaranty bancshares
FGC|fg communities holdings
FGI|fgi industries
FGL|founder group,founder group limited
FHB|first hawaiian
FHI|federated hermes
FHN|first horizon,first horizon corporation
FHTX|foghorn therapeutics
FIBK|first interstate bancsystem
FICO|fair isaac,fair isaac corporation
FIEE|fiee
FIGR|figure,figure technology,figure technology solutions
FIGS|figs
FINS|angel oak financial strategies income term,angel oak financial strategies income term trust
FINV|finvolution,finvolution group
FINW|finwise,finwise bancorp
FIP|ftai infrastructure
FIRY|firy
FIS|fidelity national information,fidelity national information services
FISI|financial institutions
FISN|deep fission
FITB|fifth third,fifth third bancorp
FIVN|five9
FIX|comfort systems,comfort systems usa
FIZZ|national beverage,national beverage corp
FJET|starfighters space
FKWL|franklin wireless,franklin wireless corp
FLC|flaherty and crumrine total return fund
FLD|fold holdings
FLEX|flex
FLG|flagstar bank na
FLGT|fulgent genetics
FLL|full house resorts
FLNA|filana therapeutics
FLNC|fluence,fluence energy
FLNG|flex lng
FLNT|fluent
FLO|flowers foods
FLOC|flowco,flowco holdings
FLR|fluor,fluor corporation
FLS|flowserve,flowserve corporation
FLUT|flutter entertainment
FLUX|flux power holdings
FLWS|1 800 flowerscom
FLX|bingex,bingex limited
FLXS|flexsteel industries
FLY|firefly aerospace
FLYE|fly e group
FLYW|flywire,flywire corporation
FLYX|flyexclusive
FMAO|farmers and merchants,farmers and merchants bancorp
FMBH|first mid,first mid bancshares
FMBM|f and m bank,f and m bank corp
FMC|fmc,fmc corporation
FMFC|kandal m venture,kandal m venture limited
FMN|federated hermes premier municipal income fund
FMNB|farmers national banc,farmers national banc corp
FMND|formind group
FMS|fresenius medical,fresenius medical care
FMST|foremost clean energy
FMX|fomento economico,fomento economico mexicano,fomento economico mexicano sab de cv
FMY|first trust mortgage income fund
FN|fabrinet
FNB|fnb,fnb corporation
FND|floor and decor,floor and decor holdings
FNF|fidelity national financial
FNKO|funko
FNRN|first northern community,first northern community bancorp
FNUC|frontier nuclear and minerals
FNV|franco nevada,franco nevada corporation
FNWB|first northwest,first northwest bancorp
FNWD|finward,finward bancorp
FOA|finance of america,finance of america companies
FOCL|edap tms
FOF|cohen and steers closed end opportunity fund
FOFO|hang feng technology innovation,hang feng technology innovation co
FOIL|londian wason new energy tech
FOR|forestar,forestar group
FORM|formfactor inc formfactor
FORR|forrester research
FORTY|formula systems 1985
FOSL|fossil,fossil group
FOUR|shift4 payments
FOXA|fox,fox corporation
FOXF|fox factory,fox factory holding,fox factory holding corp
FOXX|foxx development holdings
FPH|five point holdings
FPI|farmland,farmland partners
FPS|forgent power,forgent power solutions
FR|first industrial,first industrial realty,first industrial realty trust
FRA|blackrock floating rate income strategies fund
FRAF|franklin financial services,franklin financial services corporation
FRBA|first bank
FRBT|forbright
FRD|friedman industries
FRGT|freight technologies
FRHC|freedom holding,freedom holding corp
FRME|first merchants,first merchants corporation
FRMEP|first merchants corporation depository
FRMI|fermi
FRMM|forum markets
FRNM|freenome
FRO|frontline
FROG|jfrog
FRPH|frp,frp holdings
FRSH|freshworks
FRST|primis,primis financial,primis financial corp
FRSX|foresight autonomous holdings
FRT|federal realty investment,federal realty investment trust
FRTT|fort technology
FRVO|fervo,fervo energy,fervo energy company
FSBC|five star,five star bancorp
FSBW|fs bancorp
FSCO|fs credit opportunities,fs credit opportunities corp
FSI|flexible solutions international
FSK|fs kkr,fs kkr capital,fs kkr capital corp
FSLR|first solar
FSLY|fastly
FSM|fortuna mining,fortuna mining corp
FSP|franklin street properties,franklin street properties corp
FSS|federal signal,federal signal corporation
FSSL|fs specialty lending fund
FSTR|lb foster,lb foster company
FSUN|firstsun,firstsun capital,firstsun capital bancorp
FSV|firstservice,firstservice corporation
FT|franklin universal,franklin universal trust
FTAI|ftai aviation
FTCI|ftc solar
FTDR|frontdoor
FTEK|fuel tech
FTF|franklin limited duration income,franklin limited duration income trust
FTFT|future fintech group
FTH|faeth therapeutics
FTHY|first trust high yield opportunities 2027 term fund
FTI|technipfmc
FTK|flotek,flotek industries
FTLF|fitlife brands
FTNT|fortinet
FTRE|fortrea,fortrea holdings
FTS|fortis
FTV|fortive,fortive corporation
FTW|presidio production,presidio production company
FUBO|fubotv
FUFU|bitfufu
FUL|h b fuller,h b fuller company
FULT|fulton,fulton financial,fulton financial corporation
FUN|six flags entertainment,six flags entertainment corporation
FUNC|first united corporation
FUND|sprott focus,sprott focus trust
FURY|fury gold mines,fury gold mines limited
FUSB|first us bancshares
FUSE|fusemachines
FUTU|futu,futu holdings,futu holdings limited
FVCB|fvcbankcorp
FVR|frontview,frontview reit
FVRR|fiverr international
FWDI|forward industries
FWONK|liberty media,liberty media corporation
FWRD|forward air,forward air corporation
FWRG|first watch restaurant,first watch restaurant group
FXHO|utime,utime limited
FXNC|first national corporation
G|genpact,genpact limited
GAB|gabelli equity,gabelli equity trust
GABC|german american,german american bancorp
GAIA|gaia
GAIN|gladstone investment corporation business development,gladstone investment corporation business development company
GALT|galectin therapeutics
GAM|general american investors
GAME|gamesquare holdings
GANX|gain therapeutics
GASS|stealthgas
GATX|gatx,gatx corporation
GAU|galiano gold
GAUZ|gauzy
GAVA|grayscale avalanche staking etf
GBAB|guggenheim taxable municipal bond and investment grade debt,guggenheim taxable municipal bond and investment grade debt trust
GBC|georgia banking,georgia banking company
GBCI|glacier,glacier bancorp
GBDC|golub capital bdc
GBFH|gbank financial holdings
GBLI|global indemnity,global indemnity group
GBR|new concept energy
GBX|greenbrier,greenbrier companies
GCBC|greene,greene bancorp
GCGR|general catalyst global resilience merger,general catalyst global resilience merger corp
GCL|gcl global holdings
GCMG|gcm grosvenor
GCO|genesco
GCT|gigacloud,gigacloud technology
GCTS|gct semiconductor holding
GCV|gabelli convertible and income securities fund
GD|general dynamics corporation
GDC|gd culture group,gd culture group limited
GDEV|gdev
GDHG|golden heaven group holdings
GDL|gdl fund the
GDO|western asset global corporate opportunity fund
GDOT|green dot,green dot corporation
GDRX|goodrx,goodrx holdings
GDS|gds,gds holdings,gds holdings limited
GDTC|cytomed therapeutics,cytomed therapeutics limited
GDV|gabelli dividend and income,gabelli dividend and income trust
GDYN|grid dynamics,grid dynamics holdings
GE|ge aerospace
GECC|great elm capital,great elm capital corp
GEF.B|greif,greif inc corporation
GEG|great elm group
GEHC|ge healthcare technologies
GEL|genesis,genesis energy
GELS|gelteq,gelteq limited
GEMI|gemini space station
GEN|gen digital
GENB|generate biomedicines
GENC|gencor industries
GENI|genius sports,genius sports limited
GENK|gen restaurant group
GEO|geo,geo group,geo group inc reit
GEOS|geospace technologies,geospace technologies corporation
GERN|geron,geron corporation
GEVO|gevo
GF|new germany fund
GFAI|guardforce ai,guardforce ai co,guardforce ai co limited
GFF|griffon,griffon corporation
GFI|gold fields,gold fields limited
GFL|gfl environmental
GFR|greenfire,greenfire resources
GFS|globalfoundries
GFUZ|general fusion,general fusion group
GGAL|grupo financiero galicia
GGB|gerdau
GGN|gamco global gold natural resources and income,gamco global gold natural resources and income trust
GGR|gogoro
GGT|gabelli multi media,gabelli multi media trust
GGZ|gabelli global small and mid cap value,gabelli global small and mid cap value trust
GH|guardant,guardant health
GHC|graham holdings,graham holdings company
GHG|greentree hospitality group
GHM|graham,graham corporation
GHRS|gh research
GHXI|gores holdings xi
GHY|pgim global high yield fund
GIB|cgi
GIBO|gibo holdings,gibo holdings limited
GIC|global industrial,global industrial company
GIFT|giftify
GIGM|gigamedia,gigamedia limited
GIII|g iii apparel,g iii apparel group
GIL|gildan activewear
GILD|gilead sciences
GILT|gilat satellite,gilat satellite networks
GIPR|generation income properties
GIS|general mills
GITS|global interactive technologies
GIW|gigcapital8,gigcapital8 corp
GIX|gigcapital9,gigcapital9 corp
GIXI|gix internet
GJO|synthetic fixed income securities inc on behalf of strats sm trust for wal mart stores inc securities series 2004 5
GJP|synthetic fixed income securities inc on behalf of strats sm trust for dominion resources inc securities series 2005 6 floating rate structured repackaged asset backed trust securities strats certificates
GJR|synthetic fixed income securities inc strats trust for procter and gamble securities series 2006 1
GJS|goldman sachs group securities strats trust for goldman sachs group securities series 2006 2
GJT|synthetic fixed income securities inc floating rate structured repackaged asset backed trust securities certificates series 2006 3
GKOS|glaukos,glaukos corporation
GL|globe life
GLAD|gladstone,gladstone capital,gladstone capital corporation
GLAS|glass house brands
GLBE|global e online
GLBS|globus maritime,globus maritime limited
GLDG|goldmining
GLDI|ubs ag etracs gold shares covered call etns due february 2 2033
GLE|global engine group holding,global engine group holding limited
GLIBK|liberty capital,liberty capital corporation
GLND|greenland energy,greenland energy company
GLNG|golar lng
GLO|clough global opportunities fund
GLOB|globant
GLOO|gloo holdings
GLP|global partners
GLPI|gaming and,gaming and leisure,gaming and leisure properties
GLQ|clough global equity fund clough global equity fund
GLRE|greenlight capital re
GLSI|greenwich lifesciences
GLU|gabelli global utility
GLUE|monte rosa,monte rosa therapeutics
GLV|clough global dividend and income fund
GLW|corning
GLXG|galaxy payroll group,galaxy payroll group limited
GLXY|galaxy digital
GM|general motors,general motors company
GMAB|genmab,genmab a s
GME|gamestop corporation
GMED|globus,globus medical
GMEX|gmex robotics,gmex robotics corporation
GMHS|gamehaus holdings
GMM|global mofy ai,global mofy ai limited
GMRS|gmr,gmr solutions
GMTL|guardian metal resources
GNE|genie,genie energy
GNK|genco shipping and trading,genco shipping and trading limited
GNL|global net lease
GNLN|greenlane holdings
GNLX|genelux,genelux corporation
GNPX|genprex
GNRC|generac holdlings
GNS|genius group,genius group limited
GNSS|genasys
GNT|gamco natural resources gold and income,gamco natural resources gold and income trust
GNTX|gentex,gentex corporation
GNW|genworth,genworth financial
GO|grocery outlet holding,grocery outlet holding corp
GOAI|eva live
GOF|guggenheim strategic opportunities fund
GOGO|gogo
GOLD|goldcom
GOLF|acushnet holdings,acushnet holdings corp
GOOD|gladstone commercial corporation real estate investment,gladstone commercial corporation real estate investment trust
GOOGL|alphabet
GOOS|canada goose,canada goose holdings
GORO|goldgroup mining
GOSS|gossamer bio
GOTU|gaotu techedu
GOVX|geovax labs
GOW|gowell energy technology
GP|greenpower motor,greenpower motor company
GPC|genuine parts,genuine parts company
GPCR|structure therapeutics
GPGI|gpgi
GPI|group 1 automotive
GPK|graphic packaging,graphic packaging holding,graphic packaging holding company
GPOR|gulfport,gulfport energy,gulfport energy corporation
GPRE|green plains
GPRK|geopark
GPUS|hyperscale data
GRAB|grab,grab holdings,grab holdings limited
GRAL|grail
GRAN|grande group,grande group limited
GRBK|green brick,green brick partners
GRC|gorman rupp,gorman rupp company
GRCE|grace therapeutics
GRDN|guardian pharmacy,guardian pharmacy services
GRDX|gridai power,gridai power corp
GRF|eagle capital growth fund
GRFS|grifols
GRI|gri bio
GRML|greenland mines
GRND|grindr
GRNQ|greenpro capital,greenpro capital corp
GRNT|granite ridge,granite ridge resources
GRO|brazil potash,brazil potash corp
GROV|grove collaborative holdings
GROW|us global investors
GROY|gold royalty,gold royalty corp
GRPN|groupon
GRRR|gorilla technology group
GRSD|grandstand,grandstand limited
GRVY|gravity,gravity co
GRWG|growgeneration,growgeneration corp
GRX|the gabelli healthcare and wellness,the gabelli healthcare and wellness trust
GS|goldman sachs group
GSAT|globalstar
GSBC|great southern,great southern bancorp
GSBD|goldman sachs bdc
GSHD|goosehead insurance
GSIT|gsi technology
GSIW|garden stage,garden stage limited
GSK|gsk
GSL|global ship lease
GSM|ferroglobe
GSUN|golden sun technology group,golden sun technology group limited
GT|the goodyear tire and rubber,the goodyear tire and rubber company
GTBP|gt biopharma
GTE|gran tierra,gran tierra energy
GTEC|greenland technologies holding,greenland technologies holding corporation
GTEN|gores holdings x
GTES|gates industrial,gates industrial corporation
GTIM|good times restaurants
GTLB|gitlab
GTM|zoominfo,zoominfo technologies
GTN|gray,gray media
GTX|garrett motion
GTY|getty,getty realty,getty realty corporation
GUER|guerrilla rf
GUG|guggenheim active allocation fund
GUNN|gunnison copper,gunnison copper corp
GURE|gulf resources
GUT|gabelli utility,gabelli utility trust
GUTS|fractyl health
GVA|granite construction
GVAI|goodvision ai holding,goodvision ai holding limited
GVH|globavend holdings,globavend holdings limited
GWAV|greenwave technology solutions
GWRE|guidewire,guidewire software
GWRS|global water resources
GWW|ww grainger
GXAI|gaxosai
GXO|gxo logistics
GYGY|game your game
GYRE|gyre,gyre therapeutics
GYRO|gyrodyne
H|hyatt hotels,hyatt hotels corporation
HAE|haemonetics,haemonetics corporation
HAFC|hanmi,hanmi financial,hanmi financial corporation
HAFN|hafnia,hafnia limited
HAIN|hain celestial group
HAL|halliburton,halliburton company
HALO|halozyme,halozyme therapeutics
HAO|haoxi health technology,haoxi health technology limited
HAS|hasbro
HASI|ha sustainable infrastructure,ha sustainable infrastructure capital
HAWK|hawkeye 360
HAYW|hayward,hayward holdings
HBAN|huntington,huntington bancshares
HBB|hamilton beach,hamilton beach brands,hamilton beach brands holding,hamilton beach brands holding company
HBCP|home bancorp
HBIO|harvard bioscience
HBM|hudbay minerals
HBNB|hotel101,hotel101 global,hotel101 global holdings,hotel101 global holdings corp
HBNC|horizon bancorp
HBR|canary hbar etf
HBT|hbt,hbt financial
HCA|hca,hca healthcare
HCAI|huachen ai parking management technology holding,huachen ai parking management technology holding co
HCAT|health catalyst
HCC|warrior met coal
HCI|hci,hci group
HCIC|hennessy capital investment corp viii
HCKT|hackett,hackett group
HCM|hutchmed china,hutchmed china limited
HCSG|healthcare services,healthcare services group
HCWB|hcw biologics
HDB|hdfc,hdfc bank,hdfc bank limited
HDL|super hi,super hi international,super hi international holding
HDRN|hadron energy
HDSN|hudson technologies
HE|hawaiian electric,hawaiian electric industries
HEI|heico,heico corporation
HELE|helen of troy,helen of troy limited
HELP|helus,helus pharma
HEPS|d market electronic services and trading
HEQ|john hancock diversified income fund
HERE|here group limited
HERZ|herzfeld credit income fund
HESM|hess midstream
HFBL|home federal bancorp inc of louisiana
HFFG|hf foods group
HFRO|highland opportunities and income fund
HFWA|heritage financial,heritage financial corporation
HG|hamilton insurance,hamilton insurance group
HGBL|heritage global
HGLB|highland global allocation fund
HGTY|hagerty
HGV|hilton grand vacations
HHH|howard hughes,howard hughes holdings
HHS|harte hanks
HIFS|hingham institution for savings
HIG|the hartford,the hartford insurance,the hartford insurance group
HIHO|highway holdings,highway holdings limited
HII|huntington ingalls,huntington ingalls industries
HIMS|hims and hers health
HIMX|himax,himax technologies
HIND|vyome holdings
HIO|western asset high income opportunity fund
HIPO|hippo,hippo holdings
HIT|health in tech
HITI|high tide
HIVE|hive digital,hive digital technologies
HIW|highwoods,highwoods properties
HIX|western asset high income fund ii
HKD|amtd digital
HKPD|cellyan biotechnology,cellyan biotechnology co
HL|hecla mining,hecla mining company
HLF|herbalife
HLI|houlihan lokey
HLIO|helios,helios technologies
HLIT|harmonic
HLLY|holley
HLMN|hillman,hillman solutions,hillman solutions corp
HLN|haleon
HLNE|hamilton lane
HLP|hongli group
HLT|hilton worldwide,hilton worldwide holdings
HMC|honda motor,honda motor company
HMH|hmh,hmh holding
HMN|horace mann educators,horace mann educators corporation
HMR|heidmar maritime holdings,heidmar maritime holdings corp
HMY|harmony gold mining,harmony gold mining company,harmony gold mining company limited
HNGE|hinge health
HNI|hni,hni corporation
HNNA|hennessy advisors
HNRG|hallador,hallador energy,hallador energy company
HNST|the honest
HNVR|hanover,hanover bancorp
HOFT|hooker furnishings,hooker furnishings corporation
HOLO|microcloud hologram
HOMB|home bancshares
HON|honeywell,honeywell international
HOOD|robinhood markets
HOPE|hope bancorp
HOS|hornbeck offshore,hornbeck offshore services
HOST|host digital
HOUR|hour loop
HOV|hovnanian,hovnanian enterprises
HOVNP|hovnanian enterprises inc dep shr srs a pfd
HOVR|new horizon aircraft
HOWL|werewolf therapeutics
HP|helmerich and payne
HPAI|helport ai,helport ai limited
HPE|hewlett packard enterprise company
HPF|john hancock pfd income fund ii pfd income fund ii
HPK|highpeak,highpeak energy
HPP|hudson pacific,hudson pacific properties
HQ|horizon quantum,horizon quantum holdings
HQH|abrdn healthcare investors
HQI|hirequest
HQL|abrdn life sciences investors
HQY|healthequity
HR|healthcare realty,healthcare realty trust
HRI|herc,herc holdings
HRL|hormel,hormel foods,hormel foods corporation
HRMY|harmony,harmony biosciences,harmony biosciences holdings
HROW|harrow
HRTG|heritage insurance,heritage insurance holdings
HRTX|heron therapeutics
HRZN|horizon technology finance,horizon technology finance corporation
HSAI|hesai,hesai group
HSBC|hsbc,hsbc holdings
HSCS|heartsciences
HSDT|solana,solana company
HSHP|himalaya shipping
HSIC|henry schein
HSLV|highlander silver,highlander silver corp
HST|host hotels,host hotels and resorts
HSTM|healthstream
HSY|the hershey,the hershey company
HTB|hometrust,hometrust bancshares
HTCO|high trend international group
HTCR|heartcore enterprises
HTD|john hancock tax advantaged dividend income fund
HTFL|heartflow
HTGC|hercules,hercules capital
HTH|hilltop,hilltop holdings
HTHT|h world,h world group,h world group limited
HTLD|heartland express
HTLM|homestolife
HTO|h2o america
HTOO|fusion fuel green
HTT|high templar tech,high templar tech limited
HTZ|hertz global,hertz global holdings
HUBB|hubbell
HUBC|hub cyber security
HUBG|hub,hub group
HUBS|hubspot
HUCK|huckleberryai
HUDI|huadi international group,huadi international group co
HUHU|huhutech international group
HUIZ|huize holding,huize holding limited
HUM|humana
HUMA|humacyte
HUN|huntsman,huntsman corporation
HURA|tuhura biosciences
HURC|hurco,hurco companies
HURN|huron consulting,huron consulting group
HUT|hut 8,hut 8 corp
HUYA|huya
HVMC|highview merger,highview merger corp
HVT|haverty furniture,haverty furniture companies
HWBK|hawthorn bancshares
HWC|hancock whitney,hancock whitney corporation
HWKN|hawkins
HWM|howmet aerospace
HXHX|haoxin holdings,haoxin holdings limited
HXL|hexcel,hexcel corporation
HY|hyster yale
HYFM|hydrofarm holdings group
HYFT|mindwalk holdings,mindwalk holdings corp
HYI|western asset high yield opportunity fund
HYLN|hyliion,hyliion holdings,hyliion holdings corp
HYMC|hycroft mining,hycroft mining holding,hycroft mining holding corporation
HYNE|hoyne,hoyne bancorp
HYPD|hyperion defi
HYPG|grayscale hyperliquid staking etf
HYPR|hyperfine
HYT|blackrock corporate high yield fund
HZN|bright horizon,bright horizon energy,bright horizon energy corporation
IA|innovative solutions and support
IAF|abrdn australia equity fund
IAG|iamgold,iamgold corporation
IAM|iambic,iambic therapeutics
IART|integra lifesciences,integra lifesciences holdings,integra lifesciences holdings corporation
IAUX|i 80 gold,i 80 gold corp
IBCP|independent bank corporation
IBEX|ibex,ibex limited
IBG|innovation beverage group,innovation beverage group limited
IBIO|ibio
IBIT|ishares bitcoin,ishares bitcoin trust etf
IBKR|interactive brokers group
IBM|international business machines,international business machines corporation
IBN|icici,icici bank,icici bank limited
IBP|installed building,installed building products
IBRX|immunitybio
IBTA|ibotta
ICCC|immucell,immucell corporation
ICCM|icecure medical
ICE|intercontinental exchange
ICFI|icf,icf international
ICG|intchains group,intchains group limited
ICHR|ichor,ichor holdings
ICL|icl,icl group
ICLR|icon
ICMB|investcorp credit management bdc
ICON|icon energy,icon energy corp
ICU|seastar medical holding,seastar medical holding corporation
ICUI|icu,icu medical
IDA|idacorp
IDAI|t stamp
IDCC|interdigital
IDE|voya infrastructure industrials and materials fund
IDN|intellicheck
IDR|idaho strategic resources
IDT|idt,idt corporation
IDXG|interpace biosciences
IDXX|idexx,idexx laboratories
IDYA|ideaya,ideaya biosciences
IE|ivanhoe electric
IEP|icahn,icahn enterprises
IESC|ies,ies holdings
IEX|idex,idex corporation
IFBD|infobird,infobird co
IFF|international flavors,international flavors and fragrances
IFN|aberdeen india fund
IFRX|inflarx
IFS|intercorp,intercorp financial services
IGA|voya global advantage and premium opportunity fund
IGC|igc pharma
IGD|voya global equity dividend and premium opportunity fund
IGI|western asset investment grade opportunity,western asset investment grade opportunity trust
IGIC|international general insurance,international general insurance holdings
IGR|cbre global real estate income fund
IH|ihuman
IHG|intercontinental hotels,intercontinental hotels group
IHRT|iheartmedia
IHS|ihs,ihs holding,ihs holding limited
IHT|innsuites hospitality,innsuites hospitality trust
IIF|morgan stanley india investment fund
III|information services group
IIIN|insteel,insteel industries
IIIV|i3 verticals
IIM|invesco value municipal income,invesco value municipal income trust
IIPR|innovative industrial,innovative industrial properties
IKT|inhibikase therapeutics
ILAG|intelligent living application group
ILMN|illumina
ILPT|industrial logistics,industrial logistics properties,industrial logistics properties trust
IMA|imagenebio
IMAX|imax,imax corporation
IMC|imc rare earths
IMCC|im cannabis,im cannabis corp
IMCR|immunocore,immunocore holdings
IMDX|insight molecular diagnostics
IMKTA|ingles markets
IMMP|immutep,immutep limited
IMMR|immersion,immersion corporation
IMMX|immix,immix biopharma
IMNM|immunome
IMNN|imunon
IMO|imperial oil,imperial oil limited
IMOS|chipmos,chipmos technologies
IMPP|imperial petroleum
IMRN|immuron,immuron limited
IMRX|immuneering,immuneering corporation
IMSR|terrestrial energy
IMTE|integrated media technology,integrated media technology limited
IMTX|immatics
IMUX|immunic
IMVT|immunovant
IMXI|international money express
INAB|in8bio
INBK|first internet,first internet bancorp
INBS|intelligent bio solutions
INBX|inhibrx,inhibrx biosciences
INCR|intercure
INCY|incyte,incyte corp
INDB|independent bank,independent bank corp
INDI|indie,indie semiconductor
INDO|indonesia energy,indonesia energy corporation,indonesia energy corporation limited
INDP|indaptus,indaptus therapeutics
INEO|inneova holdings,inneova holdings limited
INFQ|infleqtion
INFU|infusystems holdings
INFY|infosys,infosys limited
ING|ing,ing group
INGM|ingram micro,ingram micro holding,ingram micro holding corporation
INGN|inogen
INGR|ingredion
INHD|inno holdings
INIO|innio
INJC|canary staked inj etf
INKT|mink therapeutics
INLF|inlif,inlif limited
INLX|intellinetics
INMB|inmune bio
INMD|inmode
INN|summit hotel,summit hotel properties
INNV|innovage,innovage holding,innovage holding corp
INO|inovio pharmaceuticals
INOD|innodata
INR|infinity natural,infinity natural resources
INSE|inspired entertainment
INSG|inseego,inseego corp
INSM|insmed
INSP|inspire,inspire medical,inspire medical systems
INSW|international seaways
INTA|intapp
INTC|intel,intel corporation
INTG|intergroup,intergroup corporation
INTJ|intelligent group,intelligent group limited
INTR|inter,inter and co
INTS|intensity therapeutics
INTT|intest,intest corporation
INTU|intuit
INTZ|intrusion
INUV|inuvo
INVA|innoviva
INVE|inve technologies
INVH|invitation homes
INVX|innovex,innovex international
INVZ|innoviz technologies
IOND|ionic digital
IONQ|ionq
IONR|ioneer
IONS|ionis,ionis pharmaceuticals
IOR|income opportunity realty investors
IOSP|innospec
IOT|samsara
IOTR|iothree,iothree limited
IOVA|iovance,iovance biotherapeutics
IP|international paper,international paper company
IPAR|interparfums
IPDN|professional diversity network
IPGP|ipg photonics,ipg photonics corporation
IPHA|innate pharma
IPI|intrepid potash
IPM|intelligent protection management,intelligent protection management corp
IPSC|century therapeutics
IPST|ip strategy holdings
IPVV|interprivate investment partners v
IPW|ipower
IPWR|ideal power
IPX|iperionx,iperionx limited
IQ|iqiyi
IQI|invesco quality municipal income,invesco quality municipal income trust
IQMX|iqm quantum computers,iqm quantum computers oyj
IQST|iqstel
IQV|iqvia,iqvia holdings
IR|ingersoll rand
IRD|opus genetics
IRDM|iridium,iridium communications
IREN|iren,iren limited
IRHO|iron horse acquisitions ii,iron horse acquisitions ii corp
IRIX|iridex,iridex corporation
IRLA|irulya,irulya therapeutics
IRM|iron mountain
IRMD|iradimed,iradimed corporation
IRON|disc medicine
IRS|irsa inversiones y representaciones sa,irsa inversiones y representaciones sa global
IRT|independence realty,independence realty trust
IRTC|irhythm,irhythm holdings
IRWD|ironwood,ironwood pharmaceuticals
ISBA|isabella bank,isabella bank corporation
ISD|pgim high yield bond fund
ISOU|isoenergy
ISPC|ispecimen
ISPR|ispire technology
ISRG|intuitive surgical
ISTR|investar,investar holding,investar holding corporation
IT|gartner
ITG|itg
ITIC|investors title,investors title company
ITOC|itonic holdings
ITP|it tech packaging
ITRG|integra resources,integra resources corp
ITRI|itron
ITRN|ituran location and control
ITT|itt
ITUB|itau unibanco,itau unibanco banco,itau unibanco banco holding
ITW|illinois tool,illinois tool works
IVA|inventiva
IVAI|ives ultra ai opportunities
IVDA|iveda solutions
IVF|invo fertility
IVR|invesco mortgage,invesco mortgage capital
IVT|inventrust,inventrust properties,inventrust properties corp
IVVD|invivyd
IX|orix,orix corporation
IXHL|incannex healthcare
IZEA|izea worldwide
IZM|iczoom group
J|jacobs,jacobs solutions
JAGU|jaguar uranium,jaguar uranium corp
JAGX|jaguar health
JAKK|jakks pacific
JAN|janus living
JANX|janux,janux therapeutics
JAZZ|jazz,jazz pharmaceuticals
JBGS|jbg smith,jbg smith properties
JBHT|jb hunt,jb hunt transport,jb hunt transport services
JBI|janus,janus international,janus international group
JBIO|jade,jade biosciences
JBL|jabil
JBLU|jetblue airways,jetblue airways corporation
JBS|jbs
JBSS|john b sanfilippo and son
JBTM|jbt marel,jbt marel corporation
JCAP|jefferson,jefferson capital
JCE|nuveen core equity alpha fund
JCI|johnson controls,johnson controls international
JCSE|je cleantech holdings,je cleantech holdings limited
JCTC|jewett cameron trading,jewett cameron trading company
JD|jdcom
JDZG|jiade,jiade limited
JEF|jefferies,jefferies financial,jefferies financial group
JELD|jeld wen holding
JEM|707 cayman holdings,707 cayman holdings limited
JF|j and friends holdings,j and friends holdings limited
JFIN|jiayin group
JFR|nuveen floating rate income fund
JG|aurora mobile,aurora mobile limited
JGH|nuveen global credit income fund
JHI|john hancock investors,john hancock investors trust
JHS|john hancock income securities,john hancock income securities trust
JHX|james hardie,james hardie industries
JILL|j jill
JJSF|j and j snack,j and j snack foods,j and j snack foods corp
JKHY|jack henry,jack henry and associates
JKS|jinko,jinko holdings,jinko holdings limited
JL|j long group,j long group limited
JLHL|julong holding,julong holding limited
JLL|jones lang,jones lang lasalle
JLS|nuveen mortgage and income fund
JMIA|jumia,jumia technologies
JMKE|jersey mikes subs
JMM|nuveen multi market income fund
JMSB|john marshall,john marshall bancorp
JNJ|johnson and
JOB|gee group
JOBY|joby aviation
JOE|st joe,st joe company
JOF|japan smaller capitalization fund
JONE|jones ventures intl acquisition1,jones ventures intl acquisition1 corp
JOUT|johnson outdoors
JOYY|joyy
JPM|jp morgan,jp morgan chase and co
JQC|nuveen credit strategies income fund
JRI|nuveen real asset income and growth fund
JRS|nuveen real estate income fund
JRSH|jerash holdings us
JRVR|james river group holdings
JSPR|jasper therapeutics
JTAI|jetai
JUNS|jupiter neurosciences
JVA|coffee holding,coffee holding co
JWEL|jowell global
JXG|jx luxventure,jx luxventure group
JXN|jackson,jackson financial
JYD|jayud global logistics,jayud global logistics limited
JYNT|the joint,the joint corp
JZ|jianzhi education technology group,jianzhi education technology group company,jianzhi education technology group company limited
JZXN|jiuzi holdings
KAI|kadant
KALA|kala bio
KALU|kaiser aluminum,kaiser aluminum corporation
KAPA|kairos pharma
KARD|kardigan
KARO|karooooo
KB|kb financial,kb financial group
KBDC|kayne anderson bdc
KBH|kb home
KBON|karbon capital partners,karbon capital partners corp
KBR|kbr
KBSX|fst,fst corp
KC|kingsoft cloud,kingsoft cloud holdings,kingsoft cloud holdings limited
KD|kyndryl,kyndryl holdings
KDK|kodiak ai
KDP|keurig dr,keurig dr pepper
KE|kimball electronics
KEEL|keel infrastructure,keel infrastructure corp
KELYA|kelly,kelly services
KEN|kenon,kenon holdings
KEP|korea electric,korea electric power,korea electric power corporation
KEQU|kewaunee scientific,kewaunee scientific corporation
KEX|kirby,kirby corporation
KEY|keycorp
KEYS|keysight,keysight technologies
KF|korea fund
KFFB|kentucky first federal,kentucky first federal bancorp
KFRC|kforce
KFY|korn ferry
KG|kestrel group
KGC|kinross gold,kinross gold corporation
KGEI|kolibri global energy
KGS|kodiak gas,kodiak gas services
KHC|the kraft,the kraft heinz,the kraft heinz company
KIDS|orthopediatrics,orthopediatrics corp
KIDZ|kidz ai
KIM|kimco,kimco realty,kimco realty corporation
KINS|kingstone,kingstone companies
KIO|kkr income opportunities fund
KITT|nauticus robotics
KKR|kkr and co
KLAC|kla,kla corporation
KLAR|klarna group
KLC|kindercare learning,kindercare learning companies
KLIC|kulicke and soffa,kulicke and soffa industries
KLRA|kailera,kailera therapeutics
KLRS|kalaris therapeutics
KLTR|kaltura
KLXE|klx energy services holdings
KMB|kimberly clark,kimberly clark corporation
KMDA|kamada
KMI|kinder morgan
KMPR|kemper,kemper corporation
KMRK|k tech solutions,k tech solutions company,k tech solutions company limited
KMT|kennametal
KMTS|kestra,kestra medical,kestra medical technologies
KN|knowles,knowles corporation
KNDI|kandi technologies group
KNF|knife riv,knife riv holding,knife riv holding co
KNOP|knot offshore,knot offshore partners
KNSA|kiniksa,kiniksa pharmaceuticals,kiniksa pharmaceuticals international
KNSL|kinsale,kinsale capital,kinsale capital group
KNTK|kinetik,kinetik holdings
KNX|knight swift transportation,knight swift transportation holdings
KO|coca cola company
KOD|kodiak sciences
KODK|eastman kodak company common new
KOF|coca cola femsa,coca cola femsa sab de cv
KOP|koppers,koppers holdings
KOPN|kopin,kopin corporation
KOS|kosmos,kosmos energy
KOSS|koss,koss corporation
KPET|kpet ultra paceline,kpet ultra paceline corporation
KPLT|katapult,katapult holdings
KPRX|kiora pharmaceuticals
KR|kroger company
KRC|kilroy,kilroy realty,kilroy realty corporation
KREF|kkr real estate finance,kkr real estate finance trust
KRG|kite,kite realty,kite realty group,kite realty group trust
KRKR|36kr holdings
KRMD|koru medical systems
KRMN|karman,karman holdings
KRNT|kornit digital
KRNY|kearny,kearny financial,kearny financial corp
KRO|kronos,kronos worldwide
KROS|keros therapeutics
KRP|kimbell royalty,kimbell royalty partners
KRRO|korro bio
KRSA|korsana,korsana biosciences
KRT|karat packaging
KRUS|kura sushi usa
KRYS|krystal biotech
KSCP|knightscope
KSPI|joint stock,joint stock company kaspikz
KSS|kohls corporation
KT|kt corporation
KTB|kontoor,kontoor brands
KTCC|key tronic,key tronic corporation
KTOS|kratos defense and security,kratos defense and security solutions
KTTA|pasithea therapeutics,pasithea therapeutics corp
KULR|kulr technology group
KURA|kura oncology
KUST|kustom entertainment
KVHI|kvh industries
KVYO|klaviyo
KWR|quaker houghton
KWY|kingsway,kingsway corporation
KXIN|kaixin holdings
KYIV|kyivstar,kyivstar group
KYMR|kymera,kymera therapeutics
KYN|kayne anderson energy infrastructure fund
KYNB|kyntra bio
KYTX|kyverna therapeutics
KZIA|kazia therapeutics,kazia therapeutics limited
L|loews,loews corporation
LABT|lakewood amedex biotherapeutics
LAC|lithium americas,lithium americas corp
LAD|lithia,lithia motors
LADR|ladder,ladder capital,ladder capital corp
LAES|sealsq,sealsq corp
LAKE|lakeland industries
LAMR|lamar advertising,lamar advertising company
LAND|gladstone land,gladstone land corporation
LANV|lanvin group holdings,lanvin group holdings limited
LAR|lithium argentina
LARK|landmark,landmark bancorp
LASE|lase,lase corp
LASR|nlight
LAUR|laureate education
LAW|cs disco
LAZ|lazard
LB|landbridge,landbridge corporation
LBGJ|li bang international,li bang international corporation
LBRT|liberty energy
LBRX|lb pharmaceuticals
LBTYA|liberty global
LCCC|lakeshore acquisition iii,lakeshore acquisition iii corp
LCFY|locafy,locafy limited
LCID|lucid group
LCII|lci,lci industries
LCLN|lincoln,lincoln international
LCNB|lcnb,lcnb corporation
LCTX|lineage cell therapeutics
LCU|lion copper,lion copper corp
LCUT|lifetime brands
LDI|loandepot
LDOS|leidos,leidos holdings
LE|lands end
LEA|lear,lear corporation
LECO|lincoln electric,lincoln electric holdings
LEDS|semileds,semileds corporation
LEE|lee enterprises
LEGH|legacy housing,legacy housing corporation
LEGN|legend biotech,legend biotech corporation
LEGO|legato merger corp iv
LEN|lennar corporation
LENZ|lenz therapeutics
LEO|bny mellon strategic municipals
LEU|centrus,centrus energy,centrus energy corp
LEVI|levi strauss and co
LEXX|lexaria bioscience,lexaria bioscience corp
LFCR|lifecore biomedical
LFMD|lifemd
LFS|leifras,leifras co
LFST|lifestance,lifestance health,lifestance health group
LFT|lument finance,lument finance trust
LFTO|liftoff mobile
LFUS|littelfuse
LFVN|lifevantage,lifevantage corporation
LFWD|lifeward
LGCL|lucas gc,lucas gc limited
LGCY|legacy education
LGHL|lion group holding
LGI|lazard global total return and income fund
LGIH|lgi homes
LGL|lgl group
LGN|legence,legence corp
LGND|ligand,ligand pharmaceuticals
LGO|largo
LGPS|logprostyle
LGVN|longeveron
LH|labcorp holdings
LHAI|linkhome holdings
LHSW|lianhe sowell international group
LHX|l3harris,l3harris technologies
LI|li auto
LICN|lichen international,lichen international limited
LIDR|aeye
LIEN|chicago atlantic bdc
LIF|life360
LIFE|ethos,ethos technologies
LII|lennox international
LILAK|liberty latin america
LIME|neutron,neutron holdings
LIMN|liminatus pharma
LIN|linde
LINC|lincoln educational,lincoln educational services,lincoln educational services corporation
LIND|lindblad expeditions,lindblad expeditions holdings
LINE|lineage
LINK|interlink electronics
LION|lionsgate studios,lionsgate studios corp
LIQT|liqtech international
LITB|lightinthebox holding,lightinthebox holding co
LITE|lumentum,lumentum holdings
LITS|lite strategy
LIVE|live ventures
LIVN|livanova
LKFN|lakeland,lakeland financial,lakeland financial corporation
LKFT|lakefront,lakefront biotherapeutics
LKQ|lkq,lkq corporation
LLY|eli lilly and,eli lilly and company
LLYVA|liberty live,liberty live holdings
LMAT|lemaitre vascular
LMB|limbach,limbach holdings
LMNR|limoneira,limoneira co
LMRI|lumexa imaging,lumexa imaging holdings
LMT|lockheed martin corporation
LNC|lincoln national,lincoln national corporation
LND|brasilagro brazilian agric real estate,brasilagro brazilian agric real estate co
LNG|cheniere energy
LNKS|linkers industries,linkers industries limited
LNN|lindsay,lindsay corporation
LNSR|lensar
LNT|alliant,alliant energy,alliant energy corporation
LNTH|lantheus,lantheus holdings
LNZA|lanzatech global
LOAN|manhattan bridge capital
LOAR|loar,loar holdings
LOB|live oak,live oak bancshares
LOBO|lobo technologies
LOCL|local bounti,local bounti corporation
LOCO|el pollo loco,el pollo loco holdings
LODE|comstock
LOGI|logitech international
LOMA|loma negra compania industrial argentina sociedad anonima
LONA|leonabio
LOOP|loop industries
LOPE|grand canyon education
LOT|lotus technology
LOVE|the lovesac,the lovesac company
LOW|lowes companies
LPA|logistic properties of the americas
LPCN|lipocine
LPG|dorian lpg
LPL|lg display,lg display co
LPLA|lpl,lpl financial,lpl financial holdings
LPTH|lightpath,lightpath technologies
LPX|louisiana pacific,louisiana pacific corporation
LQDA|liquidia,liquidia corporation
LQDT|liquidity,liquidity services
LRCX|lam research,lam research corporation
LRE|lead real estate,lead real estate co
LRMR|larimar therapeutics
LRN|stride
LSAK|lesaka,lesaka technologies
LSBK|lake shore,lake shore bancorp
LSCC|lattice,lattice semiconductor,lattice semiconductor corporation
LSE|leishen energy holding,leishen energy holding co
LSF|laird superfood
LSPD|lightspeed commerce
LSTA|lisata therapeutics
LSTR|landstar,landstar system
LTBR|lightbridge,lightbridge corporation
LTC|ltc,ltc properties
LTCC|canary litecoin etf
LTGO|latigo,latigo biotherapeutics
LTGR|long table growth,long table growth corp
LTH|life time group,life time group holdings
LTM|latam airlines,latam airlines group
LTRN|lantern pharma
LTRX|lantronix
LU|lufax,lufax holding
LUCD|lucid diagnostics
LUCK|lucky strike entertainment,lucky strike entertainment corporation
LUCY|innovative eyewear
LUD|luda technology group,luda technology group limited
LULU|lululemon athletica
LUMN|lumen,lumen technologies
LUNG|pulmonx,pulmonx corporation
LUNR|intuitive machines
LUV|southwest airlines company
LUXE|luxexperience,luxexperience bv
LVLU|lulus fashion lounge holdings
LVO|liveone
LVS|las vegas,las vegas sands corp
LVWR|livewire group
LW|lamb weston,lamb weston holdings
LWAY|lifeway,lifeway foods
LWLG|lightwave logic
LX|lexinfintech holdings
LXEH|lixiang education holding,lixiang education holding co
LXEO|lexeo therapeutics
LXRX|lexicon,lexicon pharmaceuticals
LXU|lsb,lsb industries
LYB|lyondellbasell,lyondellbasell industries
LYCA|lycia,lycia therapeutics
LYEL|lyell immunopharma
LYG|lloyds banking,lloyds banking group
LYNX|lyntris
LYTS|lsi,lsi industries
LYV|live nation entertainment
LZ|legalzoomcom
LZB|la z boy
LZM|lifezone metals,lifezone metals limited
LZMH|lz technology holdings,lz technology holdings limited
MA|mastercard
MAA|mid america apartment,mid america apartment communities
MAAS|maase
MAC|macerich,macerich company
MAGN|magnera,magnera corporation
MAIA|maia biotechnology
MAIN|main street capital,main street capital corporation
MAIR|madison air,madison air solutions,madison air solutions corporation
MAKO|mako mining,mako mining corp
MAMA|mamas creations
MAMO|massimo group
MAN|manpowergroup
MANE|veradermics
MANH|manhattan associates
MAR|marriott international
MARA|mara,mara holdings
MAS|masco,masco corporation
MASK|3 e network technology group
MASS|908 devices
MAT|mattel
MATH|metalpha technology holding,metalpha technology holding limited
MATV|mativ,mativ holdings
MATW|matthews,matthews international,matthews international corporation
MATX|matson
MAX|mediaalpha
MAYS|j w mays
MAZE|maze,maze therapeutics
MB|masterbeef group
MBAI|mbody ai
MBBC|marathon,marathon bancorp
MBC|masterbrand
MBGL|mobility,mobility global
MBI|mbia
MBIN|merchants,merchants bancorp
MBIO|mustang bio
MBLY|mobileye,mobileye global
MBOT|microbot medical
MBRX|moleculin biotech
MBUU|malibu boats
MBWM|mercantile,mercantile bank,mercantile bank corporation
MBX|mbx,mbx biosciences
MC|moelis,moelis and company
MCAH|mountain crest acquisition 6,mountain crest acquisition 6 corp
MCB|metropolitan,metropolitan bank,metropolitan bank holding,metropolitan bank holding corp
MCBS|metrocity bankshares
MCD|mcdonalds corporation
MCFT|mastercraft boat,mastercraft boat holdings
MCHB|mechanics,mechanics bancorp
MCHP|microchip,microchip technology
MCHX|marchex
MCI|barings corporate investors
MCK|mckesson,mckesson corporation
MCN|xai madison equity premium income fund
MCO|moodys,moodys corporation
MCRB|seres therapeutics
MCRI|monarch casino and resort
MCRP|micropolis ai robotics
MCS|marcus,marcus corporation
MCY|mercury general,mercury general corporation
MD|pediatrix,pediatrix medical,pediatrix medical group
MDA|mda space
MDAI|spectral ai
MDB|mongodb
MDBH|mdb capital holdings
MDCX|medicus pharma
MDGL|madrigal,madrigal pharmaceuticals
MDIA|mediaco holding
MDLN|medline
MDLZ|mondelez,mondelez international
MDRN|modern mining technology,modern mining technology corp
MDRR|medalist diversified
MDT|medtronic
MDU|mdu,mdu resources,mdu resources group
MDWD|mediwound
MDXG|mimedx,mimedx group
MDXH|mdxhealth
MEC|mayville engineering,mayville engineering company
MED|medifast
MEDP|medpace,medpace holdings
MEDS|datameds ai
MEGI|nylim cbre global infrastructure megatrends term fund
MEGL|magic empire global,magic empire global limited
MEI|methode electronics
MELI|mercadolibre
MENS|jyong biotech
MEOH|methanex,methanex corporation
MESO|mesoblast,mesoblast limited
MET|metlife
META|meta platforms
METC|ramaco,ramaco resources
MF|mindforge
MFA|mfa,mfa financial
MFC|manulife,manulife financial,manulife financial corporation
MFG|mizuho financial,mizuho financial group inc sponosred
MFI|mf international,mf international limited
MFIC|midcap financial investment,midcap financial investment corporation
MFIN|medallion financial,medallion financial corp
MFM|aberdeen municipal income fund
MFP|midera food processing
MG|mistras,mistras group
MGA|magna,magna international
MGEE|mge,mge energy
MGF|aberdeen government markets income fund
MGIH|millennium group international holdings,millennium group international holdings limited
MGLD|the marygold,the marygold companies
MGM|mgm resorts international
MGN|megan holdings,megan holdings limited
MGNI|magnite
MGNX|macrogenics
MGRC|mcgrath rentcorp
MGRT|mega fortune,mega fortune company,mega fortune company limited
MGRX|mangoceuticals
MGTX|meiragtx,meiragtx holdings
MGX|metagenomi therapeutics
MGY|magnolia oil and gas,magnolia oil and gas corporation
MGYR|magyar,magyar bancorp
MH|mcgraw hill
MHD|blackrock muniholdings fund
MHF|western asset municipal high income fund
MHH|mastech digital
MHK|mohawk,mohawk industries
MHO|m i homes
MI|nft,nft limited
MIAX|miami,miami international,miami international holdings
MICC|the magnum,the magnum ice cream,the magnum ice cream company
MIDD|middleby,middleby corporation
MIN|aberdeen intermediate income fund
MIND|mind technology
MINE|mayfair gold,mayfair gold corp
MIR|mirion,mirion technologies
MIRA|mira pharmaceuticals
MIRM|mirum,mirum pharmaceuticals
MIST|milestone pharmaceuticals
MITK|mitek,mitek systems
MITQ|moving image technologies
MITT|tpg mortgage investment,tpg mortgage investment trust
MIY|blackrock muniyield michigan quality fund
MKC.V|mccormick and company
MKDW|mkdwell tech
MKL|markel,markel group
MKSI|mks
MKTW|marketwise
MKTX|marketaxess,marketaxess holdings
MKZR|mackenzie realty capital
MLAB|mesa,mesa laboratories
MLCI|mount logan capital
MLCO|melco resorts,melco resorts and entertainment,melco resorts and entertainment limited
MLGO|microalgo
MLI|mueller,mueller industries
MLKN|millerknoll
MLM|martin marietta,martin marietta materials
MLP|maui land and pineapple,maui land and pineapple company
MLR|miller,miller industries
MLSS|milestone scientific
MLTX|moonlake immunotherapeutics
MLYS|mineralys,mineralys therapeutics
MMA|mixed martial arts group,mixed martial arts group limited
MMD|nylim mackay definedterm muni opportunities fund
MMED|minimed,minimed group
MMI|marcus and millichap
MMLP|martin midstream partners
MMM|3m company
MMS|maximus
MMSI|merit,merit medical,merit medical systems
MMT|aberdeen multi market income fund
MMU|western asset managed municipals fund
MMYT|makemytrip,makemytrip limited
MNDO|mind cti
MNDR|mobile health network solutions
MNDY|mondaycom
MNKD|mannkind,mannkind corporation
MNOV|medicinova
MNPR|monopar,monopar therapeutics
MNR|mach natural,mach natural resources
MNRO|monro
MNSB|mainstreet bancshares
MNSO|miniso,miniso group,miniso group holding,miniso group holding limited
MNST|monster beverage,monster beverage corporation
MNTK|montauk renewables
MNTN|mntn
MNTS|momentus
MNY|moneyhero,moneyhero limited
MO|altria group
MOB|mobilicom,mobilicom limited
MOBI|mobia,mobia medical
MOBX|mobix labs
MOD|modexus,modexus solutions
MODD|modular medical
MOG.B|moog
MOGU|mogu
MOH|molina,molina healthcare
MOLN|molecular partners
MOMO|hello group
MORN|morningstar
MOS|mosaic,mosaic company
MOV|movado,movado group
MOVE|corvex
MP|mp materials,mp materials corp
MPA|blackrock muniyield pennsylvania quality fund
MPAA|motorcar parts of america
MPB|mid penn,mid penn bancorp
MPC|marathon petroleum corporation
MPLT|maplight,maplight therapeutics
MPLX|mplx
MPT|medical properties,medical properties trust
MPTI|m tron industries
MPU|mega matrix
MPV|barings participation investors
MPWR|monolithic power,monolithic power systems
MQ|marqeta
MQY|blackrock muniyield quality fund
MRAM|everspin technologies
MRBK|meridian,meridian corporation
MRCY|mercury,mercury systems
MRDN|meridian holdings
MREO|mereo biopharma group
MRK|merck,merck and company
MRKR|marker therapeutics
MRLN|merlin
MRM|medirom healthcare technologies
MRNO|murano global investments
MRP|millrose,millrose properties
MRSH|marsh
MRT|marti technologies
MRTN|marten transport
MRVI|maravai lifesciences,maravai lifesciences holdings
MRVL|marvell,marvell technology
MRX|marex,marex group,marex group limited
MSA|msa safety
MSAI|multisensor ai holdings
MSB|mesabi,mesabi trust
MSBI|midland states,midland states bancorp
MSC|studio city international holdings,studio city international holdings limited
MSCI|msci
MSD|morgan stanley emerging markets debt fund
MSDL|morgan stanley direct lending fund
MSEX|middlesex water,middlesex water company
MSFT|microsoft,microsoft corporation
MSGE|madison square garden entertainment,madison square garden entertainment corp
MSGK|msg knickerbockers,msg knickerbockers corp
MSGM|motorsport games
MSGR|msg rangers,msg rangers corp
MSI|motorola,motorola solutions
MSIF|msc income fund
MSLE|satellos bioscience
MSM|msc industrial direct,msc industrial direct company
MSN|emerson radio,emerson radio corporation
MSS|maison solutions
MT|arcelor mittal,arcelor mittal ny
MTA|metalla royalty and streaming
MTB|m and t,m and t bank,m and t bank corporation
MTC|mmtec
MTCH|match,match group
MTD|mettler toledo,mettler toledo international
MTDR|matador,matador resources,matador resources company
MTEK|maris tech
MTEN|mingteng international,mingteng international corporation
MTEX|mannatech
MTG|mgic investment,mgic investment corporation
MTH|meritage homes,meritage homes corporation
MTLS|materialise
MTNB|matinas biopharma holdings
MTNE|ch4 natural solutions,ch4 natural solutions corporation
MTR|mesa royalty,mesa royalty trust
MTRI|mentari,mentari therapeutics
MTRN|materion,materion corporation
MTRX|matrix service,matrix service company
MTSI|macom technology,macom technology solutions,macom technology solutions holdings
MTUS|metallus
MTVA|metavia
MTW|manitowoc,manitowoc company
MTX|minerals,minerals technologies
MTZ|mastec
MU|micron,micron technology
MUA|blackrock muniassets fund
MUC|blackrock muniholdings california quality fund
MUFG|mitsubishi ufj,mitsubishi ufj financial,mitsubishi ufj financial group
MUJ|blackrock muniholdings new jersey quality fund
MUR|murphy oil,murphy oil corporation
MUX|mcewen
MVBF|mvb financial,mvb financial corp
MVIS|microvision
MVST|microvast holdings
MWA|mueller water,mueller water products
MWC|micware,micware co
MWG|multi ways holdings,multi ways holdings limited
MWH|solv,solv energy
MWYN|marwynn holdings
MX|magnachip semiconductor,magnachip semiconductor corporation
MXC|mexco energy,mexco energy corporation
MXCT|maxcyte
MXE|mexico equity and income fund
MXF|mexico fund
MXL|maxlinear
MYE|myers,myers industries
MYFW|first western financial
MYGN|myriad genetics
MYI|blackrock muniyield quality fund iii
MYN|blackrock muniyield new york quality fund
MYND|myndai
MYO|myomo
MYPS|playstudios
MYRG|myr,myr group
MYSE|myseumai
MYSZ|my size
MZTI|the marzetti,the marzetti company
NA|nano labs
NAAS|naas technology
NABL|n able
NAC|nuveen california quality municipal income fund
NACB|national capital,national capital bancorp
NAD|nuveen municipal income fund
NAGE|niagen bioscience
NAII|natural alternatives international
NAK|northern dynasty minerals
NAKA|nakamoto
NAMI|jinxin technology holding,jinxin technology holding company
NAMM|namib minerals
NAMS|newamsterdam,newamsterdam pharma,newamsterdam pharma company
NAN|nuveen new york quality municipal income fund
NANO|forge nano,forge nano holdings
NARA|narragansett,narragansett bancorp
NAT|nordic american tankers,nordic american tankers limited
NATL|ncr atleos,ncr atleos corporation
NATR|natures sunshine products
NAUT|nautilus biotechnology
NAVI|navient,navient holdings
NAVN|navan
NAZ|nuveen arizona quality municipal income fund
NB|niocorp developments
NBB|nuveen taxable municipal income fund
NBBK|nb bancorp
NBH|neuberger municipal fund
NBHC|national bank,national bank holdings,national bank holdings corporation
NBIS|nebius,nebius group
NBIX|neurocrine,neurocrine biosciences
NBN|northeast,northeast bank
NBP|novabridge biosciences
NBR|nabors,nabors industries
NBTB|nbt,nbt bancorp
NBTX|nanobiotix
NBXG|neuberger next generation connectivity fund
NC|nacco industries
NCA|nuveen california municipal income fund
NCDL|nuveen churchill direct lending,nuveen churchill direct lending corp
NCEL|newcelx
NCEW|new century logistics bvi,new century logistics bvi limited
NCI|neo concept international group holdings,neo concept international group holdings limited
NCIQ|hashdex nasdaq cme crypto index etf
NCLH|norwegian cruise line holdings
NCMI|national cinemedia
NCNA|nucana
NCNO|ncino
NCO|southern cross acquisition i,southern cross acquisition i corp
NCPL|netcapital
NCRA|nocera
NCT|intercont cayman,intercont cayman limited
NCTY|the9,the9 limited
NCV|virtus convertible and income fund
NCZ|virtus convertible and income fund ii
NDAQ|nasdaq
NDLS|noodles,noodles and company
NDMO|nuveen dynamic municipal opportunities fund
NDRA|endra life sciences
NDSN|nordson,nordson corporation
NE|noble corporation plc a
NEA|nuveen amt free municipal income fund
NECB|northeast community,northeast community bancorp
NEE|nextera energy
NEGG|newegg commerce
NEM|newmont,newmont corporation
NEO|neogenomics
NEOG|neogen,neogen corporation
NEON|neonode
NEOV|neovolta
NEPH|nephros
NERV|minerva neurosciences
NESR|national energy services reunited,national energy services reunited corp
NET|cloudflare
NEU|newmarket,newmarket corp
NEUP|neuphoria therapeutics
NEWP|new pacific metals,new pacific metals corp
NEWT|newtekone
NEXA|nexa,nexa resources
NEXM|nexmetals mining,nexmetals mining corp
NEXN|nexxen,nexxen international
NEXR|nexera technologies
NEXT|nextdecade,nextdecade corporation
NFE|new fortress energy
NFG|national fuel gas,national fuel gas company
NFGC|new found gold,new found gold corp
NFJ|virtus dividend interest and premium strategy fund
NG|novagold,novagold corp
NGEN|nervgen pharma,nervgen pharma corp
NGG|national grid,national grid transco plc national grid
NGL|ngl,ngl energy,ngl energy partners
NGNE|neurogene
NGS|natural gas,natural gas services,natural gas services group
NGVC|natural grocers by vitamin cottage
NGVT|ingevity,ingevity corporation
NHC|national healthcare,national healthcare corporation
NHI|national health investors
NHIV|newhold investment corp iv
NHP|national healthcare properties
NHS|neuberger high yield strategies fund
NHTC|natural health trends,natural health trends corp
NI|nisource
NIC|nicolet bankshares
NICE|nice
NICM|nicola mining
NIE|virtus equity and convertible income fund
NIKI|niki biosolutions
NIM|nuveen select maturities municipal fund
NINE|nine energy service
NIO|nio
NIPG|nip group
NIQ|niq global intelligence
NIU|niu technologies
NIVF|newgenivf group,newgenivf group limited
NIXX|nixxy
NJR|newjersey,newjersey resources,newjersey resources corporation
NKLR|terra innovatum global
NKSH|national bankshares
NKTR|nektar,nektar therapeutics
NKTX|nkarta
NKX|nuveen california amt free quality municipal income fund
NL|nli,nli holdings
NLOP|net lease office properties
NLST|netlist
NLY|annaly capital,annaly capital management
NMAD|nomad power solutions
NMAI|nuveen multi asset income fund
NMAX|newsmax
NMCO|nuveen municipal credit opportunities fund
NMFC|new mountain finance,new mountain finance corporation
NMG|nouveau monde graphite
NMI|nuveen municipal high income fund
NMIH|nmi,nmi holdings
NML|neuberger energy infrastructure and income fund
NMM|navios maritime,navios maritime partners
NMR|nomura,nomura holdings
NMRA|neumora therapeutics
NMRK|newmark,newmark group
NMS|nuveen minnesota quality municipal income fund
NMT|nuveen massachusetts quality municipal income fund
NMTC|neuroone medical technologies,neuroone medical technologies corporation
NMZ|nuveen municipal high income opportunity fund
NN|nextnav
NNDM|nano dimension
NNE|nano nuclear,nano nuclear energy
NNI|nelnet
NNN|nnn,nnn reit
NNNN|anbio biotechnology
NNOX|nano x imaging
NNVC|nanoviricides
NNY|nuveen new york municipal income fund
NOA|north american construction group
NOAH|noah,noah holdings,noah holdings limited
NOC|northrop grumman,northrop grumman corporation
NODK|ni holdings
NOEM|co2 energy transition,co2 energy transition corp
NOG|northern oil and gas
NOK|nokia,nokia corporation
NOMA|nomadar,nomadar corp
NOMD|nomad,nomad foods,nomad foods limited
NORD|nordicus partners,nordicus partners corporation
NOV|nov
NOVT|novanta
NOW|servicenow
NP|neptune insurance,neptune insurance holdings
NPB|northpointe,northpointe bancshares
NPCE|neuropace
NPCT|nuveen credit and impact bond fund
NPK|national presto,national presto industries
NPKI|npk,npk international
NPO|enpro
NPT|texxon holding,texxon holding limited
NPV|nuveen virginia quality municipal income fund
NPWR|net power
NRC|nrc,nrc health
NRDS|nerdwallet
NRDY|nerdy
NREF|nexpoint real estate finance
NRG|nrg,nrg energy
NRGV|energy vault,energy vault holdings
NRIM|northrim,northrim bancorp
NRIX|nurix,nurix therapeutics
NRK|nuveen new york amt free quality municipal income fund
NRO|neuberger real estate securities income fund
NRP|natural resource,natural resource partners
NRSN|neurosense therapeutics
NRT|north european oil royality,north european oil royality trust
NRXP|nrx pharmaceuticals
NRXS|neuraxis
NSC|norfolk southern,norfolk southern corporation
NSIT|insight,insight enterprises
NSLR|neostellar capital,neostellar capital corp
NSP|insperity
NSPR|inspiremd
NSRX|nasus pharma
NSSC|napco security,napco security technologies
NSTR|northstar earth and space enterprises
NSYS|nortech systems
NTAP|netapp
NTB|bank of nt butterfield and son,bank of nt butterfield and son limited
NTCL|netclass technology
NTCT|netscout,netscout systems
NTES|netease
NTGR|netgear
NTH|nth cycle holdings
NTHI|neonc technologies holdings
NTIC|northern technologies international,northern technologies international corporation
NTIP|network 1 technologies
NTLA|intellia,intellia therapeutics
NTNX|nutanix
NTR|nutrien
NTRA|natera
NTRB|nutriband
NTRP|nexttrip
NTRS|northern trust,northern trust corporation
NTSK|netskope
NTST|netstreit,netstreit corp
NTWK|netsol technologies
NU|nu holdings
NUAI|new era energy and digital
NUCL|eagle nuclear energy,eagle nuclear energy corp
NUE|nucor,nucor corporation
NUR|nuran wireless
NUS|nu skin enterprises
NUTX|nutex,nutex health
NUV|nuveen municipal value fund
NUVB|nuvation bio
NUW|nuveen amt free municipal value fund
NUWE|nuwellis
NVA|nova minerals,nova minerals corp
NVAX|novavax
NVCR|novocure,novocure limited
NVCT|nuvectis,nuvectis pharma
NVDA|nvidia,nvidia corporation
NVEC|nve,nve corporation
NVG|nuveen amt free municipal credit income fund
NVGS|navigator gas
NVMI|nova
NVNO|envveno medical,envveno medical corporation
NVO|novo nordisk a s
NVR|nvr
NVRI|enviri,enviri corporation
NVS|novartis
NVST|envista,envista holdings,envista holdings corporation
NVT|nvent electric
NVTS|navitas,navitas semiconductor,navitas semiconductor corporation
NVX|novonix,novonix limited
NWBI|northwest,northwest bancshares
NWCL|newcleo
NWFL|norwood,norwood financial,norwood financial corp
NWG|natwest,natwest group
NWGL|cl workshop group,cl workshop group limited
NWL|newell,newell brands
NWN|northwest natural,northwest natural holding,northwest natural holding company
NWPX|nwpx infrastructure
NWSA|news corporation
NWTG|newton golf,newton golf company
NX|quanex building,quanex building products,quanex building products corporation
NXAT|nexus advanced technologies
NXB|nextboat inc common stcok
NXDR|nextdoor,nextdoor holdings
NXDT|nexpoint diversified real estate,nexpoint diversified real estate trust
NXE|nexgen,nexgen energy
NXG|nxg nextgen infrastructure income fund
NXGL|nexgel
NXH|neighborhood intelligence
NXL|nexalin technology
NXP|nuveen select tax free income portfolio
NXPI|nxp,nxp semiconductors
NXPL|nextplat,nextplat corp
NXRT|nexpoint residential,nexpoint residential trust
NXST|nexstar,nexstar media,nexstar media group
NXT|nextpower
NXTS|nexentis technologies
NXTT|next technology holding
NYAX|nayax
NYC|american strategic investment,american strategic investment co
NYT|new york times company
NYXH|nyxoah
NZF|nuveen municipal credit income fund
O|realty income corporation
OABI|omniab
OBAI|our bond
OBDC|blue owl capital corporation
OBE|obsidian energy
OBIO|orchestra biomed,orchestra biomed holdings
OBMT|opportunity bancorp
OBT|orange county,orange county bancorp
OBTC|osprey bitcoin,osprey bitcoin trust
OBX|obsidian therapeutics
OC|owens corning
OCC|optical cable,optical cable corporation
OCCI|ofs credit,ofs credit company
OCFC|oceanfirst,oceanfirst financial,oceanfirst financial corp
OCG|oriental culture holding
OCGN|ocugen
OCS|oculis,oculis holding
OCSL|oaktree specialty lending,oaktree specialty lending corporation
OCTV|octave intelligence
OCUL|ocular therapeutix
ODC|oil dri corporation of america
ODD|oddity tech
ODFL|old dominion,old dominion freight line
ODTX|odyssey,odyssey therapeutics
ODYS|odysightai
OEC|orion
OESX|orion energy systems
OFAL|ofa group
OFG|ofg,ofg bancorp
OFIX|orthofix medical
OFLX|omega flex
OFRM|once upon a farm,once upon a farm pbc
OFS|ofs capital,ofs capital corporation
OGC|oceanagold,oceanagold corporation
OGE|oge,oge energy,oge energy corp
OGEN|oragenics
OGG|osisko gold,osisko gold group
OGI|organigram global
OGS|one gas
OHI|omega healthcare,omega healthcare investors
OI|o i glass
OIA|invesco municipal income opportunities,invesco municipal income opportunities trust
OIG|orion180 insurance,orion180 insurance group
OII|oceaneering,oceaneering international
OIO|oio,oio group
OIS|oil states,oil states international
OKE|oneok
OKLO|oklo
OKTA|okta
OKUR|onkure therapeutics
OKYO|okyo pharma,okyo pharma limited
OLB|the olb group
OLED|universal display,universal display corporation
OLLI|ollies bargain outlet holdings
OLMA|olema oncology
OLN|olin,olin corporation
OLOX|olenox industries
OLP|one liberty,one liberty properties
OM|outset medical
OMAB|grupo aeroportuario del centro norte,grupo aeroportuario del centro norte sab de cv
OMC|omnicom,omnicom group
OMCL|omnicell
OMDA|omada,omada health
OMER|omeros,omeros corporation
OMF|onemain,onemain holdings
OMSE|oms energy technologies
OMSW|ohmyswift,ohmyswift limited
ON|on semiconductor,on semiconductor corporation
ONB|old national,old national bancorp
ONC|beone medicines
ONCO|onconetix
ONCY|oncolytics biotech
ONDS|ondas
ONEG|oneconstruction group,oneconstruction group limited
ONEN|one nuclear energy
ONEW|onewater marine
ONFO|onfolio holdings
ONIT|onity group
ONL|orion properties
ONMD|onemednet,onemednet corp
ONT|onterris
ONTO|onto innovation
OOMA|ooma
OPAD|offerpad solutions
OPAL|opal fuels
OPBK|op bancorp
OPCH|option care,option care health
OPEN|opendoor technologies
OPFI|oppfi
OPHC|optimumbank holdings
OPHI|optiphi computing
OPI|office properties income,office properties income trust
OPK|opko,opko health
OPLN|openlane
OPNW|openworld
OPP|rivernorth doubleline strategic opportunity fund
OPRA|opera,opera limited
OPRT|oportun,oportun financial,oportun financial corporation
OPRX|optimizerx,optimizerx corporation
OPTH|optimi health,optimi health corp
OPTT|ocean power technologies
OPTU|optimum communications
OPTX|syntec optics holdings
OPXS|optex systems holdings
OPY|oppenheimer,oppenheimer holdings
OR|or royalties
ORA|ormat,ormat technologies
ORBS|eightco holdings
ORC|orchid island,orchid island capital
ORCL|oracle,oracle corporation
ORGO|organogenesis holdings
ORI|old republic,old republic international,old republic international corporation
ORIC|oric,oric pharmaceuticals
ORIO|orion digital,orion digital corp
ORIQ|origin investment corp i
ORKA|oruka,oruka therapeutics
ORKT|orangekloud technology
ORLY|oreilly automotive
ORMP|oramed pharmaceuticals
ORN|orion group holdings inc common
ORRF|orrstown,orrstown financial services
OSBC|old second,old second bancorp
OSCR|oscar,oscar health
OSG|octave specialty group
OSIS|osi,osi systems
OSK|oshkosh,oshkosh corporation
OSPN|onespan
OSS|one stop systems
OSTX|os therapies
OSUR|orasure technologies
OSW|onespaworld,onespaworld holdings,onespaworld holdings limited
OTEX|open text,open text corporation
OTF|blue owl technology finance,blue owl technology finance corp
OTIS|otis,otis worldwide,otis worldwide corporation
OTLK|outlook therapeutics
OTLY|oatly group
OTTR|otter tail,otter tail corporation
OUST|ouster
OUT|outfront,outfront media
OVBC|ohio valley banc,ohio valley banc corp
OVID|ovid,ovid therapeutics
OVLY|oak valley,oak valley bancorp
OVV|ovintiv
OWL|blue owl capital
OWLS|obook holdings
OWLT|owlet
OXBR|oxbridge re holdings,oxbridge re holdings limited
OXLC|oxford lane,oxford lane capital,oxford lane capital corp
OXM|oxford,oxford industries
OXSQ|oxford square capital,oxford square capital corp
OXY|occidental petroleum,occidental petroleum corporation
OZK|bank ozk
P|everpure
PAA|plains all,plains all american pipeline
PAAI|paradiumai
PAAS|pan american,pan american silver,pan american silver corp
PAC|grupo aeroportuario,grupo aeroportuario del pacifico sa b de cv grupo aeroportuario del pacifico sa de cv
PACB|pacific biosciences of california
PACK|ranpak holdings,ranpak holdings corp
PACS|pacs,pacs group
PAG|penske automotive,penske automotive group
PAGP|plains gp,plains gp holdings
PAGS|pagseguro digital
PAHC|phibro animal,phibro animal health,phibro animal health corporation
PAI|western asset investment grade income fund
PAL|proficient auto logistics
PALI|palisade bio
PAM|pampa energia
PAMT|pamt,pamt corp
PANL|pangaea logistics,pangaea logistics solutions
PANW|palo alto networks
PAR|par,par technology,par technology corporation
PARA|parabolic technologies
PARK|park dental partners
PARR|par pacific,par pacific holdings
PASW|ping an biomedical,ping an biomedical co
PATH|uipath
PATK|patrick,patrick industries
PAVM|pavmed
PAVS|paranovus entertainment technology
PAX|patria investments,patria investments limited
PAXS|pimco access income fund
PAY|paymentus,paymentus holdings
PAYC|paycom,paycom software
PAYO|payoneer,payoneer global
PAYP|paypay,paypay corporation
PAYS|paysign
PAYX|paychex
PB|prosperity,prosperity bancshares
PBA|pembina pipeline,pembina pipeline corp
PBAM|private bancorp of america
PBF|pbf,pbf energy
PBFS|pioneer bancorp
PBH|prestige consumer,prestige consumer healthcare
PBHC|pathfinder,pathfinder bancorp
PBI|pitney bowes
PBLS|parabilis medicines
PBM|psyence biomedical
PBR|petroleo brasileiro,petroleo brasileiro sa petrobras
PBT|pbt land and minerals
PBYI|puma biotechnology
PCAR|paccar
PCB|pcb,pcb bancorp
PCF|high income securities fund
PCG|pacific gas,pacific gas and electric,pacific gas and electric co
PCLA|picocela
PCM|pcm fund
PCN|pimco corporate and income strategy fund
PCOR|procore,procore technologies
PCQ|pimco california municipal income fund
PCSA|processa pharmaceuticals
PCT|purecycle,purecycle technologies
PCTY|paylocity,paylocity holding,paylocity holding corporation
PCVX|vaxcyte
PCYO|pure cycle,pure cycle corporation
PD|pagerduty
PDC|perpetualscom
PDCC|pearl diver credit,pearl diver credit company
PDD|pdd,pdd holdings
PDEX|pro dex
PDFS|pdf,pdf solutions
PDI|pimco dynamic income fund
PDLB|ponce,ponce financial,ponce financial group
PDM|piedmont,piedmont realty,piedmont realty trust
PDO|pimco dynamic income opportunities fund
PDS|precision drilling,precision drilling corporation
PDSB|pds biotechnology,pds biotechnology corporation
PDT|john hancock premium dividend fund
PDX|pimco dynamic income strategy fund
PDYN|palladyne ai,palladyne ai corp
PEB|pebblebrook hotel,pebblebrook hotel trust
PEBK|peoples bancorp of north carolina
PEBO|peoples bancorp
PECO|phillips edison,phillips edison and company
PED|pedevco,pedevco corp
PEG|public service enterprise,public service enterprise group
PEGA|pegasystems
PEN|penumbra
PENG|penguin,penguin solutions
PENN|penn,penn entertainment
PEO|adams natural resources fund
PEP|pepsico
PEPG|pepgen
PERI|perion,perion network
PESI|perma fix environmental services
PETS|petmed express
PETZ|tdh holdings
PEW|grabagun digital holdings
PFAI|pinnacle food group,pinnacle food group limited
PFG|principal,principal financial,principal financial group
PFGC|performance food,performance food group,performance food group company
PFIS|peoples financial services,peoples financial services corp
PFL|pimco income strategy fund
PFLT|pennantpark floating rate,pennantpark floating rate capital
PFN|pimco income strategy fund ii
PFS|provident,provident financial services
PFSA|profusa
PFSI|pennymac,pennymac financial services
PFX|phenixfin,phenixfin corporation
PG|procter and,procter and gamble,procter and gamble company
PGC|peapack gladstone,peapack gladstone financial,peapack gladstone financial corporation
PGEN|precigen
PGNY|progyny
PGP|pimco global stocksplus and income fund
PGR|progressive corporation
PGY|pagaya,pagaya technologies
PGZ|principal real estate income fund
PH|parker hannifin,parker hannifin corporation
PHAR|pharming,pharming group
PHAT|phathom,phathom pharmaceuticals
PHG|koninklijke philips,koninklijke philips nv ny
PHI|pldt
PHIN|phinia
PHIO|phio pharmaceuticals,phio pharmaceuticals corp
PHK|pimco high income fund
PHM|pultegroup
PHOE|phoenix asia,phoenix asia holdings,phoenix asia holdings limited
PHOS|first phosphate,first phosphate corp
PHR|phreesia
PHUN|phunware
PHVS|pharvaris
PI|impinj
PICS|pics
PIII|p3 health partners
PIM|franklin master intermediate income,franklin master intermediate income trust
PINE|alpine income property,alpine income property trust
PIPR|piper sandler,piper sandler companies
PJT|pjt,pjt partners
PK|park hotels and resorts
PKBK|parke,parke bancorp
PKE|park aerospace,park aerospace corp
PKG|packaging corporation,packaging corporation of america
PKOH|park ohio,park ohio holdings,park ohio holdings corp
PKX|posco,posco holdings
PL|planet labs,planet labs pbc
PLAB|photronics
PLAG|planet green holdings,planet green holdings corp
PLAY|dave and busters entertainment
PLBC|plumas,plumas bancorp
PLBL|polibeli,polibeli group
PLBY|playboy
PLCI|pelican acquisition ii,pelican acquisition ii corporation
PLD|prologis
PLG|platinum group metals
PLGO|pelagos insurance,pelagos insurance capital,pelagos insurance capital limited
PLMR|palomar,palomar holdings
PLOW|douglas dynamics
PLPC|preformed line,preformed line products,preformed line products company
PLRX|pliant therapeutics
PLRZ|polyrizon
PLSE|pulse,pulse biosciences
PLSM|pulsenmore
PLTK|playtika,playtika holding,playtika holding corp
PLTR|palantir technologies
PLUG|plug power
PLUR|pluri
PLUS|eplus
PLUT|plutus financial group,plutus financial group limited
PLX|protalix biotherapeutics
PLXS|plexus,plexus corp
PLYX|polaryx therapeutics
PM|philip morris international
PMA|pma graphene,pma graphene technology,pma graphene technology group
PMAX|powell max,powell max limited
PMCB|pharmacyte biotech
PMEC|primech holdings
PMI|picard medical
PML|pimco municipal income fund ii
PMM|franklin managed municipal income,franklin managed municipal income trust
PMN|promis neurosciences
PMO|franklin municipal opportunities,franklin municipal opportunities trust
PMT|pennymac mortgage investment,pennymac mortgage investment trust
PMTS|cpi card group
PMVP|pmv pharmaceuticals
PN|pn smart energy,pn smart energy limited
PNBK|patriot national,patriot national bancorp
PNC|pnc,pnc financial,pnc financial services,pnc financial services group
PNFP|pinnacle,pinnacle financial,pinnacle financial partners
PNI|pimco new york municipal income fund ii
PNNT|pennantpark investment,pennantpark investment corporation
PNR|pentair
PNRG|primeenergy,primeenergy resources,primeenergy resources corporation
PNTG|the pennant,the pennant group
PNW|pinnacle west,pinnacle west capital,pinnacle west capital corporation
POAS|phaos technology holdings cayman,phaos technology holdings cayman limited
POCI|precision optics,precision optics corporation
PODC|podcastone
PODD|insulet,insulet corporation
POET|poet,poet technologies
POLA|polar power
POM|pomdoctor,pomdoctor limited
PONO|pono capital four
PONY|pony ai
POOL|pool,pool corporation
POR|portland general electric,portland general electric co
POST|post holdings
POWB|powerbank,powerbank corporation
POWI|power integrations
POWL|powell,powell industries
POWW|outdoor,outdoor holding,outdoor holding company
PPBT|purple biotech
PPC|pilgrims pride,pilgrims pride corporation
PPCB|propanc biopharma
PPG|ppg,ppg industries
PPHC|public policy,public policy holding,public policy holding company
PPIH|perma pipe international holdings
PPL|ppl,ppl corporation
PPSI|pioneer power solutions
PPT|franklin premier income,franklin premier income trust
PPTA|perpetua,perpetua resources,perpetua resources corp
PR|permian,permian resources,permian resources corporation
PRAA|pra,pra group
PRAX|praxis precision,praxis precision medicines
PRCH|porch,porch group
PRCT|procept biorobotics,procept biorobotics corporation
PRDO|perdoceo education,perdoceo education corporation
PRE|prenetics global,prenetics global limited
PRFX|prf technologies
PRG|prog,prog holdings
PRGO|perrigo,perrigo company
PRGS|progress software,progress software corporation
PRHI|presurance holdings
PRI|primerica
PRIM|primoris,primoris services,primoris services corporation
PRK|park national,park national corporation
PRKS|united parks and resorts
PRLB|proto,proto labs
PRLD|prelude,prelude therapeutics
PRM|perimeter,perimeter group
PRMB|primo,primo brands,primo brands corporation
PRME|prime medicine
PROF|profound medical,profound medical corp
PROK|prokidney,prokidney corp
PROP|prairie operating,prairie operating co
PROV|provident financial holdings
PRPL|purple innovation
PRPO|precipio
PRQR|proqr therapeutics
PRSO|peraso
PRSU|pursuit attractions and hospitality
PRTA|prothena,prothena corporation
PRTH|priority,priority technology,priority technology holdings
PRTS|carpartscom
PRU|prudential,prudential financial
PRVA|privia,privia health,privia health group
PRZO|parazero technologies
PS|pershing square
PSBD|palmer square capital bdc
PSEC|prospect,prospect capital,prospect capital corporation
PSFE|paysafe,paysafe limited
PSHG|performance shipping
PSIG|ps international group
PSIX|power solutions,power solutions international
PSMT|pricesmart
PSN|parsons,parsons corporation
PSNY|polestar automotive holding uk
PSO|pearson
PSQL|pasqal,pasqal holding
PSTL|postal,postal realty,postal realty trust
PSUS|pershing square usa
PTC|ptc
PTCT|ptc therapeutics
PTEN|patterson uti,patterson uti energy
PTGX|protagonist,protagonist therapeutics
PTHS|pelthos therapeutics
PTIV|pineapple financial
PTLO|portillos
PTN|palatin technologies
PTON|peloton interactive
PTRN|pattern,pattern group
PTY|pimco corporate and income opportunity fund
PUBM|pubmatic
PUK|prudential public,prudential public limited,prudential public limited company
PULM|pulmatrix
PUMP|propetro,propetro holding,propetro holding corp
PURR|hyperliquid strategies
PUSA|powerus,powerus corporation
PVH|pvh,pvh corp
PVLA|palvella,palvella therapeutics
PW|power reit
PWCM|powercompute
PWP|perella weinberg,perella weinberg partners
PWR|quanta,quanta services
PWRL|powerlaw,powerlaw corp
PXED|phoenix education,phoenix education partners
PXLW|pixelworks
PXS|pyxis tankers
PYPD|polypid
PYPL|paypal holdings
PYT|pplus tr gsc 2 tr ctf fltg rate
PYXS|pyxis oncology
PZG|paramount gold nevada,paramount gold nevada corp
PZZA|papa johns international
Q|qnity electronics
QBTS|d wave quantum
QCLS|q c technologies
QCRH|qcr,qcr holdings
QDEL|quidelortho,quidelortho corporation
QFIN|qfin,qfin holdings
QGEN|qiagen
QH|quhuo,quhuo limited
QLYS|qualys
QMCO|quantum,quantum corporation
QMLS|qumulusai
QNBC|qnb,qnb corp
QNC|quantum emotion,quantum emotion corp
QNME|quanome technologies
QNRX|quoin pharmaceuticals
QNST|quinstreet
QNT|quantinuum
QNTM|quantum biopharma
QQQX|nuveen nasdaq 100 dynamic overwrite fund
QRHC|quest resource holding,quest resource holding corporation
QS|quantumscape,quantumscape corporation
QSI|quantum si
QSPC|quantum space
QSR|restaurant brands,restaurant brands international
QTEX|qtrex quantum
QTI|qt imaging holdings
QTRX|quanterix,quanterix corporation
QTTB|q32 bio
QTWO|q2 holdings
QUAD|quad graphics
QUBT|quantum computing
QUCY|quantum cyber
QUIK|quicklogic,quicklogic corporation
QUIT|achieve life sciences
QURE|uniqure
QVCG|qvc,qvc group
QXL|quantum x labs
QXO|qxo
R|ryder,ryder system
RA|brookfield real assets income fund
RACC|research alliance corporation iii
RACD|research alliance corporation iv
RACV|research alliance corporation v
RADX|radiopharm theranostics,radiopharm theranostics limited
RAIL|freightcar america
RAIN|rain enhancement technologies holdco
RAL|ralliant,ralliant corporation
RAND|rand capital,rand capital corporation
RANI|rani therapeutics holdings
RAPP|rapport,rapport therapeutics
RARE|ultragenyx,ultragenyx pharmaceutical
RAVE|rave restaurant group
RAYA|erayak power solution group
RBA|rb global
RBB|rbb,rbb bancorp
RBBN|ribbon communications
RBC|rbc bearings
RBCAA|republic bancorp
RBKB|rhinebeck,rhinebeck bancorp
RBLX|roblox corporation
RBNE|robin energy
RBRK|rubrik
RC|ready capital,ready capital corporation
RCAT|red cat holdings
RCBC|river city,river city bank
RCEL|avita,avita medical
RCG|renn fund
RCI|rogers communication
RCKT|rocket pharmaceuticals
RCKY|rocky,rocky brands
RCL|royal caribbean cruises
RCMT|rcm technologies
RCON|recon technology
RCS|pimco strategic income fund
RCT|redcloud holdings
RCUS|arcus,arcus biosciences
RDCM|radcom
RDGT|ridgetech
RDHL|redhill biopharma
RDI|reading international
RDN|radian,radian group
RDNT|radnet
RDNW|ridenow group
RDVT|red violet
RDW|redwire,redwire corporation
RDWR|radware
RDY|dr reddys,dr reddys laboratories
RDZN|roadzen
REA|rare earths americas
REAL|the realreal
REAX|real remax,real remax group
REBN|reborn coffee
RECT|rectitude holdings
REED|reeds
REF|reformation
REFI|chicago atlantic real estate finance
REG|regency centers,regency centers corporation
REGN|regeneron,regeneron pharmaceuticals
REI|ring energy
REKR|rekor systems
RELL|richardson electronics
RELX|relx
RELY|remitly,remitly global
RENT|rent the runway
RENX|renx enterprises,renx enterprises corp
REPL|replimune,replimune group
REPX|riley exploration permian
RERE|atrenew
RES|rpc
RETO|reto eco solutions
REVB|revelation biosciences
REX|rex american,rex american resources,rex american resources corporation
REXR|rexford industrial,rexford industrial realty
REYN|reynolds consumer,reynolds consumer products
REZI|resideo,resideo technologies
RF|regions,regions financial,regions financial corporation
RFI|cohen and steers total return realty fund
RFIL|rf industries
RFL|rafael holdings
RFM|rivernorth flexible municipal income fund
RFMZ|rivernorth flexible municipal income fund ii
RGA|reinsurance group,reinsurance group of america
RGC|regencell bioscience,regencell bioscience holdings,regencell bioscience holdings limited
RGCO|rgc resources
RGEN|repligen,repligen corporation
RGLD|royal gold
RGNT|regentis biomaterials
RGNX|regenxbio
RGP|resources connection
RGR|sturm ruger,sturm ruger and company
RGS|regis,regis corporation
RGT|royce global,royce global trust
RGTI|rigetti computing
RHI|robert half
RHLD|resolute holdings management
RHP|ryman hospitality,ryman hospitality properties
RICK|rci hospitality holdings
RIG|transocean
RIGL|rigel,rigel pharmaceuticals
RILY|brc group holdings
RIME|algorhythm holdings
RIO|rio tinto
RIOT|riot platforms
RITM|rithm,rithm capital,rithm capital corp
RITR|reitar logtech holdings,reitar logtech holdings limited
RIV|rivernorth opportunities fund
RIVN|rivian automotive
RJET|republic airways,republic airways holdings
RJF|raymond james,raymond james financial
RKDA|arcadia biosciences
RKLB|rocket lab,rocket lab corporation
RKT|rocket,rocket companies
RKTO|rocket one
RL|ralph lauren corporation
RLAY|relay,relay therapeutics
RLGT|radiant logistics
RLI|rli,rli corp
RLJ|rlj lodging,rlj lodging trust
RLMD|relmada,relmada therapeutics
RLTY|cohen and steers real estate opportunities and income fund
RLX|rlx,rlx technology
RM|regional management,regional management corp
RMBI|richmond mutual,richmond mutual bancorporation
RMBS|rambus
RMCF|rocky mountain chocolate factory
RMCO|royalty management holding,royalty management holding corporation
RMD|resmed
RMI|rivernorth opportunistic municipal income fund
RMIX|suncrete
RML|resolution minerals
RMM|rivernorth managed duration municipal income fund
RMMZ|rivernorth managed duration municipal income fund ii
RMNI|rimini street
RMR|the rmr,the rmr group
RMSG|real messenger,real messenger corporation
RMT|royce micro cap,royce micro cap trust
RMTI|rockwell medical
RMTX|remix therapeutics
RNA|atrium therapeutics
RNAC|cartesian therapeutics
RNAZ|transcode therapeutics
RNG|ringcentral
RNGR|ranger energy services
RNR|renaissancere,renaissancere holdings
RNST|renasant,renasant corporation
RNTX|rein therapeutics
RNTZ|rantizo
RNW|renew,renew energy,renew energy global
RNXT|renovorx
ROAD|construction partners
ROC|rank one computing,rank one computing corporation
ROCK|gibraltar,gibraltar industries
ROG|rogers,rogers corporation
ROIV|roivant sciences
ROK|rockwell automation
ROLR|high roller technologies
ROMA|roma green finance,roma green finance limited
ROOT|root
ROP|roper,roper technologies
ROST|ross stores
RPAY|repay holdings,repay holdings corporation
RPC|ridgepost,ridgepost capital
RPD|rapid7
RPGL|republic power group,republic power group limited
RPM|rpm,rpm international
RPRX|royalty,royalty pharma
RPT|rithm property,rithm property trust
RQI|cohen and steers quality income realty fund
RR|richtech robotics
RRBI|red river,red river bancshares
RRC|range resources,range resources corporation
RRGB|red robin gourmet burgers
RRR|red rock resorts
RRX|regal rexnord,regal rexnord corporation
RS|reliance
RSF|rivernorth capital and income fund
RSG|republic services
RSI|rush street,rush street interactive
RSKD|riskified
RSSS|research solutions
RSVR|reservoir,reservoir media
RTB|rtb digital
RTO|rentokil initial
RTSN|retension pharmaceuticals
RTX|rtx,rtx corporation
RUBI|rubico
RUM|rum,rum group
RUN|sunrun
RUSHA|rush,rush enterprises
RVI|robinhood ventures fund i
RVII|robinhood ventures fund ii
RVLV|revolve,revolve group
RVMD|revolution medicines
RVP|retractable technologies
RVSB|riverview,riverview bancorp
RVSN|rail vision
RVT|royce small cap,royce small cap trust
RVTY|revvity
RWAY|runway growth finance,runway growth finance corp
RWT|redwood,redwood trust
RXO|rxo
RXRX|recursion,recursion pharmaceuticals
RXST|rxsight
RXT|rackspace,rackspace technology
RY|royal bank,royal bank of canada
RYAAY|ryanair,ryanair holdings
RYAM|rayonier advanced materials
RYAN|ryan specialty,ryan specialty holdings
RYDE|ryde group
RYM|rythm
RYN|rayonier,rayonier inc reit
RYOJ|ryojbaba,ryojbaba co
RYTM|rhythm,rhythm pharmaceuticals
RYZ|ryerson,ryerson holding,ryerson holding corporation
RZAI|roze ai
RZLT|rezolute
RZLV|rezolve ai
S|sentinelone
SA|seabridge gold
SABA|saba capital income and opportunities fund ii
SABR|sabre,sabre corporation
SABS|sab biotherapeutics
SACH|sachem capital,sachem capital corp
SAEN|genenta science,genenta science spa
SAFE|safehold
SAFT|safety insurance,safety insurance group
SAGT|sagtec global,sagtec global limited
SAH|sonic automotive
SAIA|saia
SAIC|science applications,science applications international,science applications international corporation
SAIH|saiheat,saiheat limited
SAIL|sailpoint
SAIQ|wisesatspace holdings,wisesatspace holdings corp
SAM|boston beer company
SAMG|silvercrest asset management group
SAN|banco santander
SANA|sana biotechnology
SANG|sangoma technologies,sangoma technologies corporation
SANM|sanmina,sanmina corporation
SAP|sap se
SAR|saratoga investment,saratoga investment corp
SARO|standardaero
SATL|satellogic
SB|safe bulkers
SBAC|sba,sba communications,sba communications corporation
SBC|sbc medical,sbc medical group,sbc medical group holdings
SBCF|seacoast banking corporation of florida
SBET|sharplink
SBFG|sb financial group
SBFM|sunshine biopharma
SBGI|sinclair
SBH|sally beauty,sally beauty holdings
SBI|western asset intermediate muni fund
SBLK|star bulk carriers,star bulk carriers corp
SBMT|silver bow mining,silver bow mining corp
SBR|sabine royalty,sabine royalty trust
SBRA|sabra health care,sabra health care reit
SBS|companhia de,companhia de saneamento basico do estado de sao paulo sabesp
SBSI|southside,southside bancshares
SBSW|sibanye stillwater,sibanye stillwater limited
SBUX|starbucks corporation
SBXE|silverbox corp v
SCAG|scage future
SCAT|southern cross acquisition ii,southern cross acquisition ii corp
SCCO|southern copper,southern copper corporation
SCD|lmp capital and income fund
SCHL|scholastic,scholastic corporation
SCHW|charles schwab corporation
SCI|service corporation,service corporation international
SCL|stepan,stepan company
SCLX|scilex holding,scilex holding company
SCM|stellus capital investment,stellus capital investment corporation
SCNI|scinai immunotherapeutics
SCNX|scienture holdings
SCOR|comscore
SCPQ|social commerce partners,social commerce partners corporation
SCSC|scansource
SCTX|scribe therapeutics
SCWO|374water
SCYX|scynexis
SCZM|santacruz silver mining
SD|sandridge,sandridge energy
SDA|suncar technology group
SDEV|stablecoin development,stablecoin development corporation
SDGR|schrodinger
SDHC|smith douglas homes,smith douglas homes corp
SDHY|pgim short duration high yield opportunities fund
SDOT|sadot group
SDRL|seadrill,seadrill limited
SEAT|vivid seats
SEB|seaboard,seaboard corporation
SECZ|securitize,securitize corp
SEDG|solaredge,solaredge technologies
SEED|origin agritech,origin agritech limited
SEER|seer
SEG|seaport entertainment group
SEGG|sports entertainment gaming global,sports entertainment gaming global corporation
SEI|solaris energy infrastructure
SEIC|sei investments,sei investments company
SELF|global self storage
SENEA|seneca,seneca foods,seneca foods corp
SENS|senseonics,senseonics holdings
SEPN|septerna
SER|serina therapeutics
SERA|sera prognostics
SERV|serve robotics
SES|ses ai,ses ai corporation
SEV|aptera motors,aptera motors corp
SEVN|seven hills realty,seven hills realty trust
SEZL|sezzle
SF|stifel,stifel financial,stifel financial corporation
SFBC|sound financial,sound financial bancorp
SFBS|servisfirst,servisfirst bancshares
SFD|smithfield,smithfield foods
SFHG|samfine creation holdings group,samfine creation holdings group limited
SFIX|stitch fix
SFL|sfl,sfl corporation
SFNC|simmons first national,simmons first national corporation
SFST|southern first,southern first bancshares
SFWL|shengfeng development,shengfeng development limited
SGA|saga communications
SGC|superior group of,superior group of companies
SGHC|super group sghc,super group sghc limited
SGHT|sight sciences
SGI|somnigroup,somnigroup international
SGLD|scorpio gold,scorpio gold corporation
SGLY|compower
SGML|sigma lithium,sigma lithium corporation
SGMT|sagimet,sagimet biosciences
SGP|spyglass,spyglass pharma
SGRX|sangrix
SGRY|surgery partners
SGU|star group
SHAZ|sharonai,sharonai holdings
SHBI|shore,shore bancshares
SHC|sotera,sotera health,sotera health company
SHEN|shenandoah telecommunications,shenandoah telecommunications co
SHG|shinhan,shinhan financial,shinhan financial group,shinhan financial group co
SHIM|shimmick,shimmick corporation
SHIP|seanergy maritime,seanergy maritime holdings,seanergy maritime holdings corp
SHLS|shoals,shoals technologies,shoals technologies group
SHMD|schmid group
SHO|sunstone hotel investors inc sunstone hotel investors
SHOE|shoe station group
SHOO|steven madden
SHOP|shopify
SHOT|rmg ml sports holdings
SHPH|shuttle pharmaceuticals holdings
SHW|sherwin williams company
SI|shoulder innovations
SIBN|si bone
SID|companhia siderurgica nacional
SIDU|sidus space
SIEB|siebert financial,siebert financial corp
SIF|sifco industries
SIFY|sify,sify technologies,sify technologies limited
SIG|signet jewelers,signet jewelers limited
SIGA|siga technologies
SIGI|selective insurance,selective insurance group
SII|sprott
SILC|silicom
SILO|silo pharma
SIM|grupo simec,grupo simec sab de cv
SIMO|silicon motion,silicon motion technology,silicon motion technology corporation
SIND|sinda
SINT|sintx technologies
SION|sionna therapeutics
SIRI|siriusxm holdings
SITE|siteone landscape supply
SITM|sitime,sitime corporation
SJ|scienjoy holding,scienjoy holding corporation
SJM|the jm,the jm smucker,the jm smucker company
SJT|san juan basin royalty,san juan basin royalty trust
SKE|skeena,skeena resources,skeena resources limited
SKHY|sk hynix
SKIL|skillsoft,skillsoft corp
SKIN|skinhealth systems
SKM|sk telecom,sk telecom co
SKT|tanger
SKWD|skyward specialty insurance,skyward specialty insurance group
SKY|champion homes
SKYA|skyai
SKYD|skydance corporation
SKYE|skye bioscience
SKYH|sky harbour,sky harbour group,sky harbour group corporation
SKYQ|sky quarry
SKYW|skywest
SKYX|skyx platforms,skyx platforms corp
SLAB|silicon,silicon laboratories
SLB|slb,slb limited
SLBT|sl science holding,sl science holding limited
SLDB|solid biosciences
SLDE|slide insurance,slide insurance holdings
SLDP|solid power
SLF|sun life,sun life financial
SLG|sl green,sl green realty,sl green realty corp
SLGB|smart logistics global,smart logistics global limited
SLGL|sol gel,sol gel technologies
SLGN|silgan,silgan holdings
SLI|standard lithium
SLM|slm,slm corporation
SLMT|solmate infrastructure public,solmate infrastructure public limited,solmate infrastructure public limited company
SLN|silence,silence therapeutics
SLND|southland holdings
SLNG|stabilis solutions
SLNH|soluna holdings
SLQT|selectquote
SLRC|slr investment,slr investment corp
SLS|sellas life sciences,sellas life sciences group
SLSN|solesence
SLSR|solaris,solaris resources
SLTE|slate medicines
SLVM|sylvamo,sylvamo corporation
SLVO|ubs ag etracs silver shares covered call etns due april 21 2033
SLXN|silexion therapeutics,silexion therapeutics corp
SM|sm energy,sm energy company
SMA|smartstop self storage,smartstop self storage reit
SMBC|southern missouri,southern missouri bancorp
SMBK|smartfinancial
SMC|summit midstream,summit midstream corporation
SMCI|super micro,super micro computer
SMDS|ds smith
SMFG|sumitomo mitsui,sumitomo mitsui financial group inc un
SMG|scotts miracle gro company
SMHI|seacor marine holdings
SMID|smith midland,smith midland corporation
SMJF|smj international holdings
SMMT|summit therapeutics
SMP|standard motor,standard motor products
SMPL|the simply good,the simply good foods,the simply good foods company
SMR|nuscale power,nuscale power corporation
SMRT|smartrent
SMSI|smith micro software
SMTC|semtech,semtech corporation
SMTI|sanara medtech
SMTK|smartkem
SMWB|similarweb
SMX|smx security matters public,smx security matters public limited,smx security matters public limited company
SMXT|solarmax technology
SN|sharkninja
SNA|snap on
SNAL|snail
SNAP|snap
SND|smart sand
SNDA|sonida senior living
SNDK|sandisk corporation
SNDL|sndl
SNDR|schneider national
SNDX|syndax,syndax pharmaceuticals
SNES|senestech
SNEX|stonex,stonex group
SNFCA|security national financial,security national financial corporation
SNGX|soligenix
SNN|smith and,smith and nephew snats
SNOA|sonoma pharmaceuticals
SNOW|snowflake
SNPS|synopsys
SNSC|sunscout holding,sunscout holding limited
SNT|senstar technologies,senstar technologies corporation
SNTG|sentage holdings
SNTI|senti biosciences holdings
SNWV|sanuwave health
SNX|td synnex,td synnex corporation
SOAR|soar ai
SOBO|south bow,south bow corporation
SOC|sable offshore,sable offshore corp
SOFI|sofi,sofi technologies
SOGP|sound group
SOHU|sohucom,sohucom limited
SOLC|canary marinade solana etf
SOLS|solstice advanced,solstice advanced materials
SOLV|solventum,solventum corporation
SON|sonoco,sonoco products,sonoco products company
SONM|dna x
SONY|sony,sony group,sony group corporation
SOPH|sophia genetics
SOR|source capital inc cmn shs of bi
SORA|asiastrategy
SOS|sos,sos limited
SOTK|sono tek,sono tek corporation
SOUN|soundhound ai
SOWG|sow good
SPAI|safe pro group
SPB|spectrum brands,spectrum brands holdings
SPCB|supercom
SPCE|virgin galactic holdings
SPCX|space exploration,space exploration technologies,space exploration technologies corp
SPE|special opportunities fund
SPFI|south plains,south plains financial
SPG|simon property group
SPGI|s and p,s and p global
SPH|suburban propane,suburban propane partners
SPHL|springview holdings
SPHR|sphere entertainment,sphere entertainment co
SPIR|spire global
SPMC|sound point meridian capital
SPNT|siriuspoint
SPOK|spok holdings
SPOT|spotify,spotify technology
SPPL|simpple
SPRB|spruce biosciences
SPRC|scisparc
SPRO|spero therapeutics
SPRU|spruce power holding,spruce power holding corporation
SPRY|ars,ars pharmaceuticals
SPSC|sps commerce
SPT|sprout social
SPTX|seaport therapeutics
SPWH|sportsmans warehouse holdings
SPWR|sunpower
SPXC|spx,spx technologies
SPXX|nuveen s and p 500 dynamic overwrite fund
SQFT|presidio property,presidio property trust
SQM|sociedad quimica,sociedad quimica y minera
SQNS|sequans communications
SR|spire
SRAD|sportradar,sportradar group
SRBK|sr bancorp
SRCE|1st source,1st source corporation
SRE|sempra
SRFM|surf air mobility
SRG|seritage growth properties
SRI|stoneridge
SRL|scully royalty
SRPT|sarepta,sarepta therapeutics
SRRK|scholar rock,scholar rock holding,scholar rock holding corporation
SRTA|strata critical,strata critical medical
SRTM|stratum holdings,stratum holdings corp
SRTS|sensus healthcare
SRV|nxg cushing midstream energy fund
SRXH|srx global
SRZN|surrozen
SSB|southstate,southstate bank,southstate bank corporation
SSBI|summit state bank
SSD|simpson manufacturing,simpson manufacturing company
SSII|ss innovations international
SSL|sasol
SSM|sono group
SSMR|sunshine silver mining and refining,sunshine silver mining and refining company
SSNC|ss and c,ss and c technologies,ss and c technologies holdings
SSP|ew scripps,ew scripps company
SSRM|ssr mining
SSTK|shutterstock
SSYS|stratasys
ST|sensata,sensata technologies,sensata technologies holding
STAA|staar surgical,staar surgical company
STAG|stag industrial
STAK|stak
STBA|s and t,s and t bancorp
STC|stewart information,stewart information services,stewart information services corporation
STDN|standard nuclear
STE|steris
STEP|stepstone,stepstone group
STEW|srh total return fund
STEX|streamex,streamex corp
STFS|star fashion culture holdings,star fashion culture holdings limited
STG|sunlands technology group
STGW|stagwell
STHO|star holdings
STI|solidion technology
STIM|neuronetics
STK|columbia seligman premium technology growth fund
STKE|sol strategies
STKH|steakholder foods
STKS|the one group hospitality
STLD|steel dynamics
STLN|starling oncology
STM|stmicroelectronics
STN|stantec
STNE|stoneco
STNG|scorpio tankers
STOK|stoke,stoke therapeutics
STRA|strategic education
STRL|sterling infrastructure
STRO|sutro biopharma
STRR|star equity holdings
STRT|strattec security,strattec security corporation
STRW|strawberry fields,strawberry fields reit
STRZ|starz,starz entertainment,starz entertainment corp
STT|state street corporation
STTK|shattuck,shattuck labs
STUB|stubhub,stubhub holdings
STVN|stevanato,stevanato group,stevanato group spa
STWD|starwood property trust inc starwood property,starwood property trust inc starwood property trust
STX|seagate technology,seagate technology holdings
STXS|stereotaxis
STZ|constellation brands
SU|suncor,suncor energy
SUGP|su group holdings,su group holdings limited
SUI|sun communities
SUIG|sui group holdings,sui group holdings limited
SUIS|canary staked suis etf
SUJA|suja life
SUNB|sunbelt rentals,sunbelt rentals holdings
SUNE|sunation energy
SUNS|sunrise realty,sunrise realty trust
SUPA|superplanet
SUPN|supernus
SUPV|grupo supervielle
SUPX|superx ai technology,superx ai technology limited
SURG|surgepays
SUZ|suzano
SVC|service properties trust
SVCC|stellar v capital,stellar v capital corp
SVCO|silvaco group
SVIA|silvia
SVM|silvercorp metals
SVRA|savara
SVRE|saverone 2014
SVRN|svrn
SVV|savers value village
SW|smurfit westrock
SWAG|stran,stran and company
SWBI|smith and wesson brands
SWIM|latham,latham group
SWK|stanley black,stanley black and decker
SWKS|skyworks,skyworks solutions
SWMR|swarmer
SWRD|stewards
SWVL|swvl holdings,swvl holdings corp
SWX|southwest gas,southwest gas holdings
SWZ|total return securities fund
SXC|suncoke,suncoke energy
SXI|standex,standex international,standex international corporation
SXT|sensient,sensient technologies,sensient technologies corporation
SXTC|china sxt pharmaceuticals
SXTP|60 degrees pharmaceuticals
SY|so young international
SYBT|stock yards,stock yards bancorp
SYF|synchrony,synchrony financial
SYK|stryker,stryker corporation
SYM|symbotic
SYNA|synaptics
SYNX|silynxcom
SYPR|sypris solutions
SYRE|spyre,spyre therapeutics
SYY|sysco,sysco corporation
TAC|transalta,transalta corporation
TACT|transact technologies
TAK|takeda,takeda pharmaceutical,takeda pharmaceutical company,takeda pharmaceutical company limited
TAL|tal education,tal education group
TALO|talos,talos energy
TANH|tantech holdings
TAOP|taoping
TAOX|tao synergies
TAP|molson coors beverage,molson coors beverage company
TARA|protara therapeutics
TARS|tarsus,tarsus pharmaceuticals
TASK|taskus
TATT|tat,tat technologies
TAYD|taylor devices
TBBB|bbb,bbb foods
TBBK|the bancorp
TBCH|turtle beach,turtle beach corporation
TBCV|thunder bridge capital partners v
TBI|trueblue
TBLA|taboolacom
TBLD|thornburg income builder opportunities,thornburg income builder opportunities trust
TBN|tamboran,tamboran resources,tamboran resources corporation
TC|token cat,token cat limited
TCBK|trico banc
TCBS|texas community bancshares
TCBX|third coast,third coast bancshares
TCI|transcontinental realty investors
TCMD|tactile,tactile systems,tactile systems technology
TCOM|tripcom,tripcom group,tripcom group limited
TCPC|blackrock tcp,blackrock tcp capital,blackrock tcp capital corp
TCRT|alaunos therapeutics
TCRX|tscan therapeutics
TCX|tucows
TD|toronto dominion,toronto dominion bank
TDAY|usa today,usa today co
TDC|teradata,teradata corporation
TDF|templeton dragon fund
TDG|transdigm,transdigm group
TDIC|dreamland,dreamland limited
TDOC|teladoc health
TDOG|21shares dogecoin etf
TDOT|21shares polkadot staking etf
TDS|telephone and data,telephone and data systems
TDTH|trident digital tech holdings
TDUP|thredup
TDW|tidewater
TDY|teledyne,teledyne technologies
TE|t1 energy
TEAM|atlassian corporation
TECK|teck,teck resources
TECX|tectonic therapeutic
TEI|templeton emerging markets income fund
TEL|te connectivity
TELA|tela bio
TELO|telomir pharmaceuticals
TEM|tempus ai
TEN|tsakos energy navigation
TENB|tenable,tenable holdings
TENX|tenax therapeutics
TEO|telecom argentina
TER|teradyne
TEVA|teva pharmaceutical,teva pharmaceutical industries,teva pharmaceutical industries limited
TEX|terex,terex corporation
TFC|truist,truist financial,truist financial corporation
TFII|tfi,tfi international
TFIN|triumph,triumph financial
TFPM|triple flag precious metals,triple flag precious metals corp
TFSL|tfs,tfs financial,tfs financial corporation
TFX|teleflex
TG|tredegar,tredegar corporation
TGB|trekor metals,trekor metals limited
TGE|the generation essentials group
TGEN|tecogen
TGLS|tecnoglass,tecnoglass holdings
TGS|transportadora de gas del sur sa tgs
TGT|target corporation
TGTX|tg therapeutics
TH|target hospitality,target hospitality corp
THC|tenet,tenet healthcare,tenet healthcare corporation
THCH|th international,th international limited
THFF|first financial corporation
THG|hanover insurance,hanover insurance group
THH|tryhard holdings,tryhard holdings limited
THM|international tower hill mines
THO|thor,thor industries
THQ|abrdn healthcare opportunities fund
THRM|gentherm
THRY|thryv holdings
THW|abrdn world healthcare fund
THYP|21shares hyperliquid staking etf
TIC|tic,tic solutions
TIGO|millicom international,millicom international cellular
TIGR|up fintech,up fintech holding
TII|titan mining,titan mining corporation
TIL|instil bio
TILE|interface
TIMB|tim
TIPT|tiptree
TITN|titan machinery
TJX|tjx,tjx companies
TK|teekay,teekay corporation
TKC|turkcell iletisim hizmetleri as
TKLF|tokyo lifestyle,tokyo lifestyle co
TKNO|alpha teknova
TKO|tko,tko group,tko group holdings
TKR|timken,timken company
TLF|tandy leather factory
TLIH|ten league international holdings,ten league international holdings limited
TLK|pt telekomunikasi,pt telekomunikasi indonesia tbk
TLN|talen,talen energy,talen energy corporation
TLNC|talon capital,talon capital corp
TLPH|talphera
TLRY|tilray brands
TLS|telos,telos corporation
TLSA|tiziana life sciences
TLSI|trisalus life sciences
TLWR|talawar tx
TLX|telix,telix pharmaceuticals,telix pharmaceuticals limited
TLYS|tillys
TM|toyota motor,toyota motor corporation
TMC|tmc the metals,tmc the metals company
TMCI|treace medical concepts
TMCR|the metals royalty,the metals royalty company
TMDE|tmd energy,tmd energy limited
TMDX|transmedics,transmedics group
TME|tencent music,tencent music entertainment,tencent music entertainment group
TMO|thermo fisher,thermo fisher scientific
TMP|tompkins,tompkins financial,tompkins financial corporation
TMQ|trilogy metals
TMS|teamshares
TMUS|t mobile us
TNC|tennant,tennant company
TNDM|tandem diabetes care
TNET|trinet,trinet group
TNGX|tango,tango therapeutics
TNK|teekay tankers
TNL|travel leisure,travel leisure co
TNMG|tnl mediagene
TNON|tenon medical
TNXP|tonix pharmaceuticals holding,tonix pharmaceuticals holding corp
TNYA|tenaya therapeutics
TOMZ|tomi environmental solutions
TONT|graf global,graf global corp
TONX|ton strategy,ton strategy company
TOON|kartoon studios
TOP|top financial,top financial group,top financial group limited
TOPP|toppoint holdings
TOPS|top ships
TORO|toro corp
TOUR|tuniu,tuniu corporation
TOVX|theriva biologics
TOWN|townebank
TOYO|toyo,toyo co
TP|ticketplus
TPB|turning point,turning point brands
TPC|tutor perini,tutor perini corporation
TPCS|techprecision,techprecision corporation
TPET|trio petroleum,trio petroleum corp
TPG|tpg
TPL|texas pacific,texas pacific land,texas pacific land corporation
TPR|tapestry
TPST|tempest therapeutics
TPVG|triplepoint venture growth bdc,triplepoint venture growth bdc corp
TR|tootsie roll,tootsie roll industries
TRAK|repositrak
TRAW|traws pharma
TRAX|first tracks,first tracks biotherapeutics
TRBG|turbogen
TRC|tejon ranch,tejon ranch co
TRDA|entrada therapeutics
TREE|lendingtree
TREO|tactical resources,tactical resources corp
TREX|trex company
TRGP|targa,targa resources
TRGS|trg latin america acquisitions,trg latin america acquisitions corp
TRI|thomson reuters,thomson reuters corporation
TRIB|trinity biotech
TRIN|trinity capital
TRLN|treeline,treeline biosciences
TRLV|trulieve cannabis,trulieve cannabis corp
TRMB|trimble
TRMD|torm
TRMK|trustmark,trustmark corporation
TRN|trinity industries
TRNO|terreno,terreno realty,terreno realty corporation
TRNR|interactive strength
TRNS|transcat
TRON|tron
TROW|t rowe,t rowe price,t rowe price group
TROX|tronox holdings
TRP|tc energy,tc energy corporation
TRS|trimas,trimas corporation
TRSG|tungray technologies
TRST|trustco bank corp ny
TRT|trio tech international
TRTX|tpg re finance,tpg re finance trust
TRUG|trugolf holdings
TRUP|trupanion
TRV|the travelers,the travelers companies
TRVG|trivago
TRVI|trevi,trevi therapeutics
TRX|trx gold,trx gold corporation
TRXB|trex bio
TS|tenaris
TSAT|telesat,telesat corporation
TSBK|timberland bancorp
TSEM|tower,tower semiconductor
TSGB|treasure global
TSHA|taysha gene therapies
TSI|tcw strategic income fund
TSLA|tesla
TSLX|sixth street specialty lending
TSM|taiwan semiconductor,taiwan semiconductor manufacturing,taiwan semiconductor manufacturing company
TSN|tyson foods
TSQ|townsquare media
TSSI|tss
TSUI|21shares sui staking etf
TT|trane technologies
TTAM|titan america
TTAN|servicetitan
TTC|toro company
TTD|the trade desk
TTE|totalenergies,totalenergies se
TTEC|ttec holdings
TTEK|tetra tech
TTGT|techtarget
TTI|tetra,tetra technologies
TTMI|ttm,ttm technologies
TTRX|turn therapeutics
TTWO|take two,take two interactive,take two interactive software
TU|telus,telus corporation
TULP|bloomia holdings
TURB|turbo energy
TUSK|mammoth energy services
TUYA|tuya
TV|grupo televisa sab
TVE|tennessee valley authority
TVGN|tevogen
TVRD|tvardi therapeutics
TVTX|travere,travere therapeutics
TW|tradeweb markets
TWAV|taoweave
TWFG|twfg
TWG|top wealth group holding,top wealth group holding limited
TWI|titan international
TWIN|twin disc
TWLO|twilio
TWLV|twelve seas investment company iii
TWN|taiwan fund
TWST|twist bioscience,twist bioscience corporation
TX|ternium sa ternium
TXG|10x genomics
TXMD|therapeuticsmd
TXN|texas instruments
TXNM|txnm,txnm energy
TXO|txo,txo partners
TXR|torex,torex resources
TXT|textron
TY|tri continental,tri continental corporation
TYG|tortoise energy infrastructure,tortoise energy infrastructure corporation
TYGO|tigo energy
TYL|tyler,tyler technologies
TYRA|tyra,tyra biosciences
TZOO|travelzoo
U|unity software
UAL|united airlines holdings
UAMY|united states antimony,united states antimony corporation
UAN|cvr partners
UAVS|ageagle aerial systems
UBCP|united bancorp
UBER|uber technologies
UBS|ubs group,ubs group ag registered
UBSI|united bankshares
UCAR|u power,u power limited
UCB|united community banks
UCL|ucloudlink group
UCTT|ultra clean,ultra clean holdings
UDR|udr
UE|urban edge,urban edge properties
UEC|uranium,uranium energy,uranium energy corp
UEIC|universal electronics
UFCS|united fire,united fire group
UFG|uni fuels holdings,uni fuels holdings limited
UFI|unifi
UFPI|ufp industries
UFPT|ufp technologies
UG|united guardian
UGI|ugi,ugi corporation
UGP|ultrapar participacoes
UHAL|u haul holding,u haul holding company
UHAL.B|u haul holding company series n non
UHS|universal health,universal health services
UHT|universal health realty income,universal health realty income trust
UI|ubiquiti
UIS|unisys corporation new
UK|ucommune international
UL|unilever
ULBI|ultralife,ultralife corporation
ULCC|frontier,frontier group,frontier group holdings
ULH|universal logistics,universal logistics holdings
ULS|ul solutions
UMAC|unusual machines
UMBF|umb,umb financial,umb financial corporation
UMC|united microelectronics,united microelectronics corporation
UMH|umh,umh properties
UNB|union bankshares
UNCY|unicycive therapeutics
UNF|unifirst,unifirst corporation
UNFI|united natural,united natural foods
UNH|unitedhealth,unitedhealth group
UNIT|uniti,uniti group
UNM|unum,unum group
UNP|union pacific,union pacific corporation
UNTY|unity,unity bancorp
UONE|urban one
UONEK|urban one inc class d
UP|wheels up experience
UPB|upstream bio
UPBD|upbound,upbound group
UPC|universe pharmaceuticals
UPLD|upland software
UPS|united parcel,united parcel service
UPST|upstart,upstart holdings
UPWK|upwork
UPXI|upexi
URG|ur energy
URGN|urogen,urogen pharma
UROY|uranium royalty,uranium royalty corp
USA|liberty all star equity fund
USAR|usa rare earth
USAS|americas gold and silver,americas gold and silver corporation
USAU|us gold,us gold corp
USB|us bancorp
USBC|usbc
USCB|uscb,uscb financial,uscb financial holdings
USDE|stablecoinx
USEA|united maritime,united maritime corporation
USFD|us foods,us foods holding,us foods holding corp
USGO|us goldmining
USIO|usio
USLM|united states lime and minerals
USNA|usana health sciences
USOI|ubs ag etracs crude oil shares covered call etns due april 24 2037
USPH|us physical therapy
UTF|cohen and steers infrastructure fund
UTG|reaves utility income fund
UTHR|united therapeutics,united therapeutics corporation
UTI|universal technical institute
UTL|unitil,unitil corporation
UTMD|utah medical products
UTSI|utstarcom holdings,utstarcom holdings corp
UUUU|energy fuels
UVE|universal insurance,universal insurance holdings
UVSP|univest,univest financial,univest financial corporation
UVV|universal,universal corporation
UWMC|uwm,uwm holdings,uwm holdings corporation
UXIN|uxin,uxin limited
UZX|linkage global
V|visa
VABK|virginia national bankshares,virginia national bankshares corporation
VAC|marriott vacations,marriott vacations worldwide,marriott vacations worldwide corporation
VAI|valor energy
VALE|vale
VALN|valneva,valneva se
VALU|value line
VANI|vivani medical
VATE|innovate,innovate corp
VAVX|vaneck avalanche etf
VBF|invesco bond fund
VBIO|valion bio
VBNB|vaneck bnb etf
VC|visteon,visteon corporation
VCEL|vericel,vericel corporation
VCIG|vci global,vci global limited
VCRE|vicore,vicore pharma,vicore pharma holding
VCTR|victory capital,victory capital holdings
VCV|invesco california value municipal income,invesco california value municipal income trust
VCX|fundrise innovation fund
VCYT|veracyte
VECO|veeco instruments
VEEA|veea
VEEE|twin vee powercats,twin vee powercats co
VEEV|veeva,veeva systems
VEL|velocity,velocity financial
VELO|velo3d
VENU|venu holding,venu holding corporation
VEON|veon
VERA|vera,vera therapeutics
VERI|veritone
VERU|veru
VERX|vertex
VESI|vesicor therapeutics holdings
VET|vermilion energy inc common
VFF|village farms international
VFS|vinfast auto
VG|venture,venture global
VGAS|verde clean fuels
VGI|virtus global multi sector income fund
VGM|invesco trust for investment grade municipals
VGNT|versigent
VGZ|vista gold,vista gold corp
VHC|virnetx holding,virnetx holding corp
VHCP|vine hill capital investment corp ii
VHI|valhi
VHUB|venhub global
VIA|via transportation
VIAV|viavi,viavi solutions
VICI|vici properties
VICR|vicor,vicor corporation
VIDA|vida global
VIK|viking,viking holdings
VINP|vinci compass investments
VIOT|viomi technology,viomi technology co
VIP|vulcan infrastructure and power
VIPS|vipshop,vipshop holdings,vipshop holdings limited
VIR|vir biotechnology
VIRC|virco manufacturing,virco manufacturing corporation
VIRT|virtu,virtu financial
VISN|vistance,vistance networks
VIST|vista,vista energy,vista energy sab de cv
VIV|telefonica brasil
VIVK|vivakor
VIVO|vivopower
VIVS|vivosim labs
VJET|flyte aviation
VKI|invesco advantage municipal income trust ii
VKQ|invesco municipal,invesco municipal trust
VKTX|viking therapeutics
VLGEA|village super market
VLN|valens semiconductor
VLO|valero,valero energy,valero energy corporation
VLRS|controladora vuela compania de aviacion,controladora vuela compania de aviacion sab de cv
VLT|invesco high income trust ii
VLTO|veralto,veralto corp
VLY|valley national,valley national bancorp
VMAR|vision marine technologies
VMC|vulcan materials,vulcan materials company
VMD|viemed,viemed healthcare
VMET|versamet royalties,versamet royalties corporation
VMI|valmont,valmont industries
VMO|invesco municipal opportunity,invesco municipal opportunity trust
VMRK|vivmark residential
VNCE|vince holding,vince holding corp
VNDA|vanda,vanda pharmaceuticals
VNET|vnet,vnet group
VNO|vornado,vornado realty,vornado realty trust
VNOM|viper,viper energy
VNRX|volitionrx,volitionrx limited
VNT|vontier,vontier corporation
VNTG|vantage,vantage corp
VOD|vodafone,vodafone group
VOGX|vogenx
VOR|vor,vor biopharma
VOXR|vox royalty,vox royalty corp
VOYA|voya,voya financial
VOYG|voyager,voyager technologies
VPG|vishay precision,vishay precision group
VPV|invesco pennsylvania value municipal income,invesco pennsylvania value municipal income trust
VRA|vera bradley
VRAX|virax biolabs group,virax biolabs group limited
VRCA|verrica pharmaceuticals
VRDN|viridian,viridian therapeutics
VREX|varex imaging,varex imaging corporation
VRM|vroom
VRNS|varonis,varonis systems
VRRM|verra mobility,verra mobility corporation
VRSA|versa,versa bancorp
VRSK|verisk analytics
VRSN|verisign
VRT|vertiv,vertiv holdings
VRTS|virtus investment,virtus investment partners
VRTX|vertex pharmaceuticals
VRXA|veraxa biotech
VS|versus systems
VSA|visionsys ai
VSAT|viasat
VSEC|vse,vse corporation
VSH|vishay intertechnology
VSNT|versant,versant media,versant media group
VSOL|vaneck solana etf
VST|vistra,vistra corp
VSTM|verastem
VSTS|vestis,vestis corporation
VSXY|victorias secret and co
VTEX|vtex
VTGN|vistagen therapeutics
VTIX|virtuix holdings
VTMX|corporacion inmobiliaria vesta,corporacion inmobiliaria vesta sab de cv
VTN|invesco trust for investment grade new york municipals
VTOL|bristow,bristow group
VTR|ventas
VTRS|viatris
VTS|vitesse,vitesse energy
VTSI|virtra
VTVT|vtv therapeutics
VUZI|vuzix,vuzix corporation
VVR|invesco senior income,invesco senior income trust
VVV|valvoline
VVVV|vvardis,vvardis holding
VVX|v2x
VWAV|visionwave holdings
VYGR|voyager therapeutics
VYLR|vylor
VYX|ncr voyix,ncr voyix corporation
VZ|verizon,verizon communications
VZLA|vizsla silver,vizsla silver corp
WAB|westinghouse air,westinghouse air brake,westinghouse air brake technologies,westinghouse air brake technologies corporation
WABC|westamerica,westamerica bancorporation
WAFD|wafd
WAFU|wah fu education and technology group
WAL|western alliance,western alliance bancorporation
WASH|washington trust,washington trust bancorp
WAT|waters,waters corporation
WATR|air water ventures,air water ventures limited
WATT|energous,energous corporation
WAVE|eco wave power global
WAY|waystar,waystar holding,waystar holding corp
WB|weibo,weibo corporation
WBI|waterbridge infrastructure
WBTN|webtoon,webtoon entertainment
WBUY|webuy global
WBX|wallbox
WCC|wesco,wesco international
WCCB|west coast community,west coast community bancorp
WCN|waste connections
WCT|wellchange holdings,wellchange holdings company,wellchange holdings company limited
WD|walker and dunlop
WDAY|workday
WDC|western digital corporation
WDFC|wd 40,wd 40 company
WDH|waterdrop
WDI|western asset diversified income fund
WDS|woodside,woodside energy,woodside energy group,woodside energy group limited
WEA|western asset bond fund share of
WEC|wec,wec energy,wec energy group
WEN|wendys company
WENC|west enclave merger,west enclave merger corp
WERN|werner,werner enterprises
WES|western midstream,western midstream partners
WEST|westrock coffee,westrock coffee company
WETH|wetouch technology
WETO|wetour robotics,wetour robotics limited
WEX|wex
WEYS|weyco,weyco group
WF|woori,woori financial,woori financial group
WFC|wells fargo,wells fargo and company
WFCF|where food comes from
WFF|wf holding,wf holding limited
WFG|west fraser timber,west fraser timber co
WFRD|weatherford,weatherford international,weatherford international corp
WGO|winnebago industries
WGS|genedx,genedx holdings,genedx holdings corp
WH|wyndham hotels and resorts
WHD|cactus
WHF|whitehorse finance
WHG|westwood holdings group
WHK|whitehawk minerals,whitehawk minerals corp
WHLR|wheeler real estate investment,wheeler real estate investment trust
WHR|whirlpool corporation
WHWK|whitehawk therapeutics
WIA|western asset inflation linked income fund
WIMI|wimi hologram cloud
WINA|winmark,winmark corporation
WIT|wipro,wipro limited
WIW|western asset inflation linked opportunities and income fund
WIX|wixcom
WK|workiva
WKC|world kinect,world kinect corporation
WKHS|workhorse group
WKSP|worksport
WLCO|wilco 63,wilco 63 corporation
WLDN|willdan,willdan group
WLDS|wearable devices
WLFC|willis lease finance,willis lease finance corporation
WLK|westlake,westlake corporation
WLKP|westlake chemical,westlake chemical partners
WLTH|wealthfront,wealthfront corporation
WLY|john wiley and sons
WMB|williams companies
WMG|warner music group,warner music group corp
WMK|weis markets
WMS|advanced drainage,advanced drainage systems
WNC|wabash national,wabash national corporation
WNEB|western new england,western new england bancorp
WNW|meiwu technology,meiwu technology company,meiwu technology company limited
WOK|work medical technology group
WOLF|wolfspeed
WOOF|petco health and wellness,petco health and wellness company
WOR|worthington,worthington enterprises
WORX|scworx,scworx corp
WPC|w p,w p carey,w p carey inc reit
WPM|wheaton precious,wheaton precious metals,wheaton precious metals corp
WPP|wpp
WQEY|wiseqey,wiseqey corp
WRAP|wrap technologies
WRB|wr berkley,wr berkley corporation
WRD|weride
WRLD|world acceptance,world acceptance corporation
WRN|western copper and gold,western copper and gold corporation
WS|worthington steel
WSBC|wesbanco
WSBF|waterstone financial
WSBK|winchester,winchester bancorp
WSC|willscot,willscot holdings,willscot holdings corporation
WSE|wise,wise group
WSFS|wsfs,wsfs financial,wsfs financial corporation
WSHP|weshop holdings,weshop holdings limited
WSO|watsco
WST|west pharmaceutical,west pharmaceutical services
WT|wisdomtree
WTBA|west bancorporation
WTF|waton financial,waton financial limited
WTFC|wintrust,wintrust financial,wintrust financial corporation
WTI|w and t offshore
WTM|white mountains insurance,white mountains insurance group
WTRG|essential utilities
WTS|watts water,watts water technologies
WTTR|select water,select water solutions
WTW|willis towers,willis towers watson public,willis towers watson public limited,willis towers watson public limited company
WU|western union company
WULF|terawulf
WVE|wave life sciences
WVVI|willamette valley vineyards
WW|ww international
WWB|windward bio,windward bio group
WWD|woodward
WWR|westwater resources
WWW|wolverine world wide
WXM|wf international,wf international limited
WY|weyerhaeuser,weyerhaeuser company
WYFI|whitefiber
WYHG|wing yip food holdings group,wing yip food holdings group limited
WYNN|wynn resorts,wynn resorts limited
WYY|widepoint,widepoint corporation
XAIR|beyond air
XBIO|xenetic biosciences
XBIT|xbiotech
XBP|xbp global holdings
XCH|xchg,xchg limited
XCUR|exicure
XE|x energy
XEL|xcel,xcel energy
XELB|xcel brands
XENE|xenon,xenon pharmaceuticals
XERS|xeris,xeris biopharma,xeris biopharma holdings
XFLH|xflh capital,xflh capital corporation
XFLT|xai floating rate and alternative income,xai floating rate and alternative income trust
XFOR|x4 pharmaceuticals
XGN|exagen
XGPU|reliance global group
XHG|xchange tecinc
XHLD|ten holdings
XHR|xenia hotels and resorts
XIFR|xplr infrastructure
XIII|churchill capital corp xiii
XLAB|exascale labs holdings
XLO|xilio therapeutics
XMAX|xmax
XMTR|xometry
XNCR|xencor
XNDU|xanadu quantum,xanadu quantum technologies,xanadu quantum technologies limited
XNET|xunlei,xunlei limited
XOM|exxonmobil holdings,exxonmobil holdings corporation
XOS|xos
XPEL|xpel
XPER|xperi
XPEV|xpeng
XPL|solitario resources,solitario resources corp
XPO|xpo
XPOF|xponential fitness
XPON|expion energy
XPRO|expro
XRAY|dentsply sirona
XRN|chiron real estate
XRPC|canary xrp etf
XRPN|evernorth holdings
XRTX|xortx therapeutics
XRX|xerox holdings,xerox holdings corporation
XSLL|xsolla spac 1
XTER|xterax corporation ii
XTIA|xti aerospace
XTLB|xtl biopharmaceuticals
XTND|xtend ai robotics
XTNT|xtant medical holdings
XWEL|xwell
XXI|twenty one,twenty one capital
XXII|22nd century group
XYF|x financial
XYL|xylem
XYZ|block
XZO|exzeo,exzeo group
YAAS|youxin technology
YALA|yalla,yalla group,yalla group limited
YARW|yarrow bioscience
YB|yuanbao
YCBD|cbdmd
YDDL|one and one green technologies
YDES|yd bio,yd bio limited
YDKG|yueda digital holding
YETI|yeti holdings
YEXT|yext
YFOR|yyforce
YHC|lqr house
YHGJ|yunhong green cti
YIBO|planet image international,planet image international limited
YICC|yorkville international capital,yorkville international capital corp
YJ|yunji
YMAT|j star holding,j star holding co
YMM|full truck alliance,full truck alliance co
YMT|yimutian
YORW|york water,york water company
YOU|clear secure
YOUL|youlife group
YPF|ypf sociedad,ypf sociedad anonima
YQ|17 education and technology group
YRD|yiren digital
YSAG|texas precious metals trust yall street physical silver etf
YSAU|texas precious metals trust yall street physical gold etf
YSG|yatsen holding,yatsen holding limited
YSS|york space,york space systems
YSWY|yesway
YSXT|ysx tech,ysx tech co
YTRA|yatra online
YUM|yum,yum brands
YUMC|yum china,yum china holdings
YXT|yxtcom group holding,yxtcom group holding limited
YYAI|airwa
ZBAO|zhibao technology
ZBH|zimmer biomet,zimmer biomet holdings
ZBIO|zenas,zenas biopharma
ZBRA|zebra,zebra technologies,zebra technologies corporation
ZCMD|zhongchao
ZD|ziff davis
ZDAI|directbooking technology,directbooking technology co
ZDGE|zedge
ZENA|zenatech
ZEO|zeo energy,zeo energy corporation
ZEPP|zepp health,zepp health corporation
ZETA|zeta,zeta global,zeta global holdings,zeta global holdings corp
ZG|zillow group
ZGN|ermenegildo zegna
ZH|zhihu
ZIM|zim integrated shipping,zim integrated shipping services
ZION|zions bancorporation na
ZIP|ziprecruiter
ZJK|zjk industrial,zjk industrial co
ZJYL|jin,jin medical,jin medical international
ZKH|zkh,zkh group,zkh group limited
ZKIN|zk international group,zk international group co
ZLAB|zai lab,zai lab limited
ZM|zoom,zoom communications
ZNB|zeta network group
ZNTL|zentalis pharmaceuticals
ZOAR|zoar,zoar limited
ZONE|zone frontier
ZOOZ|zooz strategy
ZS|zscaler
ZSQR|z squared
ZSTK|zerostack,zerostack corp
ZTG|zenta group,zenta group company,zenta group company limited
ZTO|zto express,zto express cayman
ZTR|virtus total return fund
ZTS|zoetis
ZUMZ|zumiez
ZURA|zura bio,zura bio limited
ZVIA|zevia,zevia pbc
ZVRA|zevra,zevra therapeutics
ZWS|zurn elkay water,zurn elkay water solutions,zurn elkay water solutions corporation
ZYBT|zhengye biotechnology holding,zhengye biotechnology holding limited
ZYME|zymeworks
ZYMX|jbdi holdings,jbdi holdings limited
ZYN|ptl
"""
FUNDS = """
AAA|alternative access first priority clo bond
AAAA|amplius aggressive asset allocation
AAAB|corgi aaa a intermediate corporate bond,corgi ftse aaa a intermediate corporate bond
AAAC|columbia aaa clo
AAAD|pgim aaa clo aggregate duration
AAAP|pacer barings clo market flex
AAAU|goldman sachs physical gold
AADR|advisorshares dorsey wright adr
AAEQ|alpha architect equity 2,alpha architect us equity 2
AAIB|direxion aapl defined income boost
AALG|leverage 2x long aal daily
AAOG|leverage 2x long aaoi daily
AAOX|tradr 2x long aaoi daily
AAOZ|tradr 2x short aaoi daily
AAPB|graniteshares 2x long aapl daily
AAPD|direxion daily aapl bear 1x
AAPE|leverage 2x long aapl daily
AAPR|innovator equity defined protection 2 yr to april 2028
AAPU|direxion daily aapl bull 2x
AAPW|roundhill aapl weeklypay
AAPX|t rex 2x long apple daily target
AAPY|kurv yield premium strategy apple
AAUA|alpha architect equity 3,alpha architect us equity 3
AAUB|alpha architect equity 4,alpha architect us equity 4
AAUD|alpha architect equity 5,alpha architect us equity 5
AAUS|alpha architect equity,alpha architect us equity
AAVM|alpha architect global factor equity
AAXJ|ishares all country asia ex japan,ishares msci all country asia ex japan
ABCS|alpha blue capital small mid cap dynamic,alpha blue capital us small mid cap dynamic
ABEQ|absolute select value
ABFL|abacus fcf leaders
ABI|victoryshares pioneer asset based income
ABIG|argent large cap
ABLD|abacus fcf real assets leaders
ABLG|abacus fcf international leaders
ABLS|abacus fcf small cap leaders
ABND|american century core plus income,american century plus income
ABOT|abacus fcf innovation leaders
ABUF|aptus laddered buffer
ABXB|abacus flexible bond leaders
ACBE|pacer metaurus enhanced core income autocallable,pacer metaurus enhanced income autocallable
ACBH|pacer metaurus high income autocallable
ACEI|innovator equity autocallable income strategy
ACEM|american century emerging markets insights
ACEP|ars core equity,ars equity
ACES|alps clean energy
ACGO|hartford alpha capture growth
ACGR|american century large cap growth
ACHP|global x asia semiconductor
ACHX|corgi achr 2x daily
ACIG|hartford alpha capture international growth
ACII|innovator autocallable income strategy,innovator index autocallable income strategy
ACIN|hartford alpha capture international equity
ACIO|aptus collared investment opportunity
ACIV|hartford alpha capture international value
ACJL|buffered bulldog by cj lawrence a division of apollon
ACKY|vistashares target 15 acktivist distribution
ACLC|american century large cap equity
ACLO|tcw aaa clo
ACLZ|corgi acls 2x daily
ACMG|american century mid cap growth insights
ACMM|corgi acmr 2x daily
ACOM|harbor active commodity
ACOR|allspring large cap,allspring large cap core
ACQQ|proshares nasdaq 100 autocallable income
ACRT|proshares russell 2000 autocallable income
ACSG|american century small cap growth insights
ACSI|american customer satisfaction
ACSM|hartford alpha capture smid cap
ACSP|proshares s and p 500 autocallable income
ACSV|american century small cap value insights
ACTS|fis tactical equity
ACVF|american conservative values
ACVT|advent convertible bond
ACVU|hartford alpha capture value
ACWI|ishares acwi,ishares msci acwi
ACWV|ishares global min vol factor,ishares msci global min vol factor
ACWX|ishares acwi ex,ishares msci acwi ex us
ACYB|ft vest laddered autocallable buffer and resilient income
ACYN|ft vest laddered autocallable barrier and income
ACYQ|ft vest autocallable barrier and high income
ACYS|ft vest laddered autocallable barrier and resilient income
ADBG|leverage 2x long adbe daily
ADBU|direxion daily adbe bull 2x
ADIU|leverage 2x long adi daily
ADIV|guinness atkinson asia pacific dividend builder
ADME|aptus drawdown managed equity
ADPV|adaptiv select
ADVE|matthews asia dividend active
AECO|wedbush analog economy
AEHG|leverage 2x long aehr daily
AEMC|harbor alphaedge mid cap,harbor alphaedge mid cap core
AEMG|harbor alphaedge mid cap growth
AEMV|harbor alphaedge mid cap value
AESB|harbor alphaedge small cap,harbor alphaedge small cap core
AESG|harbor alphaedge small cap growth
AESL|harbor alphaedge small cap value
AESR|anfield equity sector rotation,anfield us equity sector rotation
AFDM|first trust active factor international
AFEM|first trust active factor emerging markets
AFGR|first trust multi manager large growth
AFIF|anfield universal fixed income
AFIX|allspring broad market bond,allspring broad market core bond
AFK|vaneck africa,vaneck africa index
AFLG|first trust active factor large cap
AFLR|aligned pathway flourishing
AFMC|first trust active factor mid cap
AFOS|ars focused opportunity strategy
AFSC|abrdn focused small cap active,abrdn focused us small cap active
AFSM|first trust active factor small cap
AGEM|abrdn emerging markets dividend active
AGG|ishares aggregate bond,ishares core us aggregate bond
AGGA|ea astoria beacon dynamic core us fixed income,ea astoria beacon dynamic fixed income
AGGB|corgi aggregate bond,corgi ftse us aggregate bond
AGGH|simplify aggregate bond
AGGM|ishares 1 10 year aggregate bond,ishares 1 10 year us aggregate bond
AGGS|harbor disciplined bond
AGGY|wisdomtree yield enhanced aggregate bond,wisdomtree yield enhanced us aggregate bond
AGII|rex ai growth and income
AGIQ|sofi agentic ai
AGIX|kraneshares public private ai and technology
AGMI|themes silver miners
AGNG|global x aging population
AGOX|adaptive alpha opportunities
AGQ|proshares ultra silver
AGQI|first trust active global quality income
AGRW|allspring lt large growth
AGZ|ishares agency bond
AGZD|wisdomtree interest rate hedged aggregate bond,wisdomtree interest rate hedged us aggregate bond
AHBM|amplify top 10 asia memory
AHD|graniteshares autocallable hood
AHIC|allspring short term high income
AHLT|ahl trend
AHYB|american century select high yield
AHYM|allspring high yield municipal bond
AIA|ishares asia 50
AIBD|direxion daily ai and big data bear 2x
AIBE|finq core us large cap ai managed equity,finq large cap ai managed equity
AIBF|ishares future ai beneficiaries
AIBN|defiance ai infrastructure bond
AIBU|direxion daily ai and big data bull 2x
AICH|china ai
AIED|defiance llm catalyst momentum
AIEQ|amplify ai powered equity
AIFD|tcw artificial intelligence
AIFR|defiance global foundries
AIHY|defiance ai hyperscale leaders
AIL|graniteshares 2x long anthropic daily
AIMG|defiance ai magnificent 10
AIMS|acuitas small cap active
AINF|defiance inference ai chip
AINP|allspring income plus
AINT|finq dollar neutral large cap ai managed equity,finq dollar neutral us large cap ai managed equity
AIOO|allianzim equity buffer100 protection,allianzim us equity buffer100 protection
AIPI|rex ai equity premium income
AIPO|defiance ai and power infrastructure
AIQ|global x artificial intelligence and technology
AIQD|microsectors 3 short artificial intelligence etns
AIQU|microsectors 3 long artificial intelligence etns
AIRR|first trust rba american industrial renaissance
AIS|vistashares artificial intelligence supercycle
AIUP|finq first large cap ai managed equity,finq first us large cap ai managed equity
AIVC|amplify bloomberg ai equal weight
AIVI|wisdomtree international ai enhanced value
AIVL|wisdomtree ai enhanced value,wisdomtree us ai enhanced value
AIX|defiance 100 technology ai moat,defiance us 100 tech ai moat,defiance us 100 technology ai moat
AIYY|yieldmax ai option income strategy
AJAN|innovator equity defined protection 2 yr to january 2028
AJUL|innovator equity defined protection 2 yr to july 2026
AKAF|frontier economic
AKAL|t rex 2x long akam daily target
AKRE|akre focus
ALA|corgi alab 2x daily
ALAI|alger ai enablers and adopters
ALDB|aptus laddered deep buffer
ALIL|argent focused small cap
ALLW|bridgewater all weather,state street bridgewater all weather
ALLZ|zacks all cap,zacks all cap core
ALRG|allspring lt large,allspring lt large core
ALTL|pacer lunt large cap alternator
ALTY|global x alternative income
AMA|defiance daily target 2x long amat
AMAA|corgi amzn 2x daily
AMAU|leverage 2x long amat daily
AMAX|adaptive hedged multi asset income
AMDC|corgi amd 2x daily
AMDD|direxion daily amd bear 1x
AMDG|leverage 2x long amd daily
AMDL|graniteshares 2x long amd daily
AMDW|roundhill amd weeklypay
AMDY|yieldmax amd option income strategy
AMEI|amana equity income
AMEM|amana developing world
AMGR|amana growth
AMHI|american beacon aberdeen municipal high income
AMIB|direxion amzn defined income boost
AMID|argent mid cap
AMJB|alerian mlp index
AMKL|defiance daily target 2x long amkr
AMKX|corgi amkr 2x daily
AMMO|vistashares defense supercycle
AMPU|defiance daily target 2x long ampx
AMUN|abrdn ultra short municipal income active
AMUU|direxion daily amd bull 2x
AMYY|graniteshares yieldboost amd
AMZA|infracap mlp
AMZD|direxion daily amzn bear 1x
AMZG|leverage 2x long amzn daily
AMZO|tradr 2x short amzn daily
AMZP|kurv yield premium strategy amazon
AMZU|direxion daily amzn bull 2x
AMZW|roundhill amzn weeklypay
AMZY|yieldmax amzn option income strategy
AMZZ|graniteshares 2x long amzn daily
ANDD|leverage 2x short anthropic daily
ANEL|defiance daily target 2x long anet
ANG|corgi fallen angels bond,corgi ftse fallen angels bond
ANGL|vaneck fallen angel high yield bond
ANGU|sei ang research enhanced large cap,sei ang research enhanced us large cap
ANS|graniteshares 2x short anthropic daily
ANSS|leverage 1x short anthropic daily
ANTC|defiance 2x ant long daily
ANTD|direxion daily anthropic bear 2x
ANTO|direxion daily anthropic bull 2x
ANTQ|defiance 2x ant short daily
ANTT|tradr 2x long anthropic daily
ANTW|anthropic ai lab ecosystem
ANTZ|tradr 2x short anthropic daily
ANUU|leverage 2x long anthropic daily
ANV|graniteshares autocallable nvda
AOA|ishares 80 20 aggressive allocation,ishares core 80 20 aggressive allocation
AOCT|innovator equity defined protection 2 yr to october 2028
AOHY|angel oak high yield opportunities
AOK|ishares 30 70 conservative allocation,ishares core 30 70 conservative allocation
AOM|ishares 40 60 moderate allocation,ishares core 40 60 moderate allocation
AOR|ishares 60 40 balanced allocation,ishares core 60 40 balanced allocation
AOTG|aot growth and innovation
APCB|activepassive bond,activepassive core bond
APDB|aptus april deep buffer
APFS|artisan focus class
APHG|leverage 2x long aph daily
APHU|t rex 2x long aph daily target
APIE|activepassive international equity
APLG|allspring premier large company growth
APLU|allspring core plus,allspring plus
APLX|tradr 2x long apld daily
APLY|yieldmax aapl option income strategy
APLZ|tradr 2x short apld daily
APMI|corgi amat 2x daily
APMU|activepassive intermediate municipal bond
APNX|artisan select equity class
APOC|innovator equity defined protection 6mo apr oct
APPC|corgi app 2x daily
APPX|tradr 2x long app daily
APRB|aptus april buffer
APRH|innovator premium income 20 barrier april
APRJ|innovator premium income 30 barrier april
APRP|pgim s and p 500 buffer 12 april
APRT|allianzim large cap buffer10 apr,allianzim us large cap buffer10 apr
APRW|allianzim large cap buffer20 apr,allianzim us large cap buffer20 apr
APUE|activepassive equity,activepassive us equity
APXM|ft vest equity max buffer april,ft vest us equity max buffer april
AQEC|aqe core
AQLG|hcm large cap growth
AQLT|ishares global quality factor,ishares msci global quality factor
AQWA|global x clean water
ARB|altshares merger arbitrage
ARCC|ares capital corporation closed end
ARCM|arrow reserve capital management
ARCP|aristotle core plus income,aristotle plus income
ARCX|tradr 2x long achr daily
ARGT|global x argentina,global x msci argentina
ARIA|aria opportunities
ARKD|ark diet q1 buffer
ARKE|ark diet q3 buffer
ARKF|ark blockchain and fintech innovation
ARKG|ark genomic revolution
ARKI|ark diet q2 buffer
ARKQ|ark autonomous technology and robotics
ARKT|ark diet q4 buffer
ARKX|ark space and defense innovation
ARKY|ark active autocallable income
ARLI|allianzim international equity buffer15 uncapped apr
ARLU|allianzim equity buffer15 uncapped apr,allianzim us equity buffer15 uncapped apr
ARMA|corgi arm 2x daily
ARMG|leverage 2x long arm daily
ARMH|arm holdings plc adrhedged
ARMS|aristotle multi sector income
ARMW|roundhill arm weeklypay
ARMY|tema international defense
ARP|pmv adaptive risk parity
ARTY|ishares future ai and tech,ishares future ai and technology
ARVR|first trust indxx metaverse
ARWG|archer growth
ASCE|allspring smid,allspring smid core
ASCI|abrdn international small cap active
ASD|defiance autism impact
ASEA|global x ftse southeast asia,global x southeast asia
ASEC|american century securitized credit
ASGM|virtus alphasimplex global macro
ASHR|xtrackers harvest csi 300 china a
ASHS|xtrackers harvest csi 500 china a small cap
ASIA|matthews pacific tiger active
ASLV|allspring special large value
ASMF|virtus alphasimplex managed futures
ASMG|leverage 2x long asml daily
ASMH|asml holding nv adrhedged
ASMU|direxion daily asml bull 2x
ASMZ|corgi asml 2x daily
ASSX|t rex 2x long asst daily target
ASTG|leverage 2x long asts daily
ASTM|allspring strategic municipal bond
ASTT|corgi asts 2x daily
ASTX|tradr 2x long asts daily
ASTY|defiance daily target 2x long asts
AT|defiance robotics actuators
ATC|graniteshares autocallable coin
ATCL|rex autocallable income
ATFV|alger 35
ATHX|2x anthropic
ATTR|arin tactical tail risk
AUAU|global x gold miners
AUGC|corgi equities 10 structured buffer august series,corgi us equities 10 structured buffer august series
AUGM|ft vest equity max buffer august,ft vest us equity max buffer august
AUGP|pgim s and p 500 buffer 12 august
AUGT|allianzim large cap buffer10 aug,allianzim us large cap buffer10 aug
AUGU|allianzim equity buffer15 uncapped aug,allianzim us equity buffer15 uncapped aug
AUGW|allianzim large cap buffer20 aug,allianzim us large cap buffer20 aug
AUMI|themes gold miners
AUSF|global x adaptive factor,global x adaptive us factor
AUSM|allspring ultra short municipal
AV|corgi aerospace and commercial aviation
AVAZ|2x avalanche
AVDE|avantis international equity
AVDS|avantis international small cap equity
AVDV|avantis international small cap value
AVEE|avantis emerging markets small cap equity
AVEM|avantis emerging markets equity
AVES|avantis emerging markets value
AVGB|avantis credit
AVGC|corgi avgo 2x daily
AVGE|avantis all equity markets
AVGG|leverage 2x long avgo daily
AVGU|graniteshares 2x long avgo daily
AVGV|avantis all equity markets value
AVGW|roundhill avgo weeklypay
AVGX|defiance daily target 2x long avgo
AVIE|avantis inflation focused equity
AVIG|avantis core fixed income,avantis fixed income
AVIV|avantis international large cap value
AVL|direxion daily avgo bull 2x
AVLC|avantis large cap equity,avantis us large cap equity
AVLV|avantis large cap value,avantis us large cap value
AVMA|avantis moderate allocation
AVMC|avantis mid cap equity,avantis us mid cap equity
AVMU|avantis core municipal fixed income,avantis municipal fixed income
AVMV|avantis mid cap value,avantis us mid cap value
AVNC|avantis all international core equity,avantis all international equity
AVNM|avantis all international markets equity
AVNV|avantis all international markets value
AVOS|avos global equities
AVRE|avantis real estate
AVRY|avory foundational
AVS|direxion daily avgo bear 1x
AVSC|avantis small cap equity,avantis us small cap equity
AVSD|avantis responsible international equity
AVSE|avantis responsible emerging markets equity
AVSF|avantis short term fixed income
AVSU|avantis responsible equity,avantis responsible us equity
AVTM|avantis total equity markets
AVUC|avantis us core equity
AVUQ|avantis quality,avantis us quality
AVUS|avantis us equity
AVUV|avantis us small cap value
AVXC|avantis emerging markets ex china equity
AVXX|defiance daily target 2x long avav
AWAY|amplify travel tech,amplify travel technology
AXTC|corgi axti 2x daily
AXTL|leverage 2x long axti daily
AXTQ|tradr 2x short axti daily
AXTU|t rex 2x long axti daily target
AXTX|tradr 2x long axti daily
AZTD|aztlan global stock selection dm smid
AZYY|graniteshares yieldboost amzn
BAB|invesco taxable municipal bond
BABC|corgi baba 2x daily
BABO|yieldmax baba option income strategy
BABU|direxion daily baba bull 2x
BABX|graniteshares 2x long baba daily
BAFE|brown advisory flexible equity
BAGX|ea bridgeway aggressive investors
BAGY|amplify bitcoin max income covered call
BAI|ishares ai innovation and tech active,ishares ai innovation and technology active
BAIG|leverage 2x long bbai daily
BAIV|brown advisory international value select
BALI|ishares large cap premium income active,ishares us large cap premium income active
BALQ|ishares nasdaq premium income active
BAMA|brookstone active
BAMB|brookstone intermediate bond
BAMD|brookstone dividend stock
BAMG|brookstone growth stock
BAMO|brookstone opportunities
BAMU|brookstone ultra short bond
BAMV|brookstone value stock
BAMY|brookstone yield
BANX|arrowmark financial corp closed end
BAPR|innovator equity buffer april,innovator us equity buffer april
BASG|brown advisory sustainable growth
BASV|brown advisory sustainable value
BATT|amplify lithium and battery technology
BAUG|innovator equity buffer august,innovator us equity buffer august
BAVA|common of beneficial interest of bitwise avalanche
BAY|corgi bay area based
BBAG|jpmorgan betabuilders aggregate bond,jpmorgan betabuilders us aggregate bond
BBAX|jpmorgan betabuilders developed asia pacific ex japan
BBB|cyber hornet s and p 500 and bitcoin 75 25 strategy
BBBB|corgi bbb rated corporate bond,corgi ftse bbb rated corporate bond
BBBI|bondbloxx bbb rated 5 10 year corporate bond
BBBL|bondbloxx bbb rated 10 year corporate bond
BBBS|bondbloxx bbb rated 1 5 year corporate bond
BBC|virtus biotech clinical trials
BBCA|jpmorgan betabuilders canada
BBCB|jpmorgan betabuilders usd investment grade corporate bond
BBEM|jpmorgan betabuilders emerging markets equity
BBEU|jpmorgan betabuilders europe
BBH|vaneck biotech
BBHL|bbh select large cap
BBHM|bbh select mid cap
BBHY|jpmorgan betabuilders usd high yield corporate bond
BBIB|jpmorgan betabuilders treasury bond 3 10 year,jpmorgan betabuilders us treasury bond 3 10 year
BBIN|jpmorgan betabuilders international equity
BBJP|jpmorgan betabuilders japan
BBLB|jpmorgan betabuilders treasury bond 20 year,jpmorgan betabuilders us treasury bond 20 year
BBLS|munificent seven
BBLU|ea bridgeway blue chip
BBLX|bondbloxx core plus,bondbloxx plus
BBMC|jpmorgan betabuilders mid cap equity,jpmorgan betabuilders us mid cap equity
BBP|virtus biotech
BBRE|jpmorgan betabuilders msci us reit,jpmorgan betabuilders reit
BBSB|jpmorgan betabuilders treasury bond 1 3 year,jpmorgan betabuilders us treasury bond 1 3 year
BBSC|jpmorgan betabuilders small cap equity,jpmorgan betabuilders us small cap equity
BBUL|graniteshares 2x long bb daily
BBUS|jpmorgan betabuilders equity,jpmorgan betabuilders us equity
BBYY|graniteshares yieldboost baba
BCCC|global x bitcoin covered call
BCD|abrdn bloomberg all commodity longer dated strategy k 1 free
BCDF|horizon kinetics blockchain development
BCEM|baron emerging markets select
BCFN|baron financials
BCGD|baron global durable advantage
BCGS|bancreek global select
BCHP|principal focused blue chip
BCI|abrdn bloomberg all commodity strategy k 1 free
BCIC|bcp investment corporation closed end
BCIL|bancreek international large cap
BCKT|lifex 2030 income bucket
BCLO|ishares bbb b clo active
BCOM|rareview bloomberg commodity,rareview bloomberg commodity index
BCOR|grayscale bitcoin adopters
BCPL|bny mellon core plus,bny mellon plus
BCSM|baron smid cap
BCTK|baron technology
BCUS|bancreek large cap,bancreek us large cap
BD|russell investments core plus bond,russell investments plus bond
BDBT|bluemonte bond,bluemonte core bond
BDEC|innovator equity buffer december,innovator us equity buffer december
BDGS|bridges capital tactical
BDIV|aam brentview dividend growth
BDRY|breakwave dry bulk shipping
BDVG|imgp berkshire dividend growth
BDVL|ishares disciplined volatility equity active
BDYN|ishares dynamic equity active
BEC|corgi be 2x daily
BEDY|bny mellon enhanced dividend and income
BEEZ|honeytree equity,honeytree us equity
BEG|leverage 2x long be daily
BEGS|rareview 2x bull cryptocurrency and precious metals
BEMB|ishares jp morgan broad usd emerging markets bond
BEMD|bny mellon emerging markets debt
BENJ|horizon landmark
BERK|vistashares berkshire select
BERZ|microsectors fang and innovation 3x inverse leveraged
BESF|bastion energy
BESO|gsr crypto core3
BETE|proshares bitcoin and ether equal weight
BETH|proshares bitcoin and ether market cap weight
BETZ|roundhill sports betting and igaming
BEX|tradr 2x long be daily
BEZ|tradr 2x short be daily
BFAP|ft vest bitcoin strategy floor15 april
BFEB|innovator equity buffer february,innovator us equity buffer february
BFEW|ft vest laddered equity equal weight buffer,ft vest laddered us equity equal weight buffer
BFIX|build bond innovation
BFJA|ft vest bitcoin strategy floor15 january
BFJL|ft vest bitcoin strategy floor15 july
BFLB|bufferlabs equity dynamic buffer,bufferlabs us equity dynamic buffer
BFLX|ishares flexible equity active
BFOC|ft vest bitcoin strategy floor15 october
BFOR|barrons 400
BFRZ|innovator equity managed 100 buffer
BFXU|ft vest laddered equity uncapped accelerator,ft vest laddered us equity uncapped accelerator
BGCG|baillie gifford international concentrated growth
BGDV|bahl and gaynor dividend
BGEG|baillie gifford emerging markets
BGFI|bny mellon global fixed income
BGGG|baillie gifford long term global growth
BGIA|baillie gifford international alpha
BGIG|bahl and gaynor income growth
BGLD|ft vest gold strategy quarterly buffer
BGRD|bny mellon power ecosystem
BGRN|ishares usd green bond
BGRO|ishares large cap growth active
BGUS|baillie gifford equity growth,baillie gifford us equity growth
BHDG|nicholas bitcoin tail
BHYB|xtrackers usd high yield bb b ex financials
BHYP|common of beneficial interest of bitwise hyperliquid
BIBL|inspire 100
BIDD|ishares international dividend active
BIDG|leverage 2x long bidu daily
BIEQ|bny mellon active international equity
BIGY|yieldmax target 12 big 50 option income
BIL|bloomberg 1 3 month t bill,spdr bloomberg 1 3 month t bill,state street spdr bloomberg 1 3 month t bill
BILD|nomura global listed infrastructure
BILS|bloomberg 3 12 month t bill,spdr bloomberg 3 12 month t bill,state street spdr bloomberg 3 12 month t bill
BILT|ishares infrastructure active
BILZ|pimco ultra short government active exchange traded
BINC|ishares flexible income active
BINT|bluemonte global equity
BINV|brandes international
BIOY|graniteshares yieldboost biotech
BITA|ishares bitcoin premium income
BITB|bitwise bitcoin
BITC|bitwise trendwise bitcoin and treasuries rotation strategy
BITH|3x bitcoin
BITI|proshares short bitcoin
BITO|proshares bitcoin
BITQ|bitwise crypto industry innovators
BITS|global x blockchain and bitcoin strategy
BITU|proshares ultra bitcoin
BITW|common of beneficial interest
BITX|2x bitcoin
BITY|amplify bitcoin 2 monthly option income
BIV|vanguard intermediate term bond
BIZD|vaneck bdc income
BJAN|innovator equity buffer january,innovator us equity buffer january
BJUL|innovator equity buffer july,innovator us equity buffer july
BJUN|innovator equity buffer june,innovator us equity buffer june
BKAG|bny mellon bond,bny mellon core bond
BKCG|bny mellon concentrated growth
BKCH|global x blockchain
BKCI|bny mellon concentrated international
BKDV|bny mellon dynamic value
BKEM|bny mellon emerging markets equity
BKF|ishares bic,ishares msci bic
BKFI|bny mellon active bond,bny mellon active core bond
BKGI|bny mellon global infrastructure income
BKHY|bny mellon high yield
BKIE|bny mellon international equity
BKLC|bny mellon large cap equity,bny mellon us large cap core equity
BKLG|bny mellon large cap equity growth,bny mellon us large cap equity growth
BKLN|invesco senior loan
BKMC|bny mellon mid cap equity,bny mellon us mid cap core equity
BKMI|bny mellon municipal intermediate
BKMS|bny mellon municipal short duration
BKSE|bny mellon small cap equity,bny mellon us small cap core equity
BKUI|bny mellon ultra short income
BLCK|corgi crypto infrastructure
BLCR|ishares large cap active,ishares large cap core active
BLCV|ishares large cap value active
BLDG|cambria global real estate
BLDX|impax global sustainable infrastructure
BLES|inspire global hope
BLGR|bluemonte large cap growth
BLOK|amplify blockchain technology
BLOX|nicholas crypto income
BLST|bluemonte short term bond
BLTD|bluemonte long term bond
BLUC|bluemonte large cap,bluemonte large cap core
BLUI|bluemonte diversified income
BLUX|bluemonte dynamic total market
BLV|vanguard long term bond
BMAR|innovator equity buffer march,innovator us equity buffer march
BMAY|innovator equity buffer may,innovator us equity buffer may
BMED|ishares health innovation active
BMNG|leverage 2x long bmnr daily
BMNU|t rex 2x long bmnr daily target
BMNZ|defiance daily target 2x short bmnr
BMOP|bny mellon municipal opportunities
BMSI|bny mellon muti sector income
BMVP|invesco bloomberg mvp multi factor
BNAV|amplify fairlead tactical bitcoin
BND|vanguard total bond market
BNDC|northern bond,northern core bond
BNDD|quadratic deflation
BNDI|neos enhanced income aggregate bond
BNDP|vanguard core plus bond index
BNDS|infrastructure capital bond income
BNDW|vanguard total world bond
BNDX|vanguard total international bond
BNDY|horizon bond,horizon core bond
BNGE|first trust s network streaming and gaming
BNKU|microsectors big banks 3 leveraged etns due february 17 2045
BNMC|corgi bmnr 2x daily
BNO|united states brent oil lp etv
BNOV|innovator equity buffer november,innovator us equity buffer november
BOAT|sonicshares global shipping
BOBP|core16 best of breed premier,core16 best of breed premier index
BOCT|innovator equity buffer october,innovator us equity buffer october
BOEG|leverage 2x long ba daily
BOEU|direxion daily ba bull 2x
BOIL|proshares ultra bloomberg natural gas
BOND|pimco active bond exchange traded exchange traded
BOTT|themes humanoid robotics
BOTZ|global x robotics and artificial intelligence
BOUT|capforce ibd breakout opportunities
BOXA|alpha architect aggregate bond
BOXX|alpha architect 1 3 month box
BPAY|ishares fintech active
BPH|bp plc adrhedged
BPI|grayscale bitcoin premium income
BPRO|bitwise proficio currency debasement
BRAZ|global x brazil active
BRCE|mfs blended research core equity,mfs blended research equity
BREE|mfs blended research emerging markets equity
BREM|ishares emerging markets bond active
BRES|burney equity select,burney us equity select
BREW|corgi coffee and energy drinks
BRF|vaneck brazil small cap
BRHY|ishares high yield active
BRIB|fis bright portfolios bond,fis bright portfolios core bond
BRIE|mfs blended research international equity
BRIF|fis bright portfolios focused equity
BRKC|yieldmax brkb option income strategy
BRKL|corgi brkb 2x daily
BRKU|direxion daily brkb bull 2x
BRLN|ishares floating rate loan active
BRNY|burney factor rotation,burney us factor rotation
BROL|baron risk optimized large cap
BRRR|coinshares bitcoin
BRSM|mfs blended research small mid cap
BRSV|ea bridgeway select small cap value
BRTR|ishares total return active
BRZD|microsectors 3x short brazil etns
BRZL|microsectors 3x long brazil etns
BRZU|direxion daily brazil bull 2x
BRZX|corgi brazil 2x daily
BSCA|invesco bulletshares 2036 corporate bond
BSCQ|invesco bulletshares 2026 corporate bond
BSCR|invesco bulletshares 2027 corporate bond
BSCS|invesco bulletshares 2028 corporate bond
BSCT|invesco bulletshares 2029 corporate bond
BSCU|invesco bulletshares 2030 corporate bond
BSCV|invesco bulletshares 2031 corporate bond
BSCW|invesco bulletshares 2032 corporate bond
BSCX|invesco bulletshares 2033 corporate bond
BSCY|invesco bulletshares 2034 corporate bond
BSCZ|invesco bulletshares 2035 corporate bond
BSEP|innovator equity buffer september,innovator us equity buffer september
BSGR|invesco bulletshares 2027 treasury bond
BSGT|invesco bulletshares 2029 treasury bond
BSJQ|invesco bulletshares 2026 high yield corporate bond
BSJR|invesco bulletshares 2027 high yield corporate bond
BSJS|invesco bulletshares 2028 high yield corporate bond
BSJT|invesco bulletshares 2029 high yield corporate bond
BSJU|invesco bulletshares 2030 high yield corporate bond
BSJV|invesco bulletshares 2031 high yield corporate bond
BSJW|invesco bulletshares 2032 high yield corporate bond
BSJX|invesco bulletshares 2033 high yield corporate bond
BSJY|invesco bulletshares 2034 high yield corporate bond
BSMA|invesco bulletshares 2036 municipal bond
BSMC|brandes small mid cap value,brandes us small mid cap value
BSMQ|invesco bulletshares 2026 municipal bond
BSMR|invesco bulletshares 2027 municipal bond
BSMS|invesco bulletshares 2028 municipal bond
BSMT|invesco bulletshares 2029 municipal bond
BSMU|invesco bulletshares 2030 municipal bond
BSMV|invesco bulletshares 2031 municipal bond
BSMW|invesco bulletshares 2032 municipal bond
BSMY|invesco bulletshares 2034 municipal bond
BSMZ|invesco bulletshares 2035 municipal bond
BSOL|bitwise solana staking
BSR|beacon unified catalyst
BSSX|invesco bulletshares 2033 municipal bond
BSTP|innovator buffer step up strategy
BSTS|invesco bulletshares 2028 treasury bond
BSTU|invesco bulletshares 2030 treasury bond
BSTV|invesco bulletshares 2031 treasury bond
BSV|vanguard short term bond
BSVO|ea bridgeway omni small cap value
BTA|beacon tactical alternatives risk
BTAL|agf market neutral anti beta,agf us market neutral anti beta
BTC|grayscale bitcoin mini
BTCC|grayscale bitcoin high income
BTCI|neos bitcoin high income
BTCK|7rcc spot bitcoin and carbon credit futures
BTCL|t rex 2x long bitcoin daily target
BTCO|invesco galaxy bitcoin
BTCU|direxion daily bitcoin bull 2x
BTCW|wisdomtree bitcoin
BTCZ|t rex 2x inverse bitcoin daily target
BTDL|graniteshares 2x long btdr daily
BTGD|stkd 100 bitcoin and 100 gold
BTOT|ishares total usd fixed income market
BUCK|simplify treasury option income
BUFB|innovator laddered allocation buffer
BUFC|ab conservative buffer
BUFD|ft vest laddered deep buffer
BUFE|ft vest laddered emerging markets buffer
BUFF|innovator laddered allocation power buffer
BUFG|ft vest buffered allocation growth
BUFH|ft vest laddered max buffer
BUFI|ab international buffer
BUFM|ab moderate buffer
BUFP|pgim laddered s and p 500 buffer 12
BUFQ|ft vest laddered nasdaq buffer
BUFS|ft vest laddered small cap moderate buffer
BUFT|ft vest buffered allocation defensive
BUFX|ft vest laddered enhance and moderate buffer
BUFY|ft vest laddered international moderate buffer
BUFZ|ft vest laddered moderate buffer
BUG|global x cybersecurity
BUIL|rebuild america
BUL|pacer cash cows growth,pacer us cash cows growth
BULD|pacer bluestar engineering future
BULG|leverage 2x long bull daily
BULZ|microsectors fang and innovation 3x leveraged
BUSA|brandes us value,brandes value
BUSM|ea bridgeway ultra small company market
BUXX|strive enhanced income short maturity
BUYB|proshares s and p 500 buyback aristocrats
BUYO|kraneshares man buyout beta,kraneshares man buyout beta index
BUYW|main buywrite
BUYZ|franklin disruptive commerce
BUZZ|vaneck social sentiment
BVAL|bluemonte large cap value
BWEM|brickworks extended market
BWET|breakwave tanker shipping
BWLB|brandywine large cap
BWQG|bwm quality growth
BWTG|brendan wood topgun,brendan wood topgun index
BWX|bloomberg international treasury bond,spdr bloomberg international treasury bond,state street spdr bloomberg international treasury bond
BWZ|bloomberg short term international treasury bond,spdr bloomberg short term international treasury bond
BYLD|ishares yield optimized bond
BYRE|principal real estate active opportunities
BZQ|proshares ultrashort brazil capped,proshares ultrashort msci brazil capped
BZZ|corgi drones and urban air mobility
CAAA|first trust aaa cmbs
CAFG|pacer small cap cash cows growth leaders,pacer us small cap cash cows growth leaders
CAFX|congress intermediate bond
CAGE|calamos autocallable growth
CAGQ|calamos nasdaq autocallable growth
CAIE|calamos autocallable income
CAIQ|calamos nasdaq autocallable income
CALF|pacer small cap cash cows,pacer us small cap cash cows
CALI|ishares short term california muni active
CAM|ab california intermediate municipal
CAMC|corgi camt 2x daily
CAML|congress large cap growth
CAMX|cambiar aggressive value
CANC|tema oncology
CANE|teucrium sugar etv
CANQ|calamos nasdaq equity and income
CAOS|alpha architect tail risk
CAPA|defiance ai capacitors and mlcc
CAPE|doubleline shiller cape equities,doubleline shiller cape us equities
CARD|max auto industry 3x inverse leveraged
CARK|castleark large growth
CARU|max auto industry 3x leveraged
CARX|corgi cart 2x daily
CARY|angel oak income
CARZ|first trust s network future vehicles and technology
CAS|simplify china a plus income
CATF|american century california municipal bond
CATG|leverage 2x long cat daily
CATH|global x s and p 500 catholic values
CAUG|corgi equities 15 structured buffer august series,corgi us equities 15 structured buffer august series
CAV|vaneck california 0 5 year muni ladder
CAYN|calamos least of autocallable income
CBIL|corgi 3 12 month t bill
CBLS|clough hedged equity
CBOA|calamos bitcoin structured alt protection april
CBOJ|calamos bitcoin structured alt protection january
CBOL|calamos laddered bitcoin structured alt protection
CBON|vaneck china bond
CBOO|calamos bitcoin structured alt protection october
CBOT|corgi robots and humanoids
CBOX|calamos tax aware collateral
CBOY|calamos bitcoin structured alt protection july
CBRG|leverage 2x long cbrs daily
CBRX|tradr 2x long cbrs daily
CBRZ|tradr 2x short cbrs daily
CBSE|clough select equity
CBTA|calamos bitcoin 80 series structured alt protection april
CBTJ|calamos bitcoin 80 series structured alt protection january
CBTL|calamos laddered bitcoin 80 series structured alt protection
CBTO|calamos bitcoin 80 series structured alt protection october
CBTY|calamos bitcoin 80 series structured alt protection july
CBXA|calamos bitcoin 90 series structured alt protection april
CBXJ|calamos bitcoin 90 series structured alt protection january
CBXL|calamos laddered bitcoin 90 series structured alt protection
CBXO|calamos bitcoin 90 series structured alt protection october
CBXY|calamos bitcoin 90 series structured alt protection july
CCD|calamos dynamic convertible and income closed end
CCEF|calamos cef income and arbitrage
CCFE|concourse capital focused equity
CCHP|global x china semiconductor
CCLO|carbon collective long horizon core equity,carbon collective long horizon equity
CCML|roundhill mlcc and electronic components
CCNR|alps corecommodity natural resources
CCOM|simplify chinese commodities strategy no k 1
CCOR|core alternative
CCPX|corgi china 2x daily
CCRP|columbia corporate bond
CCSB|carbon collective short duration green bond
CCSO|carbon collective climate solutions equity,carbon collective climate solutions us equity
CCUP|t rex 2x long crcl daily target
CDC|victoryshares eq income enhanced volatility wtd,victoryshares us eq income enhanced volatility wtd
CDIG|city different investments global equity
CDL|victoryshares large cap high dividend volatility wtd,victoryshares us large cap high div volatility wtd,victoryshares us large cap high dividend volatility wtd
CDNG|leverage 2x long cdns daily
CDPI|columbia high dividend premium income
CDX|simplify high yield
CEF|sprott physical gold and silver units
CEFA|global x s and p catholic values developed ex,global x s and p catholic values developed ex us
CEFS|saba opportunistically hedged closed end funds
CEFZ|rivernorth active income
CEGX|tradr 2x long ceg daily
CEMB|ishares jp morgan em corporate bond
CEPI|rex crypto equity premium income
CERY|bloomberg enhanced roll yield commodity strategy no k 1,spdr bloomberg enhanced roll yield commodity strategy no k 1
CEW|wisdomtree emerging currency strategy
CFA|victoryshares 500 volatility wtd,victoryshares us 500 volatility wtd
CFIT|cambria fixed income trend
CFO|victoryshares 500 enhanced volatility wtd,victoryshares us 500 enhanced volatility wtd
CGBD|carlyle secured lending inc closed end
CGBI|capital group multi asset income builder
CGBL|capital group balanced,capital group core balanced
CGCB|capital group bond,capital group core bond
CGCP|capital group core plus income,capital group plus income
CGCV|capital group conservative equity
CGDG|capital group dividend growers
CGDV|capital group dividend value
CGFS|cg flagship equity
CGGE|capital group global equity
CGGG|capital group large growth,capital group us large growth
CGGO|capital group global growth equity
CGGR|capital group growth
CGHM|capital group municipal high income
CGHY|capital group high yield bond
CGIB|capital group international bond
CGIC|capital group international core equity
CGII|rex crypto growth and income
CGMI|capital group multi asset income
CGMM|capital group small and mid cap,capital group us small and mid cap
CGMS|capital group multi sector income,capital group us multi sector income
CGMU|capital group municipal income
CGNG|capital group new geography equity
CGO|calamos global total return closed end
CGOV|corgi 0 3 month t bill
CGPT|vegashares ai inference
CGRO|corevalues alpha greater china growth
CGSD|capital group short duration income
CGSM|capital group short duration municipal income
CGUI|capital group ultra short income
CGUS|capital group core equity,capital group equity
CGV|conductor global equity value
CGVV|capital group large value,capital group us large value
CGW|invesco s and p global water,invesco s and p global water index
CGXU|capital group international focus equity
CHAT|roundhill generative ai and technology
CHAU|direxion daily csi 300 china a share bull 2x
CHDG|calamos active hedged equity
CHGX|stance sustainable beta
CHI|calamos convertible opportunities and income closed end
CHIP|rex ai chipmaking
CHIQ|global x china consumer discretionary,global x msci china consumer discretionary
CHNU|2x chainlink
CHPS|xtrackers semiconductor select equity
CHPX|global x ai semiconductor and quantum
CHPY|yieldmax semiconductor option income
CHRI|global x s and p 500 christian values
CHW|calamos global dynamic income closed end
CHY|calamos convertible and high income closed end
CHYG|corgi 0 5 year high yield corporate bond
CIBR|first trust nasdaq cybersecurity
CIEG|leverage 2x long cien daily
CIEI|corgi 3 7 year treasury bond
CIEX|tradr 2x long cien daily
CIFC|corgi cifr 2x daily
CIFG|leverage 2x long cifr daily
CIFU|t rex 2x long cifr daily target
CIR|corgi crcl 2x daily
CIVG|corgi 1 5 year investment grade corporate bond
CJUL|corgi equities 15 structured buffer july series,corgi us equities 15 structured buffer july series
CJUN|corgi equities 15 structured buffer june series,corgi us equities 15 structured buffer june series
CLAU|t rex 2x long anthropic daily target
CLCG|crossmark large cap growth
CLCV|crossmark large cap value
CLIM|climate global climate resilient reit,climate global climate resilient reit index
CLIP|global x 1 3 month t bill
CLNK|common of beneficial interest of bitwise chainlink
CLOA|ishares aaa clo active
CLOB|vaneck aa bb clo
CLOC|aam crescent clo
CLOD|themes cloud computing
CLOI|vaneck clo
CLOO|nylim investment grade clo
CLOU|global x cloud computing
CLOX|eldridge aaa clo
CLOZ|eldridge bbb b clo
CLSE|convergence long short equity
CLSM|etc cabana target leading sector moderate
CLSX|tradr 2x long clsk daily
CLUB|billionaires club
CMAG|corgi mag 7
CMAY|corgi equities 15 structured buffer may series,corgi us equities 15 structured buffer may series
CMBO|wayfinder dynamic interest rate,wayfinder dynamic us interest rate
CMBS|ishares cmbs bond
CMCI|vaneck cmci commodity strategy
CMDT|pimco commodity and bond strategy active exchange traded
CMDY|ishares bloomberg enhanced roll yield commodity strategy
CMF|ishares california muni bond
CNAV|mohr company nav
CNBS|amplify seymour cannabis
CNEQ|alger concentrated equity
CNQQ|rayliant chinaamc transformative china tech,rayliant chinaamc transformative china technology
CNRG|s and p kensho grid innovation,spdr s and p kensho grid innovation,state street spdr s and p kensho grid innovation
CNXT|vaneck chinext innovators
CNYA|ishares china a,ishares msci china a
COAL|range global coal,range global coal index
COHC|corgi cohr 2x daily
COHH|leverage 2x long cohr daily
COHQ|tradr 2x short cohr daily
COHX|tradr 2x long cohr daily
COIA|proshares ultra coin
COIG|leverage 2x long coin daily
COIW|roundhill coin weeklypay
COIX|corgi coin 2x daily
COLO|global x colombia,global x msci colombia
COM|direxion auspice broad commodity strategy
COMB|graniteshares bloomberg commodity broad strategy no k 1
COMD|global x commodity strategy
COMT|ishares gsci commodity dynamic roll strategy
CONI|graniteshares 2x short coin daily
CONL|graniteshares 2x long coin daily
CONX|direxion daily coin bull 2x
CONY|yieldmax coin option income strategy
COOL|vegashares ai thermal cooling and power management
COPA|themes copper miners
COPJ|sprott junior copper miners
COPP|sprott copper miners
COPX|global x copper miners
COPY|tweedy browne insider value
CORB|ab bond,ab core bond
CORD|t rex 2x inverse crwv daily target
CORN|teucrium corn etv
CORO|ishares international country rotation active
CORP|pimco investment grade corporate bond exchange traded
COTG|leverage 2x long cost daily
COWG|pacer large cap cash cows growth leaders,pacer us large cap cash cows growth leaders
COWS|amplify cash flow dividend leaders
COWZ|pacer cash cows 100,pacer us cash cows 100
COYY|graniteshares yieldboost coin
COZX|tradr 2x long corz daily
CPAG|f m compoundr aggregate bond,f m compoundr us aggregate bond
CPAI|counterpoint quantitative equity
CPER|united states copper etv,united states copper index etv
CPII|american beacon ionic inflation protection
CPLB|nylim mackay core plus bond,nylim mackay plus bond
CPLS|ab core plus bond,ab plus bond
CPMN|wisdomtree efficient copper plus copper miners
CPNJ|calamos nasdaq 100 structured alt protection june
CPNM|calamos nasdaq 100 structured alt protection march
CPNQ|calamos nasdaq 100 structured alt protection december
CPNS|calamos nasdaq 100 structured alt protection september
CPQI|counterpoint quantitative international equity
CPQL|counterpoint quantitative large equity
CPRA|calamos russell 2000 structured alt protection april
CPRJ|calamos russell 2000 structured alt protection july
CPRO|calamos russell 2000 structured alt protection october
CPRY|calamos russell 2000 structured alt protection january
CPSA|calamos s and p 500 structured alt protection august
CPSD|calamos s and p 500 structured alt protection december
CPSF|calamos s and p 500 structured alt protection february
CPSJ|calamos s and p 500 structured alt protection july
CPSL|calamos laddered s and p 500 structured alt protection
CPSM|calamos s and p 500 structured alt protection may
CPSN|calamos s and p 500 structured alt protection november
CPSO|calamos s and p 500 structured alt protection october
CPSP|calamos s and p 500 structured alt protection april
CPSR|calamos s and p 500 structured alt protection march
CPST|calamos s and p 500 structured alt protection september
CPSU|calamos s and p 500 structured alt protection june
CPSY|calamos s and p 500 structured alt protection january
CPTL|global x capital allocation leaders,global x morningstar capital allocation leaders
CPU|amplify top 10 semiconductors
CPXR|uscf daily target 2x copper,uscf daily target 2x copper index
CPZ|calamos long short equity and dynamic income closed end
CQQQ|invesco china technology
CQTM|corgi quantum computing
CRAK|vaneck oil refiners
CRAM|defiance china memory
CRBN|ishares low carbon optimized acwi,ishares low carbon optimized msci acwi
CRCA|proshares ultra crcl
CRCD|t rex 2x inverse crcl daily target
CRCG|leverage 2x long crcl daily
CRCO|yieldmax crcl option income strategy
CRD|corgi crdo 2x daily
CRDT|simplify opportunistic income
CRDU|tradr 2x long crdo daily
CRDX|2x cardano
CRIB|russell investments global real estate
CRMG|leverage 2x long crm daily
CRMX|tradr 2x long crml daily
CROB|defiance china robotics
CRPT|first trust skybridge crypto industry and digital economy
CRSH|yieldmax short tsla option income strategy
CRTC|xtrackers national critical technologies,xtrackers us national critical technologies
CRUC|corgi crus 2x daily
CRUX|columbia bond,columbia core bond
CRWC|corgi crwd 2x daily
CRWG|leverage 2x long crwv daily
CRWL|graniteshares 2x long crwd daily
CRWU|t rex 2x long crwv daily target
CRWX|corgi crwv 2x daily
CRXP|columbia core plus bond,columbia plus bond
CRY|graniteshares yieldboost crcl
CSB|victoryshares small cap high dividend volatility wtd,victoryshares us small cap high div volatility wtd,victoryshares us small cap high dividend volatility wtd
CSCL|direxion daily csco bull 2x
CSCS|direxion daily csco bear 1x
CSD|invesco s and p spin off
CSEN|cohen and steers future of energy active
CSEP|corgi equities 15 structured buffer september series,corgi us equities 15 structured buffer september series
CSEX|tradr 2x long cls daily
CSHI|neos enhanced income 1 3 month t bill
CSHP|ishares dynamic short term active
CSIO|cohen and steers infrastructure opportunities active
CSM|proshares large cap core plus,proshares large cap plus
CSMD|congress smid growth
CSNR|cohen and steers natural resources active
CSPF|cohen and steers preferred and income opportunities active
CSQ|calamos strategic total return closed end
CSRA|cohen and steers real assets active
CSRE|cohen and steers real estate active
CSSD|cohen and steers short duration preferred and income active
CSTK|invesco comstock contrarian equity
CTA|simplify managed futures strategy
CTAG|calamos timpani active smid growth
CTAP|simplify equity plus managed futures strategy,simplify us equity plus managed futures strategy
CTAU|corgi equities 30 structured buffer august series,corgi us equities 30 structured buffer august series
CTEC|global x climatetech
CTEF|castellan targeted equity
CTIF|castellan targeted income
CTJL|corgi equities 30 structured buffer july series,corgi us equities 30 structured buffer july series
CTJN|corgi equities 30 structured buffer june series,corgi us equities 30 structured buffer june series
CTMA|corgi equities 30 structured buffer may series,corgi us equities 30 structured buffer may series
CTSE|corgi equities 30 structured buffer september series,corgi us equities 30 structured buffer september series
CTWO|common units
CURE|direxion daily healthcare bull 3x
CUST|corgi 1 3 year treasury bond
CUT|invesco global timber,invesco msci global timber
CVGD|cresalta global dividend
CVIE|calvert international responsible,calvert international responsible index
CVLC|calvert large cap responsible,calvert us large cap core responsible index
CVMC|calvert mid cap responsible,calvert us mid cap core responsible index
CVNY|yieldmax cvna option income strategy
CVRD|madison covered call
CVRT|calamos convertible equity alternative
CVSB|calvert ultra short investment grade
CVSM|cresalta small and mid cap
CVY|invesco zacks multi asset income
CWB|bloomberg convertible securities,spdr bloomberg convertible securities,state street spdr bloomberg convertible securities
CWEB|direxion daily csi china internet bull 2x,direxion daily csi china internet index bull 2x
CWEM|causeway emerging markets equity
CWI|acwi ex,spdr acwi ex,state street spdr msci acwi ex us
CWIE|causeway international equity
CWPD|cwp premium dividend
CWPG|cwp premium growth
CWS|advisorshares focused equity
CWVX|tradr 2x long crwv daily
CWY|graniteshares yieldboost crwv
CXRN|teucrium 2x daily corn
CXSE|wisdomtree china ex state owned enterprises
CZA|invesco zacks mid cap
DABS|doubleline asset backed securities
DACL|rex defensive autocallable income
DADS|digital asset debt strategy
DAK|dakota active equity
DALI|first trust dorsey wright dali equity
DAMD|defiance daily target 2x short amd
DANA|dana limited volatility
DAPP|vaneck digital transformation
DAPR|ft vest equity deep buffer april,ft vest us equity deep buffer april
DARP|grizzle growth
DAU|graniteshares autocallable amd
DAUG|ft vest equity deep buffer august,ft vest us equity deep buffer august
DAX|global x dax germany
DBA|invesco db agriculture
DBAR|imgp dbi absolute return
DBAW|xtrackers all world ex hedged equity,xtrackers msci all world ex us hedged equity
DBB|invesco db base metals
DBC|invesco db commodity index tracking,invesco db commodity tracking
DBE|invesco db energy
DBEF|xtrackers eafe hedged equity,xtrackers msci eafe hedged equity
DBEM|xtrackers emerging markets hedged equity,xtrackers msci emerging markets hedged equity
DBEU|xtrackers europe hedged equity,xtrackers msci europe hedged equity
DBEZ|xtrackers eurozone hedged equity,xtrackers msci eurozone hedged equity
DBJP|xtrackers japan hedged equity,xtrackers msci japan hedged equity
DBMF|imgp dbi managed futures strategy
DBND|doubleline opportunistic bond,doubleline opportunistic core bond
DBO|invesco db oil
DBP|invesco db precious metals
DCAP|t strive digital credit preferred income
DCMT|doubleline commodity strategy
DCOR|equity 1 class,us core equity 1 class
DCRE|doubleline commercial real estate debt
DDDD|yieldmax stocks target double distribution,yieldmax us stocks target double distribution
DDEC|ft vest equity deep buffer december,ft vest us equity deep buffer december
DDFA|innovator equity dual directional 15 buffer april
DDFD|innovator equity dual directional 15 buffer december
DDFF|innovator equity dual directional 15 buffer february
DDFG|innovator equity dual directional 15 buffer august
DDFJ|innovator equity dual directional 15 buffer january
DDFL|innovator equity dual directional 15 buffer july
DDFM|innovator equity dual directional 15 buffer march
DDFN|innovator equity dual directional 15 buffer november
DDFO|innovator equity dual directional 15 buffer october
DDFS|innovator equity dual directional 15 buffer september
DDFY|innovator equity dual directional 15 buffer may
DDFZ|innovator equity dual directional 15 buffer june
DDIV|first trust dorsey wright momentum and dividend
DDLS|wisdomtree dynamic international smallcap equity
DDM|proshares ultra dow30
DDNQ|innovator growth 100 dual directional 5 buffer quarterly
DDRX|themes memory
DDSQ|innovator equity dual directional 5 buffer quarterly
DDTA|innovator equity dual directional 10 buffer april
DDTD|innovator equity dual directional 10 buffer december
DDTF|innovator equity dual directional 10 buffer february
DDTG|innovator equity dual directional 10 buffer august
DDTJ|innovator equity dual directional 10 buffer january
DDTL|innovator equity dual directional 10 buffer july
DDTM|innovator equity dual directional 10 buffer march
DDTN|innovator equity dual directional 10 buffer november
DDTO|innovator equity dual directional 10 buffer october
DDTS|innovator equity dual directional 10 buffer september
DDTY|innovator equity dual directional 10 buffer may
DDTZ|innovator equity dual directional 10 buffer june
DDV|defined duration 5
DDWM|wisdomtree dynamic international equity
DDX|defined duration 10
DDXX|defined duration 20
DECM|ft vest equity max buffer december,ft vest us equity max buffer december
DECO|galaxy digital asset ecosystem,state street galaxy digital asset ecosystem
DECP|pgim s and p 500 buffer 12 december
DECT|allianzim large cap buffer10 dec,allianzim us large cap buffer10 dec
DECU|allianzim equity buffer15 uncapped dec,allianzim us equity buffer15 uncapped dec
DECW|allianzim large cap buffer20 dec,allianzim us large cap buffer20 dec
DEED|first trust securitized plus
DEEF|xtrackers developed ex multifactor,xtrackers ftse developed ex us multifactor
DEEP|acquirers small and micro deep value
DEFR|aptus deferred income
DEHP|dimensional emerging markets high profitability
DEM|wisdomtree emerging markets high dividend
DEMZ|democratic large cap,democratic large cap core
DEPW|google deepmind ai lab ecosystem
DES|wisdomtree smallcap dividend,wisdomtree us smallcap dividend
DESK|vaneck office and commercial reit
DEUS|xtrackers russell multifactor,xtrackers russell us multifactor
DEW|wisdomtree global high dividend
DEXC|dimensional emerging markets ex china core equity,dimensional emerging markets ex china equity
DFAC|equity 2 class,us core equity 2 class
DFAE|dimensional emerging core equity market,dimensional emerging equity market
DFAI|dimensional international core equity market,dimensional international equity market
DFAL|dimensional large cap equity market,dimensional us large cap core equity market
DFAR|dfa real estate securities class
DFAS|small cap class,us small cap class
DFAT|targeted value class,us targeted value class
DFAU|dimensional us core equity market
DFAW|dimensional world equity
DFAX|dimensional world ex equity 2,dimensional world ex us core equity 2
DFCA|dimensional california municipal bond
DFCF|dimensional core fixed income,dimensional fixed income
DFE|wisdomtree europe smallcap dividend
DFEB|ft vest equity deep buffer february,ft vest us equity deep buffer february
DFEM|dimensional emerging markets core equity 2,dimensional emerging markets equity 2
DFEN|direxion daily aerospace and defense bull 3x
DFEV|dimensional emerging markets value
DFGP|dimensional global core plus fixed income,dimensional global plus fixed income
DFGR|dimensional global real estate
DFGV|dfa intermediate government fixed income class
DFGX|dimensional international core fixed income,dimensional international fixed income
DFIC|dimensional international core equity 2,dimensional international equity 2
DFII|ft vest bitcoin strategy and target income
DFIP|dimensional inflation protected securities
DFIS|dimensional international small cap
DFIT|davidson intermediate taxable
DFIV|dimensional international value
DFJ|wisdomtree japan smallcap
DFLV|dimensional large cap value,dimensional us large cap value
DFMC|micro cap class,us micro cap class
DFNL|davis select financial
DFNM|dimensional national municipal bond
DFSB|dimensional global sustainability fixed income
DFSD|dimensional short duration fixed income
DFSE|dimensional emerging markets sustainability 1,dimensional emerging markets sustainability core 1
DFSI|dimensional international sustainability 1,dimensional international sustainability core 1
DFSU|dimensional sustainability 1,dimensional us sustainability core 1
DFSV|small cap value class,us small cap value class
DFTT|df tactical 30
DFUS|dimensional us equity market
DFUV|dimensional marketwide value,dimensional us marketwide value
DFVE|doubleline fortune 500 equal weight
DFVX|dimensional large cap vector,dimensional us large cap vector
DGAP|ft vest equity buffer and digital return april,ft vest us equity buffer and digital return april
DGCB|dimensional global credit
DGIN|vaneck digital india
DGJA|ft vest equity buffer and digital return january,ft vest us equity buffer and digital return january
DGJL|ft vest equity buffer and digital return july,ft vest us equity buffer and digital return july
DGLO|first trust rba deglobalization
DGOC|ft vest equity buffer and digital return october,ft vest us equity buffer and digital return october
DGRE|wisdomtree emerging markets quality dividend growth
DGRO|ishares core dividend growth,ishares dividend growth
DGRS|wisdomtree smallcap quality dividend growth,wisdomtree us smallcap quality dividend growth
DGRW|wisdomtree quality dividend growth,wisdomtree us quality dividend growth
DGS|wisdomtree emerging market smallcap
DGT|global dow,spdr global dow,state street spdr global dow
DHDG|ft vest equity quarterly 25 to 15 buffer,ft vest us equity quarterly 25 to 15 buffer
DHLX|diamond hill large cap concentrated
DHS|wisdomtree high dividend,wisdomtree us high dividend
DHSB|day hagan smart buffer
DI|corgi bloomberg 500 dividend
DIA|dow jones industrial average,spdr dow jones industrial average,state street spdr dow jones industrial average
DIAL|columbia diversified fixed income allocation
DICE|tema trading and prediction markets
DIEM|franklin emerging market core dividend tilt index,franklin emerging market dividend tilt
DIG|proshares ultra energy
DIHP|dimensional international high profitability
DIM|wisdomtree international midcap dividend
DINK|roundhill s and p 500 defensive income
DINT|davis select international
DIPR|corgi space and satellite communications
DIPS|yieldmax short nvda option income strategy
DIRT|northern rare earth and critical metals
DISK|tema memory
DISV|dimensional international small cap value
DIV|global x super dividend
DIVA|ab equity income
DIVB|ishares core dividend,ishares dividend
DIVD|altrius global dividend
DIVE|dana concentrated dividend
DIVG|invesco s and p 500 high dividend growers
DIVH|integrity dividend harvest
DIVI|franklin international core dividend tilt index,franklin international dividend tilt
DIVL|madison dividend value
DIVN|horizon dividend income
DIVO|amplify cwp enhanced dividend income
DIVP|cullen enhanced equity income
DIVS|guinness atkinson dividend builder
DIVY|sound equity dividend income
DIVZ|pathfinder quality dividend
DJAN|ft vest equity deep buffer january,ft vest us equity deep buffer january
DJD|invesco dow jones industrial average dividend
DJIA|global x dow 30 covered call
DJTU|t rex 2x long djt daily target
DJUL|ft vest equity deep buffer july,ft vest us equity deep buffer july
DJUN|ft vest equity deep buffer june,ft vest us equity deep buffer june
DLAG|ft vest equity dual directional buffer august,ft vest us equity dual directional buffer august
DLAY|tuttle capital ai bottleneck
DLCU|large company class,us large company class
DLFE|ft vest equity dual directional buffer february,ft vest us equity dual directional buffer february
DLLL|graniteshares 2x long dell daily
DLMY|ft vest equity dual directional buffer may,ft vest us equity dual directional buffer may
DLN|wisdomtree largecap dividend,wisdomtree us largecap dividend
DLNV|ft vest equity dual directional buffer november,ft vest us equity dual directional buffer november
DLS|wisdomtree international smallcap
DLUX|doubleline ultrashort income
DMAR|ft vest equity deep buffer march,ft vest us equity deep buffer march
DMAX|ishares large cap max buffer dec
DMAY|ft vest equity deep buffer may,ft vest us equity deep buffer may
DMBS|doubleline mortgage
DMX|doubleline multi sector income
DMXF|ishares esg advanced eafe,ishares esg advanced msci eafe
DMXU|xtrackers bloomberg developed markets ex equity,xtrackers bloomberg developed markets ex us equity
DNL|wisdomtree global ex quality growth,wisdomtree global ex us quality growth
DNOV|ft vest equity deep buffer november,ft vest us equity deep buffer november
DOCK|corgi ports rail and freight
DOCT|ft vest equity deep buffer october,ft vest us equity deep buffer october
DOG|proshares short dow30
DOGG|ft vest djia dogs 10 target income
DOJE|rex osprey doge
DOL|wisdomtree true developed international
DON|wisdomtree midcap dividend,wisdomtree us midcap dividend
DPRE|virtus duff and phelps real estate income
DPST|direxion daily regional banks bull 3x
DQDE|ft vest nasdaq 100 dual directional buffer december
DQJN|ft vest nasdaq 100 dual directional buffer june
DQSE|ft vest nasdaq 100 dual directional buffer september
DRAC|graniteshares autocallable dram
DRAI|draco evolution ai
DRAL|defiance daily target 2x long dram
DRAM|roundhill memory
DRAY|yieldmax dkng option income strategy
DRES|gmo domestic resilience
DRFT|sector rotation long short
DRGN|themes china generative artificial intelligence
DRIP|direxion daily s and p oil and gas exp and prod bear 2x
DRIV|global x autonomous and electric vehicles
DRKY|vistashares target 15 drukmacro distribution
DRLL|strive energy,strive us energy
DRMP|tuttle capital memory stack income blast
DRMY|xfunds memory income
DRN|direxion daily real estate bull 3x
DRNZ|rex drone
DRSK|aptus defined risk
DRTG|wisdomtree structured gold
DRTU|wisdomtree unconstrained defined outcome
DRTW|wisdomtree defined outcome,wisdomtree us core defined outcome
DRUP|graniteshares nasdaq select disruptors
DRV|direxion daily real estate bear 3x
DRVR|amplify s and p 500 dividend drivers
DSCO|doubleline securitized credit
DSEP|ft vest equity deep buffer september,ft vest us equity deep buffer september
DSI|ishares esg kld 400,ishares esg msci kld 400
DSMC|distillate small mid cash flow
DSPC|leverage 1x short spcx daily
DSPY|tema s and p 500 historical weight strategy
DSTL|distillate fundamental stability and value,distillate us fundamental stability and value
DSTX|distillate international fundamental stability and value
DTAN|sparkline international intangible value
DTCR|global x data center and digital infrastructure
DTD|wisdomtree total dividend,wisdomtree us total dividend
DTEC|alps disruptive technologies
DTH|wisdomtree international high dividend
DTRE|first trust alerian disruptive technology real estate
DUBS|aptus large cap enhanced yield
DUG|proshares ultrashort energy
DUHP|high relative profitability class,us high relative profitability class
DUKH|ocean park high income
DUKQ|ocean park domestic
DUKX|ocean park international
DUKZ|ocean park diversified income
DUNK|dana unconstrained equity
DUOG|leverage 2x long duol daily
DURA|vaneck durable high dividend
DUSA|davis select equity,davis select us equity
DUSB|dimensional ultrashort fixed income
DUSG|small cap growth class,us small cap growth class
DUSL|direxion daily industrials bull 3x
DUST|direxion daily gold miners bear 2x,direxion daily gold miners index bear 2x
DUTY|us defense
DVDN|kingsbarn dividend opportunity
DVGR|dac 3d dividend growth
DVLU|first trust dorsey wright momentum and value
DVND|touchstone dividend select
DVOL|first trust dorsey wright momentum and low volatility
DVQQ|webs qqq defined volatility
DVSP|webs spy defined volatility
DVVY|invesco diversified dividend opportunities
DVY|ishares select dividend
DVYA|ishares asia pacific dividend 30 exchange traded,ishares asia pacific dividend 30 index exchange traded
DVYE|ishares emerging markets dividend exchange traded,ishares emerging markets dividend index exchange traded
DWAS|invesco dorsey wright smallcap momentum
DWAW|advisorshares dorsey wright fsm all cap world
DWLD|davis select worldwide
DWM|wisdomtree international equity
DWMF|wisdomtree international multifactor
DWSH|advisorshares dorsey wright short
DWUS|advisorshares dorsey wright fsm,advisorshares dorsey wright fsm us core
DWWN|principal long duration
DWX|s and p international dividend,spdr s and p international dividend,state street spdr s and p international dividend
DXD|proshares ultrashort dow30
DXIV|dimensional international vector equity
DXJ|wisdomtree japan hedged equity
DXR|daxor corporation closed end
DXUV|us vector equity class,vector equity class
DYFI|idx dynamic fixed income
DYLD|leadershares dynamic yield
DYLG|global x dow 30 covered call and growth
DYNB|hartford dynamic bond
DYNF|ishares equity factor rotation active,ishares us equity factor rotation active
DYTA|sgi dynamic tactical
EAFG|pacer developed markets cash cows growth leaders
EAFH|xtrackers eafe 50 hedged equity,xtrackers msci eafe 50 hedged equity
EAGG|ishares esg aware aggregate bond,ishares esg aware us aggregate bond
EAGL|eagle capital select equity
EALT|innovator equity 5 to 15 buffer quarterly,innovator us equity 5 to 15 buffer quarterly
EAPR|innovator emerging markets power buffer april
EART|global x rare earth and critical materials
EASY|liberty one defensive dividend growth
EBI|longview advantage
EBIT|harbor alphaedge small cap earners
EBIZ|global x e commerce
EBND|bloomberg emerging markets local bond,spdr bloomberg emerging markets local bond,state street spdr bloomberg emerging markets local bond
EBUF|innovator emerging markets 10 buffer quarterly
ECH|ishares chile,ishares msci chile
ECHX|leverage 2x long echo daily
ECML|euclidean fundamental value
ECNS|ishares china small cap,ishares msci china small cap
ECON|columbia research enhanced emerging economies
ECOW|pacer emerging markets cash cows 100
EDC|direxion emerging markets bull 3x
EDEN|ishares denmark,ishares msci denmark
EDGE|mrbl enhanced equity
EDGF|3edge dynamic fixed income
EDGH|3edge dynamic hard assets
EDGI|3edge dynamic international equity
EDGQ|global x nasdaq 100 income edge
EDGU|3edge dynamic equity,3edge dynamic us equity
EDGX|global x 500 income edge,global x us 500 income edge
EDIV|s and p emerging markets dividend,spdr s and p emerging markets dividend,state street spdr s and p emerging markets dividend
EDOG|alps emerging sector dividend dogs
EDOW|first trust dow 30 equal weight
EDV|vanguard extended duration treasury
EDZ|direxion emerging markets bear 3x
EEE|cyber hornet s and p 500 and ethereum 75 25 strategy
EELV|invesco s and p emerging markets low volatility
EEM|ishares emerging,ishares msci emerging index
EEMA|ishares emerging markets asia,ishares msci emerging markets asia
EEMO|invesco s and p emerging markets momentum
EEMS|ishares emerging markets small cap,ishares msci emerging markets small cap
EEMV|ishares emerging markets min vol factor,ishares msci emerging markets min vol factor
EEMX|emerging markets fossil fuel reserves free,spdr emerging markets fossil fuel reserves free
EES|wisdomtree smallcap,wisdomtree us smallcap
EET|proshares ultra emerging markets,proshares ultra msci emerging markets
EETH|proshares ether
EEV|proshares ultrashort emerging markets,proshares ultrashort msci emerging markets
EFA|ishares msci eafe
EFAA|invesco eafe income advantage,invesco msci eafe income advantage
EFAD|proshares eafe dividend growers,proshares msci eafe dividend growers
EFAS|global x msci superdividend eafe,global x superdividend eafe
EFAV|ishares eafe min vol factor,ishares msci eafe min vol factor
EFAX|eafe fossil fuel reserves free,spdr eafe fossil fuel reserves free,state street spdr msci eafe fossil fuel reserves free
EFFE|harbor osmosis emerging markets resource efficient
EFFI|harbor osmosis international resource efficient
EFG|ishares eafe growth,ishares msci eafe growth
EFIV|s and p 500 scored and screened,spdr s and p 500 scored and screened,state street spdr s and p 500 scored and screened
EFNL|ishares finland,ishares msci finland
EFO|proshares ultra eafe,proshares ultra msci eafe
EFRA|ishares environmental infrastructure and industrials
EFU|proshares ultrashort eafe,proshares ultrashort msci eafe
EFV|ishares eafe value,ishares msci eafe value
EFZ|proshares short eafe,proshares short msci eafe
EGGQ|nestyield visionary
EGGS|nestyield total return guard
EGGY|nestyield dynamic income
EGLE|global x s and p 500 revenue leaders,global x s and p 500 us revenue leaders
EGUS|ishares esg aware msci usa growth,ishares esg aware usa growth
EHCC|global x ethereum covered call
EHLS|even herd long short
EHY|amplify ethereum max income covered call
EIDO|ishares indonesia,ishares msci indonesia
EINC|vaneck energy income
EIPI|ft energy income partners enhanced income
EIPX|ft energy income partners strategy
EIRL|ishares ireland,ishares msci ireland
EIS|ishares israel,ishares msci israel
EJAN|innovator emerging markets power buffer january
EJUL|innovator emerging markets power buffer july
EKG|first trust nasdaq lux digital health solutions
ELCF|eventide large cap focus
ELCV|strategy eventide high dividend
ELD|wisdomtree emerging markets local debt
ELFY|alps electrification infrastructure
ELIL|direxion daily lly bull 2x
ELM|elm market navigator
ELOL|leverage 100 tsla and 100 spcx daily
EMAG|emerging markets ai mag 3
EMB|ishares jp morgan usd emerging markets bond
EMBD|global x emerging markets bond
EMBX|vaneck emerging markets bond
EMC|global x emerging markets great consumer
EMCB|wisdomtree emerging markets corporate bond
EMCS|xtrackers emerging markets select,xtrackers msci emerging markets select
EMDI|principal finisterre emerging markets diversified income
EMDM|first trust bloomberg emerging market democracies
EMDV|proshares emerging markets dividend growers,proshares msci emerging markets dividend growers
EMEQ|nomura focused emerging markets equity
EMES|harbor emerging markets select
EMET|vaneck copper and electrification metals
EMFI|pictet emerging markets debt
EMGF|ishares emerging markets equity factor
EMHC|bloomberg emerging markets usd bond,spdr bloomberg emerging markets usd bond,state street spdr bloomberg emerging markets usd bond
EMHY|ishares jp morgan em high yield bond
EMIF|ishares emerging markets infrastructure
EMIL|vaneck em focus inflation bond
EMKT|lazard emerging markets opportunities
EMLC|vaneck j p morgan em local currency bond et
EMLP|first trust north american energy infrastructure
EMM|global x emerging markets ex china
EMMF|wisdomtree emerging markets multifactor
EMOP|ab emerging markets opportunities
EMOT|first trust s and p 500 economic moat
EMPB|efficient market plus
EMQQ|emqq emerging markets internet
EMSF|matthews emerging markets sustainable future active
EMTY|proshares decline of retail store
EMXC|ishares emerging markets ex china,ishares msci emerging markets ex china
EMXF|ishares esg advanced em,ishares esg advanced msci em
EMXX|corgi emerging markets 2x daily
ENDW|cambria endowment style
ENFR|alerian energy infrastructure
ENHE|ishares enhanced emerging markets active
ENHI|ishares enhanced international active
ENHU|ishares enhanced large cap active,ishares enhanced large cap core active
ENHV|ishares enhanced large cap value active
ENOR|ishares msci norway,ishares norway
ENRG|ninepoint north american energy independence
ENTL|leverage 2x long entg daily
ENZL|ishares msci new zealand,ishares new zealand
EO|corgi eose 2x daily
EOCT|innovator emerging markets power buffer october
EOSU|t rex 2x long eose daily target
EPAI|harbor ai inflection strategy
EPEM|harbor emerging markets equity
EPHE|ishares msci philippines,ishares philippines
EPI|wisdomtree india earnings
EPIN|harbor international equity
EPMB|harbor mid cap,harbor mid cap core
EPMV|harbor mid cap value
EPOL|ishares msci poland,ishares poland
EPP|ishares msci pacific ex japan index,ishares pacific ex japan
EPRF|innovator s and p investment grade preferred
EPS|wisdomtree largecap,wisdomtree us largecap
EPSB|harbor smid cap,harbor smid cap core
EPSV|harbor smid cap value
EPU|ishares msci peru and global exposure,ishares peru and global exposure
EPV|proshares ultrashort europe,proshares ultrashort ftse europe
EQAL|invesco russell 1000 equal weight
EQIN|columbia equity income,columbia us equity income
EQL|alps equal sector weight
EQLT|ishares emerging markets quality factor,ishares msci emerging markets quality factor
EQRR|proshares equities for rising rates
EQTY|kovitz core equity,kovitz equity
EQW|corgi bloomberg 500 equal weight
EQWL|invesco s and p 100 equal weight
ERET|ishares environmentally aware real estate
ERTH|invesco msci sustainable future,invesco sustainable future
ERX|direxion energy bull 2x
ERY|direxion daily energy bear 2x
ESBG|first trust enhanced stocks bonds and gold
ESG|northern stoxx esg select,northern stoxx us esg select
ESGD|ishares esg aware eafe,ishares esg aware msci eafe
ESGE|ishares esg aware em,ishares esg aware msci em
ESGG|northern stoxx global esg select
ESGU|ishares esg aware msci usa,ishares esg aware usa
ESGV|vanguard esg stock,vanguard esg us stock
ESIM|eventide international
ESLG|eventide large cap growth
ESLV|eventide large cap value
ESML|ishares esg aware msci usa small cap,ishares esg aware usa small cap
ESMV|ishares esg optimized msci usa min vol factor,ishares esg optimized usa min vol factor
ESN|essential 40 stock
ESPO|vaneck video gaming and esports
ESSC|eventide small cap
ESUM|eventide market,eventide us market
ETCO|grayscale ethereum high income
ETDG|eventide dividend growth
ETEC|ishares breakthrough environmental solutions
ETFT|fundsmith equity
ETH|grayscale ethereum staking mini
ETHA|ishares ethereum
ETHB|ishares staked ethereum
ETHD|proshares ultrashort ether
ETHE|grayscale ethereum staking
ETHK|3x ether
ETHO|amplify etho climate leadership,amplify etho climate leadership us
ETHT|proshares ultra ether
ETHU|2x ether
ETHV|vaneck ethereum
ETHW|bitwise ethereum
ETNG|leverage 2x long daily
ETTY|amplify ethereum 3 monthly option income
ETU|t rex 2x long ether daily target
EUAD|select stoxx europe aerospace and defense
EUDG|wisdomtree europe quality dividend growth
EUDV|proshares europe dividend growers,proshares msci europe dividend growers
EUFN|ishares europe financials,ishares msci europe financials
EUHY|ishares euro high yield corporate bond usd hedged
EUIG|ishares euro investment grade corporate bond usd hedged
EUM|proshares short emerging markets,proshares short msci emerging markets
EUO|proshares ultrashort euro
EURL|direxion daily europe bull 3x,direxion daily ftse europe bull 3x
EUSA|ishares msci usa equal weighted,ishares usa equal weighted
EUSB|ishares esg advanced universal usd bond
EUV|corgi lithography and semiconductor photonics
EUVX|corgi lithography and semiconductor photonics 2x daily
EVHY|eaton vance high yield
EVIM|eaton vance intermediate municipal income
EVLN|eaton vance floating rate
EVLU|ishares emerging markets value factor,ishares msci emerging markets value factor
EVMO|eaton vance mortgage opportunities
EVMT|invesco electric vehicle metals commodity strategy no k 1
EVMU|direxion daily ether bull 2x
EVNT|altshares event driven
EVPF|eaton vance preferred securities and income
EVSB|eaton vance ultra short income
EVSD|eaton vance short duration income
EVSM|eaton vance short duration municipal income
EVTR|eaton vance total return bond
EVUS|ishares esg aware msci usa value,ishares esg aware usa value
EVX|vaneck environmental services
EVYM|eaton vance high income municipal
EWA|ishares australia,ishares msci australia index
EWC|ishares canada,ishares msci canada index
EWD|ishares msci sweden,ishares sweden
EWG|ishares germany,ishares msci germany index
EWH|ishares hong kong,ishares msci hong kong index
EWI|ishares italy,ishares msci italy
EWJ|ishares japan,ishares msci japan index
EWJV|ishares japan value,ishares msci japan value
EWK|ishares belgium,ishares msci belgium
EWL|ishares msci switzerland,ishares switzerland
EWM|ishares malaysia,ishares msci malaysia index
EWN|ishares msci netherlands index,ishares netherlands
EWO|ishares austria,ishares msci austria
EWP|ishares msci spain,ishares spain
EWQ|ishares france,ishares msci france index
EWS|ishares msci singapore,ishares singapore
EWT|ishares msci taiwan,ishares taiwan
EWU|ishares msci united kingdom,ishares united kingdom
EWUS|ishares msci united kingdom small cap,ishares united kingdom small cap
EWV|proshares ultrashort japan,proshares ultrashort msci japan
EWW|ishares mexico,ishares msci mexico
EWX|s and p emerging markets small cap,spdr s and p emerging markets small cap,state street spdr s and p emerging markets small cap
EWY|ishares msci south korea,ishares south korea
EWZ|ishares brazil,ishares msci brazil
EWZS|ishares brazil small cap,ishares msci brazil small cap
EXEQ|wedbush returnonleadership large cap,wedbush returnonleadership us large cap
EXI|ishares global industrials
EXPN|horizon expansion leaders
EXUS|nomura focused international,nomura focused international core
EYEG|ab corporate bond
EYES|corgi data and surveillance
EYLD|cambria emerging shareholder yield
EZA|ishares msci south africa index,ishares south africa
EZAI|alphadroid nextgen defensive momentum
EZBC|franklin templeton digital holdings of franklin bitcoin
EZET|franklin ethereum
EZJ|proshares ultra japan,proshares ultra msci japan
EZM|wisdomtree midcap,wisdomtree us midcap
EZMO|alphadroid broad markets momentum
EZPZ|franklin crypto,franklin crypto index
EZRO|alphadroid defensive sector rotation
EZSX|alphadroid sweet 16 stocks and defensive asset rotation
EZU|ishares eurozone,ishares msci eurozone
FAAA|fidelity aaa clo
FAAR|first trust alternative absolute return strategy
FAB|first trust multi cap value alphadex
FAD|first trust multi cap growth alphadex
FAI|first trust bloomberg artificial intelligence
FALN|ishares fallen angels usd bond
FAN|first trust global wind energy
FAPR|ft vest equity buffer april,ft vest us equity buffer april
FARX|frontier asset absolute return
FAS|direxion financial bull 3x
FAUG|ft vest equity buffer august,ft vest us equity buffer august
FAZ|direxion financial bear 3x
FB|proshares s and p 500 dynamic buffer
FBCG|fidelity blue chip growth
FBCV|fidelity blue chip value
FBDC|ft confluence bdc and specialty finance income
FBEQ|franklin equity bitcoin drip,franklin us equity bitcoin drip index
FBL|graniteshares 2x long meta daily
FBND|fidelity total bond
FBOT|fidelity disruptive automation
FBT|first trust amex biotech,first trust amex biotech index
FBTC|fidelity wise origin bitcoin
FBUF|fidelity dynamic buffered equity
FBX|corgi meta 2x daily
FBY|yieldmax meta option income strategy
FBYY|graniteshares yieldboost meta
FCA|first trust china alphadex
FCAL|first trust california municipal high income
FCBD|frontier asset bond,frontier asset core bond
FCEF|first trust income opportunities
FCEX|tradr 2x long fcel daily
FCFY|first trust s and p 500 diversified free cash flow
FCG|first trust natural gas
FCLD|fidelity cloud computing
FCLO|fidelity clo
FCOM|fidelity communication services,fidelity msci communication services index
FCOR|fidelity corporate bond
FCPI|fidelity stocks for inflation
FCSH|federated hermes short duration corporate
FCTE|smi 3fourteen full cycle trend
FCTR|first trust lunt factor rotation,first trust lunt us factor rotation
FCUS|pinnacle focused opportunities
FCVT|first trust ssi strategic convertible securities
FDAT|tactical advantage
FDCF|fidelity disruptive communications
FDD|first trust stoxx european select dividend,first trust stoxx european select dividend index
FDEC|ft vest equity buffer december,ft vest us equity buffer december
FDEM|fidelity emerging markets multifactor
FDEV|fidelity international multifactor
FDG|american century focused dynamic growth
FDHY|fidelity enhanced high yield
FDIG|fidelity crypto industry and digital payments
FDIQ|invesco bloomberg financial data providers
FDIS|fidelity consumer discretionary,fidelity msci consumer discretionary index
FDIV|marketdesk focused dividend,marketdesk focused us dividend
FDL|first trust,first trust morningstar
FDLO|fidelity low volatility factor
FDLS|inspire fidelis multi factor
FDM|first trust dj select microcap
FDMO|fidelity momentum factor
FDN|first trust dj internet,first trust dj internet index
FDND|ft vest dow jones internet and target income
FDNI|first trust dow jones international internet
FDRR|fidelity dividend for rising rates
FDRS|founder led
FDRV|fidelity electric vehicles and future transportation
FDRX|founder led 2x daily
FDT|first trust developed markets ex alphadex,first trust developed markets ex us alphadex
FDTS|first trust developed markets ex small cap alphadex,first trust developed markets ex us small cap alphadex
FDTX|fidelity disruptive technology
FDUS|fidus investment corporation closed end
FDV|federated hermes strategic dividend,federated hermes us strategic dividend
FDVV|fidelity high dividend
FEAC|fidelity enhanced all cap equity,fidelity enhanced us all cap equity
FEBM|ft vest equity max buffer february,ft vest us equity max buffer february
FEBP|pgim s and p 500 buffer 12 february
FEBT|allianzim large cap buffer10 feb,allianzim us large cap buffer10 feb
FEBU|allianzim equity buffer15 uncapped feb,allianzim us equity buffer15 uncapped feb
FEBW|allianzim large cap buffer20 feb,allianzim us large cap buffer20 feb
FECM|first eagle core municipal,first eagle municipal
FEDM|northern esg and climate developed markets ex,northern esg and climate developed markets ex us core
FEGE|first eagle global equity
FEIG|northern esg and climate investment grade corporate,northern esg and climate investment grade corporate core
FELC|fidelity enhanced large cap,fidelity enhanced large cap core
FELG|fidelity enhanced large cap growth
FELV|fidelity enhanced large cap value
FEM|first trust emerging markets alphadex
FEMB|first trust emerging markets local currency bond
FEMD|first eagle mid cap equity
FEMG|fidelity enhanced mid cap growth
FEMR|fidelity enhanced emerging markets
FEMS|first trust emerging markets small cap alphadex
FEMV|fidelity enhanced mid cap value
FENI|fidelity enhanced international
FENY|fidelity energy,fidelity msci energy index
FEOE|first eagle overseas equity
FEP|first trust europe alphadex
FEPI|rex fang and innovation equity premium income
FESC|first eagle small cap equity
FESM|fidelity enhanced small cap,fidelity enhanced small cap core
FETH|fidelity ethereum
FEUS|northern esg and climate large cap,northern esg and climate us large cap core
FEUZ|first trust eurozone alphadex
FEX|first trust large cap alphadex,first trust large cap core alphadex
FEZ|euro stoxx 50,spdr euro stoxx 50,state street spdr euro stoxx 50
FFDI|fidelity fundamental developed international
FFEB|ft vest equity buffer february,ft vest us equity buffer february
FFEM|fidelity fundamental emerging markets
FFF|founders 100
FFGX|fidelity fundamental global ex,fidelity fundamental global ex us
FFIU|uva unconstrained medium term fixed income
FFLC|fidelity fundamental large cap,fidelity fundamental large cap core
FFLG|fidelity fundamental large cap growth
FFLS|future long short
FFLV|fidelity fundamental large cap value
FFLX|first trust flexible income
FFND|one global
FFOG|franklin focused growth
FFOX|fundx future opportunities
FFSM|fidelity fundamental small mid cap
FFTY|capforce ibd 50
FFUT|fidelity managed futures
FGD|first trust dj global select dividend
FGDL|franklin responsibly sourced gold
FGM|first trust germany alphadex
FGRU|t rex 2x long figr daily target
FGSI|ft vest growth strength and target income
FGSM|frontier asset global small cap equity
FHDG|ft vest equity quarterly dynamic buffer,ft vest us equity quarterly dynamic buffer
FHEQ|fidelity hedged equity
FHIL|federated hermes international leaders
FHLC|fidelity health care,fidelity msci health care index
FHYS|federated hermes short duration high yield
FIAT|yieldmax short coin option income strategy
FIAX|nicholas fixed income alternative
FIBT|franklin innovation bitcoin drip,franklin us innovation bitcoin drip index
FICS|first trust international developed capital strength
FID|first trust s and p international dividend aristocrats
FIDI|fidelity international high dividend
FIDU|fidelity industrials,fidelity msci industrials index
FIFT|hcm select 50
FIGB|fidelity investment grade bond
FIGG|leverage 2x long fig daily
FII|rex fang and innovation growth and income
FIIG|first trust intermediate duration investment grade corporate
FIMU|fidelity intermediate municipal income
FINA|fidelity msci north american subset index,fidelity north american subset
FINT|frontier asset total international equity
FINX|global x fintech
FINY|graniteshares yieldboost financials
FISR|fixed income sector rotation,state street fixed income sector rotation
FITE|s and p kensho future security,spdr s and p kensho future security,state street spdr s and p kensho future security
FITZ|fitz gerald must have
FIV|corgi bloomberg 500
FIVA|fidelity international value factor
FIVG|corgi bloomberg 500 growth
FIVV|corgi bloomberg 500 value
FIW|first trust water
FIXD|first trust smith opportunistic fixed income
FIXP|foliobeyond enhanced fixed income premium
FIXT|tcw core plus bond,tcw plus bond
FIXX|leverage 2x long fix daily
FIYY|graniteshares yieldboost 20y treasuries
FIZY|fitz gerald must have and options overlay
FJAN|ft vest equity buffer january,ft vest us equity buffer january
FJP|first trust japan alphadex
FJUL|ft vest equity buffer july,ft vest us equity buffer july
FJUN|ft vest equity buffer june,ft vest us equity buffer june
FKU|first trust united kingdom alphadex
FLAG|global x s and p 500 market leaders top 50,global x s and p 500 us market leaders top 50
FLAO|allianzim equity 6 month floor5 apr oct,allianzim us equity 6 month floor5 apr oct
FLAU|franklin australia,franklin ftse australia
FLAX|franklin asia ex japan,franklin ftse asia ex japan
FLBL|franklin senior loan
FLBR|franklin brazil,franklin ftse brazil
FLCA|franklin canada,franklin ftse canada
FLCB|franklin bond,franklin us core bond
FLCC|federated hermes mdt large cap,federated hermes mdt large cap core
FLCE|frontier asset large cap equity,frontier asset us large cap equity
FLCG|federated hermes mdt large cap growth
FLCH|franklin china,franklin ftse china
FLCO|franklin investment grade corporate
FLCV|federated hermes mdt large cap value
FLDB|fidelity low duration bond
FLDR|fidelity low duration bond factor
FLDZ|trueshares patriot defense
FLEE|franklin europe,franklin ftse europe
FLEL|leverage 2x long flex daily
FLEU|franklin eurozone,franklin ftse eurozone
FLGB|franklin ftse united kingdom,franklin united kingdom
FLGR|franklin ftse germany,franklin germany
FLGV|franklin treasury bond,franklin us treasury bond
FLHY|franklin high yield corporate
FLIA|franklin international aggregate bond
FLIN|franklin ftse india,franklin india
FLJH|franklin ftse japan hedged,franklin japan hedged
FLJJ|allianzim equity 6 month floor5 jan jul,allianzim us equity 6 month floor5 jan jul
FLJP|franklin ftse japan,franklin japan
FLKR|franklin ftse south korea,franklin south korea
FLLA|franklin ftse latin america,franklin latin america
FLMB|franklin municipal green bond
FLMI|franklin dynamic municipal bond
FLMX|franklin ftse mexico,franklin mexico
FLN|first trust latin america alphadex
FLOT|ishares floating rate bond
FLOW|global x cash flow kings 100,global x us cash flow kings 100
FLQL|franklin core us enhanced equity,franklin enhanced equity
FLQM|franklin mid cap multifactor,franklin us mid cap multifactor index
FLQS|franklin small cap multifactor,franklin us small cap multifactor index
FLRG|fidelity multifactor,fidelity us multifactor
FLRN|bloomberg investment grade floating rate,spdr bloomberg investment grade floating rate,state street spdr bloomberg investment grade floating rate
FLRT|pacer aristotle pacific floating rate high income
FLSA|franklin ftse saudi arabia,franklin saudi arabia
FLSP|franklin systematic style premia
FLSW|franklin ftse switzerland,franklin switzerland
FLTB|fidelity limited term bond
FLTR|vaneck ig floating rate
FLTW|franklin ftse taiwan,franklin taiwan
FLUD|franklin ultra short bond
FLV|american century focused large cap value
FLXI|invesco flexible income
FLXN|horizon flexible income
FLXR|tcw flexible income
FLYD|microsectors travel 3x inverse leveraged
FLYT|tradr 2x long fly daily
FLYU|microsectors travel 3x leveraged
FMAG|fidelity magellan
FMAR|ft vest equity buffer march,ft vest us equity buffer march
FMAT|fidelity materials,fidelity msci materials index
FMAY|ft vest equity buffer may,ft vest us equity buffer may
FMB|first trust managed municipal
FMCE|fm compounders equity
FMCX|fm focus equity
FMDE|fidelity enhanced mid cap,fidelity enhanced mid cap core
FMF|first trust managed futures strategy
FMHI|first trust municipal high income
FMIG|fmi global equity
FMKT|free markets
FMNY|first trust new york municipal high income
FMQQ|fmqq next frontier internet
FMTL|first trust indxx critical metals
FMTM|marketdesk focused momentum,marketdesk focused us momentum
FMUB|fidelity municipal bond opportunities
FMUN|fidelity systematic municipal bond,fidelity systematic municipal bond index
FNCL|fidelity financials,fidelity msci financials index
FNDA|schwab fundamental small company,schwab fundamental us small company
FNDB|schwab fundamental broad market,schwab fundamental us broad market
FNDC|schwab fundamental international small equity
FNDE|schwab fundamental emerging markets equity
FNDF|schwab fundamental international equity
FNDX|schwab fundamental large company,schwab fundamental us large company
FNG|leverage 2x long fn daily
FNGG|direxion daily nyse fang bull 2x
FNGS|microsectors fang etns due january 8 2038
FNGU|microsectors fang 3x leveraged etns
FNK|first trust mid cap value alphadex
FNOV|ft vest equity buffer november,ft vest us equity buffer november
FNX|first trust mid cap alphadex,first trust mid cap core alphadex
FNY|first trust mid cap growth alphadex
FOCT|ft vest equity buffer october,ft vest us equity buffer october
FOMG|leverage 2x long form daily
FOPC|frontier asset opportunistic credit
FOTO|tuttle capital pure play photonics
FOWF|pacer solactive whitney future of warfare
FOXY|simplify currency strategy
FPA|first trust asia pacific ex japan alphadex
FPAA|fpa global allocation
FPAG|fpa global equity
FPAS|fpa short duration government
FPE|first trust preferred securities and income
FPEI|first trust institutional preferred securities and income
FPFD|fidelity preferred securities and income
FPSX|leverage 2x long fps daily
FPWR|first trust eip power solutions
FPX|first trust equity opportunities,first trust us equity opportunities
FPXE|first trust ipox europe equity opportunities
FPXI|first trust international equity opportunities
FQAL|fidelity quality factor
FRDM|freedom 100 emerging markets
FREI|fidelity real estate income
FREL|fidelity msci real estate index,fidelity real estate
FRGN|horizon international equity
FRI|first trust s and p reit,first trust s and p reit index
FRIZ|franklin dividend growth
FRNW|fidelity clean energy
FRTY|alger mid cap 40
FRUT|yorkville america mangos plus,yorkville america mangos plus index
FRWD|nomura transformational technologies
FSCC|federated hermes mdt small cap,federated hermes mdt small cap core
FSCS|first trust smid capital strength
FSEC|fidelity investment grade securitized
FSEG|fidelity enhanced small cap growth
FSEP|ft vest equity buffer september,ft vest us equity buffer september
FSEV|fidelity enhanced small cap value
FSGS|first trust smid growth strength
FSIG|first trust limited duration investment grade corporate
FSMB|first trust short duration managed municipal
FSMD|fidelity small mid multifactor
FSML|franklin small cap enhanced
FSOL|fidelity solana
FSPC|first trust bloomberg space economy
FSTA|fidelity consumer staples,fidelity msci consumer staples index
FSTB|fidelity short term bond
FSYD|fidelity sustainable high yield
FSZ|first trust switzerland alphadex
FTA|first trust large cap value alphadex
FTAG|first trust indxx global agriculture
FTBD|fidelity tactical bond
FTBI|first trust balanced income
FTC|first trust large cap growth alphadex
FTCA|franklin california municipal income
FTCB|first trust core investment grade,first trust investment grade
FTCE|first trust new constructs core earnings leaders,first trust new constructs earnings leaders
FTCS|first trust capital strength
FTDS|first trust dividend strength
FTG|fullerthaler behavioral growth
FTGC|first trust global tactical commodity strategy
FTGS|first trust growth strength
FTHB|fis faith income
FTHF|first trust emerging markets human flourishing
FTHI|first trust buywrite income
FTIF|first trust bloomberg inflation sensitive equity
FTKI|first trust small cap buywrite income
FTLS|first trust long short equity
FTMA|franklin massachusetts municipal income
FTMH|franklin municipal high yield
FTMN|franklin minnesota municipal income
FTMS|franklin short term municipal income
FTMU|franklin municipal income
FTN|corgi 5 10 year ig corporate bond,corgi ftse 5 10 year ig corporate bond
FTNJ|franklin new jersey municipal income
FTNY|franklin new york municipal income
FTOH|franklin ohio municipal income
FTPA|franklin pennsylvania municipal income
FTQI|first trust nasdaq buywrite income
FTRB|federated hermes total return bond
FTRI|first trust indxx global natural resources income
FTSD|franklin short duration government,franklin short duration us government
FTSL|first trust senior loan
FTSM|first trust enhanced short maturity
FTWO|strive natural resources and security
FTXG|first trust nasdaq food and beverage
FTXH|first trust nasdaq pharmaceuticals
FTXL|first trust nasdaq semiconductor
FTXN|first trust nasdaq oil and gas
FTXO|first trust nasdaq bank
FTXR|first trust nasdaq transportation
FUMB|first trust ultra short duration municipal
FUND|sprott focus inc closed end
FUSD|federated hermes ultrashort bond
FUSI|american century ultrashort income
FUTG|leverage 2x long futu daily
FUTY|fidelity msci utilities index,fidelity utilities
FV|first trust dorsey wright focus 5
FVAL|fidelity value factor
FVC|first trust dorsey wright dynamic focus 5
FVD|first trust value line dividend,first trust vl dividend
FWD|ab disruptors
FXA|invesco currencyshares australian dollar
FXB|invesco currencyshares british pound sterling
FXC|invesco currencyshares canadian dollar
FXD|first trust cons discret alphadex
FXE|invesco currencyshares euro currency
FXED|sound enhanced fixed income
FXF|invesco currencyshares swiss franc
FXG|first trust cons staples alphadex
FXH|first trust health care alphadex
FXI|ishares china large cap
FXL|first trust technology alphadex
FXN|first trust energy alphadex
FXO|first trust financials alphadex
FXP|proshares ultrashort china 50,proshares ultrashort ftse china 50
FXR|first trust industrials alphadex
FXU|first trust utilities alphadex
FXY|invesco currencyshares japanese yen
FXZ|first trust materials alphadex
FYC|first trust small cap growth alphadex
FYEE|fidelity yield enhanced equity
FYEG|fidelity yield enhanced gold
FYLD|cambria foreign shareholder yield
FYT|first trust small cap value alphadex
FYX|first trust small cap alphadex,first trust small cap core alphadex
GAA|cambria global asset allocation
GABF|gabelli etfs gabelli financial services opportunities
GAEM|simplify gamma emerging market bond
GAIQ|guinness atkinson global innovators class
GAL|global allocation,state street global allocation
GALX|vistashares space supercycle
GAMR|amplify video game leaders
GANZ|tuttle capital thematic
GAPR|ft vest equity moderate buffer april,ft vest us equity moderate buffer april
GARA|guinness atkinson real assets income
GARP|ishares msci usa quality garp,ishares usa quality garp
GARY|mango growth
GASZ|corgi natural gas power and turbines
GATR|gator capital long short
GAUG|ft vest equity moderate buffer august,ft vest us equity moderate buffer august
GAVA|grayscale avalanche staking
GBDC|golub capital bdc inc closed end
GBIL|goldman sachs access treasury 0 1 year
GBND|goldman sachs bond,goldman sachs core bond
GBUG|sprott active gold and silver miners
GCAD|gabelli commercial aerospace and defense
GCAL|goldman sachs dynamic california municipal income
GCB|corgi ftse intermediate government credit bond,corgi intermediate government credit bond
GCC|wisdomtree enhancedcontinuous commodity,wisdomtree enhancedcontinuous commodity index
GCLO|guggenheim investment grade clo
GCOR|goldman sachs access aggregate bond,goldman sachs access us aggregate bond
GCOW|pacer global cash cows dividend
GCPB|goldman sachs core plus bond,goldman sachs plus bond
GCPU|grayscale ai compute
GCSH|guggenheim ultra short income
GDE|wisdomtree efficient gold plus equity strategy
GDEC|ft vest equity moderate buffer december,ft vest us equity moderate buffer december
GDIV|harbor dividend growth leaders
GDLC|grayscale coindesk crypto 5
GDMA|gadsden dynamic multi asset
GDMN|wisdomtree efficient gold plus gold miners strategy
GDOC|goldman sachs future health care equity
GDOG|grayscale dogecoin
GDT|wisdomtree efficient tips plus gold
GDX|vaneck gold miners
GDXD|microsectors gold miners 3x inverse leveraged etns
GDXJ|vaneck junior gold miners
GDXU|microsectors gold miners 3x leveraged
GDXW|roundhill gold miners weeklypay
GDXY|yieldmax gold miners option income strategy
GECC|great elm capital corp closed end
GEEQ|guggenheim enhanced equity income
GEM|goldman sachs activebeta emerging markets equity
GEMD|goldman sachs access emerging markets usd bond
GEME|pacific north of south em equity active
GEMQ|goldman sachs data enhanced emerging markets equity
GEND|genter capital dividend income
GENM|genter capital municipal quality intermediate
GENT|genter capital taxable quality intermediate
GENW|genter capital international dividend
GENZ|vaneck digital native economy
GEQ|cambria global ew 2
GEVC|corgi gev 2x daily
GEVG|leverage 2x long gev daily
GEVX|tradr 2x long gev daily
GEW|cambria global ew
GFEB|ft vest equity moderate buffer february,ft vest us equity moderate buffer february
GFLW|victoryshares free cash flow growth
GFSG|leverage 2x long gfs daily
GGLL|direxion daily googl bull 2x
GGLS|direxion daily googl bear 1x
GGM|ggm macro alignment
GGME|invesco next gen media and gaming
GGOV|ishares global government bond usd hedged active
GGRW|gabelli growth innovators
GGTL|gabelli global technology leaders
GGUS|goldman sachs marketbeta russell 1000 growth equity
GHTA|goose hollow tactical allocation
GHYB|goldman sachs access high yield corporate bond
GHYG|ishares and intl high yield corp bond,ishares us and intl high yield corp bond
GIAX|nicholas global equity and income
GICP|guggenheim core plus bond,guggenheim plus bond
GIEQ|goldman sachs data enhanced international equity
GIGB|goldman sachs access investment grade corporate bond
GIGL|goldman sachs corporate bond
GII|s and p global infrastructure,spdr s and p global infrastructure,state street spdr s and p global infrastructure
GINC|goldman sachs income
GIND|goldman sachs india equity
GINN|goldman sachs innovate equity
GINX|sgi enhanced global income
GISC|guggenheim securitized income
GJAN|ft vest equity moderate buffer january,ft vest us equity moderate buffer january
GJUL|ft vest equity moderate buffer july,ft vest us equity moderate buffer july
GJUN|ft vest equity moderate buffer june,ft vest us equity moderate buffer june
GK|advisorshares gerber kawasaki
GKAT|scharf global opportunity
GLAD|gladstone capital corporation closed end
GLAM|corgi beauty skincare and aesthetics
GLBL|pacer msci world industry advantage,pacer world industry advantage
GLCR|glaciershares nasdaq iceland
GLD|spdr gold
GLDB|idx alternative fiat
GLDM|gold minishares,spdr gold minishares
GLDN|nicholas gold income
GLDU|3x gold
GLIN|vaneck india growth leaders
GLIX|lazard listed infrastructure
GLL|proshares ultrashort gold
GLLD|microsectors gold 3x leveraged etns due january 29 2043
GLNK|grayscale chainlink
GLOF|ishares global equity factor
GLOW|victoryshares westend global equity
GLRY|inspire growth
GLTR|abrdn physical precious metals basket
GLWG|leverage 2x long glw daily
GLX|corgi glxy 2x daily
GLXU|t rex 2x long glxy daily target
GMAC|simplify brookwood global macro
GMAR|ft vest equity moderate buffer march,ft vest us equity moderate buffer march
GMAY|ft vest equity moderate buffer may,ft vest us equity moderate buffer may
GMEC|corgi gme 2x daily
GMEU|t rex 2x long gme daily target
GMEY|yieldmax gme option income strategy
GMF|s and p emerging asia pacific,spdr s and p emerging asia pacific,state street spdr s and p emerging asia pacific
GMIE|gmo international equity class
GMIX|ishares macro alphabeta active
GMMF|ishares government money market
GMNY|goldman sachs dynamic new york municipal income
GMOC|gmo ultra short income
GMOD|gmo dynamic allocation
GMOI|gmo international value
GMOM|cambria global momentum
GMOV|gmo us value,gmo value
GMUB|goldman sachs municipal income
GNMA|ishares gnma bond
GNMX|corgi genomics and precision medicine
GNOM|global x genomics and biotechnology
GNOV|ft vest equity moderate buffer november,ft vest us equity moderate buffer november
GNR|s and p global natural resources,spdr s and p global natural resources,state street spdr s and p global natural resources
GOAU|global go gold and precious metal miners,us global go gold and precious metal miners
GOCT|ft vest equity moderate buffer october,ft vest us equity moderate buffer october
GOEX|global x gold explorers
GOGL|corgi googl 2x daily
GOIB|direxion googl defined income boost
GOLI|defiance gold enhanced options income
GOLS|gabelli opportunities in live and sports
GOLY|strategy gold enhanced yield
GOOL|leverage 2x long googl daily
GOOP|kurv yield premium strategy google
GOOW|roundhill googl weeklypay
GOOX|t rex 2x long alphabet daily target
GOOY|yieldmax googl option income strategy
GOP|subversive congressional republicans trading
GOU|graniteshares 2x long googl daily
GOVI|invesco equal weight 0 30 year treasury
GOVM|ishares 1 10 year treasury bond
GOVT|ishares treasury bond,ishares us treasury bond
GOVZ|ishares 25 year treasury strips bond
GPIQ|goldman sachs nasdaq 100 premium income
GPIX|goldman sachs s and p 500 premium income
GPRF|goldman sachs access preferred stock and hybrid securities
GPT|intelligent alpha atlas
GPTY|yieldmax ai and tech option income,yieldmax ai and technology option income
GPZ|vaneck alternative asset manager
GQGG|gqg global equity
GQGU|gqg equity,gqg us equity
GQI|natixis gateway quality income
GQQQ|astoria quality growth kings,astoria us quality growth kings
GQRE|northern global quality real estate
GRAG|leverage 2x long grab daily
GREK|global x greece,global x msci greece
GRID|first trust nasdaq clean edge smart grid infrastructure
GRIN|victoryshares international free cash flow growth
GRNB|vaneck green bond
GRNI|fundstrat granny shots large cap and income,fundstrat granny shots us large cap and income
GRNJ|fundstrat granny shots small and mid cap,fundstrat granny shots us small and mid cap
GRNY|fundstrat granny shots large cap,fundstrat granny shots us large cap
GROZ|zacks focus growth
GRPM|invesco s and p midcap 400 garp
GRPZ|invesco s and p smallcap 600 garp
GRW|tcw durable growth
GSC|goldman sachs small cap equity
GSCZ|goldman sachs securitized income
GSEE|goldman sachs marketbeta emerging markets equity
GSEF|guidestone funds equity,guidestone funds equity index
GSEP|ft vest equity moderate buffer september,ft vest us equity moderate buffer september
GSEU|goldman sachs activebeta europe equity
GSEW|goldman sachs equal weight large cap equity,goldman sachs equal weight us large cap equity
GSG|ishares gsci commodity indexed
GSGF|guidestone funds growth equity,guidestone funds growth equity index
GSGO|goldman sachs growth opportunities
GSIB|themes global systemically important banks
GSID|goldman sachs marketbeta international equity
GSIE|goldman sachs activebeta international equity
GSJY|goldman sachs activebeta japan equity
GSKH|gsk plc adrhedged
GSLC|goldman sachs activebeta large cap equity,goldman sachs activebeta us large cap equity
GSOL|grayscale solana staking
GSPY|gotham enhanced 500
GSSC|gs activebeta small cap equity,gs activebeta us small cap equity
GSST|goldman sachs ultra short bond
GSUI|grayscale sui staking
GSUS|goldman sachs marketbeta equity,goldman sachs marketbeta us equity
GSVF|guidestone funds value equity,guidestone funds value equity index
GSWO|goldman sachs activebeta world equity
GSXF|guidestone funds international equity,guidestone funds international equity index
GSY|invesco ultra short duration
GTEK|goldman sachs future tech leaders equity,goldman sachs future technology leaders equity
GTIP|goldman sachs access inflation protected usd bond
GTO|invesco total return bond
GTOC|invesco core fixed income,invesco fixed income
GTOH|invesco short duration high yield
GTOP|goldman sachs technology opportunities
GTOQ|invesco high yield systematic bond
GTOS|invesco short duration total return bond
GTPE|goldman sachs msci world private equity return tracker,goldman sachs world private equity return tracker
GTR|wisdomtree target range
GUMI|goldman sachs ultra short municipal income
GUNR|northern global upstream natural resources,northern morningstar global upstream natural resources
GURU|global x guru,global x guru index
GUSA|goldman sachs marketbeta 1000 equity,goldman sachs marketbeta us 1000 equity
GUSE|goldman sachs enhanced equity,goldman sachs enhanced us equity
GUSH|direxion daily s and p oil and gas exp and prod bull 2x
GVAL|cambria global value
GVI|ishares intermediate government credit bond
GVIP|goldman sachs hedge industry vip
GVLE|goldman sachs value opportunities
GVLU|gotham 1000 value
GVUS|goldman sachs marketbeta russell 1000 value equity
GWTT|northern gigawatt,northern us gigawatt
GWX|s and p international small cap,spdr s and p international small cap,state street spdr s and p international small cap
GXC|s and p china,spdr s and p china,state street spdr s and p china
GXDW|global x dorsey wright thematic
GXIG|global x investment grade corporate bond
GXLC|global x 500,global x us 500
GXPC|global x purecap communication services,global x purecap msci communication services
GXPD|global x purecap consumer discretionary,global x purecap msci consumer discretionary
GXPE|global x purecap energy,global x purecap msci energy
GXPS|global x purecap consumer staples,global x purecap msci consumer staples
GXPT|global x purecap information technology,global x purecap msci information technology
GXRP|grayscale xrp
GXUS|goldman sachs marketbeta total international equity
GYLD|arrow dow jones global yield
HACK|amplify cybersecurity
HAIL|s and p kensho smart mobility,spdr s and p kensho smart mobility,state street spdr s and p kensho smart mobility
HAKY|amplify hack cybersecurity covered call
HALX|tuttle capital heavy assets low obsolescence
HAP|vaneck natural resources
HAPI|harbor human capital factor large cap,harbor human capital factor us large cap
HAPS|harbor human capital factor small cap,harbor human capital factor us small cap
HARD|simplify commodities strategy no k 1
HAUG|corgi equities 100 structured buffer august series,corgi us equities 100 structured buffer august series
HAUZ|xtrackers international real estate
HAWG|hcm hedged equity
HAWX|ishares currency hedged acwi ex,ishares currency hedged msci acwi ex us
HBDC|hilton bdc corporate bond
HBIL|harbor short term treasury
HBMX|tuttle capital concentrated memory stack
HBR|canary hbar
HBRD|invesco hybrid bond,invesco us hybrid bond
HBTA|horizon expedition plus
HBTC|fortuna hedged bitcoin
HCMT|direxion hcm tactical enhanced,direxion hcm tactical enhanced us
HCOP|hartford hybrid and credit opportunities
HCOW|amplify cows covered call
HCRB|hartford bond,hartford core bond
HDEF|xtrackers eafe high dividend yield equity,xtrackers msci eafe high dividend yield equity
HDG|proshares hedge replication
HDGE|ranger equity bear bear
HDUS|hartford disciplined equity,hartford disciplined us equity
HDV|ishares core high dividend,ishares high dividend
HEAL|global x healthtech
HECA|hedgeye capital allocation
HECO|galaxy hedged digital asset ecosystem,state street galaxy hedged digital asset ecosystem
HEDG|equable hedged equity
HEDJ|wisdomtree europe hedged equity
HEEM|ishares currency hedged emerging markets,ishares currency hedged msci emerging markets
HEFA|ishares currency hedged eafe,ishares currency hedged msci eafe
HEFT|hedgeye fourth turning
HEGD|swan hedged equity large cap,swan hedged equity us large cap
HELO|jpmorgan hedged equity laddered overlay
HELX|franklin genomic advancements
HEMI|hartford equity premium income
HEQQ|jpmorgan nasdaq hedged equity laddered overlay
HEQT|simplify hedged equity
HERD|pacer cash cows of funds
HERO|global x video games and esports
HERZ|herzfeld credit income inc closed end
HEWJ|ishares currency hedged japan,ishares currency hedged msci japan
HEZU|ishares currency hedged eurozone,ishares currency hedged msci eurozone
HF|dga core plus absolute return,dga plus absolute return
HFA|naa allocation
HFEQ|unlimited hfeq equity long short
HFGM|unlimited hfgm global macro
HFGO|hartford large cap growth
HFIX|nomura high yield total return
HFMF|unlimited hfmf managed futures
HFND|unlimited hfnd multi strategy return tracker
HFSI|hartford strategic income
HFXI|nylim ftse international equity currency neutral,nylim international equity currency neutral
HGER|harbor commodity all weather strategy
HGRO|hedgeye quality growth
HH|corgi ftse high yield corporate bond,corgi high yield corporate bond
HIAI|ai funds high conviction equity ai managed,ai funds high conviction us equity ai managed
HIBL|direxion daily s and p 500 high beta bull 3x
HIBS|direxion daily s and p 500 high beta bear 3x
HIDE|alpha architect high inflation and deflation
HIDV|ab high dividend,ab us high dividend
HIGH|simplify enhanced income
HIMC|corgi hims 2x daily
HIMU|ishares high yield muni active
HIMZ|defiance daily target 2x long hims
HINC|hartford high yield
HIPS|graniteshares hips high income,graniteshares hips us high income
HIS|humilis focused opportunities,humilis us focused opportunities
HISF|first trust high income strategic focus
HIYY|yieldmax hims option income strategy
HJLY|corgi equities 100 structured buffer july series,corgi us equities 100 structured buffer july series
HJUN|corgi equities 100 structured buffer june series,corgi us equities 100 structured buffer june series
HLAL|wahed ftse usa shariah,wahed usa shariah
HLTH|tema healthcare ai
HMAY|corgi equities 100 structured buffer may series,corgi us equities 100 structured buffer may series
HMOP|hartford municipal opportunities
HMYY|graniteshares yieldboost hims
HNDL|strategy nasdaq 7handl,strategy nasdaq 7handl index
HODL|vaneck bitcoin
HODU|direxion daily hood bull 2x
HOID|tuttle rareview humanoid robotics
HOLA|jpmorgan international hedged equity laddered overlay
HOLD|harbor alpha layering
HOMZ|hoya capital housing
HOOC|corgi hood 2x daily
HOOG|leverage 2x long hood daily
HOOW|roundhill hood weeklypay
HOOX|defiance daily target 2x long hood
HOOY|yieldmax hood option income strategy
HOYY|graniteshares yieldboost hood
HPEL|leverage 2x long hpe daily
HQDG|raub brock dividend growth
HQGO|hartford quality growth,hartford us quality growth
HRSK|toews agility hedged risk
HRTS|tema heart and health
HSBH|hsbc holdings plc adrhedged
HSCZ|ishares currency hedged eafe small cap,ishares currency hedged msci eafe small cap
HSEP|corgi equities 100 structured buffer september series,corgi us equities 100 structured buffer september series
HSMV|first trust horizon managed volatility small mid
HTAB|hartford schroders tax aware bond
HTAX|nomura national high yield municipal bond
HTEC|robo global healthcare technology and innovation
HTRB|hartford total return bond
HTUS|hull tactical,hull tactical us
HULL|corgi shipping and global logistics
HUMM|800vdc ai datacenter ecosystem
HUMN|roundhill humanoid robotics
HUSV|first trust horizon managed volatility domestic
HUTG|leverage 2x long hut daily
HVAC|advisorshares hvac and industrials
HWGV|hotchkis and wiley global value
HWHY|hotchkis and wiley high yield
HWIV|hotchkis and wiley international value
HWMV|hotchkis and wiley mid cap value
HWO|hotchkis and wiley opportunities
HWSM|hotchkis and wiley smid cap diversified value
HXA|mast hedgeindex corporate arbitrage
HXC|mast hedgeindex strategic commodities
HXE|mast hedgeindex adaptive equities
HXF|mast hedgeindex managed futures strategy
HYB|lazard high yield,lazard us high yield
HYBB|ishares bb rated corporate bond
HYBI|neos enhanced income credit select
HYBL|blackstone high income,state street blackstone high income
HYBX|tcw high yield bond
HYD|vaneck high yield muni
HYDB|ishares high yield systematic bond
HYDR|global x hydrogen
HYDW|xtrackers low beta high yield bond
HYEM|vaneck emerging markets high yield bond
HYFI|ab high yield
HYFY|lazard hybrid financial income
HYG|ishares iboxx high yield corporate bond
HYGD|microsectors 3x short high yield corporate bond etns
HYGH|ishares interest rate hedged high yield bond
HYGM|amplify hyg high yield 10 target income
HYGU|microsectors 3x long high yield corporate bond etns
HYGV|northern high yield value scored bond
HYGW|ishares hyg premium income
HYHG|proshares high yield interest rate hedged
HYIN|wisdomtree private credit and alternative income
HYLB|xtrackers usd high yield corporate bond
HYLS|first trust tactical high yield
HYMB|nuveen ice high yield municipal bond,spdr nuveen ice high yield municipal bond,state street spdr nuveen ice high yield municipal bond
HYNX|t rex 2x long skhy daily target
HYP|golden eagle dynamic hypergrowth
HYPG|grayscale hyperliquid staking
HYS|pimco 0 5 year high yield corporate bond exchange traded
HYSA|bondbloxx high yield income
HYSD|columbia short duration high yield
HYTI|ft vest high yield and target income
HYTR|counterpoint high yield trend
HYUG|leverage hyundai group
HYUP|xtrackers high beta high yield bond
HYXF|ishares esg advanced high yield corporate bond
HYZD|wisdomtree interest rate hedged high yield bond
IACL|graniteshares 100 autocallable income,graniteshares us 100 autocallable income
IAGG|ishares international aggregate bond
IAI|ishares broker dealers and securities exchanges,ishares us broker dealers and securities exchanges
IAK|ishares insurance,ishares us insurance
IALT|ishares systematic alternatives active
IAPR|innovator international developed power buffer april
IAT|ishares regional banks,ishares us regional banks
IAU|ishares gold
IAUG|innovator international developed power buffer august
IAUI|neos gold high income
IAUM|ishares gold micro
IBAT|ishares energy storage and materials
IBB|ishares biotechnology
IBBQ|invesco nasdaq biotechnology
IBCA|ishares ibonds dec 2035 term corporate
IBCB|ishares ibonds dec 2036 term corporate
IBD|inspire corporate bond
IBDS|ishares ibonds dec 2027 term corporate
IBDT|ishares ibonds dec 2028 term corporate
IBDU|ishares ibonds dec 2029 term corporate
IBDV|ishares ibonds dec 2030 term corporate
IBDW|ishares ibonds dec 2031 term corporate
IBDX|ishares ibonds dec 2032 term corporate
IBDY|ishares ibonds dec 2033 term corporate
IBDZ|ishares ibonds dec 2034 term corporate
IBFR|innovator international developed managed 10 buffer
IBGA|ishares ibonds dec 2044 term treasury
IBGB|ishares ibonds dec 2045 term treasury
IBGC|ishares ibonds dec 2046 term treasury
IBGK|ishares ibonds dec 2054 term treasury
IBGL|ishares ibonds dec 2055 term treasury
IBGM|ishares ibonds dec 2056 term treasury
IBHG|ishares ibonds 2027 term high yield and income
IBHH|ishares ibonds 2028 term high yield and income
IBHI|ishares ibonds 2029 term high yield and income
IBHJ|ishares ibonds 2030 term high yield and income
IBHK|ishares ibonds 2031 term high yield and income
IBHL|ishares ibonds 2032 term high yield and income
IBHM|ishares ibonds 2033 term high yield and income
IBID|ishares ibonds oct 2027 term tips
IBIE|ishares ibonds oct 2028 term tips
IBIF|ishares ibonds oct 2029 term tips
IBIG|ishares ibonds oct 2030 term tips
IBIH|ishares ibonds oct 2031 term tips
IBII|ishares ibonds oct 2032 term tips
IBIJ|ishares ibonds oct 2033 term tips
IBIK|ishares ibonds oct 2034 term tips
IBIL|ishares ibonds oct 2035 term tips
IBIM|ishares ibonds oct 2036 term tips
IBLC|ishares blockchain and tech,ishares blockchain and technology
IBLY|ft vest equity target income plus 0 3 month treasury
IBMP|ishares ibonds dec 2027 term muni bond
IBMQ|ishares ibonds dec 2028 term muni bond
IBMR|ishares ibonds dec 2029 term muni bond
IBMS|ishares ibonds dec 2030 term muni bond
IBMT|ishares ibonds dec 2031 term muni bond
IBMU|ishares ibonds dec 2032 term muni bond
IBMV|ishares ibonds dec 2033 term muni bond
IBMW|ishares ibonds dec 2034 term muni bond
IBMX|ishares ibonds dec 2035 term muni bond
IBND|bloomberg international corporate bond,spdr bloomberg international corporate bond,state street spdr bloomberg international corporate bond
IBOT|vaneck robotics
IBRN|ishares neuroscience and healthcare
IBTG|ishares ibonds dec 2026 term treasury
IBTH|ishares ibonds dec 2027 term treasury
IBTI|ishares ibonds dec 2028 term treasury
IBTJ|ishares ibonds dec 2029 term treasury
IBTK|ishares ibonds dec 2030 term treasury
IBTL|ishares ibonds dec 2031 term treasury
IBTM|ishares ibonds dec 2032 term treasury
IBTO|ishares ibonds dec 2033 term treasury
IBTP|ishares ibonds dec 2034 term treasury
IBTQ|ishares ibonds dec 2035 term treasury
IBTR|ishares ibonds dec 2036 term treasury
IBUF|innovator international developed 10 buffer quarterly
IBUY|amplify online retail
IBX|tradr 2x long ibm daily
ICAP|infrastructure capital equity income
ICF|ishares select reit,ishares select us reit
ICLN|ishares global clean energy
ICLO|invesco aaa clo floating rate note
ICMO|symmetry panoramic international country momentum
ICOM|tema commodity income
ICOP|ishares copper and metals mining
ICOW|pacer developed markets international cash cows 100
ICPI|ishares 0 1 year tips bond
ICPY|tweedy browne international insider value
ICSH|ishares ultra short duration bond active
ICVT|ishares convertible bond
IDEC|innovator international developed power buffer december
IDEF|ishares defense industrials and tech active,ishares defense industrials and technology active
IDEQ|lazard international dynamic equity
IDEV|ishares core msci international developed markets,ishares international developed markets
IDGT|ishares digital infrastructure and real estate,ishares us digital infrastructure and real estate
IDHQ|invesco s and p international developed quality
IDLV|invesco s and p international developed low volatility
IDMO|invesco s and p international developed momentum
IDNA|ishares genomics immunology and healthcare
IDOG|alps international sector dividend dogs
IDRV|ishares self driving ev and tech,ishares self driving ev and technology
IDU|ishares us utilities,ishares utilities
IDUB|aptus international enhanced yield
IDV|ishares international select dividend
IDVO|amplify cwp international enhanced dividend income
IDVY|first trust international rising dividend achievers
IDVZ|pathfinder international quality dividend
IDX|vaneck indonesia,vaneck indonesia index
IDYN|ishares international equity factor rotation active
IEF|ishares 7 10 year treasury bond
IEFA|ishares core msci eafe
IEI|ishares 3 7 year treasury bond
IEMG|ishares core msci emerging markets,ishares emerging markets
IEO|ishares oil and gas exploration and production,ishares us oil and gas exploration and production
IETC|ishares technology independence focused,ishares us tech independence focused,ishares us technology independence focused
IEUR|ishares core msci europe
IEUS|ishares europe small cap,ishares msci europe small cap
IEZ|ishares oil equipment and services,ishares us oil equipment and services
IFEB|innovator international developed power buffer february
IFGL|ishares international developed real estate
IFLN|invesco bloomberg enhanced fallen angels
IFLO|victoryshares international free cash flow
IFLR|innovator international developed managed floor
IFRA|ishares infrastructure,ishares us infrastructure
IFV|first trust dorsey wright international focus 5
IG|principal investment grade corporate active
IGB|corgi ftse us ig corporate bond,corgi ig corporate bond
IGBH|ishares interest rate hedged long term corporate bond
IGCB|tcw corporate bond
IGE|ishares north american natural resources
IGEB|ishares investment grade systematic bond
IGF|ishares global infrastructure
IGGY|ab international growth
IGHG|proshares investment grade interest rate hedged
IGIB|ishares 5 10 year investment grade corporate bond
IGLB|ishares 10 year investment grade corporate bond
IGLD|ft vest gold strategy target income
IGM|ishares expanded tech sector,ishares expanded technology sector
IGOV|ishares international treasury bond
IGPT|invesco ai and next gen software
IGRO|ishares international dividend growth
IGSB|ishares 1 5 year investment grade corporate bond
IGV|ishares expanded tech software sector,ishares expanded technology software sector
IHAK|ishares cybersecurity and tech,ishares cybersecurity and technology
IHDG|wisdomtree international hedged quality dividend growth
IHE|ishares pharmaceutical,ishares us pharmaceutical
IHF|ishares health care providers,ishares us health care providers
IHI|ishares medical devices,ishares us medical devices
IHY|vaneck international high yield bond
IIGD|invesco investment grade defensive
IINC|alki consolidated income
IJAN|innovator international developed power buffer january
IJH|ishares core s and p mid cap,ishares s and p mid cap
IJJ|ishares s and p mid cap 400 value
IJK|ishares s and p mid cap 400 growth
IJR|ishares core s and p small cap,ishares s and p small cap
IJS|ishares s and p smallcap 600 value
IJT|ishares s and p smallcap 600 growth
IJUL|innovator international developed power buffer july
IJUN|innovator international developed power buffer june
ILCG|ishares large cap growth,ishares morningstar large cap growth
ILCV|ishares large cap value,ishares morningstar large cap value
ILDR|first trust innovation leaders
ILF|ishares latin america 40
ILIT|ishares lithium miners and producers
ILOW|ab international low volatility equity
ILS|brookmont catastrophic bond
ILTB|ishares 10 year usd bond,ishares core 10 year usd bond
IMAR|innovator international developed power buffer march
IMAY|innovator international developed power buffer may
IMCB|ishares mid cap,ishares morningstar mid cap
IMCG|ishares mid cap growth,ishares morningstar mid cap growth
IMCV|ishares mid cap value,ishares morningstar mid cap value
IMF|invesco managed futures strategy
IMFL|invesco international developed dynamic multifactor
IMOM|alpha architect international quantitative momentum
IMTB|ishares 5 10 year usd bond,ishares core 5 10 year usd bond
IMTG|invesco agency mbs
IMTM|ishares intl momentum factor,ishares msci intl momentum factor
IMVP|invesco india
INCE|franklin income equity focus
INCM|franklin income focus
INCO|columbia india consumer
IND|xtrackers nifty 500 india
INDA|ishares india,ishares msci india
INDE|matthews india active
INDH|wisdomtree india hedged equity
INDL|direxion daily india bull 2x,direxion daily msci india bull 2x
INDQ|pacer activealpha india quality
INDS|pacer industrial real estate
INDY|ishares india 50
INDZ|vaneck india select
INEQ|columbia international equity income
INFH|defiance daily target 2x long infq
INFL|horizon kinetics inflation beneficiaries
INFO|harbor panagora dynamic large cap,harbor panagora dynamic large cap core
INJC|canary staked inj
INK|ab equity premium income
INKM|income allocation,state street income allocation
INMU|ishares intermediate muni income active
INOV|innovator international developed power buffer november
INQQ|inqq india internet
INRO|ishares industry rotation active,ishares us industry rotation active
INT|corgi intc 2x daily
INTF|ishares international equity factor
INTL|main international
INTM|invesco intermediate municipal
INTW|graniteshares 2x long intc daily
INVG|gmo systematic investment grade credit
INVN|alger russell innovation
INYY|yieldmax intc option income strategy
IOCT|innovator international developed power buffer october
ION|proshares s and p global battery metals,proshares s and p global core battery metals
IONC|corgi ionq 2x daily
IONL|graniteshares 2x long ionq daily
IONX|defiance daily target 2x long ionq
IONZ|defiance daily target 2x short ionq
IOO|ishares global 100
IOPP|simplify tara india opportunities
IOSX|corgi aapl 2x daily
IOYY|graniteshares yieldboost ionq
IPAC|ishares core msci pacific,ishares pacific
IPAV|global x infrastructure development ex,global x infrastructure development ex us
IPAY|amplify digital payments
IPKW|invesco international buyback achievers
IPO|renaissance ipo
IPOS|renaissance capital greenwich
IQDF|northern international quality dividend
IQDG|wisdomtree international quality dividend growth
IQDY|northern international quality dividend dynamic
IQEE|invesco emerging markets enhanced
IQEI|invesco international developed enhanced
IQEL|invesco large cap enhanced,invesco us large cap enhanced
IQES|invesco small cap enhanced,invesco us small cap enhanced
IQGR|astoria international quality growth kings
IQHI|nylim mackay high income
IQLT|ishares intl quality factor,ishares msci intl quality factor
IQM|franklin intelligent machines
IQMM|proshares genius money market
IQQ|ishares nasdaq 100
IQQI|incomeq nasdaq 100 premium income
IQQQ|proshares nasdaq 100 high income
IQSI|nylim candriam international equity
IQSM|nylim candriam mid cap equity,nylim candriam us mid cap equity
IQSU|nylim candriam large cap equity,nylim candriam us large cap equity
IQSZ|invesco global equity net zero
IRE|defiance daily target 2x long iren
IREC|corgi iren 2x daily
IREG|leverage 2x long iren daily
IREX|tradr 2x long iren daily
IREZ|tradr 2x short iren daily
IROC|invesco rochester high yield municipal
IRTR|ishares lifepath retirement
ISBG|incomestkd 1x bitcoin and 1x gold premium
ISCF|ishares international small cap equity factor
ISCG|ishares morningstar small cap growth,ishares small cap growth
ISCV|ishares morningstar small cap value,ishares small cap value
ISEM|incomeq semiconductor premium income
ISEP|innovator international developed power buffer september
ISHG|ishares 1 3 year international treasury bond
ISHP|first trust s network e commerce
ISMD|inspire small mid cap
ISMF|ishares managed futures active
ISMH|xetfs international semiconductor
ISPY|proshares s and p 500 high income
ISRA|vaneck israel
ISRL|defiance ksm israel 120
ISSB|incomestkd 1x stocks and 1x bitcoin premium,incomestkd 1x us stocks and 1x bitcoin premium
ISTB|ishares 1 5 year usd bond,ishares core 1 5 year usd bond
ISTM|ishares strategic metals
ISUL|graniteshares 2x long isrg daily
ISVL|ishares international developed small cap value factor
ISWN|amplify blackswan iswn
ITA|ishares aerospace and defense,ishares us aerospace and defense
ITAN|sparkline intangible value
ITB|ishares us home construction
ITDB|ishares lifepath target date 2030
ITDC|ishares lifepath target date 2035
ITDD|ishares lifepath target date 2040
ITDE|ishares lifepath target date 2045
ITDF|ishares lifepath target date 2050
ITDG|ishares lifepath target date 2055
ITDH|ishares lifepath target date 2060
ITDI|ishares lifepath target date 2065
ITDJ|ishares lifepath target date 2070
ITEQ|amplify bluestar israel technology
ITM|vaneck intermediate muni
ITOT|ishares core s and p total us stock market,ishares s and p total stock market
ITWO|proshares russell 2000 high income
IUS|invesco rafi strategic,invesco rafi strategic us
IUSB|ishares core universal usd bond,ishares universal usd bond
IUSG|ishares core s and p us growth,ishares s and p growth
IUSV|ishares core s and p us value,ishares s and p value
IVAL|alpha architect international quantitative value
IVE|ishares s and p 500 value
IVEA|dan ives wedbush ai autocallable income
IVEP|dan ives wedbush ai power and infrastructure
IVES|dan ives wedbush ai revolution
IVLU|ishares intl value factor,ishares msci intl value factor
IVOG|vanguard s and p mid cap 400 growth
IVOL|quadratic interest rate volatility and inflation hedge
IVOO|vanguard s and p mid cap 400
IVOV|vanguard s and p mid cap 400 value
IVSI|applied finance ivs international large
IVSS|applied finance ivs smid,applied finance ivs us smid
IVSX|applied finance ivs international smid
IVV|ishares core s and p 500
IVVB|ishares large cap deep quarterly laddered
IVVM|ishares large cap moderate quarterly laddered
IVVW|ishares ivv premium income
IVW|ishares s and p 500 growth
IWB|ishares russell 1000
IWC|ishares microcap
IWD|ishares russell 1000 value,ishares russell 1000 value index
IWF|ishares russell 1000 growth
IWFG|nylim winslow focused large cap growth
IWL|ishares russell top 200
IWLG|nylim winslow large cap growth
IWM|ishares russell 2000,ishares russell 2000 index
IWMI|neos russell 2000 high income
IWMW|ishares iwm premium income
IWMY|defiance r2000 weekly distribution
IWN|ishares russell 2000 value
IWO|ishares russell 2000 growth
IWP|ishares russell midcap growth
IWR|ishares russell mid cap
IWS|ishares russell mid cap value
IWV|ishares russell 3000
IWX|ishares russell top 200 value
IWY|ishares russell top 200 growth
IXC|ishares global energy
IXG|ishares global financial
IXJ|ishares global healthcare
IXN|ishares global tech,ishares global technology
IXP|ishares global comm services
IXUS|ishares core msci total international stock,ishares total international stock
IYC|ishares consumer discretionary,ishares us consumer discretionary
IYE|ishares energy,ishares us energy
IYF|ishares financial,ishares us financial
IYG|ishares financial services,ishares us financial services
IYH|ishares healthcare,ishares us healthcare
IYJ|ishares industrials,ishares us industrials
IYK|ishares consumer staples,ishares us consumer staples
IYLD|ishares morningstar multi asset income,ishares multi asset income
IYM|ishares basic materials,ishares us basic materials
IYR|ishares real estate,ishares us real estate
IYRI|neos real estate high income
IYT|ishares transportation,ishares us transportation
IYW|ishares dow jones technology sector,ishares dow jones us technology sector index
IYY|ishares dow jones,ishares dow jones us
IYZ|ishares telecommunications,ishares us telecommunications
IZRL|ark israel innovative technology
JA|janus henderson aa a clo
JAAA|janus henderson aaa clo
JABS|janus henderson asset backed securities
JADB|aptus january deep buffer
JADE|jpmorgan active developing markets equity
JAJL|innovator equity defined protection 6mo jan jul
JALL|jpmorgan all country research enhanced equity
JANB|aptus january buffer
JANH|innovator premium income 20 barrier january
JANI|allianzim international equity buffer15 uncapped jan
JANJ|innovator premium income 30 barrier january
JANM|ft vest equity max buffer january,ft vest us equity max buffer january
JANP|pgim s and p 500 buffer 12 january
JANT|allianzim large cap buffer10 jan,allianzim us large cap buffer10 jan
JANU|allianzim equity buffer15 uncapped jan,allianzim us equity buffer15 uncapped jan
JANW|allianzim large cap buffer20 jan,allianzim us large cap buffer20 jan
JAPN|horizon kinetics japan owner operator
JAVA|jpmorgan active value
JBAI|bitwise janus henderson ai infrastructure credit
JBBB|janus henderson b bbb clo
JBLG|leverage 2x long jbl daily
JBND|jpmorgan active bond
JCAL|jpmorgan california tax free bond
JCHI|jpmorgan active china
JCPB|jpmorgan core plus bond,jpmorgan plus bond
JCPI|jpmorgan inflation managed bond
JDIV|jpmorgan dividend leaders
JDOC|jpmorgan healthcare leaders
JDST|direxion daily junior gold miners bear 2x,direxion daily junior gold miners index bear 2x
JDVI|john hancock disciplined value international select
JDVL|john hancock disciplined value select
JDVM|john hancock disciplined value mid cap select
JEDI|defiance drone and modern warfare
JELH|janus henderson equity linked high income
JELM|janus henderson equity linked moderate income
JEMA|jpmorgan activebuilders emerging markets equity
JEMB|janus henderson emerging markets debt hard currency
JEMP|johcm emerging markets
JEPI|jpmorgan equity premium income
JEPQ|jpmorgan nasdaq equity premium income
JETD|max airlines 3x inverse leveraged etns
JETS|global jets,us global jets
JETU|max airlines 3x leveraged etns
JFLI|jpmorgan flexible income
JFLX|jpmorgan flexible debt
JGLO|jpmorgan global select equity
JGRO|jpmorgan active growth
JGRW|jensen quality growth
JHAC|john hancock fundamental all cap,john hancock fundamental all cap core
JHAI|janus henderson global artificial intelligence
JHCB|john hancock corporate bond
JHCP|john hancock core plus bond,john hancock plus bond
JHCR|john hancock bond,john hancock core bond
JHDG|john hancock hedged equity
JHDV|john hancock high dividend,john hancock us high dividend
JHEM|john hancock multifactor emerging markets
JHHY|john hancock high yield
JHID|john hancock international high dividend
JHLN|john hancock global senior loan
JHMB|john hancock mortgage backed securities
JHMC|john hancock multi asset credit
JHMD|john hancock multifactor developed international
JHML|john hancock multifactor large cap
JHMM|john hancock multifactor mid cap
JHMU|john hancock dynamic municipal bond
JHPI|john hancock preferred income
JHSC|john hancock multifactor small cap
JIDE|jpmorgan international dynamic
JIDG|john hancock international dynamic growth select
JIG|jpmorgan international growth
JIII|janus henderson income
JINT|janus henderson international alpha,janus henderson international core alpha
JIRE|jpmorgan international research enhanced equity
JIVE|jpmorgan international value
JLCO|john hancock large cap opportunities
JLQD|janus henderson corporate bond
JLVP|jpmorgan large cap value plus,jpmorgan us large cap value plus
JMBS|janus henderson mortgage backed securities
JMEE|jpmorgan small and mid cap enhanced equity
JMHI|jpmorgan high yield municipal
JMID|janus henderson mid cap growth alpha
JMMF|jpmorgan 100 treasury securities money market,jpmorgan 100 us treasury securities money market
JMOM|jpmorgan momentum factor,jpmorgan us momentum factor
JMSI|jpmorgan sustainable municipal income
JMST|jpmorgan ultra short municipal income
JMTG|jpmorgan mortgage backed securities
JMUB|jpmorgan municipal
JNEU|allianzim equity buffer15 uncapped june,allianzim us equity buffer15 uncapped june
JNK|bloomberg high yield bond,spdr bloomberg high yield bond,state street spdr bloomberg high yield bond
JNUG|direxion daily junior gold miners bull 2x,direxion daily junior gold miners index bull 2x
JOBC|corgi joby 2x daily
JOBX|tradr 2x long joby daily
JOET|virtus nyse terranova quality momentum,virtus nyse terranova us quality momentum
JOHI|johcm international opportunities
JOJO|atac credit rotation
JOUL|corgi high voltage grid equipment
JOYT|jpmorgan equity and options total return
JPAN|matthews japan active
JPEF|jpmorgan equity focus
JPEM|jpmorgan diversified return emerging markets equity
JPFP|jpmorgan managed futures plus
JPHY|jpmorgan active high yield
JPIB|jpmorgan international bond opportunities
JPIE|jpmorgan income
JPIN|jpmorgan diversified return international equity
JPLD|jpmorgan limited duration bond
JPMB|jpmorgan active usd emerging markets bond
JPME|jpmorgan diversified return mid cap equity,jpmorgan diversified return us mid cap equity
JPND|microsectors 3x short japan etns
JPNU|microsectors 3x long japan etns
JPO|yieldmax jp option income strategy
JPRE|jpmorgan realty income
JPRF|jpmorgan preferred and income securities
JPSE|jpmorgan diversified return small cap equity,jpmorgan diversified return us small cap equity
JPST|jpmorgan ultra short income
JPSV|jpmorgan active small cap value
JPUS|jpmorgan diversified return equity,jpmorgan diversified return us equity
JPXN|ishares jpx nikkei 400
JPY|lazard japanese equity
JQTY|jensen quality,jensen us quality index
JQUA|jpmorgan quality factor,jpmorgan us quality factor
JSCP|jpmorgan short duration core plus,jpmorgan short duration plus
JSI|janus henderson securitized income
JSMD|janus henderson small mid cap growth alpha
JSML|janus henderson small cap growth alpha
JSTC|adasina social justice all cap global
JTEK|jpmorgan technology leaders,jpmorgan us tech leaders,jpmorgan us technology leaders
JTNY|jpmorgan new york tax free bond
JUCY|aptus enhanced yield
JUDB|aptus july deep buffer
JUDO|janus henderson equity enhanced income,janus henderson us equity enhanced income
JULB|aptus july buffer
JULC|corgi equities 10 structured buffer july series,corgi us equities 10 structured buffer july series
JULH|innovator premium income 20 barrier july
JULI|allianzim international equity buffer15 uncapped jul
JULJ|innovator premium income 30 barrier july
JULM|ft vest equity max buffer july,ft vest us equity max buffer july
JULP|pgim s and p 500 buffer 12 july
JULT|allianzim large cap buffer10 jul,allianzim us large cap buffer10 jul
JULU|allianzim equity buffer15 uncapped jul,allianzim us equity buffer15 uncapped jul
JULV|vaneck equity buffer july,vaneck us equity buffer july
JULW|allianzim large cap buffer20 jul,allianzim us large cap buffer20 jul
JUNC|corgi equities 10 structured buffer june series,corgi us equities 10 structured buffer june series
JUNM|ft vest equity max buffer june,ft vest us equity max buffer june
JUNP|pgim s and p 500 buffer 12 june
JUNT|allianzim large cap buffer10 jun,allianzim us large cap buffer10 jun
JUNW|allianzim large cap buffer20 jun,allianzim us large cap buffer20 jun
JUSA|jpmorgan research enhanced large cap,jpmorgan us research enhanced large cap
JUST|goldman sachs just large cap equity,goldman sachs just us large cap equity
JVAL|jpmorgan us value factor,jpmorgan value factor
JXI|ishares global utilities
JXX|janus henderson transformational growth
KAIT|kraneshares asia ai technology
KAMO|kensington credit opportunities
KAPR|innovator small cap power buffer april,innovator us small cap power buffer april
KARS|kraneshares electric vehicles and future mobility,kraneshares electric vehicles and future mobility index
KATT|t rex 2x long purr daily target
KAUG|innovator small cap power buffer august,innovator us small cap power buffer august
KBA|kraneshares bosera china a 50 connect,kraneshares bosera msci china a 50 connect index
KBE|s and p bank,spdr s and p bank,state street spdr s and p bank
KBFR|innovator small cap managed 10 buffer,innovator us small cap managed 10 buffer
KBTY|guinness atkinson k beauty
KBUF|kraneshares 90 kweb defined outcome january 2027
KBWB|invesco kbw bank
KBWD|invesco kbw high dividend yield financial
KBWP|invesco kbw property and casualty insurance
KBWY|invesco kbw premium yield equity reit
KCCA|kraneshares california carbon allowance strategy
KCE|s and p capital markets,spdr s and p capital markets,state street spdr s and p capital markets
KCHP|kick korea semiconductor,kick korea semiconductor index
KCOP|kurv copper and mining enhanced income
KCSH|kraneshares sustainable ultra short duration,kraneshares sustainable ultra short duration index
KDEC|innovator small cap power buffer december,innovator us small cap power buffer december
KDEF|plus korea defense industry,plus korea defense industry index
KDRN|kingsbarn tactical bond
KDVD|keeley dividend
KEAT|keating active
KEI|kayne energy equity
KEMX|kraneshares emerging markets ex china,kraneshares msci emerging markets ex china index
KEO|kurv equity option income
KEYG|leverage 2x long keys daily
KEYX|corgi keys 2x daily
KFEB|innovator small cap power buffer february,innovator us small cap power buffer february
KGLD|kurv gold enhanced income
KGRD|kayne power equity
KGRN|kraneshares china clean technology,kraneshares msci china clean technology index
KHPI|kensington hedged premium income
KIE|s and p insurance,spdr s and p insurance,state street spdr s and p insurance
KIQQ|kraneshares insperex nasdaq dynamic buffered high income
KJAN|innovator small cap power buffer january,innovator us small cap power buffer january
KJUL|innovator small cap power buffer july,innovator us small cap power buffer july
KJUN|innovator small cap power buffer june,innovator us small cap power buffer june
KLAG|leverage 2x long klac daily
KLIP|kraneshares kweb covered call strategy
KLMN|invesco msci north america climate,invesco north america climate
KLMT|invesco global climate 500,invesco msci global climate 500
KMAR|innovator small cap power buffer march,innovator us small cap power buffer march
KMAY|innovator small cap power buffer may,innovator us small cap power buffer may
KMCA|plus korea manufacturing alliance,plus korea manufacturing core alliance index
KMEM|kurv memory select
KMID|virtus kar mid cap
KMLM|kraneshares mount lucas managed futures index strategy,kraneshares mount lucas managed futures strategy
KNCT|invesco next gen connectivity
KNG|ft vest s and p 500 dividend aristocrats target income
KNGZ|first trust s and p 500 diversified dividend aristocrats
KNO|axs knowledge leaders
KNOV|innovator small cap power buffer november,innovator us small cap power buffer november
KNOW|fundamentals first
KNRG|simplify kayne anderson energy and infrastructure credit
KOCT|innovator small cap power buffer october,innovator us small cap power buffer october
KOID|kraneshares global humanoid robotics and physical ai,kraneshares global humanoid robotics and physical ai index
KOKU|xtrackers kokusai equity,xtrackers msci kokusai equity
KOLD|proshares ultrashort bloomberg natural gas
KOMP|s and p kensho new economies composite,spdr s and p kensho new economies composite,state street spdr s and p kensho new economies composite
KONG|formidable fortress
KOOL|north shore equity rotation
KORP|american century diversified corporate bond
KORU|direxion daily south korea bull 3x
KPHO|kraneshares dragon capital growth of vietnam,kraneshares dragon capital growth of vietnam index
KPO|kensington premium opportunities
KPRO|kraneshares 100 kweb defined outcome january 2027
KQQQ|kurv technology titans select
KRBN|kraneshares global carbon strategy
KRE|s and p regional banking,spdr s and p regional banking,state street spdr s and p regional banking
KROP|global x agtech and food innovation
KRWX|corgi south korea 2x daily
KRYP|proshares coindesk 20 crypto
KSA|ishares msci saudi arabia,ishares saudi arabia
KSEP|innovator small cap power buffer september,innovator us small cap power buffer september
KSLV|kurv silver enhanced income
KSPY|kraneshares hedgeye hedged equity,kraneshares hedgeye hedged equity index
KSTR|kraneshares china technology and semiconductor star 50,kraneshares china technology and semiconductor star 50 index
KTEC|kraneshares hang seng tech index,kraneshares hang seng technology,kraneshares hang seng technology index
KTUP|t rex 2x long ktos daily target
KURE|kraneshares all china health care,kraneshares msci all china health care index
KVLE|kraneshares value line dynamic dividend equity,kraneshares value line dynamic dividend equity index
KWEB|kraneshares csi china internet
KWH|gmo power infrastructure
KWIN|kraneshares wahed alternative income,kraneshares wahed alternative income index
KWT|ishares kuwait,ishares msci kuwait
KXI|ishares global consumer staples
KYC|corgi digital banking and fintech infrastructure
KYLD|kurv high income
LABD|direxion daily s and p biotech bear 3x
LABU|direxion daily s and p biotech bull 3x
LABX|tradr 2x long alab daily
LADM|pacer swan sos laddered moderate
LALT|first trust multi strategy alternative
LAPR|innovator premium income 15 buffer april
LASC|corgi lasr 2x daily
LATR|corgi buy now pay later
LAZR|tema photonics and optical
LBAY|leatherback long short alternative yield
LBO|whitewolf publicly listed private equity
LBOX|graniteshares short term box
LCAP|principal capital appreciation select
LCDS|jpmorgan fundamental data science large,jpmorgan fundamental data science large core
LCF|touchstone large cap focused,touchstone us large cap focused
LCIV|logan capital international
LCLG|logan capital large cap growth
LCO|logiq contrarian opportunities
LCOW|pacer s and p 500 quality fcf aristocrats
LCR|leuthold core
LCTD|ishares world ex carbon transition readiness aware active,ishares world ex us carbon transition readiness aware active
LCTO|kurv large cap taxoptimized,kurv us large cap taxoptimized
LCTU|ishares carbon transition readiness aware active,ishares us carbon transition readiness aware active
LDDR|lifex 2035 income bucket
LDEM|ishares esg em leaders,ishares esg msci em leaders
LDRC|ishares ibonds 1 5 year corporate ladder
LDRH|ishares ibonds 1 5 year high yield and income ladder
LDRI|ishares ibonds 1 5 year tips ladder
LDRT|ishares ibonds 1 5 year treasury ladder
LDRX|sgi enhanced market leaders
LDSF|first trust low duration strategic focus
LDUR|pimco enhanced low duration active exchange traded
LEGR|first trust indxx innovative transaction and process
LEMB|ishares jp morgan em local currency bond
LEND|sei high yield bond and alternative credit
LENS|sarmaya thematic
LEUX|tradr 2x long leu daily
LEXI|alexis practical tactical
LFAI|lifex 2050 longevity income
LFAO|lifex 2055 longevity income
LFAW|lifex 2060 longevity income
LFBE|lifex 2065 longevity income
LFDR|lifex durable income
LFEQ|vaneck long flat trend
LFGY|yieldmax crypto industry and tech option income,yieldmax crypto industry and technology option income
LFSC|f m emerald life sciences innovation
LGDS|jpmorgan fundamental data science large growth
LGDX|intech s and p large cap diversified alpha
LGH|hcm defender 500,hcm defender 500 index
LGLV|large cap low volatility,spdr large cap low volatility,state street spdr us large cap low volatility index
LGOV|first trust long duration opportunities
LGRO|level four large cap growth active
LIAE|lifex 2050 inflation protected longevity income
LIAM|lifex 2055 inflation protected longevity income
LIAU|lifex 2060 inflation protected longevity income
LIBD|lifex 2065 inflation protected longevity income
LIFT|lifex 2028 income bucket
LIGB|corgi 10 year ig corporate bond,corgi ftse 10 year ig corporate bond
LINT|direxion daily intc bull 2x
LIT|global x lithium and battery tech,global x lithium and battery technology
LITC|corgi lite 2x daily
LITG|leverage 2x long lite daily
LITL|simplify piper sandler small cap plus income,simplify piper sandler us small cap plus income
LITP|sprott lithium miners
LITU|t rex 2x long lite daily target
LITX|tradr 2x long lite daily
LITZ|tradr 2x short lite daily
LJAN|innovator premium income 15 buffer january
LJUL|innovator premium income 15 buffer july
LKOR|northern credit scored long corporate bond,northern credit scored us long corporate bond
LLDR|global x long term treasury ladder
LLMA|global x llm
LLYX|defiance daily target 2x long lly
LMBS|first trust low duration opportunities
LMTL|direxion daily lmt bull 2x
LMUB|ishares long term national muni bond
LNGX|global x natural gas,global x us natural gas
LNOK|defiance daily target 2x long nok
LO|corgi bloomberg low volatility,corgi bloomberg us low volatility
LOCT|innovator premium income 15 buffer october
LODI|aam slc low duration income
LOFD|direxion daily spacex bear 2x
LOFF|direxion daily spacex bull 2x
LOGO|alpha brands consumption leaders
LOHA|roundhill halo
LONZ|pimco senior loan and short term active
LOTI|liberty one tactical income
LOUP|innovator deepwater frontier tech,innovator deepwater frontier technology
LOWV|ab low volatility equity,ab us low volatility equity
LPRE|long pond real estate select
LPSV|lone peak smid value
LQAI|lg qraft ai powered large cap,lg qraft ai powered us large cap core
LQD|ishares iboxx investment grade corporate bond
LQDB|ishares bbb rated corporate bond
LQDD|microsectors 3x short investment grade corporate bond etns
LQDH|ishares interest rate hedged corporate bond
LQDI|ishares inflation hedged corporate bond
LQDM|amplify lqd investment grade 12 target income
LQDU|microsectors 3x long investment grade corporate bond etns
LQDW|ishares lqd premium income
LQID|kurv enhanced short maturity
LQTI|ft vest investment grade and target income
LRCC|corgi lrcx 2x daily
LRCU|tradr 2x long lrcx daily
LRGC|ab large cap strategic equities,ab us large cap strategic equities
LRGE|clearbridge large cap growth select
LRGF|ishares equity factor,ishares us equity factor
LRGG|nomura focused large growth
LRND|nylim large cap r and d leaders,nylim us large cap r and d leaders
LRNX|corgi lrn 2x daily
LRNZ|trueshares technology ai and deep learning
LSAF|leadershares alphafactor equity,leadershares alphafactor us core equity
LSAT|leadershares alphafactor tactical focused
LSCP|natixis loomis sayles dynamic core plus,natixis loomis sayles dynamic plus
LSEQ|harbor long short equity
LSGR|natixis loomis sayles focused growth
LST|leuthold select industries
LSTB|natixis loomis sayles total return bond
LSVD|lsv disciplined value
LTAX|nomura tax free usa
LTB|corgi 20 year treasury bond,corgi ftse 20 year us treasury bond
LTCC|canary litecoin
LTEQ|equity partners
LTL|proshares ultra communication services
LTPZ|pimco 15 year tips exchange traded,pimco 15 year us tips index exchange traded
LTTI|ft vest 20 year treasury and target income
LULG|leverage 2x long lulu daily
LUMA|kraneshares photonic and optical
LUNC|longnook uncommon compounders
LUNL|defiance daily target 2x long lunr
LVDS|jpmorgan fundamental data science large value
LVHD|franklin low volatility high dividend,franklin us low volatility high dividend index
LVHI|franklin international low volatility high dividend,franklin international low volatility high dividend index
LVIG|longview advantage fixed income
LVLN|s and p leveraged loan,spdr s and p leveraged loan,state street spdr s and p leveraged loan
LWLX|tradr 2x long lwlg daily
LYLD|cambria large cap shareholder yield
LYR|lyrical us value equity,lyrical value equity
LYRI|lyrical international value equity
LYTE|roundhill photonics and optics
MAAY|graniteshares yieldboost mara
MADE|ishares manufacturing,ishares us manufacturing
MAGA|truth social america first
MAGG|madison aggregate bond
MAGP|roundhill magnificent seven plus
MAGS|roundhill magnificent seven
MAGX|roundhill daily 2x long magnificent seven
MAGY|roundhill magnificent seven covered call
MAMB|monarch ambassador income,monarch ambassador income index
MANI|man active income
MARM|ft vest equity max buffer march,ft vest us equity max buffer march
MARO|yieldmax mara option income strategy
MARS|roundhill space and technology
MART|allianzim large cap buffer10 mar,allianzim us large cap buffer10 mar
MARU|allianzim equity buffer15 uncapped mar,allianzim us equity buffer15 uncapped mar
MARW|allianzim large cap buffer20 mar,allianzim us large cap buffer20 mar
MATE|man active trend enhanced
MATR|harbor multi asset explorer
MAVF|matrix advisors value
MAXI|simplify bitcoin strategy
MAXJ|ishares large cap max buffer jun
MAYC|corgi equities 10 structured buffer may series,corgi us equities 10 structured buffer may series
MAYM|ft vest equity max buffer may,ft vest us equity max buffer may
MAYP|pgim s and p 500 buffer 12 may
MAYT|allianzim large cap buffer10 may,allianzim us large cap buffer10 may
MAYU|allianzim equity buffer15 uncapped may,allianzim us equity buffer15 uncapped may
MAYW|allianzim large cap buffer20 may,allianzim us large cap buffer20 may
MBB|ishares mbs
MBBA|ishares mortgage backed securities active
MBBB|vaneck moodys analytics bbb corporate bond
MBCE|monarch blue chips elite,monarch blue chips elite index
MBND|nuveen municipal bond,state street nuveen municipal bond
MBOX|freedom day dividend
MBS|angel oak mortgage backed securities
MBSD|northern disciplined duration mbs
MBSF|regan floating rate mbs
MBSX|regan fixed rate mbs
MCA|corgi bloomberg mid cap,corgi bloomberg us mid cap
MCDS|jpmorgan fundamental data science mid,jpmorgan fundamental data science mid core
MCH|matthews china active
MCHG|leverage 2x long mchp daily
MCHI|ishares china,ishares msci china
MCHS|matthews china innovators active
MCOW|pacer s and p midcap 400 quality fcf aristocrats
MCVT|miller convertible total return
MDAA|myriad dynamic asset allocation
MDCR|pacer swan sos moderate december
MDEV|first trust indxx medical devices
MDIV|multi asset diversified income,multi asset diversified income index
MDLV|morgan dempsey large cap value
MDPL|monarch dividend plus,monarch dividend plus index
MDST|westwood salient enhanced midstream income
MDY|s and p midcap 400,spdr s and p midcap 400,state street spdr s and p midcap 400
MDYG|s and p 400 mid cap growth,spdr s and p 400 mid cap growth,state street spdr s and p 400 mid cap growth
MDYV|s and p 400 mid cap value,spdr s and p 400 mid cap value,state street spdr s and p 400 mid cap value
MEA|graniteshares autocallable meta
MEAR|ishares short maturity municipal bond active
MEDI|harbor health care
MEDX|horizon kinetics medical
MEGX|corgi mega cap growth 2x daily,corgi us mega cap growth 2x daily
MEIB|direxion meta defined income boost
MEM|matthews emerging markets equity active
MEMA|man active emerging markets alternative
MEME|roundhill meme stock
MEMS|matthews emerging markets discovery active
MEMT|tradr triple threat 2x long memory daily
MEMX|matthews emerging markets ex china active
METD|direxion daily meta bear 1x
METG|leverage 2x long meta daily
METL|sprott active metals and miners
METQ|tradr 2x short meta daily
METU|direxion daily meta bull 2x
METV|roundhill metaverse
METW|roundhill meta weeklypay
MEXX|direxion daily mexico bull 3x,direxion daily msci mexico bull 3x
MFDX|pimco rafi dynamic multi factor international equity
MFEM|pimco rafi dynamic multi factor emerging markets equity
MFIC|midcap financial investment corporation closed end
MFIG|motley fool innovative growth
MFIX|nomura strategic income
MFLX|first trust flexible municipal high income
MFMO|motley fool momentum factor
MFSB|mfs active core plus bond,mfs active plus bond
MFSD|mfs active short duration income
MFSG|mfs active growth
MFSI|mfs active international
MFSM|mfs active intermediate muni bond
MFSV|mfs active value
MFSX|mfs active short muni bond
MFUL|mindful conservative
MFUS|pimco rafi dynamic multi factor equity,pimco rafi dynamic multi factor us equity
MFUT|cambria chesapeake pure trend
MFVL|motley fool value factor
MGC|vanguard mega cap,vanguard morningstar mega cap
MGIN|man active global infrastructure
MGK|vanguard mega cap growth,vanguard morningstar mega cap growth
MGMT|ballast small mid cap
MGOL|leverage mangos
MGOV|first trust intermediate government opportunities
MGV|vanguard mega cap value,vanguard morningstar mega cap value
MHIG|milliman healthcare inflation guard
MHIP|milliman healthcare inflation plus
MHX|corgi mara 2x daily
MHY|man active high yield
MIC|corgi mu 2x daily
MIDE|xtrackers s and p midcap 400 scored and screened
MIDU|direxion mid cap bull 3x
MIG|vaneck moodys analytics ig corporate bond
MIGO|mig core
MILK|pacer cash cows bond,pacer us cash cows bond
MILN|global x millennial consumer
MINN|mairs and power minnesota municipal bond
MINO|pimco municipal income opportunities active exchange traded
MINT|pimco enhanced short maturity active exchange traded
MINV|matthews asia innovators active
MINY|yieldmax strategic metals and mining option income
MISL|first trust indxx aerospace and defense
MIVL|mfs active international value
MJ|amplify alternative harvest
MJSC|mufg japan small cap active
MJUN|pacer swan sos moderate june
MKOR|matthews korea active
MKTN|federated hermes mdt market neutral
MLCC|global x mlcc and electronic components
MLDR|global x intermediate term treasury ladder
MLN|vaneck long muni
MLPA|global x mlp
MLPD|global x mlp and energy infrastructure covered call
MLPI|neos mlp and energy infrastructure high income
MLPX|global x mlp and energy infrastructure
MLRG|ishares msci usa,ishares usa
MLRX|ishares msci usa select screened,ishares usa select screened
MMAR|pacer swan sos moderate march
MMAX|ishares large cap max buffer mar
MMCA|nylim mackay california muni intermediate
MMF|corgi money market
MMHI|nylim mackay muni high income
MMID|mfs active mid cap
MMIN|nylim mackay muni insured
MMIT|nylim mackay muni intermediate
MMK|prime money market,state street prime money market
MMKT|texas capital government money market
MMMA|nylim mackay muni allocation
MMSC|first trust multi manager small cap opportunities
MMSD|nylim mackay muni short duration
MMTM|s and p 1500 momentum tilt,spdr s and p 1500 momentum tilt,state street spdr s and p 1500 momentum tilt
MN|corgi mangos
MNA|nylim merger arbitrage
MNBD|alps bbh intermediate municipal bond
MNGB|yorkville america 2x inverse mangos plus daily target
MNGU|microsectors 3x long mangos ex private companies etns
MNGZ|yorkville america 2x long mangos plus daily target
MNSX|corgi mnst 2x daily
MNZL|manzil russell halal usa broad market
MOAT|vaneck morningstar wide moat,vaneck wide moat
MODL|victoryshares westend sector,victoryshares westend us sector
MOME|corgi bloomberg momentum,corgi bloomberg us momentum
MOO|vaneck agribusiness
MOOD|relative sentiment tactical allocation
MORT|vaneck mortgage reit income
MOTG|vaneck global wide moat,vaneck morningstar global wide moat
MOTI|vaneck international moat,vaneck morningstar international moat
MOTO|guinness atkinson smart transportation and technology
MPDB|m dynabuffer
MPDY|m dualyield autocall
MPG|leverage 2x long mp daily
MPIA|m nasdaq 100 accelerator autocall
MPIM|m income momentum autocall
MPRO|monarch procap,monarch procap index
MPWC|corgi mpwr 2x daily
MPWX|tradr 2x long mpwr daily
MQQQ|tradr 2x long innovation 100 monthly
MRA|graniteshares autocallable mara
MRAL|graniteshares 2x long mara daily
MRCP|pgim s and p 500 buffer 12 march
MRGR|proshares merger
MRNX|defiance daily target 2x long mrna
MRNY|yieldmax mrna option income strategy
MRSK|toews agility managed risk
MRVQ|tradr 2x short mrvl daily
MRVU|direxion daily mrvl bull 2x
MRVX|corgi mrvl 2x daily
MSEP|pacer swan sos moderate september
MSFC|corgi msft 2x daily
MSFD|direxion daily msft bear 1x
MSFL|graniteshares 2x long msft daily
MSFO|yieldmax msft option income strategy
MSFU|direxion daily msft bull 2x
MSFW|roundhill msft weeklypay
MSFX|t rex 2x long microsoft daily target
MSFY|kurv yield premium strategy microsoft
MSIB|direxion msft defined income boost
MSIX|corgi msi 2x daily
MSLC|morgan stanley pathway large cap equity
MSML|ishares msci usa small cap,ishares usa small cap
MSMR|mcelhenny sheffield managed risk
MSOL|morgan stanley solana
MSOS|advisorshares pure us cannabis
MSOX|advisorshares msos daily leveraged
MSR|graniteshares autocallable mstr
MSSE|morgan stanley ethereum
MSSM|morgan stanley pathway small mid cap equity
MSSS|monarch select subsector,monarch select subsector index
MSST|yieldmax mstr performance and distribution target 25
MST|defiance leveraged long income mstr
MSTB|lha market state tactical beta
MSTC|corgi mstr 2x daily
MSTI|madison short term strategic income
MSTP|graniteshares 2x long mstr daily
MSTQ|lha market state tactical q
MSTU|t rex 2x long mstr daily target
MSTW|roundhill mstr weeklypay
MSTX|defiance daily target 2x long mstr
MSTY|yieldmax mstr option income strategy
MSTZ|t rex 2x inverse mstr daily target
MTAW|meta ai lab ecosystem
MTBA|simplify mbs
MTGG|maytech global growth
MTGP|wisdomtree mortgage plus bond
MTLX|direxion daily rare earth and strategic metals bull 2x
MTRA|invesco international growth focus
MTSG|leverage 2x long mtsi daily
MTUM|ishares msci usa momentum factor,ishares usa momentum factor
MTYY|graniteshares yieldboost mstr
MUB|ishares national muni bond
MUD|direxion daily mu bear 1x
MUG|leverage 2x long mu daily
MUIB|direxion mu defined income boost
MUL|corgi bloomberg multifactor,corgi bloomberg us multifactor
MULL|graniteshares 2x long mu daily
MUNA|northern 2030 tax exempt distributing ladder
MUNB|northern 2035 tax exempt distributing ladder
MUNC|northern 2045 tax exempt distributing ladder
MUND|northern 2055 tax exempt distributing ladder
MUNF|northern 2036 tax exempt distributing ladder
MUNG|northern 2046 tax exempt distributing ladder
MUNH|northern 2056 tax exempt distributing ladder
MUNI|pimco intermediate municipal bond active exchange traded
MUNJ|northern 2031 tax exempt distributing ladder
MUNX|amg gw and k muni income
MUNY|vanguard new york tax exempt bond
MUSE|tcw multisector credit income
MUST|columbia multi sector municipal income
MUU|direxion daily mu bull 2x
MUY|yieldmax mu option income strategy
MUYY|graniteshares yieldboost mu
MUZ|defiance daily target 2x short mu
MVAL|vaneck morningstar wide moat value,vaneck wide moat value
MVFD|monarch volume factor dividend tree,monarch volume factor dividend tree index
MVFG|monarch volume factor global unconstrained,monarch volume factor global unconstrained index
MVLL|graniteshares 2x long mrvl daily
MVPA|miller value partners appreciation
MVPL|miller value partners leverage
MVV|proshares ultra midcap400
MWHS|skylar electricity futures
MXI|ishares global materials
MXLL|leverage 2x long mxl daily
MYCG|my2027 corporate bond,state street my2027 corporate bond
MYCH|my2028 corporate bond,state street my2028 corporate bond
MYCI|my2029 corporate bond,state street my2029 corporate bond
MYCJ|my2030 corporate bond,state street my2030 corporate bond
MYCK|my2031 corporate bond,state street my2031 corporate bond
MYCL|my2032 corporate bond,state street my2032 corporate bond
MYCM|my2033 corporate bond,state street my2033 corporate bond
MYCN|my2034 corporate bond,state street my2034 corporate bond
MYCO|my2035 corporate bond,state street my2035 corporate bond
MYCP|my2036 corporate bond,state street my2036 corporate bond
MYHA|my2027 high yield corporate bond,state street my2027 high yield corporate bond
MYHB|my2028 high yield corporate bond,state street my2028 high yield corporate bond
MYHC|my2029 high yield corporate bond,state street my2029 high yield corporate bond
MYHD|my2030 high yield corporate bond,state street my2030 high yield corporate bond
MYHE|my2031 high yield corporate bond,state street my2031 high yield corporate bond
MYHF|my2032 high yield corporate bond,state street my2032 high yield corporate bond
MYLD|cambria micro and smallcap shareholder yield
MYMG|my2027 municipal bond,state street my2027 municipal bond
MYMH|my2028 municipal bond,state street my2028 municipal bond
MYMI|my2029 municipal bond,state street my2029 municipal bond
MYMJ|my2030 municipal bond,state street my2030 municipal bond
MYMK|my2031 municipal bond,state street my2031 municipal bond
MYML|my2032 municipal bond,state street my2032 municipal bond
MYY|proshares short midcap400
MZZ|proshares ultrashort midcap400
NACP|impact naacp minority empowerment
NAIL|direxion daily homebuilders and supplies bull 3x
NANC|subversive congressional democrats trading
NANR|s and p north american natural resources,spdr s and p north american natural resources,state street spdr s and p north american natural resources
NAPR|innovator growth 100 power buffer april
NASA|tema space innovators
NATO|themes transatlantic defense
NATX|3x natural gas
NAUG|innovator growth 100 power buffer august
NBCE|neuberger china equity
NBCM|neuberger commodity strategy
NBCR|neuberger core equity,neuberger equity
NBDS|neuberger disrupters
NBET|neuberger energy transition and infrastructure
NBFC|neuberger flexible credit income
NBFR|innovator nasdaq 100 managed 10 buffer
NBGX|neuberger growth
NBIC|corgi nbis 2x daily
NBIE|neuberger international core equity,neuberger international equity
NBIG|leverage 2x long nbis daily
NBIL|graniteshares 2x long nbis daily
NBIZ|tradr 2x short nbis daily
NBJP|neuberger japan equity
NBOS|neuberger option strategy
NBSD|neuberger short duration income
NBSM|neuberger small mid cap
NBTR|neuberger total return bond
NCIQ|hashdex nasdaq cme crypto,hashdex nasdaq cme crypto index
NCLD|roundhill neocloud
NCLO|nuveen aa bbb clo
NCPB|nuveen core plus bond,nuveen plus bond
NDAA|ned davis research 360 dynamic allocation
NDEC|innovator growth 100 power buffer december
NDIA|global x india active
NDII|rex nasdaq 100 growth and income
NDIV|amplify energy and natural resources covered call
NDOW|anydrus advantage
NEAR|ishares short duration bond active
NEBX|tradr 2x long nbis daily
NECK|xetfs ai bottlenecks
NEHI|neos ethereum high income
NELS|nelson select
NEMD|neuberger emerging markets debt hard currency
NETG|leverage 2x long net daily
NETL|colterpoint net lease real estate
NEWZ|stocksnips ai powered sentiment all cap,stocksnips ai powered sentiment us all cap
NFEB|innovator growth 100 power buffer february
NFLP|kurv yield premium strategy netflix
NFLT|virtus newfleet multi sector bond
NFLU|t rex 2x long nflx daily target
NFLY|yieldmax nflx option income strategy
NFRA|northern stoxx global broad infrastructure
NFRX|harrison street infrastructure active
NFTY|first trust india nifty 50 equal weight
NFX|corgi nflx 2x daily
NFXL|direxion daily nflx bull 2x
NFXS|direxion daily nflx bear 1x
NGHT|nicholas bitcoin and treasuries afterdark
NGIF|nuveen global infrastructure class
NHYB|nuveen high yield corporate bond
NHYM|nuveen high yield municipal income
NICO|hexis active nicotine engagement
NIHI|neos eafe high income,neos msci eafe high income
NIKL|sprott nickel miners
NIOG|leverage 2x long nio daily
NISM|nylim international small mid cap equity
NITE|nightview nite
NIXT|research affiliates deletions
NJAN|innovator growth 100 power buffer january
NJNK|columbia high yield,columbia us high yield
NJPN|nomura japan equity
NJUL|innovator growth 100 power buffer july
NJUN|innovator growth 100 power buffer june
NLR|vaneck uranium and nuclear
NLSI|neos long short equity income
NMAR|innovator growth 100 power buffer march
NMAY|innovator growth 100 power buffer may
NMB|simplify national muni bond
NMBL|novatide flexible allocation
NNOV|innovator growth 100 power buffer november
NOBL|proshares s and p 500 dividend aristocrats
NOCT|innovator growth 100 power buffer october
NODE|vaneck onchain economy
NOEQ|northern equity,northern us equity
NORW|global x msci norway,global x norway
NOVM|ft vest equity max buffer november,ft vest us equity max buffer november
NOVP|pgim s and p 500 buffer 12 november
NOWL|graniteshares 2x long now daily
NOWX|corgi now 2x daily
NPFE|npf core equity,npf equity
NPFI|nuveen preferred and income
NQLT|neuberger quality select
NRAM|yorkville america next generation memory,yorkville america next generation memory index
NRES|xtrackers rreef global natural resources
NRGU|microsectors big oil 3 leveraged etns due february 17 2045
NRR|common of beneficial interest of bitwise near
NRSH|aztlan north america nearshoring stock selection
NSCI|nuveen securitized income
NSEP|innovator growth 100 power buffer september
NSI|national security emerging markets,national security emerging markets index
NSIG|north square growth opportunities
NSIV|north square disciplined value
NSLR|neostellar capital corp closed end
NTAL|graniteshares 2x long ntap daily
NTCR|nuveen technology and infrastructure credit
NTRL|first trust equity market neutral
NTSD|wisdomtree efficient plus international equity,wisdomtree efficient us plus international equity
NTSE|wisdomtree emerging markets efficient,wisdomtree emerging markets efficient core
NTSI|wisdomtree international efficient,wisdomtree international efficient core
NTSX|wisdomtree efficient,wisdomtree us efficient core
NUAG|nuveen enhanced yield aggregate bond,nuveen enhanced yield us aggregate bond
NUBD|nuveen esg aggregate bond,nuveen esg us aggregate bond
NUDG|nuveen dividend growth class
NUDM|nuveen esg international developed markets equity
NUDV|nuveen esg dividend
NUEM|nuveen esg emerging markets equity
NUGO|nuveen growth opportunities
NUGT|direxion daily gold miners bull 2x,direxion daily gold miners index bull 2x
NUGY|graniteshares yieldboost gold miners
NUHY|nuveen esg high yield corporate bond
NUIB|nuveen impact bond
NUIF|nuveen infrastructure,nuveen us infrastructure
NUKX|nicholas nuclear income
NUKZ|range nuclear renaissance,range nuclear renaissance index
NULC|nuveen esg large cap
NULG|nuveen esg large cap growth
NULV|nuveen esg large cap value
NUMG|nuveen esg mid cap growth
NUMI|nuveen municipal income
NUMV|nuveen esg mid cap value
NURE|nuveen short term reit
NUSA|nuveen esg 1 5 year aggregate bond,nuveen esg 1 5 year us aggregate bond
NUSB|nuveen ultra short income
NUSC|nuveen esg small cap
NVBT|allianzim large cap buffer10 nov,allianzim us large cap buffer10 nov
NVBU|allianzim equity buffer15 uncapped nov,allianzim us equity buffer15 uncapped nov
NVBW|allianzim large cap buffer20 nov,allianzim us large cap buffer20 nov
NVC|corgi nvda 2x daily
NVD|graniteshares 2x short nvda daily
NVDB|proshares ultra nvda
NVDD|direxion daily nvda bear 1x
NVDG|leverage 2x long nvda daily
NVDL|graniteshares 2x long nvda daily
NVDQ|t rex 2x inverse nvidia daily target
NVDS|tradr 15x short nvda daily
NVDU|direxion daily nvda bull 2x
NVDW|roundhill nvda weeklypay
NVDX|t rex 2x long nvidia daily target
NVDY|yieldmax nvda option income strategy
NVIB|direxion nvda defined income boost
NVII|rex nvda growth and income
NVIR|horizon kinetics energy and remediation
NVIT|yieldmax nvda performance and distribution target 25
NVOC|corgi nvo 2x daily
NVOH|novo nordisk a s b adrhedged
NVOX|defiance daily target 2x long nvo
NVPS|pureplay nvidia ecosystem picks and shovels,pureplay nvidia ecosystem picks and shovels index
NVTC|corgi nvts 2x daily
NVTX|tradr 2x long nvts daily
NVYY|graniteshares yieldboost nvda
NXPG|leverage 2x long nxpi daily
NXTE|axs green alpha
NXTG|first trust indxx nextg
NXUS|nuveen international aggregate bond
NYF|ishares new york muni bond
NYM|ab new york intermediate municipal
NYNY|corgi nyc based
NYSX|global x nyse 100
NYV|vaneck new york 0 5 year muni ladder
NYYY|xetfs nvda daily income
NZAC|acwi climate paris aligned,spdr acwi climate paris aligned,state street spdr msci acwi climate paris aligned
OACP|oneascent core plus bond,oneascent plus bond
OAEM|oneascent emerging markets
OAIM|oneascent international equity
OAIW|openai lab ecosystem
OAKB|oakmark bond class
OAKG|oakmark global large cap
OAKI|oakmark international large cap
OAKL|oakmark concentrated,oakmark us concentrated
OAKM|oakmark large cap,oakmark us large cap
OALC|oneascent large cap,oneascent large cap core
OARK|yieldmax innovation option income strategy
OASC|oneascent enhanced small and mid cap
OBIL|treasury 12 month bill,us treasury 12 month bill
OBND|loomis sayles opportunistic bond,state street loomis sayles opportunistic bond
OBOR|kraneshares msci one belt one road index,kraneshares one belt one road
OCCI|ofs credit company inc closed end
OCDB|aptus october deep buffer
OCIO|clearshares ocio
OCNL|t rex 2x long docn daily target
OCSL|oaktree specialty lending corporation closed end
OCT|vaneck equity buffer october,vaneck us equity buffer october
OCTB|aptus october buffer
OCTH|innovator premium income 20 barrier october
OCTI|allianzim international equity buffer15 uncapped oct
OCTJ|innovator premium income 30 barrier october
OCTM|ft vest equity max buffer october,ft vest us equity max buffer october
OCTP|pgim s and p 500 buffer 12 october
OCTT|allianzim large cap buffer10 oct,allianzim us large cap buffer10 oct
OCTU|allianzim equity buffer15 uncapped oct,allianzim us equity buffer15 uncapped oct
OCTW|allianzim large cap buffer20 oct,allianzim us large cap buffer20 oct
ODDS|pacer bluestar digital entertainment
ODDZ|corgi sports betting and gambling
ODHY|obra defensive high yield
ODTE|vegashares spx ndx rty premium income
OEF|ishares s and p 100
OEFA|alps o international developed quality dividend
OEI|optimized equity income
OFS|ofs capital corporation closed end
OGIG|alps o global internet giants
OGSP|obra high grade structured products
OIH|vaneck oil services
OILD|microsectors oil and gas exp and prod 3x inverse leveraged
OILK|proshares k 1 free crude oil
OILT|texas capital texas oil,texas capital texas oil index
OILU|microsectors oil and gas exp and prod 3x leveraged
OILY|3x crude oil
OKLC|corgi oklo 2x daily
OKLL|defiance daily target 2x long oklo
OKTG|leverage 2x long okta daily
OMAH|vistashares target 15 berkshire select income
OMFL|invesco russell 1000 dynamic multifactor
OMFS|invesco russell 2000 dynamic multifactor
ONDC|corgi onds 2x daily
ONDG|leverage 2x long onds daily
ONDL|defiance daily target 2x long onds
ONDU|tradr 2x long onds daily
ONEH|trueshares equity hedge
ONEO|russell 1000 momentum focus,spdr russell 1000 momentum focus,state street spdr russell 1000 momentum focus
ONEQ|fidelity nasdaq composite,fidelity nasdaq composite index
ONEV|russell 1000 low volatility focus,spdr russell 1000 low volatility focus,state street spdr russell 1000 low volatility focus
ONEY|russell 1000 yield focus,spdr russell 1000 yield focus,state street spdr russell 1000 yield focus
ONEZ|trueshares seasonality laddered buffered
ONG|leverage 2x long on daily
ONLN|proshares online retail
ONOF|global x adaptive risk management,global x adaptive us risk management
ONTX|corgi onto 2x daily
ONX|tradr 2x long on daily
OOOO|corgi bloomberg 3000
OOSP|obra opportunistic structured products
OPER|clearshares ultra short maturity
OPEX|tradr 2x long open daily
OPPE|wisdomtree european opportunities
OPPG|wisdomtree geoalpha opportunities
OPPJ|wisdomtree japan opportunities
OPTC|themes optical
OPTO|tuttle capital photonics income blast
OPTZ|optimize strategy,optimize strategy index
ORAC|corgi orcl 2x daily
ORBX|global x space tech,global x space technology
ORCS|direxion daily orcl bear 1x
ORCU|direxion daily orcl bull 2x
ORCX|defiance daily target 2x long orcl
ORCZ|tradr 2x short orcl daily
ORO|arrow valtoro
ORR|militia long short equity
OSCV|opus small cap value
OSCX|defiance daily target 2x long oscr
OSEA|harbor international compounders
OSSL|defiance daily target 2x long oss
OTAX|optimal tax managed equity
OTGL|otg latin america
OUNZ|vaneck merk gold
OUSA|alps o quality dividend,alps o us quality dividend
OUSL|defiance daily target 2x long oust
OUSM|alps o small cap quality dividend,alps o us small cap quality dividend
OVB|overlay bond,overlay core bond
OVF|overlay foreign equity
OVL|overlay large cap equity
OVLH|overlay hedged large cap equity
OVM|overlay municipal bond
OVQ|overlay nasdaq 100 income
OVS|overlay small cap equity
OVT|overlay short term bond
OWN|inside ownership 100
OWNB|bitwise bitcoin standard corporations
OWNS|quaker investment ccm affordable housing mbs
OXLC|oxford lane capital corp closed end
OXSQ|oxford square capital corp closed end
OZEM|roundhill glp 1 and weight loss
PAAA|pgim aaa clo
PAB|pgim active aggregate bond
PABD|ishares paris aligned climate optimized msci world ex usa,ishares paris aligned climate optimized world ex usa
PABU|ishares paris aligned climate optimized msci usa,ishares paris aligned climate optimized usa
PALC|pacer lunt large cap multi factor alternator
PALD|direxion daily panw bear 1x
PALL|abrdn physical palladium
PALU|direxion daily panw bull 2x
PAMC|pacer lunt midcap multi factor alternator
PANG|leverage 2x long panw daily
PAPI|parametric equity premium income
PAPR|innovator equity power buffer april,innovator us equity power buffer april
PATN|pacer nasdaq international patent leaders
PATX|tradr 2x long path daily
PAUG|innovator equity power buffer august,innovator us equity power buffer august
PAVE|global x infrastructure development,global x us infrastructure development
PAWZ|proshares pet care
PAYH|trueshares s and p autocallable high income
PAYM|trueshares s and p autocallable defensive income
PAYR|federated hermes enhanced income
PBAP|pgim s and p 500 buffer 20 april
PBAU|pgim s and p 500 buffer 20 august
PBCS|building block world consumer staples
PBD|invesco global clean energy
PBDC|putnam bdc income
PBDE|pgim s and p 500 buffer 20 december
PBE|invesco biotechnology and genome
PBEU|building block european banks,building block european banks index
PBFB|pgim s and p 500 buffer 20 february
PBFR|pgim laddered s and p 500 buffer 20
PBJ|invesco food and beverage
PBJA|pgim s and p 500 buffer 20 january
PBJL|pgim s and p 500 buffer 20 july
PBJN|pgim s and p 500 buffer 20 june
PBL|pgim ballast
PBMR|pgim s and p 500 buffer 20 march
PBMY|pgim s and p 500 buffer 20 may
PBNV|pgim s and p 500 buffer 20 november
PBOC|pgim s and p 500 buffer 20 october
PBOT|pictet ai and automation
PBP|invesco s and p 500 buywrite
PBPH|building block world pharma and biotech,building block world pharma and biotech index
PBQQ|pgim laddered nasdaq 100 buffer 12
PBSC|pacer barings secured credit flex
PBSE|pgim s and p 500 buffer 20 september
PBTP|invesco 0 5 yr tips,invesco 0 5 yr us tips
PBUB|building block banks,building block us banks
PBUS|invesco msci usa,invesco usa
PBW|invesco wilderhill clean energy
PBWN|building block world ex industrials,building block world ex us industrials
PCEB|polen euro high yield bond
PCEF|invesco cef income composite
PCFI|polen floating rate income
PCHX|nasdaq mypaycheck,spdr nasdaq mypaycheck,state street spdr nasdaq mypaycheck
PCI|pgim corporate bond 5 10 year
PCL|pgim corporate bond 10 year
PCLC|polen 5perspectives large growth
PCLG|polen focus growth
PCLN|pictet cleaner planet
PCLO|virtus seix aaa private credit clo
PCMM|bondbloxx private credit clo
PCOV|principal equity premium income
PCPC|porter and company property and casualty,porter and company property and casualty index
PCPI|pimco inflation plus active exchange traded
PCPP|porter and company porter,porter and company porter index
PCS|pgim corporate bond 0 5 year
PCSG|polen 5perspectives small mid growth
PCY|invesco emerging markets sovereign debt
PDBA|invesco agriculture commodity strategy no k 1
PDBC|invesco optimum yield diversified commodity strategy no k 1
PDDL|graniteshares 2x long pdd daily
PDEC|innovator equity power buffer december,innovator us equity power buffer december
PDN|invesco rafi developed markets ex small mid,invesco rafi developed markets ex us small mid
PDP|invesco dorsey wright momentum
PEJ|invesco leisure and entertainment
PEMX|putnam emerging markets ex china
PENU|t rex 2x long peng daily target
PEPS|parametric equity plus
PEPT|rex peptide
PEVC|pacer pe vc
PEX|proshares global listed private equity
PEXL|pacer export leaders,pacer us export leaders
PEY|invesco high yield equity dividend achievers
PEZ|invesco dorsey wright consumer cyclicals momentum
PFDE|pathfinder disciplined equity,pathfinder disciplined us equity
PFDM|pathfinder disciplined midcap equity
PFEB|innovator equity power buffer february,innovator us equity power buffer february
PFF|ishares preferred and income securities
PFFA|virtus infracap preferred stock,virtus infracap us preferred stock
PFFD|global x preferred,global x us preferred
PFFR|infracap reit preferred
PFFV|global x variable rate preferred
PFI|invesco dorsey wright financial momentum
PFIG|invesco fundamental investment grade corporate bond
PFIX|simplify interest rate hedge
PFLD|aam low duration preferred and income securities
PFM|invesco dividend achievers
PFOE|pathfinder focused opportunities
PFRL|pgim floating rate income
PFRX|putnam focused research,putnam focused us research
PFXF|vaneck preferred securities ex financials
PGF|invesco financial preferred
PGHY|invesco global ex high yield corporate bond,invesco global ex us high yield corporate bond
PGJ|invesco golden dragon china
PGRI|putnam international stock
PGRO|putnam focused large cap growth
PGRW|principal growth
PGX|invesco preferred
PHDG|invesco s and p 500 downside hedged
PHEQ|parametric hedged equity
PHO|invesco water resources
PHOX|aura ai photonics
PHYL|pgim active high yield bond
PHYS|sprott physical gold etv
PICB|invesco international corporate bond
PICK|ishares global select metals and mining producers,ishares msci global select metals and mining producers
PID|invesco international dividend achievers
PIE|invesco dorsey wright emerging markets momentum
PIEL|pacer international export leaders
PIEQ|principal international equity
PIFI|clearshares piton intermediate fixed income
PILL|direxion daily pharmaceutical and medical bull 3x
PINC|pgim securitized income
PINK|simplify health care
PIO|invesco global water
PIPE|invesco steelpath mlp and energy infrastructure
PIT|vaneck commodity strategy
PIVT|vaneck pivotal trends
PIZ|invesco dorsey wright developed markets momentum
PJAN|innovator equity power buffer january,innovator us equity power buffer january
PJFG|pgim jennison focused growth
PJFM|pgim jennison focused mid cap
PJFV|pgim jennison focused value
PJIN|pgim jennison international core equity,pgim jennison international equity
PJIO|pgim jennison focused international equity
PJP|invesco pharmaceuticals
PJSM|pgim jennison small mid cap core equity,pgim jennison small mid cap equity
PJUL|innovator equity power buffer july,innovator us equity power buffer july
PJUN|innovator equity power buffer june,innovator us equity power buffer june
PJUS|pgim jennison equity,pgim jennison us core equity
PKB|invesco building and construction
PKW|invesco buyback achievers
PLA|graniteshares autocallable pltr
PLGI|pl growth and income
PLIB|direxion pltr defined income boost
PLTA|proshares ultra pltr
PLTD|direxion daily pltr bear 1x
PLTG|leverage 2x long pltr daily
PLTL|corgi pltr 2x daily
PLTM|graniteshares platinum
PLTU|direxion daily pltr bull 2x
PLTW|roundhill pltr weeklypay
PLTY|yieldmax pltr option income strategy
PLTZ|defiance daily target 2x short pltr
PLU|defiance daily target 2x long pl
PLUL|leverage 2x long plug daily
PLYY|graniteshares yieldboost pltr
PMAP|pgim s and p 500 max buffer april
PMAR|innovator equity power buffer march,innovator us equity power buffer march
PMAU|pgim s and p 500 max buffer august
PMAY|innovator equity power buffer may,innovator us equity power buffer may
PMBS|pimco mortgage backed securities active exchange traded
PMDE|pgim s and p 500 max buffer december
PMFB|pgim s and p 500 max buffer february
PMIO|pgim municipal income opportunities
PMJA|pgim s and p 500 max buffer january
PMJL|pgim s and p 500 max buffer july
PMJN|pgim s and p 500 max buffer june
PMMF|ishares prime money market
PMMR|pgim s and p 500 max buffer march
PMMY|pgim s and p 500 max buffer may
PMNV|pgim s and p 500 max buffer november
PMOC|pgim s and p 500 max buffer october
PMSE|pgim s and p 500 max buffer september
PMTL|first trust indxx quality precious metals miners
PNOV|innovator equity power buffer november,innovator us equity power buffer november
PNQI|invesco nasdaq internet
POCT|innovator equity power buffer october,innovator us equity power buffer october
POEL|defiance daily target 2x long poet
POMG|primecap odyssey discovery
POW|vistashares electrification supercycle
POWA|invesco bloomberg pricing power
POWR|ishares power infrastructure,ishares us power infrastructure
PPA|invesco aerospace and defense
PPH|vaneck pharmaceutical
PPI|astoria real assets
PPLT|abrdn physical platinum
PPTY|diversified real estate,us diversified real estate
PQAP|pgim nasdaq 100 buffer 12 april
PQDI|principal spectrum preferred and income
PQJA|pgim nasdaq 100 buffer 12 january
PQJL|pgim nasdaq 100 buffer 12 july
PQNT|pictet ai enhanced international equity
PQOC|pgim nasdaq 100 buffer 12 october
PQUS|pictet ai enhanced equity,pictet ai enhanced us equity
PQV|pgim s and p 500 quarterly buffer 5
PQX|pgim s and p 500 quarterly buffer 10
PQXV|pgim s and p 500 quarterly buffer 15
PQXX|pgim s and p 500 quarterly buffer 20
PRAB|ig public and private abs,state street ig public and private abs
PRAE|planrock equity plus alternatives
PRAM|defiance memory and photonics
PRAY|fis christian stock
PRCS|parnassus core select,parnassus select
PREF|principal spectrum preferred securities active
PREI|pgim real estate,pgim us real estate
PRF|invesco rafi 1000,invesco rafi us 1000
PRFZ|invesco rafi 1500 small mid,invesco rafi us 1500 small mid
PRIV|ig public and private credit,state street ig public and private credit
PRIZ|zacks preferred income
PRMR|peakshares rmr prime equity
PRN|invesco dorsey wright industrials momentum
PRNT|3d printing
PRSD|short duration ig public and private credit,state street short duration ig public and private credit
PRTO|rcn pareto strategic allocation
PRVS|parnassus value select
PRXG|praxis impact large cap growth
PRXI|praxis impact international
PRXV|praxis impact large cap value
PSAI|pacer s and p 500 3ai top 100
PSC|principal small cap,principal us small cap
PSCC|invesco s and p smallcap consumer staples
PSCD|invesco s and p smallcap consumer discretionary
PSCE|invesco s and p smallcap energy
PSCF|invesco s and p smallcap financials
PSCH|invesco s and p smallcap health care
PSCI|invesco s and p smallcap industrials
PSCM|invesco s and p smallcap materials
PSCT|invesco s and p smallcap information technology
PSDM|pgim short duration multi sector bond
PSEC|prospect capital corporation closed end
PSEP|innovator equity power buffer september,innovator us equity power buffer september
PSFF|pacer swan sos of funds
PSH|pgim short duration high yield
PSI|invesco semiconductors
PSIL|advisorshares psychedelics
PSK|ice preferred securities,spdr ice preferred securities,state street spdr ice preferred securities
PSL|invesco dorsey wright consumer staples momentum
PSLV|sprott physical silver etv
PSOX|tema mlcc and powersemi
PSP|invesco global listed private equity
PSQ|proshares short qqq
PSQA|palmer square clo senior debt
PSQO|palmer square credit opportunities
PSR|invesco active real estate,invesco active us real estate
PST|proshares ultrashort lehman 7 10 year treasury
PSTP|innovator power buffer step up strategy
PSTR|peakshares sector rotation
PSWD|xtrackers cybersecurity select equity
PTBD|pacer trendpilot bond,pacer trendpilot us bond
PTEU|pacer trendpilottm european,pacer trendpilottm european index
PTF|invesco dorsey wright technology momentum
PTH|invesco dorsey wright healthcare momentum
PTIN|pacer trendpilot international
PTIR|graniteshares 2x long pltr daily
PTL|inspire 500
PTLC|pacer trendpilot large cap,pacer trendpilot us large cap
PTMC|pacer trendpilot mid cap,pacer trendpilot us mid cap
PTNQ|pacer trendpilot 100
PTNT|corgi ip licensing and royalties
PTRB|pgim total return bond
PUI|invesco dorsey wright utilities momentum
PUL|graniteshares 2x long p daily
PULS|pgim ultra short bond
PUR|defiance daily target 2x long purr
PUSH|pgim ultra short municipal bond
PVAL|putnam focused large cap value
PVEX|trueshares convex protect
PVI|invesco floating rate municipal income
PWB|invesco large cap growth
PWER|nomura energy transition
PWRD|tcw transform systems
PWRX|westwood salient enhanced power and infrastructure
PWRZ|trueshares eagle global renewable energy income
PWS|pacer wealthshield
PWV|invesco large cap value
PWZ|invesco california amt free municipal bond
PXE|invesco energy exploration and production
PXF|invesco rafi developed markets ex,invesco rafi developed markets ex us
PXH|invesco rafi emerging markets
PXI|invesco dorsey wright energy momentum
PXJ|invesco oil and gas services
PY|principal value
PYLD|pimco multisector bond active exchange traded
PYPG|leverage 2x long pypl daily
PYPU|direxion daily pypl bull 2x
PYPY|yieldmax pypl option income strategy
PYZ|invesco dorsey wright basic materials momentum
PZA|invesco national amt free municipal bond etfo
PZIV|pzena international value
PZLV|pzena large cap value,pzena us large cap value
PZT|invesco new york amt free municipal bond
QABA|first trust nasdaq aba community bank,first trust nasdaq aba community bank index
QAI|nylim hedge multi strategy tracker
QALT|sei dbi multi strategy alternative
QARP|xtrackers russell 1000 quality at a reasonable price,xtrackers russell 1000 us quality at a reasonable price
QAT|ishares msci qatar,ishares qatar
QB|proshares nasdaq 100 dynamic buffer
QBER|trueshares quarterly bear hedge
QBF|innovator uncapped bitcoin 20 floor quarterly
QBIF|allianzim international equity buffer15
QBIG|invesco top qqq
QBIV|allianzim international equity buffer5
QBKF|allianzim small cap buffer15,allianzim us small cap buffer15
QBKV|allianzim small cap buffer5,allianzim us small cap buffer5
QBQF|allianzim growth 100 buffer15
QBQV|allianzim growth 100 buffer5
QBSF|allianzim equity buffer15,allianzim us equity buffer15
QBSV|allianzim equity buffer5,allianzim us equity buffer5
QBTX|tradr 2x long qbts daily
QBTZ|defiance daily target 2x short qbts
QBUF|innovator nasdaq 100 10 buffer quarterly
QBUL|trueshares quarterly bull hedge
QBY|graniteshares yieldboost qbts
QC|roundhill quantum computing
QCAP|ft vest nasdaq 100 conservative buffer april
QCJA|ft vest nasdaq 100 conservative buffer january
QCJL|ft vest nasdaq 100 conservative buffer july
QCLN|first trust nasdaq clean edge green energy,first trust nasdaq clean edge green energy index
QCMD|direxion daily qcom bear 1x
QCML|graniteshares 2x long qcom daily
QCMU|direxion daily qcom bull 2x
QCOC|ft vest nasdaq 100 conservative buffer october
QDEC|ft vest nasdaq 100 buffer december
QDEF|northern quality dividend defensive
QDF|northern quality dividend
QDIV|global x s and p 500 quality dividend
QDPL|pacer metaurus large cap dividend multiplier 400,pacer metaurus us large cap dividend multiplier 400
QDTE|roundhill nasdaq 100 0dte covered call strategy
QDTY|yieldmax nasdaq 100 0dte covered call strategy
QDVO|amplify cwp growth and income
QEFA|eafe strategicfactors,spdr eafe strategicfactors,state street spdr msci eafe strategicfactors
QEMM|emerging markets strategicfactors,spdr emerging markets strategicfactors,state street spdr msci emerging markets strategicfactors
QETH|invesco galaxy ethereum
QEW|invesco qqq equal weight
QFF|qualivian focus
QFHD|pacer s and p 500 quality fcf high dividend
QFLR|innovator nasdaq 100 managed floor
QFRD|pacer s and p 500 quality fcf r and d leaders
QGRD|horizon nasdaq 100 defined risk
QGRO|american century quality growth,american century us quality growth
QGRW|wisdomtree quality growth,wisdomtree us quality growth
QHY|wisdomtree high yield corporate bond,wisdomtree us high yield corporate bond
QID|proshares ultrashort qqq
QIDX|indexperts quality earnings focused
QIG|wisdomtree corporate bond,wisdomtree us corporate bond
QINT|american century quality diversified international
QIS|simplify multi qis alternative
QJL|corgi growth and technology 10 structured buffer july series
QJN|corgi growth and technology 10 structured buffer june series
QJUN|ft vest nasdaq 100 buffer june
QLC|northern quality large cap,northern us quality large cap
QLD|proshares ultra qqq
QLDY|defiance nasdaq 100 lightningspread income
QLTA|ishares aaa a rated corporate bond
QLTI|gmo international quality
QLTY|gmo quality,gmo us quality
QLV|northern quality low volatility,northern us quality low volatility
QLVD|northern developed markets ex quality low volatility,northern developed markets ex us quality low volatility
QLVE|northern emerging markets quality low volatility
QMAG|ft vest nasdaq 100 moderate buffer august
QMAR|ft vest nasdaq 100 buffer march
QMFE|ft vest nasdaq 100 moderate buffer february
QMID|wisdomtree midcap quality growth,wisdomtree us midcap quality growth
QMMY|ft vest nasdaq 100 moderate buffer may
QMNV|ft vest nasdaq 100 moderate buffer november
QMOM|alpha architect quantitative momentum,alpha architect us quantitative momentum
QMY|corgi growth and technology 10 structured buffer may series
QNDX|nasdaq 100,spdr nasdaq 100,state street spdr nasdaq 100
QNTU|tradr 2x long qnt daily
QNXT|ishares nasdaq 100 ex top 30
QOWZ|invesco nasdaq free cash flow achievers
QPUX|defiance 2x daily long pure quantum
QPX|advisorshares q dynamic growth
QQA|invesco qqq income advantage
QQBF|ft vest nasdaq 100 quarterly 15 buffer
QQDH|tuttle capital innovation 100 income and hedge
QQEW|first trust nasdaq 100 select equal weight
QQH|hcm defender 100,hcm defender 100 index
QQHG|invesco qqq hedged advantage
QQI|invesco nasdaq international innovators 100
QQJL|corgi growth and technology 15 structured buffer july series
QQJN|corgi growth and technology 15 structured buffer june series
QQLV|invesco qqq low volatility
QQMG|invesco esg nasdaq 100
QQMY|corgi growth and technology 15 structured buffer may series
QQQA|proshares nasdaq 100 dorsey wright momentum
QQQB|vistashares shield nasdaq 100 enhanced protection
QQQD|direxion daily magnificent 7 bear 1x
QQQE|direxion nasdaq 100 equal weighted,direxion nasdaq 100 equal weighted index
QQQG|pacer nasdaq 100 top 50 cash cows growth leaders
QQQH|neos nasdaq 100 hedged equity income
QQQI|neos nasdaq 100 high income
QQQJ|invesco nasdaq next gen 100
QQQM|invesco nasdaq 100
QQQP|tradr 2x long innovation 100 quarterly
QQQS|invesco nasdaq future gen 200
QQQT|defiance nasdaq 100 income target
QQQU|direxion daily magnificent 7 bull 2x
QQQX|nuveen nasdaq 100 dynamic overwrite closed end
QQQY|defiance nasdaq 100 weekly distribution
QQWZ|pacer cash cowz 100 nasdaq 100 rotator
QQXT|first trust nasdaq 100 ex technology sector,first trust nasdaq 100 ex technology sector index
QRMI|global x nasdaq 100 risk managed income
QSIG|wisdomtree short term corporate bond,wisdomtree us short term corporate bond
QSIX|pacer metaurus nasdaq 100 dividend multiplier 600
QSML|wisdomtree smallcap quality growth,wisdomtree us smallcap quality growth
QSOL|invesco galaxy solana
QSPT|ft vest nasdaq 100 buffer september
QSU|defiance daily target 2x long qs
QTAC|q3 all season tactical advantage
QTAP|innovator growth accelerated plus april
QTEC|first trust nasdaq 100 technology,first trust nasdaq 100 technology index
QTJA|innovator growth accelerated plus january
QTJL|innovator growth accelerated plus july
QTOC|innovator growth accelerated plus october
QTOP|ishares nasdaq top 30 stocks
QTR|global x nasdaq 100 tail risk
QTUM|defiance quantum
QTUP|defiance long pure quantum
QU|corgi bloomberg quality,corgi bloomberg us quality
QUA|corgi qbts 2x daily
QUAL|ishares msci usa quality factor,ishares usa quality factor
QUAT|tradr triple threat 2x long quantum daily
QUBX|tradr 2x long qubt daily
QUIZ|zacks quality international
QUS|spdr usa strategicfactors,state street spdr msci usa strategicfactors,usa strategicfactors
QUSA|vistashares target 15 usa quality income
QVAL|alpha architect quantitative value,alpha architect us quantitative value
QVML|invesco s and p 500 qvm multi factor
QVMM|invesco s and p midcap 400 qvm multi factor
QVMS|invesco s and p smallcap 600 qvm multi factor
QVMT|invesco s and p 500 concentrated qvm
QVOL|infrastructure capital nasdaq option income
QVOY|q3 active rotation
QWLD|spdr world strategicfactors,state street spdr msci world strategicfactors,world strategicfactors
QXQ|sgi enhanced nasdaq 100
QYLD|global x nasdaq 100 covered call
QYLG|global x nasdaq 100 covered call and growth
RAA|smi 3fourteen real asset allocation
RAAA|reckoner yield enhanced aaa clo
RAAR|reckoner yield enhanced aaa clo reinvesting
RAAX|vaneck real assets
RAAY|reckoner yield enhanced aaa clo annual
RACK|vaneck data center supply chain
RADD|ab research advanced,ab us research advanced
RAFE|pimco rafi esg,pimco rafi esg us
RAM|roundhill t rex 2x long dram daily target
RAML|leverage 2x long memory daily
RAMZ|t rex 2x inverse dram daily target
RAND|rand capital corporation closed end
RANK|defiance ksm tipranks analyst
RAUS|racwi us
RAVI|northern ultra short fixed income
RB|proshares russell 2000 dynamic buffer
RBIL|f m ultrashort treasury inflation protected security
RBLD|first trust alerian nextgen infrastructure,first trust alerian us nextgen infrastructure
RBLU|t rex 2x long rblx daily target
RBLY|yieldmax rblx option income strategy
RBTX|ishares future robotics and related technologies active
RBUF|innovator small cap 10 buffer quarterly,innovator us small cap 10 buffer quarterly
RCGE|rockcreek global equality
RCLO|reckoner bbb b clo
RCLR|reckoner bbb b clo reinvesting
RCLY|reckoner bbb b clo annual
RCTR|first trust bloomberg nuclear power
RDDC|corgi rddt 2x daily
RDFI|rareview dynamic fixed income
RDIV|invesco s and p ultra dividend revenue
RDOG|alps reit dividend dogs
RDTE|roundhill russell 2000 0dte covered call strategy
RDTL|graniteshares 2x long rddt daily
RDTY|yieldmax r2000 0dte covered strategy
RDVI|ft vest rising dividend achievers target income
RDVY|first trust rising dividend achievers
RDWU|t rex 2x long rdw daily target
RDYY|yieldmax rddt option income strategy
RECD|columbia recs laddered deep buffer
RECI|columbia research enhanced core premium income,columbia research enhanced premium income
RECM|columbia recs laddered moderate buffer
RECS|columbia research enhanced,columbia research enhanced core
REET|ishares global reit
REFA|columbia research enhanced international equity
REGL|proshares s and p midcap 400 dividend aristocrats
REGS|columbia large cap growth
REIT|alps active reit
REIX|nylim cbre real estate and infrastructure
REK|proshares short real estate
REM|ishares mortgage real estate
REMC|columbia research enhanced mid cap
REMG|russell investments emerging markets equity
REMX|vaneck rare earth and strategic metals
RESM|columbia research enhanced small cap
RETL|direxion daily retail bull 3x
REVS|columbia research enhanced value
REW|proshares ultrashort technology
REXC|sprott rare earths ex china
REZ|ishares residential and multisector real estate
RFCI|alps dynamic core income,alps dynamic income
RFDA|alps dynamic dividend advantage,alps dynamic us dividend advantage
RFFC|alps active equity opportunity
RFG|invesco s and p midcap 400 pure growth
RFIX|simplify bond bull
RFLR|innovator small cap managed floor,innovator us small cap managed floor
RFV|invesco s and p midcap 400 pure value
RGEF|rockefeller global equity
RGLO|russell investments global equity
RGTC|corgi rgti 2x daily
RGTU|tradr 2x long rgti daily
RGTX|defiance daily target 2x long rgti
RGTZ|defiance daily target 2x short rgti
RGYY|graniteshares yieldboost rgti
RHRX|adaptive tactical rotation
RHTX|rh tactical outlook
RIET|hoya capital high dividend yield
RIFR|russell investments global infrastructure
RIGS|alps strategic income
RILA|indexperts gorilla aggressive growth
RINF|proshares inflation expectations
RING|ishares global gold miners,ishares msci global gold miners
RINK|russell investments multisector bond
RINT|russell investments international developed equity
RIOX|defiance daily target 2x long riot
RISE|pictet emerging markets rising economies
RISN|inspire capital appreciation
RISR|foliobeyond alternative income and interest rate hedge
RITA|etfb green sri reits
RIVC|corgi rivn 2x daily
RIZE|principal inflation protection
RJCA|rj clarivest capital appreciation
RJDI|rj eagle gcm dividend select income
RJMI|rj eagle municipal income
RJVI|rj eagle vertical income
RKLX|defiance daily target 2x long rklb
RKSG|ruk strategic growth
RKX|corgi rklb 2x daily
RLY|multi asset real return,state street multi asset real return
RMBC|corgi rmbs 2x daily
RMBX|tradr 2x long rmbs daily
RMCA|rockefeller california municipal bond
RMHY|global x adaptive risk managed yield
RMME|rareview government money market
RMNY|rockefeller new york municipal bond
RMOP|rockefeller opportunistic municipal bond
RMRC|armor core risk managed,armor risk managed
RND|first trust bloomberg r and d leaders
RNEM|emerging markets equity select
RNIN|bushido capital smid cap equity,bushido capital us smid cap equity
RNMN|rivernorth market neutral
RNRG|global x renewable energy producers
RNTY|yieldmax target 12 real estate option income
ROAM|hartford multifactor emerging markets
ROBN|t rex 2x long hood daily target
ROBO|robo global robotics and automation,robo global robotics and automation index
ROBT|first trust nasdaq artificial intelligence and robotics
ROBX|amplify top 10 robotics
ROCQ|jpmorgan nasdaq equity premium yield
ROCY|jpmorgan equity premium yield
RODM|hartford multifactor developed markets
ROE|astoria equal weight quality kings,astoria us equal weight quality kings
ROKT|s and p kensho final frontiers,spdr s and p kensho final frontiers,state street spdr s and p kensho final frontiers
ROM|proshares ultra technology
ROMO|strategy newfound resolve robust momentum
RONB|baron first principles
ROPE|coastal compass 100
ROSC|hartford multifactor small cap
ROUS|hartford multifactor equity,hartford multifactor us equity
RPAR|rpar risk parity
RPG|invesco s and p 500 pure growth
RPV|invesco s and p 500 pure value
RSBA|return stacked bonds and merger arbitrage
RSBT|return stacked bonds and managed futures
RSBY|return stacked bonds and futures yield
RSDE|ft vest equity equal weight buffer december,ft vest us equity equal weight buffer december
RSEE|rareview systematic equity
RSIT|return stacked international stocks and managed futures
RSJN|ft vest equity equal weight buffer june,ft vest us equity equal weight buffer june
RSMC|rockefeller small mid cap,rockefeller us small mid cap
RSMR|ft vest equity equal weight buffer march,ft vest us equity equal weight buffer march
RSMV|relative strength managed volatility strategy
RSP|invesco s and p 500 equal weight
RSPA|invesco s and p 500 equal weight income advantage
RSPC|invesco s and p 500 equal weight communication services
RSPD|invesco s and p 500 equal weight consumer discretionary
RSPE|invesco esg s and p 500 equal weight
RSPF|invesco s and p 500 equal weight financial
RSPG|invesco s and p 500 equal weight energy
RSPH|invesco s and p 500 equal weight health care
RSPM|invesco s and p 500 equal weight materials
RSPN|invesco s and p 500 equal weight industrials
RSPR|invesco s and p 500 equal weight real estate
RSPS|invesco s and p 500 equal weight consumer staples
RSPT|invesco s and p 500 equal weight technology
RSPU|invesco s and p 500 equal weight utilities
RSSB|return stacked global stocks and bonds
RSSE|ft vest equity equal weight buffer september,ft vest us equity equal weight buffer september
RSSL|global x russell 2000
RSST|return stacked stocks and managed futures,return stacked us stocks and managed futures
RSSX|return stacked stocks and gold bitcoin,return stacked us stocks and gold bitcoin
RSSY|return stacked stocks and futures yield,return stacked us stocks and futures yield
RTAI|rareview tax advantaged income
RTH|vaneck retail
RTHY|f m long term treasury inflation protected security
RTOO|vistashares robotics supercycle
RTRE|rareview total return bond
RTXG|leverage 2x long rtx daily
RTYY|graniteshares yieldboost riot
RULE|adaptive core
RUNN|running oak efficient growth
RUSC|russell investments small cap equity,russell investments us small cap equity
RVNL|graniteshares 2x long rivn daily
RVNU|xtrackers municipal infrastructure revenue bond active
RWEM|rayliant wilshire nxtgen emerging markets equity
RWIN|rayliant nxtgen multifactor international equity
RWJ|invesco s and p smallcap 600 revenue
RWK|invesco s and p midcap 400 revenue
RWL|invesco s and p 500 revenue
RWLC|rayliant wilshire nxtgen large cap equity,rayliant wilshire nxtgen us large cap equity
RWM|proshares short russell2000
RWO|dow jones global real estate,spdr dow jones global real estate,state street spdr dow jones global real estate
RWR|dow jones reit,spdr dow jones reit,state street spdr dow jones reit
RWX|dow jones international real estate,spdr dow jones international real estate,state street spdr dow jones international real estate
RXD|proshares ultrashort health care
RXI|ishares global consumer discretionary
RXL|proshares ultra health care
RYLD|global x russell 2000 covered call
RYLG|global x russell 2000 covered call and growth
RZG|invesco s and p smallcap 600 pure growth
RZV|invesco s and p smallcap 600 pure value
SAA|proshares ultra smallcap600
SAGP|strategas global policy opportunities
SALI|schroders autocallable ladder income,schroders us autocallable ladder income
SAMM|strategas macro momentum
SAMT|strategas macro thematic opportunities
SAMU|leverage samsung group
SAPH|sap se adrhedged
SARK|tradr 1x short innovation daily
SASS|md sass concentrated value
SATO|invesco alerian galaxy crypto economy
SAUG|ft vest small cap moderate buffer august,ft vest us small cap moderate buffer august
SAWG|aam sawgrass large cap quality growth,aam sawgrass us large cap quality growth
SAWS|aam sawgrass small cap quality growth,aam sawgrass us small cap quality growth
SBAR|simplify barrier income
SBB|proshares short smallcap600
SBIL|simplify government money market
SBIO|alps medical breakthroughs
SBIT|proshares ultrashort bitcoin
SBND|columbia short duration bond
SCA|graniteshares autocallable smci
SCAP|infrastructure capital small cap income
SCAU|corgi small cap 15 structured buffer august series,corgi us small cap 15 structured buffer august series
SCC|proshares ultrashort consumer discretionary
SCCR|schwab bond,schwab core bond
SCDS|jpmorgan fundamental data science small,jpmorgan fundamental data science small core
SCDV|bahl and gaynor small cap dividend
SCEC|sterling capital enhanced bond,sterling capital enhanced core bond
SCEP|sterling capital hedged equity premium income
SCFL|sterling capital large cap value focused factor
SCHA|schwab small cap,schwab us small cap
SCHB|schwab broad market,schwab us broad market
SCHC|schwab international small cap equity
SCHD|schwab dividend equity,schwab us dividend equity
SCHE|schwab emerging markets equity
SCHF|schwab international equity
SCHG|schwab large cap growth,schwab us large cap growth
SCHH|schwab reit,schwab us reit
SCHI|schwab 5 10 year corporate bond
SCHJ|schwab 1 5 year corporate bond
SCHK|schwab 1000,schwab 1000 index
SCHM|schwab mid cap,schwab us mid cap
SCHO|schwab short term treasury,schwab short term us treasury
SCHP|schwab tips,schwab us tips
SCHQ|schwab long term treasury,schwab long term us treasury
SCHR|schwab intermediate term treasury,schwab intermediate term us treasury
SCHV|schwab large cap value,schwab us large cap value
SCHX|schwab large cap,schwab us large cap
SCHY|schwab international dividend equity
SCHZ|schwab aggregate bond,schwab us aggregate bond
SCIN|schwab international bond
SCIO|first trust structured credit income opportunities
SCJ|ishares japan sm cap,ishares msci japan sm cap
SCJL|corgi small cap 15 structured buffer july series,corgi us small cap 15 structured buffer july series
SCJN|corgi small cap 15 structured buffer june series,corgi us small cap 15 structured buffer june series
SCLZ|swan enhanced dividend income
SCMB|schwab municipal bond
SCMC|sterling capital multi strategy income
SCMY|corgi small cap 15 structured buffer may series,corgi us small cap 15 structured buffer may series
SCNC|sterling capital north carolina intermediate tax free
SCNM|sterling capital national municipal bond
SCO|proshares ultrashort bloomberg crude oil
SCOP|sprott physical copper units
SCOW|pacer s and p smallcap 600 quality fcf aristocrats
SCSB|sterling capital short duration bond
SCSE|corgi small cap 15 structured buffer september series,corgi us small cap 15 structured buffer september series
SCSV|sterling capital small cap value
SCUB|sterling capital ultra short bond
SCUS|schwab ultra short income
SCVA|sterling capital virginia intermediate tax free
SCYB|schwab high yield bond
SCZ|ishares eafe small cap,ishares msci eafe small cap
SDC|kick space data center and infrastructure,kick space data center and infrastructure index
SDCI|uscf summerhaven dynamic commodity strategy no k 1
SDCP|virtus newfleet short duration core plus bond,virtus newfleet short duration plus bond
SDD|proshares ultrashort smallcap600
SDEM|global x msci superdividend emerging markets,global x superdividend emerging markets
SDFI|ab short duration income
SDG|ishares global sustainable development goals,ishares msci global sustainable development goals
SDIV|global x superdividend
SDMF|simplify dbi cta managed futures,simplify dbi cta managed futures index
SDOG|alps sector dividend dogs
SDOW|ultrapro short dow30
SDP|proshares ultrashort utilities
SDS|proshares ultrashort s and p500
SDSI|american century short duration strategic income
SDTY|yieldmax s and p 500 0dte covered call strategy
SDUR|aristotle short term income
SDVD|ft vest smid rising dividend achievers target income
SDVY|first trust smid cap rising dividend achievers
SDY|s and p dividend,spdr s and p dividend,state street spdr s and p dividend
SEA|global sea to sky cargo,us global sea to sky cargo
SECA|main active rotation
SECR|nylim mackay securitized income
SECT|main sector rotation
SECU|ishares securitized income active
SEEM|sei select emerging markets equity
SEF|proshares short financials
SEIE|sei select international equity
SEIM|sei enhanced large cap momentum factor,sei enhanced us large cap momentum factor
SEIQ|sei enhanced large cap quality factor,sei enhanced us large cap quality factor
SEIS|sei select small cap
SEIV|sei enhanced large cap value factor,sei enhanced us large cap value factor
SEIX|virtus seix senior loan
SELV|sei enhanced low volatility large cap,sei enhanced low volatility us large cap
SEMG|suncoast select growth
SEMI|columbia select technology
SEMY|graniteshares yieldboost semiconductor
SEPC|corgi equities 10 structured buffer september series,corgi us equities 10 structured buffer september series
SEPI|shelton equity premium income
SEPM|ft vest equity max buffer september,ft vest us equity max buffer september
SEPP|pgim s and p 500 buffer 12 september
SEPQ|shelton tactical growth and income
SEPT|allianzim large cap buffer10 sep,allianzim us large cap buffer10 sep
SEPU|allianzim equity buffer15 uncapped sep,allianzim us equity buffer15 uncapped sep
SEPW|allianzim large cap buffer20 sep,allianzim us large cap buffer20 sep
SETH|proshares short ether
SETM|sprott critical materials
SEUS|sei qim equity factor allocation active,sei qim us equity factor allocation active
SFEB|ft vest small cap moderate buffer february,ft vest us small cap moderate buffer february
SFGV|sequoia global value
SFLO|victoryshares small cap free cash flow
SFLR|innovator equity managed floor
SFTX|horizon international managed risk
SFTY|horizon managed risk
SFY|sofi select 500
SFYF|sofi social 50
SFYI|sofi social 50 income
SGDJ|sprott junior gold miners
SGDM|sprott gold miners
SGIV|significance capital enhanced alpha
SGLC|sgi large cap,sgi us large cap core
SGOL|abrdn physical gold
SGOV|ishares 0 3 month treasury bond
SGRT|smart earnings growth 30
SGRW|harbor active small cap growth
SGVA|f m accumulator ultrashort treasury
SGVT|schwab government money market
SH|proshares short s and p500
SHAG|wisdomtree yield enhanced short term aggregate bond,wisdomtree yield enhanced us short term aggregate bond
SHDG|soundwatch hedged equity
SHE|spdr usa gender diversity,state street spdr msci usa gender diversity,usa gender diversity
SHEH|shell plc adrhedged
SHLA|global x asia defense tech,global x asia defense technology
SHLD|global x defense tech,global x defense technology
SHM|nuveen ice short term municipal bond,spdr nuveen ice short term municipal bond,state street spdr nuveen ice short term municipal bond
SHOC|strive semiconductor,strive us semiconductor
SHPP|pacer industrials and logistics
SHPU|direxion daily shop bull 2x
SHRD|arimathea catholic bond,arimathea catholic core bond
SHRT|gotham short strategies
SHRY|first trust bloomberg shareholder yield
SHUS|stratified largecap hedged
SHV|ishares 0 1 year treasury bond
SHY|ishares 1 3 year treasury bond
SHYD|vaneck short high yield muni
SHYG|ishares 0 5 year high yield corporate bond
SHYL|xtrackers short duration high yield bond
SHYM|ishares short duration high yield muni active
SIFI|harbor ares systematic multi sector income
SIHY|harbor ares systematic high yield
SIJ|proshares ultrashort industrials
SIL|global x silver miners
SILJ|amplify junior silver miners
SIMI|american beacon sim high income
SIMS|s and p kensho intelligent structures,spdr s and p kensho intelligent structures,state street spdr s and p kensho intelligent structures
SIMX|corgi simo 2x daily
SIO|touchstone strategic income
SIOO|vistashares target 15 s and p 100 distribution
SITX|tradr 2x long sitm daily
SIVR|abrdn physical silver
SIX|global x magnificent six
SIXA|etc 6 meridian mega cap equity
SIXD|allianzim large cap 6 month buffer10 jun dec,allianzim us large cap 6 month buffer10 jun dec
SIXF|allianzim large cap 6 month buffer10 feb aug,allianzim us large cap 6 month buffer10 feb aug
SIXH|etc 6 meridian hedged equity index option,etc 6 meridian hedged equity option
SIXJ|allianzim large cap 6 month buffer10 jan jul,allianzim us large cap 6 month buffer10 jan jul
SIXL|etc 6 meridian low beta equity
SIXO|allianzim large cap 6 month buffer10 apr oct,allianzim us large cap 6 month buffer10 apr oct
SIXP|allianzim large cap 6 month buffer10 mar sep,allianzim us large cap 6 month buffer10 mar sep
SIXS|etc 6 meridian small cap equity
SIXZ|allianzim large cap 6 month buffer10 may nov,allianzim us large cap 6 month buffer10 may nov
SIZE|ishares msci usa size factor,ishares usa size factor
SJB|proshares short high yield
SJCP|sanjac alpha core plus bond,sanjac alpha plus bond
SJLD|sanjac alpha low duration
SJNK|bloomberg short term high yield bond,spdr bloomberg short term high yield bond,state street spdr bloomberg short term high yield bond
SK|corgi sk hynix 2x daily
SKDD|graniteshares 2x short sk hynix daily
SKF|proshares ultrashort financials
SKHH|leverage sk group
SKHL|direxion daily sk hynix bull 2x
SKHQ|leverage 2x short sk hynix daily
SKHU|proshares ultra sk hynix
SKHX|leverage 2x long sk hynix daily
SKHZ|leverage 1x short sk hynix daily
SKOR|northern credit scored corporate bond,northern credit scored us corporate bond
SKRE|tuttle capital daily 2x inverse regional banks
SKUU|graniteshares 2x long sk hynix daily
SKYY|first trust cloud computing
SLDR|global x short term treasury ladder
SLJY|amplify silj junior silver miners covered call
SLNZ|tcw senior loan
SLON|proshares ultra solana
SLQD|ishares 0 5 year investment grade corporate bond
SLRC|slr investment corp closed end
SLTY|yieldmax ultra short option income strategy
SLV|ishares silver
SLVI|neos silver high income
SLVK|3x silver
SLVP|ishares global silver and metals miners,ishares msci global silver and metals miners
SLVR|sprott silver miners and physical silver
SLVX|nicholas silver income
SLVY|ft vest silver strategy and target income
SLWS|wisdom short duration income
SLX|vaneck steel
SLYG|s and p 600 small cap growth,spdr s and p 600 small cap growth,state street spdr s and p 600 small cap growth
SLYV|s and p 600 small cap value,spdr s and p 600 small cap value,state street spdr s and p 600 small cap value
SMAX|ishares large cap max buffer sep
SMAY|ft vest small cap moderate buffer may,ft vest us small cap moderate buffer may
SMB|vaneck short muni
SMBS|schwab mortgage backed securities
SMCC|corgi smci 2x daily
SMCL|graniteshares 2x long smci daily
SMCO|hilton small midcap opportunity
SMCP|smart mid cap
SMCX|defiance daily target 2x long smci
SMCY|yieldmax smci option income strategy
SMCZ|defiance daily target 2x short smci
SMDC|nomura small and mid cap
SMDD|ultrapro short midcap400
SMDV|proshares russell 2000 dividend growers
SMDX|intech s and p small mid cap diversified alpha
SMH|vaneck semiconductor
SMHC|vaneck china semiconductor
SMHD|microsectors 3x short semiconductor etns
SMHU|microsectors 3x long semiconductor etns
SMHX|vaneck fabless semiconductor
SMIG|bahl and gaynor small mid cap income growth
SMIN|ishares india small cap,ishares msci india small cap
SMIZ|zacks small mid cap
SMLF|ishares small cap equity factor,ishares us small cap equity factor
SMLL|harbor active small cap
SMLV|small cap low volatility,spdr small cap low volatility,state street spdr us small cap low volatility index
SMMD|ishares russell 2500
SMMU|short term municipal bond active exchange traded
SMMV|ishares msci usa small cap min vol factor,ishares usa small cap min vol factor
SMN|proshares ultrashort materials
SMNG|xetfs samsung group
SMOG|vaneck low carbon energy
SMOM|symmetry panoramic sector momentum
SMOT|vaneck morningstar smid moat,vaneck smid moat
SMOX|horizon small mid cap core equity,horizon small mid cap equity
SMRF|alps nautilus smr nuclear and technology
SMRI|bushido capital equity,bushido capital us equity
SMRX|corgi smr 2x daily
SMRZ|global x small modular reactor
SMST|defiance daily target 2x short mstr
SMTG|leverage 2x long smtc daily
SMTH|alps smith core plus bond,alps smith plus bond
SMTJ|synera funds takumi
SMU|tradr 2x long smr daily
SMUP|t rex 2x long smr daily target
SMYY|graniteshares yieldboost smci
SNAG|leverage 2x long snap daily
SNAV|mohr sector nav
SNDC|corgi sndk 2x daily
SNDG|leverage 2x long sndk daily
SNDQ|tradr 2x short sndk daily
SNDU|t rex 2x long sndk daily target
SNK|graniteshares 2x short spacex daily
SNOU|t rex 2x long snow daily target
SNOV|ft vest small cap moderate buffer november,ft vest us small cap moderate buffer november
SNOY|yieldmax snow option income strategy
SNPD|xtrackers s and p dividend aristocrats screened
SNPE|xtrackers s and p 500 scored and screened
SNPG|xtrackers s and p 500 growth scored and screened
SNSR|global x internet of things
SNTH|mrp synthequity
SNTQ|mrp synthequity nasdaq 100
SNXX|tradr 2x long sndk daily
SOCL|global x social media
SOEZ|franklin solana
SOFA|direxion daily sofi bull 2x
SOFC|corgi sofi 2x daily
SOFR|amplify samsung sofr
SOFX|defiance daily target 2x long sofi
SOLC|canary marinade solana
SOLM|amplify solana 3 monthly option income
SOLT|2x solana
SOUX|defiance daily target 2x long soun
SOXL|direxion daily semiconductor bull 3x
SOXQ|invesco phlx semiconductor
SOXS|direxion daily semiconductor bear 3x
SOXX|ishares phlx sox semiconductor sector,ishares phlx sox semiconductor sector index
SOXY|yieldmax target 12 semiconductor option income
SOYB|teucrium soybean etv
SPAB|aggregate bond,spdr aggregate bond,state street spdr aggregate bond index
SPAL|graniteshares 2x long spacex daily
SPAM|themes cybersecurity
SPAQ|horizon kinetics spac active
SPAT|tradr triple threat 2x long space daily
SPAX|t rex 2x long spcx daily target
SPBC|simplify equity plus bitcoin strategy,simplify us equity plus bitcoin strategy
SPBO|corporate bond,spdr corporate bond,state street spdr corporate bond index
SPBU|allianzim buffer15 uncapped allocation
SPBW|allianzim buffer20 allocation
SPBX|allianzim 6 month buffer10 allocation
SPCF|proshares ultra spacex
SPCG|tradr 2x short spacex daily
SPCH|leverage 2x long spcx daily
SPCI|tuttle capital space industry income blast
SPCK|spac and new issue
SPCL|defiance pure space daily 2x strategy
SPCM|tradr 2x long spacex daily
SPCQ|defiance daily target 2x short spcx
SPCT|liberty one spectrum
SPCU|defiance daily target 2x long spcx
SPD|simplify equity plus downside convexity,simplify us equity plus downside convexity
SPDF|defender risk adaptive 500
SPDG|s and p sector neutral dividend,spdr s and p sector neutral dividend,state street spdr s and p sector neutral dividend
SPDN|direxion daily s and p 500 bear 1x
SPDV|aam s and p 500 high dividend value
SPDW|developed world ex,spdr developed world ex,state street spdr developed world ex us
SPEM|spdr emerging markets,state street spdr emerging markets
SPEU|spdr europe,state street spdr europe
SPFF|global x superincome preferred
SPGM|global stock market,spdr global stock market,state street spdr msci global stock market
SPGP|invesco s and p 500 garp
SPHB|invesco s and p 500 high beta
SPHD|invesco s and p 500 high dividend low volatility
SPHQ|invesco s and p 500 quality
SPHY|high yield bond,spdr high yield bond,state street spdr high yield bond index
SPIB|intermediate term corporate bond,spdr intermediate term corporate bond,state street spdr intermediate term corporate bond index
SPIN|equity premium income,state street us equity premium income
SPIP|spdr tips,state street spdr tips index
SPIT|f m emerald special situations
SPLB|long term corporate bond,spdr long term corporate bond,state street spdr long term corporate bond index
SPLS|pimco stocks plus active bond exchange traded,pimco us stocks plus active bond exchange traded
SPLV|invesco s and p 500 low volatility
SPMB|mortgage backed bond,spdr mortgage backed bond,state street spdr mortgage backed bond index
SPMD|s and p 400 mid cap,spdr s and p 400 mid cap,state street spdr s and p 400 mid cap
SPMO|invesco s and p 500 momentum
SPOG|leverage 2x long spot daily
SPPP|sprott physical platinum and palladium
SPRE|sp funds s and p global reit sharia
SPRX|spear alpha
SPSB|short term corporate bond,spdr short term corporate bond,state street spdr short term corporate bond index
SPSK|sp funds dow jones global sukuk
SPSM|s and p 600 small cap,spdr s and p 600 small cap,state street spdr s and p 600 small cap
SPTB|spdr treasury,state street spdr treasury index
SPTE|sp funds s and p global technology
SPTI|intermediate term treasury,spdr intermediate term treasury,state street spdr intermediate term treasury index
SPTL|long term treasury,spdr long term treasury,state street spdr long term treasury index
SPTM|s and p 1500 composite stock market,spdr s and p 1500 composite stock market,state street spdr s and p 1500 composite stock market
SPTS|short term treasury,spdr short term treasury,state street spdr short term treasury index
SPTU|spdr ultra short t bill,state street spdr ultra short t bill index,ultra short t bill
SPUC|simplify equity income,simplify us equity income
SPUS|sp funds s and p 500 sharia industry exclusions
SPUT|innovator equity premium income daily putwrite
SPUU|direxion daily s and p 500 bull 2x
SPVM|invesco s and p 500 value with momentum
SPWO|sp funds s and p world
SPXD|xtrackers s and p 500 diversified sector weight
SPXE|proshares s and p 500 ex energy
SPXL|direxion daily s and p 500 bull 3x
SPXN|proshares s and p 500 ex financials
SPXP|direxion 500 plus,direxion us 500 plus
SPXS|direxion daily s and p 500 bear 3x
SPXT|proshares s and p 500 ex technology
SPXU|proshares ultrapro short s and p500
SPXV|proshares s and p 500 ex health care
SPYA|twin oak endure
SPYC|simplify equity plus convexity,simplify us equity plus convexity
SPYD|s and p 500 high dividend,spdr s and p 500 high dividend,state street spdr s and p 500 high dividend
SPYG|s and p 500 growth,spdr s and p 500 growth,state street spdr s and p 500 growth
SPYH|neos s and p 500 hedged equity income
SPYI|neos s and p 500 high income
SPYQ|tradr 2x long spy quarterly
SPYT|defiance s and p 500 target income
SPYU|max s and p 500 4x leveraged etns due october 30 2043
SPYV|s and p 500 value,spdr s and p 500 value,state street spdr s and p 500 value
SPYX|s and p 500 fossil fuel reserves free,spdr s and p 500 fossil fuel reserves free,state street spdr s and p 500 fossil fuel reserves free
SQBA|ft vest equity quarterly 15 buffer,ft vest us equity quarterly 15 buffer
SQBR|ft vest equity quarterly 20 barrier,ft vest us equity quarterly 20 barrier
SQLT|ishares msci usa small cap quality factor,ishares usa small cap quality factor
SQLV|royce quant small cap quality value
SQMX|ft vest equity quarterly max buffer,ft vest us equity quarterly max buffer
SQS|sapient quality select
SRET|global x superdividend reit
SRHQ|srh quality garp,srh us quality garp
SRHR|srh reit covered call
SRLN|blackstone senior loan,state street blackstone senior loan
SRS|proshares ultrashort real estate
SRTY|proshares ultrapro short russell2000
SRVR|pacer data and infrastructure real estate
SSCP|smart small cap
SSFI|day hagan smart sector fixed income
SSG|proshares ultrashort semiconductors
SSK|rex osprey sol staking
SSMG|virtus silvant small mid growth
SSO|proshares ultra s and p500
SSPC|leverage 2x short spcx daily
SSPY|stratified largecap,stratified largecap index
SSS|cyber hornet s and p 500 and solana 75 25 strategy
SSUS|day hagan smart sector
SSXU|day hagan smart sector international
STAX|nomura tax free usa short term
STBF|performance short term bond
STBQ|amplify stablecoin technology leaders
STCE|schwab crypto thematic natural language processing
STEN|ishares large cap 10 target buffer sep
STHH|stmicroelectronics nv adrhedged
STIP|ishares 0 5 year tips bond
STLL|leverage 2x long strl daily
STLU|2x stellar
STMX|leverage 2x long stm daily
STNC|hennessy sustainable
STOT|doubleline short duration total return tactical,state street doubleline short duration total return tactical
STOX|horizon core equity,horizon equity
STPZ|pimco 1 5 year tips exchange traded,pimco 1 5 year us tips index exchange traded
STRN|smart trend 25
STSY|ishares systematic treasury active
STXD|strive 1000 dividend growth
STXE|strive emerging markets ex china
STXF|strive 500
STXG|strive 1000 growth
STXK|strive small cap
STXL|defiance daily target 2x long stx
STXT|strive total return bond
STXU|leverage 2x long stx daily
STXV|strive 1000 value
STXX|tradr 2x long stx daily
STYL|corgi lifestyle brands
SUB|ishares short term national muni bond
SUIL|2x sui
SUIS|canary staked sui
SUPP|tcw transform supply chain
SURE|advisorshares insider advantage
SURI|simplify propel opportunities
SUSA|ishares esg optimized msci usa,ishares esg optimized usa
SUSB|ishares esg aware 1 5 year usd corporate bond
SUSC|ishares esg aware usd corporate bond
SUSL|ishares esg msci usa leaders,ishares esg usa leaders
SVAL|ishares small cap value factor,ishares us small cap value factor
SVIX|1x short vix futures
SVOL|simplify volatility premium
SVTN|corgi 7 10 year treasury bond,corgi ftse 7 10 year us treasury bond
SVXY|proshares short vix short term futures
SWAN|amplify blackswan growth and treasury,amplify blackswan growth and treasury core
SWP|swp growth and income
SXQG|etc 6 meridian quality growth
SYFI|ab short duration high yield
SYLD|cambria shareholder yield
SYSB|ishares systematic bond
SYZ|lazard systematic small cap equity,lazard us systematic small cap equity
SZK|proshares ultrashort consumer staples
TABD|transamerica bond active
TACK|amplify fairlead tactical sector
TACN|t rowe price active core international equity,t rowe price active international equity
TACU|t rowe price active core us equity,t rowe price active equity
TAFI|ab tax aware short duration municipal
TAFL|ab tax aware long municipal
TAFM|ab tax aware intermediate municipal
TAGG|t rowe price qm bond,t rowe price qm us bond
TAGS|teucrium agricultural etv
TAIL|cambria tail risk
TAIV|transamerica international equity active
TAJX|corgi india 2x daily
TALV|transamerica large value active
TAN|invesco solar
TAOZ|thornburg american opportunities
TAPR|innovator equity defined protection 2 yr to april 2027
TARK|tradr 2x long innovation
TAWN|microsectors 3x long taiwan etns
TAX|cambria tax aware
TAXE|intermediate municipal income
TAXF|american century diversified municipal bond
TAXI|northern intermediate tax exempt bond
TAXM|bondbloxx ir m tax aware for massachusetts residents
TAXS|northern short term tax exempt bond
TAXT|northern tax exempt bond
TAXX|bondbloxx ir m tax aware short duration
TBF|proshares short 20 year treasury
TBFC|brinsmere conservative
TBFG|brinsmere growth
TBG|tbg dividend focus
TBIL|f m treasury 3 month bill,f m us treasury 3 month bill
TBIT|21shares bitcoin
TBJL|innovator 20 year treasury bond 9 buffer july
TBLD|thornburg income builder opportunities closed end
TBLL|invesco short term treasury
TBLU|tortoise global water
TBT|proshares ultrashort lehman 20 year treasury
TBUX|t rowe price ultra short term bond
TBX|proshares short 7 10 year treasury
TBXU|direxion daily biotech top 5 bull 2x
TCAF|t rowe price capital appreciation equity
TCAI|tortoise ai infrastructure
TCAL|t rowe price capital appreciation premium income
TCAN|21shares canton network
TCHI|ishares china multisector technology,ishares msci china multisector tech,ishares msci china multisector technology
TCHP|t rowe price blue chip growth
TCPB|thrivent core plus bond,thrivent plus bond
TCPC|blackrock tcp capital corp closed end
TCV|towle small cap value
TDAQ|tappalpha innovation 100 growth and daily income
TDAX|tdaq lift
TDCL|graniteshares 2x long tdc daily
TDEC|ft vest emerging markets buffer december
TDEM|t rowe price dynamic emerging markets bond
TDI|touchstone dynamic international
TDIV|first trust nasdaq technology dividend,first trust nasdaq technology dividend index
TDNA|t rowe price biotech
TDOG|21shares dogecoin
TDOT|21shares polkadot staking
TDSB|etc cabana target beta
TDSC|etc cabana target drawdown 10
TDTF|northern iboxx 5 year target duration tips
TDTT|northern iboxx 3 year target duration tips
TDV|proshares s and p technology dividend aristocrats
TDVG|t rowe price dividend growth
TDVI|ft vest technology dividend target income
TEC|harbor transformative technologies
TECB|ishares technology breakthrough multisector,ishares us tech breakthrough multisector,ishares us technology breakthrough multisector
TECL|direxion daily technology bull 3x
TECS|direxion technology bear 3x
TECY|graniteshares yieldboost technology
TEK|ishares technology opportunities active
TEKX|galaxy transformative technology accelerators,state street galaxy transformative tech accelerators,state street galaxy transformative technology accelerators
TEKY|lazard next gen technologies
TELG|leverage 2x long tel daily
TEMC|corgi tem 2x daily
TEMD|templeton emerging markets debt
TEMR|t rowe price emerging markets equity research
TEMT|tradr 2x long tem daily
TEMX|touchstone sands capital emerging markets ex china growth
TEND|ishares large cap 10 target buffer dec
TENJ|ishares large cap 10 target buffer jun
TENM|ishares large cap 10 target buffer mar
TEQI|t rowe price equity income
TERC|corgi ter 2x daily
TERG|leverage 2x long ter daily
TESC|corgi tsla 2x daily
TEST|yieldmax tsla performance and distribution target 25
TETH|21shares ethereum
TEXN|ishares texas equity
TEXU|direxion daily energy top 5 bull 2x
TEXX|horizon kinetics texas
TFFI|chesapeake trend following fixed income
TFGZ|thornburg focus growth
TFI|nuveen ice municipal bond,spdr nuveen ice municipal bond,state street spdr nuveen ice municipal bond
TFIX|t rowe price capital appreciation fixed income
TFJL|innovator 20 year treasury bond 5 floor july
TFLO|ishares treasury floating rate bond
TFLR|t rowe price floating rate
TFNS|t rowe price financials
TFPN|blueprint chesapeake multi asset trend
TGLB|t rowe price global equity
TGLR|wedbush laffer tengler new era value
TGRT|t rowe price growth
TGRW|t rowe price growth stock
TGRZ|china ai tigers llm
THCR|thor conservative risk dynamic
THD|ishares msci thailand,ishares thailand
THEQ|t rowe price hedged equity
THIR|thor index rotation,thor rotation
THLV|thor equal weight low volatility
THMR|thor adaptiverisk dynamic
THMZ|lazard equity megatrends
THNQ|robo global artificial intelligence
THOR|thornburg premium income builder
THRO|ishares thematic rotation active,ishares us thematic rotation active
THRU|tema commodity infrastructure
THRV|prospera income
THTA|sofi enhanced yield
THY|toews agility dynamic tactical income
THYF|t rowe price high yield,t rowe price us high yield
THYM|t rowe price high income municipal
THYP|21shares hyperliquid staking
TIER|t rowe price international equity research
TIH|investment house
TIIV|aam todd international intrinsic value
TILC|thrivent international large cap
TILL|teucrium agricultural strategy no k 1
TILT|northern market factor tilt,northern morningstar us market factor tilt
TIME|clockwise equity,clockwise us core equity
TINS|templeton international insights
TINY|proshares nanotechnology
TIP|ishares tips bond
TIPA|northern 2030 inflation linked distributing ladder
TIPB|northern 2035 inflation linked distributing ladder
TIPC|northern 2045 inflation linked distributing ladder
TIPD|northern 2055 inflation linked distributing ladder
TIPE|northern 2031 inflation linked distributing ladder
TIPF|northern 2036 inflation linked distributing ladder
TIPG|northern 2046 inflation linked distributing ladder
TIPH|northern 2056 inflation linked distributing ladder
TIPX|bloomberg 1a 10 year tips,spdr bloomberg 1a 10 year tips,state street spdr bloomberg 1a 10 year tips
TIPZ|pimco broad tips exchange traded,pimco broad us tips index exchange traded
TISC|thrivent international small cap
TIZE|tcw securitized income
TJAN|innovator equity defined protection 2 yr to january 2027
TJUL|innovator equity defined protection 2 yr to july 2027
TJUN|ft vest emerging markets buffer june
TKNQ|amplify tokenization technology leaders
TKNS|21shares active crypto
TKNZ|t rowe price active crypto
TLA|graniteshares autocallable tsla
TLCE|thrivent large cap stock
TLCI|touchstone international equity
TLG|touchstone large company growth
TLH|ishares 10 20 year treasury bond
TLIE|american beacon london company income equity
TLT|ishares 20 year treasury bond
TLTD|northern developed markets ex factor tilt,northern morningstar developed markets ex us factor tilt
TLTE|northern emerging markets factor tilt,northern morningstar emerging markets factor tilt
TLTI|neos enhanced income 20 year treasury bond
TLTP|amplify tlt treasury 12 option income,amplify tlt us treasury 12 option income
TLTW|ishares tlt premium income
TLTX|global x treasury bond enhanced income
TMAR|ft vest emerging markets buffer march
TMAT|main thematic innovation
TMB|thornburg multi sector bond
TMDV|proshares russell dividend growers,proshares russell us dividend growers
TMED|t rowe price health care
TMF|direxion daily 20 yr treasury bull 3x shrs
TMFC|motley fool 100,motley fool 100 index
TMFE|motley fool capital efficiency 100,motley fool capital efficiency 100 index
TMFG|motley fool global opportunities
TMFM|motley fool mid cap growth
TMFS|motley fool small cap growth
TMFX|motley fool next,motley fool next index
TMGN|tappalpha cboe magnificent 10 growth and daily income
TMH|toyota motor corporation adrhedged
TMID|t rowe price mid cap equity research
TMLP|tortoise mlp
TMNL|t rowe price long municipal income
TMNS|t rowe price short municipal income
TMSD|thornburg short municipal income
TMSF|t rowe price multi sector income
TMSL|t rowe price small mid cap
TMUN|thornburg municipal income
TMV|direxion daily 20 year treasury bear 3x
TMVE|thrivent mid cap value
TMYY|graniteshares yieldboost tsm
TNA|direxion small cap bull 3x
TNGY|tortoise energy
TNTW|corgi 10 20 year treasury bond,corgi ftse 10 20 year us treasury bond
TNUK|tortoise nuclear renaissance
TNXT|t rowe price innovation leaders
TOAO|twin oak active opportunities iii
TOCT|innovator equity defined protection 2 yr to october 2027
TOGA|managed series tremblant global
TOK|ishares kokusai,ishares msci kokusai
TOLL|tema monopolies and oligopolies
TOLZ|proshares dj brookfield global infrastructure
TOOO|corgi bloomberg 2000
TOPC|ishares s and p 500 3 capped
TOPT|ishares top 20 stocks,ishares top 20 us stocks
TOPW|roundhill top weeklypay
TORK|kraneshares actuator
TOS|twin oak strategic solutions
TOTL|doubleline total return tactical,state street doubleline total return tactical
TOTR|t rowe price total return
TOUS|t rowe price international equity
TOV|jlens 500 jewish advocacy,jlens 500 jewish advocacy us
TOXR|21shares xrp
TPAY|roundhill s and p 500 target 10 managed distribution
TPEI|microsectors 3x short taiwan etns
TPFC|timothy plan free cash flow
TPFG|timothy plan free cash flow growth
TPFI|timothy plan fixed income
TPHD|timothy plan high dividend stock
TPIF|timothy plan international
TPLC|timothy plan large mid cap,timothy plan us large mid cap core
TPLS|thornburg core plus bond,thornburg plus bond
TPLX|corgi tpl 2x daily
TPOR|direxion daily transportation bull 3x
TPRY|vistashares target 15 teprtantrum contrarian distribution
TPSC|timothy plan small cap,timothy plan us small cap core
TPUT|t rowe price capital appreciation market opportunities
TPYP|tortoise north american pipeline
TPZ|tortoise electrification infrastructure
TQQY|graniteshares yieldboost qqq
TRBF|angel oak total return
TRFK|pacer data and digital revolution
TRFM|aam transformers
TRIL|vegashares trillions
TRIO|mc trio equity buffered
TRLL|direxion trillions
TRND|pacer trendpilot of funds
TROT|invesco msci treasury duration rotation,invesco treasury duration rotation
TRPA|hartford aaa clo
TRSY|xtrackers 0 1 year treasury,xtrackers us 0 1 year treasury
TRTY|cambria trinity
TRUC|vaneck communication services trusector
TRUD|vaneck consumer discretionary trusector
TRUF|vaneck financials trusector
TRUH|vaneck healthcare trusector
TRUI|vaneck industrials trusector
TRUM|vaneck materials trusector
TRUN|vaneck energy trusector
TRUO|vaneck consumer staples trusector
TRUR|vaneck real estate trusector
TRUT|vaneck technology trusector
TRUU|vaneck utilities trusector
TRXS|canary staked trx
TSCM|timessquare quality mid cap growth
TSCV|thrivent small cap value
TSCZ|t rowe price securitized income
TSDD|graniteshares 2x short tsla daily
TSEC|touchstone securitized income
TSEE|t rowe price small cap
TSEG|leverage 2x long tsem daily
TSEL|touchstone sands capital select growth,touchstone sands capital us select growth
TSEP|ft vest emerging market buffer september
TSES|truth social american energy security
TSIB|direxion tsla defined income boost
TSIC|truth social american icons
TSIE|thrivent securitized income
TSII|rex tsla growth and income
TSL|graniteshares 125x long tsla daily
TSLG|leverage 2x long tsla daily
TSLI|proshares ultra tsla
TSLL|direxion daily tsla bull 2x
TSLP|kurv yield premium strategy tesla
TSLQ|tradr 2x short tsla daily
TSLR|graniteshares 2x long tsla daily
TSLS|direxion daily tsla bear 1x
TSLT|t rex 2x long tesla daily target
TSLW|roundhill tsla weeklypay
TSLY|yieldmax tsla option income strategy
TSLZ|t rex 2x inverse tesla daily target
TSME|thrivent small mid cap equity
TSMG|leverage 2x long tsm daily
TSMU|graniteshares 2x long tsm daily
TSMX|direxion daily tsm bull 2x
TSMY|yieldmax tsm option income strategy
TSMZ|direxion daily tsm bear 1x
TSNF|truth social american next frontiers
TSOL|21shares solana
TSPA|t rowe price equity research,t rowe price us equity research
TSPX|twin oak active opportunities
TSPY|tappalpha s and p 500 growth and daily income
TSRS|truth social american red state reits
TSSD|truth social american security and defense
TSUI|21shares sui staking
TSXD|direxion daily semiconductors top 5 bear 2x
TSXU|direxion daily semiconductors top 5 bull 2x
TSYX|tspy lift
TSYY|graniteshares yieldboost tsla
TTDU|t rex 2x long ttd daily target
TTEQ|t rowe price technology
TTMX|tradr 2x long ttmi daily
TTOP|21shares crypto 10,21shares ftse crypto 10 index
TTT|proshares ultrapro short 20 year treasury
TTTT|corgi ftse us tips bond,corgi tips bond
TTXD|direxion daily technology top 5 bear 2x
TTXU|direxion daily technology top 5 bull 2x
TUA|simplify short term treasury futures strategy
TUG|stf tactical growth
TUR|ishares msci turkey,ishares turkey
TURF|t rowe price natural resources
TUSB|thrivent ultra short bond
TUSI|touchstone ultra short income
TVAL|t rowe price value
TWM|proshares ultrashort russell2000
TWOX|ishares large cap accelerated outcome
TWSC|corgi tsm 2x daily
TXBC|21shares crypto 10 ex btc,21shares ftse crypto 10 ex btc index
TXCA|northern california intermediate tax exempt bond
TXNU|direxion daily txn bull 2x
TXNY|northern new york intermediate tax exempt bond
TXS|texas capital texas equity,texas capital texas equity index
TXUE|thornburg international equity
TXUG|thornburg international growth
TXXD|21shares 2x long dogecoin
TXXH|21shares 2x long hype
TXXI|bondbloxx ir m tax aware intermediate duration
TXXS|21shares 2x long sui
TYA|simplify intermediate term treasury futures strategy
TYD|direxion daily 10 yr treasury bull 3x shrs
TYLD|cambria tactical yield
TYLG|global x information technology covered call and growth
TYO|direxion daily 10 yr treasury bear 3x shrs
TZA|direxion small cap bear 3x
UAE|ishares msci uae,ishares uae
UAPR|innovator equity ultra buffer april,innovator us equity ultra buffer april
UAUG|innovator equity ultra buffer august,innovator us equity ultra buffer august
UB|corgi ftse us treasury bond,corgi treasury bond
UBIQ|aam ubiquitous
UBND|victoryshares core plus bond,victoryshares plus bond
UBR|proshares ultra brazil capped,proshares ultra msci brazil capped
UBRL|graniteshares 2x long uber daily
UBT|proshares ultra 20 year treasury
UCBG|spdr uc investments 90 10 endowment strategy,uc investments 90 10 endowment strategy
UCC|proshares ultra consumer discretionary
UCO|proshares ultra bloomberg crude oil
UCON|first trust smith unconstrained bond
UCOP|proshares ultra copper k 1 free
UCRD|victoryshares corporate bond
UCTX|corgi uctt 2x daily
UDEC|innovator equity ultra buffer december,innovator us equity ultra buffer december
UDIV|franklin dividend tilt,franklin us core dividend tilt index
UDN|invesco db usd bearish,invesco db usd index bearish
UDOW|proshares ultrapro dow30
UEVM|victoryshares emerging markets value momentum
UFEB|innovator equity ultra buffer february,innovator us equity ultra buffer february
UFIV|treasury 5 year note,us treasury 5 year note
UFO|procure space
UFOD|tuttle capital ufo disclosure
UFOX|defiance space and connective tech,defiance space and connective technology
UGA|united states gasoline lp
UGE|proshares ultra consumer staples
UGL|proshares ultra gold
UGLD|direxion daily gold bull 2x
UITB|victoryshares core intermediate bond,victoryshares intermediate bond
UIVM|victoryshares international value momentum
UJAN|innovator equity ultra buffer january,innovator us equity ultra buffer january
UJB|proshares ultra high yield
UJUL|innovator equity ultra buffer july,innovator us equity ultra buffer july
UJUN|innovator equity ultra buffer june,innovator us equity ultra buffer june
ULE|proshares ultra euro
ULST|state street ultra short term bond,ultra short term bond
ULTY|yieldmax ultra option income strategy
ULVM|victoryshares us value momentum,victoryshares value momentum
UMAL|defiance daily target 2x long umac
UMAR|innovator equity ultra buffer march,innovator us equity ultra buffer march
UMAY|innovator equity ultra buffer may,innovator us equity ultra buffer may
UMCX|corgi umc 2x daily
UMDD|ultrapro midcap400
UMI|uscf midstream energy income
UMMA|wahed dow jones islamic world
UN|corgi unh 2x daily
UNG|united states natural gas lp
UNHG|leverage 2x long unh daily
UNHU|direxion daily unh bull 2x
UNIY|wisdomtree voya yield enhanced usd universal bond
UNL|united states 12 month natural gas
UNOV|innovator equity ultra buffer november,innovator us equity ultra buffer november
UNX|tradr 2x long u daily
UOCT|innovator equity ultra buffer october,innovator us equity ultra buffer october
UPAL|proshares ultra palladium k 1 free
UPAR|upar ultra risk parity
UPGD|invesco bloomberg analyst rating improvers
UPGR|xtrackers green infrastructure select equity,xtrackers us green infrastructure select equity
UPLT|proshares ultra platinum k 1 free
UPRO|proshares ultrapro s and p 500
UPSC|corgi upst 2x daily
UPSD|aptus large cap upside
UPSX|tradr 2x long upst daily
UPV|proshares ultra europe,proshares ultra ftse europe
UPW|proshares ultra utilities
URA|global x uranium
URAA|direxion daily uranium industry bull 2x
URAN|themes uranium and nuclear
URE|proshares ultra real estate
URNJ|sprott junior uranium miners
URNM|sprott uranium miners
URSP|proshares ultra s and p 500 equal weight
URTH|ishares msci world,ishares world
URTY|proshares ultrapro russell2000
USAF|atlas america
USAI|pacer american energy infrastructure
USAX|tradr 2x long usar daily
USCA|xtrackers msci usa climate action equity,xtrackers usa climate action equity
USCI|united states commodity etv,united states commodity index etv
USCL|ishares climate conscious and transition msci usa,ishares climate conscious and transition usa
USD|proshares ultra semiconductors
USDU|wisdomtree bloomberg dollar bullish,wisdomtree bloomberg us dollar bullish
USDX|sgi enhanced,sgi enhanced core
USEP|innovator equity ultra buffer september,innovator us equity ultra buffer september
USEW|cambria ew,cambria us ew
USFE|first eagle equity,first eagle us equity
USFR|wisdomtree floating rate treasury
USGG|leverage 2x long usar daily
USGX|corgi growth 2x daily,corgi us growth 2x daily
USHY|ishares broad usd high yield corporate bond
USIG|ishares broad usd investment grade corporate bond
USIN|wisdomtree 7 10 year laddered treasury
USL|united states 12 month oil
USLN|ishares broad usd floating rate loan
USLV|direxion daily silver bull 2x
USLX|corgi large cap 2x daily,corgi us large cap 2x daily
USMC|principal mega cap,principal us mega cap
USMD|corevalues america first technology
USMF|wisdomtree multifactor,wisdomtree us multifactor
USMV|ishares msci usa min vol factor,ishares usa min vol factor
USMX|corgi mid cap 2x daily,corgi us mid cap 2x daily
USNG|amplify samsung natural gas infrastructure,amplify samsung us natural gas infrastructure
USNZ|xtrackers net zero pathway paris aligned equity,xtrackers net zero pathway paris aligned us equity
USO|united states oil
USOY|defiance oil enhanced options income
USPX|franklin equity,franklin us equity index
USRT|ishares core us reit,ishares reit
USSG|xtrackers msci usa selection equity,xtrackers usa selection equity
USSH|wisdomtree 1 3 year laddered treasury
USSX|corgi small cap 2x daily,corgi us small cap 2x daily
UST|proshares ultra 7 10 year treasury
USTB|victoryshares short term bond
USVM|victoryshares small mid cap value momentum,victoryshares us small mid cap value momentum
USVN|treasury 7 year note,us treasury 7 year note
USX|corgi total market 2x daily,corgi total us market 2x daily
USXF|ishares esg advanced msci usa,ishares esg advanced usa
UTEN|treasury 10 year note,us treasury 10 year note
UTES|virtus reaves utilities
UTHY|treasury 30 year bond,us treasury 30 year bond
UTRE|treasury 3 year note,us treasury 3 year note
UTSL|direxion daily utilities bull 3x
UTWO|treasury 2 year note,us treasury 2 year note
UTWY|treasury 20 year bond,us treasury 20 year bond
UUP|invesco db usd bullish,invesco db usd index bullish
UUPP|principal clo
UUUC|corgi uuuu 2x daily
UUUG|leverage 2x long uuuu daily
UVIX|2x long vix futures
UVXY|proshares ultra vix short term futures
UWM|proshares ultra russell2000
UXAP|ft vest equity uncapped accelerator april,ft vest us equity uncapped accelerator april
UXI|proshares ultra industrials
UXJA|ft vest equity uncapped accelerator january,ft vest us equity uncapped accelerator january
UXJL|ft vest equity uncapped accelerator july,ft vest us equity uncapped accelerator july
UXOC|ft vest equity uncapped accelerator october,ft vest us equity uncapped accelerator october
UXRP|proshares ultra xrp
UYG|proshares ultra financials
UYLD|angel oak ultrashort income
UYM|proshares ultra materials
VABS|virtus newfleet abs mbs
VAIC|vegashares equity autocallable conservative income,vegashares us equity autocallable conservative income
VAIE|vegashares equity autocallable income,vegashares us equity autocallable income
VALQ|american century quality value,american century us quality value
VAMO|cambria value and momentum
VAVX|vaneck avalanche
VAW|vanguard materials
VB|vanguard morningstar small cap,vanguard small cap
VBCA|vanguard target maturity 2027 corporate bond
VBCB|vanguard target maturity 2028 corporate bond
VBCC|vanguard target maturity 2029 corporate bond
VBCD|vanguard target maturity 2030 corporate bond
VBCE|vanguard target maturity 2031 corporate bond
VBCF|vanguard target maturity 2032 corporate bond
VBCG|vanguard target maturity 2033 corporate bond
VBCH|vanguard target maturity 2034 corporate bond
VBCI|vanguard target maturity 2035 corporate bond
VBCJ|vanguard target maturity 2036 corporate bond
VBIL|vanguard 0 3 month treasury bill
VBK|vanguard morningstar small cap growth,vanguard small cap growth
VBNB|vaneck bnb
VBND|vident bond strategy,vident us bond strategy
VBR|vanguard morningstar small cap value,vanguard small cap value
VCEB|vanguard esg corporate bond,vanguard esg us corporate bond
VCHY|vanguard high yield corporate bond,vanguard us high yield corporate bond index
VCIT|vanguard intermediate term corporate bond
VCLN|virtus duff and phelps clean energy
VCLT|vanguard long term corporate bond
VCOB|voya bond,voya core bond
VCR|vanguard consumer discretion
VCRB|vanguard bond,vanguard core bond
VCRM|vanguard core tax exempt bond
VCSH|vanguard short term corporate bond
VDC|vanguard consumer staples
VDE|vanguard energy
VDG|vanguard developed markets ex growth,vanguard developed markets ex us growth index
VDI|virtus international dividend
VDIG|vanguard wellington dividend growth active
VDV|vanguard developed markets ex us value index,vanguard developed markets ex value
VEA|vanguard developed markets,vanguard ftse developed markets
VEEM|vaneck em analyst sentiment,vaneck msci em analyst sentiment
VEFA|vaneck eafe analyst sentiment,vaneck msci eafe analyst sentiment
VEGA|advisorshares star global buy write
VEGI|ishares agriculture producers,ishares msci agriculture producers
VEGN|us vegan climate,vegan climate
VEGX|international vegan climate
VELL|defiance daily target 2x long velo
VEM|virtus emerging markets dividend
VEMB|vanguard emerging markets bond active
VEMY|virtus stone harbor emerging markets high yield bond
VEN|teucrium venezuela future opportunities
VETZ|academy veteran bond
VEU|vanguard all world ex,vanguard ftse all world ex us
VEXC|vanguard emerging markets ex china
VFH|vanguard financials
VFLO|victoryshares free cash flow
VFMF|vanguard multifactor,vanguard us multifactor
VFMO|vanguard momentum factor,vanguard us momentum factor
VFMV|vanguard minimum volatility,vanguard us minimum volatility
VFQY|vanguard quality factor,vanguard us quality factor
VFVA|vanguard us value factor,vanguard value factor
VGHY|vanguard high yield active
VGIT|vanguard intermediate term treasury
VGK|vanguard ftseeuropean
VGLT|vanguard long term treasury
VGMS|vanguard multi sector income bond
VGRO|virtus silvant growth opportunities
VGSH|vanguard short term treasury
VGSR|vert global sustainable real estate
VGT|vanguard information tech,vanguard information technology
VGTX|xfunds technology income
VGUS|vanguard ultra short treasury
VGVT|vanguard government securities active
VHT|vanguard health care
VIAG|leverage 2x long viav daily
VIDI|vident international equity strategy
VIG|vanguard div appreciation,vanguard dividend appreciation
VIGI|vanguard international dividend appreciation
VIOG|vanguard s and p small cap 600 growth
VIOO|vanguard s and p small cap 600
VIOV|vanguard s and p small cap 600 value
VIS|vanguard industrials
VIXM|vix mid term futures
VIXY|vix short term futures
VLOX|tradr 2x long vlo daily
VLU|s and p 1500 value tilt,spdr s and p 1500 value tilt,state street spdr s and p 1500 value tilt
VLUE|ishares msci usa value factor,ishares usa value factor
VMBS|vanguard mortgage backed securities
VMHY|victoryshares municipal high yield
VMSB|voya multi sector income
VMSD|victoryshares short duration municipal
VNAM|global x msci vietnam,global x vietnam
VNIE|vontobel international equity active
VNLA|janus henderson short duration income
VNM|vaneck vietnam
VNQI|vanguard global ex real estate,vanguard global ex us real estate
VNSE|natixis vaughan nelson select
VO|vanguard mid cap,vanguard morningstar mid cap
VOE|vanguard mid cap value,vanguard morningstar mid cap value
VOLT|tema electrification
VONE|vanguard russell 1000
VONG|vanguard russell 1000 growth
VONV|vanguard russell 1000 value
VOOB|vistashares shield s and p 500 enhanced protection
VOOG|vanguard s and p 500 growth
VOOV|vanguard s and p 500 value
VOOY|xfunds large cap income
VOT|vanguard mid cap growth,vanguard morningstar mid cap growth
VOTE|tcw transform 500
VOX|vanguard communication services
VOXP|vox populi
VPC|virtus private credit strategy
VPFF|virtus infracap preferred and income securities
VPL|vanguard ftse pacific,vanguard pacific
VPLS|vanguard core plus bond
VPU|vanguard utilities
VPX|variant perception cycle aware equity,variant perception cycle aware us equity
VRAI|virtus real asset income
VRC|corgi vrt 2x daily
VRIG|invesco variable rate investment grade
VRP|invesco variable rate preferred
VRTL|graniteshares 2x long vrt daily
VSDA|victoryshares dividend accelerator
VSDB|vanguard short duration bond
VSDM|vanguard short duration tax exempt bond
VSGX|vanguard esg international stock
VSHY|virtus newfleet short duration high yield bond
VSLU|applied finance valuation large cap
VSMV|victoryshares multi factor minimum volatility,victoryshares us multi factor minimum volatility
VSOL|vaneck solana
VSS|vanguard all wld ex smcp idx,vanguard ftse all wld ex us smcp idx
VSTL|defiance daily target 2x long vst
VT|vanguard total world stock,vanguard total world stock index
VTC|vanguard total corporate bond
VTEC|vanguard california tax exempt bond
VTEL|vanguard long term tax exempt bond
VTES|vanguard wellington vanguard short term tax exempt bond
VTG|vanguard total treasury
VTHR|vanguard russell 3000
VTI|vanguard morningstar total stock market
VTIP|vanguard short term inflation protected securities,vanguard short term inflation protected securities index
VTP|vanguard total inflation protected securities
VTV|vanguard morningstar value,vanguard value
VTVX|xfunds value income
VTWG|vanguard russell 2000 growth
VTWO|vanguard russell 2000
VTWV|vanguard russell 2000 value
VUG|vanguard growth,vanguard morningstar growth
VUS|virtus dividend,virtus us dividend
VUSB|vanguard ultra short bond
VUSE|vident equity strategy,vident us equity strategy
VUSG|vanguard wellington growth active,vanguard wellington us growth active
VUSI|voya ultra short income
VUSM|vanguard small mid cap active,vanguard us small mid cap active
VUSV|vanguard wellington us value active,vanguard wellington value active
VV|vanguard large cap,vanguard morningstar large cap
VVPL|vulcan value partners
VWO|vanguard ftse emerging markets
VWOB|vanguard emerging markets government bond
VXF|vanguard extended market
VXUS|vanguard total international stock
VYLD|inverse vix short term futures etns due march 22 2045
VYM|vanguard high dividend yield
VYMI|vanguard international high dividend yield
WABF|western asset bond
WAGI|wisdomtree ai infrastructure
WAGN|pabrai wagons
WAMA|wisdomtree adaptive moving average,wisdomtree us adaptive moving average
WANT|direxion daily consumer discretionary bull 3x
WAR|global technology and aerospace and defense,us global technology and aerospace and defense
WARP|vaneck space
WATS|corgi battery energy storage systems
WBEM|william blair emerging markets equity
WBIE|william blair international equity
WBIF|wbi fundamental factors hedged
WBIG|wbi income generators hedged
WBIL|wbi trend leaders hedged
WBIY|wbi power factor high dividend
WBMO|vaneck wealth builder
WCAP|warcap unconstrained equity
WCBR|wisdomtree cybersecurity
WCEO|hypatia women ceo
WCLD|wisdomtree cloud computing
WCME|first trust wcm developing world equity
WCMG|first trust wcm global equity
WCMI|first trust wcm international equity
WCPB|weitz core plus bond,weitz plus bond
WDAF|wisdomtree asia defense
WDAI|pacer s and p world 3ai top 300
WDCC|corgi wdc 2x daily
WDCX|tradr 2x long wdc daily
WDE|principal securitized debt
WDEF|wisdomtree europe defense
WDGF|wisdomtree global defense
WDIG|wisdomtree efficient rare earth plus strategic metals
WDIV|s and p global dividend,spdr s and p global dividend,state street spdr s and p global dividend
WDNA|wisdomtree biorevolution
WDRN|wisdomtree physical ai humanoids and drones
WDTE|defiance s and p 500 weekly distribution
WEAT|teucrium wheat etv
WEBL|direxion daily dow jones internet bull 3x
WEBS|direxion daily dow jones internet bear 3x
WEBX|corgi chinese internet 2x daily
WEEI|westwood salient enhanced energy income
WEEK|roundhill weekly t bill
WEEL|peerless option income wheel
WELD|tema manufacturing and reshoring,tema us manufacturing and reshoring
WEPN|nicholas defense and rare earth income
WGMI|coinshares bitcoin mining and digital power
WHF|whitehorse finance inc closed end
WIMA|wisdomtree international adaptive moving average
WINC|william blair emerging income
WINN|harbor long term growers
WIP|international government inflation protected bond,spdr international government inflation protected bond
WISE|themes generative artificial intelligence
WLDR|simplify affinity world leaders equity
WLDU|leverage 2x long world stock daily
WLTG|wealthtrust dbs long term growth
WMSB|weitz multisector bond
WMTI|rex wmt growth and income
WNDR|corgi travel and leisure
WNTR|yieldmax mstr short option income strategy
WOMN|impact womens empowerment
WOOD|ishares global timber and forestry
WQLC|wermers quantitative large cap,wermers quantitative us large cap
WQTM|wisdomtree quantum computing
WR|corgi us war machine,corgi war machine
WRND|nylim global equity r and d leaders
WRTH|worth charting options income
WSDB|weitz short duration bond
WSGE|warren street global equity
WSLS|wisdomtree efficient long short smallcap equity,wisdomtree efficient long short us smallcap equity
WSMD|wasatch small mid cap
WSML|ishares msci world small cap,ishares world small cap
WSPC|wisdomtree space economy
WTAI|wisdomtree artificial intelligence and innovation
WTAL|wisdomtree global alpha
WTBN|wisdomtree bianco total return
WTID|microsectors energy 3x inverse leveraged etns
WTIP|wisdomtree inflation plus
WTIU|microsectors energy 3x leveraged etns
WTLS|wisdomtree efficient long short equity,wisdomtree efficient long short us equity
WTMF|wisdomtree managed futures strategy
WTMU|wisdomtree core laddered municipal,wisdomtree laddered municipal
WTMY|wisdomtree high income laddered municipal
WTPI|wisdomtree equity premium income
WTRE|wisdomtree new economy real estate
WTV|wisdomtree us value,wisdomtree value
WUGI|axs esoterica nextg economy
WULX|tradr 2x long wulf daily
WUN|corgi bloomberg 100,corgi bloomberg us 100
WWJD|inspire international
WX|corgi all world 2x daily
WXET|teucrium 2x daily wheat
WYFL|defiance daily target 2x long wyfi
XA|corgi ai cybersecurity
XAGG|eaton vance income opportunities
XAGI|corgi agix 2x daily
XAIW|spacexai lab ecosystem
XAIX|xtrackers artificial intelligence and big data
XAPR|ft vest equity enhance and moderate buffer april,ft vest us equity enhance and moderate buffer april
XAR|s and p aerospace and defense,spdr s and p aerospace and defense,state street spdr s and p aerospace and defense
XAUG|ft vest equity enhance and moderate buffer august,ft vest us equity enhance and moderate buffer august
XB|bondbloxx b rated usd high yield corporate bond
XBAP|innovator equity accelerated 9 buffer april,innovator us equity accelerated 9 buffer april
XBB|bondbloxx bb rated usd high yield corporate bond
XBCI|neos boosted bitcoin high income
XBFR|innovator equity managed 10 buffer
XBI|s and p biotech,spdr s and p biotech,state street spdr s and p biotech
XBIL|treasury 6 month bill,us treasury 6 month bill
XBIX|corgi biotech 2x daily,corgi us biotech 2x daily
XBJA|innovator equity accelerated 9 buffer january,innovator us equity accelerated 9 buffer january
XBJL|innovator equity accelerated 9 buffer july,innovator us equity accelerated 9 buffer july
XBOC|innovator equity accelerated 9 buffer october,innovator us equity accelerated 9 buffer october
XBTY|graniteshares yieldboost bitcoin
XC|wisdomtree true emerging markets
XCCC|bondbloxx ccc rated usd high yield corporate bond
XCEM|columbia em core ex china,columbia em ex china
XCHG|ab equity,ab us equity
XCLO|pgim investment grade clo
XCNY|s and p emerging markets ex china,spdr s and p emerging markets ex china,state street spdr s and p emerging markets ex china
XCOM|corgi all commodities 2x daily
XCSH|xfunds 1 3 month box
XDAT|franklin exponential data
XDEC|ft vest equity enhance and moderate buffer december,ft vest us equity enhance and moderate buffer december
XDEF|xtrackers europe defense technologies
XDIV|roundhill s and p 500 no dividend target
XDLR|lazard non dollar active income
XDQQ|innovator growth accelerated quarterly
XDSQ|innovator equity accelerated quarterly,innovator us equity accelerated quarterly
XDTE|roundhill s and p 500 0dte covered call strategy
XEMD|bondbloxx jp morgan usd emerging markets 1 10 year bond
XEML|xtrackers europe market leaders
XES|s and p oil and gas equipment and services,spdr s and p oil and gas equipment and services,state street spdr s and p oil and gas equipment and services
XEUR|corgi europe equities 2x daily
XEY|graniteshares yieldboost ether
XFEB|ft vest equity enhance and moderate buffer february,ft vest us equity enhance and moderate buffer february
XFIV|bondbloxx bloomberg five year target duration treasury,bondbloxx bloomberg five year target duration us treasury
XFLX|fundx flexible
XHB|s and p homebuilders,spdr s and p homebuilders,state street spdr s and p homebuilders
XHE|s and p health care equipment,spdr s and p health care equipment,state street spdr s and p health care equipment
XHLF|bondbloxx bloomberg six month target duration treasury,bondbloxx bloomberg six month target duration us treasury
XHOA|corgi real estate 2x daily,corgi us real estate 2x daily
XHS|s and p health care services,spdr s and p health care services,state street spdr s and p health care services
XIDE|ft vest equity buffer and premium income december,ft vest us equity buffer and premium income december
XIDV|franklin international dividend booster,franklin international dividend booster index
XIGV|defiance 100 technology ex software,defiance us 100 tech ex software,defiance us 100 technology ex software
XIJN|ft vest equity buffer and premium income june,ft vest us equity buffer and premium income june
XIMR|ft vest equity buffer and premium income march,ft vest us equity buffer and premium income march
XISE|ft vest equity buffer and premium income september,ft vest us equity buffer and premium income september
XITK|factset innovative technology,spdr factset innovative technology,state street spdr factset innovative technology
XIWC|corgi micro cap 2x daily,corgi us micro cap 2x daily
XJAN|ft vest equity enhance and moderate buffer january,ft vest us equity enhance and moderate buffer january
XJH|ishares esg select screened s and p mid cap
XJR|ishares esg select screened s and p small cap
XJUL|ft vest equity enhance and moderate buffer july,ft vest us equity enhance and moderate buffer july
XJUN|ft vest equity enhance and moderate buffer june,ft vest us equity enhance and moderate buffer june
XKRE|corgi regional banks 2x daily,corgi us regional banks 2x daily
XLB|materials spdr,state street materials select sector spdr
XLBI|materials premium income,materials spdr premium income,state street materials select sector spdr premium income
XLBX|corgi materials 2x daily,corgi us materials 2x daily
XLC|communication services spdr,state street communication services select sector spdr
XLCD|microsectors 3x short communication services etns
XLCI|communication services premium income,communication services spdr premium income
XLCU|microsectors 3x long communication services etns
XLE|energy spdr,state street energy select sector spdr
XLEI|energy premium income,energy spdr premium income,state street energy select sector spdr premium income
XLEM|s and p 500 energy market sector,s and p 500 energy market sector spdr,state street s and p 500 energy market sector spdr
XLEX|corgi energy 2x daily,corgi us energy 2x daily
XLF|financial spdr,state street financial select sector spdr
XLFI|financial premium income,financial spdr premium income,state street financial select sector spdr premium income
XLFX|corgi financials 2x daily,corgi us financials 2x daily
XLG|invesco s and p 500 top 50
XLI|industrial spdr,state street industrial select sector spdr
XLII|industrial premium income,industrial spdr premium income,state street industrial select sector spdr premium income
XLIX|corgi industrials 2x daily,corgi us industrials 2x daily
XLK|state street technology select sector spdr,technology spdr
XLKI|state street technology select sector spdr premium income,technology premium income,technology spdr premium income
XLKM|s and p 500 technology market sector,s and p 500 technology market sector spdr,state street s and p 500 technology market sector spdr
XLKX|corgi technology 2x daily,corgi us technology 2x daily
XLP|consumer staples spdr,state street consumer staples select sector spdr
XLPD|microsectors 3x short consumer staples etns
XLPM|s and p 500 consumer staples market sector,s and p 500 consumer staples market sector spdr,state street s and p 500 consumer staples market sector spdr
XLPU|microsectors 3x long consumer staples etns
XLPX|corgi consumer staples 2x daily,corgi us consumer staples 2x daily
XLRE|real estate,real estate spdr,state street real estate select sector spdr
XLRI|real estate premium income,real estate spdr premium income,state street real estate select sector spdr premium income
XLSI|consumer staples premium income,consumer staples spdr premium income
XLSR|sector rotation,state street us sector rotation
XLU|state street utilities select sector spdr,utilities spdr
XLUI|state street utilities select sector spdr premium income,utilities premium income,utilities spdr premium income
XLUX|corgi us utilities 2x daily,corgi utilities 2x daily
XLV|health care,health care spdr,state street health care select sector spdr
XLVI|health care premium income,health care spdr premium income,state street health care select sector spdr premium income
XLVX|corgi healthcare 2x daily,corgi us healthcare 2x daily
XLY|consumer discretionary spdr,state street consumer discretionary select sector spdr
XLYI|consumer discretionary premium income,consumer discretionary spdr premium income
XLYM|s and p 500 consumer discretionary market sector,s and p 500 consumer discretionary market sector spdr
XLYX|corgi consumer discretionary 2x daily,corgi us consumer discretionary 2x daily
XMAG|defiance large cap ex mag 7
XMAR|ft vest equity enhance and moderate buffer march,ft vest us equity enhance and moderate buffer march
XMAY|ft vest equity enhance and moderate buffer may,ft vest us equity enhance and moderate buffer may
XME|s and p metals and mining,spdr s and p metals and mining,state street spdr s and p metals and mining
XMHQ|invesco s and p midcap quality
XMLV|invesco s and p midcap low volatility
XMMO|invesco s and p midcap momentum
XMPT|vaneck cef muni income
XMVM|invesco s and p midcap value with momentum
XNAV|fundx aggressive
XNDX|tradr 2x long xndu daily
XNOV|ft vest equity enhance and moderate buffer november,ft vest us equity enhance and moderate buffer november
XNTK|nyse technology,spdr nyse technology,state street spdr nyse technology
XOCT|ft vest equity enhance and moderate buffer october,ft vest us equity enhance and moderate buffer october
XOEF|ishares s and p 500 ex s and p 100
XOEX|xtrackers s and p 100 ex top 20
XOMO|yieldmax xom option income strategy
XOMX|direxion daily xom bull 2x
XONE|bondbloxx bloomberg one year target duration treasury,bondbloxx bloomberg one year target duration us treasury
XOP|s and p oil and gas exploration and production,spdr s and p oil and gas exploration and production
XOVL|defiance daily target 2x long xovr
XOVR|ershares private public crossover
XPAV|corgi infrastructure 2x daily,corgi us infrastructure 2x daily
XPAY|roundhill s and p 500 target 20 managed distribution
XPEG|leverage 2x long xpev daily
XPH|s and p pharmaceuticals,spdr s and p pharmaceuticals,state street spdr s and p pharmaceuticals
XPND|first trust expanded technology
XPP|proshares ultra china 50,proshares ultra ftse china 50
XPU|kick cpu,kick cpu index
XQBT|amplify top 10 quantum
XQQI|neos boosted nasdaq 100 high income
XQTM|corgi quantum computing 2x daily
XRLX|fundx conservative
XRMI|global x s and p 500 risk managed income
XRP|bitwise xrp
XRPC|canary xrp
XRPI|volatility xrp
XRPM|amplify xrp 3 monthly option income
XRPR|rex osprey xrp
XRPT|volatility xrp 2x
XRPZ|franklin xrp
XRT|s and p retail,spdr s and p retail,state street spdr s and p retail
XSD|s and p semiconductor,spdr s and p semiconductor,state street spdr s and p semiconductor
XSEM|corgi semiconductors 2x daily,corgi us semiconductors 2x daily
XSEP|ft vest equity enhance and moderate buffer september,ft vest us equity enhance and moderate buffer september
XSHD|invesco s and p smallcap high dividend low volatility
XSHP|kurv spacex enhanced income
XSHQ|invesco s and p smallcap quality
XSLV|invesco s and p smallcap low volatility
XSMO|invesco s and p smallcap momentum
XSOE|wisdomtree emerging markets ex state owned enterprises
XSPC|vegashares space and ai
XSPI|neos boosted s and p 500 high income
XSVM|invesco s and p smallcap value with momentum
XSVN|bondbloxx bloomberg seven year target duration treasury,bondbloxx bloomberg seven year target duration us treasury
XSW|s and p software and services,spdr s and p software and services,state street spdr s and p software and services
XT|ishares future exponential technologies
XTAI|corgi taiwan 2x daily
XTAP|innovator equity accelerated plus april,innovator us equity accelerated plus april
XTEN|bondbloxx bloomberg ten year target duration treasury,bondbloxx bloomberg ten year target duration us treasury
XTJA|innovator equity accelerated plus january,innovator us equity accelerated plus january
XTJL|innovator equity accelerated plus july,innovator us equity accelerated plus july
XTL|s and p telecom,spdr s and p telecom,state street spdr s and p telecom
XTN|s and p transportation,spdr s and p transportation,state street spdr s and p transportation
XTOC|innovator equity accelerated plus october,innovator us equity accelerated plus october
XTR|global x s and p 500 tail risk
XTRE|bondbloxx bloomberg three year target duration treasury,bondbloxx bloomberg three year target duration us treasury
XTWO|bondbloxx bloomberg two year target duration treasury,bondbloxx bloomberg two year target duration us treasury
XTWY|bondbloxx bloomberg twenty year target duration treasury,bondbloxx bloomberg twenty year target duration us treasury
XUDV|franklin dividend booster,franklin us dividend booster index
XUSM|marketdesk international momentum
XUSP|innovator uncapped accelerated equity,innovator uncapped accelerated us equity
XV|simplify target 15 distribution
XVAD|ft vest amd and target income
XVAI|ft vest ant and target income
XVAP|ft vest aapl and target income
XVAZ|ft vest amzn and target income
XVGL|ft vest goog and target income
XVMS|ft vest msft and target income
XVMT|ft vest meta and target income
XVNV|ft vest nvda and target income
XVPT|ft vest pltr and target income
XVSP|ft vest spcx and target income
XVTS|ft vest tsla and target income
XVV|ishares esg select screened s and p 500
XW|corgi ex equities 2x daily,corgi ex us equities 2x daily
XWNG|amplify top 10 space
XX|roundhill s and p 500 target 10 000 2030
XXQQ|subversive growth 100 redacted
XXRP|teucrium 2x long daily xrp
XXSP|subversive s and p 500 redacted
XXV|simplify ancorato target 25 distribution
XXX|cyber hornet s and p 500 and xrp 75 25 strategy
XYLD|global x s and p 500 covered call
XYLG|global x s and p 500 covered call and growth
XYZG|leverage 2x long xyz daily
XYZY|yieldmax xyz option income strategy
YALL|truth social god bless america
YANG|direxion daily china bear 3x,direxion daily ftse china bear 3x
YANT|yieldmax ant option income strategy
YASX|yorkville america space,yorkville america space index
YBIT|yieldmax bitcoin option income strategy
YBST|graniteshares yieldboost single stock universe
YBTC|roundhill bitcoin covered call strategy
YBTY|graniteshares yieldboost topyielders
YCL|proshares ultra yen
YCLO|franklin bsp clo
YCS|proshares ultrashort yen new
YDEC|ft vest international equity moderate buffer december
YEAR|ab ultra short income
YETH|roundhill ether covered call strategy
YFFI|indexperts yield focused fixed income
YFYA|yields for you income strategy a
YGLD|simplify gold strategy
YINN|direxion daily china bull 3x,direxion daily ftse china bull 3x
YJUN|ft vest international equity moderate buffer june
YLD|principal active high yield
YLDE|franklin clearbridge enhanced income
YLDS|harbor arena structured income
YLDW|westwood enhanced income opportunity
YLDY|horizon high income
YMAG|yieldmax magnificent 7 of option income etfs
YMAR|ft vest international equity moderate buffer march
YMAX|yieldmax universe of option income etfs
YNOT|horizon digital frontier
YO|amplify s and p 500 buffered autocallable yield opportunity
YOKE|yoke core
YQQQ|yieldmax short n100 option income strategy
YRAM|yieldmax memory and storage option income
YSAG|yall street physical silver
YSAU|yall street physical gold
YSEP|ft vest international equity buffer september
YSKH|yieldmax skhy option income strategy
YSPC|yieldmax spcx option income strategy
YSPY|graniteshares yieldboost spy
YUNG|corgi longevity consumer
YXI|proshares short china 50,proshares short ftse china 50
YYY|amplify cef high income
YYYM|amplify municipal cef high income
ZALT|innovator equity 10 buffer quarterly,innovator us equity 10 buffer quarterly
ZAP|global x electrification,global x us electrification
ZAPR|innovator equity defined protection 1 yr april
ZAUG|innovator equity defined protection 1 yr august
ZCAP|zacks small cap,zacks small cap core
ZCBA|global x zero coupon bond 2030
ZCBB|global x zero coupon bond 2031
ZCBC|global x zero coupon bond 2032
ZCBE|global x zero coupon bond 2033
ZCBF|global x zero coupon bond 2034
ZCBG|global x zero coupon bond 2035
ZDAY|bitwise ai cyber defense
ZDEK|innovator equity defined protection 1 yr december
ZDIS|virtus zevenbergen discovery growth
ZECP|zacks earnings consistent
ZECX|2x zcsh
ZFEB|innovator equity defined protection 1 yr february
ZHDG|zega buy and hedge
ZHOG|f m opportunistic income
ZINC|zacks income
ZINN|virtus zevenbergen innovative growth
ZJAN|innovator equity defined protection 1 yr january
ZJUL|innovator equity defined protection 1 yr july
ZJUN|innovator equity defined protection 1 yr june
ZMAR|innovator equity defined protection 1 yr march
ZMAY|innovator equity defined protection 1 yr may
ZMUN|f m ultrashort tax free municipal
ZNOV|innovator equity defined protection 1 yr november
ZOCT|innovator equity defined protection 1 yr october
ZROZ|pimco 25 year zero coupon treasury exchange traded,pimco 25 year zero coupon us treasury index exchange traded
ZSEP|innovator equity defined protection 1 yr september
ZSL|proshares ultrashort silver
ZTAX|x square municipal income
ZTEN|f m 10 year investment grade corporate bond
ZTOP|f m high yield 100
ZTRE|f m 3 year investment grade corporate bond
ZTWO|f m 2 year investment grade corporate bond
ZVOL|volatility premium plus
"""

EVERYDAY = set("""17 education and technology group,3 e network technology group,abbott,abc,adobe,agriculture,air force ones,air products,air t,airlines,alamo,albany,alight,align,alignment,ally,alphabet,amc,american century quality growth,american century quality value,american century us quality growth,american century us quality value,american financial,american financial group,american girl,american international,american international group,american public education,american states water,american states water company,american water,american water works,american water works company,american well,amplitude,andersen,android,ani,anthem,apa,api,apple,arch,ardent,ares,argentina,ark,arm,array,arrow,ars,ashland,at and t,atlas,ats,aura,australia,axis,b and g,b y d,ball,bandwidth,bank first,bank of america,bank of the james financial group,banks,banner,barclays,bark,batman,battlefield,baxter,bce,beacon,beam,beats,best buy,best buy co,best western,bet,better help,bill,biotech,blackberry,block,bloom,bloomberg,blue gold,blue gold limited,bmw,bose,box,boyd,brady,brazil,bread,bridgewater,british american,brooks,brown and,brown and brown,brunswick,buckle,bullish,butterfly,buzzfeed,c and f,c and f financial,cabot,cactus,cadre,canaan,canada,canes,capital city,capital city bank,capital city bank group,capital group growth,capital group large growth,capital group large value,capital group us large growth,capital group us large value,capital one,capital one financial,capri,cardinal,carlisle,carnival,carpenter,carriage,carrier,castle,catalyst,caterpillar,cato,cbs,century 21,cgi,chanel,charter,chase,check point,chime,china,china internet,chips,chord,chrome,church and,cincinnati,citadel,climb,cms,cnn,coach,coastal,cohen,coherent,coke,columbia,comcast,commerce,commodities,community financial,community financial system,community health systems,community trust,compass,copa,cousins,cover girl,crane,crawford,crossfit,crown,cummins,cybersecurity,dana,data i o,dave,dawn,dell,deloitte,delta,deluxe,depends,design,deutsche,devon,dine,discord,discover,dish,dodge,dole,dominion,donaldson,dover,dow,driven,duke,dyson,e l f,e trade,ea,eagle,east west,eaton,ebay,ecb,edison,elastic,element,ellington,employers,enact,encompass,encore,energy focus,energy services of america,ennis,ensure,enterprise,eos,equinox,equitable,ericsson,espn,esquire,establishment,ethos,eton,europe,eve,everest,expand,f and m bank,facebook,fanatics,farmland,fedex,fender,ferguson,fidelity,figs,figure,figure technology,financials,fire tv,fireball,first american,first bank,first business financial services,first capital,first financial,first internet,first trust,first trust natural gas,first trust water,first watch,first western financial,five below,five guys,five star,flex,fluent,food 4 less,food network,ford,fortnite,forum,forward air,fossil,fox,france,free people,frontier,frontline,fulton,future long short,gaia,game stop,game your game,gap,genesis,genie,geo,germany,getty,gibraltar,glacier,glad,gladstone,google,grab,graham,grail,gravity,gray,greece,greene,h e b,h world,h world group,h world group limited,hackett,hallmark,hanover,harmonic,harmony,harrow,hawkins,hayward,health care,hercules,here group limited,hers,hilltop,hippo,honda,hp,hsbc,huawei,hub,huntington,icon,icu,ikea,imax,immersion,in n out,india,indie,information services group,ing,innovate,insight,inspire,instagram,intel,inter,interface,international paper,international paper company,intrusion,ipad,iphone,israel,italy,itt,itunes,j long group,j long group limited,jackson,jacobs,jade,janus,japan,java,jazz,jefferson,jin,kelly,kirby,kite,knowles,korea,ladder,landmark,large company class,latham,lattice,lear,lego,lexicon,life time group,ligand,lincoln,lindsay,lineage,liquidity,lithium,long table growth,lumen,m and t,m and t bank,madden,magna,main international,main street capital,man u,man united,mara,marathon,marcus,mars,marsh,marvel,mastercard,match,match group,matthews,maximus,maze,mechanics,mercantile,mercedes,merchants,merck,mercury,meridian,merit,merlin,mesa,messenger,metropolitan,mexico,mfa,miami,michaels,microsoft,miller,mind technology,minerals,mobility,model 3,model s,model y,mohawk,molina,monster,mosaic,motorola,mueller,my size,myers,n able,nasdaq,national bank,national capital,natural gas,natural gas services,natural gas services group,natural light,nbc,nerdy,nest,netflix,neutron,new found gold,new york post,new york times,new york times company,newell,nice,nintendo,noah,nokia,nomad,noodles,north face,northeast,northwest,norwood,notion,nov,nova,nrc,nvidia,odyssey,oil and gas,oil services,oil states,oil states international,old national,old second,on running,one gas,one medical,one stop systems,open door,open table,open text,opera,oracle,orion,oscar,otis,outdoor,outlook,oxford,par,park national,parsons,pathfinder,patrick,patron,pattern,pcb,pdf,peabody,pearson,penguin,penn,performance food,performance food group,performance food group company,perimeter,permian,pics,piedmont,pilot,ping,pinnacle,play station,playboy,playstation,poet,poland,pool,porch,post its,postal,powell,ppg,ppl,prelude,princeton,principal,priority,prog,progressive,prospect,prosperity,protagonist,proto,prudential,public policy,pulse,quantum,raid,rapport,reading international,ready capital,red river,redwood,reeds,reformation,regal,regions,regis,relay,reliance,renew,reservoir,revolve,rhythm,ring,river city,river city bank,robotics,rocket,rocky,rogers,rolex,root,roper,ross,royalty,rpm,rum,rush,ryder,s and p,s and p bank,s and p china,s and p health care services,s and t,sabre,samsung,scholastic,sea limited,sea world,seaboard,security national financial,seer,semis,seneca,seven up,shark,shell,shore,short s and p,sierra,signal,silence,silicon,sinclair,snail,snap,snickers,snowflake,so young international,sonic,sony,sos,sound financial,sound group,south park,southwest,space x,spain,spam,spectrum,sphere,spire,spotify,sprint,square,staples,star group,state street,steam,stewards,stoke,straight talk,strategy,stride,stripe,strive,subway,super 8,super hi,super hi international,superman,supreme,surface,switzerland,tactile,taiwan,take two,tango,tapestry,target,tat,telegram,tenet,tennant,tesla,the bank,the new york times,the north face,the simply good,the uk,thor,three x s and p,tic,tide,tim,toast,top financial,top financial group,top financial group limited,total international,total market,tower,toyota,triumph,tron,truly,trump,truth social,truth social america first,truth social american energy security,turkey,twitter,tyler,u power,u power limited,uber,united fire,united fire group,united natural,united states 12 month natural gas,united states 12 month oil,united states oil,unity,universal,uranium,us gold,us large company class,utilities,vale,value line,valve,vanguard,vantage,velocity,venture,vera,verizon,versa,vertex,vietnam,viking,viper,visa,vista,vodafone,voyager,w p,walgreens,walmart,washington trust,waters,weibo,werner,western new england,western union,western union company,where food comes from,whoop,wilson,winchester,windows,wise,woodward,work medical technology group,worthington,wwe,x energy,x financial,x games,xbox,york space,york space systems,york water,york water company,youtube,yum,zebra,zeta,zoom""".split(","))  # names that are also ordinary words, like Target and Top
WELL_KNOWN = set("A AA AADX AAL AAMI AAOI AAON AAPG AAPL AAT AAUC ABBV ABCB ABCL ABEV ABG ABM ABSI ABT ABVX ACAD ACCV ACEL ACGL ACHC ACHR ACI ACIW ACLS ACM ACMR ACN ACT AD ADBE ADC ADEA ADI ADM ADMA ADP ADPT ADRX ADT ADUS AEE AEG AEHR AEIS AEM AEP AER AERO AFG AFL AFRM AFYA AG AGCO AGI AGIO AGL AGLT AGM AGNC AGO AGRO AGX AGYS AHG AHR AIG AIIR AIN AIR AIT AIZ AJG AKAM AKR ALAB ALB ALC ALG ALGM ALGN ALGT ALH ALHC ALK ALKS ALKT ALL ALLE ALLY ALM ALMR ALNT ALNY ALRM ALSN ALV ALX AM AMAL AMAT AMBA AMBP AMBQ AMC AMCR AMD AME AMG AMGN AMH AMKR AMLX AMN AMP AMPH AMPL AMPX AMR AMRC AMRX AMRZ AMSC AMT AMTM AMX AMZN AN ANAB ANDE ANDG ANET ANF ANIP ANRO ANT AON AORT AOS APA APAM APD APG APH APLD APLE APO APP APPF APPN APTV AQN AR ARCB ARCC ARCO ARDT ARE ARES ARGX ARHS ARIS ARLO ARLP ARM ARMK AROC ARQT ARR ARW ARWR ARX ARXS ASAN ASB ASH ASIC ASML ASND ASR ASST ASTH ASTS ASX ATAT ATEC ATEN ATEX ATHM ATI ATLC ATMU ATO ATR ATRC ATRO ATS AU AUB AUGO AUPH AUR AVA AVAH AVAV AVEX AVGO AVLN AVNT AVPT AVT AVTR AVY AWI AWK AWR AX AXGN AXON AXP AXS AXSM AXTA AXTI AYA AYI AZTA AZZ B BA BABA BAC BAH BALL BAM BANC BAND BANF BANR BAP BATRA BAX BB BBAR BBD BBIO BBNX BBT BBUC BBVA BBY BC BCAT BCC BCE BCH BCO BCPC BCRX BCS BDC BDJ BDX BE BEAM BEKE BELFB BEP BEPC BETA BFAM BFC BFH BFLY BG BGC BGR BGSI BHC BHE BHF BHP BHRB BHVN BIIB BILI BILL BIO BIP BIRK BJ BJRI BKD BKE BKNG BKR BKT BKU BKV BL BLBD BLCO BLKB BLLN BLSH BLTE BLX BMA BMI BMNR BMO BMRN BMY BN BNL BNS BNTX BNY BOBS BOH BOKF BOOT BORR BOX BR BRBR BRC BRKR BRO BRSL BRVE BRX BRZE BSAC BSBR BSM BSP BSX BSY BTE BTG BTI BTSG BTU BTX BUD BULL BURL BUSE BVN BWA BWIN BWLP BWXT BXDC BXMT BXP BY BYD BZ C CAAP CACC CACI CAE CAG CAH CAI CALM CALX CALY CAMT CAR CARG CARR CART CASH CASY CAT CATY CAVA CB CBC CBL CBLL CBRE CBRL CBRS CBSH CBT CBU CC CCC CCEC CCEP CCI CCJ CCK CCL CCS CCU CCZ CDE CDNA CDNS CDP CDRE CDW CE CEG CELC CELH CENTA CENX CEPU CERT CET CF CFG CG CGAU CGNX CGON CHA CHCO CHD CHDN CHE CHEF CHH CHKP CHRD CHRN CHRW CHT CHTR CHYM CI CIB CIEN CIFR CIG.C CIGI CII CINF CL CLBK CLBT CLDX CLF CLH CLMT CLOV CLS CLSK CLVT CLX CM CMBT CMC CMCSA CME CMG CMI CMPR CMPS CMRE CMS CNA CNC CNH CNI CNK CNM CNMD CNO CNOB CNP CNQ CNR CNS CNX CNXC CNXN COAG COCO CODI COF COGT COHR COHU COIN COKE COLB COLD COLM COMP CON COO COP COR CORT CORZ COST COTY CP CPA CPAY CPB CPK CPNG CPRI CPRT CPT CQP CR CRAI CRBG CRC CRCL CRCT CRDO CRGY CRH CRI CRK CRL CRM CRON CRS CRSP CRSR CRTO CRUS CRVL CRWD CSCO CSGP CSL CSQ CSQR CSTL CSTM CSW CSWC CSX CTAS CTBI CTOS CTRE CTRI CTS CTSH CTVA CTY CUBE CUBI CURB CUZ CVBF CVE CVI CVLT CVNA CVS CVSA CVX CW CWEN CWK CWST CWT CX CXM CXT CXW CYTK CZR D DAC DAL DAN DAO DAR DAVE DB DBD DCI DCO DCOM DD DDOG DE DECK DEI DELL DEO DFIN DFTX DG DGII DHC DHR DHT DINO DIOD DIS DK DKL DKS DLB DLO DLR DMC DMLP DMRA DNLI DNN DNOW DNTH DOC DOCN DOCS DOLE DOO DORM DOV DOW DOX DPC DRD DRH DRI DRS DRTS DRVN DSGX DT DTE DTM DUK DVA DVN DX DXC DXPE DY DYN E EAT EBAY EBC EC ECAT ECG ECHO ECL ECO ECPG ECVT ED EDU EE EEFT EFC EFOR EFSC EFXT EG EGO EGP EHC EIX EL ELAN ELE ELF ELPC ELS ELV ELVN EMA EMBJ EME EMN EMR ENB ENIC ENLT ENOV ENPH ENR ENS ENSG ENTG ENVA EOG EPAC EPAM EPC EPD EPR EPRT EQH EQNR EQPT EQT EQX ERAS ERIC ERIE ERO EROC EROK ES ESAB ESE ESI ESLT ESNT ESQ ESS ESTA ESTC ETHA ETN ETON ETOR ETR ETV EVCM EVER EVR EVRG EVTC EW EWBC EWTX EXC EXE EXEL EXK EXLS EXP EXPD EXPE EXPO EXTR EYE EZPW F FA FAF FANG FAST FBIN FBK FBP FCF FCFS FCN FCNCA FCPT FCX FDS FDX FDXF FE FELE FER FERG FFBC FFIN FFIV FG FHB FHI FHN FIBK FICO FIGR FIGS FIS FITB FIVN FIX FIZZ FLEX FLG FLNG FLOC FLR FLS FLUT FLY FLYW FMBH FMS FMX FN FNB FND FNF FNV FOIL FOR FORM FORTY FOUR FOXA FPS FR FRA FRHC FRME FRMEP FRMI FRNM FRO FROG FRSH FRT FRVO FSK FSLR FSLY FSM FSS FSUN FSV FTAI FTDR FTI FTNT FTRE FTS FTV FUL FULT FUTU FWONK G GAB GABC GAM GATX GBCI GBDC GCMG GCT GD GDS GDV GDYN GE GEF.B GEHC GEL GEN GENB GENI GEO GFF GFI GFL GFR GFS GGAL GGB GH GHC GHRS GIB GIC GIII GIL GILD GIS GJS GKOS GL GLBE GLIBK GLNG GLOB GLP GLPI GLW GLXY GM GMAB GME GMED GNL GNRC GNTX GNW GO GOLD GOLF GOOGL GPC GPCR GPGI GPI GPK GPOR GRAB GRAL GRBK GRC GRDN GRFS GRND GS GSAT GSHD GSK GSL GTES GTLB GTX GTY GVA GWRE GWW GXO H HAE HAFN HAL HALO HAS HASI HAWK HAYW HBAN HBM HBNB HBT HCA HCC HCI HCM HCSG HDB HE HEI HEPS HESM HG HGTY HGV HHH HIG HII HIMS HIMX HIW HL HLF HLI HLIO HLIT HLMN HLN HLNE HLT HMC HMN HMY HNGE HNI HOMB HON HOOD HOPE HOS HP HPE HQY HR HRI HRL HRMY HROW HSAI HSBC HSIC HST HSY HTFL HTGC HTH HTHT HTO HUBB HUBG HUBS HUM HUN HURN HUT HWC HWKN HWM HXL HYMC HZN IAG IART IBIT IBKR IBM IBN IBP IBRX IBTA ICE ICFI ICL ICLR ICUI IDA IDCC IDT IDXX IDYA IEP IESC IEX IFF IFS IHG IHS IIPR ILMN IMAX IMCR IMKTA IMNM IMO IMOS IMVT INBX INCY INDB INFQ INFY ING INGM INGR INIO INNV INSM INSP INSW INTA INTC INTR INTU INVA INVH INVX IOND IONQ IONS IOSP IOT IOVA IP IPAR IPGP IQMX IQV IR IRDM IREN IRM IRMD IRON IRT IRTC IRWD ISRG IT ITRI ITRN ITT ITUB ITW IVT IX J JAN JAZZ JBHT JBIO JBL JBLU JBS JBTM JCAP JCI JD JEF JHX JJSF JKHY JLL JMKE JNJ JOBY JOE JOYY JPM JXN KAI KALU KARD KARO KB KBH KBR KC KD KDP KEN KEP KEX KEY KEYS KFY KGC KGS KHC KIM KKR KLAC KLAR KLIC KLRA KMB KMI KMPR KMT KMTS KN KNF KNSA KNSL KNTK KNX KO KOD KOF KR KRC KRG KRMN KRP KRSA KRYS KSPI KSS KT KTB KTOS KVYO KWR KYIV KYMR KYN L LAD LADR LAMR LASR LAUR LAZ LB LBRT LBRX LBTYA LCID LCII LCLN LDOS LEA LECO LEGN LEN LEU LEVI LFST LFTO LFUS LGN LGND LH LHX LI LIF LIFE LII LILAK LIME LIN LIND LINE LION LITE LIVN LKFN LKFT LKQ LLY LLYVA LMAT LMRI LMT LNC LNG LNT LNTH LOAR LOB LOGI LOMA LOPE LOW LPG LPL LPLA LPX LQDA LQDT LRCX LRN LSCC LSPD LSTR LTC LTH LTM LULU LUMN LUNR LUV LUXE LVS LW LYB LYCA LYG LYNX LYV MA MAA MAAS MAC MAIN MAIR MAN MANE MANH MAR MARA MAS MAT MATX MAZE MBC MBGL MBIN MBLY MBX MC MCD MCHB MCHP MCK MCO MCRI MCY MD MDA MDB MDGL MDLN MDLZ MDT MDU MEDP MELI MEOH MESO MET META MFC MFG MFP MGA MGEE MGM MGNI MGRC MGRT MGY MH MHD MHK MHO MIAX MICC MIDD MIN MIR MIRM MIY MKC.V MKL MKSI MKTX MLCO MLI MLKN MLM MLTX MLYS MMED MMM MMS MMSI MMYT MNDY MNKD MNR MNSO MNST MO MOD MOG.B MOH MORN MOS MP MPC MPLX MPT MPWR MQ MQY MRCY MRK MRP MRSH MRVI MRVL MRX MSA MSCI MSEX MSFT MSGE MSGK MSGR MSI MSM MT MTB MTCH MTD MTDR MTG MTH MTRN MTSI MTX MTZ MU MUA MUC MUFG MUJ MUR MWA MWH MXL MYI MYRG MZTI NAMS NAN NANO NAT NATL NAVN NBHC NBIS NBIX NBN NBR NBTB NBTX NCLH NCNO NCV NDAQ NDSN NE NEE NEM NEO NEOG NESR NET NEU NEXA NEXT NFG NG NGG NGL NGVT NHC NHI NHP NI NIC NICE NIO NIQ NJR NLST NLY NMIH NMM NMR NMRK NN NNI NNN NOC NOG NOK NOMD NOV NOVT NOW NP NPK NPO NRG NRIX NRP NSC NSIT NSP NSSC NTAP NTB NTCT NTES NTLA NTNX NTR NTRA NTRS NTSK NTST NU NUE NUTX NUVB NVAX NVCR NVDA NVGS NVMI NVO NVR NVS NVST NVT NVTS NWBI NWG NWL NWN NWSA NXE NXPI NXST NXT NYAX NYT O OBDC OBX OC OCFC OCTV OCUL ODC ODFL OFG OGC OGE OGS OHI OII OKE OKLO OKTA OLED OLLI OLN OMAB OMC OMCL OMER OMF ON ONB ONC ONDS ONTO OPCH OPK OPLN OPRA OR ORA ORCL ORI ORKA ORLY OSBC OSCR OSIS OSK OSW OTEX OTF OTIS OTTR OUST OUT OVV OWL OXY OZK P PAA PAAS PAC PACS PAG PAGP PAGS PAHC PAM PANW PARR PATH PATK PAX PAY PAYC PAYO PAYP PAYX PB PBA PBF PBH PBI PBLS PBR PBT PCAR PCG PCOR PCTY PCVX PD PDD PDFS PDI PDM PDO PDS PEB PEBO PECO PEG PEGA PEN PENG PENN PEP PFG PFGC PFS PFSI PG PGEN PGNY PGR PGY PH PHG PHI PHIN PHM PHVS PI PIPR PJT PK PKG PKX PL PLAB PLBL PLD PLGO PLMR PLPC PLSE PLTR PLUG PLUS PLXS PM PNC PNFP PNR PNTG PNW PODD PONY POOL POR POST POWI POWL PPC PPG PPL PPTA PR PRAX PRCH PRCT PRDO PRG PRGO PRGS PRI PRIM PRK PRKS PRLB PRM PRMB PRSU PRU PRVA PS PSMT PSN PSO PSQL PTC PTCT PTEN PTGX PTON PTRN PUBM PUK PURR PVH PVLA PWR PYPL Q QBTS QCRH QGEN QLYS QNST QNT QQQX QS QSR QTWO QUBT QURE QXO R RAL RAPP RARE RBA RBC RBCAA RBLX RBRK RCI RCL RCUS RDN RDNT RDVT RDW RDWR RDY REAL REF REG REGN RELX RELY REPL RES REX REXR REYN REZI RF RGA RGC RGEN RGLD RGTI RHI RHLD RHP RIG RIO RIOT RITM RIVN RJF RKLB RKT RL RLAY RLI RLJ RLX RMBS RMD RNG RNR RNST RNW ROAD ROG ROIV ROK ROP ROST RPD RPM RPRX RQI RRC RRR RRX RS RSG RSI RSKD RTO RTX RUM RUN RUSHA RVLV RVMD RVT RVTY RXO RXRX RY RYAAY RYAN RYN RYTM RYZ S SA SAFT SAH SAIA SAIC SAIL SAM SAN SANM SAP SARO SBAC SBCF SBGI SBH SBLK SBRA SBS SBSW SBUX SCCO SCHW SCI SCL SDGR SDRL SEB SEDG SEI SEIC SENEA SEPN SEZL SF SFBS SFD SFL SFNC SGHC SGI SGRY SHC SHG SHLS SHO SHOO SHOP SHW SIBN SIG SIGI SII SIM SIMO SIND SIRI SITE SITM SJM SKE SKHY SKM SKT SKWD SKY SKYD SKYW SLAB SLB SLDE SLF SLG SLGN SLM SLN SLS SLVM SM SMA SMCI SMDS SMFG SMG SMMT SMPL SMR SMTC SN SNA SNAP SNDA SNDK SNDR SNEX SNN SNOW SNPS SNX SOBO SOFI SOLS SOLV SON SONY SOUN SPB SPCX SPG SPGI SPH SPHR SPNT SPOT SPSC SPTX SPXC SQM SR SRAD SRCE SRE SRPT SRRK SSB SSD SSL SSMR SSNC SSRM ST STAA STAG STBA STC STDN STE STEP STGW STLD STM STN STNE STNG STOK STRA STRL STT STUB STVN STWD STX STZ SU SUI SUNB SUPN SUZ SVM SVV SW SWIM SWK SWKS SWX SXI SXT SYBT SYF SYK SYM SYNA SYRE SYY TAC TAK TAL TALO TAP TARS TBBB TBBK TCBK TCOM TD TDC TDG TDOC TDS TDW TDY TEAM TECK TEL TEM TEN TENB TEO TER TEVA TEX TFC TFII TFIN TFPM TFSL TFX TGB TGLS TGS TGT TGTX TH THC THG THO THRM TIC TIGO TILE TIMB TJX TK TKC TKO TKR TLK TLN TLX TM TMDX TME TMO TMP TMUS TNC TNDM TNET TNGX TNK TNL TOP TOWN TPB TPC TPG TPL TPR TR TRAX TREX TRGP TRI TRIN TRLN TRLV TRMB TRMD TRMK TRN TRNO TROW TRP TRS TRUP TRV TRVI TS TSAT TSEM TSHA TSLA TSLX TSM TSN TT TTAM TTAN TTC TTD TTE TTEK TTMI TTWO TU TV TVTX TW TWFG TWLO TWST TX TXG TXN TXNM TXR TXT TY TYL TYRA U UAL UBER UBS UBSI UCB UCTT UDR UE UEC UFCS UFPI UFPT UGI UGP UHAL UHAL.B UHS UI UL ULCC ULS UMBF UMC UMH UNF UNFI UNH UNM UNP UPBD UPS UPST URGN USAR USB USFD USLM USPH UTHR UTI UUUU UVE UWMC V VAC VALE VC VCEL VCRE VCTR VCYT VECO VEEV VEON VERA VERX VET VFS VG VGNT VIA VIAV VICI VICR VIK VIPS VIR VIRT VIST VIV VKTX VLO VLTO VLY VMC VMI VMRK VNO VNOM VNT VOD VOR VOYA VOYG VRDN VRNS VRSA VRSK VRSN VRT VRTX VSAT VSEC VSH VSNT VST VSTS VSXY VTMX VTOL VTR VTRS VVV VVVV VVX VYLR VYX VZ VZLA WAB WABC WAFD WAL WAT WAY WB WBI WBTN WCC WCN WD WDAY WDC WDFC WDS WEC WEN WERN WES WEX WF WFC WFG WFRD WGS WH WHD WHR WIT WIX WK WKC WLDN WLK WLTH WLY WMB WMG WMK WMS WOLF WOR WPC WPM WPP WRB WRD WS WSBC WSC WSE WSFS WSO WST WT WTFC WTM WTRG WTS WTTR WTW WU WULF WWB WWD WWW WY WYNN XE XEL XENE XERS XHR XMTR XNCR XOM XPEV XPO XPRO XRAY XXI XYL XYZ XZO YETI YMM YOU YPF YSWY YUM YUMC ZBH ZBIO ZBRA ZD ZETA ZG ZGN ZIM ZION ZLAB ZM ZS ZTO ZTS ZWS ZYME".split())  # worth a billion dollars or more, so likelier to be what you meant when a name is misheard
FUND_WORDS = []  # filled in the first time it's needed

MADE_BY, RUN_BY, BY_THEME, BY_STOCK, BY_FUND = table(MAKES), table(RUNS), table(THEMES), {**table(STOCKS), **table(SHORT)}, table(FUNDS)
EVERYDAY |= set("""agility,alaska,allegro,american,analog,applied,archer,arrow,ast,aurora,baker,bentley,boise,bristol,brightstar,cipher,citizens,clear,cliffs,columbia,constellation,crescent,crown,darling,elf,enterprise,equinox,extreme networks,firefly,franco,frost,galaxy,gen,hancock,hawaiian,imperial,interactive,intuitive,key bank,knight swift,legend biotech,leonardo,lincoln,mach,magnolia,main street,noble,norton,norwegian,onto,origin bank,owens,palo,parker,penske,planet,pony,range,raymond,realty,regal,regency,reynolds,rumble,ralph,savers,schneider,simon,solaris,stag,stanley,sterling,staar,tandem,thomson,titan,twist,united,urban,virgin,wells,willis,wolverine,zimmer,churchill,erie,essex,chesapeake,cathay,camden,armstrong,alexandria,allison,comstock,concentra,edwards,eastman,estee,houlihan,huron,ingles,juniper,kimberly,kinder,korn,lamar,norfolk,novo,patterson,piper,scotts,sherwin,thermo,tootsie,signet,credo,texas capital,kodak,bigbear,big bear,us bank,u s bank,td bank,new scale,golar,vf,mda,ibc,confluent,tempus,emerald,estee,wheaton,wells,weis,ingram,integra,santander,mitsubishi,planet,barrick,freeport,franco,lloyds,all birds,charge point,site one,shift 4,shift four,st micro,sound hound,black and decker,lending club""".split(","))  # the short names that are words too
CALLED = dict(line.split("|", 1) for line in NAMES.strip().splitlines())
NO_STOCK = table(PRIVATE)  # {"snickers": "mars"}
NOT_NAMES = set("abide able abolish about absolute abuses accelerate acceleration access accompanied achilles acids activation activism adam advanced afford ages agrees aires airing alan albeit alcohol alex alexander algae alicia alien alive allan allen alley allow allowed alloy alone ambrose anderson andrea andrew annex annoyed annually anthropology ants apex appoint approx areas arena argentine argues arise arises arrest artist asap asians asks assets assignment assure astronauts athlete atom atoms atop attacked attained attend attention australian automation automobiles avenue avon axle baba babies backing backs bahrain bail baker baking bale ballet balloons ballot bands bangs barriers base bass beads bean bear beard beast beds been beer began begin behaved belarus bell belle benson berries bert best bets bicycle bids bieber billion billionaire biology birch bird bishops bits black blake blame bland bloc blocks bloke blows blues boat boats bobby boil boiled boiler bold bolt bombers bonnie boobs book booklet books boot boots booze boris borough boss bosses bottled bout bowel bowen bowl bowler bowls bows boyle boys brace bracelet brag brain brains brass brazilian breaker breakout breaks bred breed breeze brett brian bricks bride brief bright brings brit broader broker bronx bronze browns bruins bryan bryce buck buckley bucks buddhist buds buffet build built bulgaria bulgarian bull bullet bullied bulls bunny burial burning burst buses bushes butt butterflies butts buys buzz cache cairo cake calorie calvin camera candle cannes cans capped capt cardinals career caring carrying cars cartel carter carved cases castro catch catches caused causes ceased ceiling celebrated celtics centres cents century cereal chairman changer channel chaos chap charged chart chased cheap checks cheeks cheers cheese chem chennai cherish chess chest chicks chip choice choose chop chores chose chris cindy cites cities city clad clarified clarity claudia clear clears clever clicks clinics clips clocks cloudy clyde coaster cock cody collar colombia colombian color colors colour colours combined comforting commence commodity commons communities company compelled compiled complained compose compound conceal confirms connection connectivity control converts convoy cook cooking cooler copies coping cops copying cores corey corp corps corpse corresponds cory couch council counsel counter counts county course covid cowboy cows cracker cracks craft creates cricket cringe croatia crowds crowns crying cuba cues culture cumberland cups curb curious curling current curry curse curved customary customer cutter cyrus dagger daily dakota daly dams dance dane dang danger daniel danielle dante darren dash data date dates david dead deal dealer dean debbie decay deck decks deed defends defensive define defines delayed delays deleting deliver delivery demand demise demo demon dems denied denies denis denise dennis dense dent deploy derby desire detail dial diane diaries dick died diet differ directive discarded discovers discovery divine dock docks docs doll donation dorm downhill doyle dozen dozens draft drain drained dramas drawn dreamed dreams drew drill drilled drive driver drowned dual duck ducks dudes duel dull dumbass duncan dungeon durham dust dusty duties dwell earned easily easter eclipse eddie eddy edible educate effort eggs eighty elaine elder elements elephants ella emerging ended ensured enter entire epic eric erik erin essay essence essex establishments esteem europa evans evelyn even excess expands eyebrows fabulous fade fairness fairy fallen fancy fanny fans fart fate fears feat feature features feed feeder feeding fees feet felix fertility feud fever fiber fibre fierce fifa fight fighter fighting filmed filter finances find finds fine finn fitting fixed flair flare flights floor flora flour flower flux flyer folder fooled foolish forehead formula fort fortune founder franz freaks freshwater friday friends fucks fueled fungi furry fury fuse fusion fuss future gardener gardner garner gases geared genes genetic genius gentle genuine golden gomez grace graft granted grape grass grease greedy greek grief griffin grill grips groove gross grounded groups grove grows guaranteed guitar guns hairy haley halt hands hang hanson happens harder harris harry hate hayes head headed healed hearing hears hearts heat heated heavier height heirs held helen hence herman hero heroic herring hide highlight highs hints hips hiring hoax hockey hold holds holes hollow holly holt holy homer hong hood hooks horace hosts hourly howard hughes hugs human humane hung hunt hurts hyde hygiene idaho idea ideally ideas idiots impress include includes indeed indian industrial industries indy infection infinite infinity ingredient initial initially innate inspired insult insulted insured intake intercourse interest intervals interviews into invest investments iran iraq irene ironic isaiah isis isnt israeli italian ivory jackie jailed jaws jays jeez jenna jenny jensen jerry jess jesse jews jihad johnny johnson jose joyce jude juice kaiser kara katie katy kendall kenyan kerry kevin killers killing killings kills kissed kisses knocked koch lace lacked ladies lads lagos lakes lamb lame land lands laps lapse later latter laurel laws lawyers layers leafs league leagues leaked leased leaves left legal legs leisure lend lent lesson lettuce levine lewis liaison liam liar lift liga lighthouse lightly liked limb lime linda linear lined liner links linux liquid lisa little lives lizard loaded locate locked loft logan logged logo logos lois looked lookout loops loose lore lose loss lost lotus louder louis louise loves loyalty luis lunar lure lust machine mackenzie madison magnet magnus maiden mailed males mankind manny many marc maria marie marine marines mario marion mark marked marker market marks married marrow marry mart martial marx mary masses mast matches mater material mates mats matter maureen maximize mcdonald mean meant meat meats mechanic median meds meet meets memes menu merchandise merchant mets might miles million mind mine minister mint misses mitch mobile mock mode models modes mohammad monsters mont monte mood moon morris morse moses motion mound mount muhammad munich murray musk mute mutually myriad mystic nailed nathan nation naval nazis neck neighbors neighbours nerve newer newly newman nexus nick nigel nitrogen nobel nobility noir norris obliged obsolete occupied occurs oddly olive operate operates oregon organ origin origins outlaw overdue oxygen oyster pace pacific packing packs paddy painted painters paints palace pale palette pants papa parade parameter parked parks parties pass patriot patrol patty paul pauline pause paved payable payday payments pays peanut pear pediatric peel peer pencil pepper perez perhaps periods perks perpetual persian person persona persons pest pets peyton phones photo pickup pier pierre pigeon pile piles pill pine piper pipes pirate pits planners plant plantation plaque plastics plum plus poets poke pole polish polite politics poll pollen polls pony pools poorer popped popping poppy pops pose poses possess possible potential pots power powered prague praise prayers preference preferred pres press preview previous price pride primaries prime principals principle printer printers prints prior privy prix prize progressed progression promo proper proves provided providence providing proxy pubs puck pudding pull pulled pulls punish puppet puppies puppy purpose pushes puts putting qaeda qatar quality quarters quentin quest quicker rabbi race races radius raiders rainy raise raises rang range rapper rate rates ratios rays reaches reader realise realize reason reboot recall received recess redeem reeves reigns release relevance relies religion remix remotely reno repay report require rescue reset reside residency residue resin resumed retire reveal revealed revelation revenue reviews revise rewrite rhino richer riches richmond rico rider rifles risen rises rita road robbed robbery robbie robinson robot robotic rocked rode roger ronnie rookie rooney rose roses route router rover rows royce rubbed rubber rubio ruby rude rugged ruined runner russ russian ruthless sack sacks safer sailing sailor sails saint sake sales sally salmon same sand sauce saudi savior says scanner scar scare scary schedules schemes scholar science scoop scope scream sealing sears seaside second seeing seemed seized self selling sends sense serial series serious serve shale shall shane shares shaun shawn sheds sheets shells sheridan shin shine shipped shits shoots shots shouts shown shuts sides sigma sign silly simmons since sing singh sins siren sites sized skin skinny skins skip slang slick smith smokers snaps sneak sneakers soak sock socks soda sofa sofia solo solomon solve some sonia sonny sophia sophie sorrow sound span spared sparrow speaks specs spirit split sport sports spouse spray spread spreads stabilize stack stake stall star stare stared starred start steal steel steele stefan stem stems stephen stephens steps stereo sterling steven stevens still stirling stirred stock stocks stole stool stored stores storey stories story straight strait strap strategic strategies street stress stretch striker strikes strip strips stuck style styles suarez sublime suck sucks suffer suites summons sums sunday sundays sunk sunni sunny supermarket support suppose surely surreal surveys susan suzanne syndrome syntax syria syrian table tactic tails talent talented tales taller tally tang tanner tara taste tate tattoos teaches teammates teams tearing teaser tedious teen teens tell teller temper tenant tend tender tennessee tennis tens tense tent term test theatres themes theodore theories theres thick thinks thirds though threats thrust thug thunder tick tides tied tiger tight tile till timber times tires titan title toby today toll tomatoes tomorrow toned tongue toni tonight tony took tool torque tossed total tougher towel townsend toxicity trade trades train trained trait transition transportation travel treaties treaty tree trend trent trevor trial trillion trimmed trinity trio trivia trivial trophy troy true trump trust trustee tryin tuck tuesday tuned tunnel turning tweets twenties twisted typhoon tyres ukraine ultra umbrella under undergo universe university unsure until upper upright useless utilized vaccines vacuum vague valerie valleys vary vastly vegas veggies vein velvet vendor vent verbal verse verses versus vessel vice viewpoint views villagers vine violin virtue vision visit vogue voice voices vortex vows waived waiver walt walton warner wary waved ways weapon weary weighs weird weiss wellington weston whiskey whisky whites wider wild winnipeg wired witches worried worry would wraps writer wrong wrote yards zack zones".split())  # ordinary words that sound like a company: "neck" is not Nike

THE_ONE = r"(?:the |a |an |that |whatever |whichever )?(?:(?:big |parent |holding |drug |tech |car |public |publicly traded )?(?:company|companies|corporation|firm|business|brand|maker|makers|manufacturer|parent|owner|owners|seller|people|guys|folks|ones?|drugmaker|automaker|carmaker|chipmaker|chain|stock|ticker))"
DOES = r"(?:make|makes|made|making|own|owns|owned|run|runs|sell|sells|create|creates|created|invented|produce|produces|manufacture|manufactures|is behind|are behind|behind|has|have|started|founded|is the parent of|does)"
ASKS = [re.compile(ask) for ask in (
    rf"{THE_ONE} (?:that|who|which|thats|whos) {DOES} (?P<n>.+)",
    rf"(?:whoever|whatever company|which company|what company|who) {DOES} (?P<n>.+)",
    rf"{THE_ONE} (?:of|for|behind) (?P<n>.+)",
    r"(?P<n>.+?)s? (?:(?:parent|holding|mother) )?(?:company|parent|owner|maker|makers|manufacturer|corporation|business|firm|bank|stock|shares|ticker|people|guys)",
)]


def exactly(name):
    """The company for exactly this name, product or person."""
    for kind in (MADE_BY, RUN_BY, BY_THEME):
        if name in kind:
            return Known(kind[name], CALLED.get(kind[name], ""))
    if name in VENTURES:
        return Known(None, VENTURES[name])
    if name in NO_STOCK:
        company = NO_STOCK[name]
        return Known(None, "" if company.replace(" ", "")[:5] == name.replace(" ", "")[:5] else spelled(company))
    symbol = BY_STOCK.get(name) or BY_FUND.get(name)
    return Known(symbol, "") if symbol else None


def fund_like(name):
    """The fund whose name has all of these words: "ProShares dividend aristocrats" is ProShares S&P 500 Dividend Aristocrats. The plainest one wins."""
    said = set(name.split())
    if len(said) < 3:
        return None
    if not FUND_WORDS:
        FUND_WORDS.extend((set(full.split()), symbol) for full, symbol in BY_FUND.items())
    has = sorted((len(all_of_it), symbol) for all_of_it, symbol in FUND_WORDS if said <= all_of_it)
    best = {symbol for size, symbol in has if size == has[0][0]}
    return Known(best.pop(), "") if len(best) == 1 else None


SPELLED = {"us": "US", "etf": "ETF", "ft": "FT", "msci": "MSCI", "spdr": "SPDR", "ftse": "FTSE", "esg": "ESG", "ai": "AI", "reit": "REIT", "tips": "TIPS", "jpmorgan": "JPMorgan", "ishares": "iShares", "proshares": "ProShares", "s": "S",
           "p": "P", "clo": "CLO", "eafe": "EAFE", "nyse": "NYSE", "nasdaq": "Nasdaq", "and": "&", "of": "of", "the": "the", "to": "to", "ex": "ex", "wisdomtree": "WisdomTree", "vaneck": "VanEck", "2x": "2x", "3x": "3x", "bny": "BNY", "bmo": "BMO", "ubs": "UBS"}


def spelled(name):
    """"mars" -> "Mars", "h e b" -> "H-E-B"."""
    odd = {"ea": "EA", "openai": "OpenAI", "h e b": "H-E-B", "ikea": "IKEA", "in n out": "In-N-Out", "chick fil a": "Chick-fil-A", "tiktok": "TikTok", "sc johnson": "SC Johnson", "ll bean": "L.L. Bean", "pxg": "PXG", "barnes and noble": "Barnes & Noble", "taylormade": "TaylorMade"}
    return odd.get(name) or " ".join(SPELLED.get(word, word.capitalize()) for word in name.split())


def proper(name):
    """A private company the way it's written: "chick phil a" -> "Chick-fil-A". Anything else comes back "". """
    company = NO_STOCK.get(name)
    return spelled(company) if company and not exactly(name).who else ""


def name_of(symbol):
    """The company or fund behind a ticker, or ""."""
    if symbol in CALLED:
        return CALLED[symbol]
    names = [name for name, each in BY_FUND.items() if each == symbol] or [name for name, each in BY_THEME.items() if each == symbol]
    return " ".join(SPELLED.get(word, word.title()) for word in max(names, key=len).split()).replace("S & P", "S&P") if names else ""


ACRONYMS = set("ABC AARP ACT ATM BBC BBQ CBS CDC CEO CFA CFO CFP CIA CNN CPA CPI DIY DMV DNA EPA ESPN ETA ETF FAA FAFSA FAQ FBI FCC FDA FDIC FED FEMA FOMC FOX GDP GED GMAT GPA GPS GRE HBO HBCU HGTV HOA HR HTML IAPD IPO IRA IRS ISP ITIN LLC LSAT MBA MLB MLS MMA MRI MSN NAACP NASA NASAA NBA NBC NCAA NFA NFL NHL NIL NPR NYC NYU PBS PDF PGA PPT PTO RIA ROI SAT SBA SEC SIE SMS SNL SSA SSN SUV TMZ TNT TSA TTC UFC UNC URL USA USC USDA USGA USPS VPN WWE".split())  # "pull up FAFSA" isn't about a fund


@lru_cache(maxsize=1)
def tickers():
    """Every stock and fund that trades in the US."""
    return {line.partition("|")[0] for lines in (STOCKS, SHORT, FUNDS, THEMES, MAKES) for line in lines.strip().split("\n") if re.match(r"[A-Z]{1,5}\|", line)}


@lru_cache(maxsize=1)
def funds():
    return {"SPY", "SPLG"} | {line.partition("|")[0] for lines in (FUNDS, THEMES) for line in lines.strip().split("\n")}


def is_ticker(word):
    return word in tickers() and word not in ACRONYMS


def look_up(name, strict=False):
    """What you meant by "the company that makes Ozempic", "Taco Bell", "Elon's company" or "the January power buffer". None if Shannon doesn't know.

    name has to be plain already: lower case, no punctuation. strict leaves out names that are also ordinary words.
    """
    if strict and re.sub(r"^(?:the|a|an) ", "", name) in EVERYDAY:
        return None
    name = re.sub(r"^(?:the|a|an|some|my) (?=.)", "", name.strip())
    for tried in (name, f"the {name}", re.sub(r" (?:stock|shares|ticker|etf|fund|inc|corp|company)$", "", name)):
        found = exactly(tried)
        if found:
            return found
    for ask in ASKS:
        match = ask.fullmatch(name)
        if match:
            wanted = re.sub(r"^(?:the|a|an|those|all the|that) ", "", match["n"])
            found = next(filter(None, (exactly(each) for each in (wanted, f"the {wanted}", wanted + "s", wanted[:-1] if wanted.endswith("s") else wanted))), None)
            if found:
                return found
    other = name[:-1] if name.endswith("s") and len(name) > 4 else name + "s" if len(name) > 3 else ""
    return other and exactly(other) or fund_like(re.sub(r" (?:etf|fund|index)$", "", name))


# The biggest companies, and some that are talked about the most, the way you'd write them. For when one was heard as something else.
BIG = """3M|Abbott Laboratories|AbbVie|Accenture|Adobe|Advanced Micro Devices|Aflac|Agilent Technologies|Air Products|Airbnb|Akamai Technologies|Albemarle|Align Technology|Allegion|Alliant Energy|Allstate|Alphabet
Altria|Amazon|Amcor|Ameren|American Electric Power|American Express|American International Group|American Tower|American Water Works|Ameriprise Financial|Ametek|Amgen|Amphenol|Analog Devices|Aon|APA
Apollo Global Management|Apple|Applied Materials|AppLovin|Aptiv|Arch Capital Group|Archer Daniels Midland|Ares Management|Arista Networks|Assurant|AT&T|Atmos Energy|Autodesk|Automatic Data Processing|AutoZone
Avery Dennison|Axon Enterprise|Baker Hughes|Ball|Bank of America|Baxter International|Becton Dickinson|Berkshire Hathaway|Best Buy|Biogen|BlackRock|Blackstone|Block|Bloom Energy|BNY Mellon|Boeing
Booking Holdings|Boston Scientific|Bristol Myers Squibb|Broadcom|Broadridge Financial Solutions|Bunge Global|BXP|Cadence Design Systems|Camden Property Trust|Capital One|Cardinal Health|Carnival|Carrier Global
Carvana|Caterpillar|Cboe Global Markets|CBRE Group|CDW|Cencora|Centene|CenterPoint Energy|CF Industries|Charles River Laboratories|Charles Schwab|Charter Communications|Chevron|Chipotle Mexican Grill|Chubb
Ciena|Cigna|Cincinnati Financial|Cintas|Cisco|Citigroup|Citizens Financial Group|Clorox|CME Group|CMS Energy|Coca-Cola|Cognizant|Coherent|Coinbase|Colgate-Palmolive|Comcast|Comfort Systems USA|ConocoPhillips
Consolidated Edison|Constellation Brands|Constellation Energy|Cooper|Copart|Corning|Corpay|CoStar Group|Costco|CRH|CrowdStrike|Crown Castle|CSX|Cummins|CVS Health|Danaher|Darden Restaurants|Datadog|DaVita
Deckers Brands|Dell Technologies|Delta Air Lines|Devon Energy|Dexcom|Diamondback Energy|Digital Realty|Dollar General|Dollar Tree|Dominion Energy|DoorDash|Dover|DTE Energy|Duke Energy|DuPont|Eaton|eBay|EchoStar
Ecolab|Edison International|Edwards Lifesciences|Elevance Health|Emcor|Emerson Electric|Entergy|EOG Resources|EQT|Equifax|Equinix|Erie Indemnity|Essex Property Trust|Estée Lauder|Everest Group|Evergy|Everpure
Eversource Energy|Exelon|Expand Energy|Expedia Group|Expeditors International|Extra Space Storage|ExxonMobil|F5|FactSet|Fair Isaac|Fastenal|FedEx|FedEx Freight|Ferguson Enterprises|Fifth Third Bancorp
First Solar|FirstEnergy|Fiserv|Flex|Ford Motor|Fortinet|Fortive|Fox|Franklin Resources|Freeport-McMoRan|Garmin|Gartner|GE Aerospace|GE HealthCare|GE Vernova|Gen Digital|Generac|General Dynamics|General Mills
General Motors|Genuine Parts|Gilead Sciences|Global Payments|Globe Life|GoDaddy|Goldman Sachs|Halliburton|Hartford|Hasbro|HCA Healthcare|Healthpeak Properties|Henry Schein|Hershey|Hewlett Packard Enterprise
Hilton Worldwide|Home Depot|Honeywell Aerospace|Honeywell Technologies|Hormel Foods|Howmet Aerospace|HP|Hubbell|Humana|Huntington Bancshares|Huntington Ingalls Industries|IBM|IDEX|Idexx Laboratories
Illinois Tool Works|Illumina|Incyte|Ingersoll Rand|Insulet|Intel|Interactive Brokers|Intercontinental Exchange|International Paper|Intuit|Intuitive Surgical|Invesco|Invitation Homes|IQVIA|Iron Mountain|Jabil
Jacobs Solutions|Johnson Controls|JPMorgan Chase|Keurig Dr Pepper|KeyCorp|Keysight Technologies|Kimberly-Clark|Kimco Realty|Kinder Morgan|KKR|KLA|Kraft Heinz|Kroger|L3Harris|Labcorp|Lam Research|Las Vegas Sands
Leidos|Lennar|Lennox International|Eli Lilly|Linde|Live Nation Entertainment|Lockheed Martin|Loews|Lululemon Athletica|Lumentum|LyondellBasell|Marathon Petroleum|Marriott International|Marsh McLennan
Martin Marietta Materials|Marvell Technology|Masco|Mastercard|McKesson|Medtronic|Merck|Meta Platforms|MetLife|Mettler Toledo|MGM Resorts|Microchip Technology|Micron Technology|Microsoft
Mid-America Apartment Communities|Moderna|Mondelez International|Monolithic Power Systems|Monster Beverage|Morgan Stanley|Mosaic|Motorola Solutions|MSCI|NetApp|Netflix|Newmont|NextEra Energy|Nike|NiSource
Nordson|Norfolk Southern|Northern Trust|Northrop Grumman|NRG Energy|Nucor|Nvidia|NVR|NXP Semiconductors|Occidental Petroleum|Okta|Old Dominion|Omnicom Group|ON Semiconductor|Oneok|Oracle|Otis Worldwide|Paccar
Palantir Technologies|Palo Alto Networks|Parker Hannifin|Paychex|PayPal|Pentair|PepsiCo|Pfizer|Philip Morris International|Phillips 66|Pinnacle West Capital|PNC Financial Services|PPG Industries|PPL
Principal Financial Group|Progressive|Prologis|Prudential Financial|PTC|Public Storage|PulteGroup|Qnity Electronics|Qualcomm|Quanta Services|Quest Diagnostics|Ralph Lauren|Raymond James Financial|Reddit
Realty Income|Regency Centers|Regeneron Pharmaceuticals|Regions Financial|Republic Services|ResMed|Revvity|Robinhood Markets|Rocket|Rockwell Automation|Rollins|Roper Technologies|Ross Stores
Royal Caribbean Group|RTX|Salesforce|Sandisk|SBA Communications|Schlumberger|Seagate Technology|Sempra|ServiceNow|SharkNinja|Sherwin-Williams|Simon Property Group|Skydance|Skyworks Solutions|Smurfit Westrock
Snap-on|Solventum|Southern|Southwest Airlines|Starbucks|State Street|Steel Dynamics|Steris|Stryker|Supermicro|Synchrony Financial|Synopsys|Sysco|T-Mobile US|Take-Two Interactive|Tapestry|Targa Resources|Target
TE Connectivity|Teledyne Technologies|Teradyne|Tesla|Texas Instruments|Texas Pacific Land|Textron|Thermo Fisher Scientific|TJX|TKO Group Holdings|Tractor Supply|Trane Technologies|TransDigm Group|Travelers
Trimble|Truist Financial|Twilio|Tyler Technologies|Tyson Foods|Uber|UDR|Ulta Beauty|Union Pacific|United Airlines Holdings|United Parcel Service|United Rentals|UnitedHealth Group|Universal Health Services
Valero Energy|Veeva Systems|Ventas|Veralto|Verisign|Verisk Analytics|Verizon|Vertex Pharmaceuticals|Vertiv|Viatris|Vici Properties|Visa|Vistra|Vivmark Residential|Vulcan Materials|Vylor|Wabtec|Walmart
Walt Disney|Waste Management|Waters|WEC Energy Group|Wells Fargo|Welltower|West Pharmaceutical Services|Western Digital|Weyerhaeuser|Williams-Sonoma|Williams|Willis Towers Watson|Workday|Wynn Resorts
Xcel Energy|Xylem|Yum! Brands|Zebra Technologies|Zimmer Biomet|Zoetis|Arthur J. Gallagher|M&T Bank|PG&E|D. R. Horton|A. O. Smith|C.H. Robinson|J.B. Hunt|McDonald's|Lowe's|Moody's|O'Reilly Automotive
McCormick & Company|S&P Global|Brown & Brown|Johnson & Johnson|Procter & Gamble|Dow|Nasdaq|Rivian|Lucid|Rocket Lab|GameStop|Snowflake|Shopify|Roblox|Spotify|Alibaba|Toyota|Novo Nordisk|Rigetti|MicroStrategy
Nebius|CoreWeave|Oklo|Astera Labs|Celsius|Birkenstock|Hims and Hers|Upstart|Affirm|Duolingo|Chewy|Peloton|Cava|Sweetgreen|Dutch Bros""".replace("\n", "|").split("|")
