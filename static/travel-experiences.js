/* Curated, structured starter content. Add destinations using the same shape. */
window.TRAVEL_EXPERIENCES = {
  schemaVersion: 1,
  categories: {
    food: {label:"Signature food & street eats", icon:"♨"},
    adventure: {label:"Sports & adventure", icon:"↗"},
    crafts: {label:"Arts, crafts & souvenirs", icon:"✳"},
    culture: {label:"Culture, festivals & hidden gems", icon:"⌂"}
  },
  destinations: {
    jaipur: {
      city:"Jaipur", state:"Rajasthan", latitude:26.9124, longitude:75.7873,
      minimumDailyPerPerson:850, minimumStayPerPerson:450,
      hacks:["Use Jaipur Metro and city buses for longer hops.","Visit the old city early; many lanes are quieter before 10 am.","Compare official monument combo tickets before buying individual entry.","For crafts, ask for a bill and check the Rajasthan government emporium.","Try busy neighbourhood thali shops away from the main palace gates."],
      routeClusters:[
        {area:"Pink City · Walled City",title:"Old City heritage and bazaar loop",stops:[{name:"Hawa Mahal",detail:"Start early for the façade and City Palace side of the old city."},{name:"City Palace",detail:"Allow time for the courtyards; museum entry is paid."},{name:"Jantar Mantar",detail:"Next door to the palace; ticketed entry."},{name:"Johari Bazaar → Bapu Bazaar",detail:"Walk the market lanes; compare prices before buying."}]},
        {area:"Amer · Jal Mahal · Nahargarh",title:"North Jaipur forts and lake viewpoints",stops:[{name:"Amber Fort",detail:"Start at opening; allow 2–3 hours. Ticketed entry."},{name:"Panna Meena ka Kund",detail:"Short stepwell stop near Amer; respect access rules."},{name:"Jal Mahal viewpoint",detail:"Lakeside photo stop on the return road."},{name:"Nahargarh sunset viewpoint",detail:"Finish at golden hour; confirm return transport."}]}
      ],
      specialties:{
        food:[
          {title:"Pyaaz kachori",description:"Flaky, spice-filled pastry best eaten hot with tangy chutney.",famous:"A beloved Jaipur breakfast snack",costTier:"Budget",price:"₹30–₹80",where:"Busy old-city kachori shops; ask today's price."},
          {title:"Ghewar",description:"Honeycomb-like festive sweet finished with syrup or rabri.",famous:"Teej and Rajasthani celebrations",costTier:"Budget",price:"₹100–₹350",where:"Traditional sweet shops around Johari Bazaar."}
        ],
        adventure:[
          {title:"Nahargarh ridge walk",description:"Walk the Aravalli edge for broad views over the Pink City.",famous:"Sunset panoramas over Jaipur",costTier:"Free",price:"Free; transport extra",bestSeason:"October–March; check daylight and trail conditions."},
          {title:"Hot-air balloon ride",description:"A sunrise flight over forts and countryside, when seasonal operators are running.",famous:"Aerial views of Amber and the Aravallis",costTier:"Splurge",price:"Usually ₹8,000+; confirm operator rates",bestSeason:"October–March, subject to operator and weather."}
        ],
        crafts:[
          {title:"Blue pottery",description:"Hand-painted glazed pottery in cobalt, turquoise and white.",famous:"Jaipur's distinctive low-fired craft",costTier:"Moderate",price:"₹250–₹2,000+",giTagged:true,where:"Check maker labels and request a bill at artisan studios or emporiums."},
          {title:"Block-printed textiles",description:"Cotton scarves and home fabrics printed with carved wooden blocks.",famous:"Rajasthani textile traditions",costTier:"Moderate",price:"₹300–₹2,500+"}
        ],
        culture:[
          {title:"Johari Bazaar at opening time",description:"See the old city's jewellery lanes wake up before the afternoon rush.",famous:"Historic market streets and gemstone trade",costTier:"Free",price:"Free to browse",where:"Browse respectfully; compare prices and buy from a shop that gives a bill."},
          {title:"Teej celebrations",description:"Monsoon processions, folk music and decorated swings bring the city outdoors.",famous:"A major Jaipur festival",costTier:"Free",price:"Public viewing is free; dates vary",bestSeason:"Monsoon season; check the annual festival dates."}
        ]
      }
    },
    goa: {
      city:"Goa", state:"Goa", latitude:15.2993, longitude:74.1240,
      minimumDailyPerPerson:1000, minimumStayPerPerson:600,
      hacks:["Stay a short bus ride inland from the busiest beaches.","Use Kadamba buses or shared rides; confirm the last return service.","Ask for the day's fish price before ordering seafood by weight.","Public beaches are free; carry water and sun protection.","Shoulder-season stays can cost less, but check monsoon activity closures."],
      routeClusters:[
        {area:"Panaji · Old Goa",title:"Capital lanes and heritage churches",stops:[{name:"Fontainhas, Panaji",detail:"Walk the Latin Quarter in the morning; keep residential lanes quiet."},{name:"Our Lady of the Immaculate Conception Church",detail:"Central Panaji landmark; check service times."},{name:"Basilica of Bom Jesus",detail:"Old Goa heritage stop; modest dress and entry guidance apply."},{name:"Sé Cathedral",detail:"Pair with the Basilica; check current visiting hours."}]},
        {area:"Candolim · Calangute · Anjuna",title:"North Goa coastal belt",stops:[{name:"Fort Aguada",detail:"Begin before midday heat; check monument entry."},{name:"Sinquerim / Candolim beach",detail:"Public beach access; swimming depends on flags and conditions."},{name:"Anjuna beach",detail:"Coastal stop; market schedules vary by season."},{name:"Chapora Fort viewpoint",detail:"Check access and daylight before the climb."}]}
      ],
      specialties:{
        food:[
          {title:"Goan fish thali",description:"Rice, fish curry, fried fish and local sides make a filling coastal lunch.",famous:"Konkani home-style coastal cooking",costTier:"Budget",price:"₹120–₹300",where:"Local market-side lunch rooms; check the fish price before ordering."},
          {title:"Bebinca",description:"Layered coconut-and-egg dessert slowly baked into a rich slice.",famous:"Goa's signature festive sweet",costTier:"Budget",price:"₹80–₹250",where:"Traditional bakeries and village sweet shops."}
        ],
        adventure:[
          {title:"Coastal trail walk",description:"Choose a marked public stretch and explore the shore in the cooler morning.",famous:"Cliff, beach and Arabian Sea views",costTier:"Free",price:"Free; local transport extra",bestSeason:"November–February for cooler, drier walks."},
          {title:"Kayaking in the backwaters",description:"Paddle with a licensed local operator and check tides and weather first.",famous:"Mangroves and quiet waterways",costTier:"Moderate",price:"Often ₹800–₹1,800; verify locally",bestSeason:"November–April; avoid unsafe weather and rough water."}
        ],
        crafts:[
          {title:"Azulejo-style hand-painted tiles",description:"Small painted tiles and keepsakes inspired by Indo-Portuguese design.",famous:"Goa's Portuguese-influenced visual heritage",costTier:"Moderate",price:"₹200–₹1,500+"},
          {title:"Coconut-shell craft",description:"Carved bowls and small decor made by local artisans.",famous:"Coastal materials shaped into practical souvenirs",costTier:"Budget",price:"₹150–₹900"}
        ],
        culture:[
          {title:"Fontainhas heritage lanes",description:"Walk the Latin Quarter respectfully and notice its colour, balconies and chapels.",famous:"Panaji's Portuguese-era neighbourhood",costTier:"Free",price:"Free to walk",where:"Start in Panaji; respect homes, chapels and quiet residential lanes."},
          {title:"São João monsoon festival",description:"Community celebrations, music and seasonal traditions around the June feast.",famous:"A distinctive Goan monsoon celebration",costTier:"Free",price:"Public events vary by village",bestSeason:"June; check the village calendar before travelling."}
        ]
      }
    },
    munnar: {
      city:"Munnar", state:"Kerala", latitude:10.0889, longitude:77.0595,
      minimumDailyPerPerson:900, minimumStayPerPerson:500,
      hacks:["Share a taxi for viewpoints and confirm the full-day fare beforehand.","Take state buses between towns where schedules fit your route.","Many tea-estate views are free from public roads; do not enter working fields without permission.","Pack a light rain layer even outside peak monsoon months.","Book only the one paid garden or museum that interests you most."],
      routeClusters:[
        {area:"Munnar Town",title:"Town centre and tea heritage",stops:[{name:"Tata Tea Museum",detail:"Check opening day and current ticket before going."},{name:"Munnar town market",detail:"Pick up snacks and supplies before heading out."},{name:"Blossom Hydel Park",detail:"Riverside garden stop; verify current entry and opening hours."}]},
        {area:"Mattupetty Road · Top Station Road",title:"Dam, echo point and high-range viewpoints",stops:[{name:"Mattupetty Dam",detail:"Popular reservoir viewpoint; transport and parking may cost extra."},{name:"Echo Point",detail:"Short stop on the same sightseeing road."},{name:"Kundala Lake",detail:"Continue uphill; boating is optional and separately priced."},{name:"Top Station",detail:"Longer drive and high viewpoint; check road and weather conditions."}]}
      ],
      specialties:{
        food:[
          {title:"Kerala appam and stew",description:"Soft lacy rice pancakes with a gently spiced coconut stew.",famous:"A classic Kerala breakfast pairing",costTier:"Budget",price:"₹80–₹180",where:"Small town cafes and busy local breakfast rooms."},
          {title:"Cardamom tea",description:"Fresh tea with fragrant cardamom grown across the Western Ghats.",famous:"High-range tea and spice country",costTier:"Budget",price:"₹20–₹80",where:"Tea stalls and estate cafes; confirm shop opening times."}
        ],
        adventure:[
          {title:"Tea-country sunrise walk",description:"Explore public viewpoints early, when mist lifts over the hills.",famous:"Munnar's rolling tea-covered slopes",costTier:"Free",price:"Free; transport extra",bestSeason:"September–March; check rain and road conditions."},
          {title:"Guided Eravikulam trek",description:"Follow park rules and reserve entry when the season permits access.",famous:"Nilgiri tahr habitat and high-range scenery",costTier:"Moderate",price:"Entry and shuttle fees vary by season",bestSeason:"Typically outside the annual calving closure; verify park dates."}
        ],
        crafts:[
          {title:"Nilgiri tea",description:"Buy sealed tea from a reputable estate shop or cooperative.",famous:"Tea grown in the Western Ghats high ranges",costTier:"Budget",price:"₹150–₹700 per pack",where:"Look for a sealed pack with estate/source details."},
          {title:"Spice bundles",description:"Cardamom, pepper and locally grown spices in small travel-friendly packs.",famous:"The region's high-range spice gardens",costTier:"Moderate",price:"₹100–₹800+"}
        ],
        culture:[
          {title:"Tea Museum and estate stories",description:"Learn how tea shaped Munnar's landscape and working communities.",famous:"A living plantation history",costTier:"Budget",price:"Check current entry fee",where:"Confirm museum opening days before visiting."},
          {title:"Onam season",description:"Look for local pookalam, music and community feasts during the festival period.",famous:"Kerala's harvest celebration",costTier:"Free",price:"Public celebrations vary by locality",bestSeason:"Festival dates follow the Malayalam calendar; check the year-specific date."}
        ]
      }
    },
    varanasi: {
      city:"Varanasi", state:"Uttar Pradesh", latitude:25.3176, longitude:82.9739,
      minimumDailyPerPerson:800, minimumStayPerPerson:400,
      hacks:["Choose a guesthouse a few lanes back from the busiest ghats.","Walk the old city; use e-rickshaws for longer, accessible connections.","Ask boat operators to agree the route, duration and full price before boarding.","Many ghats and temple streets are free to visit; follow posted photography rules.","Try kachori-sabzi or a thali at a busy local shop outside the main ghat frontage."],
      routeClusters:[
        {area:"Old City · Ganga Ghats",title:"Temple lanes and riverfront walk",stops:[{name:"Kashi Vishwanath Corridor",detail:"Follow temple security, dress and photography rules."},{name:"Dashashwamedh Ghat",detail:"Arrive early for the evening aarti; the riverfront is busy."},{name:"Manikarnika Ghat viewpoint",detail:"Observe ceremonies from a respectful distance; no intrusive photography."},{name:"Assi Ghat",detail:"A quieter southern riverfront stop, especially at dawn."}]},
        {area:"Sarnath",title:"Buddhist heritage half-day",stops:[{name:"Dhamek Stupa",detail:"Allow time for the archaeological park; ticketed entry."},{name:"Sarnath Archaeological Museum",detail:"Check weekly closure and current hours before travelling."},{name:"Mulagandha Kuti Vihara",detail:"Visit respectfully and check prayer times."},{name:"Deer Park",detail:"Pair with the heritage area; keep to marked public paths."}]}
      ],
      specialties:{
        food:[
          {title:"Kachori-sabzi",description:"Crisp kachoris served with a warmly spiced potato curry for breakfast.",famous:"A classic Banarasi morning meal",costTier:"Budget",price:"₹40–₹120",where:"Busy old-city breakfast shops; check current prices."},
          {title:"Banarasi lassi",description:"Thick sweet yoghurt served in a clay cup at traditional shops.",famous:"A long-loved old-city refreshment",costTier:"Budget",price:"₹40–₹120",where:"Traditional lassi shops in the old city."}
        ],
        adventure:[
          {title:"Sunrise ghat walk",description:"Walk the riverfront quietly at dawn and keep clear of ritual spaces.",famous:"Life along the Ganga at first light",costTier:"Free",price:"Free",bestSeason:"October–March for cooler dawn walks."},
          {title:"Shared sunrise boat ride",description:"Agree the fare and route in advance; wear a life jacket where provided.",famous:"A river-level view of the historic ghats",costTier:"Budget",price:"Shared fares vary; confirm before boarding",bestSeason:"October–March; check river and weather conditions."}
        ],
        crafts:[
          {title:"Banarasi silk",description:"Look for clear silk details, a proper bill and a trusted cooperative or emporium.",famous:"Handloom brocade and zari weaving",costTier:"Splurge",price:"From a few thousand rupees; verify silk claims",giTagged:true,where:"Buy from a reputable handloom cooperative or emporium; request a bill."},
          {title:"Gulabi meenakari",description:"Small pink-enamel keepsakes made by specialist local craftspeople.",famous:"A distinctive Varanasi GI-tagged craft",costTier:"Moderate",price:"₹500–₹5,000+",giTagged:true,where:"Ask for artisan and material details before purchasing."}
        ],
        culture:[
          {title:"Evening Ganga aarti",description:"Watch from a public ghat and arrive early for a clear view.",famous:"A daily riverfront devotional ceremony",costTier:"Free",price:"Free from the ghat; boats cost extra",bestSeason:"Year-round; arrive early and follow ghat guidance."},
          {title:"Ramlila season in Ramnagar",description:"Local performances retell the Ramayana during the autumn festival season.",famous:"A celebrated community theatre tradition",costTier:"Free",price:"Public viewing; dates and access vary",bestSeason:"Usually around September–October; verify the annual schedule."}
        ]
      }
    }
  },
  fallback: {
    minimumDailyPerPerson:1000, minimumStayPerPerson:550,
    hacks:["Use public transport and walk short central routes where practical.","Stay a few stops away from the main tourist district.","Ask about current entry fees before travelling to a paid attraction.","Choose busy neighbourhood eateries with displayed prices.","Check local festival calendars and public access rules before your visit."],
    specialties:{
      food:[{title:"Regional thali",description:"Choose a busy local restaurant and ask for the day's regional plate.",famous:"Seasonal local ingredients and home-style cooking",costTier:"Budget",price:"₹100–₹350; varies by city",where:"Ask your host for a busy neighbourhood eatery."}],
      adventure:[{title:"Public heritage or nature walk",description:"Explore a well-used, accessible public route in daylight and check local guidance.",famous:"A low-cost way to see the destination at a local pace",costTier:"Free",price:"Free; transport extra",bestSeason:"Choose the local dry, cooler season and check conditions."}],
      crafts:[{title:"Local artisan or government emporium",description:"Look for a clear bill, maker details and material information before buying.",famous:"A safer route to regionally made crafts",costTier:"Moderate",price:"Varies by item",where:"Compare prices and buy from a maker or government emporium."}],
      culture:[{title:"Neighbourhood market and festival calendar",description:"Visit respectfully, ask before photographing people and check dates with local tourism sources.",famous:"Everyday traditions beyond the main attractions",costTier:"Free",price:"Free to browse",where:"Ask locally which public market is best for a respectful visit."}]
    }
  }
};
